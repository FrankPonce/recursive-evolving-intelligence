"""State-machine hypotheses for LANG-2b body induction (SM-1; docs/research/sm-1-prereg.md). Default OFF.

`rei/induce.py` is NOT modified: its I1 hypotheses, order, budget and charges are byte-identical. `SMInducer` subclasses
`induce.Inducer`; its `cores` first yields everything I1's `cores` yields, unchanged, and only then tries the SM
hypotheses, at deduce chain depth 0 only (the input itself), inside their own share of deduce's remaining time.

Levels (cumulative):
  SM1   M1, supervised state (two hypotheses, rows go straight to LANG-2b's `synthesize`):
          scan_state   same length; rows (s = previous TARGET element, 0 before the first; x = input element) -> target
                       element; program e_scan2(pair(body[s := d_head, x := d_last], 0), input)
          scan_prev    same length; rows (p = previous INPUT element, 0 before the first; n = input element) -> target
                       element; program e_scan2(pair(body[p := d_nth(., 1), n := d_last], d_last(input)), input)
  SM2   M1 + M2, latent-state completion (the intermediate states are not in the data; they are completed first):
          latent_final every target has length 1 (a final state): the transition table over states 0..Q-1 (Q from
                       1 + the largest target up to QMAX) is completed by exact depth-first search over the cells the
                       visible cases need, in order of need (cell values in increasing order), until every case ends in
                       its target; rows = the completed cells -> `synthesize`; program d_single(d_last(scan_state form))
          latent_obs   same length, few distinct target values: the table AND an output map (state -> target value) are
                       completed together, states numbered in order of first use from 0 (so each machine is met once up
                       to relabeling), smallest Q first; two syntheses (transition body over (s, x); output body over
                       the state); program h_map(output body, scan_state form)
        At most MAX_TABLES consistent completions are tried per call, in search order (smallest Q first).

Guards (general data properties, so ordinary list tasks pay almost nothing): integer lists only; SM2 only when the inputs
use at most MAX_ALPHABET distinct values, all in 0..9, and the targets (latent_final: states; latent_obs: at most
MAX_OBS distinct values) are in 0..9.

Charging (work mode; accounting v7, the existing counters only): `synthesize` charges as in LANG-2b. The completion
search charges 'generated' per search node (a partial table considered), 'visits_logical' per simulated transition step,
and 'executed' per complete consistent table (a candidate fully evaluated on the visible cases). Every charge checks the
allowance exactly like `synthesize` (stop at the crossing charge; at a candidate boundary inside an Enumerator.run).
Deadlines are read from deduce's clock. Nothing is cached across tasks except the per-Inducer memo of failed
constraint sets (as I1's `_failed`).
"""
from __future__ import annotations

import contextlib

from rei import induce as I

SM_SHARE = 0.50          # fraction of deduce's remaining time the SM hypotheses may use (after I1 has run), depth 0.
                         # Fixed before the Stage A screen from ONE cost probe (sm-1-prereg.md 3): at 0.30, scan_state got
                         # 3,904 of the 10,814 synthesize candidates symparity2-T's body needs; not tuned on solve counts
QMAX = 6                 # largest state count completed
MAX_ALPHABET = 4         # SM2: at most this many distinct input values
MAX_OBS = 3              # latent_obs: at most this many distinct target values
MAX_TABLES = 4           # consistent completions tried per call
NODE_CAP = 200000        # hard cap on completion-search nodes per call (the work allowance normally binds first)
CHECK_EVERY = 64         # search nodes between clock reads
X = ['input']
LEVELS = ('SM1', 'SM2', 'SM3')
# SM3 (planning track, docs/research/sm-plan-design.md): SM2 + planning over LEARNED transition programs (rei/sm_plan.py).
# The learned programs come from ACQUIRED, a callable returning REI's acquired programs (bind_rei); None: no planning.
ACQUIRED = None
PLAN_BODIES = 16         # most recent learned transition bodies tried per planning call
PLAN_MAX_ACTIONS = 4     # action-count hypotheses: from (largest visible action + 1) up to this


