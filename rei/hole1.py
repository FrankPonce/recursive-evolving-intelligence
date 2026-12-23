"""HOLE-1: partial reuse of a stored procedure by synthesizing only its holes (Astra's CROSS-1 directive; with lang-str,
who owns the typed synthesize interface). Development prototype; used by rei/transfer0.py's partial-reuse switch.

A stored program is PUNCHED at one region (or two constants) into a skeleton with typed holes, and only the holes are
solved for the new task, from its visible cases:
  int     a maximal constant subtree            data-derived constants (CONST-1 B), verified; two int holes: pairs
  fn      the body of a root map (h_map; e_mapi / e_mapw rows) over a hole-free list
                                                CONST-1's constraint pre-pass (solve_body), then LANG-2b induce.synthesize
  pred    the body of a root filter (h_filter) over a hole-free list
                                                CONST-1's filter constraint solvers (thresholds, residues, divisibility)
  binop   the operator of a binary arithmetic node (add, subtract, d_mul, d_mod, d_fdiv)     the 5 operators, verified
  cmp     a comparison node (d_gt(a, b), d_gt(b, a), equal(a, b))                         the 3 orientations, verified
A root reverse is looked through for fn / pred holes (element-wise maps and filters commute with reverse).
Solvers are looked up in SOLVERS by hole kind, so lang-str's typed synthesize can replace any of them without changing
the punching or the callers. Every filled program is verified on all visible cases by the kernel.
Charged through rei/work.py when a meter is active: one `generated` per filled candidate, `visits_logical` per element
pair read by a constraint derivation, kernel verifications as executions + visits.
"""
from __future__ import annotations

import itertools

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from rei import native_run  # noqa: E402

X = ['input']
ARITH = ('add', 'subtract', 'd_mul', 'd_mod', 'd_fdiv')
MAX_VARIANTS = 8
INT_CANDIDATES = 16
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)


def _charge(k, n=1):
    from rei import work
    m = work.active()
    if m is not None and n:
        m.charge(k, n)


def _fits(p, cases):
    try:
        return native_run.fits(cosmos.execute, p, cases)
    except ERR:
        return False


# ---- punching ---------------------------------------------------------------------------------------------------------
def _paths(p, path=()):
    yield path, p
    if isinstance(p, list) and p and isinstance(p[0], str):
        for i, c in enumerate(p[1:], 1):
            if isinstance(c, list):
                yield from _paths(c, path + (i,))


def _get(p, path):
    for i in path:
        p = p[i]
    return p


def _put(p, path, v):
    if not path:
        return v
    q = list(p); q[path[0]] = _put(p[path[0]], path[1:], v)
    return q


def punch(p):
    """Skeleton variants of p: [(kind, path)] holes, at most MAX_VARIANTS, broadest first (body holes, then operators,
    then constants)."""
    from rei.const1 import constant_value
    root, rev = (p[1], (1,)) if isinstance(p, list) and p and p[0] == 'reverse' and len(p) == 2 else (p, ())
    out = []
    if isinstance(root, list) and root and root[0] in ('h_map', 'e_mapi', 'e_mapw') and len(root) == 3:
        out.append([('fn', rev + (1,))])
    if isinstance(root, list) and root and root[0] == 'h_filter' and len(root) == 3:
        out.append([('pred', rev + (1,))])
    consts = []
    for path, q in _paths(p):
        if not isinstance(q, list) or not q:
            continue
        if q[0] in ARITH and len(q) == 3:
            out.append([('binop', path)])
        if q[0] in ('d_gt', 'equal') and len(q) == 3:
            out.append([('cmp', path)])
        v = constant_value(q)
        if v is not None and not any(path[:len(c)] == c for c in consts):
            consts.append(path)
    out += [[('int', c)] for c in consts]
    out += [[('int', a), ('int', b)] for a, b in itertools.combinations(consts, 2)]
    return out[:MAX_VARIANTS]


# ---- solvers (registry: lang-str's typed synthesize may replace any entry) ---------------------------------------------
def _root_mids(p, fn_path, task):
    """Element constraints for a body hole at fn_path: (op, list values per case, targets per case) or None."""
    hof_path = fn_path[:-1]
    hof = _get(p, hof_path)
    rev = bool(hof_path)                                   # under a root reverse
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    try:
        mids = native_run.run_all(cosmos.execute, hof[2], xs)
    except ERR:
        return None
    if rev:
        ys = [y[::-1] if isinstance(y, list) else y for y in ys]
    return hof[0], mids, ys


