"""decompose-v2 (docs/INVENTION_ENGINE.md 70.2): decompose-v1 plus conditional bodies, stateful goals, recursive subgoals,
hypothesis competition, and an optional deliberation step (COGITO v0) that orders the goal kinds from observations.

Everything is derived from operator semantics; nothing names a task. decompose-v1 (exnihilo/decompose.py) is unchanged:
checkpoint 14, COMP-1 and EXT-2 used it.

Goal kinds (each reduces the task to an element specification solved by bottom-up body search over the task's values):
  map       y = map(F, E)                   spec e -> y_e (consistent)
  cond      the same, F = d_ifn(P, F1, F2)   a predicate splits the spec; each branch solved separately
  filter    y = filter(P, E)                keep/drop labels
  head/last y = head/last(map(F, E))        spec from the first or last element
  agg       y = AGG(map/filter(., E))       aggregate check over body outputs (as v1)
  scan0     y = e_scan0(f, E)               spec [y_{i-1} (0 at start), e_i] -> y_i
  scan2h    y = e_scan2h(pair(g, x), E)     y_0 = e_0; spec [y_{i-1}, e_{i-1}, e_i] -> y_i
Recursive subgoals: filter(P_k, E) and map(F_k, E) for the first predicates and bodies on E's elements become new
subprograms (depth 1), with a Levin rank penalty.
Competition: after the first fit, a short extra search collects structurally different fits; if any disagrees on probe
inputs the answer is 'contested'; the smallest fit is returned.
"""
import json
import time

from . import cosmos
from .cosmos import IDENT, dump, execute, size
from .decompose import AGGS, BodyStream, _Deadline, _subseq_labels, _vals

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
KINDS = ('map', 'filter', 'end', 'agg', 'scan0', 'scan2h')
COND_OFFSET = 2          # a conditional variant (d_ifn split) of a goal is tried a little after the plain goal
MIN_SUPPORT = 2          # distinct examples each branch of a conditional split must explain (70.4)
K_ALT = 6                # alternatives collected per solved specification goal (70.4)


def _num(v): return type(v) in (int, float) and abs(v) <= 1e12


class Spec:
    """A partial function over a domain (keys are dump()s of domain points) with one shared body stream."""

    def __init__(self, pairs):
        self.map, self.ok = {}, True
        for u, w in pairs:
            ku, kw = dump(u), dump(w)
            if self.map.setdefault(ku, kw) != kw: self.ok = False
        self.keys = sorted(self.map)


class Goal:
    def __init__(self, kind, E, rank, spec=None, op=None, agg=None, end=None, stream=None, cond=False):
        self.kind, self.E, self.rank, self.spec, self.op, self.agg, self.end, self.stream = kind, E, rank, spec, op, agg, end, stream
        self.cond = cond; self.pos = 0; self.preds = 0

    def build(self, body):
        if self.kind == 'map': return ['h_map', body, self.E]
        if self.kind == 'filter': return ['h_filter', body, self.E]
        if self.kind == 'end': return [self.end, ['h_map', body, self.E]]
        if self.kind == 'agg': return [self.agg, [self.op, body, self.E]]
        if self.kind == 'scan0': return ['e_scan0', body, self.E]
        if self.kind == 'scan2h': return ['e_scan2h', ['pair', body, ['d_last', list(IDENT)]], self.E]


def observe(ev, ys):
    """COGITO v0 observations of the task through one subprogram's values."""
    o = {'out': 'list' if all(isinstance(y, list) for y in ys) else ('bool' if all(type(y) is bool for y in ys) else 'number')}
    if o['out'] == 'list' and all(isinstance(a, list) for a in ev):
        o['same_length'] = all(len(a) == len(y) for a, y in zip(ev, ys))
        o['element_consistent'] = o['same_length'] and Spec((u, w) for a, y in zip(ev, ys) for u, w in zip(a, y)).ok
        o['subsequence'] = all(_subseq_labels(y, a) is not None for a, y in zip(ev, ys))
    return o


