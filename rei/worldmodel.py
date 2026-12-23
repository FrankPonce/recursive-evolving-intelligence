"""WORLD-1: executable world models learned from experience, and ACTIVE-1: experiment selection by hypothesis
disagreement (COGNITION-1 / EDEN-0 directive, 2026-12-21; refs: WorldCoder arXiv 2402.12275, AALpy). Environment-
independent: typed observations in, actions out. REI never sees an environment's code, rules or private state; it sees
only observations, available actions and outcomes.

Observation type (the "grid agent" type; any environment that emits it can be modelled):
    {'agent': [x, y], 'grid': [[int]] (rows y, columns x), 'scalars': [int, ...]}
Transition record: Transition(before, action, after, outcome) with outcome a dict of small ints.

Representation prior for this observation type (stated plainly; it is NOT a puzzle strategy): an action's effect on the
agent is a displacement that depends on the action, gated by the context of the cell it would enter; scalars and grid
cells change as functions of the context the agent ends up in. Every component below is an executable REI program
synthesized from rows of real experience by REI's shared synthesizers (LANG-2b synthesize, COND-1, COVER/COVER-4):
    disp_x(a), disp_y(a)               rows from transitions in which the agent moved (observed displacement)
    gate(ct)                           ct = cell code at agent + disp(a) (-1 off the grid): did the agent move?
    scalar_k(s_k, cp, mv)              cp = code (before) at the agent's resulting cell, mv = moved
    cell(v, s'_0..)                    every cell's new code from its old code and the new scalars (layout-independent:
                                       codes that never change map to themselves; learned over all cells, deduplicated)
    goal(cp)                           the outcome
Competing hypotheses: each component keeps the DISTINCT consistent programs the synthesizers produce (deterministic
world: a hypothesis is eliminated at its first contradiction; when none is left, the component is resynthesized from
all rows, a REVISION). Prediction uses the first surviving hypothesis; disagreement among survivors drives ACTIVE-1.
All learning runs under a work meter with virtual-time deadlines, so a run is deterministic and its work is accounted.
"""
from __future__ import annotations

import contextlib
import json
import math
from collections import deque
from dataclasses import dataclass, field

X = ['input']
SYNTH_SECONDS = 3.0      # virtual seconds per synthesizer call
REFRESH_EVERY = 6        # new rows after which a component with one survivor gets fresh competitors


@dataclass
class Transition:
    before: dict
    action: int
    after: dict
    outcome: dict


def _code(obs, x, y):
    g = obs['grid']
    return g[y][x] if 0 <= y < len(g) and 0 <= x < len(g[0]) else -1


def _term(i, n):
    from rei.deduce import K
    return ['d_head', X] if i == 0 else (['d_last', X] if i == n - 1 else ['d_nth', X, K(i)])


