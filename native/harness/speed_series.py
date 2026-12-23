"""Paired speed series: PULSAR accelerated (Python) vs rei_native.Enumerator on the probe's fixed unsolvable task.

    python speed_series.py OUT.json [--sizes 5000,20000,60000,120000] [--reps 3]

Each repetition builds both enumerators fresh and runs the same candidate budget; trials must be identical. Reports
candidates per second and the ratio per size (median over repetitions).
"""
import json, statistics as S, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'native/rei_native/target/pyimport'))
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import bench
from exnihilo import cosmos, search
from exnihilo.cosmos import dump
from exnihilo.schedule import ResumableEnumerator
import rei_native


def main():
    a = sys.argv[1:]; out = Path(a[0])
    sizes = [int(x) for x in (a[a.index('--sizes') + 1] if '--sizes' in a else '5000,20000,60000,120000').split(',')]
    reps = int(a[a.index('--reps') + 1]) if '--reps' in a else 3
    res = {'record': bench.run_record(phase='native speed series'), 'rows': []}
    with bench._search_contexts():
        task = bench._probe_task(); xs = [c['input'] for c in task['cases']]
        for n in sizes:
            for r in range(reps):
                e = ResumableEnumerator({'t': {'train': xs, 'probe': xs}}, ()); e.run(0.0); e.arm(task)
                t0 = time.perf_counter(); e.slice(cands=n); tp = time.perf_counter() - t0
                ne = rei_native.Enumerator(cosmos.OPS, cosmos.HIGHER, xs, search._POOLS[search.pool_key()])
                ne.arm(e.ykey, [(c['input'], dump(c['output'])) for c in e.task['cases']])
                t0 = time.perf_counter(); ne.slice(n); tn = time.perf_counter() - t0
                same = dump([t['program'] for t in e.trials]) == dump(ne.trial_programs()) and e.generated == ne.generated
                res['rows'].append({'candidates': n, 'rep': r, 'python_s': tp, 'native_s': tn, 'identical': same,
                                    'trials': len(e.trials), 'fallback': ne.fallback_calls, 'native_calls': ne.native_calls})
                print(n, r, f'python {tp:.3f}s native {tn:.3f}s x{tp / tn:.1f} identical {same}', flush=True)
        for n in sizes:
            rows = [x for x in res['rows'] if x['candidates'] == n]
            print(f'{n}: python {n / S.median(x["python_s"] for x in rows):.0f}/s, native {n / S.median(x["native_s"] for x in rows):.0f}/s, '
                  f'ratio x{S.median(x["python_s"] / x["native_s"] for x in rows):.1f}, all identical {all(x["identical"] for x in rows)}')
    out.write_text(json.dumps(res))


if __name__ == '__main__':
    main()
