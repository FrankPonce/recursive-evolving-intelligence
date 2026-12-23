"""CURRICULUM-2 learner: a procedure from a lesson that shows the steps (generalizes rei/lesson.py's single loop form).

Supplied by a lesson (experiments/CURRICULUM-2/check_lessons.py `student_view`): types, argument names, worked cases, and
for each named step its pattern, what it reads, its type and, for one or two traced cases, the values it went through.
NOT supplied: any rule (what a step computes, tests, starts from or stops on). REI constructs those:

  1. each unknown expression of a step is synthesized from the traced values: bottom-up enumeration over the step's
     variables, smallest first, deduplicated by behavior on the traced rows AND on perturbed copies of them (so two rules
     that agree on the trace only by accident stay apart), then two-way and three-way case splits on small tests;
     several consistent rules are kept, smallest first
  2. the pattern gives the program form (each / keep: e_each; state / repeat: e_loop; direct: a term; rei/taught.py)
  3. the steps are chained and the whole is run on EVERY worked case, best-ranked rules first, until one assembly
     reproduces all of them; a last step that is a term or a map is synthesized from all cases, not only the traced
  4. the verified program is stored as one callable operator (taught.store)

Every candidate is charged to the active work meter (generated, executed, visits), kernel runs charge themselves.
"""
from __future__ import annotations

import heapq
import itertools
import random
import re

from rei import taught
from rei import seqtypes as ST
from rei.deduce import K
from rei.taught import ERR, X
from exnihilo import cosmos
from exnihilo.cosmos import dump

MAX_COST = 9
MAX_CANDIDATES = 40000          # per unknown expression
KEEP = 12                       # rules kept per unknown expression
PROBES = 8
ASSEMBLIES = 600                # assembled prefixes run per lesson
PREDICATES = 160
LONG, WIDER = 11, 4             # a best rule ranked LONG or worse is looked for again with WIDER times the candidates
UNUSED = 3                      # rank penalty for ignoring a value the step is said to read


def _charge(k, n=1):
    from rei import work
    m = work.active()
    if m is not None and n: m.charge(k, n)


# ---- types and terms -----------------------------------------------------------------------------------------------
def tkind(t):
    """n number, b bool, l flat number list (a tuple of numbers too), r list of lists"""
    if t == ST.Int: return 'n'
    if t == ST.Bool: return 'b'
    items = [t.elem] if isinstance(t, ST.Seq) else list(t.items)
    return 'l' if all(i == ST.Int for i in items) else 'r'


def vkind(v):
    if type(v) is bool: return 'b'
    if type(v) is int: return 'n'
    return 'r' if v and any(isinstance(e, list) for e in v) else 'l'


SELK = {'n': 'n', 'b': 'b', 'l': 'l', 'r': 'l'}


def sel(i, k, x=X): return [f'd_a{i}{SELK[k]}', x]


def nest(terms):
    """Right-nested pairs, always a list value (one term is padded)."""
    if len(terms) == 1: return ['pair', terms[0], ['d_k0', X]]
    return ['pair', terms[0], terms[1] if len(terms) == 2 else nest(terms[1:])]


def nested(i, n, k, base):
    """Item i of nest() of n terms."""
    if n == 1: return sel(0, k, base)
    for _ in range(min(i, n - 1) - (i == n - 1)): base = sel(1, 'l', base)
    return sel(1 if i == n - 1 else 0, k, base)


def nest_value(vals):
    if len(vals) == 1: return [vals[0], 0]
    return [vals[0], vals[1] if len(vals) == 2 else nest_value(vals[1:])]


def subst(p, q):
    """p with every ['input'] replaced by q (p holds no higher-order operator)."""
    return q if p == X else [p[0]] + [subst(c, q) for c in p[1:]]


EMPTY = ['d_tail', ['d_single', ['d_k0', X]]]
def only(t): return ['d_tail', ['pair', t, t]]  # noqa: E302   [value]


# ---- the expression language ---------------------------------------------------------------------------------------
def _f(name): return taught.tables()[0][name][2]


def _ops():
    """(cost, argument kinds, result kind, function, term builder)"""
    o = []

    def op(name, ins, out, cost=1, symmetric=False):
        o.append((cost, ins, out, _f(name), lambda *a, name=name: [name, *a], symmetric))
    op('add', 'nn', 'n', symmetric=True); op('subtract', 'nn', 'n'); op('d_mul', 'nn', 'n', 2, symmetric=True)
    op('d_fdiv', 'nn', 'n', 2); op('d_mod', 'nn', 'n', 2); op('abs', 'n', 'n')
    op('d_gt', 'nn', 'b'); op('equal', 'nn', 'b', symmetric=True)
    for k in 'lr':
        op('length', k, 'n'); op('d_take', k + 'n', k); op('d_drop', k + 'n', k); op('reverse', k, k)
        op('concat', k + k, k)
    op('d_member', 'ln', 'b'); op('equal', 'll', 'b', symmetric=True)
    op('d_nth', 'ln', 'n'); op('d_last', 'l', 'n'); op('sum', 'l', 'n'); op('d_max', 'l', 'n'); op('d_min', 'l', 'n')
    op('d_snoc', 'ln', 'l'); op('d_cons', 'nl', 'l'); op('d_single', 'n', 'l'); op('d_nsort', 'l', 'l'); op('zip', 'll', 'r')
    mx, mn, rh = _f('d_max'), _f('d_min'), _f('d_rhead')
    o.append((2, 'nn', 'n', lambda a, b: mx([a, b]), lambda a, b: ['d_max', ['pair', a, b]], True))
    o.append((2, 'nn', 'n', lambda a, b: mn([a, b]), lambda a, b: ['d_min', ['pair', a, b]], True))
    o.append((1, 'nn', 'l', lambda a, b: [a, b], lambda a, b: ['pair', a, b], False))
    o.append((1, 'rn', 'l', lambda r, n: rh(r[max(0, n):]), lambda r, n: ['d_rhead', ['d_drop', r, n]], False))
    return o


