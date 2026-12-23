"""MULTIHYP: multi-hypothesis reasoning in ordinary solving (owner / Astra PRIORITY 1). Development prototype; default
OFF: nothing runs unless `installed(...)` is entered.

Rei.solve accepts the FIRST visible fit. Offline (experiments/MULTIHYP/offline.py, dev 592 tasks): 5 of B1's 7 wrong
first fits had a correct alternative found by another strategy at the same budget, and the simplest fitting program
was correct in all 5 (0 breaks over 126 correct fits). All 5 were deduce's arbitrary threshold where a round one was
intended (52 vs 50). MULTIHYP:
  1. the first fit is the INCUMBENT;
  2. within the same allowance, independent strategies keep producing alternatives:
       - REI's other components run alone (deduce, bidir, REI-best), each on a slice of what remains;
       - CONST-1's constraint stage (rounder constants come first by description length);
       - HOLE-1-style constant re-solves of the incumbent (each constant re-derived from the visible data);
  3. hypotheses are deduplicated by behaviour on the visible plus REI-generated probe inputs (type-valid: numbers
     across and beyond the observed range, or values drawn from the observed elements for non-numeric sequences); at
     most MAX_HYP are kept. Probe outputs are never "known": probes only measure disagreement;
  4. the incumbent is returned unless another hypothesis earns a strictly better selection score:
       score = expanded nodes + CONST_W x (arbitrary constants: |n| >= 10 and not a multiple of 5) - AGREE_W x (number
               of other strategies producing the same behaviour)
     (smaller is better; ties keep the incumbent).
Recorded per solve (rei._multihyp_last and STATS): hypotheses with route, size, constants, behaviour group; probe
disagreement; whether the incumbent was replaced. The learned verifier (PRIORITY 3) can replace `score` later.
All work is charged under the solve's own allowance (rei/work.py): alternatives use the meter through the normal stages,
probe executions are metered kernel executions.
"""
from __future__ import annotations

import contextlib
import random
import sys

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402

SWITCHES = {'S': False}
MAX_HYP = 8
N_PROBES = 16
CONST_W = 3.0
AGREE_W = 2.0
ALT_SHARE = 1.0            # fraction of the remaining allowance alternatives may use
RESERVE = 0.05             # fraction of the allowance never touched by alternatives and selection (the incumbent is safe)
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
STATS = {'solves': 0, 'with_alternatives': 0, 'contested': 0, 'replaced': 0, 'hypotheses': 0}


def _clock():
    from rei import solver
    return solver.time.perf_counter()


def _par_searches():
    """native batched-search counters (rei.native_factorial.PAR_SEARCHES, as bench_mode records them), or None"""
    nf = sys.modules.get('rei.native_factorial')
    ps = getattr(nf, 'PAR_SEARCHES', None) if nf is not None else None
    return [ps[0], ps[1]] if ps is not None else None


def _now():
    """UNCHARGED time for MULTIHYP's own bookkeeping: the meter's virtual seconds in work mode (no clock-read charge),
    else the real clock. Before the base solve nothing may be charged, so the incumbent is found exactly as without
    MULTIHYP (P1 run 1: one charged read before the solve plus one after it cost S1-A-L1-12, solved at 99.6 %)."""
    from rei import solver
    t = solver.time
    m = getattr(t, '_m', None)
    if m is not None and getattr(t, '_v', False):
        return m.seconds()
    import time as _time
    return _time.perf_counter()


def _lower_limit(m, saved_limit, seconds):
    """Lower the work limit for alternatives and selection (5 % reserve). Returns False, leaving the limit unchanged,
    when there is no room left: then nothing more is charged and the incumbent is returned."""
    from rei import work
    if saved_limit is None:
        return True
    allow = round(seconds * work.SCALE)
    lowered = min(saved_limit, m.units() + int(ALT_SHARE * max(0, saved_limit - m.units()))) - int(RESERVE * allow)
    if m.units() >= lowered:
        return False
    m.limit = lowered
    return True


