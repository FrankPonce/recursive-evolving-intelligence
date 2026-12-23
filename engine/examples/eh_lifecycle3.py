"""Representation portfolios and a usefulness-aware gate (design: docs/INVENTION_ENGINE.md 29.4, fixed first). DEV.

Arms (29.3's tasks and orders; acquisition before tasks 6, 11, 16; experience ordering; version-specific records):
  NONE        no acquisition
  ROBUST      29.2's robust single representation with its gate (eh_robust.acquire), the control
  ROBUST-USE  single representation; the gate also re-acquires (excluding bases tried) when the live version is useless
  PORTFOLIO   up to three provisional bases per acquisition, at most three live; usefulness-aware gate
  FULL        oracle in the library (poly)
Useless: every live acquired version entered at least 3 times with (successes + 1) / (entries + 2) < 1/2.

Usage: python examples/eh_lifecycle3.py OUT [--tasks 20] [--orders 16] [--secs 10] [--workers 60]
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
import eh_lifecycle2 as LC2  # noqa: E402
import eh_phases as EP  # noqa: E402
import eh_robust as RB  # noqa: E402
from eh2_oracle import organism  # noqa: E402

POLY_ARMS = ('NONE', 'ROBUST', 'ROBUST-USE', 'PORTFOLIO', 'FULL'); NULL_ARMS = ('ROBUST', 'PORTFOLIO'); LIVE_MAX = 3


def stream_job(a):
    env, arm, order_id, tasks, org, T = a; pulsar.profile('accelerated'); L.warm(); EB.SEARCH = 'exchange'
    lib = LC.library('FULL' if arm == 'FULL' else 'NONE'); stats = {}; rows = []; obs = []; acqs = []; acq_cpu = 0.0
    live = {}; archive = []; tried = set(); known_exc = []; nver = 0; life = arm not in ('NONE', 'FULL')
    est = lambda c: (stats.get(c, [0, 0])[0] + 1) / (stats.get(c, [0, 0])[1] + 2)
    if life: LC.cands(); acq_cpu += LC._CANDS['cpu']
    for k, task in enumerate(tasks):
        if life and k in LC.ACQ_BEFORE:
            latest = live[max(live, key=lambda e: int(e[3:]))] if live else None
            useless = bool(live) and all(stats.get(e, [0, 0])[1] >= 3 and est(e) < 0.5 for e in live)
            if arm == 'ROBUST':
                vec, rec = RB.acquire(obs, LC.cands(), current=latest, known_exceptions=known_exc, gate=True, seed=order_id * 100 + k)
                alts = [(rec['basis'], vec, rec['bits'])] if vec is not None else []
            else:
                alts, rec = RB.acquire_k(obs, LC.cands(), k=LIVE_MAX if arm == 'PORTFOLIO' else 1, current=latest, known_exceptions=known_exc,
                                         exclude=tried, force=(arm in ('ROBUST-USE', 'PORTFOLIO') and useless), seed=order_id * 100 + k)
            rec['useless_before'] = useless; reg = []
            for texts, vec, bits in alts:
                tried.add(RB.basis_key(texts))
                rep, why = LC2.register_robust(vec, {'_inliers': rec['_inliers'], '_exceptions': rec['_exceptions']}, lib + list(live.values()), None, nver + 1)
                if rep is None: reg.append(why); continue
                nver += 1; rep.cid = f'acq{nver}'; rep.name = 'acquired'; reg.append('registered')
                if arm != 'PORTFOLIO' and live: archive += list(live); live = {}
                if len(live) >= LIVE_MAX:
                    worst = min(live, key=lambda e: (est(e), int(e[3:]))); archive.append(worst); live.pop(worst)
                live[rep.cid] = rep
            if alts: known_exc = rec['_exceptions']
            rec = {kk: v for kk, v in rec.items() if not kk.startswith('_')}; rec['registration'] = reg; rec['before_task'] = k + 1
            acqs.append(rec); acq_cpu += rec['cpu']
        cur = lib + list(live.values()); names = {r.cid: r.name for r in cur}
        t0 = time.perf_counter(); usable = [r for r in cur if L.admissible(r, task)]
        gain = {r.cid: EP.dl_gain(r, task) for r in usable}; usable = [r for r in usable if gain[r.cid] is not None]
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
                     'used': names.get(used, used), 'live': len(live)})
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
    cpu = {f"{m_e}:{m_a}": round(sum(m['acq_cpu'] for m in meta if m['env'] == m_e and m['arm'] == m_a) / a.orders, 1) for m_e in arms for m_a in arms[m_e] if m_a not in ('NONE', 'FULL')}

    def cmp(e, x, y):
        d = per[e][x]['second_half'] - per[e][y]['second_half']
        return {'difference': d, 'above': sum(sh(e, x, o) > sh(e, y, o) for o in range(a.orders)), 'below': sum(sh(e, x, o) < sh(e, y, o) for o in range(a.orders))}
    P1 = cmp('poly', 'PORTFOLIO', 'ROBUST'); P1['holds'] = P1['difference'] >= n2 / 10 and P1['above'] > P1['below']
    P2 = cmp('poly', 'ROBUST-USE', 'ROBUST')
    dn = per['null']['PORTFOLIO']['second_half'] - per['null']['ROBUST']['second_half']
    P3 = {'cpu_portfolio': cpu['null:PORTFOLIO'], 'cpu_robust': cpu['null:ROBUST'], 'solve_difference': dn,
          'holds': cpu['null:PORTFOLIO'] <= 2 * max(cpu['null:ROBUST'], 1.0) and abs(dn) <= n2 / 20}
    outcomes = {}; forced = {}
    for m in meta:
        for rec in m['acquisitions']:
            key = f"{m['env']}:{m['arm']}:{rec['outcome']}"; outcomes[key] = outcomes.get(key, 0) + 1
            if rec.get('forced'): forced[f"{m['env']}:{m['arm']}"] = forced.get(f"{m['env']}:{m['arm']}", 0) + 1
    used = {}
    for r in rows:
        if r['valid'] and r['k'] >= half: kk = f"{r['env']}:{r['arm']}"; used.setdefault(kk, {}); used[kk][str(r['used'])] = used[kk].get(str(r['used']), 0) + 1
    summ = {'status': 'representation portfolios and a usefulness-aware gate, DEV (29.4)', 'per_arm': per, 'second_half_of': n2, 'P1_portfolio_beats_robust': P1,
            'P2_use_gate_alone': P2, 'P3_null_cost': P3, 'acquisition_cpu_per_stream': cpu, 'acquisition_outcomes': outcomes, 'usefulness_triggered': forced,
            'mean_versions_per_stream': {f"{m_e}:{m_a}": round(sum(m['versions'] for m in meta if m['env'] == m_e and m['arm'] == m_a) / a.orders, 2) for m_e in arms for m_a in arms[m_e]},
            'solved_by_second_half': used, 'wall': round(time.perf_counter() - t0, 1), 'stamp': pulsar.stamp(19, {'wall_seconds': a.secs, 'live_max': LIVE_MAX})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (out / 'acquisitions.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('stamp', 'solved_by_second_half')}))


if __name__ == '__main__':
    main()