def _key(v):
    return tuple(_key(e) for e in v) if type(v) is list else v


class Expressions:
    """Bottom-up enumeration over rows. variables: [(term, kind)]; rows: [values] (the first `labelled` have targets, the
    rest only tell rules apart); defined: rows that must evaluate without an error."""

    def __init__(self, variables, rows, labelled, calls=(), cap=MAX_CANDIDATES, defined=None, lists=True, places=()):
        self.rows, self.nl, self.cap = rows, labelled, cap
        self.defined = labelled if defined is None else defined
        places = [(variables[i][0], [r[i] for r in rows], variables[j][0], [r[j] for r in rows]) for i, j in places]
        self.level = {}                         # (kind, cost) -> [(term, values)]
        self.seen = {k: set() for k in 'nblr'}
        self.all = {k: [] for k in 'nblr'}      # (cost, term, values)
        self.n = 0
        self.ops = [o for o in _ops() if lists or o[2] not in 'lr' or o[4](X, X)[0] in ('d_take', 'd_drop', 'd_rhead')
                    if len(o[1]) == 2 or lists or o[2] not in 'lr'] + list(calls)
        for i, (term, k) in enumerate(variables): self._add(k, 1, term, [r[i] for r in rows])
        for lt, lv, nt, nv in places:                                       # a list read at a counter: one unit
            try: self._add('n', 2, ['d_nth', lt, nt], [x[n % len(x)] if x else None for x, n in zip(lv, nv)])
            except TypeError: pass
        for c in range(10): self._add('n', 1 if c < 3 else 3, [f'd_k{c}', X], [c] * len(rows))
        for c in (1, 2): self._add('n', 2, ['subtract', ['d_k0', X], [f'd_k{c}', X]], [-c] * len(rows))
        self._add('l', 1, EMPTY, [[] for _ in rows])
        self.done = 1

    def _add(self, k, cost, term, vals):
        if any(v is None for v in vals[:self.defined]): return
        key = tuple((type(v) is bool, _key(v)) if type(v) is not list else _key(v) for v in vals)
        if key in self.seen[k]: return
        self.seen[k].add(key); self.level.setdefault((k, cost), []).append((term, vals)); self.all[k].append((cost, term, vals))

    def grow(self):
        """One more cost level; False when the allowance or the cost limit is reached."""
        cost = self.done + 1
        if cost > MAX_COST or self.n >= self.cap: return False
        nr = len(self.rows)
        for c, ins, out, fn, build, symmetric in self.ops:
            left = cost - c
            splits = [(left,)] if len(ins) == 1 else [(a, left - a) for a in range(1, left)] if len(ins) == 2 else \
                [(a, b, left - a - b) for a in range(1, left) for b in range(1, left - a)]
            for sp in splits:
                if symmetric and sp[0] > sp[1]: continue
                pools = [self.level.get((k, s), ()) for k, s in zip(ins, sp)]
                for args in itertools.product(*pools):
                    if self.n >= self.cap: self.done = cost; return False
                    self.n += 1
                    vals, bad = [], False
                    for j in range(nr):
                        try:
                            a = [x[1][j] for x in args]
                            if any(v is None for v in a): raise ValueError
                            v = fn(*a)
                            if type(v) is int and abs(v) > 10 ** 12 or type(v) is list and len(v) > 200: raise ValueError
                        except ERR:
                            if j < self.defined: bad = True; break
                            v = None
                        vals.append(v)
                    _charge('generated'); _charge('executed'); _charge('visits_logical', cost * max(1, len(vals)))
                    if not bad: self._add(out, cost, build(*[x[0] for x in args]), vals)
        self.done = cost
        return True


def _leaf(cost, term): return (cost, ('is', term))


