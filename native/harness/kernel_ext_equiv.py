"""rei_native.Kernel with the extended higher-order operators (rei.native_exec.EXTENDED_HIGHER) vs the reference.

    python -I kernel_ext_equiv.py [--programs 4000] [--seed 0]

Context: REI-best's (language v2 + REI extras + named library entries; the peer context with folds, numeric, typed row
operators), plain and strict-v1. Programs: the kept programs of REI-best's own enumerators (TypedEnumerator with row
pools, FactorialEnumerator) on list and row tasks, so every operator of the context occurs, including the 8 new ones
(e_map, e_mapn, e_filter, e_fold0, e_reduce, e_scan0, e_fold2, e_fold2h). Inputs: adversarial lists (empty, negative,
large, floats, booleans, rows, ragged and nested rows, text). Each (program, input) is run by work mode's exact counting
copy of cosmos.execute and by Kernel.execute_one (status 2 = abort to the Python path, then the counting copy's result
is what work mode returns): value or error class, and node count. A third of the cases add a private library (cosmos
`lib`) whose entries call each other and the program.
"""
import contextlib, json, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'harness')]
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import limits as _limits; _limits.from_argv(sys.argv)  # noqa: E402  --limits legacy-256|seq-8192
from rei import native_exec as nx
import factorial_equiv as FE
from rei.work import counting_execute
from rei.solver import language
from exnihilo import construction, cosmos, reasoning, strict, typed
from exnihilo.cosmos import IDENT, dump
from exnihilo.genesis import _ctx

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
NEW = ('e_map', 'e_mapn', 'e_filter', 'e_fold0', 'e_reduce', 'e_scan0', 'e_fold2', 'e_fold2h')


def inputs(rng):
    k = rng.randrange(9)
    if k == 0: return []
    if k == 1: return [rng.randint(-9, 9) for _ in range(rng.randint(1, 8))]
    if k == 2: return [rng.choice([0, 1, 10 ** 6, -10 ** 6, 999999999999, 3]) for _ in range(rng.randint(1, 6))]
    if k == 3: return [rng.choice([0.5, -2.25, 3, 7, 1e11]) for _ in range(rng.randint(1, 5))]
    if k == 4: return [rng.choice([True, False, 1, 0]) for _ in range(rng.randint(1, 5))]
    if k == 5: return [[rng.randint(0, 9) for _ in range(rng.randint(0, 4))] for _ in range(rng.randint(1, 5))]
    if k == 6: return [[rng.randint(0, 9), rng.randint(0, 9)] for _ in range(rng.randint(1, 5))]
    if k == 7: return [[[rng.randint(0, 3)]], [1, [2]], [3]]
    return ['ab', 'c', 'ab']


def programs(rng, n, g):
    """Kept programs of REI-best's enumerators on a few list and row tasks."""
    out = {}
    tasks = [{'cases': [{'input': x, 'output': [rng.randint(0, 50)]} for x in xs]} for xs in
             ([[3, 1, 4, 1, 5], [2, 7, 1], [6, 2], [0, 0, 3]], [[[1, 2], [3]], [[4, 5, 6]], [[7], [8, 9]]],
              [[[2, 5], [1, 1], [3, 0]], [[4, 4]], [[0, 9], [9, 0]]], [[5, 5, 2, 8], [1], [9, 3, 3]])]
    for task in tasks:
        xs = [c['input'] for c in task['cases']]
        for cls, cfg in ((typed.TypedEnumerator, {'typed': True, 'prune_true': True}), (construction.FactorialEnumerator, {})):
            typed.S2_VERSION[0] = 'v2'
            e = FE.setup(cls, cfg, xs, task, g)
            e.slice(cands=n)
            for lv in e.levels['t'].values():
                for q, k in lv:
                    out[dump(q)] = q
    progs = list(out.values()); rng.shuffle(progs)
    return progs


def make_lib(rng, progs):
    lib = {}
    for i in range(rng.randint(1, 3)):
        body = rng.choice(progs)
        if lib and rng.random() < 0.5: body = [rng.choice(list(lib)), body]
        lib[f'd_dep{i}'] = {'program': body, 'input_kind': 'list', 'output_kind': 'list'}
    return lib


def main():
    a = sys.argv[1:]
    n = int(a[a.index('--programs') + 1]) if '--programs' in a else 4000
    seed = int(a[a.index('--seed') + 1]) if '--seed' in a else 0
    rng = random.Random(seed)
    assert nx.ready
    rei = FE.make_rei(); rei._load_memory()
    got = [0]; pyc = counting_execute(lambda k: got.__setitem__(0, got[0] + k))
    totals = {}
    with language(), rei._named():
        for mode in ('strict', 'plain'):
            ctx = reasoning._context('macfac-v1', rei.g) if mode == 'strict' else contextlib.ExitStack()
            with ctx:
                if mode == 'plain':
                    from exnihilo import folds, numeric
                    ctx.enter_context(_ctx(rei.g.state['substrate'])); ctx.enter_context(folds.installed())
                    ctx.enter_context(numeric.installed()); ctx.enter_context(typed.installed())
                nx.EXTENDED_HIGHER = False
                assert nx.kernel() is None                       # without the extension, no kernel in this context
                nx.EXTENDED_HIGHER = True
                K = nx.kernel(); assert K is not None
                progs = programs(rng, n, rei.g)
                with_new = sum(any(op in dump(p) for op in NEW) for p in progs)
                bad = aborts = cases = 0
                for i, p in enumerate(progs):
                    for _ in range(4):
                        x = inputs(rng); lib = make_lib(rng, progs) if i % 3 == 0 else {}
                        q = [rng.choice(list(lib)), p] if lib and rng.random() < 0.5 else p
                        got[0] = 0
                        try: r1 = (dump(pyc(q, x, lib)), None)
                        except ERR as e: r1 = (None, type(e).__name__)
                        n1 = got[0]
                        st, v, n2 = K.execute_one(q, x, lib or None)
                        cases += 1
                        if st == 2:
                            aborts += 1; continue                 # work mode reruns the counting copy: exact by construction
                        r2 = (dump(v), None) if st == 0 else (None, type(v).__name__)
                        if r1 != r2 or n1 != n2:
                            bad += 1
                            if bad <= 5: print('MISMATCH', mode, json.dumps(q)[:160], json.dumps(x)[:60], r1, r2, n1, n2, flush=True)
                totals[mode] = {'programs': len(progs), 'with new ops': with_new, 'cases': cases, 'aborted to Python': aborts, 'mismatches': bad}
                print(mode, totals[mode], flush=True)
    nx.EXTENDED_HIGHER = False
    print('TOTAL', totals)


if __name__ == '__main__':
    main()
