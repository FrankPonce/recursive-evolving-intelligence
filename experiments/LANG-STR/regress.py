"""LANG-STR regression check on the integer-list dev screen (592 tasks, data/dev/S*-io.json): LANG_STR off vs on.

Every task is solved in its own Rei.exam() from the same fixed pre-task state (a new REI per worker: checkpoint-14 fork,
preloaded memory corpus, empty library), with a fresh work meter (rei/work.py, accounting recorded) at the same
allowance, Python reference backend. Hidden cases are judged after the solve, outside the allowance. Arms:
  OFF  rei.solver.LANG_STR = False (the default)
  ON   rei.solver.LANG_STR = True  (type-directed: integer tasks without a packing record install nothing)
Pass criteria (docs/research/lang-str-design.md 4): OFF unchanged (here: OFF == ON program by program, which is
stronger), ON no worse than -2 hidden-valid.

    python -I experiments/LANG-STR/regress.py OUT_DIR --io DIR [--secs 10] [--stride 1] [--workers 2] [--arms OFF,ON]
    python -I experiments/LANG-STR/regress.py OUT_DIR --summarize
Development material only.
"""
import argparse, glob, json, os, sys, time, traceback
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def load_tasks(io, stride):
    out = []
    for f in sorted(glob.glob(str(Path(io) / 'S*-io.json'))):
        s = Path(f).name.split('-')[0]
        for t in json.load(open(f, encoding='utf-8'))['tasks']:
            out.append((s, t))
    return out[::stride]


def worker(widx, arms, items, secs, out_path):
    try:
        from rei import engine  # noqa: F401
        from rei import solver, work as W, lang_str
        from rei.solver import Rei, language, warm_process
        from exnihilo.cosmos import dump
        solver.BIDIR_ENUMERATOR = None; W.NATIVE_EXEC = False; W.MEMO_CONCEPTS = False      # Python reference
        warm_process(1.0)
        rei = Rei()
        with open(out_path, 'a', encoding='utf-8') as f, language():
            rei._load_memory()
            for arm in arms:
                solver.LANG_STR = (arm == 'ON')
                for s, t in items:
                    meter = W.Meter(); st0 = dict(lang_str.STATS)
                    w0, c0 = time.perf_counter(), time.process_time()
                    with W.work_mode(meter), rei.exam():
                        r = rei.solve({'cases': t['cases']}, secs)
                    rec = meter.solves[-1] if meter.solves else {}
                    p = r.get('program')
                    row = {'arm': arm, 'session': s, 'id': t['id'], 'level': t['level'], 'via': r.get('via'),
                           'program': dump(p) if p is not None else None,
                           'visible': bool(p is not None and r['ok'](t['cases'])),
                           'hidden': bool(p is not None and r['ok'](t['hidden'])),
                           'units': rec.get('units'), 'allowance_units': rec.get('allowance_units'),
                           'accepted': rec.get('accepted'), 'exhausted': rec.get('exhausted'),
                           'layer_activations': {k: lang_str.STATS[k] - st0.get(k, 0) for k in lang_str.STATS},
                           'wall_s': round(time.perf_counter() - w0, 3), 'cpu_s': round(time.process_time() - c0, 3)}
                    f.write(json.dumps(row) + '\n'); f.flush()
                solver.LANG_STR = False
    except BaseException:  # noqa: BLE001
        Path(str(out_path) + '.error').write_text(traceback.format_exc())
        raise


def summarize(out):
    rows = [json.loads(l) for f in sorted(Path(out).glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]
    by = {}
    for r in rows: by.setdefault(r['arm'], {})[(r['session'], r['id'])] = r
    s = {'rows': len(rows), 'arms': {a: {'n': len(v), 'hidden': sum(x['hidden'] for x in v.values()),
                                         'visible': sum(x['visible'] for x in v.values()),
                                         'layer_active': sum(any(x['layer_activations'][k] for k in ('string_tasks', 'packed_tasks')) for x in v.values())}
                                     for a, v in sorted(by.items())}}
    if 'OFF' in by and 'ON' in by:
        common = set(by['OFF']) & set(by['ON'])
        diff = sorted(k for k in common if (by['OFF'][k]['program'], by['OFF'][k]['units']) != (by['ON'][k]['program'], by['ON'][k]['units']))
        s['identity'] = {'common': len(common), 'differing_program_or_units': len(diff), 'examples': [list(k) for k in diff[:10]]}
        s['hidden_delta_on_minus_off'] = sum(by['ON'][k]['hidden'] for k in common) - sum(by['OFF'][k]['hidden'] for k in common)
    s['errors'] = [str(p) for p in Path(out).glob('*.error')]
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--io', default=None)
    ap.add_argument('--secs', type=float, default=10.0)
    ap.add_argument('--stride', type=int, default=1)
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--arms', default='OFF,ON')
    ap.add_argument('--summarize', action='store_true')
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.summarize:
        s = summarize(out); (out / 'summary.json').write_text(json.dumps(s, indent=1)); print(json.dumps(s)); return 0
    out.mkdir(parents=True, exist_ok=True)
    tasks = load_tasks(a.io, a.stride)
    from rei.work import ACCOUNTING_VERSION, RATES_VERSION
    (out / 'config.json').write_text(json.dumps({'secs': a.secs, 'stride': a.stride, 'workers': a.workers, 'arms': a.arms,
                                                'tasks': len(tasks), 'accounting': ACCOUNTING_VERSION, 'rates': RATES_VERSION,
                                                'backend': 'python-reference'}, indent=1))
    arms = a.arms.split(',')
    chunks = [tasks[i::a.workers] for i in range(a.workers)]
    ctx = get_context('spawn')
    procs = [ctx.Process(target=worker, args=(i, arms, chunks[i], a.secs, out / f'rows-w{i}.jsonl')) for i in range(a.workers)]
    for p in procs: p.start()
    for p in procs: p.join()
    s = summarize(out); (out / 'summary.json').write_text(json.dumps(s, indent=1)); print(json.dumps(s))
    return 0


if __name__ == '__main__':
    sys.exit(main())
