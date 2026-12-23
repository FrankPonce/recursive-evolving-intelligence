"""LESSONS-3: rei/lessons.py's retry loop (B) and plain gate, with a fake solver; the rule. No solving."""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-3'))
from rei import lessons as LS  # noqa: E402
import lessons3 as L3  # noqa: E402


def case(x):
    return {'input': x, 'output': x > 13}


class FakeS:
    """A solver that answers 'x > t' with t the largest negative-labelled input it was shown (so counterexamples help),
    spending `cost` per call."""
    def __init__(self, cost=1.0):
        self.cost, self.calls = cost, []

    def solve(self, rei, cases, secs):
        self.calls.append((len(cases), secs))
        t = max([c['input'] for c in cases if not c['output']], default=0)
        return {'program': ['gt', t], 'ok': lambda cs, t=t: all((c['input'] > t) == c['output'] for c in cs)}, min(self.cost, secs)

    @staticmethod
    def ok(r, cases):
        return bool(cases) and r.get('program') is not None and r['ok'](cases)


VIS = [case(x) for x in (1, 5, 9, 15, 20, 25, 3, 18)]          # threshold ambiguous between 9 and 15
HID = [case(x) for x in range(0, 30)]
GATES = [[case(x) for x in (10, 12, 30)], [case(x) for x in (13, 29)], [case(x) for x in (11, 28)], [case(x) for x in (6, 27)]]


class Retry(unittest.TestCase):
    def test_plain_gate_is_the_kill_test_gate(self):
        S = FakeS()
        p, rec, spent, cases = LS.learn_with_retry(None, S, VIS, HID, GATES, 10.0, 5.0)
        self.assertEqual([c for c, _ in S.calls], [8, 10])           # first solve, one relearn with the 2 mismatches
        self.assertEqual(S.calls[1][1], 5.0)                          # relearn budget
        self.assertFalse(rec['gate_pass'])                            # t = 12 fails gate 2 (13)
        self.assertEqual(rec['rounds'], 1)

    def test_retry_rounds_until_a_new_gate_passes(self):
        S = FakeS()
        p, rec, spent, cases = LS.learn_with_retry(None, S, VIS, HID, GATES, 10.0, 5.0, retry=True)
        self.assertEqual(rec['rounds'], 2)                            # t 9 -> 12 -> 13, then gate 3 passes
        self.assertTrue(rec['gate_pass'])
        self.assertTrue(rec['hidden_exact'])
        self.assertLessEqual(spent, 15.0)                             # inside secs + relearn
        self.assertEqual(rec['answers'], 3 + 2 + 2)

    def test_retry_stops_when_too_little_work_is_left(self):
        S = FakeS(cost=14.8)                                          # the first program arrives late
        p, rec, spent, cases = LS.learn_with_retry(None, S, VIS, HID, GATES, 15.0, 0.0, retry=True)
        self.assertEqual(rec['rounds'], 0)                            # 0.2 s left < MIN_ROUND
        self.assertFalse(rec['gate_pass'])


class Rule(unittest.TestCase):
    def test_verdicts(self):
        cell = lambda w, l, net=None: {'wins': w, 'losses': l, 'net': w - l if net is None else net,  # noqa: E731
                                       'p_one_sided': L3.L2M.sign_p(w, l)}
        s = {'errors': {}, 'witness_check': {'witnesses': 80, 'exact': 80},
             'SEEDED+H+A+B_vs_SEEDED': cell(5, 0), 'VISIBLE_vs_HIDDEN': cell(6, 1)}
        v = L3.verdicts(s, pooled=cell(10, 1))
        self.assertEqual(v['fix'], 'GO')
        self.assertEqual(v['visible'], 'PROMISING')
        self.assertTrue(v['visible_pooled'].startswith('CONFIRMED'))
        v = L3.verdicts(s, pooled=cell(7, 1))                         # p = 0.035: not below 0.025
        self.assertEqual(v['visible_pooled'], 'PROMISING (pooled)')


if __name__ == '__main__':
    unittest.main()