def priorities(o, deliberate=True):
    """Rank offsets per goal kind (lower = earlier). Without deliberation every kind gets the same offset."""
    if not deliberate: return {k: 0 for k in KINDS}
    p = {k: 8 for k in KINDS}
    if o['out'] == 'list':
        if o.get('element_consistent'): p.update(map=0, filter=6)
        elif o.get('same_length'): p.update(scan0=0, scan2h=0, map=8)
        if o.get('subsequence'): p.update(filter=0)
    elif o['out'] == 'number': p.update(agg=0, end=1)
    return p


def both(kind, E, rank, spec, stream, **kw):
    """A goal and its conditional variant (d_ifn split of the same specification)."""
    return [Goal(kind, E, rank, spec, stream=stream, **kw), Goal(kind, E, rank + COND_OFFSET, spec, stream=stream, cond=True, **kw)]


def goals(E, ev, ys, rank, streams, prio):
    out = []
    if not all(isinstance(a, list) and all(type(u) in (int, float) for u in a) for a in ev): return out

    def stream(dom):
        key = tuple(sorted({dump(d) for d in dom}))
        if key not in streams: streams[key] = BodyStream([json.loads(k) for k in key])
        return streams[key]
    if all(isinstance(y, list) for y in ys):
        elems = [u for a in ev for u in a]
        if all(len(a) == len(y) for a, y in zip(ev, ys)):
            sp = Spec((u, w) for a, y in zip(ev, ys) for u, w in zip(a, y))
            if sp.ok and elems:
                st = stream(elems); out += both('map', E, rank + prio['map'], sp, st)
            if all(all(_num(w) for w in y) for y in ys) and elems:
                s0 = Spec(([a_prev, u], w) for a, y in zip(ev, ys) for a_prev, u, w in zip([0] + y[:-1], a, y))
                if s0.ok: out += both('scan0', E, rank + prio['scan0'], s0, stream([[p, u] for a, y in zip(ev, ys) for p, u in zip([0] + y[:-1], a)]))
                if all(not a or y[0] == a[0] for a, y in zip(ev, ys)):
                    trip = [([y[i - 1], a[i - 1], a[i]], y[i]) for a, y in zip(ev, ys) for i in range(1, len(a))]
                    s2 = Spec(trip)
                    if s2.ok and trip: out += both('scan2h', E, rank + prio['scan2h'], s2, stream([t for t, _ in trip]))
        labs = [_subseq_labels(y, a) for a, y in zip(ev, ys)]
        if all(l is not None for l in labs) and any(not k for l in labs for k in l) and elems:
            sp = Spec((u, k) for a, l in zip(ev, labs) for u, k in zip(a, l))
            if sp.ok: out.append(Goal('filter', E, rank + prio['filter'], sp, stream=stream(elems)))
    elif all(_num(y) for y in ys):
        elems = [u for a in ev for u in a]
        if elems:
            st = stream(elems)
            for end, i in (('d_head', 0), ('d_last', -1)):
                if all(a for a in ev):
                    sp = Spec((a[i], y) for a, y in zip(ev, ys))
                    if sp.ok: out += both('end', E, rank + prio['end'], sp, st, end=end)
            for agg in AGGS:
                for op in ('h_map', 'h_filter'):
                    if not (agg == 'length' and op == 'h_map'): out.append(Goal('agg', E, rank + prio['agg'], op=op, agg=agg, stream=st))
    return out


def _agrees(out, idx, spec, keys):
    return all(dump(out[idx[kk]]) == spec.map[kk] for kk in keys)


