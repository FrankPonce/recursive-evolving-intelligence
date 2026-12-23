"""TEXT-ABILITIES runner (PLAN.md section 3). One arm per call; REI's files are not changed.

    python -I run.py OUT --tasks FILE.jsonl --arm A|B|C [--from OUT_A] [--secs S] [--backend native3|python] [--workers N] [--toy]
    python -I run.py --validate FILE.jsonl [--toy]

  A  single-shot defaults, 10 reference s        B  the tests that are gaps in A (--from OUT_A), 30 reference s
  C  T2 to T4, tests and controls, 10 reference s, with the fixed texts of the pair installed as constants from the start

A fresh REI per task, learning off, one process per solve (REI_PORTFOLIO=0), work budgets. Rows (OUT/rows-w*.jsonl) hold
programs, which tell about the tasks: they are not committed. Printed: counts only. Exit status 1 if any row has an error.
"""
import argparse
import contextlib
import json
import os
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE))
import common as C  # noqa: E402


def encoded(task):
    """(task as REI sees it: visible cases and declared types; the unseen cases, encoded)"""
    from rei import seqtypes as ST
    ti, to = ST.parse_type(task['types']['in']), ST.parse_type(task['types']['out'])
    return ST.declare(task['cases'], ti, to), ST.declare(task['hidden'], ti, to)['cases']


@contextlib.contextmanager
def handed(texts, seen):
    """rei.lang_str.task_context with `texts` as constants for the whole solve and for every check of its program. `seen` gets
    what the first context looked like from inside: constants installed, and the backend in force."""
    from rei import lang_str as LS
    names = [LS.lit_name(t) for t in texts]
    if any(LS.literal_spec(n) is None for n in names): raise ValueError('a fixed text cannot be a constant (1 to 8 characters)')
    real = LS.task_context

    @contextlib.contextmanager
    def task_context(task, literals=()):
        with real(task, tuple(literals) + tuple(names)) as pl:
            if not seen: seen.update(backend_in_force(), constants=sum(n in _ops() for n in names))
            yield pl
    LS.task_context = task_context
    try:
        yield
    finally:
        LS.task_context = real


def _ops():
    from exnihilo import cosmos
    return cosmos.OPS


def backend_in_force():
    from rei import lang_str as LS, solver, work
    nx = sys.modules.get('rei.native_exec')
    kernel = bool(work.NATIVE_EXEC and nx is not None and nx.kernel() is not None)
    enum = solver.BIDIR_ENUMERATOR
    return {'text_layer': 'native3' if LS.native_layer() else 'python', 'kernel': 'native3' if kernel else 'python',
            'search': 'native3' if enum is not None and enum.eligible() else 'python'}


def one(task, arm, secs, texts):
    """one row; an exception becomes row['error']"""
    from rei import graph_cache, work as W
    from rei.solver import Rei, language
    row = {k: task[k] for k in ('id', 'pair', 'ability', 'role')}; row.update(arm=arm, secs=secs)
    t0 = time.perf_counter()
    try:
        t, hidden = encoded(task)
        rei = Rei(mode='single-shot'); rei._load_memory()                 # a Rei is built outside language()
        row['accounting'] = graph_cache.accounting_label(rei); seen = {}; meter = W.Meter()
        with language(), handed(texts if arm == 'C' else (), seen):
            with W.work_mode(meter), rei.exam(): r = rei.solve(t, secs)
            s = meter.solves[-1]; p = r.get('program')
            row.update(units=s.get('units'), exhausted=s.get('exhausted'), found=p is not None, via=r.get('via'), inside=seen, soft_errors=dict(rei.errors))
            fit = p is not None and bool(r['ok'](t['cases']))
            if p is not None and not fit: raise RuntimeError('the returned program does not fit the visible cases')
            right = fit and bool(r['ok'](hidden))
            row.update(right=right, wrong=fit and not right, program=json.dumps(p) if fit else None)
    except Exception as e:  # noqa: BLE001
        row.update(error=type(e).__name__, trace=traceback.format_exc())
    row['wall_s'] = round(time.perf_counter() - t0, 2)
    return row


