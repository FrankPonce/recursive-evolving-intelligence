"""ONE+MEMORY (experiments/ONE-MEM/PLAN.md): LL's procedural memory, the smallest part, inside ONE REI's loop. Switch:
rei.onerei.MEMORY (default False; REI_ONE_MEMORY=1). With it off nothing here runs and ONE REI is unchanged.

  store      every visible fit the Learner keeps (learn phase), WHOLE, with the bodies of the library entries it calls
             (transitively) and of any memory it called: a dependency-complete procedure, as CTX's store. Only what she
             sees: the program and the task's visible cases. A stored fit may be wrong on hidden cases; she cannot know.
  recall     every stored memory runs on the task's visible inputs, charged INSIDE the task's allowance and capped at
             RECALL_CAP of it (stopping where the cap is crossed). Exact fit on every visible case: returned as the answer
             (via 'recall'). Otherwise ranked by output resemblance (CTX: mean semantic similarity to the outputs).
  activation at most R memories, each ONE searchable list -> list operator (its dependencies private), and only if it
             runs on every visible input, its output kind equals the task's on every case, its outputs are not all equal,
             and no higher-ranked memory has identical outputs. Active only inside the stages deduce, bidir,
             decompose-v1 and conceptgraph-v1 (and in every check of a program those stages return); macfac-v1, the
             forward step, CONST-1's / COMPOSE's own stages, induction and the specialists never see them. With an
             empty store the solve is exactly ONE REI's; otherwise the search gets the allowance minus recall's work.
Per solve the record holds: recall work, cap hit, store size, exact recall (and whether it matched the same visible
task), activated count, and the work of each stage (deduce, bidir, decompose-v1, conceptgraph-v1, macfac-v1).
"""
from __future__ import annotations

import contextlib
import hashlib

R = 4
RECALL_CAP = 0.1                       # share of the task's allowance recall may use (1 of 10 reference seconds)
STAGES_ON = ('deduce', 'bidir', 'decompose-v1', 'conceptgraph-v1')
STAGES_MEASURED = STAGES_ON + ('macfac-v1',)
GUARD = 2.0                            # an activated memory runs only if the allowance left is >= GUARD x its estimated cost
_COST = {}                             # this solve's recall cost of each memory per input element (units), set by recall()


def _dump(v):
    from exnihilo.cosmos import dump
    return dump(v)


def signature(cases):
    """the visible task, for reporting whether an exact recall met the same task again (never used to choose)"""
    return hashlib.sha256(repr([(c['input'], c['output']) for c in cases]).encode()).hexdigest()[:16]


def op_name(m):
    return 'd_m' + m['id'][:10]


def _kind(v):
    return 'bool' if type(v) is bool else 'int' if type(v) is int else 'list' if isinstance(v, list) else 'other'


def deps_for(rei, program, memories):
    """bodies of every library entry the program calls, transitively, and of any memory operator it called"""
    from rei.solver import calls
    names = rei.names(); out, todo = {}, list(calls(program))
    mem = {op_name(m): m for m in memories}
    while todo:
        n = todo.pop()
        if n in out:
            continue
        if n in mem:
            out[n] = mem[n]['program']; out.update(mem[n]['deps']); continue
        if n in names:
            out[n] = names[n]; todo += [k for k in calls(names[n]) if k not in out]
    return out


def run(m, x):
    from exnihilo.cosmos import execute
    from rei import textbook
    lib = {n: {'program': b, 'input_kind': 'list', 'output_kind': 'list'} for n, b in m['deps'].items()}
    with textbook.for_memory(m['id'], m): return execute(m['program'], x, lib)      # textbook functions it calls: present for this run


def run_guarded(m, x):
    """an activated memory as an operator: under a work budget it does not START when the allowance left is below GUARD
    times its recall cost per input on this task (a whole stored program is charged as one event when it returns, so a
    call that crosses the allowance could otherwise overshoot by its full cost: ONE-MEM om1, 5 solves 0.086-0.139 s
    over). The estimate is its recall cost per input element times the length of this input (inside the search a memory
    may run on a larger intermediate list than the visible inputs). Refusing is an ordinary evaluation failure. Outside a
    work budget (checks of a result) it always runs."""
    from rei import work as W
    meter = W.active()
    need = GUARD * _COST.get(m['id'], 0.0) * max(1, len(x) if isinstance(x, list) else 1)
    if meter is not None and meter.limit is not None and meter.limit - meter.units() < need:
        raise ValueError('memory operator: allowance nearly spent')
    return run(m, x)


def store(learner, task, program):
    """keep one visible fit as a dependency-complete memory (no hidden information)"""
    mems = learner.memories
    pid = hashlib.sha256(_dump(program).encode()).hexdigest()[:16]
    if any(m['id'] == pid for m in mems):
        return None
    m = {'id': pid, 'program': program, 'deps': deps_for(learner.rei, program, mems), 'sig': signature(task['cases']),
         'tag': learner.__dict__.get('source_tag')}
    from rei.solver import ab_ctx
    try:
        with ab_ctx():
            if not all(_dump(run(m, c['input'])) == _dump(c['output']) for c in task['cases']):
                return None
    except Exception:  # noqa: BLE001
        return None
    mems.append(m)
    return pid


