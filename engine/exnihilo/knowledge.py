"""Knowledge layer: how Genesis turns experience into reusable executable knowledge.

Consolidated (2026-12-01) from the experiments that worked (docs/RESULTS.md CA2, DC):
  compress        library from solutions: subtrees recurring in >= 2 solutions, ranked by (uses-1)*(size-1) (Stitch-like)
  fit_grammar     price every production (operator or library entry) by its frequency in solutions: 1 / 2 / 3 levels
  discover_laws   candidate inverse laws g(f(x)) = x among unary list steps (finite-sample hypotheses, not proofs)
Pure functions over bounded JSON programs; no I/O. The experiment scripts keep their own copies for reproducibility.
"""
import random

from . import cosmos
from .cosmos import OPS, IDENT, dump, execute, infer, redundant, size, substitute, contains_memory

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)


def subtrees(q):
    yield q
    for c in q[1:]:
        if isinstance(c, list): yield from subtrees(c)


def compress(programs, k=8, kind='list'):
    """Top-k recurring subtrees (size >= 3, non-redundant, input kind `kind`, output kind `kind`)."""
    counts = {}
    for p in programs:
        for q in {dump(x): x for x in subtrees(p) if x != IDENT and size(x) >= 3 and not redundant(x)}.values():
            counts.setdefault(dump(q), [q, 0])[1] += 1
    cands = sorted(((q, c) for q, c in counts.values() if c >= 2), key=lambda x: (-(x[1] - 1) * (size(x[0]) - 1), dump(x[0])))
    out = []
    for q, _ in cands:
        try:
            if infer(q, kind, {}) == kind: out.append(q)
        except ERR: pass
        if len(out) == k: break
    return out


def operators(p):
    if isinstance(p, list) and p and isinstance(p[0], str) and len(p) > 1:
        yield p[0]
        for c in p[1:]: yield from operators(c)


def fit_grammar(solutions, library):
    """Frequency tiers: top 30 % of used productions cost 1 level, other used ones 2, unused 3 (never forbidden).
    Returns (op_cost, library_costs)."""
    ops = sorted(OPS) + sorted(cosmos.HIGHER)
    cnt = {op: 0 for op in ops}
    for p in solutions:
        for op in operators(p): cnt[op] = cnt.get(op, 0) + 1
    lc = [sum(1 for p in solutions if contains_memory(p, [b])) for b in library]
    used = sorted([c for c in list(cnt.values()) + lc if c > 0], reverse=True)
    if not used: return {}, [1] * len(library)
    hi = used[max(0, int(len(used) * 0.3) - 1)]
    tier = lambda c: 1 if c >= hi else (2 if c > 0 else 3)
    return {op: tier(c) for op, c in cnt.items()}, [tier(c) for c in lc]


def _apply(f, p):
    return [f[1], p] if f[0] == 'op' else substitute(f[1], p)


def discover_laws(library, n_probe=40, seed=0):
    """Candidate inverse pairs (f, g) with g(f(x)) = x on random lists; f, g are ('op', name) or ('macro', body)."""
    rng = random.Random(seed); probe = [[rng.randrange(100) for _ in range(rng.randint(2, 9))] for _ in range(n_probe)]
    cands = [('op', op) for op, (ins, o, _) in sorted(OPS.items()) if len(ins) == 1 and ins[0] in ('*', 'list') and o == 'list']
    cands += [('macro', b) for b in library]
    pairs = []
    for f in cands:
        try: fx = [execute(_apply(f, IDENT), x, {}) for x in probe]
        except ERR: continue
        if not all(isinstance(y, list) for y in fx) or all(dump(a) == dump(b) for a, b in zip(fx, probe)): continue
        for g in cands:
            try:
                if all(dump(execute(_apply(g, IDENT), y, {})) == dump(x) for x, y in zip(probe, fx)): pairs.append((f, g))
            except ERR: pass
    return pairs