class Component:
    """One learned transition component: named input variables -> one integer target; competing hypotheses."""

    def __init__(self, name, variables, default=None, synths=('lang', 'cond', 'cover', 'rank'), finite=None):
        self.name, self.vars = name, list(variables)
        self.synths = tuple(synths)     # which REI synthesizers propose hypotheses (categorical inputs: 'cover', 'rank')
        self.finite = finite            # None: detect the finite-table regime; True: always (each input row a table entry)
        self.priors = []                # schema templates [(name, program with holes ['?', kind, i])] (concept transfer)
        self.domain = {'code': set(), 'bit': {0, 1}}   # values a 'code' hole may take (codes observed anywhere)
        self.rows, self.targets = [], []
        self.hyps = []                  # REI programs over the input list [v_0, ..., v_n-1] (+ a padding slot)
        self.default = default          # a variable name whose value is predicted when nothing is learned yet
        self.log = []                   # ('revision' | 'eliminated' | 'learned', detail)
        self._since = 0

    def _input(self, row):
        return [row[v] for v in self.vars] + [0]        # padding: the last variable is never read by d_last

    def predict_all(self, row):
        from exnihilo.cosmos import execute
        out = []
        for h in self.hyps:
            try:
                out.append(execute(h, self._input(row), {}))
            except Exception:  # noqa: BLE001
                out.append(None)
        if not out and self.default is not None:
            out.append(row[self.default])
        return out

    def predict(self, row):
        p = self.predict_all(row)
        return p[0] if p else None

    def unseen(self, row):
        """Epistemic uncertainty (version-space view, as in active automata learning): this component never observed
        this exact input, so every hypothesis's value for it is a generalization, not evidence."""
        k = tuple(row[v] for v in self.vars)
        return all(tuple(r[v] for v in self.vars) != k for r in self.rows)

    def add(self, row, target):
        self.rows.append(dict(row)); self.targets.append(target); self._since += 1
        before = len(self.hyps)
        keep = []
        for h, p in zip(self.hyps, self.predict_all(row)):
            if p == target:
                keep.append(h)
        if len(keep) < before:
            self.log.append(('eliminated', f'{before - len(keep)} of {before} hypotheses contradicted by a new observation'))
        self.hyps = keep
        if not self.hyps:
            self.learn(revision=before > 0)
        elif len(self.hyps) == 1 and self._since >= REFRESH_EVERY:
            self.learn(revision=False, keep_first=True)

    def learn(self, revision=False, keep_first=False):
        from rei import induce as I, induce_cond as C, cover as V
        from exnihilo.cosmos import dump
        self._since = 0
        if not self.rows:
            return
        if self.priors and not keep_first:            # schema first: instantiate the learned templates over observed codes
            inst = self._instantiate()
            if inst:
                self.hyps = inst
                self.log.append(('reused', f'schema: {len(inst)} consistent instantiations of '
                                           f'{sorted({nm for nm, _ in self.priors})} from {len(self.rows)} rows'))
                return
            self.log.append(('schema_rejected', f'no instantiation of the schema fits {len(self.rows)} rows'))
        n = len(self.vars) + 1
        grammar = I.Grammar(variables=[(v, _term(i, n)) for i, v in enumerate(self.vars)],
                            constants=sorted({c for c in range(0, 11)} | {t for t in self.targets if isinstance(t, int)
                                                                          and -20 <= t <= 50}))
        found = list(self.hyps[:1]) if keep_first else []
        seen = {dump(h) for h in found}
        uniq_rows, uniq_t, keyset = [], [], {}
        for r, t in zip(self.rows, self.targets):
            k = tuple(r[v] for v in self.vars)
            if k in keyset:
                continue
            keyset[k] = t; uniq_rows.append(r); uniq_t.append(t)
        # finite-table regime (every input variable takes few values, as COVER-4 defines it): a single distinct row is a
        # legitimate leaf there (each code / action is its own table entry), so COVER's anti-memorization leaf minimum is
        # relaxed to 1 and its depth bound raised to 4 for world-model learning only (the benchmark default is untouched)
        finite = self.finite if self.finite is not None else \
            all(len({r[v] for r in uniq_rows}) <= V.FINITE_VALUES + 2 for v in self.vars)
        saved = (V.MIN_LEAF, V.MAX_DT_DEPTH)
        if finite:
            V.MIN_LEAF, V.MAX_DT_DEPTH = 1, 4
        try:
            cands = self._synthesize(uniq_rows, uniq_t, grammar)
        finally:
            V.MIN_LEAF, V.MAX_DT_DEPTH = saved
        for b in cands:
            if dump(b) in seen:
                continue
            if all(p == t for p, t in zip(self._eval(b, self.rows), self.targets)):
                seen.add(dump(b)); found.append(b)
        self.hyps = found
        self.log.append(('revision' if revision else 'learned', f'{len(found)} consistent hypotheses from {len(self.rows)} rows'))

    def _instantiate(self, cap=4000):
        """Programs from the schema templates with every hole filled from its domain, consistent with all rows."""
        import itertools
        from exnihilo.cosmos import dump
        out, seen = [], set()
        for name, tpl in self.priors:
            holes = []
            def scan(x):
                if isinstance(x, list) and len(x) == 3 and x[0] == '?':
                    if (x[1], x[2]) not in holes:
                        holes.append((x[1], x[2]))
                elif isinstance(x, list):
                    for y in x:
                        scan(y)
            scan(tpl)
            doms = [sorted(self.domain[k]) for k, _ in holes]
            for vals in itertools.islice(itertools.product(*doms), cap):
                env = dict(zip(holes, vals))
                def fill(x):
                    if isinstance(x, list) and len(x) == 3 and x[0] == '?':
                        return _const(env[(x[1], x[2])])
                    return [fill(y) for y in x] if isinstance(x, list) else x
                prog = fill(tpl); d = dump(prog)
                if d in seen:
                    continue
                if all(p == t for p, t in zip(self._eval(prog, self.rows), self.targets)):
                    seen.add(d); out.append(prog)
        return out

    def _synthesize(self, uniq_rows, uniq_t, grammar):
        from rei import induce as I, induce_cond as C, cover as V
        if len(set(uniq_t)) == 1:                       # a constant component: LANG-2b never returns bare constants
            from rei.deduce import K
            cands = [K(uniq_t[0])] if isinstance(uniq_t[0], int) and abs(uniq_t[0]) < 100 else []
        else:
            cands = []
            table = {'lang': (I._rei_original_synthesize if hasattr(I, '_rei_original_synthesize') else I.synthesize, None),
                     'cond': (C.synthesize, None), 'cover': (V.synthesize, None), 'rank': (V.synthesize, 'rank')}
            for synth, setup in (table[k] for k in self.synths):
                old = V.RANK
                try:
                    V.RANK = setup == 'rank'
                    b = synth(uniq_rows, uniq_t, grammar, I.Budget(deadline=I._clock() + SYNTH_SECONDS))
                except Exception:  # noqa: BLE001
                    b = None
                finally:
                    V.RANK = old
                if b is not None:
                    cands.append(b)
        return cands

    def _eval(self, h, rows):
        from exnihilo.cosmos import execute
        out = []
        for r in rows:
            try:
                out.append(execute(h, self._input(r), {}))
            except Exception:  # noqa: BLE001
                out.append(None)
        return out


