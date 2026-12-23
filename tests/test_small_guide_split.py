"""The shared guide split (experiments/SMALL-GUIDE/split.py): fixed values, so an accidental edit is caught."""
import importlib.util
import unittest
from pathlib import Path

_s = importlib.util.spec_from_file_location('sg_split', Path(__file__).resolve().parents[1] / 'experiments' / 'SMALL-GUIDE' / 'split.py')
S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
X = ['input']


class Split(unittest.TestCase):
    def test_constants_are_one_kind(self):
        thirty = ['d_mul', ['d_k3', X], ['d_mul', ['d_k5', X], ['d_k2', X]]]
        self.assertEqual(S.ops(['d_take', X, thirty]), {'d_take', 'input'})
        self.assertEqual(S.family(['d_take', X, thirty]), S.family(['d_take', X, ['d_k4', X]]))
        self.assertIn('d_mul', S.ops(['d_mul', ['d_head', X], ['d_k2', X]]))

    def test_parts_are_disjoint(self):
        a, b = ['reverse', ['d_tail', X]], ['d_snoc', X, ['length', X]]
        for p in (a, b):
            self.assertLessEqual(len({S.part(p, w) for w in range(200)} - {None}), 1)       # one part per family
        new = ['zip', X, X]
        self.assertEqual({S.part(new, w) for w in range(200)}, {None, 'new_ops'})

    def test_frozen(self):
        self.assertEqual(S.HELD_OUT_BASE, ('d_every2', 'd_product', 'd_scan', 'zip'))


if __name__ == '__main__':
    unittest.main()