def _splits(E, kind, targets, keep, need=()):
    """Case splits: [(cost, tree)] with tree = ('is', term) | ('if', test, tree, tree); covers every labelled row."""
    nl = E.nl; full = (1 << nl) - 1
    if kind == 'b':
        exprs = [(1, True, sum(1 << i for i, t in enumerate(targets) if t is True)), (1, False, sum(1 << i for i, t in enumerate(targets) if t is False))]
    else:
        exprs, per = [], {}
        for c, term, vals in E.all[kind]:
            m = sum(1 << i for i in range(nl) if vals[i] == targets[i])
            if m and per.get(m, 0) < 3: per[m] = per.get(m, 0) + 1; exprs.append((c, term, m))
    tests, per = [], {}
    for c, term, vals in E.all['b']:
        m = sum(1 << i for i in range(nl) if vals[i] is True)
        if m in (0, full) or per.get(m, 0) >= 3: continue
        per[m] = per.get(m, 0) + 1; tests.append((c, term, m))
        if len(tests) >= PREDICATES: break
    _charge('visits_logical', len(exprs) + len(tests))
    cover_memo, memo = {}, {}

    def cover(m):
        if m not in cover_memo:
            _charge('visits_logical', len(exprs))
            cover_memo[m] = [_leaf(c, t) for c, t, e in exprs if e & m == m][:4]
        return cover_memo[m]

    def score(z):
        text = repr(z[1]); return (z[0] + UNUSED * sum(n not in text for n in need), text)

    def solve(m, depth):
        if (m, depth) in memo: return memo[m, depth]
        out = list(cover(m))
        if depth and not (out and depth < 2):
            for c, t, p in tests:
                a, b = m & p, m & ~p
                if not a or not b: continue
                for (ca, ta), (cb, tb) in itertools.product(solve(a, depth - 1)[:3], solve(b, depth - 1)[:3]):
                    out.append((c + ca + cb + 1, ('if', t, ta, tb)))
        out = heapq.nsmallest(keep, out, key=score)
        memo[m, depth] = out
        return out
    one = solve(full, 1)
    return one or solve(full, 2)


def _inverse(E, kind, targets, need):
    """Rules whose last operation is add, subtract or concat, found by looking up the missing part (no enumeration)."""
    if kind not in 'nl' or not targets: return []
    nl = E.nl; index = {}
    for c, term, vals in E.all[kind]:
        if any(v is None for v in vals[:nl]): continue
        index.setdefault(_key(vals[:nl]), []).append((c, term))
    _charge('visits_logical', 2 * len(E.all[kind]))
    out = []

    def look(rest, make, base):
        for c, t in index.get(_key(rest), ())[:3]: out.append((base + c + 1, ('is', make(t))))
    if kind == 'n':
        for c, a, vals in E.all['n']:
            v = vals[:nl]
            look([t - x for t, x in zip(targets, v)], lambda b, a=a: ['add', a, b], c)
            look([x - t for t, x in zip(targets, v)], lambda b, a=a: ['subtract', a, b], c)
        return heapq.nsmallest(4 * KEEP, out, key=lambda z: (z[0], repr(z[1])))

    def prefixes(goal):
        return [(c, a, [g[len(x):] for g, x in zip(goal, vals)]) for c, a, vals in E.all['l']
                if any(vals[:nl]) and all(x is not None and g[:len(x)] == x for g, x in zip(goal, vals))]
    for c, a, rest in prefixes(targets):
        look(rest, lambda b, a=a: ['concat', a, b], c)
        for c2, a2, rest2 in prefixes(rest)[:40] if any(rest) else ():
            look(rest2, lambda b, a=a, a2=a2: ['concat', ['concat', a, a2], b], c + c2 + 1)
    return heapq.nsmallest(4 * KEEP, out, key=lambda z: (z[0], repr(z[1])))


def synthesize(E, kind, targets, keep=KEEP, need=()):
    """Up to `keep` rules (rank, tree) consistent with the targets on every labelled row, best first. The rank is the
    cost plus UNUSED for every value in `need` (what the lesson says the step reads) that the rule ignores."""
    need = [repr(n) for n in need]
    rank = lambda z: (z[0] + UNUSED * sum(n not in repr(z[1]) for n in need), z[1])  # noqa: E731
    found, seen, last = [], 0, False
    while True:
        new = E.all[kind][seen:]; seen = len(E.all[kind])
        found += [rank(_leaf(c, t)) for c, t, v in new if all(type(a) is type(b) and a == b for a, b in zip(v, targets))]
        if E.done in (3, 4, 5) or last: found += [rank(z) for z in _splits(E, kind, targets, keep, need)]
        if E.done > 2: found += [rank(z) for z in _inverse(E, kind, targets, need)]
        if last or found and E.done > min(found, key=lambda z: z[0])[0] + 1: break      # later rules rank well below the best
        last = not E.grow()
    return sorted({repr(z[1]): z for z in sorted(found, key=lambda z: (-z[0], repr(z[1])))}.values(), key=lambda z: (z[0], repr(z[1])))[:keep]


def to_term(tree, kind, leaf=lambda t: t):
    """A case tree as a term. kind 'b' leaves may be True / False."""
    if kind == 'b':
        if tree[0] == 'is' and not isinstance(tree[1], bool): return tree[1]
        if tree[0] == 'is': return ['equal', ['d_k0', X], ['d_k0' if tree[1] else 'd_k1', X]]
        if tree[2:] == (('is', True), ('is', False)): return tree[1]
        return ['equal', to_term(_numeric(tree), 'n'), ['d_k1', X]]
    if tree[0] == 'is': return leaf(tree[1])
    return ['d_ifn' if kind == 'n' else 'd_ifl', tree[1], to_term(tree[2], kind, leaf), to_term(tree[3], kind, leaf)]


