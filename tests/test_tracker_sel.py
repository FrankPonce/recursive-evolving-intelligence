"""TRACKER-SEL unit checks (no torch): pre-reappearance features never read the reappearance frame, the headroom table
arithmetic, and the selector tree on a separable toy set."""
import importlib.util
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('tsel', ROOT / 'experiments' / 'TRACKER-SEL' / 'headroom.py')
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)


def _seq(n=20):
    x = [[1.0] + [0.0] * 15 for _ in range(n)]
    for k in range(n):
        x[k][5] = 0.6; x[k][8] = 1.0 if k % 2 else 0.0; x[k][11] = 2 / 16
    return {'x': x, 'ticks': list(range(n)), 'T': [None if k % 3 == 0 else (0.0, (0.0, 0.0)) for k in range(n)]}


class TestTrackerSel(unittest.TestCase):
    def test_features_exclude_reappearance_frame(self):
        s = _seq(); e = {'k_end': 12, 'gap_frames': 5, 'type': 'natural', 'span': 1}
        f1 = H.features(e, s)
        s['x'][12][5] = 99.0; s['T'][12] = None                      # changing the reappearance frame changes nothing
        self.assertEqual(f1, H.features(e, s))
        self.assertEqual(f1['frames_unseen'], 4)

    def test_headroom_arithmetic(self):
        ev = lambda: {'source': 'kinematic', 'moving': False, 'type': 'synthetic', 'span': 5, 'ticks_hidden': 5}
        rows = [{'event': ev(), 'err': {'geometric': g, 'gru': n}} for g, n in [(100, 900), (900, 100), (500, 500)]]
        t = H.headroom_table(rows)['all']
        self.assertEqual(t['median_geometric'], 500.0); self.assertEqual(t['median_oracle'], 100.0)
        self.assertAlmostEqual(t['H'], 0.8); self.assertEqual(t['A_mm'], 400.0)

    def test_tree_learns_separable_choice(self):
        r = random.Random(0); rows = []
        for _ in range(600):
            t = r.uniform(0, 100)
            feat = {f: r.random() for f in H.FEATURES}; feat['ticks_unseen'] = t
            err = {'geometric': 100.0, 'gru': 5000.0} if t < 30 else {'geometric': 20000.0, 'gru': 3000.0}
            rows.append({'feat': feat, 'err': err})
        tree = H.fit_tree(rows)
        self.assertEqual(tree['feature'], 'ticks_unseen')
        self.assertEqual(H.choose(tree, {**{f: 0.5 for f in H.FEATURES}, 'ticks_unseen': 10}), 'geometric')
        self.assertEqual(H.choose(tree, {**{f: 0.5 for f in H.FEATURES}, 'ticks_unseen': 80}), 'gru')


if __name__ == '__main__':
    unittest.main()
