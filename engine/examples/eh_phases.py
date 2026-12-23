"""Phases on EVENT HORIZON (design: docs/INVENTION_ENGINE.md 27.6, fixed first). DEV part of EH2's pools; reported only.

Arms: RAW, MACRO (oracle pair as free search operators), ORACLE (deployment path told the oracle pair), PHASES-DL (every
admissible library representation entered once, ordered by generic-coder gain of the encoded visible values),
PHASES-RANDOM (same set, seeded random order), PHASES-CID (same set, library order). EH2's deployment path
(`eh2a_lib.deploy`) and job function (`eh2a_run.eval_job`) are used unchanged for RAW, MACRO and ORACLE.

Usage: python examples/eh_phases.py OUT [--tasks 20] [--secs 10] [--workers 100]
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
import ie3_reach as IR  # noqa: E402
from eh2_oracle import organism  # noqa: E402

ARMS = ('RAW', 'MACRO', 'ORACLE', 'PHASES-DL', 'PHASES-RANDOM', 'PHASES-CID', 'DL-TOP1', 'DL-TOP2', 'RANDOM-TOP1', 'DL-HALVING', 'RANDOM-HALVING')


def dl_gain(rep, task):
    vals = [v for c in task['cases'] for v in (c['input'], c['output'])]
    try: enc = [rep.E(v) for v in vals]
    except L.ERR: return None
    try: return IR.bits_generic(vals) - IR.bits_generic(enc)
    except Exception:                                                 # the ladder coder assumes regular shapes; fall back to plain length
        return 8 * (len(json.dumps(vals)) - len(json.dumps(enc)))


def halving(org, task, order, T):
    """As eh2a_lib.deploy (same raw share, same coded search, first fit wins), but the time left after the raw share goes
    to the phases by rank: half to the first, half of the rest to the second, and so on; the last takes what remains."""
    t0 = time.perf_counter(); left = lambda: T - (time.perf_counter() - t0)
    p = L.reason_raw(org, task['cases'], L.RAW_FRACTION * T)
    if p is not None: return L.raw_fn(p), 'raw'
    for i, r in enumerate(order):
        if left() <= 0: break
        share = left() if i == len(order) - 1 else left() / 2
        fn = L.coded(org, task, r, share)
        if fn is not None: return fn, r.cid
    return None, None


def phase_job(a):
    arm, task, org, T, seed = a; pulsar.profile('accelerated'); sub = L.warm(); t0 = time.perf_counter(); c0 = time.process_time()
    lib = list(R.lib().values()); usable = [r for r in lib if L.admissible(r, task)]
    if arm in ('PHASES-DL', 'DL-TOP1', 'DL-TOP2', 'DL-HALVING'):
        g = [(dl_gain(r, task), r) for r in usable]; order = [r for v, r in sorted(((v, r) for v, r in g if v is not None), key=lambda t: (-t[0], t[1].cid))]
    elif arm in ('PHASES-RANDOM', 'RANDOM-TOP1', 'RANDOM-HALVING'): order = sorted(usable, key=lambda r: r.cid); random.Random(seed).shuffle(order)
    else: order = sorted(usable, key=lambda r: r.cid)
    if arm in ('DL-TOP1', 'RANDOM-TOP1'): order = order[:1]                  # 27.7: does the ranking itself pick the right phase?
    if arm == 'DL-TOP2': order = order[:2]
    T_left = T - (time.perf_counter() - t0)                                    # ordering is charged inside the deadline
    if arm in ('DL-HALVING', 'RANDOM-HALVING'): fn, used = halving(org, task, order, T_left) if T_left > 0 else (None, None)
    else: fn, used = L.deploy(org, task, order, T_left, L.RAW_FRACTION) if T_left > 0 else (None, None)
    w = time.perf_counter() - t0; late = fn is not None and w > T * (1 + L.LATE_TOLERANCE)
    if late: fn = None
    lab = R.lib().get(used).name if used in R.lib() else used
    return {'arm': arm, 'task': task['id'], 'env': task['env'], 'level': task.get('level'), 'valid': fn is not None and L.fits(fn, task['hidden']),
            'late': late, 'answer_wall': round(w, 4), 'answer_cpu': round(time.process_time() - c0, 4), 'used': lab, 'phases_declared': len(order),
            'substrate_seconds': round(sub, 4)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tasks', type=int, default=20); ap.add_argument('--secs', type=float, default=10.0)
    ap.add_argument('--top-only', action='store_true', dest='top_only'); ap.add_argument('--halving-only', action='store_true', dest='halving_only'); ap.add_argument('--workers', type=int, default=100); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    pulsar.profile('accelerated'); org = organism(out); L.install_null(); T = a.secs
    with Pool(len(R.ENVS)) as p: pools = dict(zip(R.ENVS, p.map(R.pool_job, R.ENVS)))
    lab = L.labels(R.lib().values()); by_name = {v['name']: c for c, v in lab.items()}; jobs = []
    for e in R.ENVS:
        tasks, _ = P.draw(e, [o for o in pools[e][0] if o['part'] == 'dev'], a.tasks, 11, 'h')
        orc = [by_name['identity' if e == 'null' else f'oracle:{e}']]
        for t in tasks:
            if not (a.top_only or a.halving_only): jobs += [('RAW', t, org, [], T, 0), ('MACRO', t, org, orc, T, 0), ('ORACLE', t, org, orc, T, L.RAW_FRACTION)]
            jobs += [(arm, t, org, T, 7) for arm in (('DL-HALVING', 'RANDOM-HALVING') if a.halving_only else ('DL-TOP1', 'DL-TOP2', 'RANDOM-TOP1') if a.top_only else ('PHASES-DL', 'PHASES-RANDOM', 'PHASES-CID'))]
    random.Random(3).shuffle(jobs); t0 = time.perf_counter()
    with Pool(a.workers) as p: rows = p.map(_dispatch, jobs, chunksize=1)
    S = {}
    for e in R.ENVS:
        S[e] = {arm: sum(r['valid'] for r in rows if r['env'] == e and r['arm'] == arm) for arm in ARMS}
        S[e]['of'] = a.tasks
        S[e]['PHASES-DL_used'] = {}
        for r in rows:
            if r['env'] == e and r['arm'] == 'PHASES-DL' and r['valid']: S[e]['PHASES-DL_used'][str(r['used'])] = S[e]['PHASES-DL_used'].get(str(r['used']), 0) + 1
    tot = {arm: sum(S[e][arm] for e in R.ENVS if e != 'null') for arm in ARMS}
    res = {'status': 'phases on EVENT HORIZON, DEV part of the pools, reported only', 'budget_seconds': T, 'per_env': S, 'non_null_total': tot,
           'of_non_null': a.tasks * (len(R.ENVS) - 1), 'late': sum(r['late'] for r in rows), 'wall': round(time.perf_counter() - t0, 1), 'stamp': pulsar.stamp(11, {'wall_seconds': T})}
    (out / 'summary.json').write_text(json.dumps(res, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps({k: v for k, v in res.items() if k != 'stamp'}))


def _dispatch(j):
    if j[0] in ('RAW', 'MACRO', 'ORACLE'):
        r = R.eval_job(j); r['arm'] = j[0]; return r
    return phase_job(j)


if __name__ == '__main__':
    main()