# ---- probes ----------------------------------------------------------------------------------------------------------
def probes(cases, n=N_PROBES, seed=0):
    """Type-valid generated inputs: numeric lists through rei.study.probe_inputs; other sequences from the observed
    elements (shuffled, resized); scalars around the observed values."""
    from rei import study
    xs = [c['input'] for c in cases]
    if all(isinstance(x, list) for x in xs):
        els = [v for x in xs for v in x]
        if els and all(type(v) in (int, float) for v in els):
            return study.probe_inputs(cases, n=n, seed=seed)
        if not els:
            return [[] for _ in range(2)]
        rng = random.Random(seed); lo = min(len(x) for x in xs); hi = max(len(x) for x in xs) + 2
        return [[rng.choice(els) for _ in range(rng.randint(max(0, lo - 1), hi))] for _ in range(n)]
    if all(type(x) is int for x in xs):
        rng = random.Random(seed); lo, hi = min(xs), max(xs); sp = max(10, hi - lo)
        return [rng.randint(lo - sp, hi + 2 * sp) for _ in range(n)]
    return []


# ---- scoring ---------------------------------------------------------------------------------------------------------
def arbitrary_constants(p):
    from rei.const1 import sizes
    return sum(1 for v in sizes(p)['constants'] if abs(v) >= 10 and v % 5)


def size_of(p):
    from rei.const1 import sizes
    return sizes(p)['expanded_nodes']


def score(h, agree):
    return size_of(h['program']) + CONST_W * arbitrary_constants(h['program']) - AGREE_W * (agree - 1)


# ---- hypothesis collection -------------------------------------------------------------------------------------------
def _own_runner(p):
    def run(x):
        from rei.solver import ab_ctx
        from rei import const1
        # CONST-1 literals (c_<n>) exist only while a program containing them runs (const1.literals_installed); without
        # this every literal hypothesis behaved as errors here, even on its own visible cases (found by P3, 2026-12-21)
        with ab_ctx(), const1.literals_installed(const1.literals_in(p)):
            return cosmos.execute(p, x, {})
    return run


def _peer_runner(rei, peer, p):
    from exnihilo import reasoning
    return reasoning.executor(peer, rei.g, p)


def _runner(rei, via, p):
    if via in ('deduce', 'bidir', 'const1', 'mh-const', 'compose1', 'abstract1', 'transfer0', 'recall', 'taught', 'argcompose', None):
        return _own_runner(p)
    return _peer_runner(rei, via, p)


def alternatives(rei, task, deadline, offer, real_solve, incumbent):
    """Alternatives within the remaining allowance: other components alone, CONST-1 constraint stage, constant
    re-solves of the incumbent. Returns [(program, via, runner)]."""
    out = []
    comps = [c for c in ('deduce', 'bidir', 'reibest') if c in rei.components]
    inc_via = incumbent['via']
    inc_comp = inc_via if inc_via in ('deduce', 'bidir') else 'reibest'
    # cheap first: constant re-solves and the CONST-1 constraint stage
    try:
        from rei import const1
        sw = dict(const1.SWITCHES); const1.SWITCHES.update(S=True, A=False, B=True, C=True)
        try:
            left = deadline - _clock()
            if left > 0:
                p = const1.stage(rei, {'cases': task['cases']}, min(left, 0.1 * left + 0.05), [])
                if p is not None:
                    out.append((p, 'mh-const', _own_runner(p)))
        finally:
            const1.SWITCHES.clear(); const1.SWITCHES.update(sw)
    except ImportError:
        pass
    try:
        from rei import hole1
        from rei.solver import ab_ctx
        with ab_ctx():
            for variant in hole1.punch(incumbent['program']):
                if [k for k, _ in variant] != ['int'] or _clock() > deadline:
                    continue
                k, path = variant[0]
                for v in hole1.solve_int(incumbent['program'], path, task, deadline):
                    q = hole1._put(incumbent['program'], path, v)
                    if dump(q) != dump(incumbent['program']) and hole1._fits(q, task['cases']):
                        out.append((q, 'mh-const', _own_runner(q)))
                    if _clock() > deadline:
                        break
    except ImportError:
        pass
    # independent components, each alone on a slice of what remains
    others = [c for c in comps if c != inc_comp] + [inc_comp]
    for i, c in enumerate(others):
        left = deadline - _clock()
        if left <= 0 or len(out) >= MAX_HYP:
            break
        slice_ = left / (len(others) - i)
        keep = rei.components
        rei.components = (c,)
        try:
            r = real_solve(rei, task, slice_, offer)
        finally:
            rei.components = keep
        if r.get('program') is not None:
            out.append((r['program'], r['via'], _runner(rei, r['via'], r['program'])))
    return out


