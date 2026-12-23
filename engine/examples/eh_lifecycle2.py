"""Robust acquisition in the whole cycle (design: docs/INVENTION_ENGINE.md 29.2, fixed first). DEV, poly and null.

As eh_lifecycle.py (visible cases of tasks already attempted; acquisition before tasks 6, 11, 16; experience ordering),
with arms:
  NONE           no acquisition
  EXACT          29's acquisition and registration, unchanged (eh_lifecycle.acquire; one record `acq` across versions)
  ROBUST-NOGATE  eh_robust.acquire without the gate; version-specific records (acq1, acq2, ...), replaced versions archived
  ROBUST         the same with the gate (skip when no proper subspace is found, or when nothing is new)
  FULL           oracle in the library (poly only)
Registration of a robust basis (taught checks on the observations only): exact round trip on every inlier, deterministic,
every exception NOT encodable (no silent projection), not a duplicate of a library representation or the current version.

Usage: python examples/eh_lifecycle2.py OUT [--tasks 20] [--orders 16] [--secs 10] [--workers 60]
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
import eh_lifecycle as LC  # noqa: E402
import eh_phases as EP  # noqa: E402
import eh_robust as RB  # noqa: E402
from eh2_oracle import organism  # noqa: E402

POLY_ARMS = ('NONE', 'EXACT', 'ROBUST-NOGATE', 'ROBUST', 'FULL'); NULL_ARMS = ('NONE', 'EXACT', 'ROBUST')
ACQ_BEFORE = LC.ACQ_BEFORE


def register_robust(vec, rec, lib, current, n):
    rep = EB.BasisRep('acquired', vec); rep.cid = f'acq{n}'; inl, exc = rec['_inliers'], rec['_exceptions']
    try:
        for x in inl:
            z = rep.E(x)
            if rep.E(x) != z: return None, 'not deterministic'
            if rep.D(z) != x: return None, 'round trip failed'
    except L.ERR: return None, 'an inlier is not encodable'
    for x in exc:
        try: rep.E(x); return None, 'an exception is encodable'
        except L.ERR: pass
    for r in lib + ([current] if current else []):
        try:
            if all(r.E(x) == rep.E(x) for x in inl): return None, f'duplicate of {r.name}'
        except L.ERR: continue
    return rep, 'registered'


def stream_job(a):
    env, arm, order_id, tasks, org, T = a; pulsar.profile('accelerated'); L.warm(); EB.SEARCH = 'exchange'
    lib = LC.library(arm if arm == 'FULL' else 'NONE'); stats = {}; rows = []; obs = []; acq = None; acqs = []; acq_cpu = 0.0
    archive = []; known_exc = []; nver = 0; life = arm in ('EXACT', 'ROBUST', 'ROBUST-NOGATE')
    if life: LC.cands(); acq_cpu += LC._CANDS['cpu']
    for k, task in enumerate(tasks):
        if life and k in ACQ_BEFORE:
            if arm == 'EXACT':
                rep, rec = LC.acquire(obs, lib + ([acq] if acq else []))
                if rep is not None: acq = rep
            else:
                vec, rec = RB.acquire(obs, LC.cands(), current=acq, known_exceptions=known_exc, gate=(arm == 'ROBUST'), seed=order_id * 100 + k)
                if vec is not None:
                    rep, why = register_robust(vec, rec, lib, acq, nver + 1); rec['outcome'] = why
                    if rep is not None:
                        nver += 1
                        if acq is not None: archive.append(acq.cid)
                        acq = rep; known_exc = rec['_exceptions']
                rec = {kk: v for kk, v in rec.items() if not kk.startswith('_')}
            rec['before_task'] = k + 1; acqs.append(rec); acq_cpu += rec['cpu']
        cur = lib + ([acq] if acq else []); names = {r.cid: r.name for r in cur}
        t0 = time.perf_counter(); usable = [r for r in cur if L.admissible(r, task)]
        gain = {r.cid: EP.dl_gain(r, task) for r in usable}; usable = [r for r in usable if gain[r.cid] is not None]
        est = lambda c: (stats.get(c, [0, 0])[0] + 1) / (stats.get(c, [0, 0])[1] + 2)
        order = sorted(usable, key=lambda r: (-est(r.cid), -gain[r.cid], r.cid))
        left = T - (time.perf_counter() - t0); fn, used = (EP.halving(org, task, order, left) if left > 0 else (None, None))
        if fn is not None and time.perf_counter() - t0 > T * (1 + L.LATE_TOLERANCE): fn = None
        entered = [r.cid for r in order]
        for c in entered: stats.setdefault(c, [0, 0])
        if used and used != 'raw':
            stats[used][0] += 1
            for c in entered[:entered.index(used) + 1]: stats[c][1] += 1
        else:
            for c in entered: stats[c][1] += 1
        rows.append({'env': env, 'arm': arm, 'order': order_id, 'k': k, 'task': task['id'], 'valid': fn is not None and L.fits(fn, task['hidden']),
                     'used': names.get(used, used), 'acq': acq.cid if acq else None})
        if life: obs += [v for c in task['cases'] for v in (c['input'], c['output']) if LC._int_vec(v)]
    return rows, {'env': env, 'arm': arm, 'order': order_id, 'acquisitions': acqs, 'acq_cpu': round(acq_cpu, 2), 'archive': archive, 'versions': nver}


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
    rows = [r for rs, _ in res for r in rs]; meta = [m for _, m in res]; half = a.tasks // 2; n2 = half * a.orders
    arms = {'poly': POLY_ARMS, 'null': NULL_ARMS}
    tot = lambda e, arm, h: sum(r['valid'] for r in rows if r['env'] == e and r['arm'] == arm and (r['k'] >= half) == h)
    sh = lambda e, arm, o: sum(r['valid'] for r in rows if r['env'] == e and r['arm'] == arm and r['order'] == o and r['k'] >= half)
    per = {e: {arm: {'first_half': tot(e, arm, False), 'second_half': tot(e, arm, True)} for arm in arms[e]} for e in arms}
    cpu = {f'{m_e}:{m_a}': round(sum(m['acq_cpu'] for m in meta if m['env'] == m_e and m['arm'] == m_a) / a.orders, 1)
           for m_e in arms for m_a in arms[m_e] if m_a in ('EXACT', 'ROBUST', 'ROBUST-NOGATE')}

    def cmp(e, x, y):
        d = per[e][x]['second_half'] - per[e][y]['second_half']
        return {'difference': d, 'above': sum(sh(e, x, o) > sh(e, y, o) for o in range(a.orders)), 'below': sum(sh(e, x, o) < sh(e, y, o) for o in range(a.orders))}
    D1 = cmp('poly', 'ROBUST', 'EXACT'); D1['holds'] = D1['difference'] >= n2 / 10 and D1['above'] > D1['below']
    dn = per['null']['ROBUST']['second_half'] - per['null']['EXACT']['second_half']
    D2 = {'cpu_robust': cpu['null:ROBUST'], 'cpu_exact': cpu['null:EXACT'], 'solve_difference': dn, 'holds': cpu['null:ROBUST'] <= cpu['null:EXACT'] / 10 and abs(dn) <= n2 / 20}
    D3 = cmp('poly', 'ROBUST', 'ROBUST-NOGATE'); D3['holds'] = abs(D3['difference']) <= n2 / 20
    outcomes = {}
    for m in meta:
        for rec in m['acquisitions']: key = f"{m['env']}:{m['arm']}:{rec['outcome']}"; outcomes[key] = outcomes.get(key, 0) + 1
    l13 = {}
    for arm in ('EXACT', 'ROBUST'):
        for o in range(a.orders):
            pos = next((r['k'] for r in rows if r['env'] == 'poly' and r['arm'] == arm and r['order'] == o and r['task'] == 'poly:L13'), None)
            if pos is not None: l13.setdefault(arm, []).append([pos + 1, sh('poly', arm, o)])
    used = {}
    for r in rows:
        if r['valid'] and r['k'] >= half: kk = f"{r['env']}:{r['arm']}"; used.setdefault(kk, {}); u = str(r['used']); u = 'acquired' if u == 'acquired' else u; used[kk][u] = used[kk].get(u, 0) + 1
    summ = {'status': 'robust acquisition in the whole cycle, DEV (29.2)', 'per_arm': per, 'second_half_of': n2, 'D1_robust_beats_exact': D1,
            'D2_learns_when_not_to_learn': D2, 'D3_gate_costs_nothing': D3, 'acquisition_cpu_per_stream': cpu, 'acquisition_outcomes': outcomes,
            'L13_position_and_second_half': l13, 'solved_by_second_half': used, 'wall': round(time.perf_counter() - t0, 1),
            'stamp': pulsar.stamp(19, {'wall_seconds': a.secs, 'acquire_before': ACQ_BEFORE, 'draws': RB.DRAWS})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (out / 'acquisitions.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('stamp', 'solved_by_second_half', 'L13_position_and_second_half')}))


if __name__ == '__main__':
    main()
