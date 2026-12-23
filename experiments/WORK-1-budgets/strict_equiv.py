"""Native strict-v1 execution (fast path + abort to Python) vs the Python reference under strict-v1, with DETAIL on:
values, exception classes, node counts, strict.COUNTS and strict.DETAIL increments. Corpus + adversarial fuzz."""
import json, random, sys, time
sys.path[:0] = ['D:/Repos/REI', 'D:/Repos/REI/native/harness']
from rei import engine  # noqa: F401
from rei import native_exec as nx, bench
from rei.work import counting_execute
from exnihilo import cosmos, strict
from exnihilo.cosmos import dump
import diff_test as DT
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
assert nx.ready
rows = [json.loads(l) for l in open(sys.argv[1])]
nfuzz = int(sys.argv[2]) if len(sys.argv) > 2 else 200000
real = cosmos.execute
got = [0]; pyc = counting_execute(lambda n: got.__setitem__(0, n), real=real)


def run(f, p, x):
    c0, d0 = dict(strict.COUNTS), dict(strict.DETAIL)
    try: r = (dump(f(p, x)), None)
    except ERR as e: r = (None, type(e).__name__)
    dc = {k: strict.COUNTS[k] - c0.get(k, 0) for k in strict.COUNTS if strict.COUNTS[k] != c0.get(k, 0)}
    dd = {k: strict.DETAIL[k] - d0.get(k, 0) for k in strict.DETAIL if strict.DETAIL[k] != d0.get(k, 0)}
    return r, dc, dd


with bench._search_contexts(), strict.installed('strict-v1'):
    strict.DETAIL_ON[0] = True
    K = nx.kernel(); assert K is not None, 'no strict kernel'
    rng = random.Random(5); ops = sorted(cosmos.OPS); hi = sorted(cosmos.HIGHER)
    pairs = [(r['p'], r['x']) for r in rows] + [(DT.rand_program(rng, ops, hi) if i % 2 else rows[rng.randrange(len(rows))]['p'], DT.rand_input(rng)) for i in range(nfuzz)]
    bad = 0; aborts = 0; tp = tn = 0.0
    for p, x in pairs:
        m = {'nodes': 0, 'bytes': 0}; tok = cosmos._meter.set(m); t0 = time.perf_counter()
        try: ref = run(lambda p, x: real(p, x, {}), p, x)
        finally: cosmos._meter.reset(tok)
        t1 = time.perf_counter()

        def native(p, x):
            st, v, n = K.execute_one(p, x)
            if st == 2:
                nonlocal_abort[0] += 1
                return pyc(p, x, {})
            got[0] = n
            if st == 0: return v
            raise v
        nonlocal_abort = [0]
        out = run(native, p, x); t2 = time.perf_counter(); aborts += nonlocal_abort[0]
        tp += t1 - t0; tn += t2 - t1
        if out != ref or got[0] != m['nodes']:
            bad += 1
            if bad <= 3: print('MISMATCH', json.dumps(p)[:120], json.dumps(x)[:60], ref, out, m['nodes'], got[0])
    strict.DETAIL_ON[0] = False
print(f'{len(pairs)} strict evaluations ({len(rows)} corpus + {nfuzz} fuzz): {bad} mismatches (values, errors, nodes, COUNTS, DETAIL); '
      f'{aborts} aborted to Python ({100 * aborts / len(pairs):.1f} %); python {tp:.1f} s, native+abort {tn:.1f} s (x{tp / tn:.1f})')
