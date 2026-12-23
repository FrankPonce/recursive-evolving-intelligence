"""MEM-NATIVE-1 phase 1: where the native search's memory goes, by retained programs.

    python -I mem_attrib.py CONFIG [--targets 10000,50000,100000,250000,500000,1000000] [--views]

One native REI-best search (rei_native.Search through rei.native_factorial; CONFIG = factorial | typed, as in NATIVE-2's
speed.py) on an unsolvable task in REI-best's context, grown slice by slice until the retained-program count reaches
each target. At each target: rei_native's per-component heap report (capacity-based), native allocation counts and live /
peak heap (a build with the `alloc-stats` feature), process working set and peak, generated candidates and throughput.
With --views: the cost of the Python-side reconstruction NATIVE-2 still does (trials and levels materialized as Python
lists; tracemalloc and working-set delta), measured once at the end. Run with the measurement build on sys.path (see
the note in NOTES.md); without it, allocation counts are reported as null.
"""
import json, sys, time, tracemalloc
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'NATIVE-2-factorial'), str(ROOT / 'native' / 'harness')]
from rei import native_enum  # noqa: E402,F401  (puts the default build on sys.path unless another is already first)
import rei_native  # noqa: E402
import speed as S  # noqa: E402
import factorial_equiv as FE  # noqa: E402
from rei import native_factorial as NF  # noqa: E402
from exnihilo import typed  # noqa: E402


def mb(x): return round(x / 2 ** 20, 2)


def main():
    a = sys.argv[1:]
    name = a[0]
    NF.COMPACT = '--compact' in a
    targets = [int(x) for x in (a[a.index('--targets') + 1] if '--targets' in a else '10000,50000,100000,250000,500000,1000000').split(',')]
    rows = []
    with S.context() as (rei, cfgs):
        cname, cfg = cfgs[name]
        cls = NF.NativeTypedEnumerator if cname == 'typed' else NF.NativeFactorialEnumerator
        typed.S2_VERSION[0] = cfg.get('s2', 'v1')
        e = cls({'t': {'train': S.XS, 'probe': S.XS}})
        e = FE.setup(cls, cfg, S.XS, S.TASK, None)
        e.slice(cands=1)                                       # build the native search
        ne = e._ne
        base_peak, base_ws = S.peak_ws(); a0 = rei_native.alloc_stats(True)
        t0 = time.perf_counter(); step = 20000
        for target in targets:
            while ne.memory_report()['count: cached objects'] < target:
                e.slice(cands=step)
                if e.found is not None: raise SystemExit('found a program: choose another task')
                step = min(step * 2, 400000)
            rep = ne.memory_report(); peak, ws = S.peak_ws(); al = rei_native.alloc_stats(False)
            comp = {k: v for k, v in rep.items() if not k.startswith(('count:', 'size_of', 'inputs', 'estimate:'))}
            heap = sum(comp.values()); kept = rep['count: cached objects']
            rows.append({'config': name, 'target': target, 'retained': kept, 'objects': rep['count: objects'], 'generated': e.generated,
                         'executed': e.n, 'levels_done': e.done, 'seconds': round(time.perf_counter() - t0, 2),
                         'cands_per_s': round(e.generated / (time.perf_counter() - t0)),
                         'heap_mb_by_component': {k: mb(v) for k, v in sorted(comp.items(), key=lambda x: -x[1])},
                         'heap_mb': mb(heap), 'heap_bytes_per_retained': round(heap / kept),
                         'working_set_mb': mb(ws), 'working_set_growth_mb': mb(ws - base_ws), 'peak_working_set_mb': mb(peak),
                         'process_bytes_per_retained': round((ws - base_ws) / kept),
                         'native_allocs': None if al is None else al[0] - a0[0], 'native_live_mb': None if al is None else mb(al[2]),
                         'native_peak_mb': None if al is None else mb(al[3]),
                         'sizes': {k: v for k, v in rep.items() if k.startswith('size_of') or k == 'inputs'},
                         'values': {k: v for k, v in rep.items() if 'value' in k and k.startswith(('count:', 'estimate:'))}})
            print(json.dumps(rows[-1]), flush=True)
        if '--views' in a:
            ws0 = S.peak_ws()[1]; tracemalloc.start()
            tv = e.trials; lv = e.levels
            cur, pk = tracemalloc.get_traced_memory(); tracemalloc.stop(); ws1 = S.peak_ws()[1]
            print(json.dumps({'python_views': {'trials': len(tv), 'level_entries': sum(len(x) for x in lv['t'].values()),
                                               'tracemalloc_mb': mb(cur), 'tracemalloc_peak_mb': mb(pk), 'working_set_delta_mb': mb(ws1 - ws0),
                                               'bytes_per_retained': round(cur / max(1, rows[-1]['retained']))}}), flush=True)


if __name__ == '__main__':
    main()
