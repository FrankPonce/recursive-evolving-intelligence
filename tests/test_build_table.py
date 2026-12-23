"""backward.build_table fast paths (native table from NativeEnumerator's cache; plain-int values without the JSON round
trip) build exactly the original table: same dict contents and order, nums and lists with exact value types."""
import json
import unittest

from tests.native_build import needs_native  # noqa: E402

from rei import engine  # noqa: F401
from rei import bench
from exnihilo import backward as BW, search

INPUTS = [[[3, 1, 2], [5, 4, 9, 1], [7, 7, 0]], [['b', 'a', 'b'], ['c'], ['a', 'a', 'z']], [[1.5, 2, -3], [0.25, 4], [7, 7.0, 1]],
          [[True, 1, 0], [False], [1, True]], [{'y': 1, 'x': [2, 3]}, {'b': 2, 'a': 1}, {'k': 0}], [[[1, 2], [3]], [[4]], [[0, 0], []]]]


def tables(e):
    out = []
    for fast in (True, False):
        BW.FAST_TABLE[0] = fast
        try: tab, nums, lists = BW.build_table(e)
        finally: BW.FAST_TABLE[0] = True
        out.append(json.dumps([list(tab.items()), nums, lists]))
    return out


class BuildTableTest(unittest.TestCase):
    @needs_native
    def test_fast_equals_original(self):
        from rei.native_enum import NativeEnumerator
        with bench._search_contexts():
            for xs in INPUTS:
                for E in (NativeEnumerator, search.Enumerator):
                    e = E({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(0.2)
                    fast, orig = tables(e)
                    self.assertEqual(fast, orig, (E.__name__, xs))
                    self.assertGreater(len(orig), 100)


if __name__ == '__main__':
    unittest.main()
