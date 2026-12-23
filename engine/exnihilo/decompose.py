"""Goal-directed decomposition with dynamic body synthesis: reasoning peer decompose-v1 (docs/INVENTION_ENGINE.md 69.9).

Why (69.7): every higher-order call in REI takes its body from a fixed, task-independent pool, so a body missing from
the pool can never be used however simple the task; and the backward search inverts first-order operators only.

How, generic over the language (nothing names a task or a known failure):
1. Shared frontier: a typed forward search (scheduled-best's enumerator: row pools, strict-v1, folds, numeric) runs
   for a share of the budget. If it fits the task, done. Its levels are the table of list-valued subprograms E.
2. Goal decomposition from operator semantics, for each E in level order:
     list goal  y = map(F, E)      if |E(x)| = |y| and equal elements map to equal outputs: element spec e -> y_e
                y = filter(P, E)   if y is an order-preserving subsequence of E(x) with consistent keep/drop labels
     number goal y = head/last(map(F, E)): element spec from the first or last element
                 y = AGG(map(F, E)) or AGG(filter(P, E)) for AGG in sum, product, max, min, length: aggregate check
3. Dynamic body synthesis: element bodies are enumerated bottom-up over the ACTUAL element values of E on the task
   (observational equivalence on that domain, complete generation, semantic pruning), so the body search is exact for
   the task; streams are shared across subgoals with the same element domain.
Caps grow geometrically per (E, goal) in round-robin, so no single subgoal takes the budget.
"""
import json
import time

from . import cosmos, search
from .cosmos import IDENT, dump, execute

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
AGGS = {'sum': sum, 'length': len, 'd_max': max, 'd_min': min}


class _Deadline(Exception):
    pass


class _BodyEnum(search.Enumerator):
    """Element-function enumerator over a fixed domain of numbers; complete generation (the bare input may be the last
    argument), semantic pruning; yields each body with a NEW behaviour on the domain."""

    def _gen(self, r, lvl):
        yield from super()._gen(r, lvl)
        lv = self.levels[r]
        for op, (ins, o, _) in sorted(cosmos.OPS.items()):
            if len(ins) != 2 or ins[1] not in ('*', 'number'): continue
            rest = lvl - self.op_cost.get(op, 1)
            for p, k in lv.get(rest, []):
                if ins[0] in ('*', k): yield [op, p, list(IDENT)]

    def _observe(self, r, q, lvl, key): self._last = key


class BodyStream:
    """Lazily enumerated bodies over one domain; `bodies` grows as consumers ask for more (shared across subgoals)."""

    def __init__(self, domain, max_level=5):
        self.domain = list(domain); self.e = _BodyEnum({'e': {'train': self.domain, 'probe': self.domain[:3]}}, no_higher=True, prune='semantic')
        self.e.pools = {}; self.bodies = [(list(IDENT), list(self.domain))]; self.tried = 0; self.max_level = max_level
        self._it = self._walk()

    def _walk(self):
        for lvl in range(1, self.max_level + 1):
            for q in self.e._gen('e', lvl):
                n0 = len(self.e.seen['e']); self.e._last = None; self.tried += 1
                self.e._try('e', q, lvl)
                if len(self.e.seen['e']) > n0 and self.e._last is not None:
                    try: yield q, json.loads(self.e._last)
                    except ValueError: pass
                else: yield None

    def grow(self, cands, deadline):
        for _ in range(cands):
            if time.perf_counter() > deadline: raise _Deadline()
            try: item = next(self._it)
            except StopIteration: return False
            if item is not None: self.bodies.append(item)
        return True


def _vals(p, xs):
    out = []
    for x in xs:
        try: out.append(execute(p, x, {}))
        except ERR: return None
    return out


def _subseq_labels(y, e):
    """Keep/drop labels if y is an order-preserving subsequence of e (greedy), else None."""
    lab, j = [], 0
    for v in e:
        if j < len(y) and dump(v) == dump(y[j]): lab.append(True); j += 1
        else: lab.append(False)
    return lab if j == len(y) else None


class Goal:
    """One decomposition of the task through a list subprogram E: a check over body behaviours on E's element domain."""

    def __init__(self, kind, op, E, spec=None, agg=None):
        self.kind, self.op, self.E, self.spec, self.agg = kind, op, E, spec, agg; self.pos = 0; self.cap = 256

    def program(self, body):
        inner = [self.op, body, self.E]
        return inner if self.kind in ('map', 'filter') else ([self.agg, inner] if self.kind == 'agg' else [self.kind, inner])


