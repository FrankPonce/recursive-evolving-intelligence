"""PULSAR timing report: paired speedups from examples/pulsar_bench.py `time` outputs.

The machine is shared (other experiments run concurrently), so absolute seconds drift between repetitions. Within one
repetition the arms run back to back, so the report uses PAIRED ratios: reference seconds / arm seconds within the
same repetition, then the median (and range) over repetitions, for wall-clock and for process CPU time.

  python examples/pulsar_report.py results/pulsar-2026-12-02/time_*.json
  python examples/pulsar_report.py profile RUN.prof     (self time by stage: serialization, value checks, execution,
                                                        structure/typing, generation, validation, mechanism, ...)
"""
import json
import sys
from pathlib import Path

KEY = {'enum': 'enum_seconds', 'genesis': 'wake_seconds', 'cosmos': 'seconds', 'rs1': 'seconds'}


def med(v):
    v = sorted(v); n = len(v)
    return None if not n else (v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2)


def paired(res):
    name = res['workload']; runs = res['runs']; arms = res['arms']; ref = arms[0]; reps = res['reps']; rows = []
    fp = runs[ref][0]['fingerprint']
    for a in arms:
        wall = [runs[ref][i][KEY[name]] / runs[a][i][KEY[name]] for i in range(reps)]
        cpu = [runs[ref][i]['cpu_seconds'] / runs[a][i]['cpu_seconds'] for i in range(reps)
               if runs[a][i].get('cpu_seconds') and runs[ref][i].get('cpu_seconds')]
        extra = {}
        if name == 'enum':
            extra['cands_per_s'] = med([r['executed'] / r[KEY[name]] for r in runs[a]])
            extra['first_solution_s'] = med([r['first_solution_s_total'] for r in runs[a]])
        if name == 'genesis': extra['cands_per_s'] = med([r['executed'] / r[KEY[name]] for r in runs[a]])
        rows.append({'workload': name, 'arm': a, 'reps': reps, 'median_s': med([r[KEY[name]] for r in runs[a]]),
                     'wall_speedup': med(wall), 'wall_range': [min(wall), max(wall)],
                     'cpu_speedup': med(cpu), 'cpu_range': [min(cpu), max(cpu)] if cpu else None,
                     'peak_mb': max(r['peak_mb'] for r in runs[a]),
                     'identical': all(r['fingerprint'] == fp for r in runs[a]), **extra})
    return rows


CATEGORIES = [  # (category, predicate on (file basename, function name)); first match wins
    ('serialization', lambda f, n: f in ('encoder.py', '__init__.py') and n in ('dumps', 'encode', 'iterencode', '__init__')
        or n in ('dump', 'digest', 'bounded_dump', '_edump', 'sha', 'code_digest') or 'sha256' in n or 'hexdigest' in n),
    ('value checks', lambda f, n: n in ('bounded', 'kind', 'bounded_scalar', 'isfinite')),
    ('mechanism (predicates, features)', lambda f, n: f in ('ob1_diag.py',) and n in ('feats', 'holds', 'useless')
        or f == 'pulsar_ob1.py' and n in ('__getitem__', '_overlap', '_od', 'pred', 'prefn', '<lambda>', 'full')
        or f == 'ob1_run.py' and n in ('<lambda>', '<genexpr>', 's_score', 's_vec')),
    ('validation (visible/hidden checks)', lambda f, n: n in ('fits', 'behaves', '_fits', 'solves')),
    ('structure/typing', lambda f, n: n in ('size', 'infer', 'redundant', 'struct_info', 'struct_ref', 'struct_entry', 'refs', 'refs_iter', '_depth')),
    ('candidate generation', lambda f, n: n in ('_gen', 'substitute', '_fn_safe', 'wrap', 'sham_program', 'generate', 'make_task', 'inputs')),
    ('execution', lambda f, n: n in ('execute', 'ev', 'outputs', '_ev', '_root', 'evaluate', 'evaluate_dumps', 'unique', 'hist', 'join',
        'pairs', 'graph', 'columns', 'rows', '_take', '_drop', '_nth', '_n', '_num_list') or f in ('substrates.py',)
        or (f == 'cosmos.py' and n == '<lambda>')),
    ('learning/sleep', lambda f, n: n in ('sleep', 'fit_model', 'walk', 'partition', 'partition_of', 'child_partitions', 'conditions',
        'compress', 'fit_grammar', 'expanded', 'compact', 'sleep_corpus', 'deposit', 'withdraw', 'outputs_of')),
    ('search bookkeeping', lambda f, n: f in ('search.py', 'ob1_engine.py', 'pulsar_bench.py', 'pulsar_ob1.py', 'pulsar.py')),
    ('environment (RS1)', lambda f, n: f in ('rs1_v2.py',)),
    ('builtins/other', lambda f, n: True)]


def profile(path, top=3):
    """Self time (tottime) attributed to stages; the top functions of each stage are listed."""
    import os, pstats
    st = pstats.Stats(path).stats; total = sum(v[2] for v in st.values()); cat = {}
    of = lambda f, n: next(c for c, pred in CATEGORIES if pred(os.path.basename(f), n))
    for (f, l, n), (cc, nc, tt, ct, callers) in st.items():
        fb = os.path.basename(f)
        if f == '~' and callers:  # builtins (isinstance, len, list.extend, ...) are charged to their callers' stages
            for (cf, cl, cn), cv in callers.items():
                c = of(cf, cn); cat.setdefault(c, [0.0, []]); cat[c][0] += cv[2]; cat[c][1].append((cv[2], f'{n} (from {cn})'))
            continue
        c = of(f, n); cat.setdefault(c, [0.0, []]); cat[c][0] += tt; cat[c][1].append((tt, f'{fb}:{n}'))
    print(f'{path}: {total:.1f} s self time')
    for c, (tt, fs) in sorted(cat.items(), key=lambda x: -x[1][0]):
        print(f'  {c:<36} {tt:8.2f}s {100 * tt / total:5.1f}%   ' + ', '.join(f'{n} {t:.1f}' for t, n in sorted(fs, reverse=True)[:top]))
    return {c: round(v[0] / total, 4) for c, v in cat.items()}


def main(paths):
    if paths and paths[0] == 'profile':
        for p in paths[1:]: profile(p)
        return
    for p in paths:
        res = json.loads(Path(p).read_text(encoding='utf-8'))
        print(f"\n{Path(p).name}  ({res['workload']}, scale {res['scale']}, {res['reps']} reps)")
        for r in paired(res):
            f = lambda x: '-' if x is None else f'{x:.2f}'
            rng = lambda x: '-' if not x else f'{x[0]:.2f}-{x[1]:.2f}'
            ex = ''.join(f' {k}={v:.0f}' if 'cands' in k else f' {k}={v:.2f}' for k, v in r.items() if k in ('cands_per_s', 'first_solution_s') and v is not None)
            print(f"  {r['arm']:<45} median {r['median_s']:8.2f}s  wall x{f(r['wall_speedup'])} ({rng(r['wall_range'])})  "
                  f"cpu x{f(r['cpu_speedup'])} ({rng(r['cpu_range'])})  peak {r['peak_mb']:.0f} MB  identical={r['identical']}{ex}")


if __name__ == '__main__':
    main(sys.argv[1:])
