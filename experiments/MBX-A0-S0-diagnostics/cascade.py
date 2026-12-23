"""MBX-S0 cascade: does better strategic allocation DURING LEARNING produce persistent additional capability?
(docs/research/mbx-s0-strategy-headroom.md section 4.2; Astra's reviews of 7c16e43 and 0d0f27d). LABELLED
DIAGNOSTIC: spent CTX-1b F material (custodian) and development material only.

Arms, each a full LOCAL+MEM+ACT trajectory from session 0 (native2, accounting v6+), one process per (arm, stream):
  FIXED    ordinary learning: the incumbent schedule at the ordinary allowance.
  ORACLE   optimistic schedule selection, learning tasks only. From the exact pre-task state, the frozen schedules are
           tried as private branches (rei/intervene.branch) in a warmed helper process, in the fixed preference order
           FIXED, DEDUCE, FORWARD, BACKWARD, MEMORY, DECOMPOSE, until one finds a VISIBLE-fit program (never hidden
           correctness). The trajectory continues by RE-RUNNING the chosen schedule as the ordinary solve (FIXED if all
           branches fail), so learning and permitted state updates happen exactly as in a normal solve; the rerun is
           checked against the branch (program, route, charged units). Unselected branches leave no trace (private
           copies in another process; contamination checked). Expenditure per learning task: up to 6 branch
           allowances + 1 rerun allowance = up to 7 ordinary allowances.
  DECOMPL  learning tasks under the strongest fixed schedule on development material (DECOMPOSE), ordinary allowance:
           the static baseline a learned strategy controller must beat (Astra, 02:00 decisions); exams ordinary FIXED.
  FIXED7   the incumbent schedule with a nominal 7x allowance on learning tasks (equivalent NOMINAL maximum).
  FIXEDM   the incumbent schedule with, on each learning task, an allowance equal to ORACLE's COMPLETE realized
           expenditure on the same task of the same stream (private branches + rerun, at least 1x). This is a matched-
           ALLOWANCE control: FIXEDM may finish early, so its realized work is reported beside the allowance and causal
           readings are qualified. Needs the ORACLE run's log (--match).
Exams (cold starts, L3, controls) use the identical ordinary FIXED solver in every arm.

Accounting recorded per learning solve (integer work units, 1e11 = one reference second, unless noted): private branch
units, rerun units, total logical units; effective allowance units and effective overshoot (the runner's own per-solve
record keeps the NOMINAL allowance for extended solves: this log is authoritative for them); CPU and wall seconds of
the solve, of the helper branches, and of capture/orchestration overhead (trunk-side capture and transfer time minus
helper time). Per session: consolidation calls, CPU and wall seconds.

Integrity: exact coverage of every expected stream, session and learning task; solver log joined to runner rows by
task id AND phase (any mismatch aborts); ORACLE reruns compared with their branches; the all-branches-fail case is
recorded per task.

Reuse, per accepted solve, of knowledge acquired in EARLIER sessions: direct library calls, transitive library
dependencies (registry closure), procedural-memory reuse (activated memories stored earlier); split by hidden validity
(successful reuse vs visible-fit but incorrectly generalized).

    py -3.12 -I cascade.py OUT run --arms FIXED,DECOMPL,ORACLE,FIXED7 --io IO --sets DEV|F [--streams S,..] [--secs 10] [--smoke]
    py -3.12 -I cascade.py OUT run --arms DECOMPL ...                  (may be added to an existing OUT later)
    ... run ... --orders XYZW,ZWXY,YZWX,WXYZ --streams S0-S3:YZWX,...   (extra session orders; default XYZW,ZWXY)
    py -3.12 -I cascade.py OUT run --arms FIXEDM --match OUT ...        (after ORACLE has finished)
    py -3.12 -I cascade.py OUT analyze > OUT/cascade.md
"""
import contextlib
import hashlib
import json
import multiprocessing as mp
import os
import pickle
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as D  # noqa: E402  (setup, load_runner, schedules, patches, _init)

ORDER = ('FIXED', 'DEDUCE', 'FORWARD', 'BACKWARD', 'MEMORY', 'DECOMPOSE')
# CONST-1 Stage B arms (docs/research/const-1-proposal.md; added by the const-compose session, additive): rei/const1.py
# switches entered for the whole trajectory; arm -> (schedule patched on every solve or None, const1 switches)
KARMS = {'K-A': (None, {'A': True}), 'K-SB': (None, {'S': True, 'B': True}), 'K-SC': (None, {'S': True, 'C': True}),
         'K-SABC': (None, {'S': True, 'A': True, 'B': True, 'C': True}),
         'B1+K-SABC': ('DECOMPOSE', {'S': True, 'A': True, 'B': True, 'C': True})}
# ABSTRACT-1 arms (docs/research/abstract-1-proposal.md; additive): rei/abstract1.py for the whole trajectory
XARMS = {'X1': None, 'B1+X1': 'DECOMPOSE'}
# COMPOSE-1b Stage B arms (docs/research/compose-1b-stageB-prereg.md; approved arms B0, B1, P-1b, P-1b-NL; additive)
PARMS = {'P-1b': {'S': True, 'witness': True, 'partial': True},
         'P-1b-NL': {'S': True, 'witness': True, 'partial': True, 'nolib': True}}
