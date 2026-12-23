"""CURRICULUM-2 (2026-12-22): the vocabulary, the store and the use of procedures learned from lessons.

Two general language additions, needed because a higher-order body sees only its own element and no loop keeps a state of
several parts:

    e_each(f, ctx, xs)     map / filter with context: f([ctx, x, i]) is a list of items to emit for item x at place i;
                           the lists are joined in order. One item each is a map, one or none is a filter.
    e_loop(f, start, ctx)  bounded loop over a small state: start = [n, s]; f([s, ctx, i]) = [go, s'] for i = 0 .. n-1;
                           stops when go is false (s is kept), else s becomes s'. The value is the final state.

Types (rei/seqtypes.py): e_each: (Tup[c,a,Int] -> Seq[b]), c, Seq[a] -> Seq[b];
e_loop: (Tup[s,c,Int] -> Tup[Bool,s]), Tup[Int,s], c -> s. Bodies read their parts with the generic typed selectors
d_a<i><k>. Both are bounded by the kernel: every body run is charged as node visits and shares the execution's fuel.

PRIVATE VOCABULARY. Neither operator, nor the selectors and row access the bodies use, is ever placed in the tables that
search reads. A learned procedure is installed as ONE operator (its name, list -> its output kind); while it runs, the
kernel's operator tables are swapped for this module's own table and restored after. So ordinary search sees exactly
today's vocabulary, keeps its native backends, and a process without learned procedures is unchanged. A procedure also
means the same whatever language profile the caller is in (REI's own stages or REI-best's strict one).

    taught.store(rei, record)      keep a procedure ({'program', 'helpers', 'kind', 'types', ...}); returns its name
    taught.installed()             the use stage: rei/argcompose.py's composition, then `compose` below
"""
from __future__ import annotations

import contextlib
import hashlib
import itertools
import os

from rei import engine as _engine  # noqa: F401
from rei import lang_str, seqops, seqtypes as ST  # noqa: E402
from exnihilo import cosmos, folds, numeric, positional, strict, substrates, typed  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402

X = ['input']
MAX_ARGS = 4
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError, AttributeError)


# ---- the two operators ---------------------------------------------------------------------------------------------
def _each(f, ctx, xs):
    out = []
    for i, x in enumerate(xs):
        r = f([ctx, x, i])
        if not isinstance(r, list): raise ValueError('each: the body gives a list of items')
        out += r
        if len(out) > cosmos.MAX_ITEMS: raise ValueError('collection bound')
    return out


def _loop(f, start, ctx):
    if len(start) != 2 or type(start[0]) is not int or not isinstance(start[1], list): raise ValueError('loop: start is [turns, state]')
    n, s = start
    for i in range(n):
        r = f([s, ctx, i])
        if not isinstance(r, list) or len(r) != 2 or type(r[0]) is not bool or not isinstance(r[1], list):
            raise ValueError('loop: the body gives [go, state]')
        if not r[0]: break
        s = r[1]
    return s


SPECS = {'e_each': ('list', 'list', ('*', 'list'), 'list', _each), 'e_loop': ('list', 'list', ('list', '*'), 'list', _loop)}


# ---- private tables ------------------------------------------------------------------------------------------------
_TABLES = None
HIDDEN = [False]              # rei/relevant.py is in use: procedures never enter the operator table ordinary search reads
# VISIBLE-1 (experiments/SMALLER-LESSONS/VISIBLE-1.md; development switch, OFF by default): while HIDDEN, these procedure
# names (and only these) still enter the table ordinary search reads. Empty = today's behaviour. Set only through visible().
VISIBLE = [frozenset()]
# H (experiments/LESSONS-3/RESULT.md, 2026-12-23; ON by default): while HIDDEN, every learned procedure that a library
# entry calls, directly or through other pieces, still enters the table, so a kept list piece that calls a procedure keeps
# running (without it, the piece failed one step after it was kept: sm0's finding). Identical to the old behaviour
# whenever no library entry calls a procedure. Off (to replay recorded experiments exactly): REI_TAUGHT_HELPERS=0 before
# import, or helpers_visible(False).
HELPERS = [os.environ.get('REI_TAUGHT_HELPERS', '') != '0']
# capture_ops (2026-12-23, ON by default): operators a stored body calls that exist only during a solve join the tables.
# Off (exact replays of runs before it): REI_TAUGHT_CAPTURE=0.
CAPTURE = [os.environ.get('REI_TAUGHT_CAPTURE', '') != '0']
_ENTRIES = {}                 # name -> operator spec of every procedure stored in this process (content-addressed)


