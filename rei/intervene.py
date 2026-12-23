"""Shared frozen-state intervention harness (2026-12-19; MBX-A0, MBX-S0, CTX-2 diagnostics). Not imported by the solver.

A trunk trajectory runs normally. At chosen solves it CAPTURES the exact pre-task state: the pickled REI (the whole
object, as checkpoints do), the work meter's counters (stage scheduling still does floating-point arithmetic on
absolute virtual time, so a branch starts at the same absolute point), and the task object exactly as the solver
received it. A BRANCH restores a private copy in any process (accounting v6 makes charged work independent of process
history) and re-solves the task under an intervention with the identical allowance:
  activation   replace the activated memory set (ids from the REI's store; [] = none)
  patches      (object, attribute, value) replacements for the branch only, e.g. reasoning schedules
Every branch reports the per-solve record (integer units, accepted, exhausted, overshoot), the program hash, the route,
an independent hidden evaluation, the activated set and the program's dependency-complete knowledge. Branches never
touch the trunk REI, never learn (the copy is discarded) and are checked for process-level contamination (the operator
tables are compared before and after). verify(capture) re-solves without intervention and must reproduce the trunk
exactly; only verified captures should be used. branch() enters language() itself, so it cannot be called from inside a
running trunk solve (the language context would be entered twice): branch from a separate (helper) process.
"""
from __future__ import annotations

import contextlib
import hashlib
import pickle


def _phash(p):
    from exnihilo.cosmos import dump
    return None if p is None else hashlib.sha256(dump(p).encode()).hexdigest()[:12]


class Capture:
    """Install in a trunk process BEFORE work_mode is entered (work_mode wraps the solver's solve around this one, so
    the meter's counters read here are those just before the solve's own charges). `want(i, task)` selects solves by
    their index in the trunk (0-based, every solve counts, exams included) and the task object."""

    def __init__(self, want):
        self.want, self.i, self.items, self._real = want, 0, [], None

    def install(self):
        from rei import solver, work
        real = self._real = solver.Rei.solve
        cap = self

        def solve(rei, task, seconds, *a, **k):
            i = cap.i; cap.i += 1
            if not cap.want(i, task):
                return real(rei, task, seconds, *a, **k)
            m = work.active()
            cap.items.append({'index': i, 'seconds': seconds, 'rei': _dumps(rei),
                              'counters': dict(m.c) if m is not None else None, 'task': pickle.dumps(task)})
            u0 = m.units() if m is not None else 0; lim = m.limit if m is not None else None
            out, where = None, None
            try:
                out = real(rei, task, seconds, *a, **k); return out
            except work.WorkExhausted as e:
                where = str(e); raise
            finally:
                # the trunk's outcome exactly as work_mode's allowance wrapper (outside this one) will record it
                used = (m.units() - u0) if m is not None else None
                over = lim is not None and m is not None and m.units() > lim
                if where is None and over: where = 'accept'
                prog = None if (where is not None or out is None) else out.get('program')
                cap.items[-1]['trunk'] = {'program': _phash(prog), 'via': None if where else out.get('via'),
                                          'solve': {'units': used, 'allowance_units': (lim - u0) if lim is not None else None,
                                                    'accepted': prog is not None, 'exhausted': where is not None,
                                                    'exhausted_at': where, 'overshoot_units': max(0, used - (lim - u0)) if lim is not None else None},
                                          'activated': _last_activated(rei)}
        solver.Rei.solve = solve
        return self

    def uninstall(self):
        from rei import solver
        if self._real is not None: solver.Rei.solve = self._real


def _dumps(rei):
    """Pickle the REI as a checkpoint would: instance-level wrappers a runner installs (e.g. a per-solve spend recorder
    bound to `solve`) are not state and are set aside while pickling."""
    extra = {k: rei.__dict__.pop(k) for k in ('solve',) if k in rei.__dict__}
    try:
        return pickle.dumps(rei, protocol=pickle.HIGHEST_PROTOCOL)
    finally:
        rei.__dict__.update(extra)


def _last_activated(rei):
    st = (getattr(rei, 'ctx', None) or {}).get('stats') or []
    return sorted(map(str, st[-1].get('activated', []))) if st else []


def _op_tables():
    from exnihilo import cosmos
    return (tuple(sorted(cosmos.OPS)), tuple(sorted(cosmos.HIGHER)))


