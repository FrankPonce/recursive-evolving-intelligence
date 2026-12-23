"""rei.native_exec (Kernel.execute_one) vs cosmos.execute under the kernel meter: values, error classes, node counts."""
import json, sys, time
sys.path.insert(0, 'D:/Repos/REI')
from rei import engine  # noqa: F401
from rei import native_exec as nx, bench
from exnihilo import cosmos
from exnihilo.cosmos import dump
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
assert nx.ready
rows = [json.loads(l) for l in open(sys.argv[1])]
bad = 0; tk = tn = 0.0
with bench._search_contexts():
    K = nx.kernel()
    for r in rows:
        m = {'nodes': 0, 'bytes': 0}; tok = cosmos._meter.set(m); t0 = time.perf_counter()
        try: a = (dump(cosmos.execute(r['p'], r['x'], {})), None)
        except ERR as e: a = (None, type(e).__name__)
        finally: cosmos._meter.reset(tok)
        t1 = time.perf_counter(); st, v, n = K.execute_one(r['p'], r['x']); t2 = time.perf_counter()
        b = (dump(v), None) if st == 0 else (None, type(v).__name__)
        tk += t1 - t0; tn += t2 - t1
        if a != b or n != m['nodes']:
            bad += 1
            if bad <= 3: print('MISMATCH', r['p'], a, b, m['nodes'], n)
print(f'{len(rows)} evaluations, {bad} mismatches (values, errors, node counts); kernel+meter {tk:.1f} s, native {tn:.1f} s (x{tk / tn:.1f})')