def _numeric(tree):
    if tree[0] == 'if': return ('if', tree[1], _numeric(tree[2]), _numeric(tree[3]))
    if isinstance(tree[1], bool): return ('is', ['d_k1' if tree[1] else 'd_k0', X])
    return ('if', tree[1], ('is', ['d_k1', X]), ('is', ['d_k0', X]))


# ---- rows ----------------------------------------------------------------------------------------------------------
def _perturb(rows, n):
    """Deterministic variations of the traced rows: values mixed between rows, numbers moved, lists edited."""
    rng = random.Random(20261222); out = []

    def vary(v):
        if type(v) is bool: return rng.random() < 0.5
        if type(v) is int: return v + rng.choice((-3, -1, 0, 1, 2, 5))
        if not v or rng.random() < 0.15: return []
        if isinstance(v[0], list): return [vary(e) for e in v[:rng.randint(1, len(v))]]
        w = [vary(e) for e in v]
        return w + [rng.randint(-9, 9)] if rng.random() < 0.4 else w
    for _ in range(n if rows else 0): out.append([vary(rng.choice(rows)[i]) for i in range(len(rows[0]))])
    return out


def _unique(rows, targets):
    seen, r2, t2 = {}, [], []
    for r, t in zip(rows, targets):
        k = dump(r)
        if k in seen:
            if dump(seen[k]) != dump(t): return None, None       # the step's reads do not determine it
            continue
        seen[k] = t; r2.append(r); t2.append(t)
    return r2, t2


def value(term, env):
    """A rule's value on one row; env: {repr(variable term): value}. None where it is undefined."""
    k = repr(term)
    if k in env: return env[k]
    if term[0].startswith('d_k'): return int(term[0][3:])
    a = [value(t, env) for t in term[1:]]
    if any(v is None for v in a): return None
    try:
        return _f(term[0])(*a)
    except ERR:
        return None


def _distinct(found, variables, data):
    """One rule (the best ranked) per behavior on the traced and the perturbed rows."""
    envs = [{repr(t): v for (t, _), v in zip(variables, row)} for row in data]; out, seen = [], set()
    for z in sorted(found, key=lambda z: (z[0], repr(z[1]))):
        _charge('executed'); _charge('visits_logical', z[0] * len(envs))
        k = repr([value(z[1], e) for e in envs])
        if k not in seen: seen.add(k); out.append(z)
    return out


def rules(variables, rows, targets, calls=(), more=(), cap=MAX_CANDIDATES, need=(), probes=(), places=()):
    """Rules for one unknown value: [(cost, term, kind)]. A tuple or pair value may be built part by part. When the best
    rule is long, a wider enumeration looks for a shorter one."""
    rows, targets = _unique(rows, targets)
    if not rows: return []
    kinds = {vkind(t) for t in targets}
    kind = 'r' if 'r' in kinds else 'l' if 'l' in kinds else kinds.pop() if len(kinds) == 1 else None
    if kind is None: return []
    more = [m for m in more if m not in rows]
    data = rows + more + [p for p in probes if p not in rows] + _perturb(rows, PROBES)
    out = []
    for c in (cap, (WIDER if kind in 'nb' else 2) * cap):
        out += _rules(variables, rows, targets, kind, data, len(rows) + len(more), calls, c, need, places)
        out = _distinct(out, variables, data)
        if out and out[0][0] < LONG: break
    return out[:KEEP]


def _rules(variables, rows, targets, kind, data, defined, calls, cap, need, places):
    out = []
    if all(type(t) is int for t in targets) and len(set(targets)) == 1 and abs(targets[0]) > 9: out.append((3, K(targets[0]), 'n'))
    new = lambda lists: Expressions(variables, data, len(rows), calls, cap, defined, lists, places)  # noqa: E731
    if kind == 'l':                                             # a list that grows by one item: the unknown is the item
        for i, (term, k) in enumerate(variables):
            if k == 'l' and all(len(t) == len(r[i]) + 1 and t[:-1] == r[i] for r, t in zip(rows, targets)):
                grown = synthesize(new(False), 'n', [t[-1] for t in targets], need=need)
                if grown: return [(c + 1, ['d_snoc', term, to_term(t, 'n')], 'l') for c, t in grown]
    E = new(kind in 'lr')
    out += [(c, to_term(t, kind), kind) for c, t in synthesize(E, kind, targets, need=need)]
    if kind == 'l' and not any(c <= 3 for c, _, _ in out) and all(len(t) == 2 for t in targets):
        a, b = (synthesize(E, 'n', [t[i] for t in targets], 4) for i in (0, 1))
        out += [(ca + cb + 1, ['pair', to_term(x, 'n'), to_term(y, 'n')], 'l') for (ca, x), (cb, y) in itertools.product(a, b)]
    return out


