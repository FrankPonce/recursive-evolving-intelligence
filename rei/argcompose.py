"""ARGCOMP-1: argument-preserving composition of learned multi-argument procedures (EDUCATED profile; off by default).

A procedure REI acquired with declared types (rei.lesson.register: rei.procedures {name: {program, types}}; e.g. the
CS-1 rolling-sum procedure, Pack[Seq[Int],Int] -> Seq[Int]) is a typed module. This stage decomposes a new task's target
as
        outer( P( a_0, ..., a_m ) )
where each procedure argument a_j is CARRIED from the task unchanged (the task argument of a compatible type, through
the generic selectors d_a<i><k>, or the whole input for a one-argument task, or a small constant for an Int parameter
the task does not supply), except that at most ONE sequence argument is TRANSFORMED element-wise first:
        a_j = h_map(F, task argument)        F from REI's element pools (number -> number bodies, the self-applications
                                             x + x and x * x that the pools' novelty rule drops, and the indicator
                                             d_ifn(B, 1, 0) of every number -> bool body B, e.g. d_cupper, d_even)
and `outer` is the identity or one unary operator applicable to P's output type (d_max, d_min, sum, length, d_head,
d_last). Types restrict everything before it runs (rei/seqtypes.py): the transformed sequence must have P's declared
element type (so a character can feed a numeric window sum only through an Int-valued body such as an indicator), F must
type-check at the task's element type (no arithmetic on Char), and the outer must accept P's output.
Examples: rolling_sums(map(square, xs), k); max(rolling_sums(map(isupper -> 1/0, s), k)); rolling_sums(xs, 3) for a
one-argument task.

Search order: no transform before transforms (pure carrying), smaller bodies first, identity outer first. Each candidate
core P(...) runs once per visible case through the kernel (charged as executions + node visits; one `generated` per
core); outers are applied to the cached core values with the operators' own functions (one visit each). The first
candidate that reproduces every visible case is returned. The stage takes SHARE of the solve before REI's plan, and
the plan still receives the ORIGINAL seconds (the work allowance caps the total; TYPED-SYNTH fix 1), so no stage of the
plan loses share when the stage finds nothing. With no registered procedure the stage does nothing at all.
"""
from __future__ import annotations

import contextlib

from rei import engine as _engine  # noqa: F401
from rei import seqtypes as ST  # noqa: E402
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump, IDENT  # noqa: E402
from rei import native_run  # noqa: E402

X = ['input']
SHARE = 0.1
OUTERS = ('d_max', 'd_min', 'sum', 'length', 'd_head', 'd_last')
CONSTS = range(1, 10)
POOL_CAP = 1500
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError,
       AttributeError)
STATS = {'tasks': 0, 'cores': 0, 'found': 0, 'found_transformed': 0, 'found_carried': 0}
LAST = None
_INSTALLED = [False]          # the stage is patched in at most once (lesson.educated() and an explicit installed() nest)


def _charge(k, n=1):
    from rei import work
    m = work.active()
    if m is not None and n: m.charge(k, n)


def _clock():
    from rei import solver
    return solver.time.perf_counter()


def _sel(i, t):
    k = {'number': 'n', 'list': 'l', 'bool': 'b'}.get(ST.kernel_kind(t))
    return None if k is None else ([f'd_a{i}{k}', X], f'd_a{i}{k}')


def task_args(ti):
    """[(term, type)] for the task's arguments: selectors for a pack, the input itself otherwise."""
    if isinstance(ti, ST.Tup) and ti.pack:
        out = []
        for i, t in enumerate(ti.items):
            s = _sel(i, t)
            if s is not None and s[1] in cosmos.OPS: out.append((s[0], t))
        return out
    return [(list(X), ti)]


def _unifies(a, b):
    try:
        ST.Subst().unify(a, b); return True
    except ST.TypeErr:
        return False


def transforms(elem):
    """Element-wise bodies F (from REI's pools) with their output element type, typed at `elem`: (F, out type)."""
    from exnihilo import search
    pools = search.make_pools_count(POOL_CAP)
    out, seen = [], set()
    bodies = [F for F, _ in pools.get(('number', 'number'), [])]
    # the pools' novelty rule (cosmos.redundant) drops every [op, q, q]; the self-applications of the binary number
    # operators are added back (x + x, x * x), so squares and doubles are available as element transforms
    bodies += [[op, X, X] for op in ('add', 'd_mul') if op in cosmos.OPS]
    bodies += [['d_ifn', B, ['d_k1', X], ['d_k0', X]] for B, _ in pools.get(('number', 'bool'), [])]
    for F in bodies:
        if dump(F) in seen or F == X: continue
        seen.add(dump(F))
        try:
            t = ST.infer(F, elem)
        except ST.TypeErr:
            continue
        out.append((F, t))
    return sorted(out, key=lambda z: (cosmos.size(z[0]), dump(z[0])))