def tables():
    """(OPS, HIGHER) for procedure bodies: REI's full language, unwrapped, plus the selectors, row access and SPECS."""
    global _TABLES
    if _TABLES is None:
        from rei import solver
        base = {n: s for n, s in cosmos.OPS.items() if not n.startswith(('d_', 'p_', 'c_'))}
        if strict._ACTIVE:                       # the live table is wrapped: the originals are in the wrappers
            base = {n: (s[0], s[1], _raw(s[2])) for n, s in base.items()}
        ops = {**base, **positional.OPS, **solver.EXTRAS, **substrates.A3, **numeric.OPS, **seqops.GENERIC}
        for i in range(MAX_ARGS):
            for k in 'nlb': ops[lang_str.sel_name(i, k)] = lang_str.selector_spec(lang_str.sel_name(i, k))
        higher = {**positional.HIGHER, **substrates.HIGHER_OPS, **folds.SPECS, **numeric.HIGHER, **typed.SPECS, **SPECS}
        _TABLES = (ops, higher)
        _TABLES[0].update(_ENTRIES)
    return _TABLES


def _raw(f):
    cells = dict(zip(f.__code__.co_freevars, (c.cell_contents for c in f.__closure__ or ())))
    return cells.get('fn', f)


@contextlib.contextmanager
def vocabulary():
    """Run kernel calls with this module's tables (re-entrant). Search never runs inside it."""
    ops, higher = tables()
    saved = cosmos.OPS, cosmos.HIGHER
    cosmos.OPS, cosmos.HIGHER = ops, higher
    try:
        yield
    finally:
        cosmos.OPS, cosmos.HIGHER = saved


def run(program, x, helpers=None):
    """One execution of a procedure body; helpers {name: {'program', 'kind'}} share its fuel."""
    lib = {n: {'program': h['program'], 'input_kind': h.get('in', 'list'), 'output_kind': h['kind']} for n, h in (helpers or {}).items()}
    with vocabulary():
        return cosmos.execute(program, x, lib)


# ---- the store -----------------------------------------------------------------------------------------------------
def _rename(p, names):
    return [names.get(p[0], p[0])] + [_rename(c, names) for c in p[1:]]


def store(rei, rec):
    """Keep a procedure in rei.learned_procedures and register its types for composition. rec: program, helpers, kind, types and any
    provenance. The name is content-addressed, so the same procedure always has the same name."""
    helpers = rec.get('helpers') or {}
    name = 'd_t' + hashlib.sha256(dump([rec['program'], {n: h['program'] for n, h in helpers.items()}]).encode()).hexdigest()[:8]
    names = {n: f'{name}_{n}' for n in helpers}
    out = dict(rec, program=_rename(rec['program'], names),
               helpers={names[n]: dict(h, program=_rename(h['program'], names)) for n, h in helpers.items()})
    if getattr(rei, 'learned_procedures', None) is None: rei.learned_procedures = {}
    if getattr(rei, 'procedures', None) is None: rei.procedures = {}
    rei.learned_procedures[name] = out
    rei.procedures[name] = {'program': out['program'], 'types': dict(rec['types'])}
    captured = capture_ops([out['program']] + [h['program'] for h in out['helpers'].values()]) if CAPTURE[0] else []
    if captured: out['ops_captured'] = captured
    _enter(name, out)
    return name


