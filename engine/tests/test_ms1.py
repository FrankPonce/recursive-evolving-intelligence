import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'examples'))
import ms1_controller as M  # noqa: E402


class TestControllerSemantics(unittest.TestCase):
    def test_last_slice_takes_remainder(self):
        self.assertEqual(M.slices([['plain', 3], ['know', 1]], 10), [('plain', 3), ('know', 7)])
        self.assertEqual(M.slices([['plain', 12], ['know', 1]], 10), [('plain', 10)])

    def test_resume_accumulates_per_mode(self):
        tau = {'plain': 1.5, 'know': None}
        self.assertEqual(M.simulate([['plain', 1], ['know', 1], ['plain', 10]], tau), (1, 2.5))
        self.assertEqual(M.simulate([['know', 10]], tau), (0, 10.0))

    def test_pick_first_matching_rule(self):
        c = [[['lib_overlap', '>=', 0.5], [['know', 10]]], [['and', ['x', '>=', 1], ['y', '<', 2]], [['lib', 10]]], [['plain', 10]]]
        self.assertEqual(M.pick(c, {'lib_overlap': 0.6, 'x': 0, 'y': 0}), [['know', 10]])
        self.assertEqual(M.pick(c, {'lib_overlap': 0.1, 'x': 1, 'y': 1}), [['lib', 10]])
        self.assertEqual(M.pick(c, {'lib_overlap': 0.1, 'x': 1, 'y': 3}), [['plain', 10]])

    def test_discovery_finds_feature_split(self):
        rows = [{'f': {k: (1.0 if i < 5 else 0.0) for k in M.FEATS}, 'tau': {m: None for m in M.MODES}} for i in range(10)]
        for i, r in enumerate(rows): r['tau']['know' if i < 5 else 'plain'] = 8.0
        found, _, _, _, _ = M.discover(rows)
        self.assertEqual(M.evaluate(found['C1'], rows)[0], 10)
        self.assertLessEqual(M.evaluate(found['P'], rows)[0], 5)

    def test_interleave_covers_budget(self):
        self.assertGreaterEqual(sum(d for _, d in M.interleave()), M.BUDGET)


if __name__ == '__main__':
    unittest.main()
