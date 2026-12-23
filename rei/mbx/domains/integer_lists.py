"""Integer-list domain: exact relational predicates, REI-compatible scores, and program structure.

Everything here is a pure function of frozen values (`rei.mbx.types.freeze`) and returns exact results: booleans,
ints, Fractions or None (undefined). Floats from the data are handled through their exact binary value; booleans are
never numbers (cosmos.kind distinguishes them, and so does this module).

`similarity_exact` and `one_step` reproduce engine/exnihilo/semantic_memory.similarity and rei.solver.Rei.one_step
(tests compare them); the exact version of the similarity uses the rationals 35/100 and 65/100 where the engine uses
the doubles 0.35 and 0.65, so its Q12 value may differ from the float's by at most 1. The historical ACT ranking is
never recomputed here: CTX's float scores and order are passed in unchanged.
"""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
from typing import Optional

from rei.mbx.fixedpoint import frac_of
from rei.mbx.types import canon, thaw

IDENT = ('input',)
HIGHER = frozenset({'h_map', 'h_filter', 'e_mapi', 'e_mapw', 'e_filteri', 'e_filterw', 'e_scan2', 'e_scan2h', 'e_fix'})
# higher-order operators: REI's h_map/h_filter (substrates.HIGHER_OPS) and positional e_* (engine positional.HIGHER);
# a function argument binds its own input

# ---- value kinds (cosmos.kind semantics) ----------------------------------------------------------------------------


def kind(v) -> str:
    if type(v) is bool:
        return 'bool'
    if type(v) in (int, float):
        return 'number'
    if isinstance(v, str):
        return 'text'
    if isinstance(v, tuple):
        return 'list'
    if v is None:
        return 'null'
    return 'other'


def is_num(v) -> bool:
    return type(v) in (int, float)


def is_int(v) -> bool:
    return type(v) is int


def is_list(v) -> bool:
    return isinstance(v, tuple)


def num_list(v) -> bool:
    return is_list(v) and all(is_num(e) for e in v)


def ms(v) -> Counter:
    return Counter(canon(e) for e in v)


def subseq(a, b) -> bool:
    """a is a subsequence of b (canonical element equality)."""
    it = iter(canon(e) for e in b)
    return all(any(x == y for y in it) for x in (canon(e) for e in a))


# ---- per-case predicates on (x, y): True / False / None (undefined) -------------------------------------------------

def _lists(x, y):
    return is_list(x) and is_list(y)


def p_len_eq(x, y): return (len(y) == len(x)) if _lists(x, y) else None
def p_len_lt(x, y): return (len(y) < len(x)) if _lists(x, y) else None
def p_len_gt(x, y): return (len(y) > len(x)) if _lists(x, y) else None


def _sorted(v, desc=False):
    if not num_list(v) or len(v) < 2:
        return None
    pairs = zip(v, v[1:])
    return all(frac_of(a) >= frac_of(b) for a, b in pairs) if desc else all(frac_of(a) <= frac_of(b) for a, b in pairs)


def p_in_sorted(x, y): return _sorted(x)
def p_out_sorted(x, y): return _sorted(y)
def p_in_desc(x, y): return _sorted(x, True)
def p_out_desc(x, y): return _sorted(y, True)
def p_out_unique(x, y): return (len(set(canon(e) for e in y)) == len(y)) if is_list(y) else None


def p_dup_preserved(x, y):
    if not _lists(x, y):
        return None
    cx, cy = ms(x), ms(y)
    shared = set(cx) & set(cy)
    if not shared:
        return None
    return all(cx[k] == cy[k] for k in shared)


def p_out_subseq_in(x, y): return subseq(y, x) if _lists(x, y) else None
def p_in_subseq_out(x, y): return subseq(x, y) if _lists(x, y) else None
def p_reverse(x, y): return ([canon(e) for e in y] == [canon(e) for e in reversed(x)]) if _lists(x, y) else None
def p_perm(x, y): return (ms(x) == ms(y)) if _lists(x, y) else None


def p_multisubset(x, y):
    if not _lists(x, y):
        return None
    cx, cy = ms(x), ms(y)
    return all(cy[k] <= cx[k] for k in cy)


def p_subset(x, y): return (set(ms(y)) <= set(ms(x))) if _lists(x, y) else None
def p_new_elems(x, y): return bool(set(ms(y)) - set(ms(x))) if _lists(x, y) else None
def p_all_new(x, y): return (len(y) > 0 and not (set(ms(y)) & set(ms(x)))) if _lists(x, y) else None


def p_prefix(x, y):
    return ([canon(e) for e in y] == [canon(e) for e in x[:len(y)]] and len(y) <= len(x)) if _lists(x, y) else None


def p_suffix(x, y):
    if not _lists(x, y):
        return None
    return len(y) <= len(x) and [canon(e) for e in y] == [canon(e) for e in x[len(x) - len(y):]]


