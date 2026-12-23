"""Bounded reference synthesizer for Σ2 (docs/INVENTION_ENGINE.md 72.5): exhaustive, typed, no pruning shortcuts.

It enumerates EVERY well-typed Σ2 term of exact size s (in Σ2 nodes) for a target type in a typing context, smallest
first, and returns the first that reproduces all examples. Correct and complete for its grammar and type universe, and
deliberately slow: it is the yardstick that structured synthesizers are checked against (they must never miss a program
this one finds at the same size), not a practical solver.

Types: 'N' number, 'B' bool, ('L', t) list. Type variables in primitive signatures are instantiated over UNIVERSE.
Lambdas appear only as the function arguments of map, filter, fold and scan. Literals: 0, 1, 2, True, False, [].
"""
import itertools
import time

from . import sigma2 as S

N, B = 'N', 'B'
def L(t): return ('L', t)
LN, LB = L(N), L(B)
UNIVERSE = (N, B, LN)
LITS = {N: [0, 1, 2], B: [True, False], LN: [[]]}

# primitive signatures over UNIVERSE: name -> list of (arg types, result type)
def _sigs():
    s = {}
    for n in ('add', 'sub', 'mul', 'fdiv', 'mod', 'min2', 'max2'): s[n] = [((N, N), N)]
    for n in ('neg', 'abs'): s[n] = [((N,), N)]
    for n in ('lt', 'le', 'gt', 'ge'): s[n] = [((N, N), B)]
    s['eq'] = [((t, t), B) for t in UNIVERSE]
    s['not'] = [((B,), B)]
    s['len'] = [((L(t),), N) for t in (N, B)]
    for n in ('sum', 'product', 'max', 'min'): s[n] = [((LN,), N)]
    for n in ('head', 'last'): s[n] = [((L(t),), t) for t in (N, B)]
    for n in ('tail', 'init', 'reverse'): s[n] = [((L(t),), L(t)) for t in (N, B)]
    s['sort'] = [((LN,), LN)]
    s['nth'] = [((L(t), N), t) for t in (N, B)]
    s['cons'] = [((t, L(t)), L(t)) for t in (N, B)]
    s['snoc'] = [((L(t), t), L(t)) for t in (N, B)]
    s['concat'] = [((L(t), L(t)), L(t)) for t in (N, B)]
    for n in ('take', 'drop'): s[n] = [((L(t), N), L(t)) for t in (N, B)]
    s['member'] = [((t, L(t)), B) for t in (N, B)]
    return s


SIGS = _sigs()


def _comps(total, k):
    """Ordered ways to split `total` (>= k) into k positive sizes."""
    if k == 0:
        if total == 0: yield ()
        return
    for first in range(1, total - k + 2):
        for rest in _comps(total - first, k - 1): yield (first,) + rest


MEMO = 5          # sizes up to MEMO are cached as lists; larger ones are generated lazily (72.7)


class Timeout(Exception): pass


def _lazy_product(factories):
    """Cartesian product over iterables made on demand (no materialization of large argument classes)."""
    if not factories:
        yield ()
        return
    for x in factories[0]():
        for rest in _lazy_product(factories[1:]): yield (x,) + rest