def capture_ops(programs):
    """Operators a stored body calls that this module's tables lack but the live table holds (installed only during a
    solve, for example a specialist's or a stage's own operators): their live specs join the tables, so the procedure runs
    the same outside that solve (LESSONS-3: a step that passed the gate could not be stored, "passed, not stored").
    Returns the captured names. Process-level, like the tables themselves."""
    from rei import textbook
    ops, higher = tables(); got = []

    def walk(q):
        if not isinstance(q, list) or not q or not isinstance(q[0], str): return
        n = q[0]
        if n not in ops and n not in higher and n not in _ENTRIES and n != 'input':
            if n in cosmos.HIGHER: higher[n] = cosmos.HIGHER[n]; got.append(n)
            elif textbook.known(n) is not None: ops[n] = textbook.known(n); got.append(n)      # a textbook function (rei/textbook.py)
            elif n in cosmos.OPS and not n.startswith(('d_l', 'd_t')):
                s = cosmos.OPS[n]
                ops[n] = (s[0], s[1], _raw(s[2])) if strict._ACTIVE else s; got.append(n)
        for c in q[1:]: walk(c)
    for p in programs: walk(p)
    return sorted(set(got))


def store_types(cases):
    """(input type, output type) for storing a procedure learned from these cases: seqtypes.infer_types, and where it
    finds no single type for the input (positions whose types differ between cases), a type variable, so the procedure
    can still be kept (LESSONS-3: an exact element step on rows failed to store with TypeErr). The output falls back the
    same way. Returns (ti, to, fallback flag)."""
    try:
        ti, to = ST.infer_types(cases); return ti, to, False
    except (ValueError, ST.TypeErr):
        pass
    try:
        to = ST._common([c['output'] for c in cases])
    except (ValueError, ST.TypeErr):
        to = ST.Var(1)
    return ST.Var(0), to, True


def dump_state(rei):
    """rei's learned procedures as JSON-ready records; load_state(rei, records) puts them into another Rei."""
    return dict(getattr(rei, 'learned_procedures', None) or {})


def solve_only_spec(name):
    """('higher' | 'ops', spec) for an operator that exists only while a solve runs (a stage's or specialist's own), or
    None: rei/scanz.py SPECS, rei/sm_plan.py HIGHER, rei/seqops.py ALL, lang_str's string literals and selectors. The
    registry behind restore_ops (a saved store in a new process) and Rei._named (a library entry calling such an
    operator). Found by sm0 (COMPOUND-1, OtherProcessTest)."""
    from rei import scanz, seqops, sm_plan, textbook
    if name in scanz.SPECS: return 'higher', scanz.SPECS[name]
    if name in sm_plan.HIGHER: return 'higher', sm_plan.HIGHER[name]
    spec = seqops.ALL.get(name) or lang_str.literal_spec(name) or (lang_str.selector_spec(name) if lang_str.SEL_RE.match(name) else None) \
        or textbook.known(name) or {lang_str.FLAG_OP: lang_str.FLAG_SPEC, lang_str.QUOT_OP: lang_str.QUOT_SPEC}.get(name)          # TYPES-1
    return ('ops', spec) if spec is not None else None


def restore_ops(records):
    """capture_ops copies a solve-only operator into THIS process's tables and the record saves only its name
    (ops_captured). A store loaded in another process looks those names up again. An unknown name raises LookupError:
    the load fails visibly instead of a procedure failing later with 'unknown operator'."""
    ops, higher = tables()
    for n in sorted({n for r in records.values() for n in r.get('ops_captured', ())}):
        if n in ops or n in higher: continue
        found = solve_only_spec(n)
        if found is None: raise LookupError(f'operator of a saved procedure: {n}')
        (higher if found[0] == 'higher' else ops)[n] = found[1]


