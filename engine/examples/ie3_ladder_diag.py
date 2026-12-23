"""REACH-1B diagnostics after the first judging run (development; the judged worlds become development material here).

Questions (Astra, 2026-12-04), answered with deterministic counts and no change to the ladder engine:
  D1  Why do ORACLE stones reach fewer targets than DL at the small budget?  Read from the recorded rows: the cost at
      which the oracle library reaches each reference inside one construction.
  D2  Where a useful stone was kept and the target still not reached: is it the budget of the last round, the other
      stones in the library (branching), or stones that are still missing?  For every DL miss at 12,000:
        A  the final library, one construction with the whole 12,000 steps   (possession, given time)
        B  only the kept stones that are useful for this environment, 12,000  (the same without the other stones)
        C  the oracle library, cost read from the recorded rows               (what a complete library costs)
      The DL lineage of every world is re-run first to recover the kept stones as specs; its rows must equal the
      recorded rows (a reproduction check).

  python examples/ie3_ladder_diag.py RUN_DIR OUT_DIR [--workers 16]
"""
import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ie3_ladder as L  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT = 12000


def reach_cost(env, lib, cap):
    cands, rep = L.measure(env, lib, cap, False); target = R.bits(env['zs'][:R.N_ACQ])
    ref = next((c for c in cands if c['dl'] == target and L.is_reference(env, c['spec'])), None)
    return (ref['cost'] if ref else None), rep['used'], (len(ref['spec']) if ref else None), (ref['depth'] if ref else None)


def lineage(a):
    w, batch = a; pulsar.profile(pulsar.dev_default())
    u = L.unit((batch, 'DL', BT, 7919 * w + 31 * BT + sum(map(ord, 'DL')), None))
    return w, u


def probe(a):
    env, stones, tag = a; pulsar.profile(pulsar.dev_default())
    cost, used, steps, moves = reach_cost(env, R.macros(stones), BT)
    return env['name'], tag, {'cost': cost, 'used': used, 'steps': steps, 'moves': moves, 'stones': len(stones)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('run'); ap.add_argument('out'); ap.add_argument('--workers', type=int, default=16); a = ap.parse_args()
    run = Path(a.run); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    summ = json.loads((run / 'summary.json').read_text()); rows = json.loads((run / 'rows.json').read_text()); worlds = summ['worlds']
    rec = {(r['env'], r['arm'], r['budget']): r for r in rows if r['batch'] == 'world'}
    # D1: oracle costs inside one construction (round 1 of the 12,000 lineage has 4,000 steps and the full oracle library)
    oc = {e: r['reference']['cost'] for (e, arm, b), r in rec.items() if arm == 'ORACLE' and b == BT and r['reached']}
    d1 = {'oracle_reference_cost_within': {str(c): sum(v <= c for v in oc.values()) for c in (250, 500, 1000, 2000, 3000, 4000)}, 'targets': len(oc),
          'round_share_at_3000': 1000, 'round_share_at_12000': 4000,
          'reached_round_at_3000': {arm: {str(k): sum(1 for (e, a2, b), r in rec.items() if a2 == arm and b == 3000 and r['reached'] and r['reference'].get('round') == k) for k in (1, 2, 3)}
                                    for arm in ('ORACLE', 'DL', 'DV')},
          'reached_round_at_12000': {arm: {str(k): sum(1 for (e, a2, b), r in rec.items() if a2 == arm and b == BT and r['reached'] and r['reference'].get('round') == k) for k in (1, 2, 3)}
                                     for arm in ('ORACLE', 'DL', 'DV')}}
    pulsar.profile(pulsar.dev_default())
    with Pool(a.workers) as pool:
        Ws = [W for W in pool.map(R.world, worlds) if W is not None]
        batches = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}
        lin = dict(pool.map(lineage, [(w, batches[w]) for w in batches], chunksize=1))
        same = all(rec[(r['env'], 'DL', BT)]['reached'] == r['reached'] and rec[(r['env'], 'DL', BT)]['why'] == r['why'] and rec[(r['env'], 'DL', BT)]['spent'] == r['spent']
                   for u in lin.values() for r in u['rows'])
        jobs = []; meta = {}
        for w, u in lin.items():
            stones = [s for rd in u['kept'] for s in rd]; envs = {e['name']: e for e in batches[w]}
            for r in u['rows']:
                if r['reached']: continue
                e = envs[r['env']]; mine = [s['spec'] for s in stones if r['env'] in s['useful_for']]
                meta[r['env']] = {'world': w, 'why': r['why'], 'stages': len(e['stages']) - 1, 'kept': len(stones), 'kept_useful': len(mine),
                                  'kept_useful_text': [s['text'] for s in stones if r['env'] in s['useful_for']], 'oracle_cost': oc.get(r['env'])}
                jobs.append((e, [s['spec'] for s in stones], 'A')); jobs.append((e, mine, 'B'))
        for name, tag, res in pool.map(probe, jobs, chunksize=1): meta[name][tag] = res
    def cls(m):
        if m['kept_useful'] == 0: return 'no useful stone kept'
        if m['A']['cost'] is not None: return 'reached with the whole budget in one construction (budget of the last round)'
        if m['B']['cost'] is not None: return 'reached only without the other stones (branching)'
        return 'not reached even alone at 12,000 (stones still missing, or too deep)'
    count = {}
    for m in meta.values(): m['class'] = cls(m); count[m['class']] = count.get(m['class'], 0) + 1
    res = {'status': 'REACH-1B diagnostics; deterministic counts; development (the judged worlds are development material from here on)', 'run': str(run).replace('\\', '/'),
           'worlds': worlds, 'dl_lineage_reproduces_recorded_rows': same, 'D1': d1, 'D2': {'misses': len(meta), 'classes': count,
           'A_cost': sorted(m['A']['cost'] for m in meta.values() if m['A']['cost'] is not None), 'B_cost': sorted(m['B']['cost'] for m in meta.values() if m['B']['cost'] is not None)},
           'stamp': pulsar.stamp(worlds[0], BT)}
    (out / 'diag.json').write_text(json.dumps(res, indent=1)); (out / 'misses.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: res[k] for k in ('dl_lineage_reproduces_recorded_rows', 'D1', 'D2')}, indent=1))


if __name__ == '__main__':
    main()
