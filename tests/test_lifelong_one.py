"""The prepared ONE-REI-2 switch (rei/defaults.py LIFELONG_ONE, rei/lifelong_one.py): when it applies, the way back with one
variable, and what a plain lifelong Rei() then does (ONE REI's loop: exam per solve, the Learner keeps her visible fits)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
TASK = {'cases': [{'input': [3, 1, 2], 'output': [2, 1, 3]}, {'input': [5, 4, 9], 'output': [9, 4, 5]}], 'level': 0}


class SwitchTest(unittest.TestCase):
    def setUp(self):
        from rei import defaults
        self.saved = (defaults.LIFELONG_ONE, defaults.LEGACY)

    def tearDown(self):
        from rei import defaults
        defaults.LIFELONG_ONE, defaults.LEGACY = self.saved

    def test_when_it_applies(self):
        from rei import defaults, onerei
        from rei.solver import Rei
        self.assertTrue(defaults.lifelong_one(Rei()))
        self.assertFalse(defaults.lifelong_one(Rei(mode='single-shot')))
        self.assertFalse(defaults.lifelong_one(Rei(components=('deduce', 'bidir'))))      # a research configuration
        self.assertFalse(defaults.lifelong_one(Rei(memory=False)))
        r = Rei(); r.ctx = {}                                                             # CTX-configured
        self.assertFalse(defaults.lifelong_one(r))
        r = Rei(); onerei.Learner(r, on=True)                                             # a caller's own Learner
        self.assertFalse(defaults.lifelong_one(r))
        r = Rei(); r.lifelong_one = False                                                 # off on one Rei
        self.assertFalse(defaults.lifelong_one(r))
        r = Rei(); del r.__dict__['_default_config']                                      # a checkpoint from before
        self.assertFalse(defaults.lifelong_one(r))

    def test_one_variable_back_and_legacy(self):
        from rei import defaults
        from rei.solver import Rei
        defaults.LIFELONG_ONE = False                                                     # REI_LIFELONG=ll
        self.assertFalse(defaults.lifelong_one(Rei()))
        defaults.LIFELONG_ONE, defaults.LEGACY = True, True                               # REI_LEGACY_DEFAULTS=1
        self.assertFalse(defaults.lifelong_one(Rei()))

    def test_plain_rei_runs_one_rei_loop(self):
        from rei import work as W
        from rei.solver import Rei, language
        from exnihilo.lineage import full_hash
        rei = Rei()
        with language():
            w0 = full_hash(rei.g.state.get('witnesses'))
            with W.work_mode(W.Meter()):                  # a work budget, not wall time: independent of machine load
                r = rei.solve(TASK, 2.0)
            self.assertIsNotNone(r['program'])
            self.assertTrue(r['ok'](TASK['cases']))
            self.assertIsNone(rei.mode)                                                   # restored after the solve
            self.assertEqual(full_hash(rei.g.state.get('witnesses')), w0)                 # the solve ran in its own exam
            n_pool = len(rei.pool)
            rei.learn(TASK, r['program'])
            self.assertEqual(rei._one.stored, 1)
            self.assertEqual(len(rei.pool), n_pool)                                       # no semantic memory written
            self.assertIsInstance(rei.consolidate(), list)

    def test_answer_check_runs_in_the_solve_mode(self):
        """GATE2: the returned check must run in single-shot mode, as the solve did, not in the restored lifelong mode"""
        from rei import onerei
        from rei.solver import Rei
        rei = Rei(); seen = []
        real = onerei.Learner.solve

        def fake(self, task, seconds):
            return {'program': ['reverse', ['input']], 'via': 'deduce', 'ok': lambda cases: seen.append(self.rei.mode) or True}, {}
        onerei.Learner.solve = fake
        try:
            r = rei.solve(TASK, 1.0)
        finally:
            onerei.Learner.solve = real
        self.assertIsNone(rei.mode)
        self.assertTrue(r['ok'](TASK['cases']))
        self.assertEqual(seen, ['single-shot']); self.assertIsNone(rei.mode)

    def test_warm_process_uses_the_earlier_path(self):
        from rei import defaults, solver
        seen = []
        real = solver.Rei.solve

        def spy(self, task, seconds):
            seen.append(defaults.lifelong_one(self)); return {'program': None, 'via': None, 'ok': lambda c: False}
        solver.Rei.solve = spy
        try:
            solver.warm_process(0.01)
        finally:
            solver.Rei.solve = real
        self.assertTrue(seen); self.assertFalse(any(seen))

    def test_memory_is_on_in_the_lifelong_default(self):
        from rei import defaults, onerei, work as W
        from rei.solver import Rei, language
        saved = defaults.LIFELONG_MEMORY
        try:
            defaults.LIFELONG_MEMORY = True
            rei = Rei()
            with language():
                with W.work_mode(W.Meter()):
                    r = rei.solve(TASK, 2.0)
                rei.learn(TASK, r['program'])
            self.assertTrue(rei._one.memory); self.assertEqual(len(rei._one.memories), 1)        # stored as a procedure
            defaults.LIFELONG_MEMORY = False                                                     # REI_ONE_MEMORY=0
            rei = Rei()
            with language():
                with W.work_mode(W.Meter()):
                    r = rei.solve(TASK, 2.0)
                rei.learn(TASK, r['program'])
            self.assertFalse(rei._one.memory); self.assertEqual(rei._one.memories, [])           # ONE exactly
        finally:
            defaults.LIFELONG_MEMORY = saved
        self.assertFalse(onerei.Learner(Rei(mode='single-shot'), on=True).memory)               # a caller's Learner: unchanged

    def test_legacy_and_single_shot_do_not_use_memory(self):
        from rei import defaults
        from rei.solver import Rei, language
        defaults.LEGACY = True
        try:
            self.assertFalse(defaults.lifelong_memory()); self.assertFalse(defaults.lifelong_one(Rei()))
        finally:
            defaults.LEGACY = False
        rei = Rei(mode='single-shot')
        with language():
            rei.solve(TASK, 2.0)
        self.assertNotIn('_one', rei.__dict__)                                                   # single shot: no Learner at all

    def test_off_keeps_the_earlier_path(self):
        from rei import defaults
        from rei.solver import Rei, language
        defaults.LIFELONG_ONE = False
        rei = Rei()
        with language():
            r = rei.solve(TASK, 2.0)
            if r['program'] is not None:
                rei.learn(TASK, r['program'])
        self.assertNotIn('_one', rei.__dict__)
        if r['program'] is not None:
            self.assertTrue(rei.pool)                                                     # the earlier learn path


if __name__ == '__main__':
    unittest.main()