def solve_fn(p, path, task, deadline):
    from rei import const1
    got = _root_mids(p, path, task)
    if got is None:
        return []
    op, mids, ys = got
    if not all(isinstance(m, list) and isinstance(y, list) and len(m) == len(y) for m, y in zip(mids, ys)):
        return []
    rows, tg = [], []
    for m, y in zip(mids, ys):
        for i, (v, t) in enumerate(zip(m, y)):
            if type(v) is not int or type(t) is not int:
                return []
            rows.append({'x': v} if op == 'h_map' else ({'i': i, 'x': v} if op == 'e_mapi' else
                        {'l': m[i - 1] if i else v, 'x': v, 'r': m[i + 1] if i + 1 < len(m) else v}))
            tg.append(t)
    var = {'h_map': [('x', X)], 'e_mapi': [('i', ['d_head', X]), ('x', ['d_last', X])],
           'e_mapw': [('l', ['d_head', X]), ('x', ['d_head', ['d_tail', X]]), ('r', ['d_last', X])]}[op]
    _charge('visits_logical', len(rows))
    sw = dict(const1.SWITCHES); const1.SWITCHES.update(A=False, C=True)
    try:
        b = const1.solve_body(rows, tg, var)
    finally:
        const1.SWITCHES.clear(); const1.SWITCHES.update(sw)
    out = [b] if b is not None else []
    try:
        from rei import induce
        g = induce.Grammar(variables=var, constants=induce.data_constants([(r['x'], t) for r, t in zip(rows, tg)]))
        b2 = induce.synthesize(rows, tg, g, induce.Budget(deadline=deadline))
        if b2 is not None and dump(b2) not in {dump(q) for q in out}:
            out.append(b2)
    except ImportError:
        pass
    return out


def solve_pred(p, path, task, deadline):
    from rei import const1
    got = _root_mids(p, path, task)
    if got is None:
        return []
    op, mids, ys = got
    if not all(isinstance(m, list) and isinstance(y, list) for m, y in zip(mids, ys)):
        return []
    labels = [const1.subseq_labels(m, y) for m, y in zip(mids, ys)]
    if any(l is None for l in labels):
        return []
    kept = [v for m, l in zip(mids, labels) for v, k in zip(m, l) if k]
    dropped = [v for m, l in zip(mids, labels) for v, k in zip(m, l) if not k]
    if not all(type(v) is int for v in kept + dropped):
        return []
    _charge('visits_logical', len(kept) + len(dropped))
    out = []
    sw = dict(const1.SWITCHES); const1.SWITCHES.update(A=False)
    try:
        for name, holes, build, solve in const1.FILTER:
            for ps in solve(kept, dropped):
                out.append(build(*ps))
    finally:
        const1.SWITCHES.clear(); const1.SWITCHES.update(sw)
    return out


def solve_int(p, path, task, deadline):
    from rei.const1 import derived_constants, digits
    return [digits(c) for c in derived_constants(task)[:INT_CANDIDATES]]


def solve_binop(p, path, task, deadline):
    node = _get(p, path)
    return [[op] + node[1:] for op in ARITH if op != node[0]]


def solve_cmp(p, path, task, deadline):
    node = _get(p, path)
    a, b = node[1], node[2]
    return [v for v in (['d_gt', a, b], ['d_gt', b, a], ['equal', a, b]) if dump(v) != dump(node)]


SOLVERS = {'fn': solve_fn, 'pred': solve_pred, 'int': solve_int, 'binop': solve_binop, 'cmp': solve_cmp}


def fill(p, task, deadline, clock, stats=None):
    """First verified partial reuse of p for task: (program, hole kinds) or (None, None)."""
    stats = stats if stats is not None else {}
    for variant in punch(p):
        if clock() > deadline:
            return None, None
        cand = [SOLVERS[k](p, path, task, deadline) for k, path in variant]
        for combo in itertools.product(*[c[:INT_CANDIDATES] for c in cand]):
            q = p
            for (k, path), v in zip(variant, combo):
                q = _put(q, path, v)
            if dump(q) == dump(p):
                continue
            _charge('generated'); stats['partial_tried'] = stats.get('partial_tried', 0) + 1
            if _fits(q, task['cases']):
                return q, [k for k, _ in variant]
            if clock() > deadline:
                return None, None
    return None, None
