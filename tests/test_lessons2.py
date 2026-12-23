"""LESSONS-2: the paired measure, the sign test and the rule. No solving."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-2'))
import lessons2 as L  # noqa: E402


def row(cid, arm, acq, wrong=False):
    return {'id': cid, 'arm': arm, 'acquired': acq, 'kept_wrong_concept': wrong}


class Sign(unittest.TestCase):
    def test_sign_p(self):
        self.assertAlmostEqual(L.sign_p(5, 0), 1 / 32)
        self.assertAlmostEqual(L.sign_p(4, 0), 1 / 16)
        self.assertAlmostEqual(L.sign_p(6, 1), 8 / 128)
        self.assertEqual(L.sign_p(0, 0), 1.0)


class Paired(unittest.TestCase):
    def rows(self, wins, losses, ties_acq=0, ties_not=0, wrong_v=0):
        rs, k = [], 0
        for _ in range(wins):
            rs += [row(f'c{k}', 'VISIBLE', True), row(f'c{k}', 'HIDDEN', False), row(f'c{k}', 'CONTROL', False)]; k += 1
        for _ in range(losses):
            rs += [row(f'c{k}', 'VISIBLE', False), row(f'c{k}', 'HIDDEN', True), row(f'c{k}', 'CONTROL', False)]; k += 1
        for _ in range(ties_acq):
            rs += [row(f'c{k}', 'VISIBLE', True), row(f'c{k}', 'HIDDEN', True), row(f'c{k}', 'CONTROL', True)]; k += 1
        for i in range(ties_not):
            rs += [row(f'c{k}', 'VISIBLE', False, wrong=i < wrong_v), row(f'c{k}', 'HIDDEN', False), row(f'c{k}', 'CONTROL', False)]; k += 1
        return rs

    def verdict(self, rs):
        s = L.summarize(rs); s['witness_check'] = {'witnesses': 1, 'exact': 1}
        return L.verdict(s), s

    def test_go_needs_five_clean_wins(self):
        v, s = self.verdict(self.rows(5, 0, 2, 33))
        self.assertEqual(v, 'GO')
        self.assertEqual(s['VISIBLE_vs_HIDDEN']['net'], 5)
        self.assertEqual(self.verdict(self.rows(4, 0, 0, 36))[0], 'PROMISING (more concepts next, not a stop)')
        self.assertEqual(self.verdict(self.rows(6, 1, 0, 33))[0], 'PROMISING (more concepts next, not a stop)')   # p = 0.0625

    def test_wrong_concepts_count_twice(self):
        v, s = self.verdict(self.rows(5, 0, 0, 35, wrong_v=3))
        self.assertEqual(s['VISIBLE_vs_HIDDEN']['net'], 5 - 6)
        self.assertEqual(v, 'NOT POSITIVE')

    def test_control_comparison_and_errors(self):
        rs = self.rows(5, 0, 0, 1)
        s = L.summarize(rs)
        self.assertEqual(s['VISIBLE_vs_CONTROL']['wins'], 5)
        rs.append({'id': 'x', 'arm': 'HIDDEN', 'error': 'KeyError at f.py:1'})
        s = L.summarize(rs); s['witness_check'] = None
        self.assertEqual(L.verdict(s), 'INVALID')


if __name__ == '__main__':
    unittest.main()