class WorldModel:
    """A factored, executable transition model for grid-agent observations (see the module docstring)."""

    def __init__(self, n_actions, n_scalars, schema=None):
        self.A = n_actions
        self.dx = Component('disp_x', ['a'])
        self.dy = Component('disp_y', ['a'])
        self.gate = Component('gate', ['ct'])
        self.scal = [Component(f'scalar_{k}', [f's{k}', 'cp', 'mv'], default=f's{k}') for k in range(n_scalars)]
        self.cell = Component('cell', ['v'] + [f'n{k}' for k in range(n_scalars)], default='v')
        self.goal = Component('goal', ['cp'])
        self.dynamic = set()            # grid cells observed to change
        self.experience = []            # Transition records
        self.errors = []                # prediction-error records
        self.tried = set()              # (state key, action) pairs already executed (deterministic: no new information)
        self._cell_cache = {}
        self._cell_seen = set()
        self._gate_sig = ()
        self.schema = schema
        if schema:
            for comp, tpls in templates(schema, n_scalars).items():
                target = self.scal[tpls[0]] if comp == 'scal' else getattr(self, comp)
                target.priors = tpls[1] if comp == 'scal' else tpls

    def components(self):
        return [self.dx, self.dy, self.gate, *self.scal, self.cell, self.goal]

    # ---- features ---------------------------------------------------------------------------------------------------
    def _disp(self, a):
        px, py = self.dx.predict({'a': a}), self.dy.predict({'a': a})
        return (px, py) if px is not None and py is not None else None

    def predict(self, obs, a):
        """The predicted (next observation, outcome), or None where the model has no grounded hypothesis yet (an action
        whose displacement was never observed is not simulated: its displacement would be a pure generalization)."""
        d = self._disp(a)
        if d is None or self.dx.unseen({'a': a}):
            return None
        ax, ay = obs['agent']
        ct = _code(obs, ax + d[0], ay + d[1])
        mv = self.gate.predict({'ct': ct})
        if mv is None:
            return None
        nx, ny = (ax + d[0], ay + d[1]) if mv else (ax, ay)
        cp = _code(obs, nx, ny)
        s2 = []
        for k, c in enumerate(self.scal):
            v = c.predict({f's{k}': obs['scalars'][k], 'cp': cp, 'mv': mv})
            s2.append(obs['scalars'][k] if v is None else v)
        grid = [[self._cell_after(v, s2) for v in row] for row in obs['grid']]
        g = self.goal.predict({'cp': cp})
        return {'agent': [nx, ny], 'grid': grid, 'scalars': s2}, {'goal': 0 if g is None else g}

    def _cell_after(self, v, s2):
        key = (v, tuple(s2), id(self.cell.hyps[0]) if self.cell.hyps else None)
        r = self._cell_cache.get(key)
        if r is None:
            r = self.cell.predict({'v': v, **{f'n{k}': s2[k] for k in range(len(s2))}})
            r = v if r is None else r
            if len(self._cell_cache) > 20000:
                self._cell_cache.clear()
            self._cell_cache[key] = r
        return r

    def disagreement(self, obs, a):
        """ACTIVE-1 score of action a in obs: entropy of the competing hypotheses' predictions, summed over the
        components the action touches; an action whose displacement is still unknown scores as maximally uncertain."""
        def ent(vals):
            vals = [repr(v) for v in vals]
            if len(vals) <= 1:
                return 0.0
            n = len(vals); cnt = {}
            for v in vals:
                cnt[v] = cnt.get(v, 0) + 1
            return -sum(c / n * math.log2(c / n) for c in cnt.values())
        if (self._key(obs), a) in self.tried:
            return 0.0                                  # deterministic world: repeating an experiment teaches nothing
        e = ent(self.dx.predict_all({'a': a})) + ent(self.dy.predict_all({'a': a}))
        e += 1.0 if self.dx.unseen({'a': a}) else 0.0                 # this action's displacement never observed
        d = self._disp(a)
        if d is None:
            return 2.0
        ax, ay = obs['agent']
        ct = _code(obs, ax + d[0], ay + d[1])
        gp = self.gate.predict_all({'ct': ct})
        if not gp:
            return 1.5
        e += ent(gp) + (1.0 if self.gate.unseen({'ct': ct}) else 0.0)
        mv = gp[0]
        cp = _code(obs, *((ax + d[0], ay + d[1]) if mv else (ax, ay)))
        for k, c in enumerate(self.scal):
            row = {f's{k}': obs['scalars'][k], 'cp': cp, 'mv': mv}
            e += ent(c.predict_all(row)) + (0.5 if c.unseen(row) else 0.0)
        e += ent(self.goal.predict_all({'cp': cp})) + (0.5 if self.goal.unseen({'cp': cp}) else 0.0)
        return e

    def novelty(self, obs, a):
        """1 if the context this action would test was never experienced (count-based fallback when hypotheses agree)."""
        if (self._key(obs), a) in self.tried:
            return 0.0
        d = self._disp(a)
        if d is None:
            return 1.0
        ax, ay = obs['agent']
        ct = _code(obs, ax + d[0], ay + d[1])
        seen_ct = {r['ct'] for r in self.gate.rows}
        return 0.0 if ct in seen_ct else 1.0

    # ---- learning ---------------------------------------------------------------------------------------------------
    def observe(self, tr):
        """Learn from one real transition: prediction-error record, eliminations, revisions."""
        pred = self.predict(tr.before, tr.action)
        if pred is not None and (pred[0] != tr.after or pred[1].get('goal') != tr.outcome.get('goal')):
            self.errors.append({'step': len(self.experience), 'action': tr.action, 'predicted': pred[0]['agent'],
                                'actual': tr.after['agent'], 'predicted_scalars': pred[0]['scalars'],
                                'actual_scalars': tr.after['scalars']})
        self.experience.append(tr)
        self.tried.add((self._key(tr.before), tr.action))
        if self.schema:                                  # codes observed anywhere: the domain of the schema's code holes
            codes = {v for row in tr.before['grid'] for v in row} | {v for row in tr.after['grid'] for v in row}
            for c in self.components():
                c.domain['code'] |= codes
        b, a, af = tr.before, tr.action, tr.after
        (ax, ay), (bx, by) = b['agent'], af['agent']
        moved = int((bx, by) != (ax, ay))
        if moved:
            self.dx.add({'a': a}, bx - ax); self.dy.add({'a': a}, by - ay)
        # gate rows are labeled with a displacement, so only actions whose displacement was OBSERVED give evidence;
        # when the displacement model changes, the gate's rows are rebuilt from the stored experience (a revision)
        known = tuple((x, self._disp(x)) for x in range(self.A) if not self.dx.unseen({'a': x}))
        if known != self._gate_sig:
            self._gate_sig = known
            kd = dict(known)
            self.gate.rows, self.gate.targets, self.gate.hyps = [], [], []
            for t in self.experience:
                if t.action in kd and kd[t.action] is not None:
                    (tx, ty), d = t.before['agent'], kd[t.action]
                    self.gate.rows.append({'ct': _code(t.before, tx + d[0], ty + d[1])})
                    self.gate.targets.append(int(t.after['agent'] != t.before['agent']))
            self.gate.learn(revision=True)
            self.gate.log[-1] = ('revision', 'rebuilt from experience after a displacement change; ' + self.gate.log[-1][1])
        elif a in dict(known) and dict(known)[a] is not None:
            d = dict(known)[a]
            self.gate.add({'ct': _code(b, ax + d[0], ay + d[1])}, moved)
        cp = _code(b, bx, by)
        for k, c in enumerate(self.scal):
            c.add({f's{k}': b['scalars'][k], 'cp': cp, 'mv': moved}, af['scalars'][k])
        for y, row in enumerate(b['grid']):
            for x, v in enumerate(row):
                if af['grid'][y][x] != v:
                    self.dynamic.add((x, y))
                key = (v, tuple(af['scalars']), af['grid'][y][x])
                if key not in self._cell_seen:          # one row per distinct (old code, new scalars) -> new code
                    self._cell_seen.add(key)
                    self.cell.add({'v': v, **{f'n{k}': af['scalars'][k] for k in range(len(self.scal))}}, af['grid'][y][x])
        self.goal.add({'cp': cp}, tr.outcome.get('goal', 0))

    def rules(self):
        """The acquired rules: each component's current program (first surviving hypothesis) and its competitors."""
        from exnihilo.cosmos import dump
        return {c.name: {'program': dump(c.hyps[0]) if c.hyps else None, 'competitors': len(c.hyps),
                         'rows': len(c.rows), 'log': c.log[-4:]} for c in self.components()}

    # ---- simulation and planning (extends sm_plan: graph search over the LEARNED model, forward verification) ------
    def _key(self, obs):
        return (tuple(obs['agent']), tuple(obs['scalars']), tuple(tuple(r) for r in obs['grid']))

    def plan(self, obs, max_states=4000):
        """Breadth-first search over the learned model's predicted transitions to a state whose predicted outcome is
        goal = 1; returns (actions, predicted trajectory) or (None, None)."""
        start = self._key(obs)
        parent = {start: None}; q = deque([obs]); nodes = {start: obs}
        while q:
            o = q.popleft()
            for a in range(self.A):
                p = self.predict(o, a)
                if p is None:
                    continue
                o2, out = p
                k = self._key(o2)
                if out.get('goal'):                      # a goal outcome counts even in a visited state (e.g. the start)
                    acts, k2 = [a], self._key(o)
                    while parent[k2] is not None:
                        pk, pa = parent[k2]; acts.append(pa); k2 = pk
                    return acts[::-1], None
                if k in parent:
                    continue
                parent[k] = (self._key(o), a); nodes[k] = o2
                if len(parent) > max_states:
                    return None, None
                q.append(o2)
        return None, None

    def path_to_informative(self, obs, max_states=4000):
        """ACTIVE-1 navigation: BFS over the model to the nearest state where some action is informative (positive
        disagreement or novelty); returns the first action of that path, or None if nothing informative is reachable."""
        start = self._key(obs)
        parent = {start: None}; q = deque([(obs, None)])
        while q:
            o, first = q.popleft()
            for a in range(self.A):
                if self.disagreement(o, a) > 0 or self.novelty(o, a) > 0:
                    if first is not None:
                        return first
                p = self.predict(o, a)
                if p is None:
                    continue
                o2 = p[0]; k = self._key(o2)
                if k in parent:
                    continue
                parent[k] = 1
                if len(parent) > max_states:
                    return None
                q.append((o2, a if first is None else first))
        return None


