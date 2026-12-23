"""WORK-1 rate calibration: per-solve work counters vs real wall time on the BENCH-CAL standard machine.

    python -I calibrate.py OUT.json --sessions NAME:ID=PATH,... [--secs 10] [--cpu "EPYC 9654"] [--smoke]

One pinned worker per session (one per physical core), each a LOCAL REI running that session as the first of its
stream under CARRY-1's run_session (strict per-task exams), inside work_mode(meter, virtual=False): the REAL clock
governs, the meter only counts. Every rei.solve call records its counter deltas and its real wall time. The rates are
fitted afterwards (fit_rates.py) so that virtual seconds approximate the Python path's wall time on this machine.
Tuned-on development material only.
"""
import json, sys, time
from multiprocessing import get_context
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'CARRY-1-carryover'))


def job(a):
    idx, cpus, sess, cfg = a
    from rei import engine  # noqa: F401
    from rei import bench
    from rei.solver import warm_process
    from rei.work import Meter, work_mode
    import run as R
    if cfg.get('cpu'): bench.require_cpu(cfg['cpu'])
    got = bench.pin(cpus)
    warm_process(1.0)
    rei = R.new_rei(); m = Meter(); calls = []
    real = rei.solve

    def solve(task, secs):
        c0 = dict(m.c); t0 = time.perf_counter(); p0 = time.process_time()
        r = real(task, secs)
        calls.append({'wall': time.perf_counter() - t0, 'cpu': time.process_time() - p0, 'via': r.get('via'),
                      'delta': {k: m.c[k] - c0.get(k, 0) for k in m.c if m.c[k] != c0.get(k, 0)}})
        return r
    rei.solve = solve
    with work_mode(m, virtual=False):
        rows, checks = R.run_session(rei, sess, 0, [sess], {'secs': cfg['secs'], 'smoke': cfg['smoke']}, {'arm': 'cal', 'rep': idx})
    return {'session': sess['name'], 'cpus': got, 'calls': calls, 'solved': sum(r['hidden_ok'] for r in rows)}


def main():
    a = sys.argv[1:]; out = Path(a[0]); out.parent.mkdir(parents=True, exist_ok=True)
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    cfg = {'secs': float(opt('--secs', 10)), 'cpu': opt('--cpu', None), 'smoke': '--smoke' in a}
    sessions = []
    for item in opt('--sessions', '').split(','):
        name, rest = item.split(':', 1); ident, path = rest.split('=', 1)
        sessions.append({'name': name, 'identity': ident, 'path': path})
    from rei import engine  # noqa: F401
    from rei import bench
    topo = bench.topology()
    if cfg['cpu']: bench.require_cpu(cfg['cpu'], topo)
    plan = bench.plan_affinity(len(sessions), 'physical', topo) if topo.get('cpus') and topo['affinity_supported'] else [None] * len(sessions)
    t0 = time.time()
    with get_context('spawn').Pool(len(sessions), maxtasksperchild=1) as pool:
        res = pool.map(job, [(i, plan[i], s, cfg) for i, s in enumerate(sessions)])
    from rei.work import RATES, RATES_VERSION, ACCOUNTING_VERSION
    out.write_text(json.dumps({'record': bench.run_record(phase='WORK-1 calibration', cfg=cfg), 'rates_in_use': RATES,
                               'rates_version': RATES_VERSION, 'accounting_version': ACCOUNTING_VERSION,
                               'jobs': res, 'total s': time.time() - t0}))
    print('done', len(res), 'jobs', sum(len(j['calls']) for j in res), 'solve calls', round(time.time() - t0), 's')


if __name__ == '__main__':
    main()