def bind_rei(rei):
    """Planning reads what this REI has acquired: its solutions (persisted in its state and checkpoints) and its library
    entries. Rebind after restoring a checkpoint."""
    global ACQUIRED
    ACQUIRED = lambda: list(rei.solutions) + list(rei.library)


class _Stop(Exception):
    pass


def _charge(k, n=1):
    meter = I._meter()
    if meter is None:
        return
    meter.charge(k, n)
    if meter.defer and meter.limit is not None and meter.units() > meter.limit:
        from rei.work import WorkExhausted
        raise WorkExhausted('candidate')


def _ints(lists):
    return all(isinstance(m, list) and all(type(v) is int for v in m) for m in lists)


# ---- M1: supervised-state rows -----------------------------------------------------------------------------------------
def rows_scan_state(mids, outs):
    rows, targ = [], []
    for m, o in zip(mids, outs):
        if len(m) != len(o):
            return None
        prev = 0
        for x, y in zip(m, o):
            rows.append({'s': prev, 'x': x}); targ.append(y); prev = y
    return rows, targ


def rows_scan_prev(mids, outs):
    rows, targ = [], []
    for m, o in zip(mids, outs):
        if len(m) != len(o):
            return None
        prev = 0
        for x, y in zip(m, o):
            rows.append({'p': prev, 'n': x}); targ.append(y); prev = x
    return rows, targ


def _state_vars():
    return [('s', ['d_head', X]), ('x', ['d_last', X])]


def scan_program(body):
    from rei.deduce import K
    return ['e_scan2', ['pair', body, K(0)], X]


# ---- M2: latent-state completion ---------------------------------------------------------------------------------------
def complete(mids, outs, mode, deadline, budget):
    """Yield consistent completions (delta: {(s, a): t}, lam: {s: v}) in search order, smallest Q first.
    mode 'final': outs are [final state]; 'obs': outs are per-step observations (lam completed too)."""
    n_cases = len(mids)
    if mode == 'final':
        q_lo = 1 + max(o[0] for o in outs)
    else:
        q_lo = 1
    for Q in range(q_lo, QMAX + 1):
        delta, lam = {}, {}
        found = []

        def advance(prog):
            """Advance every case as far as the partial machine allows. Returns (new progress, need, ok)."""
            new, need, steps = [], None, 0
            for i, (pos, s) in enumerate(prog):
                seq, out = mids[i], outs[i]
                ok = True
                while pos < len(seq):
                    t = delta.get((s, seq[pos]))
                    if t is None:
                        if need is None:
                            need = ('d', (s, seq[pos]))
                        break
                    if mode == 'obs':
                        v = lam.get(t)
                        if v is None:
                            if need is None:
                                need = ('l', t)
                            break
                        if v != out[pos]:
                            ok = False; break
                    s = t; pos += 1; steps += 1
                if not ok:
                    _charge('visits_logical', steps)
                    return None, None, False
                if mode == 'final' and pos == len(seq) and s != out[0]:
                    _charge('visits_logical', steps)
                    return None, None, False
                new.append((pos, s))
            _charge('visits_logical', steps)
            return new, need, True

        def dfs(prog, used):
            budget[0] += 1
            _charge('generated')
            if budget[0] % CHECK_EVERY == 0 and I._clock() > deadline:
                raise _Stop
            if budget[0] > NODE_CAP:
                raise _Stop
            prog, need, ok = advance(prog)
            if not ok:
                return
            if need is None:
                _charge('executed')
                found.append((dict(delta), dict(lam)))
                if len(found) >= MAX_TABLES:
                    raise _Done
                return
            kind, key = need
            if kind == 'l':
                for v in sorted({v for o in outs for v in o}):
                    lam[key] = v; dfs(prog, used); del lam[key]
                return
            hi = Q if mode == 'final' else min(Q, used + 1)          # obs: an existing state or the next new one
            for t in range(hi):
                delta[key] = t
                dfs(prog, max(used, t + 1))
                del delta[key]
        stopped = False
        try:
            dfs([(0, 0)] * n_cases, 1)
        except _Done:
            pass
        except _Stop:
            stopped = True
        for f in found:                       # completions found before a stop are still offered (search order)
            yield Q, f
        if stopped:
            raise _Stop
        if found:
            return


