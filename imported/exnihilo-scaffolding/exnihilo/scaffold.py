"""Structural scaffolding (EXPLORATORY, branch explore/scaffolding): why do imported abstractions help search?

The lifelong-memory pilot found that random programs of the same count and size as remembered abstractions helped
nearly as much as the memory itself (RESULTS.md L-P). This module builds matched libraries that separate the candidate
mechanisms. Every library has the same (kind, size) profile, so library size, branching factor and program length are
matched by construction:

  random      random well-typed programs (memory.sham_program)                         no knowledge, new functions
  inert       programs equivalent to ONE base operator on the measurement inputs        no knowledge, NO new functions
  diverse     random programs chosen for maximally different operator sets (no data)    no knowledge, structural spread
  distance    random candidates chosen to open the most partitions that base search      no knowledge, chosen for
              cannot reach within 2 operators (training-derived conditions only)        accessibility (search distance)
  experience  entries of a lifelong-memory store, chosen at random                      knowledge, no valuation
  causal      memory.select with the counterfactual selector                            knowledge + causal valuation

Decomposition: inert - none = altered sampling/branching alone; random - inert = new reachable functions (shortcuts);
distance - random = deliberate accessibility; experience - random = acquired knowledge; causal - experience = valuation.
`diagnostics()` measures what each library changes: how often trials apply it, work per trial, the semantic diversity
of the library, and the accessibility gain (partitions reachable in <= 1 step from the library that base programs of
<= 2 operators cannot reach).
"""
from __future__ import annotations
import random
from . import cosmos
from . import memory as M
from .cosmos import IDENT, OPS, digest, dump, infer, size, redundant, partition, outputs, refs

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)


def profile(store, chosen):
    return [(store['entries'][pid]['input_kind'], store['entries'][pid]['size']) for pid, _ in chosen]


def _conds(s, k):
    """Measurement inputs of kind k: base conditions (training-derived) of every root of that kind."""
    xs = []
    for r, w in sorted(s['worlds'].items()):
        if w['depth'] == 0 and w['kind'] == k: xs += M.base_conditions(s, r)
    return xs


def _part(p, xs):
    try: return partition(outputs(p, xs))
    except ERR: return None


def _unary(k):
    return [[op, IDENT] for op, (ins, _, _) in sorted(OPS.items()) if len(ins) == 1 and ins[0] in ('*', k)]


def base_reach(xs, k, depth=2):
    """Partitions of xs made by base programs of <= depth unary operators (plus identity)."""
    parts = {_part(IDENT, xs)}; frontier = [IDENT]
    for _ in range(depth):
        nxt = []
        for p in frontier:
            try: pk = infer(p, k, {})
            except ERR: continue
            for op, (ins, _, _) in sorted(OPS.items()):
                if len(ins) == 1 and ins[0] in ('*', pk):
                    q = [op, p]; parts.add(_part(q, xs)); nxt.append(q)
        frontier = nxt
    return {p for p in parts if p is not None}


def reach_of(p, k, xs):
    """Partitions reachable from p in <= 1 extra base unary step: p itself and [op, p]."""
    out = {_part(p, xs)}
    try: pk = infer(p, k, {})
    except ERR: return set()
    for op, (ins, _, _) in OPS.items():
        if len(ins) == 1 and ins[0] in ('*', pk): out.add(_part([op, p], xs))
    return {x for x in out if x is not None and len(set(x)) > 1}


def _pool(rng, k, n, target):
    out = {}
    for _ in range(n * 4):
        p = M.sham_program(rng, k, target, attempts=20)
        if p is not None: out.setdefault(dump(p), p)
        if len(out) >= n: break
    return list(out.values())


def random_library(rng, prof, s=None):
    return [p for p in (M.sham_program(rng, k, n) for k, n in prof) if p is not None], [k for k, _ in prof]


def inert_library(rng, prof, s, attempts=4000):
    """Programs whose outputs on the measurement inputs equal those of a single base operator (no new function)."""
    progs, kinds, used = [], [], set()
    for k, target in prof:
        xs = _conds(s, k); singles = {}
        for q in _unary(k):
            part = _part(q, xs)
            if part is not None:
                try: singles.setdefault(dump(outputs(q, xs)), q)
                except ERR: pass
        best = None
        for _ in range(attempts):
            p = IDENT; cur = k; n = rng.randint(1, max(1, target - 1))
            for _ in range(n):
                choices = [op for op, (ins, outk, _) in sorted(OPS.items()) if len(ins) == 1 and ins[0] in ('*', cur)]
                # bias to order/case/sign-insensitive steps, which often leave a function unchanged
                op = rng.choices(choices, weights=[6 if op in ('sort', 'reverse', 'lower', 'abs', 'unique') else 1 for op in choices])[0]
                p = [op, p]; cur = infer(p, k, {})
            if redundant(p) or dump(p) in used or len(refs(p)) or size(p) < 3: continue
            try: o = dump(outputs(p, xs))
            except ERR: continue
            if o in singles and singles[o] != p:
                if size(p) == target: best = p; break
                if best is None or abs(size(p) - target) < abs(size(best) - target): best = p
        if best is not None: used.add(dump(best)); progs.append(best); kinds.append(k)
    return progs, kinds


