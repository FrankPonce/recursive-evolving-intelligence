"""bench_mode without CPU pinning, so that several runs can share a machine (each run would pin its workers to the same first
cores). Only for work budgets: their results do not depend on time.

    python unpinned.py TREE OUT [bench_mode arguments]      TREE = the code to run (this checkout or the one before the fix)

This file adds TREE to the path and nothing else: a spawned worker imports it again, and must get TREE's rei. Without python
-I, which ignores PYTHONHASHSEED."""
import sys
from pathlib import Path

if __name__ == '__main__':
    if sys.flags.ignore_environment: sys.exit('run without -I / -E')
    tree = Path(sys.argv[1]).resolve()
    sys.path[:0] = [str(tree), str(tree / 'experiments' / 'EXT-3')]
    import bench_mode
    from rei import bench
    assert Path(bench.__file__).resolve().is_relative_to(tree), bench.__file__
    topology = bench.topology
    bench.topology = lambda *a, **k: dict(topology(*a, **k), affinity_supported=False)
    bench_mode.main(sys.argv[2:])
