"""CONST-1: compact constants by inference instead of enumeration (docs/research/const-1-proposal.md). Development
prototype; default OFF. Nothing here runs unless `installed(...)` is entered, so with every switch off REI is unchanged.

REI's kernel has no literals: a constant is built from the digit operators d_k0..d_k9 (rei/deduce.py:K), so 37 costs
11 nodes and 250 costs 17, and inside a higher-order body the whole digit tree is evaluated again for every element
(256 evaluation steps of fuel per execute). Four independent switches:

  S  the CONST stage: a short REI-side stage before REI's own plan that instantiates small parameterized skeletons
     (h_map / h_filter bodies with holes, take / drop / snoc / cons with a hole, aggregate (+) hole) after at most one of
     deduce's structural steps, and verifies every instantiation on all visible cases with the kernel. With A, B and C
     off it fills holes by generate-and-test over deduce's fixed constant set {0..10, 20, 25, 50, 100}: the stage
     control, which separates the stage's own effect from the three mechanisms.
  A  compact bounded literals: an integer constant with |n| <= LIT_BOUND is ONE zero-arity kernel node `c_<n>` (`c_n<n>`
     for negatives) instead of a digit tree. Applied where REI renders constants: deduce's K() and the CONST stage.
     The node counts once against MAX_NODES / MAX_DEPTH and costs one evaluation step; its representation complexity is
     charged separately in the description length DL = nodes + LAMBDA * bits(n), which orders hypotheses (a penalty for
     large constants). Literal operators exist only while a program that contains them executes (scoped installation),
     so no enumerator ever sees them and its branching is unchanged; a learned program is stored in expanded (digit)
     form when that form still fits the kernel's caps on the visible cases, and is not stored otherwise (counted).
  B  data-derived constants: the stage's candidate constants are generated deterministically from the visible cases
     only (element differences y - x, exact ratios, output and input values, lengths and length differences,
     repeated output differences, first / last elements, kept / dropped boundaries), ordered by support, then size.
  C  constraint-based parameter induction: a skeleton with holes is solved from the visible cases (x + k: k = y - x;
     a*x + b from two points; x mod k: k divides gcd(x - y) and k > max(y); (x + a) mod b; floor division by interval
     intersection; thresholds by the kept / dropped interval; residue filters; take / drop / snoc / cons; aggregate
     (+) k), so only the solutions are instantiated and verified. Skeletons without a solver fall back to the domain.

All stage work is charged through rei/work.py's meter: every instantiated candidate charges `generated`, every kernel
execution charges `executions` + `visits_logical` (the patched kernel), every constraint derivation charges
`visits_logical` per element pair it reads, and every clock read charges `structural` (the solver's clock).
"""
from __future__ import annotations

import contextlib
import math

from rei import engine as _engine  # noqa: F401  (engine/ on sys.path)
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import IDENT, dump  # noqa: E402
from rei import native_run  # noqa: E402

X = ['input']
SWITCHES = {'S': False, 'A': False, 'B': False, 'C': False}
SKIP = [False]             # set by rei/multihyp.py (MH2) around component-alone runs; default False: no effect
SHARE = 0.05               # the CONST stage's share of a solve's allowance (unused time passes on to REI's plan)
LIT_BOUND = 1000           # |n| <= LIT_BOUND may be a literal (A); larger constants stay digit-built
MAX_CONST = 10 ** 6        # constants beyond this are never proposed
LAMBDA = 0.5               # DL weight per bit of a constant
DOMAIN_CAP = 24            # generate-and-test: values per hole
FIXED = list(range(0, 11)) + [20, 25, 50, 100]   # deduce's task-independent constant set
MAXMOD = 12                # residue filters: moduli 2..MAXMOD
CHAIN_DEPTH = 1            # structural steps before the core
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
LAST = None                # statistics of the last stage run (read by harnesses; None = the stage did not run)
COUNTS = {'learn_expanded': 0, 'learn_skipped': 0, 'learn_plain': 0}


