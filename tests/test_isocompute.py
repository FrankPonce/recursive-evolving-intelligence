"""Tests for rei.isocompute (ISO language v1). Fast: the end-to-end test runs tiny budgets on a few laws."""
import json
import unittest

from rei import engine, isocompute as iso


class Grammar(unittest.TestCase):
    def test_budget_knobs_are_not_in_the_genome(self):
        with self.assertRaises(ValueError): iso.validate([['search', 16, 120]])          # engine seconds: refused
        with self.assertRaises(ValueError): iso.validate([['search', 16, 0.4]])          # off-grid share: refused
        with self.assertRaises(ValueError): iso.validate([['search', 7, 0.5]])           # off-grid k: refused

    def test_worst_case_share_at_most_one(self):
        iso.validate([['antiunify'], ['search', 16, 0.5], ['residual'], ['search', 16, 0.5], ['keep', 0.05]])
        with self.assertRaises(ValueError): iso.validate([['search', 16, 0.67], ['search', 16, 0.5]])
        with self.assertRaises(ValueError): iso.validate([['repeat', 3, [['search', 8, 0.5]]]])
        iso.validate([['repeat', 3, [['search', 8, 0.33]]]])

    def test_if_counts_the_larger_branch(self):
        ok = [['antiunify'], ['if', ['explained', '>=', 0.7], [['keep', 0.05]], [['search', 16, 1.0]]]]
        iso.validate(ok)
        self.assertAlmostEqual(iso._max_share(ok), 1.0)
        with self.assertRaises(ValueError):
            iso.validate([['search', 16, 0.5], ['if', ['pool', '<', 0.5], [['search', 16, 0.67]], [['reset']]]])

    def test_engine_limits_still_apply(self):
        with self.assertRaises(ValueError): iso.validate([['antiunify']] * 9)                     # more than 8 steps
        with self.assertRaises(ValueError): iso.validate([['if', ['pool', '<', 0.42], [['reset']], [['reset']]]])  # off grid

    def test_translation_scales_with_the_evaluator_budget(self):
        p = [['antiunify'], ['search', 16, 0.25], ['repeat', 2, [['search', 8, 0.25]]]]
        self.assertEqual(iso.to_engine(p, 48000), [['antiunify'], ['search', 16, 1.0], ['repeat', 2, [['search', 8, 1.0]]]])
        self.assertEqual(iso.to_engine(p, 960000)[1], ['search', 16, 20.0])

    def test_auc_is_the_mean_over_the_log_grid(self):
        self.assertAlmostEqual(iso.auc([0.5, 0.6, 0.7, 0.8]), 0.65)
        with self.assertRaises(ValueError): iso.auc([])


class EndToEnd(unittest.TestCase):
    """Runs the engine's interpreter through the ISO wrapper on 40 mined LIST2 laws with tiny budgets."""

    @classmethod
    def setUpClass(cls):
        cls.g = engine.load_checkpoint()
        laws = json.loads((engine.ENGINE / 'results' / 'law-mine2-2026-12-06' / 'LIST2.json').read_text())['certified']
        cls.train = [tuple(x) for x in laws[:40]]

    def test_work_never_exceeds_the_budget_and_runs_are_deterministic(self):
        from exnihilo import folds
        p = [['antiunify'], ['residual'], ['search', 16, 0.5], ['residual'], ['search', 8, 0.5], ['keep', 0.05]]
        with folds.installed():
            a = iso.run(p, self.g, self.train, 2000, seed=3)
            b = iso.run(p, self.g, self.train, 2000, seed=3)
        self.assertLessEqual(a['work'], 2000 + 50)          # enumerator granularity: a level may finish slightly past n
        self.assertFalse(a['bound'])
        self.assertEqual([c['body'] for c in a['candidates']], [c['body'] for c in b['candidates']])

    def test_anytime_reports_one_row_per_budget(self):
        from exnihilo import folds
        score = lambda cands: len(cands) / 100.0
        with folds.installed():
            r = iso.anytime([['search', 16, 1.0]], self.g, self.train, (500, 1000), 0, score)
        self.assertEqual([x['budget'] for x in r['rows']], [500, 1000])
        self.assertAlmostEqual(r['auc'], round(iso.auc([x['coverage'] for x in r['rows']]), 6))


if __name__ == '__main__':
    unittest.main()
