"""Process start-up and cache-building overhead, measured in fresh spawned processes (observation only)."""
import sys, time, json
from multiprocessing import get_context


def measure(_):
    T = {}; t = time.perf_counter()
    sys.path.insert(0, 'D:/Repos/REI')
    from rei.solver import Rei, language, warm_process
    from exnihilo import macfac
    T['import rei'] = time.perf_counter() - t; t = time.perf_counter()
    rei = Rei(); T['construct REI (memory corpus built)'] = time.perf_counter() - t; t = time.perf_counter()
    with language():
        rei._load_memory(); T['load memory corpus into REI'] = time.perf_counter() - t; t = time.perf_counter()
        with rei._mctx():
            macfac.encode(rei.g)
        T['macfac cache build (cold)'] = time.perf_counter() - t; t = time.perf_counter()
        with rei._mctx():
            macfac.encode(rei.g)
        T['macfac cache (already warm)'] = time.perf_counter() - t
    t = time.perf_counter(); warm_process(1.0); T['warm_process(1.0) after the above'] = time.perf_counter() - t
    return {k: round(v, 2) for k, v in T.items()}


if __name__ == '__main__':
    with get_context('spawn').Pool(1, maxtasksperchild=1) as p:
        rs = p.map(measure, range(3))
    for k in rs[0]: print(f'{k}: ' + ', '.join(str(r[k]) for r in rs))
    t = time.perf_counter()
    with get_context('spawn').Pool(1, maxtasksperchild=1) as p: p.map(abs, [1])
    print('bare spawn of a worker process:', round(time.perf_counter() - t, 2))
