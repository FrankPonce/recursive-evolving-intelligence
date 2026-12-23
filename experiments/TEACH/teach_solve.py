"""TEACH step 1: extended-compute self-solving of generated teaching tasks (experiments/TEACH/PREREG.md section 2).

REI (single-shot profile, fresh fork of checkpoint 14, native3) solves every generated task in its own exam() under
escalating v8 work budgets (default 10, 60, 300 reference seconds); a task stops at its first visible fit. The program is
then checked on the task's GENERATED hidden cases (ours, never evaluation material). Rows: one per task.

    python -I experiments/TEACH/teach_solve.py OUT --tasks teach_tasks.jsonl --budgets 10,60,300 --workers 32
"""
import argparse
import json
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))


def worker(widx, cfg, tasks, out_path):
    try:
        import bench_mode as BM
        BM.configure(cfg['backend'])
        from rei import solver
        from rei.solver import Rei, language
        import rei.work as W
        solver.warm_process(1.0)
        rei = Rei(mode='single-shot', taught=False)       # the shipped TEACH store never feeds its own pipeline
        with language(), open(out_path, 'a', encoding='utf-8') as out:
            for t in tasks:
                row = {'id': t['id'], 'family': t['family'], 'params': t['params'], 'worker': widx, 'tries': []}
                for secs in cfg['budgets']:
                    w0 = time.perf_counter(); meter = W.Meter()
                    try:
                        with W.work_mode(meter), rei.exam():
                            r = rei.solve({'cases': t['cases']}, secs)
                        p = r.get('program')
                        fit = p is not None and bool(r['ok'](t['cases']))
                        hid = bool(r['ok'](t['hidden'])) if fit else None
                    except Exception as e:  # noqa: BLE001
                        p, fit, hid, r = None, False, None, {}
                        row['error'] = f'{type(e).__name__}: {e}'[:200]
                    s = meter.solves[-1] if meter.solves else {}
                    row['tries'].append({'secs': secs, 'fit': fit, 'units': s.get('units'),
                                         'wall_s': round(time.perf_counter() - w0, 2)})
                    if fit:
                        row.update(program=p, via=r.get('via'), budget=secs, fit=True, hidden_valid=hid)
                        break
                row.setdefault('fit', False)
                out.write(json.dumps(row) + '\n'); out.flush()
        return {'worker': widx, 'ok': True}
    except BaseException:  # noqa: BLE001
        return {'worker': widx, 'ok': False, 'error': traceback.format_exc()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--tasks', required=True)
    ap.add_argument('--budgets', default='10,60,300'); ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--backend', default='native3'); ap.add_argument('--limit', type=int, default=None)
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tasks = [json.loads(l) for l in open(a.tasks, encoding='utf-8') if l.strip()][:a.limit]
    done = set()
    for f in out.glob('rows-w*.jsonl'):                       # resumable: skip tasks already solved or exhausted
        done |= {json.loads(l)['id'] for l in open(f, encoding='utf-8') if l.strip()}
    todo = [t for t in tasks if t['id'] not in done]
    cfg = {'budgets': [float(b) for b in a.budgets.split(',')], 'backend': a.backend}
    w = max(1, min(a.workers, len(todo) or 1))
    shards = [todo[i::w] for i in range(w)]                   # round-robin: families spread over workers
    t0 = time.time()
    with get_context('spawn').Pool(w) as pool:
        res = pool.starmap(worker, [(i, cfg, shards[i], str(out / f'rows-w{i}.jsonl')) for i in range(w)])
    rows = [json.loads(l) for f in sorted(out.glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]
    by_budget = {}
    for r in rows:
        if r.get('fit'):
            by_budget[str(r['budget'])] = by_budget.get(str(r['budget']), 0) + 1
    summ = {'tasks': len(rows), 'fit': sum(bool(r.get('fit')) for r in rows),
            'hidden_valid': sum(bool(r.get('hidden_valid')) for r in rows), 'by_budget': by_budget,
            'errors': sum('error' in r for r in rows), 'workers': res, 'wall_s': round(time.time() - t0, 1), 'config': cfg}
    with open(out / 'summary.json', 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(summ, indent=1) + '\n')
    print(json.dumps({k: summ[k] for k in ('tasks', 'fit', 'hidden_valid', 'by_budget', 'errors', 'wall_s')}))
    if not all(x['ok'] for x in res):
        print(json.dumps([x for x in res if not x['ok']])[:2000]); sys.exit(1)


if __name__ == '__main__':
    main()
