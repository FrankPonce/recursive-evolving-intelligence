"""CONST-1's literal operators (c_<n>) never outlive the block that switched them on. On 2026-12-23 one solve left c_3 in the kernel's
table; every later Rei() of that process failed with an IndexError (19 of 275 problems of the general scoreboard)."""
import unittest

from rei import engine  # noqa: F401
from rei import const1, deduce, solver
from exnihilo import cosmos


class LiteralLeak(unittest.TestCase):
    def test_literal_made_outside_deduce_is_removed(self):
        before = dict(cosmos.OPS)
        with const1.installed(S=True, A=True, B=True, C=True):
            p = deduce.K(37); self.assertIn(p[0], cosmos.OPS)           # as COVER or induce do, with no deduce call afterwards
            with const1.installed(S=True, A=True): deduce.K(41)
            self.assertIn(p[0], cosmos.OPS); self.assertNotIn('c_41', cosmos.OPS)
        self.assertEqual(before.keys(), cosmos.OPS.keys())

    def test_a_new_rei_can_be_built_afterwards(self):
        with const1.installed(A=True): deduce.K(3)
        solver.Rei(mode='single-shot')

    def test_ok_still_runs_a_program_with_a_literal(self):
        rei = solver.Rei(mode='single-shot'); rei._load_memory()
        cases = [{'input': [i, i + 1], 'output': 37} for i in range(3)]
        with solver.language():
            r = rei.solve({'cases': cases}, 1.0)
            self.assertIsNotNone(r['program']); self.assertTrue(r['ok'](cases)); self.assertFalse(r['ok']([{'input': [1], 'output': 38}]))


if __name__ == '__main__':
    unittest.main()
