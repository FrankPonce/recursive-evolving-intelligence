"""SELECTION-COUNT definitions (experiments/SELECTION-COUNT/count.py) on made-up visible cases."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments', 'SELECTION-COUNT'))
import count as C  # noqa: E402

XS = [[2, 0, 1, 5], [1, 1, 3, 0, 2], [0, 4, 2], [3, 3, 1, 0, 6, 1]]


def cases(f):
    return [{'input': x, 'output': f(x)} for x in XS]


class Definitions(unittest.TestCase):
    def test_prefix_by_first_element_is_strict(self):
        lo, st, al, af, form = C.classify(cases(lambda x: x[:x[0]]))
        self.assertTrue(lo and st); self.assertEqual(form, ('input', 'prefix'))

    def test_cut_at_first_zero_is_loose_not_strict(self):
        lo, st, *_ = C.classify(cases(lambda x: x[:x.index(0)]))
        self.assertTrue(lo); self.assertFalse(st)

    def test_constant_or_length_based_is_not_loose(self):
        for f in (lambda x: x[:2], lambda x: x[:-1], lambda x: x[1:]):
            lo, st, al, af, _ = C.classify(cases(f))
            self.assertFalse(lo or st or al)

    def test_element_by_count_and_ambiguity(self):
        lo, st, al, af, _ = C.classify(cases(lambda x: sorted(x)[sum(1 for e in x if e % 2 == 1)]))
        self.assertTrue(al and af and not st)                  # a repeated value: ambiguous, kept out of strict
        amb = [{'input': [5, 5, 1], 'output': 5}, {'input': [2, 7, 7, 7], 'output': 7}, {'input': [4, 4], 'output': 4}]
        lo, st, al, af, _ = C.classify(amb)
        self.assertFalse(st); self.assertTrue(al)

    def test_suffix_by_sum_is_strict(self):
        xs = [[1, 0, 2, 9], [0, 1, 7, 8, 3], [2, 4, 6, 5, 8]]
        cs = [{'input': x, 'output': x[len(x) - sum(1 for e in x if e % 2):]} for x in xs]     # length = count of odd
        self.assertTrue(C.classify(cs)[1])

    def test_relative_form(self):
        self.assertTrue(C.relative_expresses(cases(lambda x: [e for e in x if e > x[0]])))
        self.assertFalse(C.relative_expresses(cases(lambda x: x[:x[0]])))
        self.assertIsNone(C.relative_expresses(cases(lambda x: x[x[0] % len(x)])))

    def test_shuffle_uses_fixed_seeds(self):
        cs = cases(lambda x: x[:x[0]])
        a = C.classify(cs, random.Random('3:t'))[1]; b = C.classify(cs, random.Random('3:t'))[1]
        self.assertEqual(a, b)


if __name__ == '__main__':
    unittest.main()
