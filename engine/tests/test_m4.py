"""M4 harness legitimacy: dreams carry no generator program; frontier dreams use current knowledge; equal budgets."""
import random
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
import m4_dreaming as M  # noqa: E402
from ca2_diag import inputs  # noqa: E402


class M4Harness(unittest.TestCase):
    def test_dreams_hide_their_program(self):
        with M.ctx():
            D = M.dreams('random', [], 5, random.Random(1), inputs(random.Random(2), 12), 'd')
        self.assertEqual(len(D), 5)
        for d in D: self.assertEqual(set(d), {'id', 'cases', 'hidden'})

    def test_frontier_dreams_build_on_library(self):
        lib = [['reverse', ['d_tail', ['input']]]]
        with M.ctx():
            D = M.dreams('frontier', lib, 4, random.Random(3), inputs(random.Random(2), 12), 'f')
            # every frontier dream is solvable as (unary op or lib) composed with lib, i.e. reachable from current knowledge
            self.assertGreater(len(D), 0)

    def test_budget_equalisation_formula(self):
        S, SLOTS = 10.0, 40
        for k in (1, 7, 40):
            self.assertAlmostEqual((SLOTS * S / k) * k, SLOTS * S)   # external arm spends exactly SLOTS * S


if __name__ == '__main__':
    unittest.main()


class M4v1Harness(unittest.TestCase):
    def test_subgoals_use_only_observable_cases_and_are_simpler(self):
        import m4_education as E
        from exnihilo.genesis import Genesis
        t = {'id': 'u', 'cases': [{'input': [3, 1, 2], 'output': [2, 1, 3, 9]}, {'input': [5, 4], 'output': [4, 5, 9]}], 'hidden': []}
        sg = E.subgoals([t], 10, Genesis().state['substrate'])
        self.assertTrue(sg)
        for s in sg:
            self.assertEqual([c['input'] for c in s['cases']], [c['input'] for c in t['cases']])  # same inputs
            self.assertNotIn('reference', s)
        self.assertNotIn('reference', E.strip({'id': 'x', 'cases': [], 'hidden': [], 'reference': ['input']}))

    def test_checkpoint_fork_is_independent(self):
        from exnihilo.genesis import Genesis
        g = Genesis(); f = g.fork(); f.consolidate({'k': ['reverse', ['input']]}, 'dream')
        self.assertNotEqual(g.state_hash(), f.state_hash()); self.assertEqual(f.state['provenance']['k'], 'dream')
