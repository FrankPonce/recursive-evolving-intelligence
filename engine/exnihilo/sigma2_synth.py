"""Structured synthesis over Σ2 (docs/INVENTION_ENGINE.md 73.1): goals, leaves, decomposition, symbolic parameters, library.

A GOAL is a typed hole with an example specification: a list of lexical environments (de Bruijn, index 0 innermost)
and the value the hole must produce in each. Solving a goal:
  1. LEAF: bottom-up enumeration of Σ2 terms in the goal's context with observational equivalence over the goal's own
     environments (one representative per behaviour), smallest first, including map/filter over task-domain lambda
     bodies (which may read enclosing variables: closures come for free), library calls, and SYMBOLIC PARAMETERS:
     op(e, θ) for a known term e is solved from the examples (θ exact for add/sub/mul, an interval for comparisons),
     keeping the full uncertainty set instead of enumerating every constant.
  2. DECOMPOSE (when leaves fail at the budget): through map (per-element subgoal), filter (keep/drop subgoal),
     scan (step subgoal over [acc, x]) and an if-split by a cheap boolean term (one subgoal per branch). Subgoals carry
     their environments, so inner bodies can use outer variables.
Subgoals are cached by (type, environments, outputs): the subgoal graph is shared across branches and resumable.
Every candidate is verified on the whole specification; the result is the program, with costs and θ uncertainty.
"""
import json
import time

from . import sigma2 as S

N, B = 'N', 'B'
LN, LB = ('L', 'N'), ('L', 'B')
TYPES = (N, B, LN, LB)


def vtype(v):
    if type(v) is bool: return B
    if type(v) in (int, float): return N
    if isinstance(v, list):
        if all(type(u) in (int, float) for u in v) and (v or True): return LN if not v or type(v[0]) is not bool else LB
        if all(type(u) is bool for u in v): return LB
    return None


def column_type(vals):
    ts = {vtype(v) for v in vals if not (isinstance(v, list) and not v)}
    if None in ts or len(ts) > 1: return None
    if not ts: return LN if all(isinstance(v, list) for v in vals) else None
    return ts.pop()


_ERR = object()


def _key(vals): return json.dumps(['E' if v is _ERR else v for v in vals], sort_keys=True)


class Budget(Exception): pass


class Ctx:
    """Shared synthesis state: deadline, candidate counter, fuel accounting, subgoal cache, library, statistics."""
    def __init__(self, seconds, library=(), max_cands=None):
        self.deadline = time.perf_counter() + seconds; self.cands = 0; self.max_cands = max_cands
        self.cache = {}; self.library = list(library); self.fuel = 0; self.stats = {'subgoals': 0, 'cache_hits': 0, 'theta': []}

    def tick(self):
        self.cands += 1
        if self.cands % 256 == 0 and time.perf_counter() > self.deadline: raise Budget()
        if self.max_cands and self.cands > self.max_cands: raise Budget()


def evaluate(term, envs, ctx):
    out = []
    for env in envs:
        m = S.Meter(20_000)
        try: v = S.ev(term, env, m)
        except (S.Invalid, S.Undefined, S.Exhausted): v = _ERR
        ctx.fuel += m.used
        if isinstance(v, tuple) or isinstance(v, S.Closure) or v.__class__.__name__ == 'PMap': v = _ERR
        out.append(v)
    return out


PRIM_SIGS = [(n, (N, N), N) for n in ('add', 'sub', 'mul', 'fdiv', 'mod', 'min2', 'max2')] + \
            [(n, (N,), N) for n in ('neg', 'abs')] + [(n, (N, N), B) for n in ('lt', 'gt', 'le', 'ge')] + \
            [('eq', (N, N), B), ('not', (B,), B)] + \
            [(n, (LN,), N) for n in ('sum', 'product', 'max', 'min', 'len', 'head', 'last')] + [('len', (LB,), N)] + \
            [(n, (LN,), LN) for n in ('tail', 'init', 'reverse', 'sort')] + \
            [('nth', (LN, N), N), ('cons', (N, LN), LN), ('snoc', (LN, N), LN), ('concat', (LN, LN), LN),
             ('take', (LN, N), LN), ('drop', (LN, N), LN), ('member', (N, LN), B)]