# ---- literals -----------------------------------------------------------------------------------------------------
def lit_name(n):
    return f'c_{n}' if n >= 0 else f'c_n{-n}'


def lit_value(op):
    if not isinstance(op, str) or not op.startswith('c_'):
        return None
    s = op[2:]
    neg = s.startswith('n'); s = s[1:] if neg else s
    if not s.isdigit() or (len(s) > 1 and s[0] == '0'):
        return None
    return -int(s) if neg else int(s)


def literals_in(p):
    out = set()
    if isinstance(p, list) and p and isinstance(p[0], str):
        v = lit_value(p[0])
        if v is not None and len(p) == 1:
            out.add(v)
        for c in p[1:]:
            out |= literals_in(c)
    return out


def _lit_spec(n):
    return ((), 'number', lambda: n)


@contextlib.contextmanager
def literals_installed(values):
    """Install the literal operators for `values` (only those not already present) for the duration of the block."""
    added = []
    for n in sorted(values):
        name = lit_name(n)
        if name not in cosmos.OPS:
            cosmos.OPS[name] = _lit_spec(n); added.append(name)
    try:
        yield
    finally:
        for name in added:
            cosmos.OPS.pop(name, None)


def digits(n):
    """deduce's digit-built constant (the incumbent representation)."""
    if n < 0:
        return ['subtract', ['d_k0', X], digits(-n)]
    if n <= 9:
        return [f'd_k{n}', X]
    ten = ['d_mul', ['d_k5', X], ['d_k2', X]]
    a, b = divmod(n, 10)
    hi = ['d_mul', digits(a), ten] if a > 1 else ten
    return hi if b == 0 else ['add', hi, digits(b)]


_RENDER = []                                # an override renderer (solve_body inside deduce: deduce.K)


def render(n):
    """A constant as REI writes it under the current switches."""
    if _RENDER:
        return _RENDER[-1](n)
    if SWITCHES['A'] and abs(n) <= LIT_BOUND:
        return [lit_name(n)]
    return digits(n)


def expand(p):
    """Every literal replaced by its digit tree (same semantics, up to the kernel's caps and fuel)."""
    if not isinstance(p, list) or not p or not isinstance(p[0], str):
        return p
    v = lit_value(p[0])
    if v is not None and len(p) == 1:
        return digits(v)
    return [p[0]] + [expand(c) for c in p[1:]]


_DIGIT_OPS = {f'd_k{i}' for i in range(10)}


def constant_value(q):
    """The integer a digit-built constant subtree denotes, or None if q is not one (leaves d_kN(anything); inner nodes
    add / subtract / d_mul of constants)."""
    if not isinstance(q, list) or not q or not isinstance(q[0], str):
        return None
    if q[0] in _DIGIT_OPS and len(q) == 2:
        return int(q[0][3:])
    v = lit_value(q[0])
    if v is not None and len(q) == 1:
        return v
    if q[0] in ('add', 'subtract', 'd_mul') and len(q) == 3:
        a, b = constant_value(q[1]), constant_value(q[2])
        if a is None or b is None:
            return None
        return a + b if q[0] == 'add' else (a - b if q[0] == 'subtract' else a * b)
    return None


def nodes(p):
    if not isinstance(p, list) or not p:
        return 0
    return 1 + sum(nodes(c) for c in p[1:] if isinstance(c, list))


def depth(p):
    if not isinstance(p, list) or not p:
        return 0
    return 1 + max([depth(c) for c in p[1:] if isinstance(c, list)] or [0])


def compacted(p):
    """Every maximal constant subtree (digit-built or literal) replaced by one literal node: the compact form."""
    v = constant_value(p)
    if v is not None and nodes(p) > 1:
        return [lit_name(v)]
    if not isinstance(p, list) or not p or not isinstance(p[0], str):
        return p
    return [p[0]] + [compacted(c) for c in p[1:]]


