"""A first self-knowledge loop (design: docs/INVENTION_ENGINE.md section 28, fixed first). DEV part of EH2's pools.

Each job is one stream: an environment, an order of 40 tasks, an arm. The stream runs its tasks one after another and
carries state within the stream only. LEARNED records, after each task, which representation (or raw search) produced
the first fit on the VISIBLE cases (what the organism can see) and orders its phases for the next task by
(successes + 1) / (entries + 2), ties by compression gain. Scoring on hidden cases is the evaluator's alone.

Usage: python examples/eh_learned_phases.py OUT [--tasks 40] [--orders 8] [--secs 10] [--workers 100]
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
import eh_phases as EP  # noqa: E402
from eh2_oracle import organism  # noqa: E402

ARMS = ('STATIC', 'STATIC-DL', 'LEARNED')


def one_task(arm, task, org, T, stats):
    t0 = time.perf_counter(); lib = list(R.lib().values()); usable = [r for r in lib if L.admissible(r, task)]
    gain = {r.cid: EP.dl_gain(r, task) for r in usable}; usable = [r for r in usable if gain[r.cid] is not None]
    if arm == 'STATIC': order = sorted(usable, key=lambda r: r.cid)
    elif arm == 'STATIC-DL': order = sorted(usable, key=lambda r: (-gain[r.cid], r.cid))
    else:
        est = lambda c: (stats.get(c, [0, 0])[0] + 1) / (stats.get(c, [0, 0])[1] + 2)
        order = sorted(usable, key=lambda r: (-est(r.cid), -gain[r.cid], r.cid))
    left = T - (time.perf_counter() - t0)
    if left <= 0: return None, None, []
    if arm == 'STATIC': fn, used = L.deploy(org, task, order, left, L.RAW_FRACTION); entered = [r.cid for r in order]
    else: fn, used = EP.halving(org, task, order, left); entered = [r.cid for r in order]
    w = time.perf_counter() - t0
    if fn is not None and w > T * (1 + L.LATE_TOLERANCE): fn = None
    return fn, used, entered


def stream_job(a):
    env, arm, order_id, tasks, org, T = a; pulsar.profile('accelerated'); L.warm(); stats = {}; rows = []
    for k, task in enumerate(tasks):
        fn, used, entered = one_task(arm, task, org, T, stats)
        if arm == 'LEARNED':                                              # learn from the visible fit only
            for c in entered: stats.setdefault(c, [0, 0])
            if used and used != 'raw':
                stats[used][0] += 1
                for c in entered[:entered.index(used) + 1]: stats[c][1] += 1
            else:
                for c in entered: stats[c][1] += 1
        rows.append({'env': env, 'arm': arm, 'order': order_id, 'k': k, 'task': task['id'], 'valid': fn is not None and L.fits(fn, task['hidden']),
                     'used': R.lib()[used].name if used in R.lib() else used})
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tasks', type=int, default=40); ap.add_argument('--orders', type=int, default=8)
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=100); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    pulsar.profile('accelerated'); org = organism(out); L.install_null()
    with Pool(len(R.ENVS)) as p: pools = dict(zip(R.ENVS, p.map(R.pool_job, R.ENVS)))
    jobs = []
    for e in R.ENVS:
        tasks, _ = P.draw(e, [o for o in pools[e][0] if o['part'] == 'dev'], a.tasks, 19, 'L')
        for o in range(a.orders):
            ts = list(tasks); random.Random(100 + o).shuffle(ts)
            jobs += [(e, arm, o, ts, org, a.secs) for arm in ARMS]
    t0 = time.perf_counter()
    with Pool(a.workers) as p: res = p.map(stream_job, jobs, chunksize=1)
    rows = [r for rs in res for r in rs]; half = a.tasks // 2; S = {}
    for e in R.ENVS:
        S[e] = {arm: {'first_half': sum(r['valid'] for r in rows if r['env'] == e and r['arm'] == arm and r['k'] < half),
                      'second_half': sum(r['valid'] for r in rows if r['env'] == e and r['arm'] == arm and r['k'] >= half)} for arm in ARMS}
    nn = [e for e in R.ENVS if e != 'null']
    tot = {arm: {h: sum(S[e][arm][h] for e in nn) for h in ('first_half', 'second_half')} for arm in ARMS}
    streams = [(e, o) for e in nn for o in range(a.orders)]
    sh = lambda arm, e, o: sum(r['valid'] for r in rows if r['env'] == e and r['arm'] == arm and r['order'] == o and r['k'] >= half)
    above = sum(sh('LEARNED', e, o) > sh('STATIC', e, o) for e, o in streams); below = sum(sh('LEARNED', e, o) < sh('STATIC', e, o) for e, o in streams)
    n2 = half * a.orders * len(nn); d = tot['LEARNED']['second_half'] - tot['STATIC']['second_half']
    curve = {arm: [sum(r['valid'] for r in rows if r['arm'] == arm and r['env'] in nn and r['k'] // 5 == b) for b in range(a.tasks // 5)] for arm in ARMS}
    summ = {'status': 'self-knowledge loop, DEV part of the pools', 'per_env': S, 'non_null': tot, 'second_half_of': n2,
            'LEARNED_vs_STATIC_second_half': {'difference': d, 'streams_above': above, 'streams_below': below},
            'reading': 'better' if d >= n2 / 20 and above > below else 'not better', 'learning_curve_per_5_tasks': curve,
            'wall': round(time.perf_counter() - t0, 1), 'stamp': pulsar.stamp(19, {'wall_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}))


if __name__ == '__main__':
    main()
