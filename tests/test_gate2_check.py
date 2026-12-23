"""ONE-REI-2 follow-up gate checker (experiments/ONE-REI-2/gate2_check.py) on fabricated logs and rows."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments', 'ONE-REI-2'))
import gate2_check as G  # noqa: E402

ROW = {'kind': 'solve', 'si': 0, 'phase': 'learn', 'task_id': 't', 'units': 5, 'fit': True, 'via': 'deduce', 'prog': 'p',
       'hidden_ok': True}
SS = {'id': 'S0A:x', 'units': 3, 'exhausted': False, 'found': True, 'via': 'deduce', 'fit': True, 'hidden_kernel': True}


class Gate2Check(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.out = os.path.join(self.d, 'out'); self.or1 = os.path.join(self.d, 'or1')
        for sub in ('c_one', 'ss_C', 'ss_M'):
            os.makedirs(os.path.join(self.out, sub))
        os.makedirs(os.path.join(self.or1, 'one'))
        self.w('or1/one/ONE__S0-S3_XYZW.jsonl', json.dumps(ROW) + '\n'); self.w('out/c_one/ONE__S0-S3_XYZW.jsonl', json.dumps(ROW) + '\n')
        self.w('out/ss_C/rows-w0.jsonl', json.dumps(SS) + '\n'); self.w('out/ss_M/rows-w0.jsonl', json.dumps(SS) + '\n')
        self.w('out/identity_native.json', '{"identical": true}'); self.w('out/identity_python.json', '{"identical": true}')
        self.w('out/gate0.log', 'GATE 0: PASSED\n')
        known = 'ERROR: test_eden1 (unittest.loader._FailedTest.test_eden1)\nFAILED (errors=1)\n'
        for T in 'ABC':
            self.w(f'out/unit_{T}.log', known)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def w(self, rel, text):
        with open(os.path.join(self.d, rel), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)

    def run_g(self):
        with contextlib.redirect_stdout(io.StringIO()):
            rc = G.main([self.out, self.or1])
        with open(os.path.join(self.out, 'gate2.json'), encoding='utf-8') as fh:
            return rc, json.load(fh)

    def test_all_hold(self):
        rc, r = self.run_g()
        self.assertEqual(rc, 0); self.assertTrue(r['mechanical result'].startswith('PASS'))

    def test_regression_and_rerun(self):
        bad = 'FAIL: test_a (tests.test_solver.ExamTest.test_a)\nFAILED (failures=1)\n'
        self.w('out/unit_C.log', bad)
        rc, r = self.run_g()                                            # no rerun log: counts as failing
        self.assertEqual(rc, 1); self.assertEqual(r['part 1']['regressions (fail in B or C, not in A)']['C'], ['test_solver.ExamTest.test_a'])
        self.w('out/rerun_C_test_solver.log', 'Ran 9 tests\n\nOK\n')     # passed alone: cleared, reported
        rc, r = self.run_g()
        self.assertEqual(rc, 0); self.assertEqual(r['part 1']['suite C']['cleared by the rerun alone'], ['test_solver.ExamTest.test_a'])

    def test_failure_in_A_too_is_not_a_regression_but_needs_a_reading(self):
        bad = 'FAIL: test_a (tests.test_context.T.test_a)\nFAILED (failures=1)\n'
        for T in 'ABC':
            self.w(f'out/unit_{T}.log', bad); self.w(f'out/rerun_{T}_test_context.log', bad)
        rc, r = self.run_g()
        self.assertEqual(rc, 0)
        self.assertEqual(r['part 1']['failures outside the known environment set, after reruns (each needs a reading)'], ['test_context.T.test_a'])

    def test_discover_style_ids_and_failed_rerun(self):
        log = ('ERROR: test_r (test_eden1.T.test_r)\nFAIL: test_a (test_context.ContextTest.test_a)\nFAILED (failures=1, errors=1)\n')
        self.w('out/unit_C.log', log)                                    # discover -s tests: no 'tests.' prefix
        self.w('out/rerun_C_test_context.log', 'FAIL: test_a (tests.test_context.ContextTest.test_a)\nFAILED (failures=1)\n')
        rc, r = self.run_g()
        self.assertEqual(rc, 1)
        self.assertEqual(r['part 1']['regressions (fail in B or C, not in A)']['C'], ['test_context.ContextTest.test_a'])
        self.w('out/rerun_C_test_context.log', 'Ran 4 tests\n\nOK (skipped=1)\n')
        rc, r = self.run_g()
        self.assertEqual(rc, 0)

    def test_part2_checks(self):
        self.w('out/gate0.log', 'GATE 0: FAILED\n')
        self.w('out/ss_M/rows-w0.jsonl', json.dumps(dict(SS, units=4)) + '\n')
        rc, r = self.run_g()
        self.assertEqual(rc, 1)
        self.assertFalse(r['part 2']['checks']['4 Gate 0 on C']); self.assertEqual(r['part 2']['single shot']['differing tasks'], 1)


if __name__ == '__main__':
    unittest.main()
