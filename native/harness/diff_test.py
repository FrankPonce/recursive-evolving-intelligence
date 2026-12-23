"""Differential test and speed comparison: rei_native.Kernel vs the Python reference kernel (exnihilo.cosmos.execute).

    python diff_test.py TRACE.jsonl [--fuzz 200000] [--seed 0] [--native-path DIR]

1. Corpus replay: every (program, input) of a recorded trace (record_trace.py) through the native kernel; output dump
   and exception class must equal the recorded Python result. Run twice: native operators on, and off (evaluator only).
2. Fuzz: random programs (typed and untyped trees over the context's operators) on adversarial inputs (negative and
   float numbers, bools, nested lists, text, records), compared against the live Python kernel.
3. Serialization fuzz: random values, native dump vs cosmos.dump.
4. Speed: the same (program, input) pairs through both kernels, wall time, unprofiled.
Any mismatch is printed and counted; the native kernel is usable only with 0 mismatches.
"""
import json, random, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import bench
from exnihilo import cosmos
from exnihilo.cosmos import dump, execute

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)


def py_run(pairs):
    out = []
    for p, x in pairs:
        try: out.append((dump(execute(p, x, {})), None))
        except ERR as e: out.append((None, type(e).__name__))
    return out


def compare(name, pairs, ref, got, show=5):
    bad = [(i, ref[i], tuple(got[i])) for i in range(len(pairs)) if tuple(ref[i]) != tuple(got[i])]
    print(f'{name}: {len(pairs)} evaluations, {len(bad)} mismatches', flush=True)
    for i, r, g in bad[:show]:
        print('   program', json.dumps(pairs[i][0])[:200], '\n   input  ', json.dumps(pairs[i][1])[:160],
              '\n   python ', r, '\n   native ', g)
    return len(bad)


def rand_value(rng, depth=0):
    r = rng.random()
    if depth > 2 or r < 0.45:
        c = rng.random()
        if c < 0.45: return rng.choice([0, 1, -1, 2, 3, 7, -5, 10, 100, 999999999, -1000000000, 10 ** 12, 10 ** 12 + 1])
        if c < 0.7: return rng.choice([0.0, -0.0, 0.5, -2.5, 1e-05, 0.1, 3.0, 1e12, 123.456, 1e-7, 2.5e-3, 1e15])
        if c < 0.8: return rng.choice([True, False])
        if c < 0.9: return rng.choice(['', 'a b', 'Héllo\nWorld', 'x\ty', '\u00e9\u4e2d\U0001F600', '"q"\\'])
        return None
    if r < 0.85:
        return [rand_value(rng, depth + 1) for _ in range(rng.randint(0, 6))]
    return {rng.choice(['a', 'b', 'k', 'zz', 'é']): rand_value(rng, depth + 1) for _ in range(rng.randint(0, 3))}


def rand_input(rng):
    c = rng.random()
    if c < 0.5: return [rng.randint(-20, 20) for _ in range(rng.randint(0, 8))]
    if c < 0.65: return [rng.choice([rng.randint(-9, 9), rng.uniform(-50, 50), round(rng.uniform(-5, 5), 1)]) for _ in range(rng.randint(0, 7))]
    if c < 0.8: return [[rng.randint(-5, 5), rng.randint(-5, 5)] for _ in range(rng.randint(0, 5))]
    return rand_value(rng)


def rand_program(rng, ops, higher, depth=0):
    if depth >= rng.randint(1, 5) or rng.random() < 0.15:
        return ['input']
    if higher and rng.random() < 0.12:
        h = rng.choice(higher); _, _, args, _, _ = cosmos.HIGHER[h]
        return [h, rand_program(rng, ops, [], depth + 1)] + [rand_program(rng, ops, higher, depth + 1) for _ in args]
    o = rng.choice(ops); ar = len(cosmos.OPS[o][0])
    return [o] + [rand_program(rng, ops, higher, depth + 1) for _ in range(ar)]


def load_native(path):
    if path: sys.path.insert(0, path)
    import rei_native
    return rei_native


def main():
    a = sys.argv[1:]
    trace = a[0]; nfuzz = int(a[a.index('--fuzz') + 1]) if '--fuzz' in a else 100000
    seed = int(a[a.index('--seed') + 1]) if '--seed' in a else 0
    rn = load_native(a[a.index('--native-path') + 1] if '--native-path' in a else str(ROOT / 'native/rei_native/target/pyimport'))
    total_bad = 0
    with bench._search_contexts():
        K = rn.Kernel(cosmos.OPS, cosmos.HIGHER); K0 = rn.Kernel(cosmos.OPS, cosmos.HIGHER, disable_native=True)
        print('operators through Python:', K.python_ops())
        rows = [json.loads(l) for l in open(trace)]
        pairs = [(r['p'], r['x']) for r in rows]; ref = [(r['out'], r['err']) for r in rows]
        total_bad += compare('corpus, native operators', pairs, ref, K.execute_pairs([list(p) for p in pairs]))
        total_bad += compare('corpus, evaluator only', pairs, ref, K0.execute_pairs([list(p) for p in pairs]))

        rng = random.Random(seed); ops = sorted(cosmos.OPS); hi = sorted(cosmos.HIGHER)
        progs = [r['p'] for r in rows[::50]]
        fz = []
        for i in range(nfuzz):
            p = rand_program(rng, ops, hi) if i % 2 else rng.choice(progs)
            fz.append((p, rand_input(rng)))
        total_bad += compare('fuzz (random and corpus programs, adversarial inputs)', fz, py_run(fz), K.execute_pairs([list(p) for p in fz]))

        vals = [rand_value(rng) for _ in range(20000)]; bad = 0
        for v in vals:
            try: r = dump(v)
            except ValueError: r = None
            try: g = K.dump(v)
            except RuntimeError: g = None
            if r != g:
                bad += 1
                if bad <= 5: print('   dump mismatch', repr(v)[:120], r, g)
        print(f'serialization fuzz: {len(vals)} values, {bad} mismatches'); total_bad += bad

        sample = pairs[:200000]; lp = [list(p) for p in sample]
        t0 = time.perf_counter(); py_run(sample); tp = time.perf_counter() - t0
        t0 = time.perf_counter(); K.execute_pairs(lp); tn = time.perf_counter() - t0
        t0 = time.perf_counter(); K0.execute_pairs(lp); te = time.perf_counter() - t0
        print(f'speed on {len(sample)} corpus evaluations: python {tp:.2f} s, native {tn:.2f} s (x{tp / tn:.1f}), '
              f'evaluator-only {te:.2f} s (x{tp / te:.1f})')
    print('TOTAL MISMATCHES', total_bad)
    sys.exit(1 if total_bad else 0)


if __name__ == '__main__':
    main()