def worker(k, jobs, a):
    os.environ['REI_PORTFOLIO'] = '0'
    from rei import engine, backend, solver  # noqa: F401
    backend.apply(a['backend']); solver.warm_process(1.0)
    with open(Path(a['out']) / f'rows-w{k}.jsonl', 'w', encoding='utf-8', newline='\n') as f:
        for task, texts in jobs:
            f.write(json.dumps(one(task, a['arm'], a['secs'], texts)) + '\n'); f.flush()


def read_rows(out):
    return [json.loads(line) for p in sorted(Path(out).glob('rows-w*.jsonl')) for line in open(p, encoding='utf-8')]


def validate(tasks, toy):
    """design, types and constants; no solve"""
    from rei import engine, lang_str as LS  # noqa: F401
    if not toy: C.check_design(tasks)
    for n, p in enumerate(C.pairs(tasks).values(), 1):
        for t in p.values():
            try: encoded(t)
            except Exception as e: raise ValueError(f'pair {n} ({t["ability"]}, {t["role"]}): not encodable: {type(e).__name__}') from None
        texts = p['test']['constants']
        if any(LS.literal_spec(LS.lit_name(x)) is None for x in texts): raise ValueError(f'pair {n}: a fixed text is not 1 to 8 characters')
        if p['test']['ability'] in C.GROUPS['constants'] and not texts: raise ValueError(f'pair {n}: no fixed text given')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?'); ap.add_argument('--tasks'); ap.add_argument('--arm', choices='ABC'); ap.add_argument('--from', dest='src')
    ap.add_argument('--secs', type=float); ap.add_argument('--backend', default='native3', choices=('native3', 'python'))
    ap.add_argument('--workers', type=int, default=1); ap.add_argument('--toy', action='store_true'); ap.add_argument('--validate')
    a = ap.parse_args()
    if a.validate:
        tasks = C.load_tasks(a.validate); validate(tasks, a.toy)
        print(f'valid: {len(tasks)} tasks, sha256 {C.sha256(a.validate)}'); return 0
    if not (a.out and a.tasks and a.arm) or (a.arm == 'B') != bool(a.src): ap.error('OUT, --tasks and --arm are needed; --from with arm B only')
    if a.secs is not None and not a.toy: ap.error('--secs is for toy runs only: the plan fixes the budgets')
    tasks = C.load_tasks(a.tasks); validate(tasks, a.toy)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if list(out.glob('rows-w*')): ap.error('OUT already holds rows')
    a_rows = []
    if a.src:
        src = json.loads((Path(a.src) / 'config.json').read_text(encoding='utf-8')); a_rows = read_rows(a.src)
        if src['arm'] != 'A' or src['tasks_sha256'] != C.sha256(a.tasks): ap.error('--from is not arm A on the same tasks')
        if any(r.get('error') for r in a_rows) or {r['id'] for r in a_rows} != {t['id'] for t in tasks}: ap.error('arm A is not complete')
    chosen = C.select(tasks, a.arm, a_rows); ps = C.pairs(tasks)
    jobs = [(t, ps[t['pair']]['test']['constants']) for t in chosen]
    cfg = {'arm': a.arm, 'secs': a.secs or C.SECS[a.arm], 'backend': a.backend, 'tasks_sha256': C.sha256(a.tasks), 'n': len(jobs), 'toy': a.toy, 'out': str(out)}
    (out / 'config.json').write_text(json.dumps(cfg, indent=1), encoding='utf-8')
    n = max(1, min(a.workers, len(jobs) or 1)); ctx = get_context('spawn')
    procs = [ctx.Process(target=worker, args=(k, jobs[k::n], cfg)) for k in range(n)]
    for p in procs: p.start()
    for p in procs: p.join()
    rows = read_rows(out); errors = [r['error'] for r in rows if r.get('error')]; dead = sum(p.exitcode != 0 for p in procs)
    soft = sum(bool(r.get('soft_errors')) for r in rows)
    print(f'arm {a.arm} {a.backend}: {len(rows)} of {len(jobs)} rows, row errors {len(errors)} {sorted(set(errors))}, dead workers {dead}, rows with a failed stage {soft}')
    return 0 if not errors and not dead and len(rows) == len(jobs) else 1


if __name__ == '__main__':
    sys.exit(main())
