"""P3 VERIFIER: procedural task families (generated material only; never benchmark tasks).

Each family is a parameterized Python function over integer lists or integers, with "human-like" constants (small and
round numbers are more likely than arbitrary ones, as in authored tasks). REI never sees these functions: a task is
only its cases. A task has V visible cases (3..8) and H held-out cases. The held-out cases deliberately stress
generalization: empty and singleton lists, values well outside the visible range, and values next to the family's
constants (exactly where an arbitrary threshold inside the valid interval breaks).

    task(seed) -> {'id', 'family', 'params', 'cases' (visible), 'heldout'} or None (degenerate draw)
Split by task-id hash (PREREG): split_of(id) in ('train', 'tune', 'test').
"""
from __future__ import annotations

import hashlib
import random

LIST_LEN = (2, 9)
VAL = (-20, 99)


def split_of(tid):
    h = int(hashlib.sha256(tid.encode()).hexdigest()[:8], 16) % 100
    return 'train' if h < 70 else 'tune' if h < 85 else 'test'


def const(r, lo=1, hi=99):
    """Human-like constant: small (0..10) half the time, round (multiples of 5 / 10) a third, else arbitrary."""
    u = r.random()
    if u < 0.5:
        v = r.randint(max(lo, 0), min(hi, 10))
    elif u < 0.85:
        v = r.choice([m for m in range(5, 101, 5) if lo <= m <= hi] or [lo])
    else:
        v = r.randint(lo, hi)
    return max(lo, min(hi, v))


# ---- families: name -> (draw params(r), function(params) -> f(x), input kind) ---------------------------------------
F = {}


def fam(name, kind='list'):
    def deco(fn):
        F[name] = (fn, kind)
        return fn
    return deco


@fam('filter_gt')
def _(r):
    c = const(r, 0, 90); op = r.choice(['>', '>=', '<', '<='])
    f = {'>': lambda v: v > c, '>=': lambda v: v >= c, '<': lambda v: v < c, '<=': lambda v: v <= c}[op]
    return {'c': c, 'op': op}, lambda x: [v for v in x if f(v)], [c - 1, c, c + 1]


@fam('filter_mod')
def _(r):
    m = r.randint(2, 7); k = r.randrange(m); keep = r.random() < 0.7
    return {'m': m, 'k': k, 'keep': keep}, lambda x: [v for v in x if (v % m == k) == keep], []


@fam('filter_range')
def _(r):
    a = const(r, 0, 50); b = a + const(r, 5, 50)
    return {'a': a, 'b': b}, lambda x: [v for v in x if a <= v <= b], [a - 1, a, b, b + 1]


@fam('map_affine')
def _(r):
    a = r.choice([1, 1, 2, 3, -1, 10]); b = const(r, 0, 20) * r.choice([1, -1])
    return {'a': a, 'b': b}, lambda x: [a * v + b for v in x], []


@fam('map_mod')
def _(r):
    m = r.randint(2, 10)
    return {'m': m}, lambda x: [v % m for v in x], []