ARMS = ('FIXED', 'DECOMPL', 'ORACLE', 'FIXED7', 'FIXEDM', 'B1', 'B2X2', 'B2X4', 'I1') + tuple(KARMS) + tuple(XARMS) + tuple(PARMS)
WHOLE = ('B1', 'B2X2', 'B2X4', 'I1') + tuple(KARMS) + tuple(XARMS) + tuple(PARMS)     # LANG-2b Stage B arms (docs/research/lang-2b-prereg.md): every solve, not learning only


@contextlib.contextmanager
def patched(ps):
    saved = []
    for obj, attr, val in ps:
        saved.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, val)
    try:
        yield
    finally:
        for obj, attr, val in reversed(saved):
            setattr(obj, attr, val)


def _ph(p):
    if p is None:
        return None
    from exnihilo.cosmos import dump
    return hashlib.sha256(dump(p).encode()).hexdigest()[:12]


def _depths(rei):
    """Recursive abstraction depth of every library entry (1 + max depth of the library entries it calls)."""
    from rei.solver import calls, lib_name
    lib = {lib_name(e): e for e in rei.library}
    memo = {}

    def depth(n, stack=()):
        if n in memo:
            return memo[n]
        if n in stack:
            return 0
        sub = [m for m in calls(lib[n]) if m in lib and m != n]
        memo[n] = 1 + max((depth(m, stack + (n,)) for m in sub), default=0)
        return memo[n]
    return {n: depth(n) for n in lib}


def oracle_branch(args):
    """Runs in a warmed helper process (run._init): one schedule branch of a captured pre-task state. Branching cannot
    happen inside the trunk's process, which is inside language() and work_mode at that point."""
    cap, name = args
    from rei import intervene as I
    w0, c0 = time.perf_counter(), time.process_time()
    b = I.branch(cap, patches=D.patches(D.schedules()[name]), hidden=False)
    return {'schedule': name, 'units': (b['solve'] or {}).get('units'), 'fit': b['program'] is not None,
            'program': b['program'], 'via': b.get('via'), 'contaminated': b['contaminated'],
            'wall_s': time.perf_counter() - w0, 'cpu_s': time.process_time() - c0}


