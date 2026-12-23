import sys
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
import idea_judge as J  # noqa: E402
import idea_generator as G  # noqa: E402


class IdeaBenchmarkPieces(unittest.TestCase):
    def test_parse_dates_formats(self):
        d = lambda y, m, x: date(y, m, x).toordinal()
        self.assertEqual(J.parse_dates('Oct 01 - Dec 04, 2024'), (d(2024, 10, 1), d(2024, 12, 4)))
        self.assertEqual(J.parse_dates('Nov 02 - 11, 2024'), (d(2024, 11, 2), d(2024, 11, 11)))
        self.assertEqual(J.parse_dates('Dec 28 - Jan 05, 2024'), (d(2023, 12, 28), d(2024, 1, 5)))
        self.assertEqual(J.parse_dates('Dec 28, 2023 - Jan 05, 2024'), (d(2023, 12, 28), d(2024, 1, 5)))
        self.assertIsNone(J.parse_dates(None)); self.assertIsNone(J.parse_dates('soon'))

    def test_auc_and_ties(self):
        self.assertEqual(J.auc([3, 2, 1], [1, 0, 0]), 1.0)
        self.assertEqual(J.auc([1, 2, 3], [1, 0, 0]), 0.0)
        self.assertEqual(J.auc([1, 1, 1], [1, 0, 0]), 0.5)
        self.assertIsNone(J.auc([1, 2], [0, 0]))

    def test_stratification_removes_a_confound(self):
        # score equals the stratum (effort); within strata it carries no information
        scores = [0, 0, 1, 1]; labels = [1, 0, 1, 0]; strata = [0, 0, 1, 1]
        self.assertEqual(J.stratified_auc(scores, labels, strata)[0], 0.5)

    def test_atypicality_prefers_rare_pairs(self):
        single = Counter({'a': 50, 'b': 50, 'c': 50}); pair = Counter({('a', 'b'): 40, ('a', 'c'): 0})
        self.assertGreater(J.pair_atypicality(['a', 'c'], pair, single, 100), J.pair_atypicality(['a', 'b'], pair, single, 100))
        self.assertEqual(J.pair_atypicality(['a'], pair, single, 100), 0.)

    def test_split_is_stable(self):
        self.assertEqual(J.split_of(12345), J.split_of(12345))
        share = sum(J.split_of(i) == 'dev' for i in range(4000)) / 4000
        self.assertTrue(0.2 < share < 0.3)

    def test_mantel_haenszel_ignores_tag_count_confound(self):
        # winners have more tags; within each tag-count stratum hit rates are equal -> RR 1
        stratum = [(1, 2, 1), (0, 2, 1), (1, 2, 0), (0, 2, 0), (1, 6, 1), (1, 6, 1), (0, 6, 1), (0, 6, 1)]
        self.assertAlmostEqual(G.mh_rr([stratum]), 1.0)
        self.assertGreater(G.mh_rr([[(1, 2, 1), (0, 2, 0), (1, 2, 1), (0, 2, 1)]]), 1.0)


class CertifierSealing(unittest.TestCase):
    def test_sealed_and_later_events_never_enter_the_context(self):
        import idea_certify as C
        if not (C.D.parent / 'devpost_hacks/all_train.jsonl').exists(): self.skipTest('dataset not present')
        events = {r['e'] for r in C.elite_rows()}
        self.assertNotIn('treehacks-2026', events); self.assertNotIn('hacktech-by-caltech-2026', events)
        self.assertTrue(all(r['n'] < C.CUTOFF for r in C.elite_rows()))


if __name__ == '__main__':
    unittest.main()