def candidates(proc_name, ptypes, ti):
    """Cores [(term, transformed?)] for one procedure: carried arguments, then one transformed sequence argument."""
    pin = ST.parse_type(ptypes['in'])
    params = list(pin.items) if isinstance(pin, ST.Tup) else [pin]
    args = task_args(ti)

    def carriers(pt):
        c = [term for term, t in args if _unifies(t, pt)]
        if not c and pt == ST.Int:
            c = [['d_k%d' % n, X] for n in CONSTS]
        return c

    def pack(terms):
        if len(terms) == 1: return terms[0]
        if len(terms) == 2:
            if isinstance(ti, ST.Tup) and ti.pack and len(ti.items) == 2 and terms == [_sel(0, ti.items[0])[0], _sel(1, ti.items[1])[0]]:
                return list(X)                                     # the task's own pack, carried whole
            return ['pair', terms[0], terms[1]]
        if isinstance(ti, ST.Tup) and ti.pack and terms == [t for t, _ in args]: return list(X)
        from rei import taught                                     # three or more arguments (CURRICULUM-2): pairs joined
        return taught.pack_terms(terms)
    out = []
    import itertools
    carried = [carriers(pt) for pt in params]
    for combo in itertools.product(*carried):
        p = pack(list(combo))
        if p is not None: out.append(([proc_name, p], False))
    for j, pt in enumerate(params):                                # one transformed sequence argument
        if not isinstance(pt, ST.Seq): continue
        others = [carriers(q) if i != j else [None] for i, q in enumerate(params)]
        for term, t in args:
            if not isinstance(t, ST.Seq): continue
            for F, ft in transforms(t.elem):
                if not _unifies(ft, pt.elem): continue
                arg = ['h_map', F, term]
                for combo in itertools.product(*others):
                    terms = [arg if i == j else c for i, c in enumerate(combo)]
                    p = pack(terms)
                    if p is not None: out.append(([proc_name, p], True))
    return out


def stage(rei, task, seconds):
    from rei.solver import ab_ctx
    with ab_ctx():
        return _stage(rei, task, seconds)


def _stage(rei, task, seconds):
    global LAST
    procs = getattr(rei, 'procedures', None) or {}
    LAST = {'cores': 0, 'found': None}
    if not procs or not task.get('types'): return None
    deadline = _clock() + seconds
    STATS['tasks'] += 1
    ti, to = ST.task_types(task)
    cases = task['cases']
    ys = [c['output'] for c in cases]
    for name, rec in sorted(procs.items()):
        if name not in cosmos.OPS: continue
        pout = ST.parse_type(rec['types']['out'])
        outers = [None] + [o for o in OUTERS if o in cosmos.OPS]
        for core, transformed in candidates(name, rec['types'], ti):
            if _clock() > deadline: return None
            _charge('generated'); STATS['cores'] += 1; LAST['cores'] += 1
            try:
                vals = native_run.run_all(cosmos.execute, core, [c['input'] for c in cases])
            except ERR:
                continue
            for o in outers:
                if o is None:
                    ok = all(dump(v) == dump(y) for v, y in zip(vals, ys))
                else:
                    if not _unifies(pout, ST.Seq(ST.fresh())): continue
                    fn = cosmos.OPS[o][2]; ok = True
                    for v, y in zip(vals, ys):
                        _charge('visits_logical')
                        try:
                            if dump(fn(v)) != dump(y): ok = False; break
                        except ERR:
                            ok = False; break
                if not ok: continue
                prog = core if o is None else [o, core]
                try:
                    if not native_run.fits(cosmos.execute, prog, cases): continue
                except ERR:
                    continue
                STATS['found'] += 1; STATS['found_transformed' if transformed else 'found_carried'] += 1
                LAST.update(found=dump(prog), transformed=transformed, procedure=name)
                return prog
    return None


@contextlib.contextmanager
def installed(S=True, share=None):
    """Switch the stage on. rei.lesson.educated() enters it by default (opt-out there); REI's defaults never do.
    Re-entrant: a nested call while the stage is on is a no-op, so the stage never runs twice per plan."""
    global SHARE
    from rei import solver
    if S and _INSTALLED[0]:
        yield; return
    old = SHARE
    if share is not None: SHARE = share
    saved = []
    if S:
        real_solve = solver.Rei._solve

        def _solve(self, task, seconds, offer=None):
            self._load_memory()
            p = stage(self, task, SHARE * seconds) if getattr(self, 'procedures', None) else None
            if p is not None:
                def ok(cases, p=p):
                    from rei.solver import ab_ctx
                    with ab_ctx():
                        try:
                            return all(dump(cosmos.execute(p, c['input'], {})) == dump(c['output']) for c in cases)
                        except ERR:
                            return False
                return {'program': p, 'via': 'argcompose', 'ok': ok}
            return real_solve(self, task, seconds, offer)       # the plan keeps its full shares (allowance caps total)
        saved.append((solver.Rei, '_solve', real_solve)); solver.Rei._solve = _solve; _INSTALLED[0] = True
    try:
        yield
    finally:
        if S: _INSTALLED[0] = False
        for obj, attr, val in reversed(saved): setattr(obj, attr, val)
        SHARE = old
