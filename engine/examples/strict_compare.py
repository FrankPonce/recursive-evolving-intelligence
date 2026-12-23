"""Strict operators against default on Rule et al.'s development tasks (docs/INVENTION_ENGINE.md 37). Sanitized files
only; plain forward search, traced, 10 s; both arms on the same tasks in one run, shuffled together.
Usage: python examples/strict_compare.py OUT [--secs 10] [--workers 12]
"""
import argparse
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar, strict, traces  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
import eh2a_lib as L  # noqa: E402

DEV = ROOT / 'data' / 'rule-sanitized' / 'development'; ORG = ROOT / 'lineage' / 'rei' / 'checkpoints' / '0000-e2a835446dc5fecb.json'


def _init(): pulsar.profile('accelerated'); L.install_null(); L.warm()


def job(a):
    arm, cid, secs = a
    t = json.loads((DEV / f'{cid}.json').read_text()); task = {'cases': t['visible']}
    for k in strict.COUNTS: strict.COUNTS[k] = 0
    try:
        p, e = traces.search(Genesis.load(str(ORG)), task, seconds=secs, strict='strict-v1' if arm == 'STRICT' else None); at = traces.attempt(p, e)
        return {'arm': arm, 'task': cid, 'outcome': at['outcome'], 'hidden_valid': p is not None and L.fits(L.raw_fn(p), t['hidden']) if arm == 'DEFAULT' else _hidden_strict(p, t),
                'generated': at['generated'], 'levels': at['levels_done'], 'pair': at['complementary_pair'], **dict(strict.COUNTS)}
    except Exception as ex:
        return {'arm': arm, 'task': cid, 'outcome': f'error {type(ex).__name__}', 'hidden_valid': False}


def _hidden_strict(p, t):
    if p is None: return False
    from exnihilo.genesis import _ctx
    with _ctx(Genesis().state['substrate']), strict.installed('strict-v1'): return L.fits(L.raw_fn(p), t['hidden'])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=12)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = sorted(p.stem for p in DEV.glob('c*.json')); jobs = [(arm, c, a.secs) for c in ids for arm in ('DEFAULT', 'STRICT')]; random.Random(11).shuffle(jobs)
    with Pool(a.workers, initializer=_init) as p: rows = p.map(job, jobs, chunksize=1)
    S = {}
    for arm in ('DEFAULT', 'STRICT'):
        rs = [r for r in rows if r['arm'] == arm]
        S[arm] = {'tasks': len(rs), 'solved_visible': sum(r['outcome'] == 'solved' for r in rs), 'hidden_valid': sum(r['hidden_valid'] for r in rs),
                  'resource_exhausted': sum('exhausted' in r['outcome'] for r in rs), 'errors': sum(r['outcome'].startswith('error') for r in rs),
                  'median_generated': sorted(r.get('generated', 0) for r in rs)[len(rs) // 2],
                  'type_rejected': sum(r.get('type_rejected', 0) for r in rs), 'resource_rejected': sum(r.get('resource_rejected', 0) for r in rs)}
    d = {r['task']: r for r in rows if r['arm'] == 'DEFAULT'}; s_ = {r['task']: r for r in rows if r['arm'] == 'STRICT'}
    summ = {'status': 'strict-v1 vs default, Rule et al. development tasks (37)', 'per_arm': S,
            'solved_only_default': sorted(c for c in ids if d[c]['outcome'] == 'solved' and s_[c]['outcome'] != 'solved'),
            'solved_only_strict': sorted(c for c in ids if s_[c]['outcome'] == 'solved' and d[c]['outcome'] != 'solved'),
            'stamp': pulsar.stamp(37, {'wall_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
