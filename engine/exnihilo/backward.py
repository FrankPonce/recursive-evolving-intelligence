"""Backward (deductive) search with witness capabilities (PROP-0/1 integrated into the core, 2026-12-02).

Same decisions as the engine confirmed in PREREG_PROP1A (examples/prop1_parity.py Gen1Counted; checked by
tests/test_backward.py on real forward tables), plus attribution: every returned program carries the ids of the
witnesses on its derivation path, so the organism can account for each witness's utility.

Contract, generic over witnesses (no witness-specific guards):
  * only witnesses whose output kind matches the goal kind ('*' = any) are tried, inverse -> decompose -> one-sided
  * a proposal is accepted only if the operator, applied to the proposed sub-goal values, rebuilds the goal on every
    example AND the values have the kernel's declared argument kinds; otherwise it is rejected (reason counted) and
    the search continues
  * one-sided witnesses that scan the same pool are fused into one traversal
  * budget: deterministic operations (goal expansions, witness applications, lookups) and/or a deadline

Forward table: behaviour (per-input values) -> smallest program, from an accelerated search.Enumerator's output cache
(or by execution when the cache is absent).
"""
import json
import time

from . import cosmos, pulsar
from .cosmos import dump, execute, size

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError)


class Budget(Exception):
    pass


_LEN_REL = {}


def implementation_identity(op):
    """Identity of the operator's implementation (code object, constants, closure values), not just its name."""
    import hashlib
    f = cosmos.OPS[op][2]; c = getattr(f, '__code__', None)
    if c is None: return repr(f)
    cells = tuple(repr(x.cell_contents) for x in (f.__closure__ or ()))
    return hashlib.sha256(repr((c.co_code, c.co_consts, c.co_names, cells)).encode()).hexdigest()[:16]


def domain_identity():
    from . import witnesses as Wt
    return repr((Wt.DOMAIN, len(Wt.domain('number')), len(Wt.domain('list'))))


def length_relation(op, ins, out, arg, max_offsets=3):
    """Set of len(other argument) - len(result) over the certification domain for a list-valued binary operator whose
    other argument (the one a one-sided witness is given) is a list; None if not applicable or not informative.
    A property of the OPERATOR, derived from its own behaviour (bounded domain: a heuristic beyond it)."""
    key = (op, tuple(ins), out, arg, implementation_identity(op), domain_identity())  # audit: stale relations must not survive
    if key in _LEN_REL: return _LEN_REL[key]                                            # a change of operator code or domain
    rel = None
    if out == 'list' and len(ins) == 2 and ins[1 - arg] in ('list', '*'):
        from . import witnesses as Wt
        kinds = ['list' if k == '*' else k for k in ins]; rel = set()
        for args in __import__('itertools').product(*[Wt.domain(k) for k in kinds]):
            try: y = Wt.call(op, list(args))
            except ERR: continue
            if not isinstance(y, list) or not isinstance(args[1 - arg], list): continue
            rel.add(len(args[1 - arg]) - len(y))
        if not rel or len(rel) > max_offsets: rel = None
    _LEN_REL[key] = rel
    return rel


def is_num(v): return type(v) is int or type(v) is float


def kind(Y):
    if all(isinstance(y, list) for y in Y): return 'list'
    if all(is_num(y) for y in Y): return 'number'
    return None


def compile_program(q):
    """A DSL witness program as a closure over the operators' own implementations (higher-order nodes interpreted)."""
    if q == ['input']: return lambda z: z
    op = q[0]
    if op in cosmos.HIGHER or op not in cosmos.OPS: return lambda z, q=q: execute(q, z, {})
    fs = [compile_program(c) for c in q[1:]]; f = cosmos.OPS[op][2]
    if len(fs) == 1: g = fs[0]; return lambda z: f(g(z))
    if len(fs) == 2: g, h = fs; return lambda z: f(g(z), h(z))
    return lambda z: f(*[g(z) for g in fs])


