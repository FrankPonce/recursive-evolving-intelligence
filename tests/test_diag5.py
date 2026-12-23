"""LESSONS-3 diagnosis 5: the corrected probe can see more than one fitting program (diag4's could not), the teacher's
case choice, and the envelope check. No solving: a level-capped enumeration on tiny cases."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-3'))
import diag5 as D5  # noqa: E402

X = ['input']
VIS = [{'input': [1, 2], 'output': [1, 2]}, {'input': [3, 5], 'output': [3, 5]}]      # sorted inputs: sort = identity here
HID = [{'input': [2, 1], 'output': [1, 2]}]
GATE = [{'input': [9, 4], 'output': [4, 9]}]


class Probe(unittest.TestCase):
    def test_more_than_one_fitting_with_pool(self):
        with_pool = D5.probe(VIS, [[2, 1], [7, 3, 5]], HID, GATE, max_level=1)
        without = D5.probe(VIS, [], HID, GATE, max_level=1)
        self.assertGreater(with_pool['fitting'], 1)                 # programs that differ on the pool stay apart
        self.assertLessEqual(without['fitting'], 1)                 # diag4's situation: one behaviour on the training inputs
        self.assertTrue(with_pool['any_exact'])                     # sort is among them

    def test_choose_balances_and_takes_empty(self):
        pool = [{'input': [], 'output': False}] + [{'input': [i], 'output': i > 5} for i in range(10)]
        got = D5.choose(pool, 6)
        self.assertEqual(got[0]['input'], [])
        outs = [c['output'] for c in got]
        self.assertGreaterEqual(min(outs.count(True), outs.count(False)), 2)

    def test_envelope(self):
        env = D5.envelope([[1, 2], [3, 4, 5]])
        self.assertEqual(env, (2, 3, 1, 5))
        self.assertTrue(D5.outside([], env)); self.assertTrue(D5.outside([9, 1], env)); self.assertFalse(D5.outside([2, 3], env))


class Decide(unittest.TestCase):
    def row(self, **k):
        r = {'id': 'a', 'class': 'found, rejected by the gate', 'pool': 10, 'plain': {'found': True, 'gate': False, 'exact': False},
             'reach': {'any_exact': True}, 'direct': {}, 'outside_diag4': True}
        r.update(k); return r

    def test_no_decision_without_measurement(self):
        self.assertTrue(D5.decide([{'id': 'a', 'class': 'found, rejected by the gate', 'outside_diag4': True}])['decision'].startswith('NO DECISION'))
        self.assertTrue(D5.decide([])['decision'].startswith('NO DECISION'))
        bad = self.row(); bad['measure_error'] = 'AttributeError at diag5.py:1'
        self.assertTrue(D5.decide([self.row(), bad])['decision'].startswith('NO DECISION'))

    def test_decision_when_measured(self):
        self.assertEqual(D5.decide([self.row(), self.row(id='b')])['decision'], 'CASE SELECTION')


class EndToEnd(unittest.TestCase):
    """job() through the real lessons3 chain on the builder's toys (dg5 at a23567c measured nothing: an error inside the
    measurement was swallowed by the chain). Small budgets; this runs real solves."""
    def test_job_measures_a_toy_step(self):
        import lessons3 as L3
        toys = str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-3' / 'toys')
        saved = (L3.SECS, L3.RELEARN, D5.PROBE_SECS, D5.POOL_N, D5.ENVELOPE_DRAWS)
        L3.SECS, L3.RELEARN, D5.PROBE_SECS, D5.POOL_N, D5.ENVELOPE_DRAWS = 1.0, 0.5, 0.5, 60, 3
        try:
            r = D5.job((toys, 'T2', 0, 1, 'found, rejected by the gate'))     # T2's first taught step is its filter
        finally:
            L3.SECS, L3.RELEARN, D5.PROBE_SECS, D5.POOL_N, D5.ENVELOPE_DRAWS = saved
        self.assertNotIn('measure_error', r, r.get('measure_error'))
        for k in ('pool', 'plain', 'reach', 'direct'):
            self.assertIn(k, r)
        self.assertEqual(set(r['direct']), {'original8', 'pool8', 'pool16'})
        self.assertTrue(D5.measured(r))


if __name__ == '__main__':
    unittest.main()
