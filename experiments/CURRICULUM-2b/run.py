"""CURRICULUM-2b runner (PLAN.md). Every arm is REI's single-shot profile, named explicitly, at equal charged work.

    python -I run.py learn OUT --lessons DIR [--lesson-secs 30]          OUT/learned-INVENTED.json (one Rei, the eleven invented lessons)
    python -I run.py solve OUT --set invented --tests problems.jsonl     arms BASE, TODAY, REPAIR
    python -I run.py solve OUT --set dev592|sm55 --io-dir DIR --io-glob G    or --set dev83 --tests FILE
                                                                         arms BASE, BASE+STAGE, LESSONS, PLACEBO
A state is a learned-*.json: --state-lessons, --state-placebo (the harm check), --state-invented (the benefit check).
Rows: OUT/<set>-w<k>.jsonl. Nothing printed names a task.
"""
import argparse
import importlib.util
import json
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'native' / 'rei_native' / 'target' / 'pyimport'))
_spec = importlib.util.spec_from_file_location('curriculum2_run', HERE.parent / 'CURRICULUM-2' / 'run.py')
C2 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(C2)

# arm -> (stage: None, 'today' = rei.taught, 'repair' = rei.relevant; which learned state)
ARMS = {'BASE': (None, None), 'BASE+STAGE': ('repair', None), 'TODAY': ('today', 'invented'), 'REPAIR': ('repair', 'invented'),
        'LESSONS': ('repair', 'lessons'), 'PLACEBO': ('repair', 'placebo')}
SETS = {'invented': 'BASE,TODAY,REPAIR', 'dev592': 'BASE,BASE+STAGE,LESSONS,PLACEBO', 'dev83': 'BASE,BASE+STAGE,LESSONS,PLACEBO',
        'sm55': 'BASE,BASE+STAGE,LESSONS,PLACEBO'}