THETA_OPS = {N: ('add', 'sub', 'mul', 'mod', 'fdiv', 'max2', 'min2'), B: ('gt', 'lt', 'ge', 'le', 'eq')}
LITS = {N: [0, 1, 2], B: [], LN: [[]], LB: []}


class Bank:
    """Bottom-up, observationally-equivalent bank of terms over one list of environments."""

    def __init__(self, envs, ctx, depth=0):
        self.envs, self.ctx, self.depth = envs, ctx, depth
        self.by_size = {}                    # size -> list of (type, term, values)
        self.seen = set()                    # (type, behaviour key)
        self.bodies = {}                     # elem type -> Bank over element environments (for map/filter lambdas)

    def add(self, s, t, term, vals):
        self.ctx.tick()
        if all(v is _ERR for v in vals): return None
        if any(v is not _ERR and vtype(v) != t and not (isinstance(v, list) and not v and t in (LN, LB)) for v in vals): return None
        k = (t, _key(vals))
        if k in self.seen: return None
        self.seen.add(k); self.by_size.setdefault(s, []).append((t, term, vals)); return vals

    def of(self, s, t): return [(q, v) for tt, q, v in self.by_size.get(s, []) if tt == t]

    def grow(self, s):
        """Build all terms of size s (sizes below are already built)."""
        ctx, envs = self.ctx, self.envs
        if s == 1:
            for i in range(len(envs[0])):
                col = [e[i] for e in envs]; t = column_type(col)
                if t in TYPES: self.add(1, t, ['var', i], col)
            for t, ls in LITS.items():
                for c in ls: self.add(1, t, ['lit', c], [c] * len(envs))
            for c, pr in enumerate(ctx.library):            # nullary use of a library procedure is not allowed; calls below
                pass
            return
        for name, ins, out in PRIM_SIGS:
            for sizes in _comps(s - 1, len(ins)):
                pools = [self.of(z, t) for z, t in zip(sizes, ins)]
                if any(not p for p in pools): continue
                for combo in _product(pools):
                    term = ['prim', name] + [q for q, _ in combo]
                    self.add(s, out, term, evaluate(term, envs, ctx))
        # no `if` in leaves: conditionals come from the if-split decomposition (cubic leaf growth otherwise; 73.1)
        for (n, nv) in self.of(s - 1, N):                    # range
            self.add(s, LN, ['range', n], evaluate(['range', n], envs, ctx))
        for p in ctx.library:                               # library procedures as components (73.1)
            ins, out = p['ins'], p['out']
            for sizes in _comps(s - 1, len(ins)):
                pools = [self.of(z, t) for z, t in zip(sizes, ins)]
                if any(not q for q in pools): continue
                for combo in _product(pools):
                    term = ['call', p['name']] + [q for q, _ in combo]
                    self.add(s, out, term, evaluate(term, envs, ctx))
        if self.depth == 0 and s >= 4:                      # map / filter with task-domain lambda bodies (closures allowed)
            for sb, sx in _comps(s - 2, 2):
                for (xs, xv) in self.of(sx, LN):
                    body = self.body_bank()
                    if body is None: continue
                    for bt, bterm, _ in body.by_size.get(sb, []):
                        if bt == N:
                            term = ['map', ['lam', 1, bterm], xs]; self.add(s, LN, term, evaluate(term, envs, ctx))
                        elif bt == B:
                            term = ['filter', ['lam', 1, bterm], xs]; self.add(s, LN, term, evaluate(term, envs, ctx))
                            term = ['map', ['lam', 1, bterm], xs]; self.add(s, LB, term, evaluate(term, envs, ctx))

    def body_bank(self):
        """One bank of element functions over the task domain: (element, outer env) pairs from small list terms."""
        if N in self.bodies: return self.bodies[N]
        pairs, seen = [], set()
        for s in (1, 2):
            for (q, vals) in self.of(s, LN):
                for env, v in zip(self.envs, vals):
                    if v is _ERR: continue
                    for e in v:
                        k = json.dumps([e, env])
                        if k not in seen and len(pairs) < 400: seen.add(k); pairs.append([e] + env)
        if not pairs: self.bodies[N] = None; return None
        b = Bank(pairs, self.ctx, self.depth + 1); b.built = 0
        self.bodies[N] = b; b.grow_to(3); return b

    def grow_to(self, level):
        """Grow this bank up to `level` (once per level), on demand: bodies get larger only when a structured step at a
        higher level asks for them (73.4; no fixed body-size cap, no blind jump)."""
        level = min(level, LEAF_MAX)
        while getattr(self, 'built', 0) < level:
            self.built = getattr(self, 'built', 0) + 1; self.grow(self.built)


