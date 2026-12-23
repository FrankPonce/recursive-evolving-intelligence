"""SEEDED-1: level-0 seeds for BIDIR's forward enumerator (rei/seeds.py) and the enumerator choice in Rei._bidir.
No solving: the Python enumerator on tiny cases."""
import unittest

from rei import engine  # noqa: F401
from rei import seeds, solver, work as W
from exnihilo import search

X = ['input']
XS = [[3, 1, 2], [5, 4], [1, 1, 7, 2]]


def fresh():
    return search.Enumerator({'t': {'train': XS, 'probe': XS}})


class Seeds(unittest.TestCase):
    def test_off_changes_nothing(self):
        e = fresh(); before = {k: list(v) for k, v in e.levels['t'].items()}
        self.assertFalse(seeds.active())
        self.assertEqual(seeds.apply(e), 0)
        self.assertEqual({k: list(v) for k, v in e.levels['t'].items()}, before)

    def test_seed_enters_level_zero_with_dedup_and_types(self):
        e = fresh()
        with seeds.seeded([('sort', X), ('flatten', X), ('abs', X), ('sort', X)]):
            kept = seeds.apply(e)
        progs = [p for p, _ in e.levels['t'][0]]
        self.assertIn(['sort', X], progs)                       # kept
        self.assertNotIn(['flatten', X], progs)                 # same behaviour as the input (flat lists): dropped
        self.assertNotIn(['abs', X], progs)                     # does not fit a list input: dropped
        self.assertEqual(kept, 1)                               # the repeated seed is a repeated behaviour: dropped
        self.assertEqual(seeds.SEEDS[0], ())                    # restored

    def test_seed_is_built_on_one_level_lower(self):
        target = [sorted(x)[::-1] for x in XS]                  # reverse(sort(x))
        def first_level(seed):
            e = fresh()
            with seeds.seeded(seed):
                seeds.apply(e)
            for lvl in range(1, 4):
                e.run(1e9, max_level=lvl, start=lvl)
                if any(search.outputs(t['program'], XS) == target for t in e.trials):
                    return lvl
        self.assertEqual(first_level([]), 2)
        self.assertEqual(first_level([('sort', X)]), 1)

    def test_seed_is_charged(self):
        m = W.Meter()
        with W.work_mode(m):
            e = fresh()
            g0, x0 = m.c['generated'], m.c['executed']
            with seeds.seeded([('sort', X)]):
                seeds.apply(e)
            self.assertEqual((m.c['generated'] - g0, m.c['executed'] - x0), (1, 1))

    def test_restored_after_exception(self):
        with self.assertRaises(ValueError):
            with seeds.seeded([('sort', X)]):
                raise ValueError('boom')
        self.assertFalse(seeds.active())


class EnumeratorChoice(unittest.TestCase):
    def test_native_only_when_off(self):
        class Native:
            @staticmethod
            def eligible():
                return True
        old = solver.BIDIR_ENUMERATOR
        try:
            solver.BIDIR_ENUMERATOR = Native
            self.assertIs(solver._bidir_enumerator([]), Native)                  # off: unchanged choice
            self.assertIs(solver._bidir_enumerator([('list', X)]), search.Enumerator)
            with seeds.seeded([('sort', X)]):
                self.assertIs(solver._bidir_enumerator([]), search.Enumerator)   # on: the exact Python reference
        finally:
            solver.BIDIR_ENUMERATOR = old


if __name__ == '__main__':
    unittest.main()
