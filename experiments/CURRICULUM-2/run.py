"""CURRICULUM-2 runner (PLAN.md). Two phases:

    python -I run.py learn OUT --lessons DIR --placebo DIR [--lesson-secs 10] [--backend native3]
        teaches one Rei per arm: TAUGHT (lessons with steps), PLACEBO (unrelated lessons with steps), EXAMPLES (the taught
        lessons' cases only). Writes OUT/learned-<ARM>.json (procedures, provenance, cost per lesson).
    python -I run.py solve OUT --tests FILE [--secs 10] [--workers N] [--arms BASE,TAUGHT,PLACEBO,EXAMPLES] [--limit 0]
        every test problem in every arm at equal work. Rows OUT/<name>-w<k>.jsonl hold ids, flags and counts; the programs go
        to OUT/private/, which is not exported. Test problems are never printed.
    python -I run.py solve OUT --io-dir DIR --name dev592 ...      the development set, as experiments/EXT-3/bench_mode.py reads it
Arm BASE+STAGE is BASE with the taught profile installed and nothing learned (identity check).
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
_spec = importlib.util.spec_from_file_location('curriculum2_check_lessons', HERE / 'check_lessons.py')   # by path, under its own
C = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(C)      # name: other experiments also have files called run.py

LEARN_ARMS = {'TAUGHT': ('lessons', True), 'PLACEBO': ('placebo', True), 'EXAMPLES': ('lessons', False)}


def lesson_views(folder, syllabus=None):
    """{id: what the learner is given}, prerequisites first. A folder holds either full lessons (the invented ones) or the
    exported learner views; both are reduced to the same fields, so no arm is told which step calls a required lesson."""
    out = {}
    for i, d in C.load(folder, syllabus).items():
        v = C.student_view(d) if 'reference_python' in d else d
        steps = []
        for s in v['steps']:
            s = {k: x for k, x in s.items() if k != 'calls'}
            if 'states' in s: s['state'] = s.pop('states')
            extra = set(s) - {'name', 'pattern', 'reads', 'type', 'over', 'state', 'result'}
            if extra: raise ValueError(f'{i}: a step shows more than the format allows: {sorted(extra)}')
            steps.append(s)
        out[i] = {'id': v['id'], 'types': v['types'], 'args': v['args'], 'requires': v['requires'], 'steps': steps, 'traces': v['traces'],
                  'cases': [{'input': c['input'], 'output': c['output']} for c in v['cases']]}
    return out


def examples_view(v):
    """The same lesson without steps, traces and prerequisites (which only the steps use)."""
    return dict({k: x for k, x in v.items() if k not in ('steps', 'traces')}, requires=[])


def provenance(a, out, name):
    """What produces this run (rei/runinfo.py), written before it starts. A native build from other sources stops it."""
    from rei import runinfo
    info = runinfo.static()
    if a.backend != 'python' and info['native'].get('matches_tree') is not True:
        sys.exit(f"the native build is missing or not from this tree's sources: {info['native']}")
    (out / f'{name}-run.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf-8')


def learn(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    provenance(a, out, 'learn')
    from rei import engine, backend  # noqa: F401
    backend.apply(a.backend)
    from rei import patterns, solver, taught, work as W
    solver.warm_process(1.0)
    syl = json.loads((HERE / 'SYLLABUS.json').read_text(encoding='utf-8'))
    folders = {'lessons': a.lessons, 'placebo': a.placebo}
    reis = {arm: solver.Rei() for arm in a.arms.split(',') if arm in LEARN_ARMS and folders[LEARN_ARMS[arm][0]]}
    with solver.language(), taught.installed():
        for arm, rei in reis.items():
            kind, steps = LEARN_ARMS[arm]; known, recs = {}, []
            for i, view in lesson_views(folders[kind], syl if kind == 'lessons' else None).items():
                if a.only and i not in a.only.split(','): continue
                m = W.Meter(); w0 = time.perf_counter()
                with W.work_mode(m):
                    r = patterns.learn(rei, view if steps else examples_view(view), known, a.lesson_secs, steps)
                rec = {'lesson': i, 'steps_in_lesson': len(view['steps']), 'procedure': r['name'], 'route': r['route'], 'reference_s': round(m.units() / W.SCALE, 3),
                       'units': m.units(), 'wall_s': round(time.perf_counter() - w0, 2), 'provenance': r['provenance'],
                       'calls': sorted(patterns.calls_of(rei, r['name'])) if r['name'] else []}
                recs.append(rec); print(json.dumps({'arm': arm, **{k: rec.get(k) for k in ('lesson', 'procedure', 'route', 'reference_s', 'wall_s')},
                                                    'failed': (r['provenance'] or {}).get('failed')}), flush=True)
            state = {'arm': arm, 'names': known, 'procedures': taught.dump_state(rei), 'lessons': recs}
            (out / f'learned-{arm}.json').write_text(json.dumps(state, indent=1) + '\n', encoding='utf-8', newline='\n')
    return 0


def load_tests(a):
    if a.io_dir:
        return [{'id': f"{f.name[:-8]}:{t['id']}", 'kind': 'dev', 'titles': [], 'task': {'cases': t['cases']}, 'hidden': t.get('hidden', [])}
                for f in sorted(Path(a.io_dir).glob('S[0-3][AB]-io.json')) for t in json.loads(f.read_text(encoding='utf-8'))['tasks']]
    from rei import seqtypes as ST
    rows = [json.loads(x) for x in Path(a.tests).read_text(encoding='utf-8').splitlines() if x.strip()]
    return [{'id': d['id'], 'kind': d['kind'], 'titles': d['titles'], 'hidden': d['hidden'],
             'task': {'cases': d['visible'], 'types': {'scheme': ST.SCHEME, 'in': d['types']['in'], 'out': d['types']['out']}}} for d in rows]


def worker(k, tests, a, out):
    try:
        import contextlib
        from rei import bench, backend, engine  # noqa: F401
        cpus = bench.physical_cpus(bench.topology())
        if a.pin and cpus: bench.pin([cpus[k % len(cpus)]])
        backend.apply(a.backend)
        from rei import patterns, solver, taught, to_python as TP, work as W
        solver.warm_process(1.0)
        arms = a.arms.split(','); reis = {arm: solver.Rei() for arm in arms}; lesson_of = {}
        for arm in arms:
            if arm in LEARN_ARMS:
                s = json.loads((out / f'learned-{arm}.json').read_text(encoding='utf-8'))
                taught.load_state(reis[arm], s['procedures']); lesson_of[arm] = {n: i for i, n in s['names'].items()}
        with solver.language(), open(out / f'{a.name}-w{k}.jsonl', 'w', encoding='utf-8') as f, \
                open(out / 'private' / f'{a.name}-w{k}.jsonl', 'w', encoding='utf-8') as g:
            for j, t in enumerate(tests):
                for arm in arms[j % len(arms):] + arms[:j % len(arms)]:
                    rei = reis[arm]; m = W.Meter(); w0 = time.perf_counter()
                    row = {'id': t['id'], 'kind': t['kind'], 'titles': t['titles'], 'arm': arm, 'accounting': W.ACCOUNTING_VERSION}
                    with contextlib.nullcontext() if arm == 'BASE' else taught.installed():
                        try:
                            with W.work_mode(m), rei.exam():
                                r = rei.solve(t['task'], a.secs)
                            s = m.solves[-1] if m.solves else {}
                            row.update(units=s.get('units'), exhausted=s.get('exhausted'), wall_s=round(time.perf_counter() - w0, 3))
                            p = r.get('program'); row.update(found=p is not None, via=r.get('via'), fit=False, hidden=False)
                            if p is not None:
                                row.update(fit=bool(r['ok'](t['task']['cases'])), hidden=bool(r['ok'](t['hidden'])))
                                direct = solver.calls(p) & set(lesson_of.get(arm, {}))
                                deep = direct.union(*[patterns.calls_of(rei, n) for n in direct]) if direct else set()
                                row.update(calls=sorted(lesson_of[arm][n] for n in direct) if direct else [], calls_inside=sorted(lesson_of[arm][n] for n in deep - direct if n in lesson_of[arm]))
                                g.write(json.dumps({'id': t['id'], 'arm': arm, 'program': p}) + '\n'); g.flush()
                                try:
                                    fn = TP.load(TP.compile_result(rei, r)); row['compiled'] = all(_same(fn, c) for c in t['hidden'])
                                except Exception as e:  # noqa: BLE001
                                    row['compile_error'] = type(e).__name__
                        except Exception as e:  # noqa: BLE001
                            row.update(error=type(e).__name__, found=False, fit=False, hidden=False)
                    f.write(json.dumps(row) + '\n'); f.flush()
        from rei import runinfo
        (out / f'{a.name}-w{k}-applied.json').write_text(json.dumps(runinfo.applied()) + '\n', encoding='utf-8')
    except BaseException:  # noqa: BLE001
        (out / f'{a.name}-w{k}.error').write_text(traceback.format_exc()); raise


def _same(fn, c):
    try:
        return C.same(fn(c['input']), c['output'])
    except Exception:  # noqa: BLE001
        return False


def solve(a):
    out = Path(a.out); (out / 'private').mkdir(parents=True, exist_ok=True)
    provenance(a, out, a.name)
    tests = load_tests(a)
    if a.limit: tests = tests[::max(1, len(tests) // a.limit)][:a.limit]
    (out / f'{a.name}-config.json').write_text(json.dumps({**{k: v for k, v in vars(a).items() if k not in ('tests', 'io_dir', 'f')}, 'problems': len(tests)}) + '\n')
    ctx = get_context('spawn')
    ps = [ctx.Process(target=worker, args=(k, tests[k::a.workers], a, out)) for k in range(a.workers)]
    for p in ps: p.start()
    for p in ps: p.join()
    bad = sum(p.exitcode != 0 for p in ps)
    print(a.name, 'problems', len(tests), 'workers', a.workers, 'failed workers', bad)
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('phase', choices=('learn', 'solve')); ap.add_argument('out')
    ap.add_argument('--lessons'); ap.add_argument('--placebo'); ap.add_argument('--only', default='', help='learn: lesson ids'); ap.add_argument('--lesson-secs', type=float, default=10.0)
    ap.add_argument('--tests'); ap.add_argument('--io-dir'); ap.add_argument('--name', default='test')
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=1); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--arms', default='BASE,TAUGHT,PLACEBO,EXAMPLES'); ap.add_argument('--backend', default='native3', choices=('native3', 'python'))
    ap.add_argument('--pin', action='store_true')
    a = ap.parse_args(argv)
    return learn(a) if a.phase == 'learn' else solve(a)


if __name__ == '__main__':
    sys.exit(main())
