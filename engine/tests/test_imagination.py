"""Harness correctness for experiment C (Astra's checklist, 2026-12-01). Must pass before any policy comparison."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
import imagination_queries as I  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402


class Harness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pool = I.frozen_pool(); cls.tasks = I.threshold_family(1, 40, cls.pool)

    def ctx(self): return installed(A3), higher_installed(HIGHER_OPS)

    def test_signatures_distinct_and_total(self):
        with installed(A3), higher_installed(HIGHER_OPS):
            sigs = [I.predicate_signature(F) for F in self.pool]
        self.assertNotIn(None, sigs); self.assertEqual(len(set(sigs)), len(sigs)); self.assertGreater(len(sigs), 10)

    def test_truth_in_hypothesis_space_and_survives_observations(self):
        with installed(A3), higher_installed(HIGHER_OPS):
            for t in self.tasks:
                h = ['h_filter', t['pred'], ['input']]
                self.assertTrue(I.fits(h, t['cases']), t['id']); self.assertTrue(I.fits(h, t['hidden']), t['id'])
                self.assertIn(I.predicate_signature(t['pred']), {I.predicate_signature(F) for F in self.pool})

    def test_ambiguity_entropy_and_elimination(self):
        with installed(A3), higher_installed(HIGHER_OPS):
            gt = {F[2][0]: F for F in self.pool if F[0] == 'd_gt' and F[1] == ['input'] and isinstance(F[2], list) and len(F[2]) == 2}
            self.assertIn('d_k7', gt); self.assertIn('d_k8', gt)
            h7, h8 = (['h_filter', gt[k], ['input']] for k in ('d_k7', 'd_k8'))
            vis = [{'input': [1, 2, 30], 'output': I.execute(h7, [1, 2, 30], {})}]
            H = [['h_filter', F, ['input']] for F in self.pool if I.fits(['h_filter', F, ['input']], vis)]
            self.assertIn(h7, H); self.assertIn(h8, H); self.assertGreater(len(H), 1)          # ambiguous task keeps both
            self.assertGreater(I.entropy(H, [8]), 0.0)                                        # informative query has entropy
            y = I.out(h7, [8]); H2 = [h for h in H if I.out(h, [8]) == y]
            self.assertIn(h7, H2); self.assertNotIn(h8, H2)                                   # distinguishing input eliminates


if __name__ == '__main__':
    unittest.main()
