"""REI's structured decomposition (deduction) component, derived from experiments/AB-2-search-reach/deduce.py (AB-2,
commit 7c64fb2) for REI's single entry point (rei/solver.py). Differences from the AB-2 file, and only these:
  - it runs in REI's language (rei.solver.language(): language v2's d_nsort plus REI's extras), not AB-2's substrate A5;
  - floor division is REI's extra operator d_fdiv (AB-2 called it d_div, which language v2's numeric layer uses for
    true division, so the two cannot share a name).
AB-2's original docstring follows.
AB-2: deductive decomposition in front of REI's enumerator (search reach). Development code.

REI's plain search enumerates whole programs bottom-up and reaches about depth 3 in 10 s. Natural list concepts are
pipelines of structural steps around one element-wise core (a map body or a filter condition), often with constants
above 9. This module splits a task the way programming-by-example systems do (FlashFill-style witness functions):

  pipeline = structural chain (0-3 steps) -> optional CORE -> optional reverse
  structural steps: unary list->list primitives (reverse, numeric sort, tail, init, every-other, unique, neighbour
                    differences, cumulative sum, take/drop k) and every list->list macro in REI's library
  CORE: map f       the chain's output and the target align element by element; f: number -> number is found by a
                    small enumeration over (x, y) pairs, with constants read from the data
        filter p    the target is a subsequence of the chain's output; p is learned from kept vs dropped elements,
                    thresholds chosen from the data (round numbers preferred, for generalisation)
        filter-map  keep with p, then map with f (p from a fixed family, f deduced on the kept elements)

Every candidate is assembled as an ordinary REI program (h_map / h_filter / A5 operators), executed by the engine and
accepted only if it reproduces every visible case. So results stay verifiable and compressible into the library.
`solve2` runs deduction first, then plain enumeration (with the library) for the rest of the budget.
"""
from __future__ import annotations

import itertools, os, sys, time
from pathlib import Path

from rei import engine as _engine  # noqa: F401  (puts engine/ and engine/examples on sys.path)
from exnihilo.cosmos import execute, dump, substitute, IDENT  # noqa: E402
import ca2_diag  # noqa: E402
from ca2_diag import solve as enum_solve  # noqa: E402
from rei import native_run  # noqa: E402

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError)
# NATIVE-3 port 2: the execution-heavy loops (structural steps, predicate scans) in native calls (rei/native_deduce.py;
# exact: same order, early exits, errors and work charges). Default off: frozen backends keep the Python loops.
NATIVE = False


def _native():
    if not NATIVE:
        return None
    from rei import native_deduce
    return native_deduce.context()

X = ['input']
# LANG-2b (docs/research/lang-2b-prereg.md): higher-order body induction, rei/induce.py. None (default): deduce unchanged.
INDUCE = None
# RELATIVE-1 (experiments/RELATIVE-1/RULE.md, frozen): filters and maps whose body also reads one aggregate of the list the
# core reads. On the input: after its other cores have failed. Behind one or two steps (AMENDMENT-1): one pass per depth, whose
# first fit is returned only where deduce would return nothing. ON by default since the ADOPT verdict (experiments/RELATIVE-1/RESULT.md);
# REI_RELATIVE=0 or REI_LEGACY_DEFAULTS=1: off, deduce's results and charges as before. rei.defaults.apply follows the same rule.
def relative_default(legacy): return {'0': False, '1': True}.get(os.environ.get('REI_RELATIVE', ''), not legacy)


RELATIVE = relative_default(os.environ.get('REI_LEGACY_DEFAULTS', '') == '1')
RELATIVE_DEPTH = 2                                              # chain depths 0 to 2
RELATIVE_STATS = {'tries': 0, 'units': 0, 'answers': 0}         # cumulative: candidates tested, work units spent on them, answers returned


def K(n):
    """DSL expression for integer n (digit constants only exist as d_k0..d_k9)."""
    if n < 0:
        return ['subtract', ['d_k0', X], K(-n)]
    if n <= 9:
        return [f'd_k{n}', X]
    ten = ['d_mul', ['d_k5', X], ['d_k2', X]]
    a, b = divmod(n, 10)
    hi = ['d_mul', K(a), ten] if a > 1 else ten
    return hi if b == 0 else ['add', hi, K(b)]


def STRUCT(lib):
    ops = [['reverse', X], ['d_nsort', X], ['d_tail', X], ['d_init', X], ['d_every2', X], ['unique', X],
           ['delta', X], ['d_scan', X]]
    ops += [['d_take', X, K(k)] for k in range(1, 7)] + [['d_drop', X, K(k)] for k in range(2, 4)]
    return ops + [list(b) for b in lib]