def load_state(rei, records):
    if getattr(rei, 'learned_procedures', None) is None: rei.learned_procedures = {}
    if getattr(rei, 'procedures', None) is None: rei.procedures = {}
    restore_ops(records)
    for name, rec in records.items():
        rei.learned_procedures[name] = rec; rei.procedures[name] = {'program': rec['program'], 'types': dict(rec['types'])}
        _enter(name, rec)


def _enter(name, rec):
    if name in _ENTRIES: return
    p, h = rec['program'], rec['helpers']
    _ENTRIES[name] = ((ST.kernel_kind(ST.parse_type(rec['types']['in'])),), rec['kind'], lambda x: run(p, x, h))
    tables()[0][name] = _ENTRIES[name]


def install(rei):
    """Names of rei's procedures added to the live operator table (rei.solver.Rei._named calls this and removes them)."""
    added = []
    if not getattr(rei, 'learned_procedures', None): return added
    allowed = None
    if HIDDEN[0]:
        allowed = set(VISIBLE[0]) | (visible_helpers(rei) if HELPERS[0] else set())   # VISIBLE-1's names, H's helpers
        if not allowed: return added
    for n in rei.learned_procedures:
        if allowed is not None and n not in allowed: continue
        if n not in cosmos.OPS: cosmos.OPS[n] = _ENTRIES[n]; added.append(n)
    return added


@contextlib.contextmanager
def helpers_visible(on):
    """Set H for the block (True: helpers of library entries stay visible while hidden; False: the old behaviour)."""
    old = HELPERS[0]; HELPERS[0] = bool(on)
    try:
        yield
    finally:
        HELPERS[0] = old


def helpers_closure(rei, names):
    """`names` plus every kept piece (library entry or learned procedure) their programs call, directly or through other
    pieces. A piece whose helper is hidden does not run."""
    from rei.solver import lib_name

    def ops(p):
        if not isinstance(p, list) or not p or not isinstance(p[0], str):
            return set()
        return {p[0]}.union(*(ops(c) for c in p[1:]))
    lib = {lib_name(e): e for e in (getattr(rei, 'library', None) or [])}
    pr = getattr(rei, 'learned_procedures', None) or {}
    known = set(lib) | set(pr); out, todo = set(), list(names)
    while todo:
        n = todo.pop()
        if n in out:
            continue
        out.add(n)
        body = lib[n] if n in lib else pr[n]['program'] if n in pr else None
        if body is not None:
            todo += list(ops(body) & known)
            if n in pr:                                    # a procedure's stored helpers travel with it
                todo += list(set(pr[n].get('helpers') or {}) & known)
    return out


def visible_helpers(rei):
    """The learned procedures every visible library entry needs (H): the procedures in helpers_closure(all entries)."""
    from rei.solver import lib_name
    pr = set(getattr(rei, 'learned_procedures', None) or {})
    return helpers_closure(rei, [lib_name(e) for e in (getattr(rei, 'library', None) or [])]) & pr


@contextlib.contextmanager
def visible(names):
    """VISIBLE-1 (off by default): for the block, offer these learned procedures to ordinary search even while
    rei/relevant.py hides the store (for example only the pieces of the step being solved). Restored on exit, also after
    an exception. Not re-entrant across different sets: an inner block replaces the outer set for its duration."""
    old = VISIBLE[0]; VISIBLE[0] = frozenset(names)
    try:
        yield
    finally:
        VISIBLE[0] = old


# ---- use: typed composition of stored procedures ---------------------------------------------------------------------
SHARE = 0.2                   # of the solve, before the plan; argcompose's stage (transformed arguments) gets the second
ARGCOMPOSE_SHARE = 0.05
COST = 9
UNARY = {'d_max': ('Seq[Int]', 'Int'), 'd_min': ('Seq[Int]', 'Int'), 'sum': ('Seq[Int]', 'Int'), 'length': (None, 'Int'),
         'd_head': ('Seq[Int]', 'Int'), 'd_last': ('Seq[Int]', 'Int'), 'reverse': (None, None), 'd_nsort': ('Seq[Int]', 'Seq[Int]'),
         'd_tail': (None, None), 'd_init': (None, None)}