# ---- steps ---------------------------------------------------------------------------------------------------------
class Lesson:
    def __init__(self, rei, view, known):
        """known: {lesson id: name of the stored procedure}, for required lessons."""
        self.v, self.known = view, known
        t = ST.parse_type(view['types']['in'])
        self.multi = isinstance(t, ST.Tup) and t.pack
        self.input = 'list' if self.multi else ST.kernel_kind(t)
        self.kinds = dict(zip(view['args'], [tkind(i) for i in (t.items if self.multi else [t])]))
        self.types = dict(zip(view['args'], t.items if self.multi else [t]))
        for s in view['steps']: self.kinds[s['name']] = tkind(ST.parse_type(s['type'])); self.types[s['name']] = ST.parse_type(s['type'])
        self.traced = []                                    # per trace: {name: value}, {step: record}
        for tr in view['traces']:
            x = view['cases'][tr['case']]['input']
            env = dict(zip(view['args'], x if self.multi else [x]))
            env.update({n: r['value'] for n, r in tr['steps'].items()})
            self.traced.append((env, tr['steps']))
        self.procs = getattr(rei, 'learned_procedures', None) or {}

    def calls(self, step):
        """Required lessons this step calls, as expression operators."""
        out = []
        for r in step.get('calls', self.v['requires']):      # the lesson may name only what it requires, not where
            name = self.known.get(r)
            if name is None:
                if 'calls' in step: raise Missing(r)
                continue
            t = ST.parse_type(self.procs[name]['types']['in']); fn = taught.tables()[0][name][2]
            params = list(t.items) if isinstance(t, ST.Tup) and t.pack else [t]
            res = tkind(ST.parse_type(self.procs[name]['types']['out']))
            ins = ''.join(tkind(p) for p in params)
            out.append((1, ins, res, (lambda *a, fn=fn: fn(list(a))) if len(params) > 1 else fn,
                        lambda *a, name=name: [name, taught.pack_terms(list(a))], False))
        return out

    def candidates(self, step):
        """[(cost, {'main': term over the context, helpers...}, notes)] for one step, from the traces."""
        reads = step['reads']; nr = len(reads); pat = step['pattern']; calls = self.calls(step)
        ctx = lambda base: [(nested(i, nr, self.kinds[r], base), self.kinds[r]) for i, r in enumerate(reads)]  # noqa: E731
        read = lambda env: [env[r] for r in reads]  # noqa: E731
        recs = [(env, st[step['name']]) for env, st in self.traced]
        if pat == 'direct':
            inputs = [dict(zip(self.v['args'], c['input'] if self.multi else [c['input']])) for c in self.v['cases']]
            probes = [read(e) for e in inputs] if set(reads) <= set(self.v['args']) else []
            found = rules(ctx(X), [read(e) for e, _ in recs], [r['value'] for _, r in recs], calls, probes=probes, need=[t for t, _ in ctx(X)])
            return [(c, term, {}, {'rule': term}) for c, term, _ in found]
        if pat in ('each', 'keep'):
            over = step['over'] if isinstance(step['over'], str) else step['over'][0]
            ik = vkind_of_items(self.types[over])
            vs = ctx(sel(0, 'l')) + [(sel(1, ik), ik), (sel(2, 'n'), 'n')]
            rows = [read(e) + [w['item'], w['index']] for e, r in recs for w in r['rows']]
            found = rules(vs, rows, [w['gives'] for _, r in recs for w in r['rows']], calls,
                          need=[t for (t, _), n in zip(vs, reads) if n != over])
            return [(c, *self.each(step, over, term, k)) for c, term, k in found]
        # loops
        names = step['state']; m = len(names)
        overs = [] if pat == 'repeat' else step['over'] if isinstance(step['over'], list) else [step['over']]
        first = next(iter([r for _, r in recs]))
        sk = [vkind(first['start'][n]) for n in names]
        hist = step['result']['take'] == 'history'; total = m + hist
        cx = ctx(sel(1, 'l')); idx = sel(2, 'n')
        vs = cx + [(nested(i, total, k, sel(0, 'l')), k) for i, k in enumerate(sk)] + [(idx, 'n')]
        for o in overs:
            ik = vkind_of_items(self.types[o]); seq = cx[reads.index(o)][0]
            vs.append((['d_nth', seq, idx] if ik == 'n' else ['d_rhead', ['d_drop', seq, idx]], ik))
        row = lambda e, st, i, w: read(e) + [st[n] for n in names] + [i] + [w[k] for k in ('item', 'item2')[:len(overs)]]  # noqa: E731
        numbers = [i for i, (_, k) in enumerate(vs) if k == 'n' and i >= nr]     # counters: the state's numbers and the turn
        places = [(i, j) for i, (_, k) in enumerate(vs) if k == 'l' for j in numbers[:m + 1]] if pat == 'repeat' else []
        turns = [(row(e, w['before'], w['index'], w), w['after']) for e, r in recs for w in r['rows']]
        ends = []
        if pat == 'repeat':
            for e, r in recs: ends.append(row(e, r['rows'][-1]['after'] if r['rows'] else r['start'], len(r['rows']), {}))
        parts, notes = [], []
        for n in names:
            u = rules(vs, [t for t, _ in turns], [a[n] for _, a in turns], calls, ends, places=places,
                      need=[t for (t, _), q in zip(cx, reads) if pat == 'state' and q not in overs])
            if not u: raise NoRule(step['name'], f'update of {n}')
            parts.append(u); notes.append(f'update {n}')
        base = [read(e) for e, _ in recs]
        for n in names:
            u = rules(ctx(X), base, [r['start'][n] for _, r in recs], calls)
            if not u: raise NoRule(step['name'], f'start of {n}')
            parts.append(u); notes.append(f'start {n}')
        if pat == 'repeat':
            g = rules(vs, [t for t, _ in turns] + ends, [True] * len(turns) + [False] * len(ends), calls, places=places)
            if not g: raise NoRule(step['name'], 'when to go on')
            n = rules(ctx(X), base, [r['at_most'] for _, r in recs], calls)
            if not n: raise NoRule(step['name'], 'the most turns')
            parts += [g, n]; notes += ['go on while', 'at most']
        out = []
        for idxs in _by_rank([[c for c, _, _ in p] for p in parts], 60):
            pick = [p[i] for p, i in zip(parts, idxs)]
            terms = [t for _, t, _ in pick]
            upd, start = terms[:m], terms[m:2 * m]
            if pat == 'repeat': go, n = terms[2 * m], terms[2 * m + 1]
            else:
                go = ['d_even', ['d_k0', X]]
                ls = [['length', cx0] for cx0 in (ctx(X)[reads.index(o)][0] for o in overs)]
                n = ls[0] if len(ls) == 1 else ['d_min', ['pair', *ls]]
            helpers = {f'u{i}': (t, k) for i, (t, k) in enumerate(zip(upd, sk))}
            new = [[f'u{i}', X] for i in range(m)]
            var = names.index(step['result']['var']); ini = list(start)
            if hist:
                new.append(['d_snoc', nested(m, total, 'l', sel(0, 'l')), nested(var, total, 'n', sel(0, 'l'))]); ini.append(EMPTY)
            helpers['go'] = (go, 'b'); helpers['n'] = (n, 'n')
            body = ['pair', ['go', X], nest(new)]
            for i, t in enumerate(ini): helpers[f's{i}'] = (t, 'l' if i >= m else sk[i])
            loop = ['e_loop', body, ['pair', ['n', X], nest([[f's{i}', X] for i in range(total)])], X]
            helpers['loop'] = (loop, 'l')
            end = nested(var, total, sk[var], X)
            if hist: end = ['d_snoc', nested(m, total, 'l', X), end]
            helpers['end'] = (end, 'l' if hist else sk[var])
            out.append((sum(c for c, _, _ in pick), ['end', ['loop', X]], helpers, dict(zip(notes, terms))))
        return out

    def each(self, step, over, term, k):
        x = nested(step['reads'].index(over), len(step['reads']), self.kinds[over], X)
        if step['pattern'] == 'keep':
            ik = vkind_of_items(self.types[over]); it = sel(1, ik)
            f = ['d_ifl', term, ['d_single', it] if ik == 'n' else only(it), EMPTY]
        else:
            f = ['d_single', term] if k == 'n' else only(term)
        return ['e_each', ['f', X], X, x], {'f': (f, 'l')}, {'rule': term}


