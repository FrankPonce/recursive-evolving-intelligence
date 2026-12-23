"""ONE-REI-2 GATE3 checker (experiments/ONE-REI-2/gate3_check.py) on fabricated logs: per-test clearing by a verbose
rerun, failures only when alone, regressions against M, and the part 2 checks."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments', 'ONE-REI-2'))
import gate3_check as G  # noqa: E402

ROW = {'kind': 'solve', 'si': 0, 'phase': 'learn', 'task_id': 't', 'units': 5, 'fit': True, 'via': 'deduce', 'prog': 'p', 'hidden_ok': True}
SS = {'id': 'S0A:x', 'units': 3, 'found': True, 'fit': True, 'hidden_kernel': True}
SUITE = ('FAIL: test_a (test_solver.SolverTest.test_a)\nFAIL: test_b (test_solver.SolverTest.test_b)\n'
         'ERROR: test_eden3d (unittest.loader._FailedTest.test_eden3d)\nFAILED (failures=2, errors=1)\n')


class Gate3Check(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.out = os.path.join(self.d, 'out'); self.or1 = os.path.join(self.d, 'or1')
        for sub in ('out/c_one', 'out/ss_C', 'out/ss_M', 'or1/one'):
            os.makedirs(os.path.join(self.d, sub))
        for rel in ('or1/one/ONE__S0-S3_XYZW.jsonl', 'out/c_one/ONE__S0-S3_XYZW.jsonl', 'out/identity_native_rows.jsonl'):
            self.w(rel, json.dumps(ROW) + '\n')
        self.w('out/ss_C/rows-w0.jsonl', json.dumps(SS) + '\n'); self.w('out/ss_M/rows-w0.jsonl', json.dumps(SS) + '\n')
        self.w('out/identity_python.json', '{"identical": true}'); self.w('out/gate0.log', 'GATE 0: PASSED\n')
        self.w('out/unit_M.log', 'Ran 5 tests\n\nOK\n'); self.w('out/unit_C.log', 'Ran 5 tests\n\nOK\n')

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def w(self, rel, t):
        with open(os.path.join(self.d, rel), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(t)

    def run_g(self):
        with contextlib.redirect_stdout(io.StringIO()):
            rc = G.main([self.out, self.or1])
        with open(os.path.join(self.out, 'gate3.json'), encoding='utf-8') as fh:
            return rc, json.load(fh)

    def test_all_hold(self):
        rc, r = self.run_g(); self.assertEqual(rc, 0)

    def test_cleared_per_test_not_per_module(self):
        self.w('out/unit_C.log', SUITE)
        self.w('out/rerun_C_test_solver.log', 'test_a (tests.test_solver.SolverTest.test_a) ... ok\n'
               'test_b (tests.test_solver.SolverTest.test_b) ... ok\n'
               'test_w (tests.test_solver.ExamTest.test_w)\nwarm docstring ... FAIL\n\nFAILED (failures=1)\n')
        rc, r = self.run_g()
        s = r['part 1']['suite C']
        self.assertEqual(s['passed alone (cleared)'], ['test_solver.SolverTest.test_a', 'test_solver.SolverTest.test_b'])
        self.assertEqual(s['failed only when run alone (counted)'], ['test_solver.ExamTest.test_w'])   # two-line (docstring) form
        self.assertEqual(rc, 1)

    def test_verbose_forms(self):
        v = G.verbose('test_a (tests.m.C.test_a) ... ok\n'
                      'test_b (tests.m.C.test_b)\nA docstring. ... FAIL\n'
                      'test_c (tests.m.C.test_c)\nA docstring. ... WARNING: something printed\nok\n'
                      'test_d (tests.m.C.test_d) ... skipped "no numpy"\n')
        self.assertEqual(v, {'m.C.test_a': 'ok', 'm.C.test_b': 'FAIL', 'm.C.test_c': 'ok', 'm.C.test_d': 'skipped'})

    def test_failure_only_alone_counts(self):
        self.w('out/unit_C.log', SUITE)
        self.w('out/rerun_C_test_solver.log', 'test_a (tests.test_solver.SolverTest.test_a) ... ok\n'
               'test_b (tests.test_solver.SolverTest.test_b) ... ok\n'
               'test_w (tests.test_solver.ExamTest.test_w) ... FAIL\n\nFAILED (failures=1)\n')
        rc, r = self.run_g()
        self.assertEqual(r['part 1']['regressions (fail in C, not in M)'], ['test_solver.ExamTest.test_w']); self.assertEqual(rc, 1)

    def test_failing_in_m_too_is_not_a_regression(self):
        bad = 'test_a (tests.test_context.T.test_a) ... FAIL\n'
        for T in 'MC':
            self.w(f'out/unit_{T}.log', 'FAIL: test_a (test_context.T.test_a)\nFAILED (failures=1)\n'); self.w(f'out/rerun_{T}_test_context.log', bad)
        rc, r = self.run_g()
        self.assertEqual(rc, 0)
        self.assertEqual(r['part 1']['failures outside the known environment set (each needs a reading)'], ['test_context.T.test_a'])

    def test_known_set_comes_from_the_runner(self):
        self.w('out/known_env.txt', 'test_paper_sources\n')            # numpy was installed: eden tests are real tests
        self.w('out/unit_C.log', 'ERROR: test_eden3d (unittest.loader._FailedTest.test_eden3d)\nFAILED (errors=1)\n')
        self.w('out/rerun_C_test_eden3d.log', 'test_eden3d (unittest.loader._FailedTest.test_eden3d) ... ERROR\n')
        rc, r = self.run_g()
        self.assertEqual(r['known environment set'], ['test_paper_sources'])
        self.assertEqual(r['part 1']['regressions (fail in C, not in M)'], ['test_eden3d']); self.assertEqual(rc, 1)

    def test_switch_identity_and_single_shot(self):
        self.w('out/identity_native_rows.jsonl', json.dumps(dict(ROW, hidden_ok=False)) + '\n')
        self.w('out/ss_M/rows-w0.jsonl', json.dumps(dict(SS, units=4)) + '\n')
        rc, r = self.run_g()
        self.assertEqual(rc, 1)
        c = r['part 2']['checks']
        self.assertFalse(c['1 switch identity: plain Rei() on C identical to run.py ONE on C'])
        self.assertFalse(c['4 single shot: every row of C identical to M'])


if __name__ == '__main__':
    unittest.main()