def choose_action(model, obs, rng=None, mode='active'):
    """ACTIVE-1: the action maximizing hypothesis disagreement (+ novelty), ties to the smallest id; if every action
    from here is uninformative, the first step toward the nearest informative state; None if nothing is informative.
    mode 'random': a uniformly random action (the baseline)."""
    if mode == 'random':
        return rng.randrange(model.A)
    scores = [(model.disagreement(obs, a) + model.novelty(obs, a), -a) for a in range(model.A)]
    best = max(scores)
    if best[0] > 0:
        return -best[1]
    return model.path_to_informative(obs)


@contextlib.contextmanager
def learning_context():
    """REI's language and a work meter with a virtual clock (deterministic synthesis deadlines, accounted work)."""
    from rei import work as W
    from rei.solver import language, ab_ctx
    meter = W.Meter()
    with language(), ab_ctx(), W.work_mode(meter):
        yield meter


def pretty(program, names):
    """Infix text of a component program over its named input variables (for journals and the owner's page)."""
    if isinstance(program, str):
        program = json.loads(program)
    n = len(names) + 1
    BIN = {'add': '+', 'subtract': '-', 'd_mul': '*', 'd_fdiv': '//', 'd_mod': '%', 'd_gt': '>', 'equal': '==',
           'd_lt': '<', 'd_ge': '>=', 'd_le': '<='}

    def k(x):
        return isinstance(x, list) and len(x) == 2 and isinstance(x[0], str) and x[0].startswith('d_k') and x[1] == ['input']

    def val(x):
        if k(x):
            return int(x[0][3:])
        if isinstance(x, list) and x and x[0] in ('add', 'd_mul', 'subtract') and all(val(y) is not None for y in x[1:]):
            a, b = val(x[1]), val(x[2])
            return a + b if x[0] == 'add' else a * b if x[0] == 'd_mul' else a - b
        return None

    def go(x):
        v = val(x)
        if v is not None:
            return str(v)
        if not isinstance(x, list):
            return str(x)
        op, *args = x
        if op == 'd_head' and args == [['input']]:
            return names[0]
        if op == 'd_last' and args == [['input']]:
            return names[n - 2] if n - 2 < len(names) else 'pad'
        if op == 'd_nth' and args[0] == ['input'] and val(args[1]) is not None:
            i = val(args[1]); return names[i] if i < len(names) else 'pad'
        if op == 'd_ifn':
            return f'({go(args[1])} if {go(args[0])} else {go(args[2])})'
        if op in BIN and len(args) == 2:
            return f'({go(args[0])} {BIN[op]} {go(args[1])})'
        return f"{op}({', '.join(go(a) for a in args)})"
    return go(program)


