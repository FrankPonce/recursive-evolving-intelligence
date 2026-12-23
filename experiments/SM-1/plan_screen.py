"""SM planning track, development screen: learn, then plan (docs/research/sm-plan-design.md). DEVELOPMENT, diagnostic.

For every machine with at least 4 states that is strongly connected (dev v2 and the Stage B stream families; 15
machines), one job per (arm, mode, machine), each from the SAME fixed pre-task state (a pickled fresh REI):
  mode 'own'     REI solves the machine's T task with LEARNING ON (rei.learn on a visible fit), then the C2 task (exam).
  mode 'oracle'  the machine's reference T program (refs.py) is learned instead (rei.learn with source 'oracle'), then
                 C2: the planner's upper bound given a correct model (separates model learning from planning).
  mode 'none'    C2 with nothing learned: planning must come from acquisition, so this should be 0.
Arms:
  B1   the new default schedule (DECOMPOSE every solve), no SM hypotheses, no e_bfs
  PL   B1 + SMInducer('SM3', i1=False) (SM hypotheses + planning over learned programs) + e_bfs installed
  PLr  PL on the Stage B arm's rebalanced schedule (deduce 0.2, from decompose; SM-1 Stage A' B1r)
  PLC  PLr + conditional bodies (rei/induce_cond.py: guarded d_ifn bodies over LANG-2b's synthesizer)
v7 work accounting, 10 reference seconds per solve, Python reference backend. C2 hidden cases are judged exactly
(canonical plan), and separately for VALIDITY under the true machine (the returned plan reaches the target) and
OPTIMALITY (valid and of the canonical length).

    py -3.12 -I plan_screen.py OUT_DIR [--arms B1,PL] [--modes own,oracle,none] [--secs 10] [--workers 2] [--only TAG,..]
"""
import argparse
import json
import pickle
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE.parent / 'SM-0')); sys.path.insert(0, str(HERE))


def machines_and_tasks():
    import machines as M
    import tasks as TK
    import streams as ST
    TK.GEN_VERSION = 2
    pool = [m for _, m in M.dev_machines()] + [m for ms in ST.families().values() for m in ms]
    out, seen = [], set()
    for i, m in enumerate(pool):
        tag = TK.tag(m)
        if tag in seen or m['Q'] < 4 or any(len(M.reachable(m['delta'], s)) < m['Q'] for s in range(m['Q'])):
            continue
        seen.add(tag)
        g = {t['sm']['format']: t for t in TK.tasks_for('PLAN', m, 9000 + i)}
        if 'C2' in g:
            out.append((tag, m, g['T'], g['C2']))
    return out