def recall(learner, task, allowance_units):
    """(exact memory or None, ranked eligible memories, record). Charged under the active work meter; stops once it has
    used RECALL_CAP of the allowance."""
    from exnihilo import semantic_memory as SM
    from rei import work as W
    from rei.solver import ab_ctx
    meter = W.active(); u0 = meter.units() if meter is not None else 0
    cap = RECALL_CAP * allowance_units
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    sig = signature(task['cases']); kinds = [_kind(y) for y in ys]
    exact, scored, hit, tried = None, [], False, 0
    with ab_ctx():
        _COST.clear()
        for m in learner.memories:
            if meter is not None and meter.units() - u0 >= cap:
                hit = True; break
            tried += 1
            um = meter.units() if meter is not None else 0
            try:
                outs = [run(m, x) for x in xs]
            except Exception:  # noqa: BLE001
                continue
            finally:
                if meter is not None:                    # per element: a stored program's cost grows with its input
                    _COST[m['id']] = (meter.units() - um) / max(1, sum(len(x) if isinstance(x, list) else 1 for x in xs))
            if all(_dump(o) == _dump(y) for o, y in zip(outs, ys)):
                exact = m; break
            if [_kind(o) for o in outs] != kinds or len({_dump(o) for o in outs}) < 2:
                continue
            scored.append((sum(SM.similarity(o, y) for o, y in zip(outs, ys)) / len(ys), m['id'], m, tuple(_dump(o) for o in outs)))
    scored.sort(key=lambda t: (-t[0], t[1]))
    seen, ranked = set(), []
    for _, _, m, sig_o in scored:
        if sig_o in seen:
            continue
        seen.add(sig_o); ranked.append(m)
    rec = {'recall_units': (meter.units() - u0) if meter is not None else 0, 'recall_cap_hit': hit, 'store': len(learner.memories),
           'recall_tried': tried, 'exact_recall': exact is not None,
           'exact_same_task': bool(exact is not None and exact['sig'] == sig), 'exact_tag': exact['tag'] if exact else None}
    return exact, ranked[:R], rec


@contextlib.contextmanager
def ops(mems):
    """install the memories as searchable operators (each ONE list -> list operator; dependencies private)"""
    from exnihilo import cosmos
    added = []
    for m in mems:
        n = op_name(m)
        if n not in cosmos.OPS:
            cosmos.OPS[n] = (('list',), 'list', lambda x, m=m: run_guarded(m, x)); added.append(n)
    try:
        yield
    finally:
        for n in added:
            cosmos.OPS.pop(n, None)


@contextlib.contextmanager
def staged(rei, mems, stage_units):
    """for one inner solve: the memories are operators only inside deduce, bidir, decompose-v1 and conceptgraph-v1 and the
    checks of their results; every listed stage's work is measured (recorded only)"""
    from exnihilo import reasoning
    from rei import deduce as D, solver, work as W
    meter = W.active()

    def measured(name, fn, active):
        def w(*a, **k):
            u0 = meter.units() if meter is not None else 0
            try:
                with (ops(mems) if active else contextlib.nullcontext()):
                    return fn(*a, **k)
            finally:
                if meter is not None:
                    stage_units[name] = stage_units.get(name, 0) + meter.units() - u0
        return w
    saved = [(D, 'deduce', D.deduce), (solver, '_fits', solver._fits), (reasoning, 'fits', reasoning.fits)]
    peers = {p: reasoning.PEERS[p] for p in ('decompose-v1', 'conceptgraph-v1', 'macfac-v1') if p in reasoning.PEERS}
    D.deduce = measured('deduce', D.deduce, True)
    real_fits, real_rfits = solver._fits, reasoning.fits

    def fits(*a, **k):
        with ops(mems):
            return real_fits(*a, **k)

    def rfits(peer, *a, **k):
        with (ops(mems) if peer in STAGES_ON else contextlib.nullcontext()):
            return real_rfits(peer, *a, **k)
    solver._fits = fits; reasoning.fits = rfits
    for p, fn in peers.items():
        reasoning.PEERS[p] = measured(p, fn, p in STAGES_ON)
    real_bidir = type(rei)._bidir
    rei._bidir = measured('bidir', lambda *a, **k: real_bidir(rei, *a, **k), True)
    try:
        yield
    finally:
        for obj, attr, val in saved:
            setattr(obj, attr, val)
        reasoning.PEERS.update(peers)
        rei.__dict__.pop('_bidir', None)


def with_ops(ok, mems):
    """a result's check, run with the memories installed (a program may call them)"""
    def ok_m(cases):
        with ops(mems):
            return ok(cases)
    return ok_m
