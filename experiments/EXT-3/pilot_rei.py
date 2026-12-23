"""EXT-3 development pilot, REI arm: the EXISTING core (no language extension), work-budgeted, one-shot per task.

For each converted task ({'id', 'cases' (visible), 'hidden'}): REI sees ONLY the visible cases, solves under a strict
work allowance (rei/work.py, accounting v6; Python reference path), learning off (one exam() per task, nothing learned
between tasks, so task order cannot matter). A found program is then
  1. checked on the hidden cases by the kernel, in the context REI found it in (result['ok']);
  2. compiled to standalone Python (rei/to_python.py) and run on visible + hidden cases in the isolated sandbox
     (experiments/EXT-3/sandbox.py), the same harness that scores language-model code;
  3. the two hidden verdicts must agree (a differential check on programs REI actually found).
Recorded per task: visible fit, hidden pass (kernel / compiled), agreement, via, program size, work units and virtual
seconds spent, exhaustion, real wall and CPU, peak resident memory of the process, compile size.

    python experiments/EXT-3/pilot_rei.py TASKS.jsonl --budget 2.0 --limit 20 --out experiments/EXT-3/results/pilot_rei.json
Single process. Development material only.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))


def peak_rss_mb():
    try:
        import psutil
        mi = psutil.Process().memory_info()
        return round(getattr(mi, 'peak_wset', getattr(mi, 'rss', 0)) / 2 ** 20, 1)
    except Exception:  # noqa: BLE001
        try:
            import resource
            return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
        except Exception:  # noqa: BLE001
            return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('tasks')
    ap.add_argument('--budget', type=float, default=2.0, help='work allowance per task, reference seconds')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--out', required=True)
    ap.add_argument('--lang-str', action='store_true', help='LANG-STR on (rei/lang_str.py): strings and typed argument selectors')
    ap.add_argument('--ids', default=None, help='comma-separated task ids to run (default: all)')
    a = ap.parse_args(argv)
    from rei import engine  # noqa: F401
    from rei import to_python as TP
    from rei import solver
    from rei.solver import Rei, language, warm_process
    solver.LANG_STR = bool(a.lang_str)
    from rei.work import Meter, work_mode, ACCOUNTING_VERSION, RATES_VERSION
    from exnihilo.cosmos import size, dump
    from rei import seqtypes as ST
    import sandbox

    def encoded(t):
        """seqtypes-v0 tasks (t['types']: raw values + declared types): both arms see the ENCODED values (strings as
        code-point lists); the declared types reach the solver only with --lang-str."""
        if not t.get('types'): return t
        ti, to = ST.task_types(t)
        enc = lambda cs: [{'input': ST.encode(c['input'], ti), 'output': ST.encode(c['output'], to)} for c in cs]  # noqa: E731
        return dict(t, raw=t, cases=enc(t['cases']), hidden=enc(t['hidden']))

    tasks = [json.loads(l) for l in open(a.tasks, encoding='utf-8') if l.strip()]
    if a.ids: tasks = [t for t in tasks if t['id'] in set(a.ids.split(','))]
    if a.limit: tasks = tasks[:a.limit]
    t_load = time.perf_counter()
    warm_process(1.0)
    rei = Rei()
    meter = Meter()
    rows = []
    with language():
        for t in tasks:
            t = encoded(t)
            task = {'cases': t['cases']}
            if a.lang_str and t.get('types'): task['types'] = t['types']           # declared types (seqtypes-v0)
            elif a.lang_str and t.get('packing'): task['packing'] = t['packing']   # the declared signature (selectors)
            n0 = len(meter.solves); w0, c0 = time.perf_counter(), time.process_time()
            with work_mode(meter), rei.exam():
                r = rei.solve(task, a.budget)
            wall, cpu = time.perf_counter() - w0, time.process_time() - c0
            s = meter.solves[n0] if len(meter.solves) > n0 else {}
            row = {'id': t['id'], 'tier': t.get('tier', 'native'), 'packing': t.get('packing'), 'types': t.get('types'), 'n_visible': len(t['cases']), 'n_hidden': len(t['hidden']), 'via': r.get('via'),
                   'found': r.get('program') is not None, 'units': s.get('units'), 'allowance_units': s.get('allowance_units'),
                   'exhausted': s.get('exhausted'), 'wall_s': round(wall, 3), 'cpu_s': round(cpu, 3)}
            if r.get('program') is not None:
                p = r['program']
                row['program'] = dump(p); row['size'] = size(p)
                row['visible_fit_kernel'] = bool(r['ok'](t['cases']))
                row['hidden_kernel'] = bool(r['ok'](t['hidden'])) if t['hidden'] else None
                try:
                    code = TP.compile_result(rei, r)
                    entry = 'rei_program'
                    if t.get('types'):                      # score on the benchmark's own raw values
                        ti, to = ST.task_types(t)
                        code += '\n' + TP.boundary_wrapper(ti, to); entry = 'rei_entry'
                        pack = isinstance(ti, ST.Tup) and ti.pack
                        tests = [{'args': list(c['input']) if pack else [c['input']], 'expected': c['output']}
                                 for c in t['raw']['cases'] + t['raw']['hidden']]
                    else:
                        tests = [{'args': [c['input']], 'expected': c['output']} for c in t['cases'] + t['hidden']]
                    row['compiled_bytes'] = len(code)
                    sb = sandbox.run_tests(code, entry, tests, timeout=30)
                    nv = len(t['cases'])
                    vis_ok = all(x.get('ok') for x in sb['results'][:nv])
                    hid_ok = all(x.get('ok') for x in sb['results'][nv:]) if t['hidden'] else None
                    row.update({'visible_fit_compiled': vis_ok, 'hidden_compiled': hid_ok, 'sandbox_wall_s': round(sb['wall_s'], 3),
                                'sandbox_load_error': sb['load_error'], 'isolation': sb['isolation']})
                    row['kernel_compiled_agree'] = (vis_ok == row['visible_fit_kernel']) and (hid_ok == row['hidden_kernel'])
                except (TP.CompileError, NotImplementedError) as e:
                    row['compile_error'] = f'{type(e).__name__}: {e}'
            rows.append(row)
            print(json.dumps({k: row.get(k) for k in ('id', 'found', 'via', 'hidden_kernel', 'hidden_compiled',
                                                       'kernel_compiled_agree', 'units', 'wall_s')}), flush=True)
    found = [r for r in rows if r['found']]
    summ = {'tasks': len(rows), 'found_visible_fit': len(found),
            'hidden_pass_kernel': sum(bool(r.get('hidden_kernel')) for r in rows),
            'hidden_pass_compiled': sum(bool(r.get('hidden_compiled')) for r in rows),
            'agreement_failures': sum(r.get('kernel_compiled_agree') is False for r in found),
            'compile_errors': sum('compile_error' in r for r in rows),
            'by_via': {v: sum(r.get('via') == v for r in found) for v in sorted({r.get('via') for r in found})},
            'total_units': sum(r['units'] or 0 for r in rows), 'total_wall_s': round(sum(r['wall_s'] for r in rows), 2),
            'peak_rss_mb': peak_rss_mb(), 'setup_wall_s': None}
    rec = {'config': {'budget_reference_s': a.budget, 'accounting': ACCOUNTING_VERSION, 'rates': RATES_VERSION,
                      'backend': 'python-reference', 'lang_str': bool(a.lang_str), 'learning': 'off (exam per task)', 'tasks_file': os.path.basename(a.tasks)},
           'summary': summ, 'rows': rows, 'energy': 'not measured (Windows laptop; RAPL/powercap only on Linux)'}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rec, indent=1))
    print('SUMMARY', json.dumps(summ))
    return 0


if __name__ == '__main__':
    sys.exit(main())
