"""CURRICULUM-2b (2026-12-22): learned procedures offered only when they matter, at a metered price (experiments/CURRICULUM-2b).

CURRICULUM-2's use stages (rei/taught.py `installed()`) ran before REI's plan and left every type-fitting procedure in ordinary
search; carrying 12 procedures lost 28 of 131 dev592 solves. Here:

  order      after deduce and bidir (and the single-shot stages before them) have failed, before REI-best's plan; once per
             solve (MH2's re-runs of single components never enter it)
  search     no learned procedure is ever in the operator tables ordinary search reads; they are live only inside this stage
             and while a found program runs. The plan after the stage gets the schedule it would have had without it: only
             the solve's allowance is shorter
  scan       every type-fitting procedure is called on the visible cases with the task's own arguments (digits 0-9 for one
             whole-number parameter the task does not supply); a result, or one unary operator on it, that is the target answers
  relevance  a procedure is relevant if its result says more about the target than the input does, on the visible cases:
             a list target is at least SIM alike to it and MARGIN more than to the input's lists; any other target is an
             item of the result in every case and not an item of the input in every case
  search of  for at most TOP = 2 relevant results: REI's own deduce, today's vocabulary, on the task result -> target
  its own    (the answer is its program applied to the call). Then rei/taught.py's typed composition of calls
  cap        everything above is charged to one lowered meter limit: CAP_IDLE reference seconds of work, CAP_RELEVANT when a
             procedure is relevant. Overshoot is one charge (one program execution)

After the check (2026-12-22) two faults were fixed: rows given to deduce raised, and the composition of calls did not get the
declared types (experiments/CURRICULUM-2b/RESULT.md). The check ran without these fixes.

A Rei without learned procedures never enters the stage and reads no clock for it."""
from __future__ import annotations

import contextlib
import itertools

from rei import engine as _engine  # noqa: F401
from rei import seqtypes as ST, taught  # noqa: E402
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from rei import native_run  # noqa: E402

CAP_IDLE, CAP_RELEVANT = 0.5, 1.0          # reference seconds of work (wall seconds without a work budget)
SIM, MARGIN, TOP = 0.5, 0.15, 2
SCAN_SHARE = 0.4                           # of CAP_IDLE: the scan leaves the rest to the composition of calls
RESIDUAL_SHARE = 0.6                       # of what is left when a procedure is relevant
ERR = taught.ERR
LAST = None                                # what the stage did in the latest solve (records only)
_ON = [False]


def _clock():
    from rei import solver
    return solver.time.perf_counter()


@contextlib.contextmanager
def live(rei, names=None):
    """The learned procedures (or just `names`) as operators for the block."""
    add = [n for n in (names if names is not None else getattr(rei, 'learned_procedures', None) or {}) if n not in cosmos.OPS]
    for n in add: cosmos.OPS[n] = taught._ENTRIES[n]
    try:
        yield
    finally:
        for n in add: cosmos.OPS.pop(n, None)


@contextlib.contextmanager
def _capped(seconds):
    """At most `seconds` of work inside: the active meter's limit is lowered. Yields a function that raises the cap."""
    from rei import work
    m = work.active(); lim0 = m.limit if m is not None else None
    if lim0 is None:
        yield lambda s: None; return
    u0 = m.units()

    def cap(s): m.limit = min(lim0, u0 + round(s * work.SCALE))
    cap(seconds)
    try:
        yield cap
    except work.WorkExhausted:
        if m.units() > lim0: raise                              # the solve's own allowance
    finally:
        m.limit = lim0


def _lists(x):
    """The input's own lists: itself, and the lists that are its items (a packed input)."""
    return [x] + [v for v in x if isinstance(v, list)] if isinstance(x, list) else []


def alike(v, y):
    from exnihilo import semantic_memory as SM
    return SM.similarity(v, y)


def relevance(vals, xs, ys):
    """0 when the results say no more about the targets than the inputs do, else a score (see the module text)."""
    if not all(isinstance(v, list) for v in vals): return 0.0
    if len({dump(y) for y in ys}) < 2 or len({dump(v) for v in vals}) < 2: return 0.0
    n = len(ys)
    if all(isinstance(y, list) for y in ys):
        s = sum(alike(v, y) for v, y in zip(vals, ys)) / n
        base = sum(max((alike(u, y) for u in _lists(x)), default=0.0) for x, y in zip(xs, ys)) / n
        return s if s >= SIM and s >= base + MARGIN else 0.0
    if all(any(dump(e) == dump(y) for e in v) for v, y in zip(vals, ys)) \
            and not all(any(dump(e) == dump(y) for u in _lists(x) for e in u) for x, y in zip(xs, ys)):
        return 1.0
    return 0.0


def _bindings(params, args):
    """Argument terms per parameter: the task's arguments of that type; digits for ONE whole-number parameter without any."""
    from rei import argcompose as AC
    slots = [[t for t, ty in args if AC._unifies(ty, p)] for p in params]
    empty = [i for i, s in enumerate(slots) if not s]
    if len(empty) > 1 or any(params[i] != ST.Int for i in empty): return []
    for i in empty: slots[i] = [[f'd_k{d}', list(taught.X)] for d in range(10)]
    return [list(c) for c in itertools.product(*slots) if not all(t[0].startswith('d_k') for t in c)]


def _fits(p, cases):
    try:
        return native_run.fits(cosmos.execute, p, cases)
    except ERR:
        return False