def run_arm(args, q=None):
    out, arm, io, sets, stream, cfg, n_sessions, match = args
    helper = None
    try:
        if arm == 'ORACLE':
            helper = mp.get_context('spawn').Pool(1, initializer=D._init, initargs=(cfg['backend'],))
        R = D.setup(cfg['backend'])
        from rei import context as CX
        from rei import intervene as I
        from rei import solver
        from rei import work as W
        from rei.solver import calls
        streams = R.make_streams(io, R.DEV_SETS if sets == 'DEV' else R.DEFAULT_SETS,
                                 tuple(cfg['orders']) if cfg.get('orders') else R.DEFAULT_ORDERS)
        sessions = streams[stream][:n_sessions]
        si_of_session = {s['name']: i for i, s in enumerate(sessions)}
        sdir = Path(out) / arm / R.safe(stream)
        counters = R.Counters(); counters.install()
        sched = D.schedules()
        scale_of = {}
        if arm == 'FIXEDM':
            for l in open(Path(match) / f'ORACLE__{R.safe(stream)}.jsonl', encoding='utf-8'):
                r = json.loads(l)
                if r.get('kind') == 'solve' and r.get('oracle'):
                    scale_of[(r['si'], r['task_id'])] = r['oracle']['scale_total']
        st = {'seen_L0': False, 'si': 0, 'log': [], 'cons': [0, 0.0, 0.0], 'lib_si': {}}

        def phase_of(task):
            lv = task.get('level')
            if lv == 0:
                st['seen_L0'] = True; return 'learn'
            if not st['seen_L0']:
                return 'cold'
            return 'learn' if lv in (1, 2) else 'eval'

        def reuse(rei, p):
            """Knowledge from EARLIER sessions used by program p (direct library calls, transitive library dependencies,
            procedural memories activated from the store)."""
            names = set(calls(p))
            direct = {n for n in names if n in st['lib_si'] and st['lib_si'][n] < st['si']}
            closure = set(CX.deps_of(rei, p)) if getattr(rei, 'ctx', None) else set()
            trans = {n for n in closure if n in st['lib_si'] and st['lib_si'][n] < st['si']} - direct
            mem = 0
            for n in names:
                if n.startswith('d_m') and len(n) == 13:
                    e = next((e for e in rei.ctx['store'] if 'd_m' + e['id'][:10] == n), None)
                    if e is not None and si_of_session.get(e.get('session'), st['si']) < st['si']:
                        mem += 1
            return len(direct), len(trans), mem
        def reuse_induced(rei, p):
            """Memories and library entries from EARLIER sessions, derived from induced programs, that p calls (directly or
            through the registry closure)."""
            from exnihilo.cosmos import dump as _dump
            names = set(calls(p)) | (set(CX.deps_of(rei, p)) if getattr(rei, 'ctx', None) else set())
            n = 0
            for nm in names:
                if nm.startswith('d_m') and len(nm) == 13:
                    e = next((e for e in rei.ctx['store'] if 'd_m' + e['id'][:10] == nm), None)
                    if e is not None and e['id'] in induced_ids and si_of_session.get(e.get('session'), st['si']) < st['si']:
                        n += 1
                elif nm in st.get('lib_induced', set()) and st['lib_si'].get(nm, st['si']) < st['si']:
                    n += 1
            return n
        real = solver.Rei.solve
        real_cons = solver.Rei.consolidate
        if cfg.get('store_translate'):                    # STORE-1 (docs/research/store-1-prereg.md): a flag, any arm
            from rei import context as _CXs
            _CXs.STORE_TRANSLATE = True
        if cfg.get('lib_bound') or cfg.get('consolidate_mem'):   # LIB-1 integration flags (experiments/LIB-1/PLAN.md)
            from rei import context as _CXl, libbound as _LB
            if cfg.get('lib_bound'):
                _CXl.LIB_BOUND = _LB.Config(structural=bool(cfg.get('lib_structural')))
            if cfg.get('consolidate_mem'):
                _CXl.CONSOLIDATE_MEM = True
        inducer = None
        if arm == 'I1':                                   # body induction for the whole trajectory (rei/induce.py)
            from rei import induce
            inducer = induce.install('I1')
        induced_ids = set()                               # store ids of programs produced by induction (provenance)
        const_cm, const_ids, rejects = None, set(), [0]   # CONST-1 arms only (KARMS); nothing below runs for other arms
        comp_cm, comp_ids = None, set()
        if arm in PARMS:
            from rei import compose1
            comp_cm = compose1.installed(**PARMS[arm]); comp_cm.__enter__()

        def reuse_compose(rei, p):
            """As reuse_const, for programs produced by the COMPOSE stage."""
            names = set(calls(p)) | (set(CX.deps_of(rei, p)) if getattr(rei, 'ctx', None) else set())
            n = 0
            for nm in names:
                if nm.startswith('d_m') and len(nm) == 13:
                    e = next((e for e in rei.ctx['store'] if 'd_m' + e['id'][:10] == nm), None)
                    if e is not None and e['id'] in comp_ids and si_of_session.get(e.get('session'), st['si']) < st['si']:
                        n += 1
                elif nm in st.get('lib_compose', set()) and st['lib_si'].get(nm, st['si']) < st['si']:
                    n += 1
            return n
        abs_cm = None
        if arm in XARMS:
            from rei import abstract1
            abs_cm = abstract1.installed(S=True); abs_cm.__enter__()
        if arm in KARMS:
            from rei import const1
            const_cm = const1.installed(**KARMS[arm][1]); const_cm.__enter__()
            solver.LIBRARY_REJECT_HOOK = lambda q, c, e: rejects.__setitem__(0, rejects[0] + 1)   # recorded only

        def reuse_const(rei, p):
            """As reuse_induced, for programs produced by the CONST stage (stored in expanded form under A)."""
            names = set(calls(p)) | (set(CX.deps_of(rei, p)) if getattr(rei, 'ctx', None) else set())
            n = 0
            for nm in names:
                if nm.startswith('d_m') and len(nm) == 13:
                    e = next((e for e in rei.ctx['store'] if 'd_m' + e['id'][:10] == nm), None)
                    if e is not None and e['id'] in const_ids and si_of_session.get(e.get('session'), st['si']) < st['si']:
                        n += 1
                elif nm in st.get('lib_const', set()) and st['lib_si'].get(nm, st['si']) < st['si']:
                    n += 1
            return n

        def consolidate(rei, *a, **k):
            w0, c0 = time.perf_counter(), time.process_time()
            try:
                out_c = real_cons(rei, *a, **k)
                if arm in XARMS:                          # ABSTRACT-1: rebuild schemas after every consolidation
                    from rei import abstract1
                    abstract1.build(rei)
                return out_c
            finally:
                st['cons'][0] += 1; st['cons'][1] += time.perf_counter() - w0; st['cons'][2] += time.process_time() - c0

        def solve(rei, task, seconds, *a, **k):
            ph = phase_of(task)
            m = W.active()
            u0 = m.units() if m is not None else 0
            allow = round(seconds * W.SCALE)
            rec = {'kind': 'solve', 'si': st['si'], 'task_id': task.get('id'), 'level': task.get('level'), 'phase': ph,
                   'scale': 1, 'effective_allowance_units': allow}
            out_ = None
            w0, c0 = time.perf_counter(), time.process_time()
            try:
                if ph == 'learn' and arm == 'ORACLE':
                    t_cap = time.perf_counter()
                    cap = {'index': 0, 'seconds': seconds, 'rei': I._dumps(rei), 'counters': dict(m.c) if m is not None else None,
                           'task': pickle.dumps(task)}
                    tried, chosen, contam, helper_wall, helper_cpu = [], None, False, 0.0, 0.0
                    for name in ORDER:
                        b = helper.apply(oracle_branch, ((cap, name),))
                        tried.append({k_: b[k_] for k_ in ('schedule', 'units', 'fit', 'program', 'via')})
                        contam |= b['contaminated']; helper_wall += b['wall_s']; helper_cpu += b['cpu_s']
                        if b['fit']:
                            chosen = b; break
                    orchestration_wall = (time.perf_counter() - t_cap) - helper_wall
                    branch_units = sum(t['units'] or 0 for t in tried)
                    o = rec['oracle'] = {'tried': [{k_: t[k_] for k_ in ('schedule', 'units', 'fit')} for t in tried],
                                         'chosen': chosen['schedule'] if chosen else None, 'all_branches_failed': chosen is None,
                                         'branch_units': branch_units, 'helper_wall_s': round(helper_wall, 4),
                                         'helper_cpu_s': round(helper_cpu, 4), 'orchestration_wall_s': round(orchestration_wall, 4),
                                         'contaminated': contam}
                    r0 = m.units() if m is not None else 0
                    w1, c1 = time.perf_counter(), time.process_time()
                    try:                                   # the rerun may exhaust its allowance (WorkExhausted)
                        with patched(D.patches(sched[chosen['schedule'] if chosen else 'FIXED'])):
                            out_ = real(rei, task, seconds, *a, **k)
                    finally:
                        rerun_units = (m.units() - r0) if m is not None else 0
                        o.update(rerun_units=rerun_units, total_units=branch_units + rerun_units,
                                 scale_total=max(1.0, (branch_units + rerun_units) / allow) if allow else 1.0,
                                 rerun_wall_s=round(time.perf_counter() - w1, 4), rerun_cpu_s=round(time.process_time() - c1, 4))
                        if chosen:
                            got = out_ if isinstance(out_, dict) else {}
                            o['rerun_reproduces'] = {'program': _ph(got.get('program')) == chosen['program'],
                                                     'route': got.get('via') == chosen['via'], 'units': rerun_units == chosen['units']}
                    return out_
                if arm in WHOLE:                          # Stage B: the arm applies to every solve
                    if arm == 'B1':
                        rec['schedule'] = 'DECOMPOSE'
                        with patched(D.patches(sched['DECOMPOSE'])):
                            out_ = real(rei, task, seconds, *a, **k)
                        return out_
                    if arm in ('B2X2', 'B2X4'):
                        sc = 2.0 if arm == 'B2X2' else 4.0
                        eff = round(seconds * sc * W.SCALE)
                        rec.update(scale=sc, effective_allowance_units=eff)
                        if m is not None and m.limit is not None:
                            m.limit = u0 + eff
                        out_ = real(rei, task, seconds * sc, *a, **k)
                        return out_
                    if arm in PARMS:
                        from rei import compose1
                        out_ = real(rei, task, seconds, *a, **k)
                        p_ = out_.get('program') if isinstance(out_, dict) else None
                        if p_ is not None and out_.get('via') == 'compose1':
                            from exnihilo.cosmos import dump as _dump
                            rec.update(compose1=True, compose_how=(compose1.LAST or {}).get('how'))
                            comp_ids.add(hashlib.sha256(_dump(p_).encode()).hexdigest()[:16])
                            st.setdefault('compose_progs', []).append(_dump(p_))
                        return out_
                    if arm in XARMS:
                        from rei import abstract1
                        sch_x = XARMS[arm]
                        if sch_x:
                            rec['schedule'] = sch_x
                        with (patched(D.patches(sched[sch_x])) if sch_x else contextlib.nullcontext()):
                            out_ = real(rei, task, seconds, *a, **k)
                        if isinstance(out_, dict) and out_.get('via') == 'abstract1':
                            last = abstract1.LAST or {}
                            rec.update(abstract1=True, schema_id=last.get('found'), schema=last.get('schema'))
                        rec['abstract_sig'] = (abstract1.LAST or {}).get('sig')
                        return out_
                    if arm in KARMS:
                        from rei import const1
                        sch_k = KARMS[arm][0]
                        if sch_k:
                            rec['schedule'] = sch_k
                        with (patched(D.patches(sched[sch_k])) if sch_k else contextlib.nullcontext()):
                            out_ = real(rei, task, seconds, *a, **k)
                        p_ = out_.get('program') if isinstance(out_, dict) else None
                        if p_ is not None and out_.get('via') == 'const1':
                            from exnihilo.cosmos import dump as _dump
                            last = const1.LAST or {}
                            rec.update(const1=True, const_found=last.get('found'), const_params=last.get('params'),
                                       const_sizes=const1.sizes(p_))
                            const_ids.add(hashlib.sha256(_dump(const1.expand(p_)).encode()).hexdigest()[:16])
                            st.setdefault('const_progs', []).append(_dump(const1.expand(p_)))
                        return out_
                    n0 = len(inducer.accepted)
                    out_ = real(rei, task, seconds, *a, **k)
                    p_ = out_.get('program') if isinstance(out_, dict) else None
                    if p_ is not None and len(inducer.accepted) > n0:
                        from exnihilo.cosmos import dump as _dump
                        if _dump(p_) in inducer.accepted[n0:]:
                            rec['induced'] = True
                            induced_ids.add(hashlib.sha256(_dump(p_).encode()).hexdigest()[:16])
                    return out_
                if ph == 'learn' and arm == 'DECOMPL':
                    rec['schedule'] = 'DECOMPOSE'
                    with patched(D.patches(sched['DECOMPOSE'])):
                        out_ = real(rei, task, seconds, *a, **k)
                    return out_
                if ph == 'learn' and arm in ('FIXED7', 'FIXEDM'):
                    sc = 7.0 if arm == 'FIXED7' else scale_of.get((st['si'], task.get('id')))
                    if sc is None:
                        raise RuntimeError(f"FIXEDM: no ORACLE expenditure for {(st['si'], task.get('id'))}")
                    eff = round(seconds * sc * W.SCALE)
                    rec.update(scale=sc, effective_allowance_units=eff)
                    if m is not None and m.limit is not None:
                        m.limit = u0 + eff                      # the inner override of work_mode's allowance
                    out_ = real(rei, task, seconds * sc, *a, **k)
                    return out_
                out_ = real(rei, task, seconds, *a, **k)
                return out_
            finally:
                p = out_.get('program') if isinstance(out_, dict) else None
                names = sorted(calls(p)) if p is not None else []
                used = (m.units() - u0) if m is not None else None
                rec.update(units=used, overshoot_effective_units=max(0, (used or 0) - rec['effective_allowance_units']),
                           wall_s=round(time.perf_counter() - w0, 4), cpu_s=round(time.process_time() - c0, 4),
                           fit=p is not None, via=(out_ or {}).get('via'), prog=_ph(p),
                           offered=len(getattr(rei, '_last_offer', None) or ()),     # operators offered to search (LIB-1)
                           library=[n for n in names if n.startswith('d_l') and len(n) == 11],
                           memories=[n for n in names if n.startswith('d_m') and len(n) == 13])
                cst = ((getattr(rei, 'ctx', None) or {}).get('stats') or [{}])[-1]        # LIB-BOUND phases (recorded only):
                if 'libbound_vocab' in cst:               # outcome None = the allowance ran out before the solve finished
                    rec['libbound'] = {'outcome': cst.get('libbound_phase'), 'bounded_exhausted': cst.get('libbound_phase_exhausted'),
                                       'usable_removed': cst.get('libbound_usable_removed'), 'reserve_started': cst.get('libbound_reserve_started'),
                                       'cut': cst.get('libbound_cut')}     # ONE-REI-2: which library entries the bound cut (bookkeeping)
                if p is not None:
                    rec['reuse_direct_lib'], rec['reuse_transitive_lib'], rec['reuse_memory'] = reuse(rei, p)
                    if arm == 'I1':                       # later reuse of induced knowledge (memories, library entries)
                        rec['reuse_induced'] = reuse_induced(rei, p)
                    if cfg.get('store_translate'):         # later reuse of translated memories (STORE-1)
                        tids = (rei.ctx or {}).get('translated_ids', {}) if getattr(rei, 'ctx', None) else {}
                        rec['reuse_translated'] = sum(1 for n in set(calls(p)) | set(CX.deps_of(rei, p))
                                                      if n.startswith('d_m') and len(n) == 13 and any('d_m' + t[:10] == n for t in tids))
                    if arm in KARMS:                      # later reuse of CONST-stage knowledge
                        rec['reuse_const'] = reuse_const(rei, p)
                    if arm in PARMS:                      # later reuse of COMPOSE-stage knowledge
                        rec['reuse_compose'] = reuse_compose(rei, p)
                st['log'].append(rec)
        solver.Rei.solve = solve
        solver.Rei.consolidate = consolidate
        job = {'arm': D.ARM, 'stream': stream, 'rep': 0, 'id': f"{D.ARM}__{R.safe(stream)}__r0"}
        path = Path(out) / f'{arm}__{R.safe(stream)}.jsonl'
        prev_lib, prev_store = set(), set()
        with path.open('w', encoding='utf-8') as f:
            for si, s in enumerate(sessions):
                st.update(seen_L0=False, si=si, log=[], cons=[0, 0.0, 0.0])
                if const_cm is not None:
                    from rei import const1
                    k_counts0, rejects[0] = dict(const1.COUNTS), 0
                restore = None if si == 0 else {'si': si - 1, 'run': 0, 'path': str(sdir / 'ckpt' / job['id'] / f's{si - 1}.r0.pkl')}
                t = R.make_task(dict(cfg, ckpt_dir=None), sdir, job, streams, si, 0, restore); t['queue_pos'] = 0
                msg = R.do_task(t, cfg, counters, 0, None)
                if not msg.get('ok'):
                    raise RuntimeError(f'session {si} failed: {msg}')
                recrows = json.loads(Path(t['record_out']).read_text())['rows']
                if len(recrows) != len(st['log']):
                    raise RuntimeError(f'row/solve count mismatch {len(recrows)} vs {len(st["log"])}')
                for row, r in zip(recrows, st['log']):
                    if row['task'] != r['task_id'] or row['phase'] != r['phase']:
                        raise RuntimeError(f"join mismatch at session {si}: row {row['task']}/{row['phase']} vs log {r['task_id']}/{r['phase']}")
                    r.update(hidden_ok=row['hidden_ok'], session=s['name'], family=s['identity'])
                    f.write(json.dumps(r) + '\n')
                rei, _, ok = R.load_ckpt(t['ckpt_out'])
                dep = _depths(rei)
                lib = set(dep)
                for n_ in lib - prev_lib:
                    st['lib_si'].setdefault(n_, si)
                if inducer is not None:                   # library entries whose body is a subtree of an induced program
                    from exnihilo.cosmos import dump as _dump
                    from rei.solver import lib_name
                    ind_text = ' '.join(inducer.accepted)
                    for e in rei.library:
                        if lib_name(e) in lib - prev_lib and _dump(e) in ind_text:
                            st.setdefault('lib_induced', set()).add(lib_name(e))
                if const_cm is not None:                  # library entries whose body is a subtree of a CONST-stage program
                    from exnihilo.cosmos import dump as _dump
                    from rei import const1
                    from rei.solver import lib_name
                    k_text = ' '.join(st.get('const_progs', []))
                    for e in rei.library:
                        if lib_name(e) in lib - prev_lib and _dump(e) in k_text:
                            st.setdefault('lib_const', set()).add(lib_name(e))
                store = {e['id'] for e in rei.ctx['store']}
                k_extra = {}
                if comp_cm is not None:                   # COMPOSE-1b: library entries derived from COMPOSE programs
                    from exnihilo.cosmos import dump as _dump
                    from rei.solver import lib_name
                    c_text = ' '.join(st.get('compose_progs', []))
                    for e in rei.library:
                        if lib_name(e) in lib - prev_lib and _dump(e) in c_text:
                            st.setdefault('lib_compose', set()).add(lib_name(e))
                    k_extra.update(lib_compose_new=sorted(st.get('lib_compose', set()) & (lib - prev_lib)),
                                   nolib_kept=getattr(rei, 'nolib_kept', 0))
                if abs_cm is not None:                    # ABSTRACT-1: the schema store after this session
                    sc = getattr(rei, 'schemas', None) or []
                    k_extra.update(schemas=len(sc), schema_uses=sum(x['uses'] for x in sc),
                                   schema_top=[[x['id'], x['cover'], x['uses'], x['holes']] for x in sc[:8]])
                if const_cm is not None:
                    from rei import const1
                    k_extra = {'const_learn': {k_: const1.COUNTS[k_] - k_counts0[k_] for k_ in const1.COUNTS},
                               'library_rejects': rejects[0], 'lib_const_new': sorted(st.get('lib_const', set()) & (lib - prev_lib))}
                f.write(json.dumps({**k_extra, 'kind': 'session', 'si': si, 'session': s['name'], 'family': s['identity'],
                                    'returning': s['identity'] in {x['identity'] for x in sessions[:si]}, 'restore_ok': ok,
                                    'learn_tasks': sum(r['phase'] == 'learn' for r in st['log']),
                                    'library': len(lib), 'library_new': sorted(lib - prev_lib), 'store': len(store),
                                    'store_new': len(store - prev_store), 'depth_max': max(dep.values(), default=0),
                                    'depth_mean': (sum(dep.values()) / len(dep)) if dep else 0,
                                    'depth_of_new': {n_: dep[n_] for n_ in sorted(lib - prev_lib)},
                                    'consolidation': {'calls': st['cons'][0], 'wall_s': round(st['cons'][1], 4), 'cpu_s': round(st['cons'][2], 4)},
                                    'store_rejected': dict(rei.ctx.get('rejected', {})), 'translated_total': rei.ctx.get('translated', 0)}) + '\n')
                f.flush()
                prev_lib, prev_store = lib, store
        solver.Rei.solve, solver.Rei.consolidate = real, real_cons
        if inducer is not None:
            from rei import induce
            induce.uninstall()
        if const_cm is not None:
            const_cm.__exit__(None, None, None); solver.LIBRARY_REJECT_HOOK = None
        if abs_cm is not None:
            abs_cm.__exit__(None, None, None)
        if comp_cm is not None:
            comp_cm.__exit__(None, None, None)
        from rei import runinfo
        res = {'arm': arm, 'stream': stream, 'ok': True, 'sessions': len(sessions), 'applied': runinfo.applied()}
    except BaseException:  # noqa: BLE001
        res = {'arm': arm, 'stream': stream, 'error': traceback.format_exc()}
    finally:
        if helper is not None:
            helper.terminate()
    if q is not None:
        q.put(res)
    return res


