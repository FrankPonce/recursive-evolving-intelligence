"""META-1 Stage C (rei/meta1.py): the online MH2 policy sees exactly the features the Stage B model was trained on
(experiments/META-1/analyze.py), and a skipped MH2 returns the incumbent unchanged."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _analyze():
    """experiments/META-1/analyze.py by path (other suites import other modules named 'analyze')"""
    import importlib.util
    spec = importlib.util.spec_from_file_location('meta1_analyze', ROOT / 'experiments' / 'META-1' / 'analyze.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


X = ['input']
TASKS = [{'cases': [{'input': [3, 1, 2], 'output': [2, 1, 3]}, {'input': [5, 4], 'output': [4, 5]}]},
         {'cases': [{'input': [1, 1, 0], 'output': [1]}, {'input': [0], 'output': [0]}, {'input': [7, 2], 'output': 9}]},
         {'cases': [{'input': 'ab', 'output': 'ba'}, {'input': 'xyz', 'output': 'zyx'}]}]



_PINNED = []


def setUpModule():          # these tests exercise one mechanism on a bare REI: the earlier lifelong path (REI_LIFELONG=ll)
    from rei import defaults
    _PINNED.append(defaults.LIFELONG_ONE); defaults.LIFELONG_ONE = False


def tearDownModule():
    from rei import defaults
    defaults.LIFELONG_ONE = _PINNED.pop()

class ParityTest(unittest.TestCase):
    def test_features_match_training(self):
        A = _analyze()
        from rei import meta1 as M
        rows = [({'units': 3.2e11, 'par_searches': [4, 1], 'program': json.dumps(['reverse', X]), 'via': 'multihyp:deduce'},
                 {'route': 'not routed'}, 10.0),
                ({'units': 1.4e12, 'par_searches': None, 'program': json.dumps(['d_ifl', ['d_gt', X, X], X, X]), 'via': 'cover'},
                 {'route': 'output-is-state'}, 13.0)]
        for t in TASKS:
            self.assertEqual(A.task_features(t), M.task_features(t))
            for w, d, B in rows:
                want = A.row_features('mh2', w, d, B)
                got = M.mh2_features(w['units'] / (B * M.SCALE), A.routed(d), w['par_searches'], json.loads(w['program']), w['via'])
                self.assertEqual(want, got)

    def test_model_shape_and_decision(self):
        from rei import meta1 as M
        m = M.load()
        n = len(M.task_features(TASKS[0]) + M.mh2_features(0.3, False, None, ['reverse', X], 'deduce'))
        for k in ('gain', 'loss', 'cost'):
            self.assertEqual(len(m[k]['w']), n + 1)
        self.assertEqual(m['decision'], 'mh2'); self.assertEqual(m['budget'], 13.0)
        run = M.decide(TASKS[0], 0.3, False, None, ['reverse', X], 'deduce')
        self.assertIsInstance(run, bool); self.assertEqual(M.LAST['run'], run)


class V2Test(unittest.TestCase):
    def test_v2_model_and_decision(self):
        from rei import meta1 as M
        m = M.load(M.MODEL_V2_PATH)
        self.assertEqual((m['kind'], m['tau'], m['pool_cap']), ('v2', 0.05, 1.0))
        n = len(M.task_features(TASKS[0]) + M.mh2_features(0.3, False, None, ['reverse', X], 'deduce'))
        self.assertEqual(len(m['replace']['w']), n + 1)
        run = M.decide(TASKS[0], 0.3, False, None, ['reverse', X], 'compose1', M.MODEL_V2_PATH)
        self.assertIsInstance(run, bool); self.assertIn('p_replace', M.LAST)
        self.assertEqual(run, M.LAST['p_replace'] >= 0.05)
        st = m['stats']['heldout']                                    # every generated replacement keeps MH2
        self.assertEqual(st['replacements kept (MH2 run)'], st['replacements'])

    def test_v2_extra(self):
        from types import SimpleNamespace
        from rei import defaults as D, multihyp as MH, meta1
        with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('META1V2',))):
            self.assertEqual(MH.SWITCHES['policy'], str(meta1.MODEL_V2_PATH))
        self.assertEqual(D.profile_extras(('META1V2',)), ('META1V2', 'D_COVER4', 'MH2V', 'NC2'))


class BankTest(unittest.TestCase):
    """META-1 v2 in the default (PREREG3): per-Rei work bank, opt-out, legacy."""
    def test_default_and_opt_out(self):
        from types import SimpleNamespace
        from rei import defaults as D, meta1, solver
        self.assertEqual(D.profile_extras(()), ('D_COVER4', 'MH2V', 'NC2', 'META1V2'))
        self.assertEqual(D.profile_extras(('NO_META1',)), ('D_COVER4', 'MH2V', 'NC2'))
        self.assertNotIn('META1V2', D.profile_extras(('NO_MH2V',)))          # the policy needs MH2V
        with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=None)):
            self.assertTrue(meta1.BANK_ON[0])
        self.assertFalse(meta1.BANK_ON[0])
        with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('NO_META1',))):
            self.assertFalse(meta1.BANK_ON[0])
        old = D.LEGACY; D.LEGACY = True
        try:
            base = solver.Rei._solve
            with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=None)):
                self.assertFalse(meta1.BANK_ON[0]); self.assertIs(solver.Rei._solve, base)
        finally:
            D.LEGACY = old

    def test_bank_pays_from_positive_bank_and_withdraws_only_overspend(self):
        from rei import meta1, solver, work
        from rei.solver import Rei, language
        calls = []
        real = solver.Rei._solve

        def base(self, task, seconds, offer=None):              # a solve that spends 0.3 s of a 1 s allowance
            calls.append(seconds); work.active().charge('executions', 0)
            m = work.active(); m.c['executions'] += 0
            return {'program': None, 'via': None, 'ok': lambda c: False}
        solver.Rei._solve = base
        try:
            rei = Rei()
            with language(), meta1.bank_installed():
                rei._meta1_bank = {'bank': 4.0 * meta1.SCALE, 'unit': 'units'}
                m = work.Meter()
                with work.work_mode(m):                         # not in exam(): there every task has an empty bank
                    rei.solve(TASKS[0], 1.0)
                first = dict(meta1.LAST_TASK)
                rei._meta1_bank = {'bank': -1.0, 'unit': 'units'}
                with work.work_mode(work.Meter()):
                    rei.solve(TASKS[0], 1.0)
                second = dict(meta1.LAST_TASK)
                rei._meta1_bank = {'bank': 4.0 * meta1.SCALE, 'unit': 'units'}
                with work.work_mode(work.Meter()), rei.exam():
                    rei.solve(TASKS[0], 1.0)
                self.assertEqual(meta1.LAST_TASK['bonus'], 0.0)              # exam(): no bonus,
                self.assertEqual(rei._meta1_bank, {'bank': 4.0 * meta1.SCALE, 'unit': 'units'})   # and REI's own bank is untouched
        finally:
            solver.Rei._solve = real
        self.assertAlmostEqual(first['bonus'], 0.4)            # min(1 s, 4 s / 10)
        self.assertAlmostEqual(calls[0], 1.4)                  # the solve saw the extended allowance
        self.assertEqual(first['withdrawn'], 0.0)              # finished within its base allowance: bank untouched
        self.assertEqual(second['bonus'], 0.0)                 # nothing paid from a non-positive bank
        self.assertAlmostEqual(calls[1], 1.0)


class TargetTest(unittest.TestCase):
    """EFFORT-1 BANKT (TEST-PLAN.md): the bank's bonus only for tasks the budget predictor flags."""
    def _run(self, flag):
        from rei import meta1, solver, work
        from rei.solver import Rei, language
        seen = []
        real_solve, real_flag = solver.Rei._solve, meta1.target_flag

        def base(self, task, seconds, offer=None):
            seen.append(seconds)
            return {'program': None, 'via': None, 'ok': lambda c: False}
        solver.Rei._solve = base; meta1.target_flag = lambda task, path=None: (flag, 0.9 if flag else 0.1)
        try:
            rei = Rei()
            with language(), meta1.bank_installed(target=True):
                rei._meta1_bank_target = {'bank': 4.0 * meta1.SCALE, 'unit': 'units'}
                rei._meta1_bank = {'bank': 0.0, 'unit': 'units'}           # the default arm's bank stays apart
                with work.work_mode(work.Meter()):
                    rei.solve(TASKS[0], 1.0)
                self.assertEqual(rei._meta1_bank['bank'], 0.0)
                return seen[0], dict(meta1.LAST_TASK), rei._meta1_bank_target['bank'] / meta1.SCALE
        finally:
            solver.Rei._solve, meta1.target_flag = real_solve, real_flag

    def test_flagged_gets_bonus_unflagged_keeps_bank(self):
        s1, rec1, _ = self._run(True)
        s0, rec0, bank0 = self._run(False)
        self.assertAlmostEqual(s1, 1.4); self.assertTrue(rec1['flagged']); self.assertAlmostEqual(rec1['bonus'], 0.4)
        self.assertAlmostEqual(s0, 1.0); self.assertFalse(rec0['flagged']); self.assertEqual(rec0['bonus'], 0.0)
        self.assertAlmostEqual(bank0, 4.0, places=3)                    # the bank keeps what it did not pay

    def test_model_and_extra(self):
        from types import SimpleNamespace
        from rei import defaults as D, meta1
        flag, p = meta1.target_flag(TASKS[0])
        self.assertIsInstance(flag, bool); self.assertTrue(0.0 <= p <= 1.0)
        self.assertEqual(D.profile_extras(('BANKT',)), ('BANKT', 'D_COVER4', 'MH2V', 'NC2', 'META1V2'))
        self.assertNotIn('BANKT', D.profile_extras(()))                 # opt-in until its rule says otherwise


