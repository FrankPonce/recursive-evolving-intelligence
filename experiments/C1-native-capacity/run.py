"""C1 (diagnostic C): Python REI vs native REI at MATCHED WALL-CLOCK allowances. Development only, tuned-on material.

    python -I run.py OUT.json --sessions NAME:ID,... --data DIR [--secs 10] [--reps 3] [--cpu MODEL]

Arms (each a LOCAL lifelong REI over the stream, CARRY-1's run_session with strict per-task exams):
  python   the reference REI exactly as earlier experiments ran it (no work meter)
  native   native forward enumerator + native reference execution (strict-v1 included) + native pool builds + concept memo,
           all exact (WORK-1); work_mode(virtual=False): the REAL clock governs, the meter only counts
Each replicate is pinned to its own physical core; all replicates of both arms run concurrently on one machine.
Measures: solves per session (L1-L3 learning+evaluation, cold starts, controls), the acquired library (size, entries,
overlap between arms), downstream sessions, and the native arm's realized work.
"""
import hashlib, json, sys, time
from multiprocessing import get_context
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'CARRY-1-carryover')]


def job(a):
    arm, rep, cpus, sessions, cfg = a
    from rei import engine  # noqa: F401
    import rei.native_exec  # noqa: F401  (clean-state capture before any language())
    from rei import bench, solver
    import rei.work as W
    import run as R
    if cfg.get('cpu'): bench.require_cpu(cfg['cpu'])
    got = bench.pin(cpus)
    from rei import backend as _backend; _backend.apply('python')   # both arms build on the Python reference (rei/backend.py)
    if arm == 'native':
        from rei.native_enum import NativeEnumerator
        solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = True
    solver.warm_process(1.0)
    rei = R.new_rei(); rows = []; per = []; m = W.Meter() if arm == 'native' else None
    t0 = time.perf_counter()
    for si, s in enumerate(sessions):
        if m is not None:
            with W.work_mode(m, virtual=False):
                r, c = R.run_session(rei, s, si, sessions, {'secs': cfg['secs'], 'smoke': cfg['smoke']}, {'arm': arm, 'rep': rep})
        else:
            r, c = R.run_session(rei, s, si, sessions, {'secs': cfg['secs'], 'smoke': cfg['smoke']}, {'arm': arm, 'rep': rep})
        rows += r
        per.append({'session': s['name'], 'library': [json.dumps(e) for e in rei.library], 'exam_changes': c.get('changed during exam', {})})
    return {'arm': arm, 'rep': rep, 'cpus': got, 'rows': rows, 'per_session': per, 'wall': time.perf_counter() - t0,
            'work': None if m is None else m.snapshot()}


def main():
    a = sys.argv[1:]; out = Path(a[0]); out.parent.mkdir(parents=True, exist_ok=True)
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    data = opt('--data', 'data'); cfg = {'secs': float(opt('--secs', 10)), 'smoke': '--smoke' in a, 'cpu': opt('--cpu', None)}
    sessions = [dict(zip(('name', 'identity'), x.split(':'))) for x in opt('--sessions', 'S0A:S0,S1A:S1,S2A:S2,S0B:S0').split(',')]
    for s in sessions: s['path'] = f"{data}/{s['name']}-io.json"
    reps = int(opt('--reps', 3))
    from rei import engine  # noqa: F401
    from rei import bench
    topo = bench.topology()
    if cfg['cpu']: bench.require_cpu(cfg['cpu'], topo)
    jobs = [(arm, r) for r in range(reps) for arm in ('python', 'native')]
    plan = bench.plan_affinity(len(jobs), 'physical', topo) if topo.get('cpus') and topo['affinity_supported'] else [None] * len(jobs)
    t0 = time.time()
    with get_context('spawn').Pool(len(jobs), maxtasksperchild=1) as pool:
        res = pool.map(job, [(arm, r, plan[i], sessions, cfg) for i, (arm, r) in enumerate(jobs)])
    out.write_text(json.dumps({'record': bench.run_record(phase='C1', cfg=cfg), 'sessions': sessions, 'jobs': res, 'total s': time.time() - t0}))
    summarize(res, sessions)


def summarize(res, sessions):
    names = [s['name'] for s in sessions]
    def l13(rows, s, phases=('learn', 'eval')): return sum(r['hidden_ok'] for r in rows if r['session'] == s and r['phase'] in phases and r['level'] in (1, 2, 3))
    for arm in ('python', 'native'):
        J = [j for j in res if j['arm'] == arm]
        print(arm, 'L1-L3 per session', [[l13(j['rows'], s) for s in names] for j in J],
              'cold', [sum(l13(j['rows'], s, ('cold',)) for s in names) for j in J],
              'controls', [sum(r['hidden_ok'] for r in j['rows'] if r['level'] == 'control') for j in J],
              'library sizes', [len(j['per_session'][-1]['library']) for j in J], 'wall', [round(j['wall']) for j in J])
    py = set().union(*[set(j['per_session'][-1]['library']) for j in res if j['arm'] == 'python'])
    na = set().union(*[set(j['per_session'][-1]['library']) for j in res if j['arm'] == 'native'])
    print('library entries: python', len(py), 'native', len(na), 'shared', len(py & na), 'native-only', len(na - py), 'python-only', len(py - na))


if __name__ == '__main__':
    main()