def cmd_run(out):
    opt = D.opt
    io, sets = opt('--io'), opt('--sets', 'DEV')
    smoke = '--smoke' in sys.argv
    R = D.load_runner()
    orders = tuple(opt('--orders').split(',')) if opt('--orders') else None       # extra session orders (LANG-2b Stage B)
    streams = R.make_streams(io, R.DEV_SETS if sets == 'DEV' else R.DEFAULT_SETS, orders or R.DEFAULT_ORDERS)
    names = opt('--streams').split(',') if opt('--streams') else [sorted(streams)[0]]
    arms = opt('--arms', 'FIXED,ORACLE,FIXED7').split(',')
    assert all(a in ARMS for a in arms), arms
    cfg = {'backend': opt('--backend', 'native2'), 'budget': 'work', 'secs': float(opt('--secs', 0.3 if smoke else 10.0)),
           'smoke': smoke, 'r': 4, 'probe_n': 2000, 'cpu': None, 'calib_thr': None, 'seed': 20261220, 'det_stream': None}
    if orders:
        cfg['orders'] = list(orders)              # only when given: default runs keep the exact earlier configuration
    if '--store-translate' in sys.argv:
        cfg['store_translate'] = True             # STORE-1; only when given
    for flag, key in (('--lib-bound', 'lib_bound'), ('--lib-structural', 'lib_structural'), ('--consolidate-mem', 'consolidate_mem')):
        if flag in sys.argv:
            cfg[key] = True                       # LIB-1; only when given
    n = int(opt('--sessions', 3 if smoke else 8))
    from rei import solver, graph_cache, runinfo  # noqa: F401  (solver installs REI's defaults: without it the label below said v7)
    from rei import work as W
    info = runinfo.static()                       # code, native build, model files (audit D7)
    meta_file = out / f'cascade_config_{"_".join(arms)}.json'
    meta = {'cfg': cfg, 'io': io, 'sets': sets, 'streams': names, 'sessions': n, 'arms': arms, 'order': ORDER,
         'accounting_version': graph_cache.accounting_label(), 'rates_version': W.RATES_VERSION, 'commit': info['code']['commit'], 'run': info}
    meta_file.write_text(json.dumps(meta, indent=1), encoding='utf-8')
    jobs = [(str(out), a, io, sets, s, cfg, n, opt('--match')) for a in arms for s in names]
    ctx = mp.get_context('spawn')                 # non-daemon processes: an ORACLE arm starts its own branch helper
    q, res, width = ctx.Queue(), [], int(opt('--workers', 4))
    for i in range(0, len(jobs), width):
        ps = [ctx.Process(target=run_arm, args=(j, q)) for j in jobs[i:i + width]]
        for p in ps:
            p.start()
        res += [q.get() for _ in ps]
        for p in ps:
            p.join()
    meta['applied'] = [{'arm': r['arm'], 'stream': r['stream'], **(r.get('applied') or {})} for r in res]
    meta_file.write_text(json.dumps(meta, indent=1), encoding='utf-8')
    for r in res:
        print(r['arm'], r['stream'], 'ok' if r.get('ok') else 'ERROR\n' + r['error'][-2500:])


