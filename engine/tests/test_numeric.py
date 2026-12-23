import unittest

from exnihilo import cosmos, numeric
from exnihilo.cosmos import execute
from exnihilo.genesis import Genesis, _ctx

SUB = Genesis().state['substrate']

X = ['input']
S0, S1, E = ['d_head', X], ['d_nth', X, ['d_k1', X]], ['d_last', X]     # inside a fold2 step: [s0, s1, element]
# Kadane, state = [current run, best so far]: step [max(0, current + e), max(current, best)]; answer max(final state).
# The lagged best keeps nesting within the kernel's depth limit of 9 (cosmos.MAX_DEPTH).
KADANE = ['d_max', ['e_fold2', ['pair', ['d_max', ['pair', ['d_k0', X], ['add', S0, E]]], ['d_max', ['d_init', X]]], X]]


class NumericTest(unittest.TestCase):
    def test_division(self):
        with _ctx(SUB), numeric.installed():
            self.assertEqual(execute(['d_div', ['sum', X], ['length', X]], [2, 4, 6], {}), 4)
            self.assertEqual(execute(['d_div', ['sum', X], ['length', X]], [1, 2], {}), 1.5)
            self.assertEqual(execute(['d_div', ['sum', X], ['length', X]], [1, 1, 2], {}), 1.333333333333)
            self.assertEqual(execute(['d_floor', ['d_div', ['sum', X], ['length', X]]], [1, 2], {}), 1)
            with self.assertRaises(ValueError): execute(['d_div', ['sum', X], ['d_k0', X]], [1], {})

    def test_kadane_with_two_number_state(self):
        def ref(x):
            best = cur = 0
            for v in x: cur = max(0, cur + v); best = max(best, cur)
            return best
        with _ctx(SUB), numeric.installed():
            for x in ([1, -3, 4, -1, 2, 1, -5, 4], [-2, -1], [5], [2, -1, 2, -1, 2]):
                self.assertEqual(execute(KADANE, x, {}), ref(x))

    def test_fold2h_running_minimum(self):
        with _ctx(SUB), numeric.installed():
            p = ['d_head', ['e_fold2h', ['pair', ['d_min', ['pair', S0, E]], E], X]]
            self.assertEqual(execute(p, [5, 3, 8, 1, 4], {}), 1)
            with self.assertRaises(ValueError): execute(p, [], {})

    def test_off_by_default(self):
        self.assertNotIn('d_div', cosmos.OPS); self.assertNotIn('e_fold2', cosmos.HIGHER)
        with numeric.installed(): self.assertIn('d_div', cosmos.OPS)
        self.assertNotIn('d_div', cosmos.OPS)


if __name__ == '__main__':
    unittest.main()