def select(rei, task, incumbent, alts):
    """(chosen hypothesis, record). Hypotheses deduplicated by behaviour on visible + probe inputs."""
    hs = [{'program': incumbent['program'], 'via': incumbent['via'], 'run': incumbent['run'], 'incumbent': True}]
    seen = {dump(incumbent['program'])}
    for p, via, run in alts:
        if dump(p) in seen or len(hs) >= MAX_HYP:
            continue
        seen.add(dump(p)); hs.append({'program': p, 'via': via, 'run': run, 'incumbent': False})
    xs = [c['input'] for c in task['cases']] + probes(task['cases'])
    groups = {}
    for h in hs:
        beh = []
        for x in xs:
            try:
                beh.append(dump(h['run'](x)))
            except ERR:
                beh.append('err')
            except Exception:  # noqa: BLE001  (an undefined output is a behaviour too)
                beh.append('err')
        h['beh'] = tuple(beh)
        groups.setdefault(h['beh'], []).append(h)
    for h in hs:
        h['agree'] = len({g['via'] for g in groups[h['beh']]})
        h['score'] = score(h, h['agree'])
    inc = hs[0]
    best = min(hs, key=lambda h: (h['score'], not h['incumbent'], size_of(h['program']), dump(h['program'])))
    chosen = best if best['score'] < inc['score'] else inc
    npro = len(xs) - len(task['cases'])
    dis = (sum(len({h['beh'][j] for h in hs}) > 1 for j in range(len(task['cases']), len(xs))) / npro) if npro else 0.0
    rec = {'hypotheses': [{'via': h['via'], 'size': size_of(h['program']), 'arbitrary_constants': arbitrary_constants(h['program']),
                           'agree': h['agree'], 'score': round(h['score'], 3), 'incumbent': h['incumbent'],
                           'program': dump(h['program'])} for h in hs],
           'groups': len(groups), 'disagreement': round(dis, 3), 'replaced': chosen is not inc,
           'chosen_via': chosen['via']}
    return chosen, rec



# ======================================================================================================================
# MH2 (P1 candidates, 2026-12-21; Astra's audit of MH1): genuinely different explanations.
#   MH1 capped 8 SYNTACTICALLY distinct programs before behavioural grouping and tried constant substitutions before
#   independent strategies, so behaviourally identical constant variants could crowd out a different explanation.
#   MH2: (1) candidate sources with reserved, reclaimable opportunities; (2) behavioural grouping (visible + probe
#   inputs; the simplest program represents its group; source agreement recorded) BEFORE the final cap; (3) conditional
#   synthesis and composition as explicit sources, structural sources first, and extra structural search when the
#   incumbent uses several arbitrary constants; (4) probes aimed at disagreements; (5) the incumbent is kept on timeout
#   or without a clearly better candidate (no abstention); (6) per-task records (candidates, distinct syntax, distinct
#   behaviours, sources, selection change). Hidden information never enters selection: harnesses may judge the kept
#   groups' programs AFTER the solve (the candidate-set oracle ceiling, counts only).
# ======================================================================================================================
MH2_SOURCES = (('backward', 2), ('decompose', 2), ('conditional', 2), ('composition', 2), ('constants', 1), ('neural', 2))
MAX_GROUPS = 8
MARGIN = 1.0               # a candidate must beat the incumbent's score by at least this much
N_PROBES2 = 32
MH2_STATS = {'solves': 0, 'replaced': 0, 'contested': 0, 'candidates': 0, 'groups': 0, 'kept': 0, 'exhausted': 0}


def _consts_in(programs):
    from rei.const1 import sizes
    out = set()
    for p in programs:
        try:
            out |= set(sizes(p)['constants'])
        except Exception:  # noqa: BLE001
            pass
    return sorted(out)