def vkind_of_items(t):
    items = [t.elem] if isinstance(t, ST.Seq) else list(t.items)
    return tkind(items[0])


def _by_rank(costs, cap):
    """Index tuples in order of total cost, at most cap. costs: one ascending list per position."""
    total = lambda i: sum(c[k] for c, k in zip(costs, i))  # noqa: E731
    zero = (0,) * len(costs)
    heap, seen = [(total(zero), zero)], {zero}
    while heap and cap:
        _, i = heapq.heappop(heap); yield i; cap -= 1
        for j in range(len(costs)):
            n = i[:j] + (i[j] + 1,) + i[j + 1:]
            if n[j] < len(costs[j]) and n not in seen: seen.add(n); heapq.heappush(heap, (total(n), n))


class NoRule(Exception):
    """A step's rule could not be constructed: (step, part)."""


class Missing(Exception):
    """A required lesson was not acquired."""


KIND = {'n': 'number', 'b': 'bool', 'l': 'list', 'r': 'list'}


def build(L, chosen):
    """(program, helpers) of the chained steps `chosen` = [(term over context, helpers)], over the packed input.
    env_0 is the input, env_j = [value of step j, env_(j-1)]; each step's context holds only what it reads."""
    steps = L.v['steps']; args = L.v['args']; helpers = {}
    order = {s['name']: j + 1 for j, s in enumerate(steps)}

    def read(name, j):                                     # value `name` out of env_j
        back = j - order.get(name, 0); e = X
        for i in range(back):                               # the innermost item is the input itself, maybe a number
            e = sel(1, 'l' if i < j - 1 or L.multi else L.kinds[args[0]], e)
        if name in order: return sel(0, L.kinds[name], e)
        return sel(args.index(name), L.kinds[name], e) if L.multi else e
    env = X
    for j, (term, hs) in enumerate(chosen):
        s = steps[j]; names = {h: f'h{j + 1}{h}' for h in hs}
        for h, (p, k) in hs.items(): helpers[names[h]] = {'program': taught._rename(p, names), 'kind': KIND[k]}
        helpers[f'c{j + 1}'] = {'program': nest([read(r, j) for r in s['reads']]), 'kind': 'list', 'in': L.input if j == 0 else 'list'}
        helpers[f'v{j + 1}'] = {'program': taught._rename(term, names), 'kind': KIND[L.kinds[s['name']]]}
        value = [f'v{j + 1}', [f'c{j + 1}', X]]
        if j == len(chosen) - 1: return inline(subst(value, env), helpers)
        helpers[f'e{j + 1}'] = {'program': ['pair', value, X], 'kind': 'list', 'in': L.input if j == 0 else 'list'}
        env = [f'e{j + 1}', env]


