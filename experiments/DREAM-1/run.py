"""DREAM-1 batch runner: one replay/dream batch per (source, seed), at most --workers processes, then a summary.

Sources (read-only):
  lineage        REI's living lineage HEAD (lineage/rei; a persistent Rei that is never committed)
  <dir>          another lineage directory
  <file.pkl>     a pickled REI object (for example the end state of a development cascade); refused under sealed paths
Output: OUT/<source-tag>-s<seed>/{records.jsonl, manifest.json}, OUT/ledger.jsonl, OUT/summary.json.
`--det` reruns the first (source, seed) in a fresh process and requires byte-identical records and manifest.

  python -I experiments/DREAM-1/run.py OUT --source lineage --seeds 0-3 --dreams 20000 --depth3 --workers 2
"""
import argparse
import hashlib
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SEALED = ('automata-eval', 'sealed', 'custodian', 'held-out', 'heldout')


def _seeds(s):
    out = []
    for part in s.split(','):
        a, _, b = part.partition('-')
        out += list(range(int(a), int(b) + 1)) if b else [int(a)]
    return out


def _tag(source):
    if source == 'lineage':
        return 'lineage'
    return Path(source).stem.replace(' ', '_')[:40] + '-' + hashlib.sha256(source.encode()).hexdigest()[:6]


def job(args):
    source, seed, out, cfgd, note = args
    from rei import replay
    if any(w in str(source).replace('\\', '/').lower() for w in SEALED):
        raise PermissionError(f'refusing a sealed or custodian source: {source}')
    if source == 'lineage':
        from rei.solver import Rei, LIVING
        rei = Rei(persistent=True, lineage=str(LIVING))
    else:
        rei = replay.load_rei(source)
    cfg = replay.Config(seed=seed, **cfgd)
    t = time.perf_counter()
    man = replay.generate(rei, cfg=cfg, out_dir=out, force=True, note=note)
    return {'source': source, 'seed': seed, 'path': out, 'batch': man['batch'], 'records': man['records'],
            'by_kind': man['by_kind'], 'families': man['families'], 'rejects': man['rejects'], 'work': man['work'],
            'manifest_sha256': man['manifest_sha256'], 'files': man['files'],
            'source_fingerprint': man['source_fingerprint'], 'wall': round(time.perf_counter() - t, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--source', action='append', default=None)
    ap.add_argument('--seeds', default='0')
    ap.add_argument('--dreams', type=int, default=2000)
    ap.add_argument('--depth3', action='store_true')
    ap.add_argument('--n-probe', type=int, default=24)
    ap.add_argument('--n-examples', type=int, default=8)
    ap.add_argument('--provenance', default='acquired', help='comma list: acquired,taught,transferred')
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--det', action='store_true')
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    sources = a.source or ['lineage']
    cfgd = {'dreams': a.dreams, 'depth3': a.depth3, 'n_probe': a.n_probe, 'n_examples': a.n_examples,
            'provenance': tuple(a.provenance.split(','))}
    jobs = [(s, k, str(out / f'{_tag(s)}-s{k}'), cfgd, f'run.py source={_tag(s)} seed={k}')
            for s in sources for k in _seeds(a.seeds)]
    t = time.perf_counter()
    ctx = mp.get_context('spawn')
    with ctx.Pool(max(1, min(a.workers, len(jobs)))) as pool:
        rows = pool.map(job, jobs, chunksize=1)
    det = None
    if a.det:
        s, k, p, c, n = jobs[0]
        with ctx.Pool(1) as pool:
            again = pool.map(job, [(s, k, p + '-det', c, n)])[0]
        det = {'identical_records': again['files'] == rows[0]['files'],
               'identical_manifest': again['manifest_sha256'] == rows[0]['manifest_sha256']}
    tot = {'records': sum(r['records'] for r in rows), 'executions': sum(r['work']['executions'] for r in rows),
           'nodes': sum(r['work']['nodes'] for r in rows)}
    for r in rows:
        for k, v in r['by_kind'].items():
            tot[k] = tot.get(k, 0) + v
    summary = {'schema': 'dream1-run-summary-v1', 'jobs': rows, 'total': tot, 'det': det,
               'wall_seconds': round(time.perf_counter() - t, 2), 'config': cfgd}
    with open(out / 'summary.json', 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    print(json.dumps({'total': tot, 'det': det, 'wall_seconds': summary['wall_seconds'], 'jobs': len(rows)}))
    if det is not None and not all(det.values()):
        sys.exit(2)


if __name__ == '__main__':
    main()