def probes2(cases, programs=(), n=N_PROBES2, seed=0):
    """Type-valid inputs aimed at disagreements: empty and singleton inputs, duplicates, reversed order, negatives,
    boundaries around the candidates' constants (both sides of every threshold: unexercised branches), repeated
    transitions, and for text: length and character-class variants; then REI's random probes. Outputs never known."""
    xs = [c['input'] for c in cases]
    out, seen = [], set()

    def add(v):
        try:
            k = dump(v)
        except Exception:  # noqa: BLE001
            return
        if k not in seen and k not in {dump(x) for x in xs}:
            seen.add(k); out.append(v)
    if all(isinstance(x, list) for x in xs):
        els = [v for x in xs for v in x]
        nums = bool(els) and all(type(v) in (int, float) for v in els)
        strs = bool(els) and all(isinstance(v, str) for v in els)
        add([])
        for v in els[:3]:
            add([v])
        for x in xs:
            if x:
                add(x[::-1]); add(x + x[:1]); add([x[0]] * len(x)); add(x[:1] * 2 + x[1:])
                add([b for a in x for b in (a, a)][:max(len(x) + 2, 4)])          # repeated transitions
                if nums:
                    add([-v for v in x])
        if nums:
            for c in _consts_in(programs)[:6]:
                base = xs[0] if xs[0] else [0]
                add([c - 1, c, c + 1] + base[:2]); add([c + 1, c - 1])
        if strs:
            pool = sorted(set(els))
            add(pool[::-1]); add([v.upper() if hasattr(v, 'upper') else v for v in xs[0]])
            add(xs[0] + ['0', ' ']); add(['A', 'a', '1', ' '][:max(1, len(xs[0]))])
    elif all(isinstance(x, str) for x in xs):
        for x in xs:
            add(''); add(x[:1]); add(x[::-1]); add(x + x[:1]); add(x.upper()); add(x + ' 0A')
    elif all(type(x) is int for x in xs):
        for c in _consts_in(programs)[:6] + [0, 1, -1]:
            add(c - 1); add(c); add(c + 1)
    out += [v for v in probes(cases, n=max(0, n - len(out)), seed=seed) if dump(v) not in seen]
    return out[:n]


def _component_run(rei, task, seconds, offer, real_solve, comps):
    """One of REI's components alone (stage wrappers bypassed): (program, via) or (None, None)."""
    from rei import compose1, const1
    keep = rei.components
    old = const1.SKIP[0], compose1.SKIP[0]
    const1.SKIP[0] = compose1.SKIP[0] = True
    rei.components = tuple(comps)
    try:
        r = real_solve(rei, task, seconds, offer)
    finally:
        rei.components = keep
        const1.SKIP[0], compose1.SKIP[0] = old
    return (r.get('program'), r.get('via')) if r.get('program') is not None else (None, None)


def collect_mh2(rei, task, deadline, offer, real_solve, inc):
    """Candidates from every source, structural sources first; each source gets an equal share of what remains when
    it starts (unused time passes on). Returns ([candidate dicts], {source: status})."""
    from rei import work
    cands, status = [], {}
    many_consts = arbitrary_constants(inc['program']) >= 2
    order = ['backward', 'decompose', 'conditional', 'composition', 'constants', 'neural']

    def add(p, via, source):
        if p is not None:
            cands.append({'program': p, 'via': via, 'source': source, 'run': _runner(rei, via, p)})

    for i, src in enumerate(order):
        left = deadline - _clock()
        n_left = len(order) - i
        if left <= 0:
            status[src] = 'no time'; continue
        slice_ = left / n_left
        if src == 'constants' and many_consts:
            slice_ = min(slice_, 0.1 * left)          # several arbitrary constants: favour structural explanations
        n0 = len(cands)
        try:
            if src == 'backward':
                add(*_component_run(rei, task, slice_, offer, real_solve, ('bidir',)), src)
            elif src == 'decompose':
                add(*_component_run(rei, task, slice_ / 2, offer, real_solve, ('reibest',)), src)
                add(*_component_run(rei, task, slice_ / 2, offer, real_solve, ('deduce',)), src)
            elif src == 'conditional':
                for modname in ('induce_cond', 'cover'):
                    try:
                        mod = __import__('rei.' + modname, fromlist=['installed'])
                    except ImportError:
                        continue
                    with mod.installed():
                        add(*_component_run(rei, task, slice_ / 2, offer, real_solve, ('deduce',)), src)
            elif src == 'composition':
                from rei import compose1
                excl = set(compose1.EXCLUDE)
                try:
                    for _ in range(2):
                        p = compose1.stage(rei, {'cases': task['cases']}, slice_ / 2, offer)
                        if p is None:
                            break
                        add(p, 'compose1', src); compose1.EXCLUDE.add(dump(p))
                finally:
                    compose1.EXCLUDE.clear(); compose1.EXCLUDE.update(excl)
            elif src == 'constants':
                for p, via, run in alternatives_constants(rei, task, _clock() + slice_, inc):
                    cands.append({'program': p, 'via': via, 'source': src, 'run': run})
            elif src == 'neural':
                status[src] = 'not available (reclaimed)'; continue
        except work.WorkExhausted:
            status[src] = 'exhausted'
            raise
        status[src] = len(cands) - n0
    return cands, status