STATS = {'tasks': 0, 'cores': 0, 'found': 0}


def pack_terms(terms):
    """The term building a procedure's packed input from its argument terms (one: itself; two: a pair; more: pairs
    joined, which the kernel keeps as one flat list)."""
    if len(terms) == 1: return terms[0]
    if len(terms) == 2: return ['pair', *terms]
    rest = terms[2:]
    tail = pack_terms(rest) if len(rest) > 1 else ['d_tail', ['pair', rest[0], rest[0]]]
    return ['concat', ['pair', terms[0], terms[1]], tail]


def task_types(task):
    """The task's declared types, else the types its visible cases show, else None."""
    try:
        return ST.task_types(task) or ST.infer_types(task['cases'])
    except (ValueError, ST.TypeErr):
        return None


@contextlib.contextmanager
def offered(rei, task):
    """For the plan's searches, keep only learned procedures whose input type fits the task's input or one of its
    arguments; the others leave the operator table for the block."""
    from rei import argcompose as AC
    tt = task_types(task); hide = {}
    if tt is not None:
        ti = tt[0]; have = [ti] + (list(ti.items) if isinstance(ti, ST.Tup) and ti.pack else [])
        for n, r in (getattr(rei, 'learned_procedures', None) or {}).items():
            t = ST.parse_type(r['types']['in']); multi = isinstance(t, ST.Tup) and t.pack
            if n in cosmos.OPS and not any(AC._unifies(h, t) for h in have if not multi or isinstance(h, ST.Tup) and h.pack):
                hide[n] = cosmos.OPS.pop(n)
    try:
        yield
    finally:
        cosmos.OPS.update(hide)


class _Result:
    """A candidate and its value per case: the first case at once, the rest only when something is built on it."""
    __slots__ = ('term', 'type', 'uses', 'call', 'vals', 'dead')

    def __init__(self, term, t, uses, call, first):
        self.term, self.type, self.uses, self.call, self.vals, self.dead = term, t, uses, call, [first], False