def p_head_agree(x, y): return (canon(y[0]) == canon(x[0])) if _lists(x, y) and x and y else None
def p_last_agree(x, y): return (canon(y[-1]) == canon(x[-1])) if _lists(x, y) and x and y else None


def pos_agree(x, y) -> Optional[Fraction]:
    if not _lists(x, y):
        return None
    return Fraction(sum(canon(a) == canon(b) for a, b in zip(x, y)), max(len(x), len(y), 1))


def p_sum_preserved(x, y):
    if not (num_list(x) and num_list(y)):
        return None
    return sum(map(frac_of, x)) == sum(map(frac_of, y))


def _numeric_out(x, y, nonempty=False):
    """Defined only for a numeric (non-boolean) output from a numeric-list input."""
    return is_num(y) and num_list(x) and (len(x) > 0 or not nonempty)


def p_int_eq_sum(x, y): return frac_of(y) == sum(map(frac_of, x)) if _numeric_out(x, y) else None
def p_int_eq_max(x, y): return frac_of(y) == max(map(frac_of, x)) if _numeric_out(x, y, True) else None
def p_int_eq_min(x, y): return frac_of(y) == min(map(frac_of, x)) if _numeric_out(x, y, True) else None
def p_int_eq_len(x, y): return frac_of(y) == len(x) if _numeric_out(x, y) else None
def p_int_in_x(x, y): return any(frac_of(y) == frac_of(e) for e in x) if _numeric_out(x, y) else None


def _eq_num(x, y):
    return num_list(x) and num_list(y) and len(x) == len(y) and len(x) > 0


def p_elem_offset(x, y):
    if not _eq_num(x, y):
        return None
    return len({frac_of(b) - frac_of(a) for a, b in zip(x, y)}) == 1


def p_elem_ge(x, y): return all(frac_of(b) >= frac_of(a) for a, b in zip(x, y)) if _eq_num(x, y) else None
def p_elem_le(x, y): return all(frac_of(b) <= frac_of(a) for a, b in zip(x, y)) if _eq_num(x, y) else None


def p_max_kept(x, y):
    if not (num_list(x) and num_list(y) and x and y):
        return None
    return max(map(frac_of, y)) == max(map(frac_of, x))


def p_min_kept(x, y):
    if not (num_list(x) and num_list(y) and x and y):
        return None
    return min(map(frac_of, y)) == min(map(frac_of, x))


def affine_all(cases) -> Optional[bool]:
    """One rational pair (a, b) with y_i = a x_i + b for every element of every equal-length numeric case.
    None (undefined) when there are no such elements or fewer than two distinct x values (degenerate)."""
    pairs = [(frac_of(a), frac_of(b)) for x, y in cases if _eq_num(x, y) for a, b in zip(x, y)]
    xs = sorted({a for a, _ in pairs})
    if len(xs) < 2:
        return None
    (x1, y1) = next(p for p in pairs if p[0] == xs[0])
    (x2, y2) = next(p for p in pairs if p[0] == xs[1])
    a = (y2 - y1) / (x2 - x1)
    b = y1 - a * x1
    return all(yv == a * xv + b for xv, yv in pairs)


# ---- frac over cases -------------------------------------------------------------------------------------------------

def frac_true(cases, pred) -> Optional[Fraction]:
    """Fraction of cases where pred holds, over the cases where it is defined; None if defined on none."""
    vals = [pred(x, y) for x, y in cases]
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return Fraction(sum(bool(v) for v in vals), len(vals))


# ---- REI-compatible scores -------------------------------------------------------------------------------------------

def similarity_exact(a, b) -> Fraction:
    """engine/exnihilo/semantic_memory.similarity with exact rationals (35/100, 65/100, 1/10)."""
    if canon(a) == canon(b):
        return Fraction(1)
    if kind(a) != kind(b):
        return Fraction(0)
    if is_list(a):
        n = max(len(a), len(b), 1)
        return Fraction(35, 100) * (1 - Fraction(abs(len(a) - len(b)), n)) + \
            Fraction(65, 100) * Fraction(sum(canon(x) == canon(y) for x, y in zip(a, b)), n)
    return Fraction(1, 10)


def one_step(outs, ys) -> Fraction:
    """rei.solver.Rei.one_step on frozen values: 3, 1, 1/2 or 0 (same rules, same order)."""
    outs = [thaw(o) for o in outs]
    ys = [thaw(y) for y in ys]
    if not all(isinstance(o, list) for o in outs) or not all(isinstance(y, list) for y in ys):
        return Fraction(0)
    d = lambda v: canon(v)  # noqa: E731
    if all(d(o) == d(y) for o, y in zip(outs, ys)):
        return Fraction(3)
    if all(len(o) == len(y) for o, y in zip(outs, ys)):
        f, ok = {}, True
        for o, y in zip(outs, ys):
            for a, b in zip(o, y):
                if f.setdefault(d(a), d(b)) != d(b):
                    ok = False
        if ok:
            return Fraction(1)
    if all(sorted(map(d, o)) == sorted(map(d, y)) for o, y in zip(outs, ys)):
        return Fraction(1)
    lab, ok = {}, True
    for o, y in zip(outs, ys):
        j = 0
        for a in o:
            keep = j < len(y) and d(a) == d(y[j])
            j += keep
            if lab.setdefault(d(a), keep) != keep:
                ok = False
        if j < len(y):
            ok = False
    if ok and any(len(o) > len(y) for o, y in zip(outs, ys)):
        return Fraction(1)
    if all(o[:len(y)] == y or (len(y) <= len(o) and o[len(o) - len(y):] == y) for o, y in zip(outs, ys)):
        return Fraction(1, 2)
    return Fraction(0)


