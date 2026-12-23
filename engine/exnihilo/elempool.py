"""Element-function pool v2 (docs/INVENTION_ENGINE.md 69.7). Default off; `installed()` like folds and numeric.

Every higher-order call (h_map, h_filter, e_*) takes its body from a pool built once per process by
`search.make_pools_count` (pinned). Instrumentation (`examples/reach_instrument.py`) found three defects there:
  1. the pool's observational equivalence runs on elements 0..99 only, so bodies that differ only on negatives
     (max(x, 0), abs x) collapse into the identity and are dropped;
  2. the pinned generator never builds [op, p, x] with the bare input LAST (0 - x is never made; section 61 fixed the
     same gap for whole programs in construction.CompleteEnumerator, but not for the pool);
  3. the 'novelty' prune rejects [op, q, q], so x*x and x+x never enter.
Pool v2 is built by the same count cap, over a domain with negatives (-50..49), with the missing calls added and the
'semantic' prune (observational equivalence alone). Nothing pinned changes: `installed()` pre-seeds the pool cache that
search.Enumerator.run reads (`search._POOLS[pool_key()]`) and restores it on exit. Enter it AFTER every context that
changes cosmos.OPS or cosmos.HIGHER, because the cache key depends on them.
"""
import contextlib

from . import cosmos, pulsar, search
from .cosmos import IDENT

DOMAIN = list(range(-50, 50)); PROBE = [-1, 0, 2]


class _Mini(search._CappedMini):
    def _gen(self, r, lvl):
        yield from super()._gen(r, lvl)
        lv = self.levels[r]
        for op, (ins, o, _) in sorted(cosmos.OPS.items()):                 # binary calls whose last argument is the input
            if len(ins) != 2 or ins[1] not in ('*', 'number'): continue
            rest = lvl - self.op_cost.get(op, 1)
            for p, k in lv.get(rest, []):
                if ins[0] in ('*', k): yield [op, p, list(IDENT)]


def make_pools_v2(cap=None, max_ops=3, domain=DOMAIN):
    cap = cap or pulsar.POOL['cap']; pools = {}
    for name, (fin, fout, args, out, _) in sorted(cosmos.HIGHER.items()):
        if (fin, fout) in pools: continue
        if fin != 'number': pools[(fin, fout)] = []; continue
        mini = _Mini({'e': {'train': list(domain), 'probe': PROBE}}, no_higher=True, prune='semantic'); mini.cap = cap
        try: mini.run(1e9, max_level=max_ops)
        except search._PoolCap: pass
        pools[(fin, fout)] = [(q, lvl) for lvl, items in sorted(mini.levels['e'].items()) if lvl >= 1
                              for q, k in items if fout == '*' or k == fout]
    return pools


_CACHE = {}        # pools v2 by pool key, kept for the process like search._POOLS


@contextlib.contextmanager
def installed():
    """Inside: every enumerator that builds its element pool (any peer, any language context entered later) gets pool
    v2. Swaps search.make_pools_count and the pool cache dict, both module globals read by the pinned run(); restores
    both on exit. Only the 'count' pool mode (reference and accelerated profiles) is affected."""
    old_make, old_cache = search.make_pools_count, search._POOLS
    search.make_pools_count = lambda cap, max_ops=3: make_pools_v2(cap, max_ops)
    search._POOLS = _CACHE
    try: yield
    finally: search.make_pools_count, search._POOLS = old_make, old_cache
