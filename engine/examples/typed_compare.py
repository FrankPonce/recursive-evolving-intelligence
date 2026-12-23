"""S1/S2 on Rule et al.'s development tasks (docs/INVENTION_ENGINE.md 34.1). Sanitized files only; arms in one shuffled
run, 10 s each: STRICT (control: strict-v1, plain), TYPED (row operators + fine-kind pruning + strict),
TYPED-NOPRUNE (row operators + strict, no pruning). Whole outputs on the 24 hidden examples.
Usage: python examples/typed_compare.py OUT [--secs 10] [--workers 12]
"""
import argparse
import json
import random
import sys
import time
import tracemalloc
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar, strict, traces, typed  # noqa: E402
from exnihilo.genesis import Genesis, _ctx  # noqa: E402
import eh2a_lib as L  # noqa: E402

DEV = ROOT / 'data' / 'rule-sanitized' / 'development'; ORG = ROOT / 'lineage' / 'rei' / 'checkpoints' / '0000-e2a835446dc5fecb.json'
ARMS = ('STRICT', 'TYPED', 'TYPED-NOPRUNE')    # --arms selects; 'TYPED-V2' = S1 + S2-v2 (34.3); 'TYPED-FOLDS' = TYPED-V2 + folds (45)


def _init(): pulsar.profile('accelerated'); L.install_null(); L.warm()


def job(a):
    arm, cid, secs = a
    t = json.loads((DEV / f'{cid}.json').read_text()); task = {'cases': t['visible']}; g = Genesis.load(str(ORG))
    for k in strict.COUNTS: strict.COUNTS[k] = 0
    typed.COUNTS['skipped_constructions'] = 0
    try:
        if arm == 'STRICT': p, e = traces.search(g, task, seconds=secs, strict='strict-v1')
        else: p, e = typed.search_typed(g, task, seconds=secs, prune=(arm in ('TYPED', 'TYPED-V2', 'TYPED-FOLDS')), s2='v2' if arm in ('TYPED-V2', 'TYPED-FOLDS') else 'v1', folds=(arm == 'TYPED-FOLDS'))
        from exnihilo import folds
        with _ctx(g.state['substrate']), typed.installed(), folds.installed(), strict.installed():
            hid = p is not None and L.fits(L.raw_fn(p), t['hidden'])
        return {'arm': arm, 'task': cid, 'solved': p is not None, 'hidden_valid': hid, 'generated': e.generated, 'levels': e.done,
                'exhausted': getattr(e, 'exhausted', None), 'program': p, 'skipped': typed.COUNTS['skipped_constructions'], **dict(strict.COUNTS)}
    except Exception as ex:
        return {'arm': arm, 'task': cid, 'error': type(ex).__name__, 'solved': False, 'hidden_valid': False}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--arms', default=','.join(ARMS)); a = ap.parse_args(); arms = tuple(a.arms.split(',')); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = sorted(p.stem for p in DEV.glob('c*.json')); jobs = [(arm, c, a.secs) for c in ids for arm in arms]; random.Random(12).shuffle(jobs)
    with Pool(a.workers, initializer=_init) as p: rows = p.map(job, jobs, chunksize=1)
    S = {}
    for arm in arms:
        rs = [r for r in rows if r['arm'] == arm]
        S[arm] = {'solved_visible': sum(r['solved'] for r in rs), 'hidden_valid': sum(r['hidden_valid'] for r in rs), 'errors': sum('error' in r for r in rs),
                  'median_generated': sorted(r.get('generated', 0) for r in rs)[len(rs) // 2], 'median_levels': sorted(r.get('levels', 0) for r in rs)[len(rs) // 2],
                  'skipped_constructions': sum(r.get('skipped', 0) for r in rs), 'type_rejected': sum(r.get('type_rejected', 0) for r in rs),
                  'resource_rejected': sum(r.get('resource_rejected', 0) for r in rs)}
    hv = {arm: {r['task'] for r in rows if r['arm'] == arm and r['hidden_valid']} for arm in arms}
    summ = {'status': 'S1/S2 on Rule et al. development tasks (34.1)', 'per_arm': S,
            'only_vs_strict': {arm: sorted(hv[arm] - hv.get('STRICT', set())) for arm in arms if arm != 'STRICT'}, 'strict_only': {arm: sorted(hv.get('STRICT', set()) - hv[arm]) for arm in arms if arm != 'STRICT'},
            'row_pool_cost_s': typed.ROW_POOL_COST, 'stamp': pulsar.stamp(34, {'wall_seconds': a.secs})}
    summ['row_pool_cost_s'] = {str(k): round(v, 3) for k, v in typed.ROW_POOL_COST.items()}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