def runtime(cid, implementation):
    """Engine record for an admitted witness capability (call inside the substrate context)."""
    I = implementation; fns = [compile_program(p) for p in I['programs']]
    w = {'id': cid, 'op': I['op'], 'ins': tuple(I['ins']), 'out': I['out'], 'form': I['form'], 'arg': I['arg'],
         'certified': True}  # only witnesses re-certified on the exhaustive domain are ever admitted (witnesses.validator)
    if I['form'] == 'decompose': w['programs'] = (fns[0], fns[1])
    else: w['program'] = fns[0]
    return w


FAST_TABLE = [True]   # False: the original build (json.loads of every key, no native table); native/harness/backward_equiv.py


def _plain(v):
    """True if json.loads(dump(v)) is v's exact copy: a list of non-bool ints, or of lists of non-bool ints."""
    return all(type(x) is int for x in v) or all(type(x) is list and all(type(y) is int for y in x) for x in v)


def build_table(e, world=None):
    """behaviour -> smallest program, plus number- and list-valued pools, from an Enumerator after a forward run."""
    r = world or next(iter(e.worlds)); tab = {}; nums = []; lists = []
    fast = getattr(e, 'backward_table', None) if getattr(e, '_m1', False) else None
    if fast is not None and FAST_TABLE[0]:
        got = fast(r)                 # native enumerators: the same table built from their cache (rei/native_enum.py)
        if got is not None: return got
    vc = getattr(e, '_vc', {}).get(r) if getattr(e, '_m1', False) else None
    if vc is not None: ents = [(ent[0], ent[1]) for ent in vc.values()]
    else:
        ents = []
        for lvl, items in sorted(e.levels.get(r, {}).items()):
            for q, _ in items:
                try: ents.append((q, [execute(q, x, {}) for x in e.worlds[r]['train']]))
                except ERR: continue
    first = {}                        # key -> values of its first entry
    for q, vals in ents:
        if any(v is pulsar.ERRV or (isinstance(v, dict) and v.get('__undefined__')) for v in vals): continue
        try: k = dump(vals)
        except Exception: continue
        if k not in tab: tab[k] = q; first[k] = vals
        elif size(q) < size(tab[k]): tab[k] = q
    for k, q in tab.items():
        v = first[k]
        if FAST_TABLE[0] and _plain(v): v = [list(x) if type(x) is list else x for x in v]   # == json.loads(k), a fresh copy
        else: v = json.loads(k)
        if all(is_num(x) for x in v): nums.append((v, q))
        elif all(isinstance(x, list) for x in v): lists.append((v, q))
    return tab, nums, lists


def rebuilds(op, argvecs, Y):
    try:
        for args, y in zip(zip(*argvecs), Y):
            v = cosmos.OPS[op][2](*args); cosmos.bounded(v)
            if dump(v) != dump(y): return False
        return True
    except ERR: return False


def ex(prog, z):
    try: return prog(z)
    except ERR: return None