class _Done(Exception):
    pass


class SMInducer(I.Inducer):
    def __init__(self, level='SM1', i1=True):
        """i1=False (SM-1 Stage A', arm M2s): I1's own hypotheses are skipped and only the SM hypotheses run (same
        share rule, same code); i1=True (default, Stage A's M1/M2) is unchanged."""
        if level not in LEVELS:
            raise ValueError(f'unknown SM level {level}')
        super().__init__('I1')
        self.i1 = i1
        self.level = ('I1+' if i1 else '') + level
        self.sm2 = level in ('SM2', 'SM3')
        self.sm3 = level == 'SM3'
        self.plan_log = []
        self.sm_log = []                                  # per attempt: (hypothesis, outcome, detail)
        self.sm_yielded = []                              # serialized cores yielded by SM hypotheses (provenance)
        self._sm_failed = set()

    def cores(self, mids, outs, deadline, depth):
        if self.i1:
            yield from super().cores(mids, outs, deadline, depth)     # I1, unchanged
        if depth != 0 or not mids or not _ints(mids) or not _ints(outs):
            return
        if all(m == o for m, o in zip(mids, outs)):
            return
        now = I._clock()
        sub = min(deadline, now + SM_SHARE * max(0.0, deadline - now))
        same = all(len(m) == len(o) for m, o in zip(mids, outs))
        if same:
            for name, fn, vars_, prog in (('scan_state', rows_scan_state, _state_vars(), scan_program),
                                          ('scan_prev', rows_scan_prev, None, None)):
                if I._clock() > sub:
                    return
                got = fn(mids, outs)
                if got is None:
                    continue
                rows, targ = got
                names = list(rows[0]) if rows else []
                if len(rows) < I.MIN_ROWS or not I._functional(rows, targ, names):
                    self.sm_log.append((name, 'unreliable supervision', len(rows))); continue
                body = self._synth(name, rows, targ, sub, vars_ or self._prev_vars())
                if body is not None:
                    yield self._mark(prog(body) if prog else self._prev_program(body))
        if self.sm3 and all(len(m) == 2 for m in mids):
            yield from self._plan(mids, outs, sub)
            return
        if not self.sm2:
            return
        alphabet = {v for m in mids for v in m}
        if len(alphabet) > MAX_ALPHABET or not all(0 <= v <= 9 for v in alphabet):
            return
        if all(len(o) == 1 for o in outs) and all(0 <= o[0] <= 9 for o in outs):
            yield from self._latent(mids, outs, 'final', sub)
        elif same:
            vals = {v for o in outs for v in o}
            if len(vals) <= MAX_OBS and all(0 <= v <= 9 for v in vals):
                yield from self._latent(mids, outs, 'obs', sub)

    # ---- planning (steps 4-6) -------------------------------------------------------------------------------------
    def _plan(self, mids, outs, sub):
        """Inputs [start, target], outputs action lists: for each learned transition body (most recent first) and each
        action count, build the transition graph (step 4), plan every visible case on it (step 5) and keep the body only if
        every plan equals the visible plan AND forward execution confirms it (step 6); then yield e_bfs(body, ...)."""
        from rei import sm_plan as SP
        if ACQUIRED is None:
            self.plan_log.append(('plan', 'no acquired programs bound', 0)); return
        bodies = SP.transition_bodies(ACQUIRED(), PLAN_BODIES)
        amax = max([a for o in outs for a in o] or [0])
        starts = tuple(sorted({0} | {m[0] for m in mids}))
        tried = 0
        for body in bodies:
            for n in range(amax + 1, PLAN_MAX_ACTIONS + 1):
                if I._clock() > sub:
                    self.plan_log.append(('plan', 'deadline', tried)); return
                tried += 1
                _charge('generated')
                g = SP.transition_graph(body, n, starts)
                if g is None:
                    continue
                _charge('visits_logical', sum(len(r) for r in g.values()) * len(mids))
                if all(SP.plan_on_graph(g, m[0], m[1]) == o for m, o in zip(mids, outs)) and \
                        all(SP.verify_plan(body, m[0], m[1], o) for m, o in zip(mids, outs)):
                    _charge('executed')
                    self.plan_log.append(('plan', 'consistent', tried))
                    yield self._mark(SP.plan_program(body, n))
        self.plan_log.append(('plan', 'exhausted', tried))

    # ---- helpers --------------------------------------------------------------------------------------------------
    def _mark(self, core):
        from exnihilo.cosmos import dump
        self.sm_yielded.append(dump(core))
        return core

    @staticmethod
    def _prev_vars():
        from rei.deduce import K
        return [('p', ['d_nth', X, K(1)]), ('n', ['d_last', X])]

    @staticmethod
    def _prev_program(body):
        return ['e_scan2', ['pair', body, ['d_last', X]], X]

    def _synth(self, name, rows, targ, sub, vars_):
        key = (name, tuple(tuple(sorted(r.items())) for r in rows), tuple(targ))
        if key in self._sm_failed:
            self.sm_log.append((name, 'repeat of a failed synthesis', len(rows))); return None
        first = vars_[0][0]
        pairs = [(r[first], t) for r, t in zip(rows, targ)]
        g = I.Grammar(variables=vars_, constants=I.data_constants(pairs))
        b = I.Budget(deadline=sub)
        body = I.synthesize(rows, targ, g, b)
        self.sm_log.append((name, 'body' if body is not None else 'none', b.spent))
        if body is None and b.spent < b.max_candidates and I._clock() <= sub:
            if len(self._sm_failed) > 10000:
                self._sm_failed.clear()
            self._sm_failed.add(key)
        return body

    def _latent(self, mids, outs, mode, sub):
        from exnihilo.cosmos import dump
        key = ('latent_' + mode, dump(mids), dump(outs))
        if key in self._sm_failed:
            self.sm_log.append((key[0], 'repeat of a failed completion', 0)); return
        nodes = [0]
        produced = False
        try:
            for Q, (delta, lam) in complete(mids, outs, mode, sub, nodes):
                cells = sorted(delta)
                rows = [{'s': s, 'x': a} for s, a in cells]; targ = [delta[c] for c in cells]
                body = self._synth(f'latent_{mode}_delta', rows, targ, sub, _state_vars())
                if body is None:
                    continue
                scan = scan_program(body)
                if mode == 'final':
                    produced = True
                    yield self._mark(['d_single', ['d_last', scan]])
                else:
                    st = sorted(lam)
                    lb = self._synth('latent_obs_lam', [{'x': s} for s in st], [lam[s] for s in st], sub, [('x', X)])
                    if lb is None:
                        continue
                    produced = True
                    yield self._mark(['h_map', lb, scan])
            self.sm_log.append((key[0], 'searched', nodes[0]))
        except _Stop:
            self.sm_log.append((key[0], 'stopped (deadline or node cap)', nodes[0]))
            return
        if not produced and I._clock() <= sub:
            self._sm_failed.add(key)


# ---- switch ----------------------------------------------------------------------------------------------------------
def install(level='SM1'):
    from rei import deduce
    deduce.INDUCE = SMInducer(level)
    return deduce.INDUCE


@contextlib.contextmanager
def enabled(level='SM1'):
    ind = install(level)
    try:
        yield ind
    finally:
        I.uninstall()
