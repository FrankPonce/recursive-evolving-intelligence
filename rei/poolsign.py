"""POOL-SIGN: element-function pools whose sample contains negative values (experiments/POOL-SIGN/PREREG.md). Default OFF.

search.make_pools_count keeps one body per behavior on the elements 0..99 and typed.row_pools one per behavior on rows of
0..9, so bodies that differ only on negatives (abs x against x) collapse and all but the first are dropped. Inside
`installed()` both samples are extended with negative values; nothing else changes (same enumeration, candidate cap,
operator limit, novelty rule). The samples contain the old ones, so bodies distinguished before stay distinguished.
exnihilo.elempool's pool v2 changes the sample AND two other rules; this is the sample alone.

The engine's own caches are swapped for this module's, so signed and ordinary pools never mix in a process. Builds are
uncharged, as rei/work.py makes the ordinary ones.
"""
from __future__ import annotations

import contextlib
import random

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos, search, typed  # noqa: E402

DOMAIN = tuple(range(100)) + tuple(range(-1, -51, -1))
N_ROWS, ROW_SEED = 20, 3402
_POOLS, _ROW_POOLS = {}, {}


def make_pools(cap, max_ops=3):
    """search.make_pools_count over DOMAIN."""
    pools = {}
    for _, (fin, fout, *_r) in sorted(cosmos.HIGHER.items()):
        if (fin, fout) in pools: continue
        if fin != 'number': pools[(fin, fout)] = []; continue
        mini = search._CappedMini({'e': {'train': list(DOMAIN), 'probe': [0, 1, 2]}}, no_higher=True); mini.cap = cap
        try: mini.run(1e9, max_level=max_ops)
        except search._PoolCap: pass
        pools[(fin, fout)] = [(q, lvl) for lvl, items in sorted(mini.levels['e'].items()) if lvl >= 1
                              for q, k in items if fout == '*' or k == fout]
    return pools


def _uncharged(fn):
    def build(*a, **k):
        from rei import work
        m = work.active()
        return fn(*a, **k) if m is None else work._excluded(m, 'poolsign.' + fn.__name__, fn, a, k)
    return build


@contextlib.contextmanager
def installed():
    old = search.make_pools_count, search._POOLS, typed.sample_rows, typed._ROW_POOLS
    ordinary = typed.sample_rows

    def sample_rows(*a, **k):
        rng = random.Random(ROW_SEED); rows = list(ordinary(*a, **k)); n = len(rows) + N_ROWS
        while len(rows) < n:
            r = [rng.randint(-9, 9) for _ in range(rng.randint(1, 8))]
            if r not in rows: rows.append(r)
        return rows
    search.make_pools_count, search._POOLS, typed.sample_rows, typed._ROW_POOLS = _uncharged(make_pools), _POOLS, sample_rows, _ROW_POOLS
    try:
        yield
    finally:
        search.make_pools_count, search._POOLS, typed.sample_rows, typed._ROW_POOLS = old