def _try(goal, ev, ys, xs, deadline):
    """Advance one goal over the bodies its stream has so far; returns a body (element program) or None."""
    st = goal.stream; idx = {dump(d): i for i, d in enumerate(st.domain)}
    bodies = st.bodies[goal.pos:]
    if goal.kind == 'agg':
        for body, out in bodies:
            f = {dump(d): out[i] for i, d in enumerate(st.domain)}
            if goal.op == 'h_filter' and not all(type(v) is bool for v in out): continue
            if goal.op == 'h_map' and not all(_num(v) for v in out): continue
            try:
                ok = True
                for a, y in zip(ev, ys):
                    vals = [f[dump(u)] for u in a]
                    if goal.op == 'h_filter': vals = [u for u, kk in zip(a, vals) if kk]
                    if goal.agg in ('d_max', 'd_min') and not vals: ok = False; break
                    if dump(AGGS[goal.agg](vals)) != dump(y): ok = False; break
                if ok: return body
            except ERR: pass
        return None
    keys = goal.spec.keys
    want_bool = goal.kind == 'filter'
    if not goal.cond:
        for body, out in bodies:
            if want_bool != all(type(v) is bool for v in out): continue
            if _agrees(out, idx, goal.spec, keys): return body
        return None
    # conditional: predicates seen so far split the spec; branches are looked up among all bodies seen so far
    nums = [(b, o) for b, o in st.bodies if all(_num(v) for v in o)]
    preds = [(b, o) for b, o in st.bodies if all(type(v) is bool for v in o)]
    for pb, po in preds[goal.preds:]:
        if time.perf_counter() > deadline: raise _Deadline()
        T = [kk for kk in keys if po[idx[kk]] is True]; F = [kk for kk in keys if po[idx[kk]] is False]
        if len(T) < MIN_SUPPORT or len(F) < MIN_SUPPORT: continue          # each branch needs its own evidence
        f1 = next((b for b, o in nums if _agrees(o, idx, goal.spec, T)), None)
        if f1 is None: continue
        f2 = next((b for b, o in nums if _agrees(o, idx, goal.spec, F)), None)
        if f2 is not None: goal.preds = len(preds); return ['d_ifn', pb, f1, f2]
    goal.preds = len(preds)
    return None


def _alternatives(goal, first, deadline, k=K_ALT):
    """Other element programs that satisfy the same specification (plain bodies, or other conditional splits)."""
    st = goal.stream; idx = {dump(d): i for i, d in enumerate(st.domain)}; keys = goal.spec.keys; out = [first]; seen = {dump(first)}
    if not goal.cond:
        want_bool = goal.kind == 'filter'
        for b, o in st.bodies:
            if len(out) >= k or time.perf_counter() > deadline: break
            if dump(b) in seen or want_bool != all(type(v) is bool for v in o): continue
            if _agrees(o, idx, goal.spec, keys): out.append(b); seen.add(dump(b))
        return out
    nums = [(b, o) for b, o in st.bodies if all(_num(v) for v in o)]
    for pb, po in ((b, o) for b, o in st.bodies if all(type(v) is bool for v in o)):
        if len(out) >= k or time.perf_counter() > deadline: break
        T = [kk for kk in keys if po[idx[kk]] is True]; F = [kk for kk in keys if po[idx[kk]] is False]
        if len(T) < MIN_SUPPORT or len(F) < MIN_SUPPORT: continue
        f1 = next((b for b, o in nums if _agrees(o, idx, goal.spec, T)), None)
        f2 = None if f1 is None else next((b for b, o in nums if _agrees(o, idx, goal.spec, F)), None)
        if f2 is not None:
            c = ['d_ifn', pb, f1, f2]
            if dump(c) not in seen: out.append(c); seen.add(dump(c))
    return out


def probe_points(domain, n=160, seed=0):
    """Points beyond the observed ones, for a thought experiment that separates competing hypotheses. Built only from
    the visible domain's ranges; never from hidden cases."""
    import random
    rng = random.Random(seed)
    if all(type(d) in (int, float) for d in domain):
        lo, hi = int(min(domain)) - 10, int(max(domain)) + 10; return list(range(lo, hi + 1))[:n * 2]
    width = len(domain[0]); cols = [[d[i] for d in domain] for i in range(width)]
    return [[rng.randint(int(min(c)) - 5, int(max(c)) + 5) for c in cols] for _ in range(n)]


def consensus(bodies, points):
    """Pick the hypothesis that agrees most with the others on the probe points (minimum Bayes risk under a uniform
    prior), ties to the smallest; returns (body, disagreement = share of points where not all agree)."""
    def run(b):
        out = []
        for x in points:
            try: out.append(dump(execute(b, x, {})))
            except ERR: out.append('err')
        return out
    outs = [run(b) for b in bodies]
    if len(bodies) == 1: return bodies[0], 0.0
    score = [sum(sum(a == c for a, c in zip(o, o2)) for o2 in outs) for o in outs]
    best = max(range(len(bodies)), key=lambda i: (score[i], -size(bodies[i])))
    dis = sum(len({o[j] for o in outs}) > 1 for j in range(len(points))) / max(1, len(points))
    return bodies[best], round(dis, 3)


