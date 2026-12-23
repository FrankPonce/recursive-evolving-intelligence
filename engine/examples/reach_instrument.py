"""Why does REI miss small compositions? (docs/INVENTION_ENGINE.md 69.7, Astra's step 1)

For each target element function, check whether the higher-order element pool (the one every h_map/h_filter/e_* call
draws its body from) contains a body that BEHAVES like it on numbers including negatives, and if not, why:
  - never generated: the pinned enumerator never builds [op, p, x] with the bare input last, and the 'novelty' prune
    rejects [op, q, q];
  - pruned: the pool is built by observational equivalence on elements 0..99 only, so bodies that differ only on
    negatives (max(x, 0), abs(x)) collapse into the identity;
  - beyond the cap: the pool stops after a fixed count of candidates.
  python examples/reach_instrument.py [--lang v2]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import contextlib  # noqa: E402
from exnihilo import cosmos, elempool, positional, pulsar, search  # noqa: E402
from exnihilo.cosmos import execute, dump  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import memory_m3 as M3  # noqa: E402

X = ['input']
TARGETS = {'square x*x': ['d_mul', X, X], 'negate 0-x': ['subtract', ['d_k0', X], X], 'clamp max(x,0)': ['d_max', ['pair', X, ['d_k0', X]]],
           'abs': ['abs', X], 'double x+x': ['add', X, X], 'x+1': ['add', X, ['d_k1', X]], 'even': ['d_even', X], 'x mod 3': ['d_mod', X, ['d_k3', X]],
           'x div 3': ['d_div', X, ['d_k3', X]], 'x>5': ['d_gt', X, ['d_k5', X]], 'x>0': ['d_gt', X, ['d_k0', X]]}
DOM_POOL = list(range(100)); DOM_FULL = list(range(-60, 61))


def beh(p, dom):
    out = []
    for v in dom:
        try: out.append(dump(execute(p, v, {})))
        except Exception as e: out.append('err')
    return tuple(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--lang', choices=('canonical', 'v2'), default='canonical'); ap.add_argument('--pool', choices=('v1', 'v2'), default='v1'); a = ap.parse_args()
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork()
    with M3.ctx(g), (positional.installed() if a.lang == 'v2' else contextlib.nullcontext()):
        pools = search.make_pools_count(pulsar.POOL['cap']) if a.pool == 'v1' else elempool.make_pools_v2()
        out = {'pool_cap': pulsar.POOL['cap'], 'pools': {f'{k[0]}->{k[1]}': len(v) for k, v in pools.items()}, 'targets': {}}
        nn = pools.get(('number', 'number'), []) + pools.get(('number', '*'), []); nb = pools.get(('number', 'bool'), [])
        for name, t in TARGETS.items():
            tf, tp = beh(t, DOM_FULL), beh(t, DOM_POOL)
            pool = nb if tf[0] in ('true', 'false') else nn
            same_full = [q for q, _ in pool if beh(q, DOM_FULL) == tf]
            same_pool = [q for q, _ in pool if beh(q, DOM_POOL) == tp]
            idx = beh(X, DOM_POOL) == tp
            why = ('present' if same_full else 'pruned: equals identity on 0..99' if idx else
                   'pruned: a different body stands for it on 0..99' if same_pool else 'never generated or beyond cap')
            out['targets'][name] = {'in_pool_full_domain': bool(same_full), 'in_pool_0_99': bool(same_pool), 'why': why,
                                    'representative': same_pool[0] if same_pool else None}
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