class Backward:
    def __init__(self, tab, nums, lists, witnesses, ops=10 ** 12, deadline=None):
        self.tab, self.nums, self.lists = tab, nums, lists; self.ops_budget = ops; self.ops = 0
        self.deadline = deadline if deadline is not None else time.perf_counter() + 3600
        self.goals = 0; self.scans = 0; self.applications = 0; self.rejected = {}
        self.per_witness = {}  # id -> {'applied', 'accepted', 'rejected'}
        self.inv = {}; self.dec = {}; self.one = {}
        for w in witnesses:
            k = w['out']
            if w['form'] == 'inverse': self.inv.setdefault(k, []).append(w)
            elif w['form'] == 'decompose': self.dec.setdefault(k, []).append(w)
            else:
                other = w['ins'][1 - w['arg']]
                for pk in (('number', 'list') if other == '*' else (other,)): self.one.setdefault((k, pk), []).append(w)

    def tick(self, n=1):
        self.ops += n
        if self.ops > self.ops_budget or time.perf_counter() > self.deadline: raise Budget()

    def look(self, Y):
        self.tick()
        try: return self.tab.get(dump(Y))
        except Exception: return None

    def _stat(self, w, key):
        s = self.per_witness.setdefault(w['id'], {'applied': 0, 'accepted': 0, 'rejected': 0}); s[key] += 1

    def reject(self, w, why):
        self.rejected[why] = self.rejected.get(why, 0) + 1; self._stat(w, 'rejected')

    def kinds_ok(self, w, j, V):
        want = cosmos.OPS[w['op']][0][j]
        return want == '*' or kind(V) == want

    def run(self, Y, d=3):
        """(program, witness ids on its derivation path) or (None, []); and how the search ended."""
        try:
            r = self.solve(Y, d)
            return (r if r is not None else (None, [])), 'returned'
        except Budget: return (None, []), 'budget'

    def solve(self, Y, d):
        self.goals += 1; self.tick()
        hit = self.look(Y)
        if hit is not None: return hit, []
        if d == 0: return None
        gk = kind(Y)
        for k in ((gk, '*') if gk else ()):
            for w in self.inv.get(k, []):
                self.tick(); self.applications += 1; self._stat(w, 'applied'); Xv = [ex(w['program'], y) for y in Y]
                if any(x is None or isinstance(x, dict) for x in Xv): self.reject(w, 'apply-error'); continue
                if not self.kinds_ok(w, 0, Xv): self.reject(w, 'arg-kind'); continue
                if not rebuilds(w['op'], [Xv], Y): self.reject(w, 'no-rebuild'); continue
                self._stat(w, 'accepted'); s = self.solve(Xv, d - 1)
                if s is not None: return [w['op'], s[0]], [w['id']] + s[1]
            for w in self.dec.get(k, []):
                self.tick(2); self.applications += 2; self._stat(w, 'applied'); w0, w1 = w['programs']
                A = [ex(w0, y) for y in Y]; B = [ex(w1, y) for y in Y]
                if any(v is None or isinstance(v, dict) for v in A + B): self.reject(w, 'apply-error'); continue
                if not (self.kinds_ok(w, 0, A) and self.kinds_ok(w, 1, B)): self.reject(w, 'arg-kind'); continue
                if not rebuilds(w['op'], [A, B], Y): self.reject(w, 'no-rebuild'); continue
                self._stat(w, 'accepted'); a = self.solve(A, d - 1)
                if a is not None:
                    b = self.solve(B, d - 1)
                    if b is not None: return [w['op'], a[0], b[0]], [w['id']] + a[1] + b[1]
        for pk, pool in (('number', self.nums), ('list', self.lists)):
            ws = self._one_sided(gk, pk, Y)
            if not ws: continue
            self.scans += 1
            r = self._scan(pk, pool, ws, Y)
            if r is not None: return r
        return None

    def _scan(self, pk, pool, ws, Y):
        """Fused one-sided scan: every pool entry, every applicable witness (hook: Selective may index the pool)."""
        for A, qa in pool:
            for w in ws:
                r = self._try_entry(w, A, qa, Y)
                if r is not None: return r
        return None

    def _try_entry(self, w, A, qa, Y):
        self.tick(); self.applications += 1; j = w['arg']
        Bv = [ex(w['program'], [y, a]) for y, a in zip(Y, A)]
        if any(v is None or isinstance(v, dict) for v in Bv):  # per pool entry: counted globally only
            self.rejected['apply-error'] = self.rejected.get('apply-error', 0) + 1; return None
        qb = self.look(Bv)
        if qb is None: return None
        self._stat(w, 'applied')
        args = [Bv, A] if j == 0 else [A, Bv]
        if not (self.kinds_ok(w, 0, args[0]) and self.kinds_ok(w, 1, args[1])): self.reject(w, 'arg-kind'); return None
        if not rebuilds(w['op'], args, Y): self.reject(w, 'no-rebuild'); return None
        self._stat(w, 'accepted')
        return ([w['op'], qb, qa] if j == 0 else [w['op'], qa, qb]), [w['id']]

    def _one_sided(self, gk, pk, Y):
        """One-sided witnesses for goal Y scanning pool kind pk (hook: Selective filters per goal, without mutation)."""
        return [w for k in ((gk, '*') if gk else ()) for w in self.one.get((k, pk), [])]


