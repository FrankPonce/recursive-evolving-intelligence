"""Native pool build vs search.make_pools_count: identical pools (programs, levels, order) and, under strict-v1 with
DETAIL on, identical strict.COUNTS / strict.DETAIL increments; with and without learned list operators installed."""
import contextlib, sys, time
sys.path.insert(0, 'D:/Repos/REI')
from rei import engine  # noqa: F401
import rei.native_exec  # noqa: F401
from rei import bench, solver
from rei.native_enum import make_pools_count_native
from exnihilo import cosmos, search, strict
from exnihilo.cosmos import dump

bodies = [['reverse', ['d_tail', ['input']]], ['d_init', ['d_nsort', ['input']]], ['concat', ['input'], ['reverse', ['input']]]]
delta = lambda a, b: {k: b[k] - a.get(k, 0) for k in b if b[k] != a.get(k, 0)}
canon = lambda pools: dump(sorted([[list(k), v] for k, v in pools.items()], key=str))

with bench._search_contexts():
    for mode in ('plain', 'strict-v1'):
        for extra in (0, 3):
            added = []
            for i, b in enumerate(bodies[:extra]):
                n = f'd_ltest{i}'; cosmos.OPS[n] = (('list',), 'list', lambda x, b=b: solver.execute(b, x, {})); added.append(n)
            try:
                with (strict.installed('strict-v1') if mode != 'plain' else contextlib.nullcontext()):
                    strict.DETAIL_ON[0] = True
                    c0, d0 = dict(strict.COUNTS), dict(strict.DETAIL)
                    t0 = time.perf_counter(); py = search.make_pools_count(1500); t1 = time.perf_counter()
                    c1, d1 = dict(strict.COUNTS), dict(strict.DETAIL)
                    na = make_pools_count_native(1500); t2 = time.perf_counter()
                    c2, d2 = dict(strict.COUNTS), dict(strict.DETAIL)
                    strict.DETAIL_ON[0] = False
            finally:
                for n in added: del cosmos.OPS[n]
            diag = delta(c0, c1) == delta(c1, c2) and delta(d0, d1) == delta(d1, d2)
            print(f'{mode}, learned ops {extra}: pools identical {canon(py) == canon(na)}; strict diagnostics identical {diag} '
                  f'({sum(delta(c0, c1).values())} rejections); sizes {[len(v) for v in py.values()]}; '
                  f'python {t1 - t0:.2f} s native {t2 - t1:.2f} s (x{(t1 - t0) / (t2 - t1):.1f})')