def alternatives_constants(rei, task, deadline, incumbent):
    """MH1's constant alternatives (CONST-1 constraint stage, constant re-solves of the incumbent), as a source."""
    out = []
    try:
        from rei import const1
        sw = dict(const1.SWITCHES); const1.SWITCHES.update(S=True, A=False, B=True, C=True)
        try:
            left = deadline - _clock()
            if left > 0:
                p = const1.stage(rei, {'cases': task['cases']}, left / 2, [])
                if p is not None:
                    out.append((p, 'mh-const', _own_runner(p)))
        finally:
            const1.SWITCHES.clear(); const1.SWITCHES.update(sw)
    except ImportError:
        pass
    try:
        from rei import hole1
        from rei.solver import ab_ctx
        with ab_ctx():
            for variant in hole1.punch(incumbent['program']):
                if [k for k, _ in variant] != ['int'] or _clock() > deadline:
                    continue
                k, path = variant[0]
                for v in hole1.solve_int(incumbent['program'], path, task, deadline):
                    q = hole1._put(incumbent['program'], path, v)
                    if dump(q) != dump(incumbent['program']) and hole1._fits(q, task['cases']):
                        out.append((q, 'mh-const', _own_runner(q)))
                    if _clock() > deadline:
                        break
    except ImportError:
        pass
    return out


def group_mh2(task, inc, cands):
    """Behavioural groups over the incumbent + candidates (visible inputs + probes2): [group dicts], probe count."""
    allc = [dict(inc, source='incumbent', incumbent=True)] + [dict(c, incumbent=False) for c in cands]
    xs = [c['input'] for c in task['cases']] + probes2(task['cases'], [c['program'] for c in allc])
    groups = {}
    for c in allc:
        beh = []
        for x in xs:
            try:
                beh.append(dump(c['run'](x)))
            except Exception:  # noqa: BLE001  (an undefined output is a behaviour too)
                beh.append('err')
        c['beh'] = tuple(beh)
        g = groups.setdefault(c['beh'], {'members': [], 'sources': set(), 'first_source': c['source']})
        g['members'].append(c); g['sources'].add(c['source'])
    out = []
    for beh, g in groups.items():
        rep = min(g['members'], key=lambda c: (size_of(c['program']) + CONST_W * arbitrary_constants(c['program']),
                                                not c['incumbent'], dump(c['program'])))
        inc_member = next((c for c in g['members'] if c['incumbent']), None)
        out.append({'beh': beh, 'rep': inc_member if inc_member is not None else rep, 'simplest': rep,
                    'sources': sorted(g['sources']), 'first_source': g['first_source'], 'incumbent': inc_member is not None,
                    'syntax': len({dump(c['program']) for c in g['members']})})
    return out, len(xs) - len(task['cases'])


def cap_mh2(groups):
    """Keep at most MAX_GROUPS behaviour groups: the incumbent's, then each source's reserved slots (in source order,
    simplest first), then the rest by simplicity (unused reservations are reclaimed)."""
    key = lambda g: (size_of(g['simplest']['program']) + CONST_W * arbitrary_constants(g['simplest']['program']), dump(g['simplest']['program']))
    kept = [g for g in groups if g['incumbent']]
    rest = sorted([g for g in groups if not g['incumbent']], key=key)
    for src, slots in MH2_SOURCES:
        mine = [g for g in rest if g['first_source'] == src][:slots]
        for g in mine:
            if len(kept) < MAX_GROUPS:
                kept.append(g); rest.remove(g)
    for g in rest:
        if len(kept) < MAX_GROUPS:
            kept.append(g)
    return kept