# ---- program structure -----------------------------------------------------------------------------------------------

OP_CATEGORIES = (
    ('hof_map', {'h_map', 'e_mapi', 'e_mapw'}),
    ('hof_filter', {'h_filter', 'e_filteri', 'e_filterw'}),
    ('aggregate', {'sum', 'd_product', 'd_max', 'd_min', 'length'}),
    ('ordering', {'sort', 'd_nsort', 'reverse'}),
    ('slicing', {'d_take', 'd_drop', 'd_tail', 'd_init', 'd_every2'}),
    ('indexing', {'d_head', 'd_last', 'd_nth'}),
    ('construction', {'d_cons', 'd_snoc', 'd_single', 'concat', 'pair', 'zip', 'flatten'}),
    ('set_multiset', {'unique', 'intersect', 'histogram'}),
    ('arith_binary', {'add', 'subtract', 'd_mul', 'd_fdiv', 'd_mod'}),
    ('arith_unary', {'abs'}),
    ('sequence', {'delta', 'd_scan', 'adjacent'}),
    ('predicate', {'equal', 'd_gt', 'd_even'}),
    ('conditional', {'d_ifl', 'd_ifn'}),
    ('constant', {f'd_k{i}' for i in range(10)}),
    ('input', {'input'}),
    ('structure_text', {'chars', 'words', 'lines', 'lower', 'render', 'rows', 'columns', 'items', 'keys', 'values',
                        'graph'}),
    ('library_call', set()),          # d_l + 8 hex
    ('memory_call', set()),           # d_m + 10 hex
    ('other', set()),
    ('hof_scan_fix', {'e_scan2', 'e_scan2h', 'e_fix'}),
)
CATEGORY_NAMES = tuple(n for n, _ in OP_CATEGORIES)
_CAT_OF = {op: i for i, (_, ops) in enumerate(OP_CATEGORIES) for op in ops}


def _is_lib(op):
    return len(op) == 11 and op.startswith('d_l') and all(c in '0123456789abcdef' for c in op[3:])


def _is_mem(op):
    return len(op) == 13 and op.startswith('d_m') and all(c in '0123456789abcdef' for c in op[3:])


def category(op: str) -> int:
    if op in _CAT_OF:
        return _CAT_OF[op]
    if _is_lib(op):
        return CATEGORY_NAMES.index('library_call')
    if _is_mem(op):
        return CATEGORY_NAMES.index('memory_call')
    return CATEGORY_NAMES.index('other')


def nodes(p):
    """All nodes of a program (pre-order), including the input variable."""
    out, stack = [], [p]
    while stack:
        q = stack.pop()
        if isinstance(q, tuple) and q and isinstance(q[0], str):
            out.append(q)
            stack.extend(c for c in reversed(q[1:]) if isinstance(c, tuple))
    return out


def depth(p) -> int:
    if not (isinstance(p, tuple) and p and isinstance(p[0], str)):
        return 0
    return 1 + max((depth(c) for c in p[1:] if isinstance(c, tuple)), default=0)


def ops_of(p):
    return [q[0] for q in nodes(p)]


def expanded_size(p, deps: dict, cap: int = 512) -> Optional[int]:
    """Node count with private dependencies inlined (a call [n, arg] becomes n's body with the input replaced by arg;
    a higher-order function body binds its own input). None if over `cap` or cyclic."""
    memo = {}

    def E(q, stack):
        if q == IDENT:
            return 0, 1
        op = q[0]
        if op in HIGHER:
            n = 1 + len(nodes(q[1]))
            i = 0
            for c in q[2:]:
                cn, ci = E(c, stack)
                n += cn; i += ci
            return n, i
        if op in deps and len(q) == 2:
            if op in stack:
                raise RecursionError('cyclic dependency')
            if op not in memo:
                memo[op] = E(deps[op], stack | {op})
            bn, bi = memo[op]
            cn, ci = E(q[1], stack)
            return bn + bi * cn, bi * ci
        n, i = 1, 0
        for c in q[1:]:
            if isinstance(c, tuple):
                cn, ci = E(c, stack)
                n += cn; i += ci
        if n + i > cap:
            raise OverflowError
        return n, i
    try:
        n, i = E(p, frozenset())
    except (RecursionError, OverflowError):
        return None
    return n + i if n + i <= cap else None