def learn(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    C2.provenance(a, out, 'learn')
    from rei import engine, backend  # noqa: F401
    backend.apply(a.backend)
    from rei import patterns, solver, taught, work as W
    solver.warm_process(1.0)
    rei = solver.Rei(mode='single-shot'); known, recs = {}, []
    with solver.language(), taught.installed():
        for i, view in C2.lesson_views(a.lessons).items():
            m = W.Meter()
            with W.work_mode(m): r = patterns.learn(rei, view, known, a.lesson_secs, True)
            recs.append({'lesson': i, 'procedure': r['name'], 'route': r['route'], 'reference_s': round(m.units() / W.SCALE, 3)})
            print(json.dumps(recs[-1]), flush=True)
        state = {'arm': 'INVENTED', 'names': known, 'procedures': taught.dump_state(rei), 'lessons': recs}
    (out / 'learned-INVENTED.json').write_text(json.dumps(state, indent=1) + '\n', encoding='utf-8', newline='\n')
    return 0


def load(a):
    """[{id, kind, titles, hidden, task}]; development sets as experiments/EXT-3/bench_mode.py reads them (cases only)."""
    if a.set == 'invented':
        return C2.load_tests(argparse.Namespace(io_dir=None, tests=a.tests))
    if a.io_dir:
        return [{'id': f"{f.name[:-8]}:{t['id']}", 'kind': a.set, 'titles': [], 'task': {'cases': t['cases']}, 'hidden': t.get('hidden', [])}
                for f in sorted(Path(a.io_dir).glob(a.io_glob)) for t in json.loads(f.read_text(encoding='utf-8'))['tasks']]
    return [{'id': t['id'], 'kind': a.set, 'titles': [], 'task': {'cases': t['cases']}, 'hidden': t['hidden']}
            for t in map(json.loads, filter(str.strip, Path(a.tests).read_text(encoding='utf-8').splitlines()))]


def worker(k, tests, a, out):
    try:
        import contextlib
        from rei import bench, backend, engine  # noqa: F401
        cpus = bench.physical_cpus(bench.topology())
        if a.pin and cpus: bench.pin([cpus[k % len(cpus)]])
        backend.apply(a.backend)
        from rei import patterns, relevant, runinfo, solver, taught, to_python as TP, work as W
        solver.warm_process(1.0)
        ctx = {None: contextlib.nullcontext, 'today': taught.installed, 'repair': relevant.installed}
        arms = a.arms.split(','); reis = {x: solver.Rei(mode='single-shot') for x in arms}; lesson_of = {x: {} for x in arms}
        for x in arms:
            if ARMS[x][1]:
                s = json.loads(Path(getattr(a, 'state_' + ARMS[x][1])).read_text(encoding='utf-8'))
                taught.load_state(reis[x], s['procedures']); lesson_of[x] = {n: i for i, n in s['names'].items()}
        with solver.language(), open(out / f'{a.set}-w{k}.jsonl', 'w', encoding='utf-8') as f:
            for j, t in enumerate(tests):
                for arm in arms[j % len(arms):] + arms[:j % len(arms)]:
                    rei, name = reis[arm], lesson_of[arm]; m = W.Meter(); w0 = time.perf_counter()
                    row = {'id': t['id'], 'set': a.set, 'kind': t['kind'], 'titles': t['titles'], 'arm': arm, 'mode': rei.mode, 'accounting': W.ACCOUNTING_VERSION,
                           'found': False, 'fit': False, 'hidden': False}
                    with ctx[ARMS[arm][0]]():
                        try:
                            relevant.LAST = None
                            with W.work_mode(m), rei.exam(): r = rei.solve(t['task'], a.secs)
                            s = m.solves[-1] if m.solves else {}
                            row.update(units=s.get('units'), exhausted=s.get('exhausted'), wall_s=round(time.perf_counter() - w0, 3))
                            if ARMS[arm][0] == 'repair' and relevant.LAST:
                                q = relevant.LAST
                                row['stage'] = {'spent_s': q.get('spent_s'), 'calls': q['calls'], 'how': q['how'], 'relevant': [name.get(n, n) for n in q['relevant']]}
                            p = r.get('program'); row.update(found=p is not None, via=r.get('via'), program=p)
                            if p is not None:
                                row.update(fit=bool(r['ok'](t['task']['cases'])), hidden=bool(r['ok'](t['hidden'])) if t['hidden'] else None)
                                row['calls'] = sorted(name[n] for n in solver.calls(p) & set(name))
                                try:
                                    fn = TP.load(TP.compile_result(rei, r)); row['compiled'] = all(C2._same(fn, c) for c in t['hidden'])
                                except Exception as e:  # noqa: BLE001
                                    row['compile_error'] = type(e).__name__
                        except Exception as e:  # noqa: BLE001
                            row.update(error=type(e).__name__, found=False, fit=False, hidden=False)
                    f.write(json.dumps(row) + '\n'); f.flush()
        (out / f'{a.set}-w{k}-applied.json').write_text(json.dumps(runinfo.applied()) + '\n', encoding='utf-8')
    except BaseException:  # noqa: BLE001
        (out / f'{a.set}-w{k}.error').write_text(traceback.format_exc()); raise


def solve(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    a.arms = a.arms or SETS[a.set]
    if list(out.glob(f'{a.set}-w*.jsonl')): sys.exit(f'{out} already holds rows of {a.set}')
    C2.provenance(a, out, a.set)
    tests = load(a)
    if a.limit: tests = tests[::max(1, len(tests) // a.limit)][:a.limit]
    (out / f'{a.set}-config.json').write_text(json.dumps({'set': a.set, 'arms': a.arms, 'secs': a.secs, 'workers': a.workers, 'backend': a.backend, 'mode': 'single-shot', 'problems': len(tests)}) + '\n')
    c = get_context('spawn'); ps = [c.Process(target=worker, args=(k, tests[k::a.workers], a, out)) for k in range(a.workers)]
    for p in ps: p.start()
    for p in ps: p.join()
    bad = sum(p.exitcode != 0 for p in ps)
    print(a.set, 'problems', len(tests), 'workers', a.workers, 'failed workers', bad)
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('phase', choices=('learn', 'solve')); ap.add_argument('out')
    ap.add_argument('--lessons'); ap.add_argument('--lesson-secs', type=float, default=30.0)
    ap.add_argument('--set', choices=tuple(SETS)); ap.add_argument('--tests'); ap.add_argument('--io-dir'); ap.add_argument('--io-glob', default='*-io.json')
    for s in ('lessons', 'placebo', 'invented'): ap.add_argument(f'--state-{s}')
    ap.add_argument('--arms', default=''); ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--limit', type=int, default=0); ap.add_argument('--backend', default='native3', choices=('native3', 'python')); ap.add_argument('--pin', action='store_true')
    a = ap.parse_args(argv)
    return learn(a) if a.phase == 'learn' else solve(a)


if __name__ == '__main__':
    sys.exit(main())