def bits(n):
    return math.ceil(math.log2(abs(n) + 1)) + (1 if n < 0 else 0)


def dl(p):
    """Description length of a rendered program: its nodes plus LAMBDA bits per constant (literals and digit trees)."""
    c = compacted(p)
    return nodes(p) + LAMBDA * sum(bits(v) for v in literals_in(c))


def sizes(p):
    """Static size measures of any program: nodes and depth as written, compact and expanded."""
    if p is None:
        return None
    c, e = compacted(p), expand(p)
    lits = sorted(literals_in(c))
    return {'nodes': nodes(p), 'depth': depth(p), 'compact_nodes': nodes(c), 'compact_depth': depth(c),
            'expanded_nodes': nodes(e), 'expanded_depth': depth(e), 'constants': lits,
            'expanded_within_caps': nodes(e) <= cosmos.MAX_NODES and depth(e) - 1 <= cosmos.MAX_DEPTH}


# ---- metering -----------------------------------------------------------------------------------------------------
def _meter():
    from rei import work
    return work.active()


def _charge(k, n=1):
    m = _meter()
    if m is not None and n:
        m.charge(k, n)


def _clock():
    from rei import solver
    return solver.time.perf_counter()        # virtual (and charged as a solver clock read) in work mode


def run_all(p, xs):
    with literals_installed(literals_in(p)):
        try:
            return native_run.run_all(cosmos.execute, p, xs)
        except ERR:
            return None


def fits(p, cases):
    with literals_installed(literals_in(p)):
        try:
            return native_run.fits(cosmos.execute, p, cases)
        except ERR:
            return False


# ---- B: data-derived constants --------------------------------------------------------------------------------------
def _isint(v):
    return type(v) is int


