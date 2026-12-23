"""Can NEURO-C2 and COMPOSE-1 use the Rust enumerator that bidir uses already?      python probe_enumerator.py TASKS.jsonl EVERY SECS      (probe only; written for commit a786d60: since then the stages take their enumerator from rei.stage_pools)

Both stages call search.Enumerator, the Python class. Here the first enumerator each stage makes is rei.native_enum.NativeEnumerator instead. Every task is solved with both,
in alternating order; answers, charged units, every charged counter and the stages' own records are compared. Counters that are only recorded (work.RECORDED) may differ."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from rei import backend, bench, compose1, neuro_c2, solver, work  # noqa: E402
backend.apply('native3')
from exnihilo import cosmos, search  # noqa: E402
from rei.native_enum import NativeEnumerator  # noqa: E402

ON = [False]; N = {'native': 0, 'not eligible': 0}; T = {}


def wrap(m):
    real = m.stage; name = m.__name__.split('.')[-1]

    def stage(*a, **k):
        orig = search.Enumerator

        def first(cases, macros=()):
            search.Enumerator = orig
            if NativeEnumerator.eligible(): N['native'] += 1; return NativeEnumerator(cases, macros)
            N['not eligible'] += 1; return orig(cases, macros)
        if ON[0]: search.Enumerator = first
        t = time.perf_counter()
        try: return real(*a, **k)
        finally: search.Enumerator = orig; T[name, ON[0]] = T.get((name, ON[0]), 0) + time.perf_counter() - t
    m.stage = stage


for m in (compose1, neuro_c2): wrap(m)
tasks = [json.loads(x) for x in open(sys.argv[1], encoding='utf-8') if x.strip()][::int(sys.argv[2])]; secs = float(sys.argv[3])
solver.warm_process(1.0); rei = solver.Rei(mode='single-shot'); W = [0.0, 0.0]; bad = 0
with solver.language():
    bench.require_language()
    for i, t in enumerate(tasks):
        out = {}
        for on in ((False, True) if i % 2 else (True, False)):
            ON[0] = on; m = work.Meter(); compose1.LAST = neuro_c2.LAST = None; t0 = time.perf_counter()
            with work.work_mode(m), rei.exam(): r = rei.solve({'cases': t['cases']}, secs)
            W[on] += time.perf_counter() - t0
            out[on] = {'via': r.get('via'), 'program': r.get('program'), 'units': m.solves[-1].get('units'), 'counters': {k: m.c[k] for k in work.COUNTERS + ('exhausted',)}, 'compose1': compose1.LAST, 'neuro_c2': neuro_c2.LAST}
        a, b = (json.loads(json.dumps(out[x], default=str)) for x in (False, True))
        diff = [k if k != 'counters' else {x: (a[k][x], b[k][x]) for x in a[k] if a[k][x] != b[k][x]} for k in a if a[k] != b[k]]; bad += bool(diff)
        print(i, 'nc2' if b['neuro_c2'] else '', 'compose1' if b['compose1'] else '', 'EQUAL' if not diff else diff, flush=True)
print(f'{len(tasks)} tasks, {bad} differ; enumerators {N}; wall {W[0]:.1f} s Python, {W[1]:.1f} s Rust; stages', {f'{k[0]} {"Rust" if k[1] else "Python"}': round(v, 1) for k, v in T.items()})
sys.exit(bool(bad))