# ---- analysis ------------------------------------------------------------------------------------------------------
def _metrics(rs):
    m = {k: 0 for k in ('learn_fit', 'learn_hidden', 'learn_wrong', 'cold', 'l3', 'controls', 'exam_wrong', 'library',
                        'memories', 'depth_max', 'reuse_ok_direct', 'reuse_ok_trans', 'reuse_ok_mem', 'reuse_bad',
                        'learn_units', 'learn_effective_allowance', 'learn_cpu_s', 'branch_units', 'rerun_units',
                        'orchestration_wall_s', 'consolidation_cpu_s', 'non_fixed', 'all_failed', 'contaminated',
                        'rerun_mismatch', 'learn_tasks', 'sessions', 'induced_solves', 'induced_hidden_valid', 'reuse_induced')}
    for r in rs:
        if r['kind'] == 'session':
            m['library'] += len(r['library_new']); m['memories'] += r['store_new']; m['depth_max'] = max(m['depth_max'], r['depth_max'])
            m['consolidation_cpu_s'] += r['consolidation']['cpu_s']; m['learn_tasks'] += r['learn_tasks']; m['sessions'] += 1
            continue
        ok = bool(r['hidden_ok'])
        if r['fit']:
            uses = (r.get('reuse_direct_lib', 0), r.get('reuse_transitive_lib', 0), r.get('reuse_memory', 0))
            if any(uses):
                if ok:
                    m['reuse_ok_direct'] += uses[0] > 0; m['reuse_ok_trans'] += uses[1] > 0; m['reuse_ok_mem'] += uses[2] > 0
                else:
                    m['reuse_bad'] += 1
        if r['phase'] == 'learn':
            m['learn_fit'] += r['fit']; m['learn_hidden'] += ok; m['learn_wrong'] += r['fit'] and not ok
            o = r.get('oracle')
            m['learn_units'] += (r['units'] or 0) + (o['branch_units'] if o else 0)
            m['learn_effective_allowance'] += r['effective_allowance_units'] + (6 * r['effective_allowance_units'] if o else 0)
            m['learn_cpu_s'] += r['cpu_s']
            if o:
                m['branch_units'] += o['branch_units']; m['rerun_units'] += o['rerun_units']
                m['orchestration_wall_s'] += o['orchestration_wall_s']; m['learn_cpu_s'] += o['helper_cpu_s']
                m['non_fixed'] += o['chosen'] not in (None, 'FIXED'); m['all_failed'] += o['all_branches_failed']
                m['contaminated'] += o['contaminated']
                rr = o.get('rerun_reproduces')
                m['rerun_mismatch'] += bool(rr) and not all(rr.values())
        else:
            if r['phase'] == 'cold':
                m['cold'] += ok
            elif r['level'] == 3:
                m['l3'] += ok
            elif r['level'] == 'control':
                m['controls'] += ok
            m['exam_wrong'] += r['fit'] and not ok
        if r['kind'] == 'solve':
            m['induced_solves'] += bool(r.get('induced'))
            m['induced_hidden_valid'] += bool(r.get('induced')) and bool(r.get('hidden_ok'))
            m['reuse_induced'] += (r.get('reuse_induced') or 0) if r.get('hidden_ok') else 0
    return m