def score_group(g):
    """Occam: the group's simplest program, arbitrary constants, agreement of independent sources."""
    p = g['simplest']['program']
    return size_of(p) + CONST_W * arbitrary_constants(p) - AGREE_W * (len(g['sources']) - 1)


def select_mh2(rei, task, inc, groups, selector='occam'):
    kept = cap_mh2(groups)
    inc_g = next(g for g in kept if g['incumbent'])
    for g in kept:
        g['score'] = score_group(g)
    chosen_g = inc_g
    vrec = None
    if selector == 'verifier':
        try:
            from rei import verifier
            others = [g for g in kept if g is not inc_g]
            ch, vrec = verifier.select(rei, task, {'program': inc['program'], 'via': inc['via'], 'run': inc['run']},
                                       [(g['simplest']['program'], g['simplest']['via'], g['simplest']['run']) for g in others])
            if vrec.get('replaced'):                       # rerank only: an abstention keeps the incumbent
                chosen_g = next((g for g in others if dump(g['simplest']['program']) == dump(ch['program'])), inc_g)
        except ImportError:
            vrec = {'note': 'verifier unavailable: Occam used'}
            selector = 'occam'
    if selector == 'occam':
        best = min(kept, key=lambda g: (g['score'], not g['incumbent'], size_of(g['simplest']['program']), dump(g['simplest']['program'])))
        if best is not inc_g and best['score'] + MARGIN <= inc_g['score']:
            chosen_g = best
    chosen = chosen_g['rep'] if chosen_g is inc_g else chosen_g['simplest']
    return chosen, chosen_g, kept, vrec


def record_mh2(inc, cands, groups, kept, chosen_g, status, n_probes, selector, vrec):
    return {'version': 'mh2', 'selector': selector, 'candidates': 1 + len(cands),
            'distinct_syntax': len({dump(inc['program'])} | {dump(c['program']) for c in cands}),
            'distinct_behaviours': len(groups), 'kept_groups': len(kept), 'dropped_groups': len(groups) - len(kept),
            'probes': n_probes, 'sources': status, 'replaced': not chosen_g['incumbent'],
            'chosen_sources': chosen_g['sources'], 'verifier': vrec and {k: vrec.get(k) for k in ('replaced', 'abstain', 'verifier', 'note')},
            'groups': [{'sources': g['sources'], 'first_source': g['first_source'], 'syntax': g['syntax'],
                        'size': size_of(g['simplest']['program']), 'arbitrary_constants': arbitrary_constants(g['simplest']['program']),
                        'score': round(g.get('score', score_group(g)), 3), 'incumbent': g['incumbent'],
                        'program': dump(g['simplest']['program'])} for g in kept],
            '_runs': [(dump(g['simplest']['program']), g['simplest']['run']) for g in groups]}   # harness-only (oracle)