# ---- concept transfer: a learned, typed relational schema (codes erased) and its templates ---------------------------
def _const(v):
    from rei.deduce import K
    return K(v) if v >= 0 else ['subtract', K(0), K(-v)]


def extract_schema(model, codes):
    """Abstract REI's own learned model of one world into typed relations, by probing its components over the codes it
    has seen (never the environment). Relation types are the factored model's own component types:
      enter_code_sets_state  entering one code (and only that code) changes state k by an operation table (s=0, s=1)
      state_swaps_codes      a state value turns cells of one code into another code, and the other value turns them back
      reach_code_goal        the goal outcome is 1 exactly when the agent is on one code
    Codes are erased: a relation keeps its type, the state index, the operation and which state value does what."""
    rel = []
    for k, c in enumerate(model.scal):
        trig = []
        for code in sorted(codes):
            outs = tuple(c.predict({f's{k}': s, 'cp': code, 'mv': 1}) for s in (0, 1))
            if outs != (0, 1) and None not in outs:
                trig.append(outs)
        if len(trig) == 1:
            rel.append({'relation': 'enter_code_sets_state', 'state': k, 'op': list(trig[0])})
    if model.scal:
        maps = {}
        for b in (0, 1):
            m = {}
            for v in sorted(codes):
                p = model.cell.predict({'v': v, **{f'n{k}': (b if k == 0 else 0) for k in range(len(model.scal))}})
                if p is not None and p != v:
                    m[v] = p
            maps[b] = m
        if len(maps[0]) == 1 and len(maps[1]) == 1:
            (a0, b0), = maps[0].items(); (a1, b1), = maps[1].items()
            if a0 == b1 and b0 == a1:
                rel.append({'relation': 'state_swaps_codes', 'state': 0})
    g = [code for code in sorted(codes) if model.goal.predict({'cp': code}) == 1]
    if len(g) == 1:
        rel.append({'relation': 'reach_code_goal'})
    return {'version': 1, 'relations': rel}


