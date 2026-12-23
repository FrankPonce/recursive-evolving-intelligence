"""The whole cycle with no hand in it (design: docs/INVENTION_ENGINE.md section 29, fixed first). DEV, poly and null.

Each job is one stream of tasks. In the LIFE arms the organism keeps the VISIBLE inputs and outputs of the tasks it has
already attempted; before tasks 6, 11 and 16 it acquires a coordinate system from them (24.5's acquisition), checks it
on those observations (exact round trip, determinism, not a duplicate of a library representation) and, if it passes,
registers it as the phase `acq` (replacing the previous version). The task being solved is never in the observations;
hidden cases are never read by acquisition. Stage 2 runs NONE+C with each task given the extra time LIFE-LEARNED spent
acquiring (mean CPU per task, measured in stage 1).

Usage: python examples/eh_lifecycle.py OUT [--tasks 20] [--orders 16] [--secs 10] [--workers 60]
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

POLY_ARMS = ('NONE', 'LIFE-STATIC', 'LIFE-DL', 'LIFE-LEARNED', 'FULL'); NULL_ARMS = ('NONE', 'LIFE-LEARNED')
ACQ_BEFORE = (5, 10, 15)                       # acquire after this many tasks have been attempted
_CANDS = {}


def cands():
    if 'c' not in _CANDS:
        t0 = time.process_time(); c, made = EB.candidates(); _CANDS['c'] = c; _CANDS['cpu'] = time.process_time() - t0; _CANDS['made'] = made
    return _CANDS['c']


def library(arm):
    lab = L.labels(R.lib().values())
    return [r for r in R.lib().values() if arm == 'FULL' or lab[r.cid]['name'] != 'oracle:poly']


def _int_vec(v): return type(v) is list and len(v) == EB.NP and all(type(x) is int for x in v)


def acquire(obs, lib):
    """24.5's acquisition on the distinct observations, then the registration checks. Returns (rep or None, record)."""
    uniq = [list(t) for t in sorted({tuple(v) for v in obs})]; t0 = time.process_time()
    rec = {'observations': len(obs), 'distinct': len(uniq)}
    if len(uniq) < 2 or EB.rref_rank(uniq) < 2: rec.update(outcome='too few observations', cpu=round(time.process_time() - t0, 2)); return None, rec
    try: sel = EB.select_basis(uniq, cands())
    except Exception as e: rec.update(outcome=f'selection failed: {type(e).__name__}', cpu=round(time.process_time() - t0, 2)); return None, rec
    rep = EB.BasisRep('acquired', sel['vectors']); rep.cid = 'acq'; rec.update(basis=sel['basis'], rank=sel['rank'], bits=sel['bits_total'])
    ok = True; why = 'registered'
    try:
        for x in uniq:
            z = rep.E(x)
            if rep.E(x) != z: ok, why = False, 'not deterministic'; break
            if rep.D(z) != x: ok, why = False, 'round trip failed'; break
    except L.ERR: ok, why = False, 'an observation is not encodable'
    if ok:
        for r in lib:
            try:
                if all(r.E(x) == rep.E(x) for x in uniq): ok, why = False, f'duplicate of {r.name}'; break
            except L.ERR: continue
    rec.update(outcome=why, cpu=round(time.process_time() - t0, 2))
    return (rep if ok else None), rec