# ---- integration -----------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def installed(S=False, alt_share=None, version='mh1', selector='occam', policy=None):
    """Switch MULTIHYP on for the block. S False: nothing is patched. version 'mh1' (092b679 behaviour) or 'mh2' (P1
    candidates); selector 'occam' or 'verifier' (MH2 only: rei/verifier.py reranks the kept groups, never abstains)."""
    global ALT_SHARE
    from rei import solver
    old = dict(SWITCHES), ALT_SHARE
    SWITCHES.update(S=S, version=version, selector=selector, policy=policy)   # rei/portfolio.py reads version and selector
    # policy (META-1 Stage C, rei/meta1.py): a model file; MH2 then runs only when the learned policy says so
    if alt_share is not None:
        ALT_SHARE = alt_share
    saved = []
    if S:
        real_solve = solver.Rei._solve

        def _solve(self, task, seconds, offer=None):
            t0 = _now(); deadline = t0 + seconds          # uncharged: the base solve is charged exactly as without MULTIHYP
            ps0 = _par_searches() if SWITCHES.get('policy') else None
            r = real_solve(self, task, seconds, offer)
            if r.get('portfolio_selected'):              # rei/portfolio.py already selected among all members' fits
                return {k: v for k, v in r.items() if k != 'portfolio_selected'}
            STATS['solves'] += 1
            self._multihyp_last = None
            if r.get('program') is None:
                return r
            inc = {'program': r['program'], 'via': r['via'], 'run': _runner(self, r['via'], r['program'])}
            # Alternatives and selection run under a LOWER work limit than the solve's own, so exhausting it can never
            # discard the incumbent (work_mode's strict allowance rejects a solve whose charges cross its limit).
            from rei import work
            m = work.active(); saved_limit = m.limit if m is not None else None
            if version == 'mh2':
                return _solve_mh2(self, task, seconds, offer, r, inc, m, saved_limit, deadline, t0, ps0)
            alts, chosen, rec = [], None, None
            if not _lower_limit(m, saved_limit, seconds) or deadline - _now() - RESERVE * seconds <= 0:
                self._multihyp_last = {'hypotheses': [], 'groups': 0, 'disagreement': None, 'replaced': False,
                                       'chosen_via': inc['via'], 'note': 'no room'}
                return r                                     # no room for alternatives: the incumbent, nothing charged
            try:
                left = deadline - _now() - RESERVE * seconds
                if left > 0:
                    try:
                        alts = alternatives(self, task, _clock() + ALT_SHARE * left, offer, real_solve, inc)
                    except work.WorkExhausted:
                        pass
                try:
                    chosen, rec = select(self, task, inc, alts)
                except work.WorkExhausted:
                    chosen, rec = None, None
            finally:
                if m is not None:
                    m.limit = saved_limit
            if rec is None:                                  # selection could not finish: keep the incumbent
                self._multihyp_last = {'hypotheses': [], 'groups': 0, 'disagreement': None, 'replaced': False,
                                       'chosen_via': inc['via'], 'note': 'selection exhausted'}
                return r
            self._multihyp_last = rec
            STATS['hypotheses'] += len(rec['hypotheses'])
            STATS['with_alternatives'] += len(rec['hypotheses']) > 1
            STATS['contested'] += rec['groups'] > 1
            if not rec['replaced']:
                return r
            STATS['replaced'] += 1
            p, run = chosen['program'], chosen['run']

            def ok(cases, run=run):
                try:
                    return all(dump(run(c['input'])) == dump(c['output']) for c in cases)
                except Exception:  # noqa: BLE001
                    return False
            return {'program': p, 'via': 'multihyp:' + str(chosen['via']), 'ok': ok}
        def _solve_mh2(self, task, seconds, offer, r, inc, m, saved_limit, deadline, t0=None, ps0=None):
            from rei import work
            MH2_STATS['solves'] += 1
            if SWITCHES.get('policy'):                     # META-1 Stage C: run MH2 only if its predicted increment pays
                from rei import meta1                      # for its cost (uncharged arithmetic; decision-time information)
                if m is not None and saved_limit is not None:
                    allow = round(seconds * meta1.SCALE)
                    used = (m.units() - (saved_limit - allow)) / allow if allow else 0.0
                else:                                      # wall budget: the elapsed fraction
                    used = (_now() - t0) / seconds if (t0 is not None and seconds) else 0.0
                sr = sys.modules.get('rei.sm_router'); reason = ((getattr(sr, 'LAST', None) or {}).get('reason') if sr else None)
                ps1 = _par_searches()
                ps = [ps1[0] - ps0[0], ps1[1] - ps0[1]] if (ps0 is not None and ps1 is not None) else None
                if not meta1.decide({'cases': task['cases']}, used, reason not in (None, '', 'not routed'), ps,
                                    r.get('program'), r.get('via'), SWITCHES['policy']):
                    if m is not None:
                        m.limit = saved_limit
                    if meta1.BANK_ON[0]:                   # the default's per-Rei work bank (PREREG3): bank part of what MH2 left
                        if m is not None and saved_limit is not None:
                            meta1.deposit(self, saved_limit - m.units(), seconds, 'units')
                        else:
                            meta1.deposit(self, deadline - _now(), seconds, 'seconds')
                    self._multihyp_last = {'version': 'mh2', 'note': 'policy skip', 'replaced': False, 'candidates': 1,
                                           'sources': {}, '_runs': [], 'policy': dict(meta1.LAST or {})}
                    MH2_STATS['policy_skips'] = MH2_STATS.get('policy_skips', 0) + 1
                    return r                               # the incumbent; the unspent work is not charged
            cands, status, rec, chosen = [], {}, None, None
            if not _lower_limit(m, saved_limit, seconds) or deadline - _now() - RESERVE * seconds <= 0:
                self._multihyp_last = {'version': 'mh2', 'note': 'no room', 'replaced': False, 'candidates': 1,
                                       'sources': {}, '_runs': []}
                MH2_STATS['no_room'] = MH2_STATS.get('no_room', 0) + 1
                return r                                     # no room for alternatives: the incumbent, nothing charged
            try:
                left = deadline - _now() - RESERVE * seconds
                if left > 0:
                    try:
                        cands, status = collect_mh2(self, task, _clock() + ALT_SHARE * left, offer, real_solve, inc)
                    except work.WorkExhausted:
                        status = dict(status, note='alternatives exhausted'); MH2_STATS['exhausted'] += 1
                try:
                    groups, npro = group_mh2(task, inc, cands)
                    chosen, chosen_g, kept, vrec = select_mh2(self, task, inc, groups, selector)
                    rec = record_mh2(inc, cands, groups, kept, chosen_g, status, npro, selector, vrec)
                except work.WorkExhausted:
                    rec = None
            finally:
                if m is not None:
                    m.limit = saved_limit
            if rec is None:                                  # incumbent preserved on timeout
                self._multihyp_last = {'version': 'mh2', 'note': 'selection exhausted', 'replaced': False,
                                       'candidates': 1 + len(cands), 'sources': status, '_runs': []}
                MH2_STATS['exhausted'] += 1
                return r
            self._multihyp_last = rec
            MH2_STATS['candidates'] += rec['candidates']; MH2_STATS['groups'] += rec['distinct_behaviours']
            MH2_STATS['kept'] += rec['kept_groups']; MH2_STATS['contested'] += rec['distinct_behaviours'] > 1
            if not rec['replaced']:
                return r
            MH2_STATS['replaced'] += 1
            run = chosen['run']

            def ok(cases, run=run):
                try:
                    return all(dump(run(c['input'])) == dump(c['output']) for c in cases)
                except Exception:  # noqa: BLE001
                    return False
            return {'program': chosen['program'], 'via': 'multihyp:' + str(chosen['via']), 'ok': ok}
        saved.append((solver.Rei, '_solve', real_solve)); solver.Rei._solve = _solve
    try:
        yield
    finally:
        for obj, attr, val in reversed(saved):
            setattr(obj, attr, val)
        SWITCHES.clear(); SWITCHES.update(old[0]); ALT_SHARE = old[1]