def compose(rei, task, seconds):
    """Forward search over calls of stored procedures only, by total cost: arguments are the task's arguments, digits, and
    earlier results, matched by declared type; between calls one of a few unary list operators. A result is computed on the
    smallest case first and on the others when it matches there or is used as an argument; results are kept by value, so an
    inner call runs once per case. Returns the first program that reproduces the visible cases through the kernel."""
    from rei import argcompose as AC, solver
    procs = {}
    for n, r in sorted((getattr(rei, 'procedures', None) or {}).items()):
        if n not in cosmos.OPS: continue
        t = ST.parse_type(r['types']['in'])
        procs[n] = (list(t.items) if isinstance(t, ST.Tup) and t.pack else [t], ST.parse_type(r['types']['out']))
    tt = task_types(task)
    if not procs or tt is None: return None
    STATS['tasks'] += 1
    deadline = solver.time.perf_counter() + seconds
    ti, _ = tt; cases = sorted(task['cases'], key=lambda c: len(dump(c['input'])))
    xs = [c['input'] for c in cases]; goal = [dump(c['output']) for c in cases]; n = len(xs)
    args = AC.task_args(ti); whole = [a for a, _ in args] if isinstance(ti, ST.Tup) and ti.pack else None
    seen, pool = set(), {}                       # pool: cost -> [_Result]

    def full(e):
        """All values of e, or None if it fails on a case or repeats an earlier result."""
        if e.dead: return None
        if len(e.vals) == n: return e.vals
        try:
            for i in range(1, n): e.vals.append(e.call(i))
        except ERR:
            e.dead = True; return None
        k = (ST.fmt_type(e.type), tuple(dump(v) for v in e.vals))
        if k in seen: e.dead = True; return None
        seen.add(k); return e.vals

    def offer(term, t, cost, call, uses):
        AC._charge('generated')
        try:
            e = _Result(term, t, uses, call, call(0))
        except ERR:
            return None
        if uses and dump(e.vals[0]) == goal[0]:
            try:
                if all(dump(call(i)) == goal[i] for i in range(1, n)) and [dump(cosmos.execute(term, x, {})) for x in xs] == goal:
                    STATS['found'] += 1; return term
            except ERR:
                pass
        pool.setdefault(cost, []).append(e)
        return None

    def late(): return solver.time.perf_counter() > deadline
    for term, t in args: offer(term, t, 1, lambda i, term=term: cosmos.execute(term, xs[i], {}), False)
    for d in range(10): offer([f'd_k{d}', X], ST.Int, 2 if d < 4 else 3, lambda i, d=d: d, False)
    unary = [(op, need and ST.parse_type(need), out and ST.parse_type(out)) for op, (need, out) in UNARY.items() if op in cosmos.OPS]
    for cost in range(2, COST + 1):
        for op, need, out in unary:
            fn = cosmos.OPS[op][2]
            for e in list(pool.get(cost - 1, ())):
                t = e.type
                if not isinstance(t, (ST.Seq, ST.Tup)) or isinstance(t, ST.Tup) and op not in ('d_head', 'd_last'): continue
                if need is not None and not AC._unifies(t, need): continue
                if late(): return None
                if full(e) is None: continue
                AC._charge('visits_logical', n)
                p = offer([op, e.term], out or t, cost, lambda i, fn=fn, v=e.vals: fn(v[i]), e.uses)
                if p is not None: return p
        for name, (params, out) in procs.items():
            fn = cosmos.OPS[name][2]; m = len(params)
            for split in itertools.product(range(1, cost), repeat=m):
                if sum(split) != cost - 1: continue
                slots = [[e for e in pool.get(c, ()) if not e.dead and AC._unifies(e.type, pt)] for c, pt in zip(split, params)]
                for combo in itertools.product(*slots):
                    if all(e.term[0].startswith('d_k') for e in combo): continue
                    if late(): return None
                    if any(full(e) is None for e in combo): continue
                    terms = [e.term for e in combo]; STATS['cores'] += 1; cols = [e.vals for e in combo]
                    arg = list(X) if whole is not None and terms == whole else pack_terms(terms)
                    call = (lambda i, fn=fn, cols=cols: fn([c[i] for c in cols])) if m > 1 else (lambda i, fn=fn, c=cols[0]: fn(c[i]))
                    p = offer([name, arg], out, cost, call, True)
                    if p is not None: return p
    return None


_ON = [False]


@contextlib.contextmanager
def installed():
    """The taught profile's use stages, before REI's plan, which keeps its full seconds (the allowance caps the total):
    rei/argcompose.py, then `compose`. Inert for a Rei without stored procedures."""
    from rei import argcompose, solver
    if _ON[0]:
        yield; return
    with argcompose.installed(share=ARGCOMPOSE_SHARE):
        inner = solver.Rei._solve            # argcompose's stage, then the plan

        def _solve(self, task, seconds, offer=None):
            if getattr(self, 'learned_procedures', None):
                from rei.solver import ab_ctx
                with ab_ctx(): p = compose(self, task, SHARE * seconds)
                if p is not None:
                    def ok(cases, p=p):
                        with ab_ctx():
                            try:
                                return all(dump(cosmos.execute(p, c['input'], {})) == dump(c['output']) for c in cases)
                            except ERR:
                                return False
                    return {'program': p, 'via': 'taught', 'ok': ok}
                with offered(self, task): return inner(self, task, seconds, offer)
            return inner(self, task, seconds, offer)
        solver.Rei._solve = _solve; _ON[0] = True
        try:
            yield
        finally:
            solver.Rei._solve = inner; _ON[0] = False
