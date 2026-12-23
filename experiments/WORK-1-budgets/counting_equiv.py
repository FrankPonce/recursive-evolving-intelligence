"""counting_execute vs cosmos.execute under the kernel meter: outputs, error classes and node counts, on the trace corpus."""
import json, sys, time
sys.path.insert(0, 'D:/Repos/REI')
from rei import engine  # noqa: F401
from rei import bench
from rei.work import counting_execute
from exnihilo import cosmos
from exnihilo.cosmos import dump
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
rows = [json.loads(l) for l in open(sys.argv[1])]
got = [0]; ce = counting_execute(lambda n: got.__setitem__(0, n))
bad = 0; tk = tc = 0.0
with bench._search_contexts():
    for r in rows:
        m = {'nodes': 0, 'bytes': 0}; tok = cosmos._meter.set(m); t0 = time.perf_counter()
        try: a = (dump(cosmos.execute(r['p'], r['x'], {})), None)
        except ERR as e: a = (None, type(e).__name__)
        finally: cosmos._meter.reset(tok)
        t1 = time.perf_counter()
        try: b = (dump(ce(r['p'], r['x'], {})), None)
        except ERR as e: b = (None, type(e).__name__)
        t2 = time.perf_counter(); tk += t1 - t0; tc += t2 - t1
        if a != b or m['nodes'] != got[0]:
            bad += 1
            if bad <= 3: print('MISMATCH', r['p'], a, b, m['nodes'], got[0])
print(f'{len(rows)} evaluations, {bad} mismatches (outputs, errors, node counts); kernel+meter {tk:.1f} s, counting copy {tc:.1f} s (x{tk / tc:.2f})')
