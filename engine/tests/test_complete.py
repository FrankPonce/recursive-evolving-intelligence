"""Differential test (Astra's audit P0-5): an exhaustive reference enumerator against the optimized ones.

The reference builds, level by level, every well-typed call over a reduced operator set from representatives of every
behaviour at lower levels (behaviour of a call depends only on its arguments' behaviours), with no generation shortcuts.
A complete enumerator must reach every reference behaviour by the same level.
"""
import contextlib
import itertools
import unittest

from exnihilo import complete, cosmos, search
from exnihilo.cosmos import IDENT, dump, infer, outputs

TRAIN = [[3, 1, 2], [5, 4], [7]]
SUBSET = ('reverse', 'sort', 'length', 'sum', 'add', 'concat', 'equal', 'd_k1', 'd_ifl', 'pair')


@contextlib.contextmanager
def ops_subset(names):
    from exnihilo.genesis import Genesis, _ctx
    with _ctx(Genesis().state['substrate']):
        saved = dict(cosmos.OPS); keep = {k: v for k, v in saved.items() if k in names}
        cosmos.OPS.clear(); cosmos.OPS.update(keep)
        try: yield
        finally: cosmos.OPS.clear(); cosmos.OPS.update(saved)


def reference(max_level):
    """behaviour key -> minimal level, over all well-typed calls (unary, binary, ternary), no OE shortcuts in generation."""
    rep = {0: [(list(IDENT), 'list')]}; seen = {dump(outputs(IDENT, TRAIN)): 0}
    for lvl in range(1, max_level + 1):
        rep[lvl] = []
        for op, (ins, o, _) in sorted(cosmos.OPS.items()):
            rest = lvl - 1; n = len(ins)
            for parts in itertools.product(range(rest + 1), repeat=n):
                if sum(parts) != rest: continue
                for args in itertools.product(*[rep[p] for p in parts]):
                    if not all(i in ('*', k) for i, (_, k) in zip(ins, args)): continue
                    q = [op] + [a for a, _ in args]
                    try: k = infer(q, 'list', {})
                    except ValueError: continue
                    key = dump(outputs(q, TRAIN))
                    if key not in seen: seen[key] = lvl; rep[lvl].append((q, k))
    return seen


class _Plus(search.Enumerator):
    def _gen(self, r, lvl):
        yield from super()._gen(r, lvl)
        yield from complete.missing_calls(self.levels[r], lvl, self.op_cost)


def reached(cls, max_level):
    e = cls({'t': {'train': TRAIN, 'probe': TRAIN}}, no_higher=True, prune='semantic'); e.pools = {}
    e.run(1e9, max_level=max_level); return {k: v for k, v in e.level_of['t'].items()}


class CompleteTest(unittest.TestCase):
    def test_pinned_generator_misses_reference_behaviours(self):
        with ops_subset(SUBSET):
            ref = reference(3); got = reached(search.Enumerator, 3)
        self.assertTrue([k for k, l in ref.items() if got.get(k, 99) > l])    # the gap Astra found is real

    def test_completed_generator_matches_reference(self):
        with ops_subset(SUBSET):
            ref = reference(3); got = reached(_Plus, 3)
        late = [k for k, l in ref.items() if got.get(k, 99) > l]
        self.assertEqual(late, [])

    def test_missing_calls_are_disjoint_from_pinned(self):
        with ops_subset(SUBSET):
            e = search.Enumerator({'t': {'train': TRAIN, 'probe': TRAIN}}, no_higher=True, prune='semantic'); e.pools = {}; e.run(1e9, max_level=2)
            for lvl in (1, 2, 3):
                a = {dump(q) for q in search.Enumerator._gen(e, 't', lvl)}; b = {dump(q) for q in complete.missing_calls(e.levels['t'], lvl, e.op_cost)}
                self.assertFalse(a & b)


if __name__ == '__main__':
    unittest.main()
