"""Native execution with cosmos `lib` (private dependencies) vs cosmos.execute under the kernel meter: values, errors and
node counts; plain and strict-v1; libraries whose entries call other entries."""
import contextlib, json, random, sys
sys.path[:0] = ['D:/Repos/REI', 'D:/Repos/REI/native/harness']
from rei import engine  # noqa: F401
from rei import native_exec as nx, bench
from rei.work import counting_execute
from exnihilo import cosmos, strict
from exnihilo.cosmos import dump
import diff_test as DT
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
rows = [json.loads(l) for l in open(sys.argv[1])][:200000]
listprogs = [r['p'] for r in rows[::40] if isinstance(r['x'], list)]
rng = random.Random(9); real = cosmos.execute; got = [0]; pyc = counting_execute(lambda n: got.__setitem__(0, n), real=real)


def make_lib():
    lib = {}
    for i in range(rng.randint(1, 4)):
        body = rng.choice(listprogs)
        if lib and rng.random() < 0.5: body = [rng.choice(list(lib)), body]          # an entry calling an earlier entry
        lib[f'd_dep{i}'] = {'program': body, 'input_kind': 'list', 'output_kind': rng.choice(['list', 'list', 'number'])}
    return lib


def call_prog(lib):
    names = list(lib); q = ['input']
    for _ in range(rng.randint(1, 3)):
        q = [rng.choice(names), q] if rng.random() < 0.6 else [rng.choice(['reverse', 'd_tail', 'd_nsort', 'sort']), q]
    return q


for mode in ('plain', 'strict-v1'):
    with bench._search_contexts(), (strict.installed('strict-v1') if mode != 'plain' else contextlib.nullcontext()):
        K = nx.kernel(); assert K is not None
        bad = aborts = 0; N = 60000
        for i in range(N):
            lib = make_lib(); p = call_prog(lib); x = DT.rand_input(rng) if i % 3 == 0 else rng.choice(rows)['x']
            m = {'nodes': 0, 'bytes': 0}; tok = cosmos._meter.set(m)
            try: a = (dump(real(p, x, lib)), None)
            except ERR as e: a = (None, type(e).__name__)
            finally: cosmos._meter.reset(tok)
            st, v, n = K.execute_one(p, x, lib)
            if st == 2:
                aborts += 1
                try: b = (dump(pyc(p, x, lib)), None)
                except ERR as e: b = (None, type(e).__name__)
                n = got[0]
            else:
                b = (dump(v), None) if st == 0 else (None, type(v).__name__)
            if a != b or n != m['nodes']:
                bad += 1
                if bad <= 3: print('MISMATCH', mode, json.dumps(p)[:100], json.dumps(lib)[:160], a, b, m['nodes'], n)
        print(f'{mode}: {N} evaluations with private libraries, {bad} mismatches (values, errors, nodes); {aborts} aborted to Python')
