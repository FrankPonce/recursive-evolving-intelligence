"""Make a tool and learn whether to use it (design: docs/INVENTION_ENGINE.md 28.3, fixed first). DEV, poly only.

Arms, all with the LEARNED rule of eh_learned_phases (order phases by (successes + 1) / (entries + 2) from visible fits,
ties by compression gain, rank-weighted time):
  NO-ORACLE  EH2's library without the oracle pair for poly
  ACQUIRED   the same plus the organism's acquired coordinate system (24.5 run 5), as one more phase
  FULL       EH2's library as in section 28 (oracle included): the ceiling

Usage: python examples/eh_tool_loop.py OUT [--tasks 20] [--orders 16] [--secs 10] [--workers 60]
"""
import argparse
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
import eh2_pool as P  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a_run as R  # noqa: E402
import eh_basis as EB  # noqa: E402
import eh_phases as EP  # noqa: E402
from eh2_oracle import organism  # noqa: E402

ENV = 'poly'; ARMS = ('NO-ORACLE', 'ACQUIRED', 'FULL')
# The basis acquired in results/eh-basis-dev5-2026-12-05 (1, i, i^2, i^3, i^4, i*(i-1)*(i//3)), as value vectors on 0..NP-1.
ACQ_BASIS = [[1] * EB.NP, list(range(EB.NP)), [i * i for i in range(EB.NP)], [i ** 3 for i in range(EB.NP)], [i ** 4 for i in range(EB.NP)],
             [i * (i - 1) * (i // 3) for i in range(EB.NP)]]


def library(arm):
    lab = L.labels(R.lib().values()); lib = [r for r in R.lib().values() if not (arm != 'FULL' and lab[r.cid]['name'] == f'oracle:{ENV}')]
    if arm == 'ACQUIRED':
        acq = EB.BasisRep('acquired:poly-basis', ACQ_BASIS); acq.cid = 'acq0'; lib.append(acq)
    return lib


def stream_job(a):
    arm, order_id, tasks, org, T = a; pulsar.profile('accelerated'); L.warm(); stats = {}; rows = []; lib = library(arm)
    names = {r.cid: r.name for r in lib}
    for k, task in enumerate(tasks):
        t0 = time.perf_counter(); usable = [r for r in lib if L.admissible(r, task)]
        gain = {r.cid: EP.dl_gain(r, task) for r in usable}; usable = [r for r in usable if gain[r.cid] is not None]
        est = lambda c: (stats.get(c, [0, 0])[0] + 1) / (stats.get(c, [0, 0])[1] + 2)
        order = sorted(usable, key=lambda r: (-est(r.cid), -gain[r.cid], r.cid)); left = T - (time.perf_counter() - t0)
        fn, used = EP.halving(org, task, order, left) if left > 0 else (None, None)
        if fn is not None and time.perf_counter() - t0 > T * (1 + L.LATE_TOLERANCE): fn = None
        entered = [r.cid for r in order]
        for c in entered: stats.setdefault(c, [0, 0])
        if used and used != 'raw':
            stats[used][0] += 1
            for c in entered[:entered.index(used) + 1]: stats[c][1] += 1
        else:
            for c in entered: stats[c][1] += 1
        rows.append({'arm': arm, 'order': order_id, 'k': k, 'task': task['id'], 'valid': fn is not None and L.fits(fn, task['hidden']), 'used': names.get(used, used)})
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tasks', type=int, default=20); ap.add_argument('--orders', type=int, default=16)
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=60); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    pulsar.profile('accelerated'); org = organism(out); L.install_null()
    pool = R.pool_job(ENV); tasks, _ = P.draw(ENV, [o for o in pool[0] if o['part'] == 'dev'], a.tasks, 19, 'L')
    jobs = []
    for o in range(a.orders):
        ts = list(tasks); random.Random(100 + o).shuffle(ts); jobs += [(arm, o, ts, org, a.secs) for arm in ARMS]
    t0 = time.perf_counter()
    with Pool(a.workers) as p: res = p.map(stream_job, jobs, chunksize=1)
    rows = [r for rs in res for r in rs]; half = a.tasks // 2
    tot = {arm: {'first_half': sum(r['valid'] for r in rows if r['arm'] == arm and r['k'] < half), 'second_half': sum(r['valid'] for r in rows if r['arm'] == arm and r['k'] >= half)} for arm in ARMS}
    sh = lambda arm, o: sum(r['valid'] for r in rows if r['arm'] == arm and r['order'] == o and r['k'] >= half)
    above = sum(sh('ACQUIRED', o) > sh('NO-ORACLE', o) for o in range(a.orders)); below = sum(sh('ACQUIRED', o) < sh('NO-ORACLE', o) for o in range(a.orders))
    n2 = half * a.orders; d = tot['ACQUIRED']['second_half'] - tot['NO-ORACLE']['second_half']
    used = {arm: {} for arm in ARMS}
    for r in rows:
        if r['valid'] and r['k'] >= half: used[r['arm']][str(r['used'])] = used[r['arm']].get(str(r['used']), 0) + 1
    curve = {arm: [sum(r['valid'] for r in rows if r['arm'] == arm and r['k'] // 5 == b) for b in range(a.tasks // 5)] for arm in ARMS}
    summ = {'status': 'make a tool and learn whether to use it, poly, DEV', 'per_arm': tot, 'second_half_of': n2,
            'ACQUIRED_vs_NO_ORACLE_second_half': {'difference': d, 'streams_above': above, 'streams_below': below},
            'reading': 'the acquired tool pays' if d >= n2 / 10 and above > below else 'not shown', 'solved_by_second_half': used,
            'learning_curve_per_5_tasks': curve, 'wall': round(time.perf_counter() - t0, 1), 'stamp': pulsar.stamp(19, {'wall_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}))


if __name__ == '__main__':
    main()