def derived_constants(task):
    """Candidate constants from the visible cases only, ordered by support (number of cases in which the value arises
    in some role), then magnitude, then value. Deterministic; bounded by MAX_CONST."""
    sup = {}

    def add(v, case):
        if _isint(v) and abs(v) <= MAX_CONST:
            sup.setdefault(v, set()).add(case)
    reads = 0
    for i, c in enumerate(task['cases']):
        x, y = c['input'], c['output']
        xl = x if isinstance(x, list) else [x]; yl = y if isinstance(y, list) else [y]
        add(len(xl), i); add(len(yl), i); add(len(xl) - len(yl), i)
        for v in yl:
            add(v, i)
        for v in xl:
            add(v, i)
        for a, b in zip(xl, yl):
            if _isint(a) and _isint(b):
                add(b - a, i); add(a - b, i); add(b + a, i)
                if a and b % a == 0:
                    add(b // a, i)
        for a, b in zip(yl, yl[1:]):
            if _isint(a) and _isint(b):
                add(b - a, i)
        if yl and isinstance(y, list):
            add(yl[0], i); add(yl[-1], i)
        if not isinstance(y, list) and all(_isint(v) for v in xl) and _isint(y):
            for agg in (sum(xl), len(xl), max(xl, default=0), min(xl, default=0)):
                add(y - agg, i)
                if agg and y % agg == 0:
                    add(y // agg, i)
        reads += len(xl) + len(yl)
    _charge('visits_logical', reads)
    return [v for v, _ in sorted(sup.items(), key=lambda kv: (-len(kv[1]), abs(kv[0]), kv[0]))]


def domain(task):
    if SWITCHES['B']:
        d = derived_constants(task)
        seen = set(d)
        return (d + [v for v in FIXED if v not in seen])[:DOMAIN_CAP]
    return FIXED[:DOMAIN_CAP]


# ---- C: constraint solvers -----------------------------------------------------------------------------------------
def _divisors(g, above, limit=3):
    out = []
    if g <= 0:
        return out
    for d in range(1, int(math.isqrt(g)) + 1):
        if g % d == 0:
            for e in {d, g // d}:
                if e > above:
                    out.append(e)
    return sorted(out)[:limit]


def _same(vals):
    s = set(vals)
    return next(iter(s)) if len(s) == 1 else None


def s_add(pairs):
    k = _same(y - x for x, y in pairs)
    return [] if k is None or k == 0 else [(k,)]


def s_mul(pairs):
    ks = set()
    for x, y in pairs:
        if x == 0:
            if y != 0:
                return []
            continue
        if y % x:
            return []
        ks.add(y // x)
    return [(ks.pop(),)] if len(ks) == 1 and not ks & {0, 1} else []


def s_rsub(pairs):
    k = _same(y + x for x, y in pairs)
    return [] if k is None else [(k,)]


def s_affine(pairs):
    pts = {}
    for x, y in pairs:
        if pts.setdefault(x, y) != y:
            return []
    if len(pts) < 2:
        return []
    (x1, y1), (x2, y2) = sorted(pts.items())[:2]
    if (y2 - y1) % (x2 - x1):
        return []
    a = (y2 - y1) // (x2 - x1); b = y1 - a * x1
    if a in (0, 1) or b == 0 or any(a * x + b != y for x, y in pts.items()):
        return []
    return [(a, b)]


def s_mod(pairs):
    if any(y < 0 for _, y in pairs):
        return []
    g = 0
    for x, y in pairs:
        g = math.gcd(g, abs(x - y))
    if g == 0:
        return []
    return [(k,) for k in _divisors(g, max(y for _, y in pairs))]


def s_fdiv(pairs):
    """y = x // k for an integer k >= 2: k*y <= x < k*(y+1), an interval of k per pair; their intersection."""
    lo, hi = 2, None
    cdiv = lambda a, b: -((-a) // b)
    for x, y in pairs:
        if y > 0: hi = x // y if hi is None else min(hi, x // y)            # k <= floor(x/y)
        elif y < 0: lo = max(lo, cdiv(x, y))                                 # k >= ceil(x/y)
        elif x < 0: return []
        if y + 1 > 0: lo = max(lo, x // (y + 1) + 1)                         # k > x/(y+1)
        elif y + 1 < 0:
            u = cdiv(x, y + 1) - 1                                           # k < x/(y+1)
            hi = u if hi is None else min(hi, u)
        elif x >= 0: return []
    if hi is None or lo > hi:
        return []
    return [(k,) for k in range(lo, min(hi, lo + 2) + 1) if all(x // k == y for x, y in pairs)]


def s_modadd(pairs):
    if any(y < 0 for _, y in pairs):
        return []
    ds = [y - x for x, y in pairs]
    g = 0
    for d in ds:
        g = math.gcd(g, abs(d - ds[0]))
    if g == 0:
        return []
    out = []
    for b in _divisors(g, max(y for _, y in pairs)):
        a = ds[0] % b
        if a and all((x + a) % b == y for x, y in pairs):
            out.append((a, b))
    return out


def s_min(pairs):
    ks = {y for x, y in pairs if y != x}
    if len(ks) != 1:
        return []
    k = ks.pop()
    ok = all((y == x and x <= k) or (y == k and x > k) for x, y in pairs)
    return [(k,)] if ok else []


def s_max(pairs):
    ks = {y for x, y in pairs if y != x}
    if len(ks) != 1:
        return []
    k = ks.pop()
    ok = all((y == x and x >= k) or (y == k and x < k) for x, y in pairs)
    return [(k,)] if ok else []


def _round_key(c):
    return (c % 10 != 0, c % 5 != 0, abs(c))


def s_gt(kept, dropped):
    if not dropped or not kept:
        return []
    lo, hi = max(dropped), min(kept)            # x > k : kept > k >= dropped
    if lo >= hi:
        return []
    cands = sorted({lo, *(c for c in range(lo, hi) if c % 5 == 0)}, key=_round_key)
    return [(k,) for k in cands[:2]]


def s_lt(kept, dropped):
    if not dropped or not kept:
        return []
    lo, hi = max(kept) + 1, min(dropped)        # x < k : kept < k <= dropped
    if lo > hi:
        return []
    cands = sorted({hi, *(c for c in range(lo, hi + 1) if c % 5 == 0)}, key=_round_key)
    return [(k,) for k in cands[:2]]


def s_res(kept, dropped):
    out = []
    for a in range(2, MAXMOD + 1):
        r = _same(v % a for v in kept)
        if r is not None and all(v % a != r for v in dropped):
            out.append((a, r))
    return out[:3]


def s_nres0(kept, dropped):
    out = []
    for a in range(2, MAXMOD + 1):
        if all(v % a for v in kept) and all(v % a == 0 for v in dropped):
            out.append((a,))
    return out[:2]


# skeletons: (name, holes, body builder over X, solver or None)
MAP = (
    ('add', 1, lambda k: ['add', X, render(k)], s_add),
    ('mul', 1, lambda k: ['d_mul', X, render(k)], s_mul),
    ('rsub', 1, lambda k: ['subtract', render(k), X], s_rsub),
    ('mod', 1, lambda k: ['d_mod', X, render(k)], s_mod),
    ('fdiv', 1, lambda k: ['d_fdiv', X, render(k)], s_fdiv),
    ('min', 1, lambda k: ['d_ifn', ['d_gt', X, render(k)], render(k), X], s_min),
    ('max', 1, lambda k: ['d_ifn', ['d_gt', render(k), X], render(k), X], s_max),
    ('affine', 2, lambda a, b: ['add', ['d_mul', X, render(a)], render(b)], s_affine),
    ('modadd', 2, lambda a, b: ['d_mod', ['add', X, render(a)], render(b)], s_modadd),
)
FILTER = (
    ('gt', 1, lambda k: ['d_gt', X, render(k)], s_gt),
    ('lt', 1, lambda k: ['d_gt', render(k), X], s_lt),
    ('nres0', 1, lambda a: ['d_gt', ['d_mod', X, render(a)], render(0)], s_nres0),
    ('res', 2, lambda a, r: ['equal', ['d_mod', X, render(a)], render(r)], s_res),
)
AGGS = ('sum', 'length', 'd_max', 'd_min', 'd_head', 'd_last')


def _pairs_ok(pairs):
    return pairs and all(_isint(x) and _isint(y) for x, y in pairs)


def subseq_labels(mid, out):
    i, keep = 0, []
    for v in mid:
        if i < len(out) and dump(v) == dump(out[i]):
            keep.append(True); i += 1
        else:
            keep.append(False)
    return keep if i == len(out) else None


# ---- hypotheses ------------------------------------------------------------------------------------------------------
def _instances(holes, builder, solver, data, dom, stats):
    """Parameter tuples for one skeleton: C's solutions when C is on and the skeleton has a solver, else generate-and-test
    over the domain (2-hole skeletons: the domain's first half squared)."""
    if SWITCHES['C'] and solver is not None:
        reads = sum(len(d) for d in data) if isinstance(data, tuple) else len(data)
        _charge('visits_logical', reads); stats['derivations'] += 1
        sols = solver(*data) if isinstance(data, tuple) else solver(data)
        return [s for s in sols if all(abs(v) <= MAX_CONST for v in s)]
    if holes == 1:
        return [(k,) for k in dom]
    half = dom[:max(2, DOMAIN_CAP // 2)]
    return [(a, b) for a in half for b in half]


def hypotheses(task, chain, mids, dom, stats):
    """Candidate programs over one chain (structural prefix) as (DL, order, name, params, program)."""
    ys = [c['output'] for c in task['cases']]
    out = []
    if all(isinstance(y, list) for y in ys) and all(isinstance(m, list) for m in mids):
        if all(len(m) == len(y) for m, y in zip(mids, ys)) and any(dump(m) != dump(y) for m, y in zip(mids, ys)):
            pairs = [(a, b) for m, y in zip(mids, ys) for a, b in zip(m, y)]
            if _pairs_ok(pairs):
                for name, holes, build, solve in MAP:
                    for ps in _instances(holes, build, solve, pairs, dom, stats):
                        out.append((name, ps, ['h_map', build(*ps), chain]))
        labels = [subseq_labels(m, y) for m, y in zip(mids, ys)]
        if all(l is not None for l in labels) and any(not all(l) for l in labels):
            kept = [v for m, l in zip(mids, labels) for v, k in zip(m, l) if k]
            dropped = [v for m, l in zip(mids, labels) for v, k in zip(m, l) if not k]
            if all(_isint(v) for v in kept + dropped):
                for name, holes, build, solve in FILTER:
                    for ps in _instances(holes, build, solve, (kept, dropped), dom, stats):
                        out.append((name, ps, ['h_filter', build(*ps), chain]))
        # structural skeletons with a constant
        if SWITCHES['C']:
            _charge('visits_logical', sum(len(m) + len(y) for m, y in zip(mids, ys)))
            ks = {len(y) for y in ys}
            take = [(next(iter(ks)),)] if len(ks) == 1 and all(m[:len(y)] == y and len(m) > len(y) for m, y in zip(mids, ys)) else []
            ds = {len(m) - len(y) for m, y in zip(mids, ys)}
            drop = [(next(iter(ds)),)] if len(ds) == 1 and next(iter(ds)) > 0 and all(m[len(m) - len(y):] == y for m, y in zip(mids, ys)) else []
            sn = {dump(y[-1]) for y in ys if y} if all(len(y) == len(m) + 1 and y[:-1] == m for m, y in zip(mids, ys)) else set()
            snoc = [(ys[0][-1],)] if len(sn) == 1 and _isint(ys[0][-1]) else []
            co = {dump(y[0]) for y in ys if y} if all(len(y) == len(m) + 1 and y[1:] == m for m, y in zip(mids, ys)) else set()
            cons = [(ys[0][0],)] if len(co) == 1 and _isint(ys[0][0]) else []
            stats['derivations'] += 4
        else:
            take = drop = snoc = cons = [(k,) for k in dom]
        out += [('take', ps, ['d_take', chain, render(ps[0])]) for ps in take if ps[0] > 0]
        out += [('drop', ps, ['d_drop', chain, render(ps[0])]) for ps in drop if ps[0] > 0]
        out += [('snoc', ps, ['d_snoc', chain, render(ps[0])]) for ps in snoc]
        out += [('cons', ps, ['d_cons', render(ps[0]), chain]) for ps in cons]
    elif all(_isint(y) for y in ys) and all(isinstance(m, list) for m in mids):
        for agg in AGGS:
            try:
                vals = [_agg(agg, m) for m in mids]
            except ERR:
                continue
            pairs = list(zip(vals, ys))
            if not _pairs_ok(pairs):
                continue
            for name, holes, build, solve in MAP:
                for ps in _instances(holes, build, solve, pairs, dom, stats):
                    body = build(*ps)
                    out.append((f'{agg}.{name}', ps, _subst_elem(body, [agg, chain])))
    _charge('generated', len(out))                   # every constructed hypothesis is a generated candidate
    stats['hypotheses'] += len(out)
    ranked = []
    for i, (name, ps, p) in enumerate(out):
        ranked.append((dl(p), i, name, ps, p))
    ranked.sort(key=lambda r: (r[0], r[1]))
    return ranked


def _subst_elem(body, q):
    """Replace the element (X) in a body by q, leaving the dummy arguments of digit constants alone."""
    if body == X:
        return q
    if not isinstance(body, list) or not body or (body[0] in _DIGIT_OPS and len(body) == 2):
        return body
    return [body[0]] + [_subst_elem(c, q) for c in body[1:]]


def _agg(agg, m):
    if not m and agg not in ('sum', 'length'):
        raise ValueError('empty')
    if not all(_isint(v) for v in m):
        raise ValueError('numbers')
    return {'sum': sum, 'length': len, 'd_max': max, 'd_min': min, 'd_head': lambda v: v[0], 'd_last': lambda v: v[-1]}[agg](m)


def stage(rei, task, seconds, lib=()):
    """The CONST stage: the first verified hypothesis by (chain, DL), within `seconds` of (virtual) time."""
    global LAST
    from rei import deduce as D
    from rei.solver import ab_ctx
    t0 = _clock(); deadline = t0 + seconds
    stats = {'chains': 0, 'hypotheses': 0, 'verified': 0, 'derivations': 0, 'found': None, 'params': None,
             'exhausted': False, 'switches': dict(SWITCHES)}
    LAST = stats
    xs = [c['input'] for c in task['cases']]
    if not all(isinstance(x, list) for x in xs):
        return None
    with ab_ctx():
        dom = domain(task)
        chains = [(IDENT, xs)]
        if CHAIN_DEPTH >= 1:
            seen = {dump(xs)}
            try:
                struct = D.STRUCT(lib)
            finally:
                while _K_ADDED:                      # A: deduce.K installs literals lazily; never leave them installed
                    cosmos.OPS.pop(_K_ADDED.pop(), None)
            for op in struct:
                m2 = run_all(op, xs)
                if m2 is None or not all(isinstance(v, list) for v in m2):
                    continue
                k = dump(m2)
                if k in seen:
                    continue
                seen.add(k); chains.append((op, m2))
        for chain, mids in chains:
            stats['chains'] += 1
            if _clock() > deadline:
                stats['exhausted'] = True; return None
            for d, _, name, ps, p in hypotheses(task, chain, mids, dom, stats):
                stats['verified'] += 1
                if stats['verified'] % 16 == 0 and _clock() > deadline:
                    stats['exhausted'] = True; return None
                if fits(p, task['cases']):
                    stats.update(found=name, params=list(ps), dl=d, **{'size_' + k: v for k, v in sizes(p).items()
                                                                         if k in ('nodes', 'compact_nodes', 'expanded_nodes')})
                    return p
    return None


# ---- plug-in for LANG-2b's body synthesizer (rei/induce.py, MBX) ----------------------------------------------------
def solve_body(rows, targets, variables):
    """C as a pre-pass to induce.synthesize: for each single variable v (name, REI term), solve the map skeletons'
    parameters from the pairs (row[v], target) by constraints and return the smallest exact body (DL order), or None.
    Solutions are exact on every pair by construction (consistency is part of each solver). Charged: visits_logical per
    pair read per skeleton, generated per solution. Constants render under switch A (literal) or as digits."""
    from rei import deduce as D
    best = None
    _RENDER.append(D.K)                     # inside deduce: its K (a literal under A, installed for deduce's own checks)
    try:
        return _solve_body(rows, targets, variables)
    finally:
        _RENDER.pop()
        if not _IN_DEDUCE:                  # outside deduce nobody would remove lazily installed literals
            while _K_ADDED:
                cosmos.OPS.pop(_K_ADDED.pop(), None)


def _solve_body(rows, targets, variables):
    best = None
    for name, term in variables:
        pairs = [(r[name], t) for r, t in zip(rows, targets)]
        if not _pairs_ok(pairs):
            continue
        for sk, holes, build, solve in MAP:
            _charge('visits_logical', len(pairs))
            for ps in solve(pairs):
                _charge('generated')
                body = _subst_elem(build(*ps), term)
                d = dl(body)
                if best is None or d < best[0]:
                    best = (d, body)
    return None if best is None else best[1]


def synthesize_with_const(synthesize):
    """Wrap induce.synthesize so that C's constraint pre-pass runs first (arm I1+CONST; I1 alone = the unwrapped
    function). B: the grammar's constants are extended with data-derived ones when switch B is on."""
    def wrapped(rows, targets, grammar, budget):
        if SWITCHES['C']:
            b = solve_body(rows, targets, grammar.variables)
            if b is not None:
                return b
        if SWITCHES['B']:
            extra = derived_constants({'cases': [{'input': list(r.values()), 'output': t} for r, t in zip(rows, targets)]})
            seen = set(grammar.constants)
            grammar.constants = list(grammar.constants) + [v for v in extra if v not in seen][:6]
        return synthesize(rows, targets, grammar, budget)
    return wrapped


# ---- integration (scoped patches; every one is undone on exit) ------------------------------------------------------
@contextlib.contextmanager
def installed(S=False, A=False, B=False, C=False, share=None):
    """Switch CONST-1 mechanisms on for the block. All False: nothing is patched."""
    global SHARE
    from rei import deduce as D, solver
    old = dict(SWITCHES), SHARE; n_lits = len(_K_ADDED)
    SWITCHES.update(S=S, A=A, B=B, C=C)
    if share is not None:
        SHARE = share
    saved = []

    def patch(obj, attr, new):
        saved.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, new)
    if A:
        real_K, real_deduce = D.K, D.deduce

        def K_lit(n):
            if abs(n) <= LIT_BOUND:
                name = lit_name(n)
                if name not in cosmos.OPS:
                    cosmos.OPS[name] = _lit_spec(n); _K_ADDED.append(name)
                return [name]
            return real_K(n)

        def deduce(*a, **k):
            _IN_DEDUCE.append(1)
            try:
                return real_deduce(*a, **k)
            finally:
                _IN_DEDUCE.pop()
                while _K_ADDED:
                    cosmos.OPS.pop(_K_ADDED.pop(), None)
        patch(D, 'K', K_lit); patch(D, 'deduce', deduce)
    if A or S:
        real_fits = solver._fits

        def _fits(p, cases):
            ls = literals_in(p)
            if not ls:
                return real_fits(p, cases)
            with literals_installed(ls):
                return real_fits(p, cases)
        patch(solver, '_fits', _fits)
        real_learn = solver.Rei.learn

        def learn(self, task, program, via=None, source='experience'):
            if program is None or not literals_in(program):
                return real_learn(self, task, program, via, source)
            e = expand(program)
            from rei.solver import ab_ctx
            with ab_ctx():
                ok = solver.within_limits(e) and fits(e, task['cases'])
            if ok:
                COUNTS['learn_expanded'] += 1
                return real_learn(self, task, e, via, source)
            COUNTS['learn_skipped'] += 1
            return None
        patch(solver.Rei, 'learn', learn)
    if S:
        real_solve = solver.Rei._solve

        def _solve(self, task, seconds, offer=None):
            if SKIP[0]:                                  # MULTIHYP's component-alone alternative runs bypass this stage
                return real_solve(self, task, seconds, offer)
            t0 = _clock()
            lib = []
            if self.use_library and self.abstraction == 'named':
                lib = [[n, list(IDENT)] for n in self.names() if offer is None or n in offer]
            if getattr(self, 'ctx', None) is not None:
                lib = [[n, list(IDENT)] for n in sorted(offer or [])]
            self._load_memory()
            p = stage(self, {'cases': task['cases']}, SHARE * seconds, lib)
            if p is not None:
                def ok(cases, p=p):
                    from rei.solver import ab_ctx
                    with ab_ctx():
                        return fits(p, cases)
                return {'program': p, 'via': 'const1', 'ok': ok}
            return real_solve(self, task, max(0.0, seconds - (_clock() - t0)), offer)
        patch(solver.Rei, '_solve', _solve)
    try:
        yield
    finally:
        for obj, attr, val in reversed(saved):
            setattr(obj, attr, val)
        while len(_K_ADDED) > n_lits:            # K called outside deduce (COVER, induce, ...): nothing else removes these, and a
            cosmos.OPS.pop(_K_ADDED.pop(), None)     # literal left in the table breaks every later Rei() of the process
        SWITCHES.clear(); SWITCHES.update(old[0]); SHARE = old[1]


_K_ADDED = []
_IN_DEDUCE = []
