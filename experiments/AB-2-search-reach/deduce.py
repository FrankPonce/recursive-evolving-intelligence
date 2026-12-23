"""AB-2: deductive decomposition in front of REI's enumerator (search reach). Development code.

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

import itertools, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1] / 'engine'
for p in (ENGINE, ENGINE / 'examples', HERE.parent / 'AB-1-recursive-abstraction'):
    sys.path.insert(0, str(p))
from exnihilo.cosmos import execute, dump, substitute, IDENT  # noqa: E402
from substrate_a4 import A4  # noqa: E402
from ca2_diag import solve as enum_solve, fits  # noqa: E402

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError)
A5 = {**A4, 'd_scan': (('list',), 'list', lambda x: [sum(x[:i + 1]) for i in range(len(x))])}

X = ['input']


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


def run(p, xs):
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
            un += [['d_mod', X, K(c)], ['d_div', X, K(c)]]
    un += [['abs', X], ['d_mul', X, X]]
    yield from un
    small = [c for c in cs if 0 < abs(c) <= 10 or c in (20, 50, 100)]
    for u in un:
        for c in small:
            yield ['add', u, K(c)]; yield ['d_mul', u, K(c)]
            if c > 0:
                yield ['d_mod', u, K(c)]; yield ['d_div', u, K(c)]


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
        for p in preds(kept, dropped):
            if time.perf_counter() > deadline:
                return
            try:
                if all((execute(p, x, {}) is True) == k for m, l in zip(mids, labels) for x, k in zip(m, l)):
                    yield ['h_filter', p, X]; break
            except ERR:
                pass
    if any(len(o) < len(m) for m, o in zip(mids, outs)):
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


def deduce(task, lib, seconds, max_chain=3):
    t0 = time.perf_counter(); deadline = t0 + seconds
    xs = [c['input'] for c in task['cases']]; outs = [c['output'] for c in task['cases']]
    rev_outs = [o[::-1] for o in outs]
    ops = STRUCT(lib)
    frontier = [(IDENT, xs)]; seen = {dump(xs)}
    for depth in range(max_chain + 1):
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
                    return None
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
    return None


def solve2(task, lib, seconds, deduce_frac=0.5):
    """Deduction first (with the library as structural steps), then plain enumeration with the library."""
    t0 = time.perf_counter()
    p = deduce(task, lib, deduce_frac * seconds)
    if p is not None:
        return p
    return enum_solve(task, [('list', b) for b in lib], max(0.0, seconds - (time.perf_counter() - t0)))