class Grammar:
    def __init__(self, deadline=None, memo=MEMO): self.memo = {}; self.deadline = deadline; self._n = 0; self.memo_max = memo

    def _tick(self):
        self._n += 1
        if self.deadline is not None and self._n % 2048 == 0 and time.perf_counter() > self.deadline: raise Timeout()

    def it(self, t, ctx, s):
        """An iterable over terms of (t, ctx, s): the cached list for small sizes, else a fresh lazy generator."""
        return self.terms(t, ctx, s) if s <= self.memo_max else self.gen(t, ctx, s)

    def terms(self, t, ctx, s):
        """All terms of type t and exact size s in context ctx (tuple of var types, index 0 innermost), as a list."""
        key = (t, ctx, s)
        if key not in self.memo:
            out = list(self.gen(t, ctx, s))
            if s > self.memo_max: return out
            self.memo[key] = out
        return self.memo[key]

    def gen(self, t, ctx, s):
        def F(*spec): return [(lambda a=a, c=c, z=z: self.it(a, c, z)) for a, c, z in spec]
        if s == 1:
            for i, ct in enumerate(ctx):
                if ct == t: self._tick(); yield ['var', i]
            for v in LITS.get(t, []): self._tick(); yield ['lit', v]
            return
        for name, sigs in SIGS.items():
            for args, res in sigs:
                if res != t: continue
                for sizes in _comps(s - 1, len(args)):
                    for combo in _lazy_product(F(*[(a, ctx, z) for a, z in zip(args, sizes)])):
                        self._tick(); yield ['prim', name] + list(combo)
        if t == B:
            for sa, sb in _comps(s - 1, 2):
                for x, y in _lazy_product(F((B, ctx, sa), (B, ctx, sb))):
                    self._tick(); yield ['and', x, y]; yield ['or', x, y]
        for sizes in _comps(s - 1, 3):
            for c, a, b in _lazy_product(F((B, ctx, sizes[0]), (t, ctx, sizes[1]), (t, ctx, sizes[2]))):
                self._tick(); yield ['if', c, a, b]
        if t == LN:
            for n in self.it(N, ctx, s - 1): self._tick(); yield ['range', n]
        if isinstance(t, tuple):
            b = t[1]
            for a in UNIVERSE:
                for sb, sx in _comps(s - 2, 2):
                    for body, xs in _lazy_product(F((b, (a,) + ctx, sb), (L(a), ctx, sx))):
                        self._tick(); yield ['map', ['lam', 1, body], xs]
            for sb, sx in _comps(s - 2, 2):
                for body, xs in _lazy_product(F((B, (b,) + ctx, sb), (t, ctx, sx))):
                    self._tick(); yield ['filter', ['lam', 1, body], xs]
            for a in UNIVERSE:
                for sb, si, sx in _comps(s - 2, 3):
                    for body, init, xs in _lazy_product(F((b, (b, a) + ctx, sb), (b, ctx, si), (L(a), ctx, sx))):
                        self._tick(); yield ['scan', ['lam', 2, body], init, xs]
        for a in UNIVERSE:
            for sb, si, sx in _comps(s - 2, 3):
                for body, init, xs in _lazy_product(F((t, (t, a) + ctx, sb), (t, ctx, si), (L(a), ctx, sx))):
                    self._tick(); yield ['fold', ['lam', 2, body], init, xs]
        for a in UNIVERSE:
            for sv, sb in _comps(s - 1, 2):
                for val, body in _lazy_product(F((a, ctx, sv), (t, (a,) + ctx, sb))):
                    self._tick(); yield ['let', val, body]


def type_of(v):
    if type(v) is bool: return B
    if type(v) in (int, float): return N
    if isinstance(v, list) and v and all(type(u) in (int, float) for u in v): return LN
    if isinstance(v, list) and v and all(type(u) is bool for u in v): return LB
    if v == []: return 'L?'
    return None


def case_type(values):
    """One type for a column of values; empty lists take the element type the non-empty ones show (default numbers)."""
    ts = {type_of(v) for v in values}
    if None in ts: return None
    if 'L?' in ts:
        ts.discard('L?')
        if not ts: return LN
    return ts.pop() if len(ts) == 1 and ts <= {N, B, LN, LB} else None


def synthesize(cases, max_size=7, seconds=60.0, max_candidates=None, memo=MEMO):
    """Smallest program (by Σ2 nodes) fitting all cases, or None. Returns (program, stats)."""
    tin, tout = case_type([c['input'] for c in cases]), case_type([c['output'] for c in cases])
    if tin is None or tout is None: return None, {'error': 'unsupported types'}
    t0 = time.perf_counter(); g = Grammar(deadline=t0 + seconds, memo=memo); n = 0; s = 0
    try:
        for s in range(1, max_size + 1):
            for q in g.it(tout, (tin,), s):
                n += 1
                if max_candidates and n > max_candidates: return None, {'candidates': n, 'size_reached': s, 'exhausted': True}
                ok = True
                for c in cases:
                    try:
                        if S.run(q, c['input'], fuel=20_000) != c['output']: ok = False; break
                    except (S.Invalid, S.Undefined, S.Exhausted): ok = False; break
                if ok: return q, {'candidates': n, 'size': s}
    except Timeout: return None, {'candidates': n, 'size_reached': s, 'exhausted': True, 'seconds': round(time.perf_counter() - t0, 2)}
    return None, {'candidates': n, 'size_reached': max_size}


def count(t, ctx, s): return sum(1 for _ in Grammar().gen(t, ctx, s))