def diverse_library(rng, prof, s=None, pool=40):
    """Greedy max-min Jaccard distance between operator sets; uses no data at all."""
    chosen, kinds = [], []
    for k, target in prof:
        cands = _pool(rng, k, pool, target)
        if not cands: continue
        def dist(p):
            ops = M.operators(p)
            return min((1 - len(ops & M.operators(q)) / max(1, len(ops | M.operators(q))) for q in chosen), default=1.0)
        best = max(cands, key=lambda p: (dist(p), dump(p)))
        chosen.append(best); kinds.append(k)
    return chosen, kinds


def distance_library(rng, prof, s, pool=40):
    """Greedy coverage of partitions that <= 2-operator base programs cannot reach (training-derived inputs only).
    Selection compute is extra work this arm spends before search; recorded by the caller in seconds."""
    chosen, kinds, covered = [], [], {}
    for k, target in prof:
        xs = _conds(s, k)
        if k not in covered: covered[k] = set(base_reach(xs, k))
        cands = _pool(rng, k, pool, target)
        if not cands: continue
        best = max(cands, key=lambda p: (len(reach_of(p, k, xs) - covered[k]), dump(p)))
        covered[k] |= reach_of(best, k, xs); chosen.append(best); kinds.append(k)
    return chosen, kinds


def experience_library(rng, prof, store):
    """Random store entries (any status) of the same kind, nearest size: knowledge without valuation."""
    chosen, kinds, used = [], [], set()
    for k, target in prof:
        cands = sorted((e['size'], pid) for pid, e in store['entries'].items()
                       if e['input_kind'] == k and pid not in used and M._available(e, {k}))
        if not cands: continue
        gap = min(abs(n - target) for n, _ in cands)
        pid = rng.choice([pid for n, pid in cands if abs(n - target) == gap])
        used.add(pid); chosen.append(store['entries'][pid]['program']); kinds.append(k)
    return chosen, kinds


def install(s, programs, kinds, tag):
    """Put a library into a fresh state, flagged like memory so every arm is gated identically."""
    roots = {w['kind'] for w in s['worlds'].values() if w['depth'] == 0}; imported = []
    for p, k in zip(programs, kinds):
        if k not in roots: continue
        try: outk = infer(p, k, {})
        except ERR: continue
        pid = 'p_' + digest([k, p])[:24]
        if pid in s['lib']: continue
        s['lib'][pid] = {'program': p, 'input_kind': k, 'output_kind': outk, 'dependencies': [], 'world': 'memory', 'born': 0,
                         'memory': True, 'abstraction': {'memory': tag, 'sham': tag != 'causal'}}
        imported.append(pid)
    s['memory'] = {'imported': imported, 'sham': False, 'scaffold': tag}
    return imported


def diagnostics(s, imported):
    """What a library changes. Accessibility gain: partitions reachable within one step of the library that base
    programs of <= 2 operators cannot reach, on the measurement inputs."""
    ids = set(imported); trials = s['trials']
    using = sum(1 for t in trials if t.get('ok') and refs(t['program']) & ids)
    parts, gain = set(), set()
    reach = {}
    for pid in imported:
        v = s['lib'][pid]; k = v['input_kind']; xs = _conds(s, k)
        if k not in reach: reach[k] = base_reach(xs, k)
        p = _part(v['program'], xs)
        if p is not None: parts.add((k, p))
        gain |= {(k, x) for x in reach_of(v['program'], k, xs) - reach[k]}
    ops = {}
    for t in trials:
        if not t.get('ok') or t['world'] not in s['worlds']: continue
        try: e = cosmos.compact(cosmos.compose_world(s['worlds'][t['world']], t['program']), s['lib'])
        except ERR: continue
        for op in M.operators(e): ops[op] = ops.get(op, 0) + 1
    return {'library': len(imported), 'mean_size': sum(size(s['lib'][p]['program']) for p in imported) / max(1, len(imported)),
            'trials_using_library': using / max(1, len(trials)), 'work_per_trial': sum(t['work']['units'] for t in trials) / max(1, len(trials)),
            'semantic_diversity': len(parts), 'accessibility_gain': len(gain), 'operator_counts': ops}


BUILDERS = {'random': random_library, 'inert': inert_library, 'diverse': diverse_library, 'distance': distance_library}
