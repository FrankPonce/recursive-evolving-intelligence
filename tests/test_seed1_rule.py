"""SEEDED-1's amended (paired) rule. No solving."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'SMALLER-LESSONS'))
import seed1 as S1  # noqa: E402


def summary(won_i, lost_i, won_r=(), lost_r=(), wrong_s=0, wrong_f=0, **k):
    cell = lambda w: {'kept_wrong': w, 'right': 0, 'kept': 0, 'found': 0, 'gate_rejected': 0, 'calls_offered': 0}  # noqa: E731
    s = {'errors': {}, 'not_restored': 0, 'off_mismatch': 0,
         'inner': {'n': 47, 'won_vs_F60': list(won_i), 'lost_vs_F60': list(lost_i), 'S60': cell(wrong_s), 'F60': cell(wrong_f)},
         'roots': {'n': 12, 'won_vs_F60': list(won_r), 'lost_vs_F60': list(lost_r), 'S60': cell(0), 'F60': cell(0)}}
    s.update(k); return s


class Paired(unittest.TestCase):
    def test_net(self):
        self.assertTrue(S1.verdict(summary(['a'], [])).startswith('NET POSITIVE'))
        self.assertTrue(S1.verdict(summary(['a'], ['b'])).startswith('NOT NET POSITIVE'))
        self.assertTrue(S1.verdict(summary(['a', 'b', 'c'], [], wrong_s=2, wrong_f=0)).startswith('NOT NET POSITIVE'))   # 3 - 4
        self.assertTrue(S1.verdict(summary(['a', 'b', 'c'], [], wrong_s=1, wrong_f=0)).startswith('NET POSITIVE'))       # 3 - 2
        self.assertEqual(S1.verdict(summary(['a'], [], off_mismatch=1)), 'INVALID')


if __name__ == '__main__':
    unittest.main()