def goals(E, ev, ys):
    """All decompositions of the goal through E (ev = E's value on each visible input; ys = outputs)."""
    out = []
    if not all(isinstance(v, list) and all(type(a) in (int, float) for a in v) for v in ev): return out
    if all(isinstance(y, list) for y in ys):
        if all(len(a) == len(y) for a, y in zip(ev, ys)):
            spec, ok = {}, True
            for a, y in zip(ev, ys):
                for u, w in zip(a, y):
                    if spec.setdefault(dump(u), dump(w)) != dump(w): ok = False
            if ok: out.append(Goal('map', 'h_map', E, spec=spec))
        labs = [_subseq_labels(y, a) for a, y in zip(ev, ys)]
        if all(l is not None for l in labs):
            spec, ok = {}, True
            for a, l in zip(ev, labs):
                for u, k in zip(a, l):
                    if spec.setdefault(dump(u), dump(k)) != dump(k): ok = False
            if ok and any(not k for l in labs for k in l): out.append(Goal('filter', 'h_filter', E, spec=spec))
    elif all(type(y) in (int, float) for y in ys):
        for end, pick in (('d_head', 0), ('d_last', -1)):
            if all(a for a in ev):
                spec, ok = {}, True
                for a, y in zip(ev, ys):
                    if spec.setdefault(dump(a[pick]), dump(y)) != dump(y): ok = False
                if ok: out.append(Goal(end, 'h_map', E, spec=spec))
        for agg in AGGS:
            for op in ('h_map', 'h_filter'):
                if agg == 'length' and op == 'h_map': continue
                out.append(Goal('agg', op, E, agg=agg))
    return out


def _check(goal, body_out, dom_index, ev, ys):
    """Does a body (its outputs on the domain) satisfy the goal?"""
    f = {k: body_out[i] for k, i in dom_index.items()}
    if goal.op == 'h_filter' and not all(type(v) is bool for v in body_out): return False
    if goal.op == 'h_map' and not all(type(v) in (int, float) and abs(v) <= 1e12 for v in body_out): return False
    if goal.spec is not None:
        return all(dump(f[k]) == w for k, w in goal.spec.items())
    try:
        for a, y in zip(ev, ys):
            vals = [f[dump(u)] for u in a]
            if goal.op == 'h_filter': vals = [u for u, k in zip(a, vals) if k]
            if (goal.agg in ('d_max', 'd_min') and not vals): return False
            if dump(AGGS[goal.agg](vals)) != dump(y): return False
        return True
    except ERR: return False


def synthesize(task, enum, deadline, max_subprograms=400, max_level=5):
    """Phase 2. enum: a forward enumerator whose levels hold candidate subprograms (row 't'). Returns a program or None."""
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    subs = []
    for lvl in sorted(enum.levels.get('t', {})):
        for q, k in enum.levels['t'][lvl]:
            if len(subs) >= max_subprograms: break
            subs.append(q)
    subs.insert(0, list(IDENT))
    streams, work = {}, []
    for rank, E in enumerate(subs):
        ev = _vals(E, xs)
        if ev is None: continue
        dom = sorted({dump(u) for a in ev if isinstance(a, list) for u in a}, key=lambda s: (len(s), s))
        if not dom or len(dom) > 400: continue
        for gl in goals(E, ev, ys):
            key = tuple(dom)
            if key not in streams: streams[key] = BodyStream([json.loads(d) for d in dom], max_level)
            gl.rank = rank; work.append((gl, streams[key], {d: i for i, d in enumerate(dom)}, ev))
    stats = {'subprograms': len(subs), 'goals': len(work), 'domains': len(streams)}
    # Levin-style schedule: in round r a goal through the k-th subprogram may have examined BASE * (2^(r - k/STEP) - 1)
    # bodies, so goals through smaller subprograms get exponentially more of the budget, and every goal is reached.
    BASE, STEP = 64, 4
    try:
        r = 0
        while work and time.perf_counter() < deadline:
            r += 1; progressed = False
            for gl, st, idx, ev in work:
                e = r - gl.rank / STEP
                if e <= 0: continue
                target = int(BASE * (2 ** min(e, 30) - 1))
                if target <= gl.pos: continue
                if len(st.bodies) < target: st.grow(target - len(st.bodies), deadline)
                for body, out in st.bodies[gl.pos:target]:
                    if _check(gl, out, idx, ev, ys):
                        p = gl.program(body); vals = _vals(p, xs)
                        if vals is not None and all(dump(v) == dump(y) for v, y in zip(vals, ys)):
                            stats['found_via'] = gl.kind if gl.kind != 'agg' else f'{gl.agg}/{gl.op}'; stats['rounds'] = r; return p, stats
                new = min(len(st.bodies), target); progressed |= new > gl.pos; gl.pos = new
            if not progressed and r > len(subs) / STEP + 2: break       # every stream exhausted
    except _Deadline: pass
    stats['rounds'] = r
    return None, stats