def _guarded(term, helpers):
    """The same loop with every list read at a counter padded by one 0. A loop's body also runs on the turn that ends it,
    where the counter may be past the end, or the list empty (which the kernel refuses to read)."""
    def go(p):
        q = [p[0]] + [go(c) for c in p[1:]]
        return ['d_nth', ['d_snoc', q[1], ['d_k0', X]], q[2]] if q[0] == 'd_nth' and q[2][0].startswith('d_a') else q
    return go(term), {n: (go(t), k) for n, (t, k) in helpers.items()}


def inline(program, helpers):
    """Replace a helper called on the unchanged input by its body wherever the kernel's program limits allow: the same
    values with fewer node visits. Helpers no longer called are dropped."""
    def fits(p):
        try:
            cosmos.size(p); return True
        except ValueError:
            return False

    def go(p):
        p = [p[0]] + [go(c) for c in p[1:]]
        return bodies[p[0]] if p[0] in bodies and p[1:] == [X] else p
    helpers = {n: dict(h) for n, h in helpers.items()}
    for n in list(helpers):
        bodies = {n: helpers[n]['program']}
        for m in [m for m in helpers if m != n]:
            q = go(helpers[m]['program'])
            if fits(q): helpers[m]['program'] = q
        q = go(program)
        if fits(q): program = q
    used, todo = set(), [program]
    while todo:
        for n in _names(todo.pop()) & set(helpers) - used: used.add(n); todo.append(helpers[n]['program'])
    return program, {n: h for n, h in helpers.items() if n in used}


def _names(p):
    return {p[0]}.union(*[_names(c) for c in p[1:]])


def _run(L, chosen, x):
    try:
        p, h = build(L, chosen)
        return taught.run(p, x, h)
    except ERR:
        return None


