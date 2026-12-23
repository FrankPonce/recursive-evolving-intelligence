"""P3 VERIFIER data: REI's own hypotheses on GENERATED tasks, labeled by held-out cases (hard negatives = visible fits
that fail a held-out case). Generated material only (experiments/VERIFIER/families.py); no benchmark file is opened.

Per task: REI solves the VISIBLE cases in the single-shot profile with the VERIFIER extra and no model, so MULTIHYP
collects alternatives and selects with its own Occam score (the data does not depend on any verifier). Every hypothesis
of the selection is captured with its verifier features, then executed on the held-out cases for its label.

    python -I experiments/VERIFIER/gen.py OUT --n 2000 [--start 0] [--budget work:10] [--backend native3] [--workers 2]
Rows: OUT/rows-w<i>.jsonl, one per task: id, family, split, n_vis, found, via, abstained, hyps [{program, via,
incumbent, features, label, fits_visible}], units, wall_s. OUT/meta.json records the configuration.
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
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
FORBIDDEN = ('data/dev', 'data\\dev', 'data/ext3', 'data\\ext3', 'SM-0', 'automata-eval')


def run_worker(args):
    widx, tasks, cfg, out = args
    path = Path(out) / f'rows-w{widx}.jsonl'
    try:
        import bench_mode as BM
        BM.configure(cfg['backend'])
        from rei import solver, verifier
        from rei.solver import Rei, language
        from exnihilo.cosmos import dump
        import rei.work as W
        verifier.MODEL_PATH = Path('__no_model__')               # data must not depend on any verifier
        solver.warm_process(1.0)
        rei = Rei(mode='single-shot', ss_extras=('VERIFIER',))
        kind, secs = cfg['budget']
        with language(), open(path, 'a', encoding='utf-8') as f:
            for t in tasks:
                row = {'id': t['id'], 'family': t['family'], 'split': t['split'], 'kind': t['kind'], 'n_vis': len(t['cases'])}
                verifier.CAPTURE = []
                w0 = time.perf_counter()
                try:
                    if kind == 'work':
                        meter = W.Meter()
                        with W.work_mode(meter), rei.exam():
                            r = rei.solve({'cases': t['cases']}, secs)
                        row['units'] = meter.solves[-1].get('units') if meter.solves else None
                    else:
                        with rei.exam():
                            r = rei.solve({'cases': t['cases']}, secs)
                    row.update(found=r.get('program') is not None, via=r.get('via'), abstained=r.get('abstained'))
                    if r.get('program') is not None:
                        row['final_label'] = bool(r['ok'](t['heldout']))
                    hyps = []
                    from rei import defaults as D
                    lab = D.solve_ctx(rei)          # the profile's scoped operators (CONST-1 literals) for execution
                    lab.__enter__()
                    for cap in verifier.CAPTURE[-1:]:                    # the outermost solve's selection
                        for h, feats in zip(cap['hyps'], cap['features']):
                            def ok(cases, run=h['run']):
                                try:
                                    return all(dump(run(c['input'])) == dump(c['output']) for c in cases)
                                except Exception:  # noqa: BLE001
                                    return False
                            hyps.append({'program': dump(h['program']), 'via': h['via'], 'incumbent': h['incumbent'],
                                         'features': [round(v, 6) for v in feats], 'fits_visible': ok(t['cases']),
                                         'label': ok(t['heldout'])})
                    lab.__exit__(None, None, None)
                    row['hyps'] = hyps
                    row['feature_version'] = verifier.FEATURE_VERSION
                except Exception as e:  # noqa: BLE001
                    row.update(error=f'{type(e).__name__}: {e}', found=False)
                finally:
                    verifier.CAPTURE = None
                row['wall_s'] = round(time.perf_counter() - w0, 3)
                f.write(json.dumps(row) + '\n'); f.flush()
        return {'worker': widx, 'tasks': len(tasks)}
    except BaseException:  # noqa: BLE001
        return {'worker': widx, 'error': traceback.format_exc()[-2000:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--n', type=int, default=200); ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--budget', default='work:10'); ap.add_argument('--backend', default='native3')
    ap.add_argument('--workers', type=int, default=1)
    a = ap.parse_args()
    if any(s in str(Path(a.out).resolve()) for s in FORBIDDEN):
        sys.exit('refusing an output path inside evaluation material')
    import families
    kind, secs = a.budget.split(':')
    cfg = {'budget': (kind, float(secs)), 'backend': a.backend}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tasks = families.tasks(a.n, a.start)
    (out / 'meta.json').write_text(json.dumps({'n': a.n, 'start': a.start, 'budget': a.budget, 'backend': a.backend,
                                               'workers': a.workers, 'families_seed_rule': 'verifier-<seed>'}, indent=1),
                                   encoding='utf-8')
    chunks = [(i, tasks[i::a.workers], cfg, str(out)) for i in range(a.workers)]
    t0 = time.time()
    if a.workers == 1:
        res = [run_worker(chunks[0])]
    else:
        with get_context('spawn').Pool(a.workers) as pool:
            res = pool.map(run_worker, chunks)
    for r in res:
        if 'error' in r:
            print('WORKER ERROR', r['worker'], r['error'])
    print(json.dumps({'tasks': len(tasks), 'minutes': round((time.time() - t0) / 60, 2), 'workers': res}))
    if any('error' in r for r in res):
        sys.exit(1)


if __name__ == '__main__':
    main()
