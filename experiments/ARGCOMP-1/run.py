"""ARGCOMP-1 six-arm run (experiments/ARGCOMP-1/PREREG.md): BASE, FIXED, TAUGHT, each without and with argument-
preserving composition (+AC: rei/argcompose.py), on the frozen evaluation tasks (or CS-1's, for debugging).

    python -I experiments/ARGCOMP-1/run.py OUT [--tasks experiments/ARGCOMP-1/tasks/eval.jsonl] [--secs 10] [--workers 1]
                          [--arms BASE,FIXED,TAUGHT,BASE+AC,FIXED+AC,TAUGHT+AC] [--limit 0] [--lesson-secs 10]
Rows: OUT/rows-w<k>.jsonl; lesson record OUT/lesson.json (worker 0). Development material only.
"""
import argparse, json, sys, time, traceback
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
CS1 = HERE.parent / 'CS-1'
sys.path.insert(0, str(CS1))
import common  # noqa: E402  (CS-1's arm context: the EDUCATED language in every arm)

ERRS = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, AttributeError)


def measure(r, cases):
    """(correct, node visits) per case of the solved program in its own context (outside any work budget)."""
    from exnihilo import cosmos
    out = []
    for c in cases:
        m = {'nodes': 0, 'bytes': 0}; tok = cosmos._meter.set(m)
        try:
            ok = bool(r['ok']([c]))
        except ERRS:
            ok = False
        finally:
            cosmos._meter.reset(tok)
        out.append({'n': len(c['input'][0]) if isinstance(c['input'], list) and c['input'] and isinstance(c['input'][0], (list, str)) else len(c['input']),
                    'k': c['input'][1] if isinstance(c['input'], list) and len(c['input']) == 2 and isinstance(c['input'][1], int) else None,
                    'correct': ok, 'visits': m['nodes']})
    return out


def worker(widx, arms, tasks, a, out_path):
    try:
        from rei import engine  # noqa: F401
        import contextlib
        from rei import solver, lesson, argcompose, work as W
        from rei.solver import Rei, language, calls, lib_name
        solver.warm_process(1.0)
        L = json.load(open(CS1 / 'lesson_rolling.json', encoding='utf-8'))
        fixed = json.load(open(CS1 / 'fixed_procedure.json', encoding='utf-8'))['program']
        reis = {arm: Rei(mode='single-shot') for arm in arms}       # built before language() (memory corpus order)
        with open(out_path, 'a', encoding='utf-8') as f, language(), common.arm_context():
            for arm in arms:
                rei = reis[arm]; proc = None; lrec = None; base_arm = arm.split('+')[0]
                if base_arm == 'FIXED':
                    rei.library.append(fixed); proc = lib_name(fixed); lesson.register(rei, proc, fixed, L['types'])
                if base_arm == 'TAUGHT':
                    m = W.Meter(); w0 = time.perf_counter()
                    with W.work_mode(m):
                        lr = lesson.learn(rei, L, a.lesson_secs)
                    lrec = {'units': m.units(), 'seconds_reference': m.units() / W.SCALE, 'wall_s': round(time.perf_counter() - w0, 2),
                            'program': lr['program'], 'name': lr['name'], 'provenance': lr['provenance']}
                    if widx == 0 and arm == 'TAUGHT': (Path(a.out) / 'lesson.json').write_text(json.dumps(lrec, indent=1))
                    proc = lr['name']
                ac = argcompose.installed() if arm.endswith('+AC') else contextlib.nullcontext()
                ac.__enter__()
                for t in tasks:
                    m = W.Meter(); w0 = time.perf_counter()
                    with W.work_mode(m), rei.exam():
                        r = rei.solve(common.solver_task(t), a.secs)
                    rec = m.solves[-1] if m.solves else {}
                    p = r.get('program')
                    row = {'arm': arm, 'id': t['id'], 'family': t['family'], 'via': r.get('via'), 'found': p is not None,
                           'units': rec.get('units'), 'exhausted': rec.get('exhausted'), 'wall_s': round(time.perf_counter() - w0, 2),
                           'procedure': proc}
                    if p is not None:
                        row['program'] = json.dumps(p)
                        row['fit'] = bool(r['ok'](t['cases'])); row['hidden'] = bool(r['ok'](t['hidden']))
                        row['calls_procedure'] = bool(proc and proc in calls(p))
                        row['transformed_argument'] = bool(row['calls_procedure'] and 'h_map' in row['program'].split(proc, 1)[1])
                        row['scaling'] = measure(r, t['scaling'])
                        if base_arm == 'TAUGHT' and row['hidden'] and row['calls_procedure']:     # ablation replay
                            keep = list(rei.library); rei.library.clear(); keep_p = getattr(rei, 'procedures', None); rei.procedures = {}
                            try:
                                m2 = W.Meter()
                                with W.work_mode(m2), rei.exam():
                                    r2 = rei.solve(common.solver_task(t), a.secs)
                                p2 = r2.get('program')
                                row['ablation'] = {'found': p2 is not None, 'program': json.dumps(p2) if p2 is not None else None,
                                                   'hidden': bool(p2 is not None and r2['ok'](t['hidden'])), 'via': r2.get('via')}
                            finally:
                                rei.library[:] = keep; rei.procedures = keep_p
                    else:
                        row.update(fit=False, hidden=False, calls_procedure=False, transformed_argument=False)
                    f.write(json.dumps(row) + '\n'); f.flush()
                    print(json.dumps({k: row.get(k) for k in ('arm', 'id', 'via', 'fit', 'hidden', 'calls_procedure', 'transformed_argument')}), flush=True)
                ac.__exit__(None, None, None)
    except BaseException:  # noqa: BLE001
        Path(str(out_path) + '.error').write_text(traceback.format_exc()); raise


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--tasks', default=str(HERE / 'tasks' / 'eval.jsonl'))
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--arms', default='BASE,FIXED,TAUGHT,BASE+AC,FIXED+AC,TAUGHT+AC'); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--lesson-secs', type=float, default=10.0)
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tasks = common.load_jsonl(a.tasks)
    if a.limit: tasks = tasks[:a.limit]
    (out / 'config.json').write_text(json.dumps({**vars(a), 'n_tasks': len(tasks)}, indent=1))
    chunks = [tasks[i::a.workers] for i in range(a.workers)]
    ctx = get_context('spawn')
    ps = [ctx.Process(target=worker, args=(i, a.arms.split(','), chunks[i], a, out / f'rows-w{i}.jsonl')) for i in range(a.workers)]
    for p in ps: p.start()
    for p in ps: p.join()
    return 0


if __name__ == '__main__':
    sys.exit(main())