def templates(schema, n_scalars):
    """Component templates for a schema: programs over the component's variables with typed holes ['?', kind, i]."""
    from rei.deduce import K
    X = ['input']
    out = {}
    for r in schema['relations']:
        if r['relation'] == 'enter_code_sets_state' and r['state'] < n_scalars:
            s, cp, mv = _term(0, 4), _term(1, 4), _term(2, 4)
            def tpl(o0, o1):
                return ['d_ifn', ['equal', cp, ['?', 'code', 0]],
                        ['d_ifn', ['equal', mv, K(0)], s, ['d_ifn', ['equal', s, K(0)], o0, o1]], s]
            learned = tpl(K(r['op'][0]), K(r['op'][1]))                 # the operation as learned first,
            general = tpl(['?', 'bit', 1], ['?', 'bit', 2])            # then the operation as a hole (revision)
            out['scal'] = (r['state'], [('enter_code_sets_state', learned), ('enter_code_sets_state*', general)])
        elif r['relation'] == 'state_swaps_codes':
            n = 1 + n_scalars + 1
            v, n0 = _term(0, n), _term(1, n)
            out['cell'] = [('state_swaps_codes', ['d_ifn', ['equal', n0, ['?', 'bit', 0]],
                                                  ['d_ifn', ['equal', v, ['?', 'code', 1]], ['?', 'code', 2], v],
                                                  ['d_ifn', ['equal', v, ['?', 'code', 2]], ['?', 'code', 1], v]])]
        elif r['relation'] == 'reach_code_goal':
            out['goal'] = [('reach_code_goal', ['d_ifn', ['equal', _term(0, 2), ['?', 'code', 0]], K(1), K(0)])]
    return out