class Selective(Backward):
    """SEL-1: selective activation of acquired witnesses (human-engineered, deterministic; 2026-12-02).

    The knowledge is never discarded; the selector decides when it deserves computational attention:
      passes      progressive=True (SEL1, pre-specified): widening over cumulative shares of ONE operation budget:
                    1. cheap witnesses (inverse, decompose: no pool scans) + one-sided witnesses whose prior utility
                       (solution-path rate from experience, `prior` {id: rate}) is >= `core_rate`
                    2. every witness, with the image guard
                    3. every witness, unguarded (fallback: same knowledge as Backward)
                  progressive=False (SEL1-G, labelled follow-up after the SEL-1 ablations): one guarded pass with the
                  full budget; the unguarded pass runs only if the guarded search is EXHAUSTED (not on budget), so
                  completeness is kept without spending budget on the unguarded space
      image guard HEURISTIC (audit 2026-12-02): an operator's one-sided witnesses are deferred on a goal that none
                  of the operator's CERTIFIED inverse/decompose witnesses rebuilds (with the same kernel kind checks as
                  ordinary reconstruction). A failed reconstruction does not prove the goal is outside the operator's
                  image (certification is bounded-domain), so exclusions are only deferrals: the unguarded pass keeps
                  them reachable. The filtered view is computed per goal and never mutates the shared indexes, so a
                  child goal always sees the full active set (fix of the recursive-state bug found in the audit).
      order       one-sided witnesses by prior utility, then by pool size (cheaper scans first); fused scans kept
      memo        complete failures (goal, depth) are memoized within a pass; reset whenever the active set changes,
                  so the cache never outlives the knowledge and budget it was computed under
    """
    def __init__(self, tab, nums, lists, witnesses, ops=10 ** 12, deadline=None, prior=None, core_rate=0.05,
                 shares=(0.125, 0.375), guard=True, memo=True, progressive=True, index=False):
        # index: False (fused candidate-first scan, as Backward) | True (witness-first, length-indexed retrieval)
        #        | 'order' (witness-first, full pool: ablation separating search order from indexing)
        self.all_w = list(witnesses); self.prior = dict(prior or {}); self.core_rate = core_rate
        self.shares = shares; self.use_guard = guard; self.use_memo = memo; self.progressive = progressive
        self.use_index = index; self._lidx = None; self.index_skipped = 0
        super().__init__(tab, nums, lists, [], ops=ops, deadline=deadline)
        self.total = ops; self.passes_run = 0; self.active_counts = []
        self.image = {}
        for w in self.all_w:
            if w['form'] in ('inverse', 'decompose') and w.get('certified'): self.image.setdefault(w['op'], []).append(w)

    def _configure(self, ws, guard):
        self.inv = {}; self.dec = {}; self.one = {}; self.guard_on = guard; self.failed = {}; self.img_memo = {}
        rank = lambda w: (-self.prior.get(w['id'], 0.0), len(self.nums) if w['ins'][1 - w['arg']] == 'number' else len(self.lists))
        for w in [w for w in ws if w['form'] != 'one-sided'] + sorted([w for w in ws if w['form'] == 'one-sided'], key=rank):
            k = w['out']
            if w['form'] == 'inverse': self.inv.setdefault(k, []).append(w)
            elif w['form'] == 'decompose': self.dec.setdefault(k, []).append(w)
            else:
                other = w['ins'][1 - w['arg']]
                for pk in (('number', 'list') if other == '*' else (other,)): self.one.setdefault((k, pk), []).append(w)
        self.active_counts.append(len(ws))

    def _passes(self):
        if not self.progressive:  # SEL1-G: one guarded pass on the full budget; unguarded only if it is EXHAUSTED
            return [(self.all_w, True), (self.all_w, False)] if self.use_guard else [(self.all_w, False)]
        cheap = [w for w in self.all_w if w['form'] != 'one-sided' or self.prior.get(w['id'], 0.0) >= self.core_rate]
        out = [(cheap, self.use_guard)]
        if self.use_guard: out.append((self.all_w, True))
        out.append((self.all_w, False))
        return out

    def in_image(self, op, Y):
        ws = self.image.get(op)
        if not ws: return True
        key = (op, dump(Y))
        if key in self.img_memo: return self.img_memo[key]
        ok = False
        for w in ws:
            self.tick()
            if w['form'] == 'inverse':
                Xv = [ex(w['program'], y) for y in Y]
                if (not any(x is None or isinstance(x, dict) for x in Xv) and self.kinds_ok(w, 0, Xv)
                        and rebuilds(op, [Xv], Y)): ok = True; break
            else:
                A = [ex(w['programs'][0], y) for y in Y]; B = [ex(w['programs'][1], y) for y in Y]
                if (not any(v is None or isinstance(v, dict) for v in A + B) and self.kinds_ok(w, 0, A) and self.kinds_ok(w, 1, B)
                        and rebuilds(op, [A, B], Y)): ok = True; break
        self.img_memo[key] = ok; return ok

    def run(self, Y, d=3):
        plan = self._passes(); cum = 0.0
        for i, (ws, guard) in enumerate(plan):
            last = i == len(plan) - 1
            if not last and self.progressive: cum += self.shares[min(i, len(self.shares) - 1)]
            self.ops_budget = self.total if (last or not self.progressive) else min(self.total, max(self.ops + 1, int(cum * self.total)))
            self._configure(ws, guard); self.passes_run += 1
            try:
                r = self.solve(Y, d)
                if r is not None: return r, 'returned'
            except Budget:
                if self.ops >= self.total or time.perf_counter() > self.deadline: return (None, []), 'budget'
        return (None, []), 'returned'

    def solve(self, Y, d):
        if self.use_memo:
            try: key = dump(Y)
            except Exception: key = None
            if key is not None and self.failed.get(key, -1) >= d: return None
            r = self._solve(Y, d)
            if r is None and key is not None: self.failed[key] = max(d, self.failed.get(key, -1))
            return r
        return self._solve(Y, d)

    def _solve(self, Y, d):
        return Backward.solve(self, Y, d)

    def _scan(self, pk, pool, ws, Y):
        """index=True (SHARE-0 / indexing, 2026-12-03): in guarded passes, a list-pool scan for a witness whose operator
        has a length relation visits only pool entries whose per-example lengths satisfy it (len(other) = len(y) + c),
        retrieved from a length-vector index instead of scanning the pool. Heuristic beyond the certification domain,
        so the unguarded fallback pass scans the full pool. Only singleton relations index; relations are cached per
        operator implementation and certification domain."""
        if not (self.use_index and self.guard_on and pk == 'list'): return Backward._scan(self, pk, pool, ws, Y)
        if self.use_index == 'order':
            for w in ws:
                for A, qa in pool:
                    r = self._try_entry(w, A, qa, Y)
                    if r is not None: return r
            return None
        if self._lidx is None:
            self._lidx = {}
            for A, qa in pool:
                try: self._lidx.setdefault(tuple(len(a) for a in A), []).append((A, qa))
                except TypeError: pass
        for w in ws:
            rel = length_relation(w['op'], w['ins'], w['out'], w['arg'])
            if rel is None or len(rel) != 1: cand = pool  # audit: only singleton relations index (a multi-offset relation
            # may need different offsets on different examples; general retrieval is not implemented)
            else:
                cand = []
                for c in sorted(rel): cand += self._lidx.get(tuple(len(y) + c for y in Y), [])
                self.index_skipped += len(pool) - len(cand)
            for A, qa in cand:
                r = self._try_entry(w, A, qa, Y)
                if r is not None: return r
        return None

    def _one_sided(self, gk, pk, Y):
        ws = Backward._one_sided(self, gk, pk, Y)
        if not self.guard_on: return ws
        return [w for w in ws if self.in_image(w['op'], Y)]  # goal-local view; shared indexes untouched