def stream_job(a):
    env, arm, order_id, tasks, org, T = a; pulsar.profile('accelerated'); L.warm(); EB.SEARCH = 'exchange'
    lib = library(arm); stats = {}; rows = []; obs = []; acq = None; acqs = []; acq_cpu = 0.0; life = arm.startswith('LIFE')
    if life: cands(); acq_cpu += _CANDS['cpu']                         # every LIFE stream is charged candidate construction
    for k, task in enumerate(tasks):
        if life and k in ACQ_BEFORE:
            rep, rec = acquire(obs, lib + ([acq] if acq else [])); rec['before_task'] = k + 1; acqs.append(rec); acq_cpu += rec['cpu']
            if rep is not None: acq = rep
        cur = lib + ([acq] if acq else []); names = {r.cid: r.name for r in cur}
        t0 = time.perf_counter(); usable = [r for r in cur if L.admissible(r, task)]
        gain = {r.cid: EP.dl_gain(r, task) for r in usable}; usable = [r for r in usable if gain[r.cid] is not None]
        if arm == 'LIFE-STATIC': order = sorted(usable, key=lambda r: r.cid)
        elif arm == 'LIFE-DL': order = sorted(usable, key=lambda r: (-gain[r.cid], r.cid))
        else:
            est = lambda c: (stats.get(c, [0, 0])[0] + 1) / (stats.get(c, [0, 0])[1] + 2)
            order = sorted(usable, key=lambda r: (-est(r.cid), -gain[r.cid], r.cid))
        left = T - (time.perf_counter() - t0); fn, used = None, None
        if left > 0:
            if arm == 'LIFE-STATIC': fn, used = L.deploy(org, task, order, left, L.RAW_FRACTION)
            else: fn, used = EP.halving(org, task, order, left)
        if fn is not None and time.perf_counter() - t0 > T * (1 + L.LATE_TOLERANCE): fn = None
        entered = [r.cid for r in order]
        for c in entered: stats.setdefault(c, [0, 0])
        if used and used != 'raw':
            stats[used][0] += 1
            for c in entered[:entered.index(used) + 1]: stats[c][1] += 1
        else:
            for c in entered: stats[c][1] += 1
        rows.append({'env': env, 'arm': arm, 'order': order_id, 'k': k, 'task': task['id'], 'valid': fn is not None and L.fits(fn, task['hidden']),
                     'used': names.get(used, used), 'acq_registered': acq is not None})
        if life: obs += [v for c in task['cases'] for v in (c['input'], c['output']) if _int_vec(v)]     # visible cases only, after the attempt
    return rows, {'env': env, 'arm': arm, 'order': order_id, 'acquisitions': acqs, 'acq_cpu': round(acq_cpu, 2), 'candidate_cpu': round(_CANDS.get('cpu', 0), 2)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tasks', type=int, default=20); ap.add_argument('--orders', type=int, default=16)
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=60); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    pulsar.profile('accelerated'); org = organism(out); L.install_null()
    with Pool(2) as p: pools = dict(zip(('poly', 'null'), p.map(R.pool_job, ('poly', 'null'))))
    streams = {}
    for env in ('poly', 'null'):
        tasks, _ = P.draw(env, [o for o in pools[env][0] if o['part'] == 'dev'], a.tasks, 19, 'L')
        for o in range(a.orders):
            ts = list(tasks); random.Random(100 + o).shuffle(ts); streams[env, o] = ts
    jobs = [(e, arm, o, streams[e, o], org, a.secs) for (e, o) in streams for arm in (POLY_ARMS if e == 'poly' else NULL_ARMS)]
    t0 = time.perf_counter()
    with Pool(a.workers) as p: res = p.map(stream_job, jobs, chunksize=1)
    rows = [r for rs, _ in res for r in rs]; meta = [m for _, m in res]
    life = [m for m in meta if m['env'] == 'poly' and m['arm'] == 'LIFE-LEARNED']
    extra = sum(m['acq_cpu'] for m in life) / (len(life) * a.tasks); T2 = a.secs + extra           # stage 2: matched compute
    print(json.dumps({'stage1_wall': round(time.perf_counter() - t0, 1), 'NONE+C_seconds_per_task': round(T2, 2)}), flush=True)
    jobs2 = [('poly', 'NONE+C', o, streams['poly', o], org, T2) for o in range(a.orders)]
    with Pool(a.workers) as p: res2 = p.map(stream_job, jobs2, chunksize=1)
    rows += [r for rs, _ in res2 for r in rs]; half = a.tasks // 2; n2 = half * a.orders
    sh = lambda e, arm, o: sum(r['valid'] for r in rows if r['env'] == e and r['arm'] == arm and r['order'] == o and r['k'] >= half)
    tot = lambda e, arm, h: sum(r['valid'] for r in rows if r['env'] == e and r['arm'] == arm and (r['k'] >= half) == h)
    arms = {'poly': POLY_ARMS + ('NONE+C',), 'null': NULL_ARMS}
    per = {e: {arm: {'first_half': tot(e, arm, False), 'second_half': tot(e, arm, True)} for arm in arms[e]} for e in arms}

    def cmp(e, x, y, need):
        d = per[e][x]['second_half'] - per[e][y]['second_half']; ab = sum(sh(e, x, o) > sh(e, y, o) for o in range(a.orders))
        be = sum(sh(e, x, o) < sh(e, y, o) for o in range(a.orders)); return {'difference': d, 'above': ab, 'below': be, 'holds': d >= need and ab > be}
    R1 = cmp('poly', 'LIFE-LEARNED', 'NONE', n2 / 10); R2 = cmp('poly', 'LIFE-LEARNED', 'NONE+C', n2 / 10); R3 = cmp('poly', 'LIFE-LEARNED', 'LIFE-STATIC', n2 / 20)
    d4 = per['null']['LIFE-LEARNED']['second_half'] - per['null']['NONE']['second_half']; R4 = {'difference': d4, 'holds': abs(d4) <= n2 / 20}
    used = {}
    for r in rows:
        if r['valid'] and r['k'] >= half: used.setdefault(f"{r['env']}:{r['arm']}", {}); used[f"{r['env']}:{r['arm']}"][str(r['used'])] = used[f"{r['env']}:{r['arm']}"].get(str(r['used']), 0) + 1
    curve = {f'{e}:{arm}': [sum(r['valid'] for r in rows if r['env'] == e and r['arm'] == arm and r['k'] // 5 == b) for b in range(a.tasks // 5)] for e in arms for arm in arms[e]}
    outcomes = {}
    for m in meta:
        for rec in m['acquisitions']: outcomes[rec['outcome']] = outcomes.get(rec['outcome'], 0) + 1
    bases = {}
    for m in meta:
        for rec in m['acquisitions']:
            if 'basis' in rec: key = f"before task {rec['before_task']}: " + ', '.join(rec['basis']); bases[key] = bases.get(key, 0) + 1
    summ = {'status': 'the whole cycle with no hand in it, DEV (section 29)', 'per_arm': per, 'second_half_of': n2,
            'R1_cycle_closes_without_a_hand': R1, 'R2_more_than_compute': R2, 'R3_experience_adds': R3, 'R4_no_harm_null': R4,
            'NONE+C_seconds_per_task': round(T2, 2), 'mean_acquisition_cpu_per_stream_poly_LIFE_LEARNED': round(sum(m['acq_cpu'] for m in life) / len(life), 1),
            'acquisition_outcomes': outcomes, 'bases_acquired': dict(sorted(bases.items(), key=lambda kv: -kv[1])[:20]),
            'solved_by_second_half': used, 'learning_curve_per_5_tasks': curve, 'wall': round(time.perf_counter() - t0, 1),
            'stamp': pulsar.stamp(19, {'wall_seconds': a.secs, 'acquire_before': ACQ_BEFORE})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (out / 'acquisitions.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('stamp', 'solved_by_second_half', 'learning_curve_per_5_tasks')}))


if __name__ == '__main__':
    main()
