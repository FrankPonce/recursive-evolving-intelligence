import unittest

from exnihilo import cosmos, numeric, positional
from exnihilo.cosmos import execute
from exnihilo.genesis import Genesis, _ctx

X = ['input']; H, L, M = ['d_head', X], ['d_last', X], ['d_nth', X, ['d_k1', X]]
SUB = Genesis().state['substrate']


def ctx():
    import contextlib
    st = contextlib.ExitStack()
    for c in (_ctx(SUB), numeric.installed(), positional.installed()): st.enter_context(c)
    return st


class PositionalTest(unittest.TestCase):
    def test_index_and_window_maps(self):
        with ctx():
            self.assertEqual(execute(['e_mapi', ['d_mul', H, L], X], [5, 6, 7], {}), [0, 6, 14])          # x * i
            self.assertEqual(execute(['e_mapw', ['add', ['add', H, M], L], X], [1, 2, 3], {}), [4, 6, 8])   # left + x + right (edges padded)
            self.assertEqual(execute(['e_filteri', ['d_even', H], X], [9, 8, 7, 6], {}), [9, 7])         # even positions

    def test_local_maxima_and_running_min(self):
        with ctx():
            peak = ['e_filterw', ['d_gt', M, ['d_max', ['pair', H, L]]], X]
            self.assertEqual(execute(peak, [1, 5, 2, 8, 3], {}), [5, 8])
            rmin = ['e_scan2h', ['pair', ['d_min', ['pair', H, L]], L], X]
            self.assertEqual(execute(rmin, [5, 3, 8, 1, 4], {}), [5, 3, 3, 1, 1])
            with self.assertRaises(ValueError): execute(rmin, [], {})

    def test_bounded_fixed_point(self):
        with ctx():
            self.assertEqual(execute(['e_fix', ['d_tail', X], X], [1, 2, 3], {}), [])
            with self.assertRaises(ValueError): execute(['e_fix', ['d_cons', ['d_k1', X], X], X], [1], {})   # grows: never settles

    def test_numeric_sort(self):
        with ctx():
            self.assertEqual(execute(['sort', X], [10, 2, -3], {}), [-3, 10, 2])        # the pinned kernel sorts as text
            self.assertEqual(execute(['d_nsort', X], [10, 2, -3, -20], {}), [-20, -3, 2, 10])

    def test_off_by_default(self):
        self.assertNotIn('e_mapi', cosmos.HIGHER); self.assertNotIn('d_nsort', cosmos.OPS)
        with ctx(): self.assertIn('e_fix', cosmos.HIGHER); self.assertIn('d_nsort', cosmos.OPS)
        self.assertNotIn('e_mapi', cosmos.HIGHER); self.assertNotIn('d_nsort', cosmos.OPS)


if __name__ == '__main__':
    unittest.main()