def _search(rei, task, tt, cap, rec):
    from rei import argcompose as AC, deduce as D
    t0 = _clock(); cases = sorted(task['cases'], key=lambda c: len(dump(c['input'])))
    xs = [c['input'] for c in cases]; ys = [c['output'] for c in cases]; goal = [dump(y) for y in ys]
    ti = tt[0]; args = AC.task_args(ti); whole = [t for t, _ in args] if isinstance(ti, ST.Tup) and ti.pack else None
    unary = [(op, ST.parse_type(need) if need else None) for op, (need, _) in taught.UNARY.items() if op in cosmos.OPS]
    found = []; queue = []
    for name, r in sorted(rei.learned_procedures.items()):
        t = ST.parse_type(r['types']['in']); params = list(t.items) if isinstance(t, ST.Tup) and t.pack else [t]
        for i, terms in enumerate(_bindings(params, args)): queue.append((i, name, terms, ST.parse_type(r['types']['out'])))
    for _, name, terms, out in sorted(queue, key=lambda q: (q[0], q[1])):      # every procedure's first binding first
        if _clock() - t0 > SCAN_SHARE * CAP_IDLE: rec['scan_cut'] = True; break
        arg = list(taught.X) if whole is not None and terms == whole else taught.pack_terms(terms)
        call = [name, arg]; AC._charge('generated'); rec['calls'] += 1
        try:
            vals = native_run.run_all(cosmos.execute, call, xs)
        except ERR:
            continue
        if [dump(v) for v in vals] == goal: return call, 'call'
        for op, need in unary:
            if not isinstance(vals[0], list) or need is not None and not AC._unifies(out, need): continue
            AC._charge('visits_logical', len(vals)); fn = cosmos.OPS[op][2]
            try:
                hit = all(dump(fn(v)) == g for v, g in zip(vals, goal))
            except ERR:
                continue
            if hit and _fits([op, call], cases): return [op, call], 'unary'
        s = relevance(vals, xs, ys)
        if s: found.append((-s, len(found), name, call, vals))
    best, seen = [], set()
    for f in sorted(found, key=lambda f: f[:2]):
        if f[2] not in seen: seen.add(f[2]); best.append(f)
    best = best[:TOP]; rec['relevant'] = [f[2] for f in best]
    total = CAP_RELEVANT if best else CAP_IDLE
    cap(total); left = lambda: total - (_clock() - t0)  # noqa: E731
    budget = RESIDUAL_SHARE * left()
    for k, (_, _, _, call, vals) in enumerate(best):
        with live_off(rei):                                      # the residual search is REI's own, without procedures
            try:                                                 # as the plan does: deduce raises on inputs that are lists of rows
                p = D.deduce({'cases': [{'input': v, 'output': y} for v, y in zip(vals, ys)]}, [], max(0.0, budget / (len(best) - k)))
            except ERR:
                p = None
        if p is not None:
            q = cosmos.substitute(p, call)
            if within(q) and _fits_lit(q, cases): return q, 'residual'
    if left() > 0:
        p = taught.compose(rei, dict(task, types=types_record(tt)), left())   # the declared types: the plan's task has none
        if p is not None: return p, 'compose'
    return None, None


@contextlib.contextmanager
def live_off(rei):
    hide = {n: cosmos.OPS.pop(n) for n in list(rei.learned_procedures) if n in cosmos.OPS}
    try:
        yield
    finally:
        cosmos.OPS.update(hide)


def types_record(tt):
    return {'scheme': ST.SCHEME, 'in': ST.fmt_type(tt[0]), 'out': ST.fmt_type(tt[1])}


def within(p):
    try:
        cosmos.size(p); return True
    except ERR:
        return False


def _fits_lit(p, cases):
    from rei import const1
    with const1.literals_installed(const1.literals_in(p)): return _fits(p, cases)


def stage(rei, task):
    """rei.solver's hook (PROCEDURES) between the plan's own stages and REI-best: a result dict or None."""
    global LAST
    from rei import work
    from rei.solver import ab_ctx
    rec = LAST = {'calls': 0, 'relevant': [], 'found': None, 'how': None}
    tt = _TYPES[0] or taught.task_types(task)
    m = work.active(); u0 = m.units() if m is not None else 0
    p = None
    if tt is not None:
        with _capped(CAP_IDLE) as cap, ab_ctx(), live(rei):
            p, rec['how'] = _search(rei, task, tt, cap, rec)
    if m is not None: rec['spent_s'] = round((m.units() - u0) / work.SCALE, 4)
    if p is None: return None
    rec['found'] = p

    def ok(cases):
        with ab_ctx(), live(rei): return _fits_lit(p, cases)
    # the profile's candidate comparison (MH2) cannot run a program that calls learned procedures: this answer is final
    return {'program': p, 'via': 'taught', 'ok': ok, 'portfolio_selected': True}


_TYPES = [None]


@contextlib.contextmanager
def installed():
    """The stage on. Replaces rei/taught.py's `installed()`; the two must not be nested."""
    from rei import solver
    if _ON[0]:
        yield; return
    if taught._ON[0]: raise RuntimeError('rei.relevant and rei.taught use stages are alternatives')
    inner = solver.Rei._solve_in_mode

    def _solve_in_mode(self, task, seconds):                     # declared types, which the plan's stages drop
        global LAST
        LAST = None; old = _TYPES[0]
        try:
            _TYPES[0] = ST.task_types(task)
        except (ValueError, ST.TypeErr):
            _TYPES[0] = None
        try:
            r = inner(self, task, seconds)
        finally:
            _TYPES[0] = old
        return {k: v for k, v in r.items() if k != 'portfolio_selected'}
    solver.Rei._solve_in_mode = _solve_in_mode; old = solver.PROCEDURES; solver.PROCEDURES = stage; _ON[0] = taught.HIDDEN[0] = True
    try:
        yield
    finally:
        solver.Rei._solve_in_mode = inner; solver.PROCEDURES = old; _ON[0] = taught.HIDDEN[0] = False