class IntegrationTest(unittest.TestCase):
    def test_extra_installs_policy(self):
        from types import SimpleNamespace
        from rei import defaults as D, multihyp as MH, meta1
        with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('META1',))):
            self.assertEqual(MH.SWITCHES['policy'], str(meta1.MODEL_PATH))
            self.assertEqual(MH.SWITCHES['selector'], 'verifier')
        with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=None)):
            self.assertEqual(MH.SWITCHES['policy'], str(meta1.MODEL_V2_PATH))   # the default carries v2 (PREREG3)
        with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('NO_META1',))):
            self.assertIsNone(MH.SWITCHES['policy'])                       # the opt-out

    def test_skip_returns_the_incumbent(self):
        from rei import meta1, work
        from rei.solver import Rei, language
        real = meta1.decide
        meta1.decide = lambda *a, **k: False
        try:
            rei = Rei(mode='single-shot', ss_extras=('META1',))
            with language():
                m = work.Meter()
                with work.work_mode(m), rei.exam():
                    r = rei.solve(TASKS[0], 5.0)
        finally:
            meta1.decide = real
        self.assertIsNotNone(r.get('program'))
        self.assertTrue(r['ok'](TASKS[0]['cases']))
        self.assertFalse(str(r.get('via')).startswith('multihyp:'))       # no selection happened
        self.assertEqual((getattr(rei, '_multihyp_last', None) or {}).get('note'), 'policy skip')


if __name__ == '__main__':
    unittest.main()