def branch(cap, activation=None, patches=(), hidden=True, seconds_scale=1):
    """Re-solve a captured task from a private copy of its pre-task state under an intervention. Returns a dict.
    seconds_scale: allowance multiplier for reach probes (e.g. 4 = four allowances); 1 reproduces the trunk's allowance.
    Reasoning-schedule interventions patch rei.solver.REIBEST (read at solve time; BESTD itself was captured at import),
    or DEDUCE / BIDIR / FORWARD, which are read at call time."""
    from rei import context as CX
    from rei.solver import calls, language
    from rei.work import Meter, work_mode
    rei = pickle.loads(cap['rei']); task = pickle.loads(cap['task'])
    m = Meter()
    if cap['counters'] is not None: m.c.update(cap['counters'])
    saved = []
    if activation is not None:
        by_id = {e['id']: e for e in rei.ctx['store']}
        chosen = [by_id[x] for x in activation]
        saved.append((CX, 'activation_set', CX.activation_set))
        CX.activation_set = lambda r, t, ranked: list(chosen)
    for obj, attr, val in patches:
        saved.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, val)
    before = _op_tables()
    try:
        with language():
            tables_in = _op_tables()
            with work_mode(m), rei.exam():
                out = rei.solve(task, cap['seconds'] * seconds_scale)
            clean = _op_tables() == tables_in
            # hidden validity: judged AFTER the charged allowance and acceptance (work_mode has exited, so nothing it runs
            # is charged) but INSIDE the intervention's patch scope (operators a patch adds must exist when it runs)
            hidden_ok, hidden_uncharged = None, None
            if hidden and 'hidden' in task and out.get('program') is not None:
                from rei.work import COUNTERS as _C
                before_h, n_solves = {k: m.c[k] for k in _C}, len(m.solves)
                hidden_ok = bool(out['ok'](task['hidden']))
                hidden_uncharged = {k: m.c[k] for k in _C} == before_h and len(m.solves) == n_solves
    finally:
        for obj, attr, val in reversed(saved): setattr(obj, attr, val)
    from rei.work import COUNTERS
    p = out.get('program'); s = m.solves[-1] if m.solves else {}
    c0 = cap['counters'] or {}
    res = {'program': _phash(p), 'program_full': p, 'via': out.get('via'), 'seconds_scale': seconds_scale,
           'logical_delta': {k: m.c[k] - c0.get(k, 0) for k in COUNTERS},
           'solve': {k: s.get(k) for k in ('units', 'allowance_units', 'accepted', 'exhausted', 'exhausted_at', 'overshoot_units')},
           'activated': _last_activated(rei), 'contaminated': not clean or _op_tables() != before}
    if p is not None:
        names = sorted(calls(p))
        res['knowledge'] = {'calls': names, 'memories': [n for n in names if CX.is_mem(n)],
                            'library': [n for n in names if CX.is_lib(n)], 'transitive': transitive(rei, p)}
        if hidden_ok is not None: res['hidden_ok'] = hidden_ok; res['hidden_uncharged'] = hidden_uncharged
    return res


def verify(cap):
    """The capture is valid only if a branch without intervention reproduces the trunk exactly."""
    b = branch(cap)
    t = cap.get('trunk', {})
    same = all(b[k] == t.get(k) for k in ('program', 'via', 'solve', 'activated'))
    return same and not b['contaminated'], b


def transitive(rei, program):
    """Dependency-complete knowledge of a program: registry entries reached transitively (deps_of), memories used
    through activation (operator 'd_m' + id prefix) with their private dependency closures, and library entries."""
    from rei import context as CX
    from rei.solver import calls
    deps = CX.deps_of(rei, program)
    store = {e['id']: e for e in rei.ctx.get('store', [])}
    used = sorted(i for i in store if ('d_m' + i[:10]) in calls(program))
    mem_deps = {i: sorted(store[i].get('deps') or {}) for i in used}
    names = set(deps) | {n for v in mem_deps.values() for n in v}
    return {'registry_closure': sorted(deps), 'activated_memories_used': used, 'memory_private_deps': mem_deps,
            'memories': sorted(n for n in names if CX.is_mem(n)), 'library': sorted(n for n in names if CX.is_lib(n))}


def inspect(cap):
    """Read-only view of a captured pre-task state: the recall ranking exactly as CX.recall scores it (memory ids,
    scores, ranks), every in-scope memory's outputs on the visible inputs, its failure flag and charged node visits,
    the shortlist (ACT's activation set under the arm's r), scope sizes, and store entries. Runs on a private copy."""
    from exnihilo import semantic_memory as SM
    from exnihilo.cosmos import dump
    from rei import context as CX
    from rei.solver import ab_ctx, language
    from rei.work import Meter, work_mode
    rei = pickle.loads(cap['rei']); task = pickle.loads(cap['task'])
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    rows = []
    with language(), ab_ctx():
        for e in CX.scope_entries(rei):
            m = Meter(); outs, failed, err = None, False, None
            with work_mode(m):
                try: outs = [CX.run(rei, e['program'], x, e['deps']) for x in xs]
                except Exception as ex:                                 # noqa: BLE001  (recall drops these)
                    failed, err = True, type(ex).__name__
            score = None if failed else sum(SM.similarity(o, y) for o, y in zip(outs, ys)) / len(ys)
            rows.append({'id': e['id'], 'score': score, 'failed': failed, 'error': err,
                         'exact': (not failed) and all(dump(o) == dump(y) for o, y in zip(outs, ys)),
                         'outputs': None if failed else [json_safe(o) for o in outs], 'visits': m.c['visits_logical'],
                         'entry': {k: json_safe(e.get(k)) for k in ('program', 'deps', 'session', 'via', 'source', 'cases') if k in e}})
    ranked = sorted([r for r in rows if not r['failed']], key=lambda r: (-r['score'], r['id']))
    for i, r in enumerate(ranked): r['rank'] = i
    r_ = rei.ctx.get('r', 4)
    return {'scope': len(rows), 'executable': len(ranked), 'failed': sum(r['failed'] for r in rows),
            'shortlist_act': [r['id'] for r in ranked[:r_]], 'r': r_, 'memories': rows}


def json_safe(v):
    import json
    try:
        json.dumps(v); return v
    except (TypeError, ValueError):
        return repr(v)