def cmd_analyze(out):
    import glob
    sys.stdout.reconfigure(encoding='utf-8')
    print(f'# MBX-S0 cascade: {Path(out).name}\n')
    print('LABELLED DIAGNOSTIC; hidden validity primary; exams use the identical FIXED solver in every arm. Work units: '
          '1e11 = one reference second.\n')
    cfgs = [json.loads(Path(p).read_text()) for p in glob.glob(str(Path(out) / 'cascade_config_*.json'))]
    exp_sessions = max((c['sessions'] for c in cfgs), default=None)
    rows = {}
    for p in sorted(glob.glob(str(Path(out) / '*__*.jsonl'))):
        arm, stream = Path(p).stem.split('__', 1)
        rows.setdefault(arm, {})[stream] = [json.loads(l) for l in open(p, encoding='utf-8')]
    print('## Coverage\n')
    for arm in ARMS:
        for stream, rs in rows.get(arm, {}).items():
            ses = [r for r in rs if r['kind'] == 'session']
            print(f"- {arm} {stream}: sessions {len(ses)}/{exp_sessions}; learning solves logged "
                  f"{sum(r['kind'] == 'solve' and r['phase'] == 'learn' for r in rs)} = expected {sum(r['learn_tasks'] for r in ses)}")
    print()
    head = ['arm', 'learn fit (hidden)', 'learn wrong gen.', 'cold L1-L3', 'eval L3', 'controls', 'exam wrong gen.',
            'library acquired', 'memories acquired', 'max depth', 'successful reuse: direct / transitive / memory',
            'unsuccessful reuse (visible fit, hidden wrong)', 'learn units realized', 'learn allowance (nominal)',
            'learn CPU s', 'ORACLE: branch / rerun units', 'orchestration wall s', 'non-FIXED choices / all-failed / contaminated / rerun mismatches',
            'induced solves (hidden-valid) / later hidden-valid reuse of induced knowledge']
    for title, key in (('## Totals by arm', None), ('## Per stream', 'stream'), ('## Per family', 'family')):
        print(title + '\n')
        print('| ' + ' | '.join(([key] if key else []) + head) + ' |'); print('|' + '---|' * (len(head) + bool(key)))
        for arm in ARMS:
            if arm not in rows:
                continue
            groups = {}
            for stream, rs in rows[arm].items():
                for r in rs:
                    g = None if key is None else (stream if key == 'stream' else r.get('family'))
                    groups.setdefault(g, []).append(r)
            for g, rs in sorted(groups.items(), key=lambda t: str(t[0])):
                m = _metrics(rs)
                cells = [f"{m['learn_fit']} ({m['learn_hidden']})", m['learn_wrong'], m['cold'], m['l3'], m['controls'],
                         m['exam_wrong'], m['library'], m['memories'], m['depth_max'],
                         f"{m['reuse_ok_direct']} / {m['reuse_ok_trans']} / {m['reuse_ok_mem']}", m['reuse_bad'],
                         f"{m['learn_units'] / 1e11:.0f}", f"{m['learn_effective_allowance'] / 1e11:.0f}", f"{m['learn_cpu_s']:.0f}",
                         f"{m['branch_units'] / 1e11:.0f} / {m['rerun_units'] / 1e11:.0f}", f"{m['orchestration_wall_s']:.0f}",
                         f"{m['non_fixed']} / {m['all_failed']} / {m['contaminated']} / {m['rerun_mismatch']}",
                         f"{m['induced_solves']} ({m['induced_hidden_valid']}) / {m['reuse_induced']}"]
                print('| ' + ' | '.join(str(x) for x in ([g] if key else []) + [arm] + cells) + ' |')
        print()
    print('DECOMPL - FIXED = what the strongest fixed schedule buys during learning; ORACLE - DECOMPL = what per-task '
          'schedule choice adds beyond it (the margin a learned S1 controller could at most capture, before its own '
          'costs).\n')
    print('Readings (S0 section 4.2): ORACLE - FIXED = total cascade headroom (choice + up to 7 allowances per learning '
          'task); ORACLE - FIXEDM = the part due to CHOOSING schedules at an equal ALLOWANCE (FIXEDM may spend less: '
          'compare realized units); ORACLE - FIXED7 = the same at the equal nominal maximum; FIXED7 - FIXED = what extra '
          'computation alone buys during learning. Only hidden-valid results count as capability; reuse by hidden-invalid '
          'programs is reported separately.')


def main():
    out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[2]
    if cmd == 'run':
        cmd_run(out)
    elif cmd == 'analyze':
        cmd_analyze(out)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    os.environ.setdefault('PYTHONHASHSEED', '0')
    main()
