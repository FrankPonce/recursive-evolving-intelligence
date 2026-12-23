"""NATIVE-CORE 2c, repair for real time: where COMPOSE-1's and NEURO-C2's real time goes with the Python and the Rust pools. Information, no verdict.
    python stage_times.py SECONDS [compose|neuro ...]
Made-up tasks: the three of tests/test_const_compose.py and one more. One line per run. NEURO-C2's `pool` contains its `table`. stage_pools.AFTER
stands for everything after `enumerate`, divided by `read_and_test`."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rei import compose1, native_run, neuro_c2, solver, stage_pools  # noqa: E402
from exnihilo import backward  # noqa: E402

XS = [[3, 1, 2, 9], [5, 4, 9, 1, 0], [7, 7, 0], [2, 8, 6, 6, 1]]
F = {'sum': lambda x: [a + b for a, b in zip(x, x[::-1])], 'max': lambda x: [max(a, b) for a, b in zip(x, x[::-1])], 'mod': lambda x: [(a * b) % 7 for a, b in zip(x, x[::-1])],
     'twice': lambda x: sorted(x) + [len(x) * a for a in x]}
SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
rei = solver.Rei()
solver.warm_process(1.0)
spent = {}


def timed(obj, name, key):
    real = getattr(obj, name)

    def f(*a, **k):
        t = time.perf_counter()
        try: return real(*a, **k)
        finally: spent[key] = spent.get(key, 0.0) + time.perf_counter() - t
    setattr(obj, name, f)


timed(backward, 'build_table', 'table'); timed(neuro_c2, 'pool_from_enumerator', 'pool'); timed(neuro_c2, 'search', 'search')
real_first, real_enum = native_run.first_fit, stage_pools.enumerator


def first_fit(execute, programs, *a):
    t = time.perf_counter(); r = real_first(execute, programs, *a)
    if len(programs) > 256 or not spent.get('tested'): spent.update(test=time.perf_counter() - t, tested=r[0], tested_at=time.perf_counter())
    return r


def enumerator(*a):
    e = real_enum(*a); spent['e'] = e; run = e.run

    def go(*b, **k):
        t = time.perf_counter(); r = run(*b, **k); spent['enumerate'] = spent.get('enumerate', 0.0) + time.perf_counter() - t; spent['enumerated_at'] = time.perf_counter(); return r
    e.run = go
    return e


native_run.first_fit, stage_pools.enumerator = first_fit, enumerator
for module in (compose1, neuro_c2):
    if sys.argv[2:] and module.__name__.split('.')[1][:5] not in [a[:5] for a in sys.argv[2:]]: continue
    for name, f in F.items():
        for wall in ('python', 'native'):
            stage_pools.WALL = wall; spent.clear(); task = {'cases': [{'input': x, 'output': f(x)} for x in XS]}
            with solver.language(), (compose1.installed(S=True, witness=True, partial=True, pair=True) if module is compose1 else neuro_c2.installed(S=True)):
                rei._load_memory(); t0 = time.perf_counter(); p = module.stage(rei, task, SECONDS, None); total = time.perf_counter() - t0
            read = spent.get('tested_at', t0) - spent.get('enumerated_at', t0)
            print(json.dumps({'stage': module.__name__, 'task': name, 'pools': type(spent['e']).__name__, 'budget': SECONDS, 'total': round(total, 2), 'solved': p is not None, 'programs': spent['e'].n,
                              'enumerate': round(spent['enumerate'], 2), 'read_and_test': round(read, 2), 'table': round(spent.get('table', 0), 2), 'pool': round(spent.get('pool', 0), 2),
                              'search': round(spent.get('search', 0), 2), 'rest': round(total - spent['enumerate'] - read - sum(spent.get(k, 0) for k in (('table',) if module is compose1 else ('pool', 'search'))), 2),
                              'late': total > 1.05 * SECONDS}), flush=True)