def acquire(rei, view, known):
    """Construct, assemble and verify the lesson's procedure from its steps. Returns {'program', 'helpers', ...} (program
    None on failure) with a provenance record; stores nothing."""
    steps = view['steps']; cases = view['cases']
    prov = {'supplied': ['types', 'argument names', f'{len(cases)} worked cases',
                         'steps: name, pattern, reads, type, state names, which state is the result',
                         f"traced values of {len(view['traces'])} case(s)"] + [f'call of lesson {r}' for r in view['requires']],
            'constructed': {}, 'failed': None}
    fail = lambda why: {'program': None, 'provenance': dict(prov, failed=why)}  # noqa: E731
    L = Lesson(rei, view, known)
    missing = [r for r in view['requires'] if r not in known]
    if missing: prov['missing_requirements'] = missing
    cands = []
    for s in steps:
        try:
            c = L.candidates(s)
            if not c: raise NoRule(s['name'], 'rule')
        except NoRule as e:
            c = []; prov['constructed'][s['name']] = f'failed: {e.args[1]}'
            if prov['failed'] is None: prov['failed'] = {'step': s['name'], 'part': e.args[1]}
        except Missing as e:
            c = []; prov['constructed'][s['name']] = 'failed: lesson not acquired: ' + e.args[0]
            if prov['failed'] is None: prov['failed'] = {'step': s['name'], 'part': 'required lesson ' + e.args[0]}
        cands.append(c)
        if c: prov['constructed'][s['name']] = f'{len(c)} consistent rule(s)'
    final = steps[-1]; resynth = final['pattern'] == 'direct' or final['pattern'] == 'each'
    if not all(cands[:-1]) or not cands[-1] and not resynth: return fail(prov['failed'])
    # best-first over the choice of rules for all steps but the last
    xs = [c['input'] for c in cases]; ys = [c['output'] for c in cases]
    tried = 0; memo = {}; last_memo = {}

    def values(idx):
        """Step values on every case for a prefix of choices (None: undefined somewhere, or off the trace)."""
        nonlocal tried
        if idx in memo: return memo[idx]
        if len(idx) > 1 and values(idx[:-1]) is None: memo[idx] = None; return None
        tried += 1
        ch = [cands[j][i][1:3] for j, i in enumerate(idx)]; s = steps[len(idx) - 1]
        out = [_run(L, ch, x) for x in xs]
        if s['pattern'] == 'repeat' and any(v is None for v in out):
            j, i = len(idx) - 1, idx[-1]; c = cands[j][i]; cands[j][i] = (c[0], *_guarded(c[1], c[2]), c[3])
            out = [_run(L, ch[:-1] + [cands[j][i][1:3]], x) for x in xs]
        if any(v is None for v in out) or any(dump(out[t['case']]) != dump(t['steps'][s['name']]['value']) for t in view['traces']): out = None
        memo[idx] = out
        return out

    def finals(idx):
        """The last step's candidates given the earlier choices."""
        if not resynth: return cands[-1]
        envs = []
        for ci, c in enumerate(cases):
            e = dict(zip(view['args'], c['input'] if L.multi else [c['input']]))
            for j in range(len(idx)): e[steps[j]['name']] = values(idx[:j + 1])[ci]
            envs.append(e)
        reads = final['reads']; key = dump([[e[r] for r in reads] for e in envs])
        if key in last_memo: return []
        last_memo[key] = True
        nr = len(reads)
        if final['pattern'] == 'direct':
            vs = [(nested(i, nr, L.kinds[r], X), L.kinds[r]) for i, r in enumerate(reads)]
            return [(c, t, {}, {'rule': t}) for c, t, _ in rules(vs, [[e[r] for r in reads] for e in envs], ys, L.calls(final), need=[t for t, _ in vs])]
        over = final['over'] if isinstance(final['over'], str) else final['over'][0]
        if any(len(e[over]) != len(y) for e, y in zip(envs, ys)): return []
        ik = vkind_of_items(L.types[over])
        vs = [(nested(i, nr, L.kinds[r], sel(0, 'l')), L.kinds[r]) for i, r in enumerate(reads)] + [(sel(1, ik), ik), (sel(2, 'n'), 'n')]
        rows = [[e[r] for r in reads] + [it, i] for e in envs for i, it in enumerate(e[over])]
        return [(c, *L.each(final, over, t, k)) for c, t, k in rules(vs, rows, [v for y in ys for v in y], L.calls(final), need=[t for (t, _), n in zip(vs, reads) if n != over])]
    # one queue: a prefix, when reached, adds its complete assemblies at their total cost
    count = itertools.count(); queue = []; prefixes = _by_rank([[c[0] for c in cs] for cs in cands[:-1]], ASSEMBLIES)
    cost_of = lambda idx: sum(cands[j][i][0] for j, i in enumerate(idx))  # noqa: E731
    pending = next(prefixes, None)
    while tried <= ASSEMBLIES and (pending is not None or queue):
        if pending is not None and (not queue or cost_of(pending) < queue[0][0]):
            idx, pending = pending, next(prefixes, None)
            if any(values(idx[:j + 1]) is None for j in range(len(idx))): continue
            try:
                last = finals(idx)
            except Missing as e:
                return fail({'step': final['name'], 'part': 'required lesson ' + e.args[0]})
            for f in last: heapq.heappush(queue, (cost_of(idx) + f[0], next(count), idx, f))
            continue
        _, _, idx, f = heapq.heappop(queue)
        ch = [cands[j][i][1:3] for j, i in enumerate(idx)] + [f[1:3]]
        tried += 1
        good = all(dump(_run(L, ch, x)) == dump(y) for x, y in zip(xs, ys))
        if not good and final['pattern'] == 'repeat':
            ch[-1] = _guarded(*ch[-1]); good = all(dump(_run(L, ch, x)) == dump(y) for x, y in zip(xs, ys))
        if good:
            p, h = build(L, ch)
            used = [cands[j][i][3] for j, i in enumerate(idx)] + [f[3]]
            for s, u in zip(steps, used): prov['constructed'][s['name']] = u
            prov.update(failed=None, assemblies=tried, verified_cases=len(cases))
            return {'program': p, 'helpers': h, 'kind': KIND[L.kinds[final['name']]], 'types': dict(view['types']), 'provenance': prov}
    prov['assemblies'] = tried
    return fail(prov['failed'] or {'step': None, 'part': 'no assembly reproduces every case'})


def calls_of(rei, name):
    """Stored procedures a stored procedure calls, transitively."""
    out, todo = set(), [name]
    while todo:
        r = rei.learned_procedures[todo.pop()]
        text = dump([r['program'], [h['program'] for h in r['helpers'].values()]])
        for n in set(re.findall(r'"(d_t[0-9a-f]{8})"', text)) - out: out.add(n); todo.append(n)
    return out


def learn(rei, view, known, seconds, steps=True):
    """One lesson. With steps: construct from them, and if that fails search the worked cases as any task; without steps
    (the EXAMPLES arm) only the search. Stores a program that reproduces every worked case as one callable. `known`
    ({lesson id: name}) gains the lesson on success. Call inside solver.language() and taught.installed()."""
    r = {'program': None, 'provenance': None}; route = None
    if steps:
        r = acquire(rei, view, known); route = 'steps'
    prov = r['provenance']
    if r['program'] is None:
        task = {'cases': view['cases'], 'types': {'scheme': ST.SCHEME, **view['types']}}
        with rei.exam():
            s = rei.solve(task, seconds)
        p = s.get('program'); route = 'search'
        if p is not None:
            try:
                fits = all(dump(taught.run(p, c['input'])) == dump(c['output']) for c in view['cases'])
            except ERR:
                fits = False
            if fits:
                k = 'r' if view['types']['out'].startswith(('Seq', 'Tup')) else 'b' if view['types']['out'] == 'Bool' else 'n'
                r = {'program': p, 'helpers': {}, 'kind': KIND[k], 'types': dict(view['types'])}
    if r['program'] is None: return {'name': None, 'route': None, 'provenance': prov}
    rec = {k: r[k] for k in ('program', 'helpers', 'kind', 'types')}
    name = taught.store(rei, dict(rec, lesson=view['id'], route=route, provenance=prov))
    known[view['id']] = name
    return {'name': name, 'route': route, 'provenance': prov}