def fits(p, cases):
    """ca2_diag.fits, with ca2_diag's own binding of execute: work mode does not patch that module, so these runs are not charged"""
    try: return native_run.fits(ca2_diag.execute, p, cases)
    except ca2_diag.ERR: return False


def run(p, xs):
    nd = _native()
    if nd is not None:
        return nd.run(p, xs)
    out = []
    for x in xs:
        try:
            out.append(execute(p, x, {}))
        except ERR:
            return None
    return out


# ---- number -> number bodies -------------------------------------------------------------------------------------
def consts(pairs):
    c = set(range(0, 11)) | {20, 25, 50, 100}
    for x, y in pairs[:12]:
        for v in (y - x, x - y, y):
            if -100 <= v <= 200:
                c.add(v)
        if x and y % x == 0 and abs(y // x) <= 20:
            c.add(y // x)
    return sorted(c, key=lambda v: (abs(v) % 10 != 0, abs(v)))


def bodies(cs):
    yield X
    un = []
    for c in cs:
        un += [['add', X, K(c)], ['subtract', X, K(c)], ['subtract', K(c), X], ['d_mul', X, K(c)]]
        if c > 0:
            un += [['d_mod', X, K(c)], ['d_fdiv', X, K(c)]]
    un += [['abs', X], ['d_mul', X, X]]
    yield from un
    small = [c for c in cs if 0 < abs(c) <= 10 or c in (20, 50, 100)]
    for u in un:
        for c in small:
            yield ['add', u, K(c)]; yield ['d_mul', u, K(c)]
            if c > 0:
                yield ['d_mod', u, K(c)]; yield ['d_fdiv', u, K(c)]


def find_body(pairs, deadline):
    if not pairs:
        return None
    seen = {}
    for x, y in pairs:                       # must be a function of the element
        if seen.setdefault(x, y) != y:
            return None
    for b in bodies(consts(pairs)):
        if time.perf_counter() > deadline:
            return None
        try:
            if all(execute(b, x, {}) == y for x, y in pairs):
                return b
        except ERR:
            pass
    return None


# ---- predicates -------------------------------------------------------------------------------------------------
def thresholds(kept, dropped):
    out = []
    if kept and dropped:
        lo, hi = max(dropped), min(kept)            # x > c : all kept > c >= all dropped
        if lo < hi:
            out += sorted(range(lo, hi), key=lambda c: (c % 10 != 0, c % 5 != 0, -c))[:2]
        lo2, hi2 = max(kept), min(dropped)          # x < c : all kept < c <= all dropped
        if lo2 < hi2:
            out += [('lt', c) for c in sorted(range(lo2 + 1, hi2 + 1), key=lambda c: (c % 10 != 0, c % 5 != 0, c))[:2]]
    return out


def preds(kept=None, dropped=None):
    ps = [['d_even', X], ['equal', ['d_mod', X, K(2)], K(1)]]
    for k in range(3, 11):
        for r in range(k):
            ps.append(['equal', ['d_mod', X, K(k)], K(r)])
    if kept is not None:
        for t in thresholds(kept, dropped):
            ps.insert(0, ['d_gt', K(t[1]), X] if isinstance(t, tuple) else ['d_gt', X, K(t)])
    else:
        for c in list(range(5, 100, 5)):
            ps.append(['d_gt', X, K(c)]); ps.append(['d_gt', K(c), X])
    return ps


def subseq_labels(mid, out):
    i, keep = 0, []
    for v in mid:
        if i < len(out) and v == out[i]:
            keep.append(True); i += 1
        else:
            keep.append(False)
    return keep if i == len(out) else None


# ---- cores that read an aggregate of the whole list (RELATIVE-1) ---------------------------------------------------
_V, _A, _NO = ['d_head', X], ['d_last', X], ['d_even', ['d_k1', X]]              # on a row [element, aggregate]; false
AGGREGATES = ('sum', 'length', 'd_max', 'd_min', 'd_head', 'd_last')
RELATIVE_PREDS = (['d_gt', _V, _A], ['d_gt', _A, _V], ['equal', _V, _A], ['equal', ['equal', _V, _A], _NO],
                  ['equal', ['d_gt', _A, _V], _NO], ['equal', ['d_gt', _V, _A], _NO])        # > < = != >= <=
RELATIVE_BODIES = (['subtract', _V, _A], ['subtract', _A, _V], ['sum', X], ['d_fdiv', _V, _A], ['d_mod', _V, _A])


def short_constants(p):
    """A digit constant ignores its argument: let it read the input instead of repeating the whole chain (same value, less depth)."""
    if p[0][:3] == 'd_k' and p[0][3:].isdigit():
        return [p[0], X]
    return [p[0], *(short_constants(c) for c in p[1:])]


def relative_program(kind, body, agg, chain, rev=False):
    """body is over a row [element, aggregate]. The aggregate is repeated to the list's length by a cumulative sum over
    [A, 0, 0, ...] and zipped with the list (experiments/RELATIVE-1/STEP0.md). rev: the reversed answer, by reversing the
    list inside the rows; the aggregate is still taken of the chain's output."""
    row = ['d_tail', ['flatten', X]]                            # the operators below hand their body [index, [element, aggregate]]
    core = ['zip', ['reverse', X] if rev else X, ['d_scan', ['d_cons', [agg, X], ['h_map', ['d_k0', X], X]]]]
    if kind == 'filter':
        core = ['e_mapi', substitute(_V, row), ['e_filteri', substitute(body, row), core]]
    else:
        core = ['e_mapi', substitute(body, row), core]
    return short_constants(substitute(core, chain))


def _relative_fits(kind, body, mids, aggs, target):
    try:
        for m, a, o in zip(mids, aggs, target):
            if kind == 'map':
                for v, y in zip(m, o):
                    if execute(body, [v, a], {}) != y:
                        return False
                continue
            i = 0
            for v in m:
                if execute(body, [v, a], {}) is True:
                    if i == len(o) or o[i] != v:
                        return False
                    i += 1
            if i != len(o):
                return False
        return True
    except ERR:
        return False


def _ints(vs):
    return all(isinstance(v, list) and all(type(x) is int for x in v) for v in vs)


def relative_candidates(chain, mids, targets, deadline):
    """Programs whose core is a relative filter or map and gives the target on every visible case. targets: ((outputs, reversed?), ...)."""
    if not _ints(mids):
        return
    aggs = {}
    for target, rev in targets:
        if not _ints(target):
            continue
        if all(len(m) == len(o) for m, o in zip(mids, target)):
            if all(m == o for m, o in zip(mids, target)):
                continue
            kind, tests = 'map', RELATIVE_BODIES
        elif all(subseq_labels(m, o) is not None for m, o in zip(mids, target)):
            kind, tests = 'filter', RELATIVE_PREDS
        else:
            continue
        for g in AGGREGATES:
            if g not in aggs:
                aggs[g] = run([g, X], mids)
            if aggs[g] is None or len(set(aggs[g])) < 2:         # guard: a constant aggregate is a constant threshold in disguise
                continue
            for body in tests:
                if time.perf_counter() > deadline:
                    return
                RELATIVE_STATS['tries'] += 1
                if _relative_fits(kind, body, mids, aggs[g], target):
                    yield relative_program(kind, body, g, chain, rev)


def _relative(task, states, outs, rev_outs, deadline):
    """The first relative program over these chain states, in order, that fits the visible cases, or None. Its work goes to
    RELATIVE_STATS['units']."""
    from rei import work
    meter = work.active(); u0 = meter.units() if meter is not None else 0
    targets = ((outs, False),) if rev_outs == outs else ((outs, False), (rev_outs, True))
    try:
        for chain, mids in states:
            if time.perf_counter() > deadline:
                return None
            for p in relative_candidates(chain, mids, targets, deadline):
                if fits(p, task['cases']):
                    return p
        return None
    finally:
        if meter is not None:
            RELATIVE_STATS['units'] += meter.units() - u0


def _answer(p):
    """deduce ends with the relative program p (None: with nothing)."""
    if p is not None:
        RELATIVE_STATS['answers'] += 1
    return p


# ---- the decomposition search ------------------------------------------------------------------------------------
def candidates_for(mids, outs, deadline):
    """Programs core(mid) such that core(mids[i]) == outs[i] (core over IDENT)."""
    if all(m == o for m, o in zip(mids, outs)):
        yield IDENT
    if all(len(m) == len(o) for m, o in zip(mids, outs)) and any(m != o for m, o in zip(mids, outs)):
        b = find_body([(x, y) for m, o in zip(mids, outs) for x, y in zip(m, o)], deadline)
        if b is not None:
            yield ['h_map', b, X]
    labels = [subseq_labels(m, o) for m, o in zip(mids, outs)]
    if all(l is not None for l in labels) and any(not all(l) for l in labels):
        kept = [x for m, l in zip(mids, labels) for x, k in zip(m, l) if k]
        dropped = [x for m, l in zip(mids, labels) for x, k in zip(m, l) if not k]
        nd = _native()
        if nd is not None:
            ps = preds(kept, dropped)
            idx, stop = nd.label_scan(ps, [(x, k) for m, l in zip(mids, labels) for x, k in zip(m, l)], deadline)
            if stop == 'deadline':
                return
            if idx is not None:
                yield ['h_filter', ps[idx], X]
        for p in (preds(kept, dropped) if nd is None else ()):
            if time.perf_counter() > deadline:
                return
            try:
                if all((execute(p, x, {}) is True) == k for m, l in zip(mids, labels) for x, k in zip(m, l)):
                    yield ['h_filter', p, X]; break
            except ERR:
                pass
    if any(len(o) < len(m) for m, o in zip(mids, outs)):
        nd = _native()
        if nd is not None:
            ps, i, lens = preds(), 0, [len(o) for o in outs]
            while True:
                idx, ks, stop = nd.filter_scan(ps, mids, lens, i, deadline)
                if stop == 'deadline':
                    return
                if idx is None:
                    break
                b = find_body([(x, y) for k, o in zip(ks, outs) for x, y in zip(k, o)], deadline)
                if b is not None:
                    yield ['h_map', b, ['h_filter', ps[idx], X]]
                i = idx + 1
            return
        for p in preds():
            if time.perf_counter() > deadline:
                return
            try:
                ks = [[x for x in m if execute(p, x, {}) is True] for m in mids]
            except ERR:
                continue
            if all(len(k) == len(o) for k, o in zip(ks, outs)) and any(len(k) < len(m) for k, m in zip(ks, mids)):
                b = find_body([(x, y) for k, o in zip(ks, outs) for x, y in zip(k, o)], deadline)
                if b is not None:
                    yield ['h_map', b, ['h_filter', p, X]]


ARGS = None     # TYPES-1 (rei/types1.py first_step), set only inside a front-door task: ARGS(task, deadline) -> a program or None
PROBE = None    # observation hook (rei/observe.py, failure profiler): PROBE(depth, frontier size); None: nothing runs


def deduce(task, lib, seconds, max_chain=3):
    t0 = time.perf_counter(); deadline = t0 + seconds
    xs = [c['input'] for c in task['cases']]; outs = [c['output'] for c in task['cases']]
    if ARGS is not None:
        p = ARGS(task, deadline)
        if p is not None:
            return p
    rev_outs = [o[::-1] for o in outs]
    ops = STRUCT(lib)
    frontier = [(IDENT, xs)]; seen = {dump(xs)}
    kept = None                                                 # RELATIVE-1: a relative fit behind steps, only if nothing else is found
    for depth in range(max_chain + 1):
        if PROBE is not None:
            PROBE(depth, len(frontier))
        if RELATIVE and kept is None and 0 < depth <= RELATIVE_DEPTH:      # AMENDMENT-1: one pass before these states' own cores
            kept = _relative(task, frontier, outs, rev_outs, deadline)
        nxt = []
        for chain, mids in frontier:
            for target, suffix in ((outs, None), (rev_outs, ['reverse', X])):
                for core in candidates_for(mids, target, deadline):
                    p = substitute(core, chain)
                    if suffix is not None:
                        p = substitute(suffix, p)
                    if fits(p, task['cases']):
                        return p
                if time.perf_counter() > deadline:
                    return _answer(kept)
            if INDUCE is not None and depth <= INDUCE.max_depth:      # LANG-2b body induction (rei/induce.py); off: None
                for target, suffix in ((outs, None), (rev_outs, ['reverse', X])):
                    for core in INDUCE.cores(mids, target, deadline, depth):
                        p = substitute(core, chain)
                        if suffix is not None:
                            p = substitute(suffix, p)
                        if fits(p, task['cases']):
                            INDUCE.note(p)                  # provenance (recorded only)
                            return p
                    if time.perf_counter() > deadline:
                        return _answer(kept)
            if RELATIVE and depth == 0:                         # RELATIVE-1 on the input: after its other cores, returned at once
                p = _relative(task, frontier, outs, rev_outs, deadline)
                if p is not None:
                    return _answer(p)
                if time.perf_counter() > deadline:
                    return _answer(kept)
            if depth < max_chain:
                for op in ops:
                    m2 = run(op, mids)
                    if m2 is None or not all(isinstance(v, list) for v in m2):
                        continue
                    key = dump(m2)
                    if key in seen:
                        continue
                    seen.add(key); nxt.append((substitute(op, chain), m2))
        frontier = nxt
    return _answer(kept)


def solve2(task, lib, seconds, deduce_frac=0.5):
    """Deduction first (with the library as structural steps), then plain enumeration with the library."""
    t0 = time.perf_counter()
    p = deduce(task, lib, deduce_frac * seconds)
    if p is not None:
        return p
    return enum_solve(task, [('list', b) for b in lib], max(0.0, seconds - (time.perf_counter() - t0)))
