"""rei/defaults.py profiles (PRIORITY 0): Rei() is lifelong by default; single-shot enters the measured single-shot
mechanisms for exactly one solve and restores everything; lifelong solves are unchanged; nested solves do not re-enter."""
import contextlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ProfileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._backend = os.environ.get('REI_BACKEND')
        os.environ.setdefault('REI_BACKEND', 'python')
        from rei import defaults, solver  # noqa: F401
        cls.D = defaults

    @classmethod
    def tearDownClass(cls):                  # leave no REI_BACKEND behind: a later test's subprocess (test_seqops_native)
        if cls._backend is None:             # inherited it and ran without the native backend (ONE-MEM om1)
            os.environ.pop('REI_BACKEND', None)
        else:
            os.environ['REI_BACKEND'] = cls._backend

    def test_mode_selection(self):
        class R:
            mode = None
        self.assertEqual(self.D.mode_of(R()), 'lifelong')
        r = R(); r.mode = 'single-shot'
        self.assertEqual(self.D.mode_of(r), 'single-shot')
        r.mode = 'nonsense'
        with self.assertRaises(ValueError):
            self.D.mode_of(r)

    def test_single_shot_scoped_and_reentrant(self):
        from rei import deduce, solver

        class R:
            mode = 'single-shot'
        snap = lambda: (solver.DEDUCE, solver.BIDIR, solver.REIBEST['BESTD'], deduce.INDUCE, solver.LANG_STR,  # noqa: E731
                        deduce.candidates_for)
        before = snap()
        with self.D.solve_ctx(R()):
            self.assertEqual(solver.DEDUCE, 0.2)
            self.assertIsNotNone(deduce.INDUCE)
            self.assertTrue(solver.LANG_STR)
            self.assertIsNot(deduce.candidates_for, before[5])               # W2 installed
            self.assertIsInstance(self.D.solve_ctx(R()), contextlib.nullcontext)   # nested: no second activation
        self.assertEqual(before, snap())

    def test_single_shot_extras(self):
        from rei import induce, solver

        class R:
            mode = 'single-shot'
            ss_extras = ('COND', 'MULTIHYP')
        base_synth, base_solve = induce.synthesize, solver.Rei._solve
        with self.D.solve_ctx(R()):
            self.assertIsNot(induce.synthesize, base_synth)               # COND: conditional body synthesis
            self.assertIsNot(solver.Rei._solve, base_solve)               # MULTIHYP wraps every stage
        self.assertIs(induce.synthesize, base_synth)
        self.assertIs(solver.Rei._solve, base_solve)
        R.ss_extras = ('NOPE',)
        with self.assertRaises(ValueError):
            self.D.solve_ctx(R())
        R.ss_extras = ('COND', 'COVER')                                  # both replace induce.synthesize
        with self.assertRaises(ValueError):
            self.D.solve_ctx(R())
        R.ss_extras = ('COVER', 'MULTIHYP')
        with self.D.solve_ctx(R()):
            self.assertIsNot(induce.synthesize, base_synth)
        self.assertIs(induce.synthesize, base_synth)

    def test_lifelong_is_a_no_op(self):
        # since 2026-12-21 the lifelong profile carries LIB-BOUND (rei/defaults.py LIFELONG_LIB_BOUND); without it
        # (opt-out) the lifelong profile adds nothing, as before
        class R:
            mode = 'lifelong'
            ss_extras = ('NO_LIB_BOUND',)
        self.assertIsInstance(self.D.solve_ctx(R()), contextlib.nullcontext)

    def test_lifelong_carries_lib_bound(self):
        class R:
            mode = 'lifelong'
            ss_extras = ()
        self.assertIsInstance(self.D.solve_ctx(R()), self.D._LifelongLB)

    def test_solves_in_both_modes(self):
        from rei.solver import Rei, language
        from rei.work import Meter, work_mode
        task = {'cases': [{'input': x, 'output': [2 * v for v in x]} for x in ([1, 2], [3, 0, 5], [7], [4, 4, 1])]}
        for mode in ('lifelong', 'single-shot'):
            rei = Rei(mode=mode)
            with language(), rei.exam():                    # ok() needs REI's language (e.g. e_mapi), as in Rei's usage
                with work_mode(Meter()):                    # deterministic v7 allowance (a wall budget is flaky when cold)
                    r = rei.solve(task, 5.0)
                self.assertIsNotNone(r['program'], mode)
                self.assertTrue(r['ok']([{'input': [9, 1], 'output': [18, 2]}]), mode)


if __name__ == '__main__':
    unittest.main()
