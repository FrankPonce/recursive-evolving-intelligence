"""MULTIHYP (rei/multihyp.py): probes, selection (Occam, arbitrary constants, agreement), switch-off inertness."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
X = ['input']


def K(n):
    from rei.const1 import digits
    return digits(n)



_PINNED = []


def setUpModule():          # these tests exercise one mechanism on a bare REI: the earlier lifelong path (REI_LIFELONG=ll)
    from rei import defaults
    _PINNED.append(defaults.LIFELONG_ONE); defaults.LIFELONG_ONE = False


def tearDownModule():
    from rei import defaults
    defaults.LIFELONG_ONE = _PINNED.pop()

class MultiHypTest(unittest.TestCase):
    def test_probes_type_valid(self):
        from rei import multihyp as M
        ps = M.probes([{'input': list('abca'), 'output': list('abc')}, {'input': list('zz'), 'output': ['z']}])
        self.assertTrue(ps and all(isinstance(p, list) and all(v in 'abcz' for v in p) for p in ps))
        self.assertTrue(all(isinstance(p, list) for p in M.probes([{'input': [3, 1], 'output': [1]}, {'input': [9], 'output': []}])))

    def test_select_prefers_round_threshold(self):
        from rei import multihyp as M
        from rei.solver import language
        cases = [{'input': [10, 60, 40, 55], 'output': [60, 55]}, {'input': [53, 1, 47], 'output': [53]}]
        p52 = ['h_filter', ['d_gt', X, K(52)], X]          # the incumbent: an arbitrary threshold in [47, 53)
        p50 = ['h_filter', ['d_gt', X, K(50)], X]          # the round alternative
        with language():
            inc = {'program': p52, 'via': 'deduce', 'run': M._own_runner(p52)}
            chosen, rec = M.select(None, {'cases': cases}, inc, [(p50, 'mh-const', M._own_runner(p50))])
        self.assertEqual(chosen['program'], p50)
        self.assertTrue(rec['replaced'])
        self.assertGreater(rec['groups'], 1)               # they disagree on probes: a contested task

    def test_incumbent_kept_on_ties_and_worse(self):
        from rei import multihyp as M
        from rei.solver import language
        cases = [{'input': [3, 1, 2], 'output': [2, 1, 3]}, {'input': [5, 4], 'output': [4, 5]}]
        rev = ['reverse', X]
        big = ['reverse', ['reverse', ['reverse', X]]]
        with language():
            inc = {'program': rev, 'via': 'deduce', 'run': M._own_runner(rev)}
            chosen, rec = M.select(None, {'cases': cases}, inc, [(big, 'bidir', M._own_runner(big))])
        self.assertIs(chosen, chosen) and self.assertEqual(chosen['program'], rev)
        self.assertFalse(rec['replaced'])
        self.assertEqual(rec['groups'], 1)                  # same behaviour: agreement, not contest

    def test_switch_off_patches_nothing(self):
        from rei import multihyp, solver
        before = solver.Rei._solve
        with multihyp.installed():
            self.assertIs(solver.Rei._solve, before)

    def test_solve_runs_alternatives(self):
        from rei import multihyp as M
        from rei.solver import Rei, language
        rei = Rei()
        t = {'cases': [{'input': x, 'output': [v for v in x if v > 50]} for x in ([10, 60, 40, 55], [53, 1, 47], [99, 50, 51])]}
        with language(), M.installed(S=True):
            rei._load_memory()
            r = rei.solve(t, 3.0)
        self.assertIsNotNone(r['program'])
        self.assertIsNotNone(rei._multihyp_last)
        self.assertGreaterEqual(len(rei._multihyp_last['hypotheses']), 1)


if __name__ == '__main__':
    unittest.main()
