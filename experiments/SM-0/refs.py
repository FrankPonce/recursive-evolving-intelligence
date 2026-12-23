"""SM-0 expressibility: smallest reference program per task in REI's CURRENT language (plus, for C2 only, the prototype
e_bfs of prims.py), verified on every visible and hidden case in the kernel, with node count, depth and the kernel caps
(48 nodes, depth 9). Evaluator-side only: REI never sees these programs in the headroom screen.

Program shapes (body input of e_scan2 is [s0, s1, x]; S0 = d_head(input), S1 = d_nth(input, 1), X = d_last(input)):
  T   e_scan2(pair(delta(S0, X), 0), input)
  P   d_single(d_last(T))
  O   h_map(lam(input), T)
  C1  e_scan2(pair(g(S1, X), X), input)         g(previous state, next state) -> smallest action; register 1 = state
  C2  e_bfs(delta(d_head, d_last), d_snoc(input, A))
Bodies come from (a) family-specific arithmetic forms and (b) a generic decision-tree encoder over the transition table
(nested d_ifn(d_gt(var, c), hi, lo), dynamic programming over sub-rectangles of the table, don't-cares merged), and
the smallest verified program within the caps is kept.

    python -I refs.py [OUT_JSON]       (reads dev tasks via tasks.dev_tasks)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1]))

from rei import engine  # noqa: E402,F401
from rei.deduce import K  # noqa: E402

I = ['input']
S0, S1, X = ['d_head', I], ['d_nth', I, K(1)], ['d_last', I]


def nodes(t):
    return 1 + sum(nodes(c) for c in t[1:] if isinstance(c, list))


def _depth(t, d=0):
    return max([d] + [_depth(c, d + 1) for c in t[1:] if isinstance(c, list)])


# ---- generic decision-tree encoder -------------------------------------------------------------------------------------
def tree_bodies(f, vars_, keep=6):
    """Pareto-small terms computing f over the grid of variable values. vars_: [(term, values)], f: dict value-tuple ->
    int or None (don't care). Returns a list of (size, depth, term), smallest first, at most `keep` per depth."""
    from functools import lru_cache
    vals = [sorted(v) for _, v in vars_]

    def cells(rect):
        import itertools
        rng = [vals[i][lo:hi + 1] for i, (lo, hi) in enumerate(rect)]
        return [f.get(c) for c in itertools.product(*rng)]

    @lru_cache(maxsize=None)
    def best(rect):
        defined = {v for v in cells(rect) if v is not None}
        out = []
        if len(defined) <= 1:
            c = defined.pop() if defined else 0
            leaf = K(c); out.append((nodes(leaf), _depth(leaf), leaf))
            return tuple(out)
        # a variable itself as a leaf (f == that variable on every defined cell of the rectangle)
        import itertools
        rng = [vals[i][lo:hi + 1] for i, (lo, hi) in enumerate(rect)]
        for vi, (term, _) in enumerate(vars_):
            if all(f.get(c) is None or f.get(c) == c[vi] for c in itertools.product(*rng)):
                out.append((nodes(term), _depth(term), term))
        for vi, (term, _) in enumerate(vars_):
            lo, hi = rect[vi]
            for cut in range(lo, hi):                   # var > vals[cut]  -> upper part
                up = tuple((cut + 1, hi) if j == vi else r for j, r in enumerate(rect))
                dn = tuple((lo, cut) if j == vi else r for j, r in enumerate(rect))
                for a in best(up)[:3]:
                    for b in best(dn)[:3]:
                        t = ['d_ifn', ['d_gt', term, K(vals[vi][cut])], a[2], b[2]]
                        out.append((nodes(t), _depth(t), t))
        out.sort(key=lambda x: (x[0], x[1]))
        pruned, per = [], {}
        for s, d, t in out:
            if per.get(d, 0) < keep and not any(s2 <= s and d2 <= d for s2, d2, _ in pruned if (s2, d2) != (s, d)):
                pruned.append((s, d, t)); per[d] = per.get(d, 0) + 1
        return tuple(pruned[:12])

    full = tuple((0, len(v) - 1) for v in vals)
    return list(best(full))


# ---- family-specific arithmetic forms ----------------------------------------------------------------------------------
def arith_delta(m, S, A):
    fam, p = m['family'], m['params']
    out = []
    if fam in ('parity', 'modk'):
        k = 2 if fam == 'parity' else p['k']
        out.append(['d_mod', ['add', S, A], K(k)])
    if fam == 'symparity':
        out.append(['d_mod', ['add', S, ['d_fdiv', A, K(2)]], K(2)])
        out.append(['d_mod', ['add', S, ['d_ifn', ['equal', A, K(p['j'])], K(1), K(0)]], K(2)])
    if fam == 'reset':
        out.append(['d_ifn', ['equal', A, K(2)], K(0), ['d_mod', ['add', S, A], K(p['k'])]])
    if fam == 'satreset':
        out.append(['d_ifn', ['equal', A, K(2)], K(0), ['d_min', ['pair', ['add', S, A], K(p['k'] - 1)]]])
    if fam == 'track':
        out.append(['d_max', ['pair', K(0), ['d_min', ['pair', ['subtract', ['add', S, A], K(1)], K(p['k'] - 1)]]]])
    return out


def arith_inverse(m, P, N):
    fam, p = m['family'], m['params']
    out = []
    if fam in ('parity', 'modk'):
        k = 2 if fam == 'parity' else p['k']
        out.append(['d_mod', ['subtract', N, P], K(k)])
    if fam == 'symparity':
        out.append(['d_mul', ['d_mod', ['subtract', N, P], K(2)], K(2)])
    return out


def arith_inverse_cond(m, P, N):
    """Inverse-model forms for the conditional families (smallest action from previous P to next N)."""
    fam, p = m['family'], m['params']
    if fam == 'reset':
        return [['d_ifn', ['equal', N, P], K(0), ['d_ifn', ['equal', N, ['d_mod', ['add', P, K(1)], K(p['k'])]], K(1), K(2)]]]
    if fam == 'satreset':
        return [['d_ifn', ['equal', N, P], K(0), ['d_ifn', ['equal', N, ['add', P, K(1)]], K(1), K(2)]]]
    if fam == 'track':
        return [['d_ifn', ['d_gt', N, K(0)], ['add', ['subtract', N, P], K(1)], K(0)]]
    return []


def arith_lam(m):
    if m['lam'] is None:
        return []
    ones = [s for s, v in enumerate(m['lam']) if v == 1]
    if len(ones) == 1:
        return [['d_ifn', ['equal', I, K(ones[0])], K(1), K(0)]]
    return []


# ---- candidates per format ---------------------------------------------------------------------------------------------
def delta_table(m):
    return {(s, a): m['delta'][s][a] for s in range(m['Q']) for a in range(m['A'])}


def candidates(task, m):
    fmt = task['sm']['format']
    Q, A = m['Q'], m['A']
    if fmt in ('T', 'P', 'O'):
        bodies = [(nodes(b), _depth(b), b) for b in arith_delta(m, S0, X)]
        bodies += tree_bodies(delta_table(m), [(S0, range(Q)), (X, range(A))])
        T = lambda b: ['e_scan2', ['pair', b, K(0)], I]
        if fmt == 'T':
            return [T(b) for _, _, b in bodies]
        if fmt == 'P':
            return [['d_single', ['d_last', T(b)]] for _, _, b in bodies]
        lams = [(nodes(l), _depth(l), l) for l in arith_lam(m)]
        lams += tree_bodies({(s,): m['lam'][s] for s in range(Q)}, [(I, range(Q))])
        return [['h_map', l, T(b)] for _, _, l in lams for _, _, b in bodies]
    if fmt == 'C1':
        g = {}
        for s in range(Q):
            for t in range(Q):
                a = next((a for a in range(A) if m['delta'][s][a] == t), None)
                g[(s, t)] = a
        bodies = [(nodes(b), _depth(b), b) for b in arith_inverse(m, S1, X) + arith_inverse_cond(m, S1, X)]
        bodies += tree_bodies(g, [(S1, range(Q)), (X, range(Q))])
        return [['e_scan2', ['pair', b, X], I] for _, _, b in bodies]
    if fmt == 'C2':
        bodies = [(nodes(b), _depth(b), b) for b in arith_delta(m, ['d_head', I], ['d_last', I])]
        bodies += tree_bodies(delta_table(m), [(['d_head', I], range(Q)), (['d_last', I], range(A))])
        return [['e_bfs', b, ['d_snoc', I, K(A)]] for _, _, b in bodies]
    raise ValueError(fmt)


ERR = (ValueError, TypeError, KeyError, IndexError, ZeroDivisionError, RecursionError, OverflowError)


def interpret(p, x):
    """The kernel's evaluation rule (cosmos.execute) WITHOUT the fuel, expansion-depth, size and depth caps. Returns
    (value, visits) where visits is exactly the fuel the kernel would consume (one per evaluated node, higher-order
    bodies once per element; d_ifn evaluates both branches, as the kernel does)."""
    from exnihilo import cosmos
    n = [0]

    def ev(t, v):
        n[0] += 1
        if t == I:
            return v
        if t[0] in cosmos.HIGHER:
            f = t[1]
            return cosmos.HIGHER[t[0]][4](lambda e: ev(f, e), *[ev(a, v) for a in t[2:]])
        return cosmos.OPS[t[0]][2](*[ev(a, v) for a in t[1:]])
    return ev(p, x), n[0]


def semantics(p, cases):
    """(all outputs right ignoring caps, max fuel used) or (False, None)."""
    from exnihilo.cosmos import dump
    mx = 0
    try:
        for c in cases:
            v, k = interpret(p, c['input'])
            if dump(v) != dump(c['output']):
                return False, None
            mx = max(mx, k)
    except ERR:
        return False, None
    return True, mx


def verify(p, cases):
    from exnihilo.cosmos import execute, dump
    try:
        return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
    except ERR:
        return False


def reference(task, m):
    """Smallest program correct on visible + hidden cases that runs in the kernel within ALL caps (nodes, depth, fuel);
    else the smallest semantically correct one (within_caps False, with the binding cap named). Also: whether the chosen
    program also runs the long hidden cases within fuel."""
    from exnihilo.cosmos import MAX_NODES, MAX_DEPTH
    cands = sorted(candidates(task, m), key=lambda p: (nodes(p), _depth(p)))
    prim = task['cases'] + task['hidden']
    long_ = task['sm'].get('hidden_long') or []
    beyond = None
    for p in cands:
        ok, fuel = semantics(p, prim)
        if not ok:
            continue
        bind = [k for k, bad in (('nodes', nodes(p) > MAX_NODES), ('depth', _depth(p) > MAX_DEPTH), ('fuel', fuel > 256)) if bad]
        okl, fuel_l = semantics(p, long_) if long_ else (None, None)
        rec = {'program': p, 'nodes': nodes(p), 'depth': _depth(p), 'fuel_max': fuel, 'binding': bind,
               'within_caps': not bind and verify(p, prim), 'needs': 'e_bfs' if task['sm']['format'] == 'C2' else None,
               'long_correct': okl, 'long_fuel_max': fuel_l, 'long_within_caps': (okl and verify(p, long_)) if long_ else None}
        if rec['within_caps']:
            return rec
        if beyond is None:
            beyond = rec
    return beyond or {'program': None, 'nodes': None, 'depth': None, 'fuel_max': None, 'binding': ['no candidate'],
                      'within_caps': False, 'needs': None, 'long_correct': None, 'long_fuel_max': None, 'long_within_caps': None}


# ---- representation variants (proposal section 3.2): measured, not installed in REI ---------------------------------
def lit(p):
    """CONST-1 switch A's compact literals: every digit constant d_kN(input) becomes ONE zero-arity node c_N."""
    if isinstance(p, list) and len(p) == 2 and isinstance(p[0], str) and p[0].startswith('d_k') and p[1] == I:
        return ['c_' + p[0][3:]]
    return [p[0], *(lit(c) for c in p[1:])] if isinstance(p, list) else p


def table_ref(task, m):
    """The same shapes with the transition table as ONE list literal (a zero-arity node t_<digits>; proposal 3.2):
    delta(S, X) = d_nth(TABLE, S * A + X)."""
    fmt, Q, A = task['sm']['format'], m['Q'], m['A']
    tab = ['t_' + ''.join(str(m['delta'][s][a]) for s in range(Q) for a in range(A))]
    idx = lambda S, V, n: ['add', ['d_mul', S, ['c_' + str(n)]], V]
    body = ['d_nth', tab, idx(S0, X, A)]
    T = ['e_scan2', ['pair', body, ['c_0']], I]
    if fmt == 'T':
        return T
    if fmt == 'P':
        return ['d_single', ['d_last', T]]
    if fmt == 'O':
        return ['h_map', ['d_nth', ['t_' + ''.join(map(str, m['lam']))], I], T]
    if fmt == 'C1':
        g = ['t_' + ''.join(str(next((a for a in range(A) if m['delta'][s][a] == t), 0)) for s in range(Q) for t in range(Q))]
        return ['e_scan2', ['pair', ['d_nth', g, idx(S1, X, Q)], X], I]
    return ['e_bfs', ['d_nth', tab, idx(['d_head', I], ['d_last', I], A)], ['d_snoc', I, ['c_' + str(A)]]]


def literal_ops(progs):
    """Zero-arity kernel operators for every literal used (c_N numbers, t_<digits> tables), for measurement only."""
    names = set()

    def walk(p):
        if isinstance(p, list) and p and isinstance(p[0], str):
            if p[0][:2] in ('c_', 't_') and len(p) == 1:
                names.add(p[0])
            for c in p[1:]:
                walk(c)
    for p in progs:
        walk(p)
    ops = {}
    for n in names:
        if n.startswith('c_'):
            ops[n] = ((), 'number', (lambda v: lambda: v)(int(n[2:])))
        else:
            ops[n] = ((), 'list', (lambda v: lambda: list(v))([int(ch) for ch in n[2:]]))
    return ops


import contextlib  # noqa: E402


@contextlib.contextmanager
def _ops(ops):
    from exnihilo import cosmos
    added = [n for n in ops if n not in cosmos.OPS]
    for n in added:
        cosmos.OPS[n] = ops[n]
    try:
        yield
    finally:
        for n in added:
            cosmos.OPS.pop(n, None)


def measure(p, task):
    """nodes, depth, max fuel on visible + hidden, within all caps, long cases within caps (literal ops installed)."""
    from exnihilo.cosmos import MAX_NODES, MAX_DEPTH
    prim = task['cases'] + task['hidden']
    long_ = task['sm'].get('hidden_long') or []
    ok, fuel = semantics(p, prim)
    okl, fl = semantics(p, long_) if long_ else (None, None)
    return {'nodes': nodes(p), 'depth': _depth(p), 'fuel_max': fuel, 'correct': ok,
            'within_caps': bool(ok) and nodes(p) <= MAX_NODES and _depth(p) <= MAX_DEPTH and fuel <= 256 and verify(p, prim),
            'long_within_caps': (bool(okl) and fl <= 256 and verify(p, long_)) if long_ else None}


def main():
    import tasks as TK
    import prims
    from rei.solver import language, ab_ctx
    ts, src = TK.dev_tasks()
    out = []
    with language(), ab_ctx(), prims.installed():
        for t in ts:
            m = src[t['sm']['machine']]
            r = reference(t, m)
            v_lit, v_tab = (lit(r['program']) if r['program'] else None), table_ref(t, m)
            with _ops(literal_ops([p for p in (v_lit, v_tab) if p])):
                r['with_literals'] = measure(v_lit, t) if v_lit else None
                r['with_table'] = measure(v_tab, t)
                r['with_table']['program'] = v_tab
            out.append({'id': t['id'], 'format': t['sm']['format'], 'level': t['level'], **r})
            print(f"{t['id']:34s} {str(r['nodes']):>4s} d{r['depth']} fuel{r['fuel_max']} caps={r['within_caps']} "
                  f"bind={r['binding']} long={r['long_within_caps']}({r['long_fuel_max']}) | lit "
                  f"{(r['with_literals'] or {}).get('within_caps')} | table {r['with_table']['nodes']} "
                  f"{r['with_table']['within_caps']} long {r['with_table']['long_within_caps']}", file=sys.stderr)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
    return out


if __name__ == '__main__':
    main()
