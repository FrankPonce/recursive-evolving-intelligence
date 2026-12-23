"""Operator cards and the extra ranker arms (experiments/SMALL-GUIDE). Synthetic data only."""
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'SMALL-GUIDE')]

import cards as C  # noqa: E402

OPS = {'d_take': (('list', 'number'), 'list', lambda x, n: x[:max(0, n)]), 'concat': (('list', 'list'), 'list', lambda a, b: a + b),
       'rev': (('list',), 'list', lambda x: x[::-1]), 'add': (('number', 'number'), 'number', lambda a, b: a + b)}


class Cards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = {n: C.mine(f, k, o, n) for n, (k, o, f) in OPS.items()}

    def test_features_tell_operators_apart(self):
        import arms as A
        import numpy as np
        r = len(C.RELATIONS); X = np.ones((2, 5), np.uint8); T = np.zeros((2, 3, r)); D = np.zeros((2, 3, r)); D[:, 0, :2] = 5; T[:, 0, 0] = 5
        desc = np.zeros((2, 3 * r + 8), np.uint8); desc[0, 0] = 1; desc[1, 1] = 1       # same arguments, different cards
        F = A.features(X, T, D, desc); k = 5 + desc.shape[1]
        self.assertEqual((F[0, k], F[0, k + 3 * r:].sum()), (1, 0))                        # required and held
        self.assertEqual((F[1, k:k + 3 * r].sum(), F[1, k + 3 * r + 1]), (0, 1))           # required and violated

    def test_known_facts_and_empty_card(self):
        t = self.cards['d_take']
        self.assertIn('ll:y_prefix_a', t['slots'][0]); self.assertEqual(t['joint'], ['len_take'])
        self.assertIn('ll:y_multi_in_a', self.cards['rev']['slots'][0]); self.assertEqual(self.cards['concat']['joint'], ['len_sum'])
        self.assertEqual((self.cards['add']['slots'], self.cards['add']['joint']), ([[], []], []))
        self.assertEqual(self.cards['rev'], C.mine(OPS['rev'][2], ('list',), 'list', 'rev'))                  # deterministic

    def test_no_real_operator_breaks_its_card_on_fresh_inputs(self):
        from rei import engine  # noqa: F401
        from exnihilo import cosmos
        from rei.solver import ab_ctx, language
        bad, checked = [], 0
        with language(), ab_ctx():
            for op, (ins, out, fn) in sorted(cosmos.OPS.items()):
                kinds = ['list' if k == '*' else k for k in ins]
                card = C.mine(fn, kinds, out, op, runs=1000)
                r = random.Random(op + 'fresh')
                for _ in range(600 if any(card['slots']) or card['joint'] else 0):
                    args = []
                    for k in kinds: args.append(C._arg(r, k, args))
                    try: y = fn(*[list(a) if isinstance(a, list) else a for a in args])
                    except C.ERR: continue
                    checked += 1
                    for s, a in enumerate(args):
                        bad += [(op, rel, args) for rel in card['slots'][s] if C.holds(rel, a, y) is False]
                    bad += [(op, j, args) for j in card['joint'] if C._joint_ok(j, args[0], args[1], y) is False]
        self.assertGreater(checked, 8000); self.assertEqual(bad[:3], [])

    def test_filter_keeps_the_true_arguments(self):
        pool = [[[3, 1, 2], [5, 4]], [[2, 1, 3], [4, 5]], [[3], [5]], [[9, 9], [9, 9]], [[], []]]
        target = [[3, 1], [5, 4]]
        m = C.pool_masks(pool, target); s = C.survivors(self.cards['d_take'], 0, m, len(pool))
        self.assertEqual(s, 0b00001)                                                                          # only [3,1,2] / [5,4]
        self.assertEqual(C.partner(self.cards['d_take'], pool[0], target), {'len_take': (2, None)})
        self.assertIsNone(C.partner(self.cards['d_take'], pool[2], [[3, 1], [5, 4]]))
        nested = C.pool_masks([[[[1]], [[2]]]], target)
        self.assertEqual(C.survivors(self.cards['d_take'], 0, nested, 1), 1)                                   # undefined: never excluded


class Arms(unittest.TestCase):
    def setUp(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('numpy missing')
        import arms
        self.np, self.A = np, arms
        r = np.random.default_rng(0); self.X = r.integers(0, 2, (6000, 24)).astype(np.uint8); self.g = np.arange(6000) // 20
        self.y = ((self.X[:, 0] ^ self.X[:, 1]) & self.X[:, 2]).astype(int)                                    # needs a combination

    def top1(self, s, lo=4000):
        i = self.np.arange(lo, 6000).reshape(-1, 20)
        return float(self.np.mean([self.y[j][self.np.argmax(s[j - lo])] for j in i]))

    def test_every_arm_learns(self):
        X, y, g, tr = self.X, self.y, self.g, slice(0, 4000)
        self.assertGreater(self.top1(self.A.Trees(n=40).fit(X[tr], y[tr], g[tr]).score(X[4000:])), .95)
        top = {m: self.top1(self.A.Mushroom(m, cells=512).fit(X[tr], y[tr], g[tr]).score(X[4000:])) for m in ('random', 'learned', 'none', 'dense')}
        self.assertGreater(top['random'], .4); self.assertGreater(top['learned'], top['none']); self.assertGreater(min(top.values()), .25)

    def test_online_readout_equals_batch(self):
        X, y, g = self.X[:400], self.y[:400], self.g[:400]
        a = self.A.Mushroom('random', cells=128); b = self.A.Mushroom('random', cells=128)
        for d in range(20):
            i = g == d; a.partial_fit(X[i], y[i], g[i])
        W = self.A.weights
        self.A.weights = lambda yy, gg: self.np.concatenate([W(yy[gg == d], gg[gg == d]) for d in self.np.unique(gg)])
        try: b.fit(X, y, g)
        finally: self.A.weights = W
        self.np.testing.assert_allclose(a.score(X), b.score(X), atol=1e-6)

    def test_soft_cards_prefer_the_right_operator(self):
        cards = {n: C.mine(f, k, o, n) for n, (k, o, f) in OPS.items()}; S = self.A.SoftCards(cards); np = self.np

        def rel(a, y):
            T, D = np.zeros((3, len(C.RELATIONS))), np.zeros((3, len(C.RELATIONS)))
            for i, r in enumerate(C.RELATIONS):
                h = C.holds(r, a, y); D[0, i] = h is not None; T[0, i] = h is True
            return T, D
        T, D = zip(rel([4, 7, 1, 9], [9, 1, 7, 4]), rel([4, 7, 1, 9], [9, 1, 7, 4]))
        s = S.score(np.array(T), np.array(D), ['rev', 'd_take']); self.assertGreater(s[0], s[1])
        self.assertEqual(S.score(np.array(T), np.array(D), ['unknown', 'unknown'])[0], 0)
        t = S.copy(); t.observe('d_take', T[0], D[0], 1e5)
        self.assertGreater(t.score(np.array(T), np.array(D), ['rev', 'd_take'])[1], s[1])
        self.assertEqual(S.score(np.array(T), np.array(D), ['rev', 'd_take'])[1], s[1])                          # the copy only


if __name__ == '__main__':
    unittest.main()