def worker(widx, cfg, jobs, out_path):
    try:
        import contextlib
        from rei import engine  # noqa: F401
        from rei import solver, work as W, deduce, induce_sm, sm_plan
        from rei.solver import Rei, language, warm_process
        import machines as M
        import refs as R
        solver.BIDIR_ENUMERATOR = None; W.NATIVE_EXEC = False; W.MEMO_CONCEPTS = False
        warm_process(1.0)
        base = Rei()
        f = open(out_path, 'a', encoding='utf-8')
        with language():
            base._load_memory()
            blob = pickle.dumps(base)
            items = {tag: (m, T, C2) for tag, m, T, C2 in machines_and_tasks()}
            for arm, mode, tag in jobs:
                m, T, C2 = items[tag]
                rei = pickle.loads(blob)
                st = contextlib.ExitStack()
                sched = ((0.2, 0.2, 0.2, (('macfac-v1', 7 / 60), ('conceptgraph-v1', 7 / 60), ('decompose-v1', 46 / 60)))
                         if arm in ('PLr', 'PLC') else
                         (0.1, 0.2, 0.2, (('macfac-v1', 0.1), ('conceptgraph-v1', 0.1), ('decompose-v1', 0.8))))
                for attr, val in (('DEDUCE', sched[0]), ('BIDIR', sched[1]), ('FORWARD', sched[2]),
                                  ('REIBEST', {**solver.REIBEST, 'BESTD': (sched[3], False)})):
                    st.callback(setattr, solver, attr, getattr(solver, attr)); setattr(solver, attr, val)
                if arm in ('PL', 'PLr', 'PLC'):
                    st.enter_context(sm_plan.installed())
                    induce_sm.bind_rei(rei)
                if arm == 'PLC':                       # + conditional bodies (rei/induce_cond.py, COND-1)
                    from rei import induce_cond
                    st.enter_context(induce_cond.installed())
                st.callback(setattr, induce_sm, 'ACQUIRED', None)
                st.callback(setattr, deduce, 'INDUCE', None)
                row = {'arm': arm, 'mode': mode, 'machine': tag, 'family': m['family'], 'Q': m['Q'], 'A': m['A']}
                with st:
                    def solve(task, learn):
                        deduce.INDUCE = induce_sm.SMInducer('SM3', i1=False) if arm in ('PL', 'PLr', 'PLC') else None
                        meter = W.Meter(); n0 = len(meter.solves)
                        with W.work_mode(meter):
                            try:
                                r = rei.solve({'cases': task['cases']}, cfg['secs'])
                            except Exception as e:  # noqa: BLE001
                                r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
                        rec = meter.solves[-1] if len(meter.solves) > n0 else {}
                        ind = deduce.INDUCE; deduce.INDUCE = None
                        return r, rec, ind
                    # step A: acquisition
                    if mode == 'own':
                        r, rec, _ = solve(T, True)
                        p = r['program']
                        row.update(T_fit=p is not None, T_hidden=bool(p is not None and r['ok'](T['hidden'])), T_program=p,
                                   T_units=rec.get('units'))
                        if p is not None:
                            rei.learn({'cases': T['cases']}, p, r['via'], 'plan-screen')
                    elif mode == 'oracle':
                        with solver.ab_ctx():
                            rr = R.reference(T, m)
                        ref = rr['program'] if rr['within_caps'] else None      # only programs the kernel can run
                        row.update(T_program=ref, T_fit=ref is not None, T_hidden=ref is not None)
                        if ref is not None:
                            rei.learn({'cases': T['cases']}, ref, 'oracle', 'plan-screen-oracle')
                    row['bodies_available'] = len(sm_plan.transition_bodies(list(rei.solutions) + list(rei.library)))
                    # step B: planning exam
                    with rei.exam():
                        r, rec, ind = solve(C2, False)
                        p = r['program']
                        row.update(C2_fit=p is not None, C2_hidden=bool(p is not None and r['ok'](C2['hidden'])),
                                   C2_program=p, C2_via=r['via'], C2_units=rec.get('units'), C2_exhausted=rec.get('exhausted'),
                                   plan_log=getattr(ind, 'plan_log', [])[-3:] if ind is not None else [])
                        valid = optimal = 0
                        if p is not None:
                            from exnihilo.cosmos import execute
                            for c in C2['hidden']:
                                try:
                                    with solver.ab_ctx():
                                        plan = execute(p, c['input'], {})
                                    s = c['input'][0]
                                    for a in plan:
                                        s = M.step(m, s, a)
                                    if s == c['input'][1]:
                                        valid += 1; optimal += len(plan) == len(c['output'])
                                except Exception:  # noqa: BLE001
                                    pass
                        row.update(C2_hidden_valid_plans=valid, C2_hidden_optimal_plans=optimal, C2_hidden_n=len(C2['hidden']))
                f.write(json.dumps(row, default=str) + '\n'); f.flush()
        f.write(json.dumps({'worker_end': widx, 'accounting': W.ACCOUNTING_VERSION}) + '\n'); f.close()
    except BaseException:  # noqa: BLE001
        Path(out_path).with_suffix('.error').write_text(traceback.format_exc())
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--arms', default='B1,PL'); ap.add_argument('--modes', default='own,oracle,none')
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    tags = [t for t, *_ in machines_and_tasks()]
    if a.only:
        tags = [t for t in tags if t in set(a.only.split(','))]
    jobs = [(arm, mode, t) for arm in a.arms.split(',') for mode in a.modes.split(',') for t in tags]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / 'config.json').write_text(json.dumps({'secs': a.secs, 'arms': a.arms, 'modes': a.modes, 'machines': tags, 'jobs': len(jobs)}, indent=1))
    W = max(1, a.workers)
    ctx = get_context('spawn')
    ps = [ctx.Process(target=worker, args=(k, vars(a), jobs[k::W], str(out / f'rows-w{k}.jsonl'))) for k in range(W) if jobs[k::W]]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    print(len(jobs), 'jobs;', len(tags), 'machines:', tags)


if __name__ == '__main__':
    main()