def _fits(p, xs, ys):
    v = _vals(p, xs); return v is not None and all(dump(a) == dump(b) for a, b in zip(v, ys))


def synthesize(task, enum, deadline, deliberate=True, compete=0.25, probes=(), max_subprograms=300, derive=(6, 24)):
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    subs = [list(IDENT)]
    for lvl in sorted(enum.levels.get('t', {})):
        for q, _ in enum.levels['t'][lvl]:
            if len(subs) < max_subprograms: subs.append(q)
    streams, work, seen_E = {}, [], set()
    o = observe(_vals(list(IDENT), xs) or [], ys); prio = priorities(o, deliberate)

    def add(E, rank):
        if dump(E) in seen_E: return
        seen_E.add(dump(E)); ev = _vals(E, xs)
        if ev is not None: work.extend((gl, ev) for gl in goals(E, ev, ys, rank, streams, prio))
    for r, E in enumerate(subs): add(E, r / 4)
    stats = {'observations': o, 'deliberate': deliberate, 'subprograms': len(subs)}
    fits, t_first, derived = [], None, False
    BASE = 64
    try:
        r = 0
        while time.perf_counter() < deadline:
            r += 1; progressed = False
            if not derived and r >= 3:                          # recursive subgoals through the first few subprograms
                derived = True; n_d, k_d = derive
                for E in subs[:n_d]:
                    ev = _vals(E, xs); dom = [u for a in (ev or []) if isinstance(a, list) for u in a]
                    if not dom or not all(type(u) in (int, float) for u in dom): continue
                    key = tuple(sorted({dump(d) for d in dom}))
                    st = streams.setdefault(key, BodyStream([json.loads(kk) for kk in key]))
                    st.grow(2000, deadline)
                    pr = [b for b, out in st.bodies if all(type(v) is bool for v in out)][:k_d]
                    fn = [b for b, out in st.bodies[1:] if all(_num(v) for v in out)][:k_d]
                    for b in pr: add(['h_filter', b, E], 6 + subs.index(E))
                    for b in fn: add(['h_map', b, E], 8 + subs.index(E))
                stats['derived'] = len(seen_E) - len(subs)
            for gl, ev in list(work):
                e = r - gl.rank
                if e <= 0: continue
                target = int(BASE * (2 ** min(e, 30) - 1))
                if target <= gl.pos and not gl.cond: continue
                if len(gl.stream.bodies) < target: gl.stream.grow(target - len(gl.stream.bodies), deadline)
                body = _try(gl, ev, ys, xs, deadline); gl.pos = len(gl.stream.bodies); progressed = True
                if body is None: continue
                dis = None
                if gl.spec is not None:                                  # competing bodies for the same specification
                    alts = _alternatives(gl, body, deadline)
                    if len(alts) > 1:
                        body, dis = consensus(alts, probe_points(gl.stream.domain))
                        stats.setdefault('alternatives', len(alts)); stats.setdefault('disagreement', dis)
                p = gl.build(body)
                if _fits(p, xs, ys) and dump(p) not in {dump(f) for f, _ in fits}:
                    fits.append((p, gl.kind))
                    if t_first is None:
                        t_first = time.perf_counter(); stats['found_via'] = gl.kind + ('-cond' if gl.cond else ''); stats['rounds'] = r
                        deadline = min(deadline, t_first + compete * max(0.0, deadline - t_first))
                    if len(fits) >= 4: raise _Deadline()
            if not progressed: break
    except _Deadline: pass
    if not fits: stats['rounds'] = r; return None, stats
    best = min(fits, key=lambda f: size(f[0]))[0]
    stats['fits'] = len(fits)
    stats['contested'] = bool(stats.get('disagreement'))
    if probes and len(fits) > 1:
        pv = {dump(f): _vals(f, probes) for f, _ in fits}
        stats['contested'] = stats['contested'] or len({dump(v) for v in pv.values()}) > 1
    return best, stats
