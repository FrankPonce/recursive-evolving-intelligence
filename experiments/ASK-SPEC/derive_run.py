"""ASK-SPEC runner (PLAN.md): derive specs for the missing piece of every failed dev592 task, in its own processes, after
the solve run. Reads the base rows (failed = not hidden-valid) and the tasks' VISIBLE cases only; hidden cases are
never passed to rei.specgap.

    python3 -I experiments/ASK-SPEC/derive_run.py BASE_DIR --io-dir DIR --io-glob GLOB --out DIR [--workers N] [--limit N]
      -> DIR/summary.jsonl   per failed task: id and counts only (committable)
         DIR/specs.jsonl     per failed task: the counted specs with their values (task-derived: for the custodian,
                             never committed)
         DIR/aggregate.json  counts only (committable)
"""
import argparse
import collections
import glob
import json
import sys
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARM = 'NEW+ALL+M2r+W2'


def failed_ids(base_dir):
    out = []
    for f in sorted(glob.glob(str(Path(base_dir) / 'rows-w*.jsonl'))):
        for l in Path(f).read_text(encoding='utf-8').splitlines():
            if l.strip():
                r = json.loads(l)
                if r.get('arm') == ARM and not (r.get('found') and r.get('hidden_kernel')):
                    out.append(r['id'])
    return sorted(set(out))


_REI = [None]


def _init():
    sys.path.insert(0, str(ROOT))
    from rei import backend, solver
    backend.apply_default()
    _REI[0] = solver.Rei(mode='single-shot')


def _one(job):
    tid, cases = job
    from rei import solver, specgap
    try:
        with solver.language():
            counts, specs = specgap.for_task(_REI[0], {'cases': cases})
        return tid, counts, specs, None
    except Exception as e:  # noqa: BLE001
        return tid, None, [], f'{type(e).__name__}'


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('base'); ap.add_argument('--io-dir', required=True); ap.add_argument('--io-glob', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--workers', type=int, default=2); ap.add_argument('--limit', type=int)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
    import bench_mode
    tasks = {t['id']: t for t in bench_mode.load_tasks(argparse.Namespace(tasks=None, io_dir=a.io_dir, io_glob=a.io_glob, sessions=''))}
    ids = failed_ids(a.base)
    if a.limit:
        ids = ids[:a.limit]
    jobs = [(i, [{'input': c['input'], 'output': c['output']} for c in tasks[i]['cases']]) for i in ids]   # visible only
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with get_context('spawn').Pool(a.workers, initializer=_init) as pool, \
            open(out / 'summary.jsonl', 'w', encoding='utf-8') as fs, open(out / 'specs.jsonl', 'w', encoding='utf-8') as fp:
        res = sorted(pool.map(_one, jobs, chunksize=1), key=lambda r: r[0])
        for tid, counts, specs, err in res:
            fs.write(json.dumps({'id': tid, 'counts': counts, 'error': err}) + '\n')
            fp.write(json.dumps({'id': tid, 'specs': specs}) + '\n')
    ok = [r for r in res if r[1] is not None]
    fam = collections.defaultdict(lambda: [0, 0])
    for tid, c, _, _ in ok:
        f = fam[tid.split(':')[0][:2]]; f[0] += 1; f[1] += c['counted'] > 0
    agg = {'failed': len(ids), 'derived': len(ok), 'errors': len(res) - len(ok),
           'with_counted_spec': sum(c['counted'] > 0 for _, c, _, _ in ok),
           'with_owned_spec_only': sum(c['counted'] == 0 and c['owned'] > 0 for _, c, _, _ in ok),
           'with_counted_by_kind': {k: sum(c[f'counted_{k}'] > 0 for _, c, _, _ in ok) for k in ('map', 'filter', 'branch')},
           'with_owned_by_kind': {k: sum(c[f'owned_{k}'] > 0 for _, c, _, _ in ok) for k in ('map', 'filter', 'branch')},
           'by_family': {k: {'tasks': v[0], 'with_counted_spec': v[1]} for k, v in sorted(fam.items())},
           'mean_pool': round(sum(c['pool'] for _, c, _, _ in ok) / max(1, len(ok)), 1)}
    (out / 'aggregate.json').write_text(json.dumps(agg, indent=1), encoding='utf-8')
    print(json.dumps(agg))


if __name__ == '__main__':
    main(sys.argv[1:])
