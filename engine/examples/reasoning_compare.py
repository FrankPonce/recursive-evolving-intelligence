"""Peers and plans through the shared interface on Rule et al.'s development tasks (docs/INVENTION_ENGINE.md 40).
Arms (one shuffled run, 10 s per task): SCHEDULED (scheduled-v1 alone), TYPED (typed-v1 alone), SPLIT (scheduled 0.5 then
typed 0.5: the fixed-allocation baseline for S4). Reports solves on hidden examples, CPU per task, candidates per CPU
second, and (on a 10-task subset, traced memory slows search) peak memory.
Usage: python examples/reasoning_compare.py OUT [--secs 10] [--workers 12]
"""
import argparse
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar, reasoning  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
import eh2a_lib as L  # noqa: E402

DEV = ROOT / 'data' / 'rule-sanitized' / 'development'; ORG = ROOT / 'lineage' / 'rei' / 'checkpoints' / '0000-e2a835446dc5fecb.json'
PLANS = {'SCHEDULED': (('scheduled-v1', 1.0),), 'TYPED': (('typed-v1', 1.0),), 'SPLIT': (('scheduled-v1', 0.5), ('typed-v1', 0.5)),
         'SCHEDULED-TYPED': (('scheduled-typed-v1', 1.0),),   # section 41; --arms selects
         'HEUR': (('typed-v1', 0.5), ('scheduled-v1', 0.5)), 'COMPETE': (('scheduled-v1', 0.5), ('typed-v1', 0.5))}   # section 42
MODES = {'COMPETE': 'compete'}


def _init():
    pulsar.profile('accelerated'); L.install_null(); L.warm()
    reasoning.solve(Genesis.load(str(ORG)), {'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3]}]}, 2.0, plan=PLANS['SPLIT'])   # warm-up


def job(a):
    arm, cid, secs, mem = a
    t = json.loads((DEV / f'{cid}.json').read_text()); g = Genesis.load(str(ORG))
    r = reasoning.solve(g, {'cases': t['visible']}, secs, plan=PLANS[arm], measure_memory=mem, mode=MODES.get(arm, 'first'))
    hid = r['executor'] is not None and L.fits(r['executor'], t['hidden'])
    gen = sum((x['info'] or {}).get('generated') or 0 for x in r['attempts'])
    how = next(((x['info'] or {}).get('how') for x in r['attempts'] if x['fits_visible']), None)
    return {'arm': arm, 'task': cid, 'mem_run': mem, 'solved_by': r['peer'], 'hidden_valid': hid, 'generated': gen, 'how': how, 'overfit': r['program'] is not None and not hid, 'kept': r.get('kept'), 'disagree': r.get('disagree'),
            'cpu': round(sum(x['cost']['cpu'] for x in r['attempts']), 3), 'peak_mb': max([x['cost']['peak_mb'] or 0 for x in r['attempts']] or [0])}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--arms', default=','.join(PLANS)); ap.add_argument('--no-memory', action='store_true'); a = ap.parse_args(); arms = a.arms.split(','); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = sorted(p.stem for p in DEV.glob('c*.json'))
    jobs = [(arm, c, a.secs, False) for c in ids for arm in arms] + ([] if a.no_memory else [(arm, c, a.secs, True) for c in ids[:10] for arm in ('SCHEDULED', 'TYPED') if arm in arms])
    random.Random(13).shuffle(jobs)
    with Pool(a.workers, initializer=_init) as p: rows = p.map(job, jobs, chunksize=1)
    S = {}
    for arm in arms:
        rs = [r for r in rows if r['arm'] == arm and not r['mem_run']]; ms = [r for r in rows if r['arm'] == arm and r['mem_run']]
        cpu = sum(r['cpu'] for r in rs); gen = sum(r['generated'] for r in rs)
        S[arm] = {'hidden_valid': sum(r['hidden_valid'] for r in rs), 'overfits': sum(r['overfit'] for r in rs), 'by_backward': sum(r['how'] == 'backward' for r in rs),
                  'disagreements': sum(bool(r.get('disagree')) for r in rs), 'disagreements_on_overfits': sum(bool(r.get('disagree')) and r['overfit'] for r in rs),
                  'solved_by': {k: sum(r['solved_by'] == k for r in rs) for k in reasoning.PEERS},
                  'cpu_per_task': round(cpu / len(rs), 2), 'candidates_per_cpu_second': round(gen / max(cpu, 1e-9)),
                  'median_peak_mb_subset': sorted(r['peak_mb'] for r in ms)[len(ms) // 2] if ms else None}
    hv = {arm: {r['task'] for r in rows if r['arm'] == arm and not r['mem_run'] and r['hidden_valid']} for arm in arms}
    summ = {'status': 'peers and plans through the reasoning interface, Rule et al. development tasks (40)', 'per_arm': S,
            'solved_sets': {arm: sorted(v) for arm, v in hv.items()},
            'stamp': pulsar.stamp(40, {'wall_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