class plugin:
    """cross1 plugin (NAME=rei.multihyp:plugin): switches MULTIHYP on; stats() = solves, with_alternatives, contested,
    replaced, hypotheses."""

    def __init__(self, alt_share=None):
        self._cm = installed(S=True, alt_share=alt_share)

    def __enter__(self):
        for k in STATS:
            STATS[k] = 0
        return self._cm.__enter__()

    def __exit__(self, *exc):
        return self._cm.__exit__(*exc)

    def stats(self):
        return dict(STATS)


def member(task_visible, snapshot, meter, cancel=None, seconds=10.0):
    """PARALLEL-B member: solve `task_visible` (visible cases only) from `snapshot` (a Rei object or its pickle bytes)
    under `meter` (a rei.work.Meter) with MULTIHYP on; `cancel()` is consulted before the alternatives phase. Returns a
    Candidate dict: program, via, ok-free fields only (picklable), score record."""
    import pickle
    from rei import work
    from rei.solver import language
    rei = pickle.loads(snapshot) if isinstance(snapshot, (bytes, bytearray)) else snapshot
    share = 0.0 if (cancel is not None and cancel()) else None
    with language(), installed(S=True, alt_share=share), work.work_mode(meter), rei.exam():
        r = rei.solve({'cases': task_visible['cases']}, seconds)
    rec = getattr(rei, '_multihyp_last', None)
    return {'program': r.get('program'), 'via': r.get('via'), 'multihyp': rec,
            'units': meter.solves[-1].get('units') if meter.solves else None}