def _comps(total, k):
    if k == 0:
        if total == 0: yield ()
        return
    for first in range(1, total - k + 2):
        for rest in _comps(total - first, k - 1): yield (first,) + rest


def _product(pools):
    if not pools: yield (); return
    for x in pools[0]:
        for rest in _product(pools[1:]): yield (x,) + rest


def solve_theta(bank, s, t, ys, ctx):
    """Symbolic parameters: op(e, θ) with e a known term; θ solved from the examples. Returns (term, theta info)."""
    for et in (N,):
        for (e, ev) in bank.of(s, et):
            if any(v is _ERR for v in ev): continue
            for op in THETA_OPS.get(t, ()):
                ctx.tick(); sol = _theta(op, ev, ys)
                if sol is None: continue
                rep, info = sol
                return ['prim', op, e, ['lit', rep]], dict(info, op=op)
    return None, None


def _theta(op, ev, ys):
    if op in ('add', 'sub', 'mul'):
        cand = set()
        for e, y in zip(ev, ys):
            if op == 'add': cand.add(y - e)
            elif op == 'sub': cand.add(e - y)
            elif e != 0: cand.add(y / e)
        cand = {c for c in cand if float(c).is_integer()}
        if len(cand) != 1: return None
        th = int(cand.pop())
        ok = all((e + th if op == 'add' else e - th if op == 'sub' else e * th) == y for e, y in zip(ev, ys))
        return (th, {'exact': True}) if ok and th not in (0, 1) else None
    if op in ('gt', 'lt', 'ge', 'le'):
        lo, hi = -10**9, 10**9                 # integer θ with lo <= θ <= hi
        for e, y in zip(ev, ys):
            if type(y) is not bool: return None
            if op == 'gt': lo, hi = (lo, min(hi, e - 1)) if y else (max(lo, e), hi)
            if op == 'ge': lo, hi = (lo, min(hi, e)) if y else (max(lo, e + 1), hi)
            if op == 'lt': lo, hi = (max(lo, e + 1), hi) if y else (lo, min(hi, e))
            if op == 'le': lo, hi = (max(lo, e), hi) if y else (lo, min(hi, e - 1))
        if lo > hi or (lo == -10**9 and hi == 10**9): return None
        if not any(ys) or all(ys): return None
        rep = min(max(0, lo), hi) if lo <= 0 <= hi else (lo if abs(lo) <= abs(hi) else hi)
        return rep, {'interval': [lo, hi], 'alternatives': hi - lo + 1, 'representative': rep, 'discriminating_inputs': _discriminating(op, lo, hi)}
    if op in ('mod', 'fdiv', 'max2', 'min2', 'eq'):
        for th in range(-10, 11):
            if op in ('mod', 'fdiv') and th == 0: continue
            try:
                f = {'mod': lambda e: e % th, 'fdiv': lambda e: e // th, 'max2': lambda e: max(e, th), 'min2': lambda e: min(e, th), 'eq': lambda e: e == th}[op]
                if all(f(e) == y for e, y in zip(ev, ys)) and th not in (0, 1, 2): return th, {'exact': True, 'searched': '-10..10'}
            except Exception: pass
    return None


def _discriminating(op, lo, hi, cap=50):
    """Inputs on which the candidate thresholds θ ∈ [lo, hi] disagree, computed directly (73.2; Astra's correction: for
    x > θ with θ ∈ {2, 3} only x = 3 separates them; the interval's boundary values do not)."""
    f = {'gt': lambda x, t: x > t, 'ge': lambda x, t: x >= t, 'lt': lambda x, t: x < t, 'le': lambda x, t: x <= t}[op]
    if hi - lo > cap: return {'range': [lo, hi + 1], 'note': 'too many to list'}
    return [x for x in range(lo - 1, hi + 2) if len({f(x, t) for t in range(lo, hi + 1)}) > 1]


LEAF_MAX = 6       # leaf banks grow blindly only up to this size; larger programs come from structure
AHEAD = 2          # structured steps look this many levels beyond the leaf bank (73.4)


class Goal:
    """A node of the shared, resumable subgoal graph: one specification, its bank (grown one size at a time) and its
    decomposition children (created once, advanced later). Identical specifications share one node."""

    def __init__(self, envs, ys, t, ctx, depth):
        self.envs, self.ys, self.t, self.ctx, self.depth = envs, ys, t, ctx, depth
        self.bank = Bank(envs, ctx); self.level = 0; self.result = None; self.children = None; self.children_level = -1
        self.target = (t, _key(ys))

    def advance(self, level):
        """Iterative deepening, structure first (73.1): at each level, aggregate and decomposition steps run on the terms
        already built; only then does the leaf bank grow, and only up to LEAF_MAX (blind growth is the expensive part)."""
        while self.result is None and self.level < level:
            self.level += 1; L = self.level
            if L + AHEAD >= 4:
                q = self.aggregate(L + AHEAD)
                if q is not None: self.result = q; return q
                if self.depth < 2:
                    q = self.decompose(L + AHEAD)
                    if q is not None: self.result = q; return q
            if L <= LEAF_MAX:
                self.bank.grow(L)
                for tt, q, v in self.bank.by_size.get(L, []):
                    if (tt, _key(v)) == self.target: self.result = q; return q
                q, info = solve_theta(self.bank, L, self.t, self.ys, self.ctx)
                if q is not None: self.ctx.stats['theta'].append(info); self.result = q; return q
        return self.result

    def aggregate(self, L):
        """y = AGG(map(f, E)) or AGG(filter(p, E)): no per-element specification exists, so bodies from the task-domain
        body bank are checked directly (decompose-v1's aggregate goal, generalized; bodies may read outer variables)."""
        if self.t != N: return None
        body = self.bank.body_bank()
        if body is None: return None
        small = [(q, v) for s in range(1, min(self.level, 5) + 1) for q, v in self.bank.of(s, LN)]
        bmax = L - 4; body.grow_to(bmax)
        for bs in range(1, bmax + 1):
            for bt, bq, _ in body.by_size.get(bs, []):
                for E, ev in small:
                    if any(v is _ERR for v in ev): continue
                    forms = [(a, ['prim', a, ['map', ['lam', 1, bq], E]]) for a in ('sum', 'product', 'max', 'min')] if bt == N else                             [('len', ['prim', 'len', ['filter', ['lam', 1, bq], E]])]
                    for _, q in forms:
                        if S.nodes(q) != L: continue
                        self.ctx.tick()
                        if _key(evaluate(q, self.envs, self.ctx)) == self.target[1]: return q
        return None

    def decompose(self, L):
        """Create decomposition children once (from the cheap terms available now); advance each to the budget L allows."""
        if self.children is None or self.children_level != self.level:
            self.children = list(_children(self)); self.children_level = self.level
        for kind, build, subs, cost in self.children:
            for g in subs:
                if g.advance(L - cost) is None: break
            else:
                q = build([g.result for g in subs])
                if q is not None: return q
        return None


def goal(envs, ys, t, ctx, depth):
    key = (t, json.dumps(envs, sort_keys=True), json.dumps(ys, sort_keys=True))
    g = ctx.cache.get(key)
    if g is None: g = Goal(envs, ys, t, ctx, depth); ctx.cache[key] = g; ctx.stats['subgoals'] += 1
    else: ctx.stats['cache_hits'] += 1
    return g


def _children(g):
    """Decompositions of goal g through map, filter, scan and an if-split (73.1)."""
    envs, ys, t, ctx, bank = g.envs, g.ys, g.t, g.ctx, g.bank
    small = [(q, v) for s in range(1, min(g.level, 5) + 1) for q, v in bank.of(s, LN)]
    if t in (LN, LB):
        for E, ev in small:
            if any(v is _ERR for v in ev) or not all(len(a) == len(y) for a, y in zip(ev, ys)): continue
            sub_envs = [[e] + env for env, a in zip(envs, ev) for e in a]; sub_ys = [w for y in ys for w in y]
            if sub_envs:
                yield ('map', (lambda E: lambda r: ['map', ['lam', 1, r[0]], E])(E), [goal(sub_envs, sub_ys, N if t == LN else B, ctx, g.depth + 1)], 2)
        if t == LN:
            for E, ev in small:
                if any(v is _ERR for v in ev): continue
                labs = [_subseq(y, a) for a, y in zip(ev, ys)]
                if any(l is None for l in labs) or all(all(l) for l in labs): continue
                sub_envs = [[e] + env for env, a in zip(envs, ev) for e in a]; sub_ys = [k for l in labs for k in l]
                yield ('filter', (lambda E: lambda r: ['filter', ['lam', 1, r[0]], E])(E), [goal(sub_envs, sub_ys, B, ctx, g.depth + 1)], 2)
            for E, ev in small:
                if any(v is _ERR for v in ev) or not all(len(a) == len(y) for a, y in zip(ev, ys)): continue
                sub_envs = [[p, e] + env for env, a, y in zip(envs, ev, ys) for p, e in zip([0] + y[:-1], a)]
                if sub_envs:
                    yield ('scan', (lambda E: lambda r: ['scan', ['lam', 2, r[0]], ['lit', 0], E])(E),
                           [goal(sub_envs, [w for y in ys for w in y], N, ctx, g.depth + 1)], 3)
    for c, cv in [(q, v) for s in (2, 3) for q, v in bank.of(s, B)]:      # if-split last, and it costs more (below)
        if any(v is _ERR for v in cv) or all(cv) or not any(cv): continue
        T = [i for i, v in enumerate(cv) if v]; F = [i for i, v in enumerate(cv) if not v]
        if len(T) < 2 or len(F) < 2: continue                    # each branch needs its own evidence
        yield ('if', (lambda c: lambda r: ['if', c, r[0], r[1]])(c),
               [goal([envs[i] for i in T], [ys[i] for i in T], t, ctx, g.depth + 1),
                goal([envs[i] for i in F], [ys[i] for i in F], t, ctx, g.depth + 1)], 3)


def solve(envs, ys, t, ctx, max_size=10, depth=0):
    """A term of type t producing ys in each environment, or None (iterative deepening over the subgoal graph)."""
    return goal(envs, ys, t, ctx, depth).advance(max_size)


def _subseq(y, a):
    lab, j = [], 0
    for v in a:
        if j < len(y) and json.dumps(v) == json.dumps(y[j]): lab.append(True); j += 1
        else: lab.append(False)
    return lab if j == len(y) else None


def library_entry(name):
    """Describe a stored procedure for use as a component, if its type is concrete over N/B/lists."""
    from . import sigma2_types as T
    d = S.definition(name); ft = T.check_procedure(d['params'], d['body'])
    ins, out = ft[1], ft[2]
    conv = lambda x: x if x in (N, B) else (('L', x[1]) if isinstance(x, tuple) and x[0] == 'L' and x[1] in (N, B) else None)
    ins = tuple(conv(x) for x in ins); out = conv(out)
    if out is None or any(x is None for x in ins): return None
    return {'name': name, 'ins': ins, 'out': out}


def synthesize(cases, seconds=10.0, max_size=10, library=(), max_cands=None):
    """Program for the cases, or None, with stats (candidates, fuel, subgoals, cache hits, θ uncertainty)."""
    t0 = time.perf_counter(); ctx = Ctx(seconds, [e for e in (library_entry(n) for n in library) if e], max_cands)
    t = column_type([c['output'] for c in cases]); envs = [[c['input']] for c in cases]; ys = [c['output'] for c in cases]
    if t is None: return None, {'error': 'unsupported output type'}
    try: q = solve(envs, ys, t, ctx, max_size)
    except Budget: q = None; ctx.stats['budget'] = True
    ok = q is not None and all(_safe_run(q, c['input']) == c['output'] for c in cases)
    st = dict(ctx.stats, candidates=ctx.cands, fuel=ctx.fuel, seconds=round(time.perf_counter() - t0, 3), size=S.nodes(q) if ok else None)
    return (q if ok else None), st


def _safe_run(q, x):
    try: return S.run(q, x)
    except (S.Invalid, S.Undefined, S.Exhausted): return _ERR