@fam('map_div')
def _(r):
    k = r.choice([2, 3, 4, 5, 10])
    return {'k': k}, lambda x: [v // k for v in x], []


@fam('map_clamp')
def _(r):
    c = const(r, 0, 60); hi = r.random() < 0.5
    return {'c': c, 'hi': hi}, lambda x: [min(v, c) if hi else max(v, c) for v in x], [c - 1, c, c + 1]


@fam('map_cond')
def _(r):
    c = const(r, 0, 60); a = const(r, 0, 10); b = const(r, 0, 10)
    return {'c': c, 'a': a, 'b': b}, lambda x: [a if v > c else b for v in x], [c, c + 1]


@fam('map_square')
def _(r):
    return {}, lambda x: [v * v for v in x], []


@fam('map_abs')
def _(r):
    return {}, lambda x: [abs(v) for v in x], []


@fam('map_index')
def _(r):
    s = r.choice([1, -1])
    return {'s': s}, lambda x: [v + s * i for i, v in enumerate(x)], []


@fam('take')
def _(r):
    k = r.randint(1, 4); end = r.random() < 0.4
    return {'k': k, 'end': end}, lambda x: x[max(0, len(x) - k):] if end else x[:k], []


@fam('drop')
def _(r):
    k = r.randint(1, 3); end = r.random() < 0.4
    return {'k': k, 'end': end}, lambda x: x[:max(0, len(x) - k)] if end else x[k:], []


@fam('rotate')
def _(r):
    k = r.randint(1, 3)
    return {'k': k}, lambda x: x[k % len(x):] + x[:k % len(x)] if x else [], []


@fam('reorder')
def _(r):
    w = r.choice(['rev', 'sort', 'sortd', 'uniq', 'dedup_adj', 'every2', 'every2b'])
    def f(x):
        if w == 'rev': return x[::-1]
        if w == 'sort': return sorted(x)
        if w == 'sortd': return sorted(x, reverse=True)
        if w == 'uniq':
            s, o = set(), []
            for v in x:
                if v not in s: s.add(v); o.append(v)
            return o
        if w == 'dedup_adj': return [v for i, v in enumerate(x) if i == 0 or x[i - 1] != v]
        if w == 'every2': return x[::2]
        return x[1::2]
    return {'w': w}, f, []


@fam('scan')
def _(r):
    w = r.choice(['cumsum', 'delta', 'pairsum', 'runmax'])
    def f(x):
        if w == 'cumsum': return [sum(x[:i + 1]) for i in range(len(x))]
        if w == 'delta': return [b - a for a, b in zip(x, x[1:])]
        if w == 'pairsum': return [a + b for a, b in zip(x, x[1:])]
        return [max(x[:i + 1]) for i in range(len(x))]
    return {'w': w}, f, []


@fam('agg', kind='list->int')
def _(r):
    w = r.choice(['sum', 'max', 'min', 'len', 'first', 'last', 'range'])
    def f(x):
        if not x: raise ValueError('empty')
        return {'sum': sum(x), 'max': max(x), 'min': min(x), 'len': len(x), 'first': x[0], 'last': x[-1],
                'range': max(x) - min(x)}[w]
    return {'w': w}, f, []


@fam('count_gt', kind='list->int')
def _(r):
    c = const(r, 0, 90)
    return {'c': c}, lambda x: sum(1 for v in x if v > c), [c, c + 1]


@fam('sum_filter', kind='list->int')
def _(r):
    c = const(r, 0, 60); even = r.random() < 0.4
    return {'c': c, 'even': even}, lambda x: sum(v for v in x if (v % 2 == 0 if even else v > c)), [c, c + 1]


@fam('int_affine', kind='int')
def _(r):
    a = r.choice([1, 2, 3, -1]); b = const(r, 0, 30)
    return {'a': a, 'b': b}, lambda v: a * v + b, []


@fam('int_cond', kind='int')
def _(r):
    c = const(r, 0, 60); a = const(r, 0, 10)
    return {'c': c, 'a': a}, lambda v: v + a if v > c else v - a, [c, c + 1]


def _compose(r):
    """Two list->list families in sequence (map then filter, sort then take, ...)."""
    names = [n for n, (_, k) in F.items() if k == 'list']
    a, b = r.choice(names), r.choice(names)
    pa, fa, ea = F[a][0](r)
    pb, fb, eb = F[b][0](r)
    return f'{a}+{b}', {'a': pa, 'b': pb}, (lambda x: fb(fa(x))), ea + eb


def _rand_list(r, lo=LIST_LEN[0], hi=LIST_LEN[1], vlo=VAL[0], vhi=VAL[1]):
    return [r.randint(vlo, vhi) for _ in range(r.randint(lo, hi))]


def _inputs(r, kind, n, edges, wide=False):
    out = []
    for i in range(n):
        if kind == 'int':
            out.append(r.randint(-50, 300) if wide else r.randint(VAL[0], VAL[1]))
            continue
        x = _rand_list(r, vlo=-200 if wide else VAL[0], vhi=500 if wide else VAL[1])
        if edges and r.random() < 0.5:                      # values next to the family's constants
            for _ in range(r.randint(1, 3)):
                x.insert(r.randrange(len(x) + 1), r.choice(edges))
        out.append(x)
    return out


def task(seed, compose_p=0.3):
    r = random.Random(f'verifier-{seed}')
    if r.random() < compose_p:
        name, params, f, edges = _compose(r); kind = 'list'
    else:
        name = r.choice(sorted(F)); fn, kind = F[name]
        params, f, edges = fn(r)
    tid = f'gen{seed:07d}'
    nv = r.randint(3, 8)
    vis = _inputs(r, kind, nv, edges)
    held = _inputs(r, kind, 4, edges) + _inputs(r, kind, 3, edges, wide=True)
    if kind != 'int':
        held += [[], [r.randint(VAL[0], VAL[1])], [r.choice(edges) if edges else r.randint(0, 9)] * 3]
    else:
        held += [0, -1, (edges or [7])[0]]

    def case(x):
        try:
            y = f(list(x) if isinstance(x, list) else x)
        except (ValueError, ZeroDivisionError, IndexError):
            return None
        return {'input': x, 'output': y}
    vc = [c for c in map(case, vis) if c is not None]
    hc = [c for c in map(case, held) if c is not None]
    seen = set(); vc2 = []
    for c in vc:                                            # distinct visible inputs
        k = repr(c['input'])
        if k not in seen: seen.add(k); vc2.append(c)
    hc = [c for c in hc if repr(c['input']) not in seen]
    if len(vc2) < 3 or len(hc) < 6:
        return None
    outs = {repr(c['output']) for c in vc2}
    if len(outs) < 2 or all(c['output'] == c['input'] for c in vc2):   # constant or identity on the visible cases
        return None
    return {'id': tid, 'family': name, 'params': params, 'kind': kind, 'cases': vc2, 'heldout': hc,
            'split': split_of(tid)}


def tasks(n, start=0):
    out, s = [], start
    while len(out) < n:
        t = task(s); s += 1
        if t is not None:
            out.append(t)
    return out


if __name__ == '__main__':
    import collections, json, sys
    ts = tasks(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
    print(collections.Counter(t['family'].split('+')[0] for t in ts).most_common())
    print(collections.Counter(t['split'] for t in ts))
    print(json.dumps(ts[0])[:400])
