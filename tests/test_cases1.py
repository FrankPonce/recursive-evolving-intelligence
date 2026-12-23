"""CASES-1: teacher_cases, and both arms through the real chain on the builder's toys (small budgets; real solves)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'CASES-1'))
import cases1 as C1  # noqa: E402
from rei import lessons as LS  # noqa: E402

TOYS = str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-3' / 'toys')


class Choice(unittest.TestCase):
    def test_off_by_default_and_eight(self):
        self.assertFalse(LS.CASE_SELECTION[0]); self.assertEqual(LS.N_CASES, 8)

    def test_balanced_and_empty_first(self):
        pool = [{'input': [], 'output': False}] + [{'input': [i, i], 'output': i > 5} for i in range(12)]
        got = LS.teacher_cases(pool)
        self.assertEqual(len(got), 8); self.assertEqual(got[0]['input'], [])
        outs = [c['output'] for c in got]
        self.assertGreaterEqual(min(outs.count(True), outs.count(False)), 3)

    def test_same_choice_as_diagnosis5(self):
        import diag5 as D5
        pool = [{'input': [i, -i], 'output': i % 3} for i in range(20)]
        self.assertEqual(LS.teacher_cases(pool, 8), D5.choose(pool, 8))


class EndToEnd(unittest.TestCase):
    def test_both_arms_on_a_toy(self):
        import lessons3 as L3
        import diag5 as D5
        saved = (L3.SECS, L3.RELEARN, D5.POOL_N)
        L3.SECS, L3.RELEARN, D5.POOL_N = 1.0, 0.5, 60
        try:
            rows = [C1.chain((TOYS, 'T2', arm, 1.0, 0.5)) for arm in C1.ARMS]
        finally:
            L3.SECS, L3.RELEARN, D5.POOL_N = saved
        for r in rows:
            self.assertNotIn('error', r, r.get('error'))
        plain, cases = rows
        self.assertEqual(plain.get('cases_replaced', 0), 0)
        self.assertGreater(cases.get('cases_replaced', 0), 0)
        self.assertEqual(plain.get('taught_outer', 0) + plain.get('taught_element', 0),
                         cases.get('taught_outer', 0) + cases.get('taught_element', 0))   # the same steps are taught


if __name__ == '__main__':
    unittest.main()
