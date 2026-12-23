"""COND-1: conditional bodies plug into LANG-2b's synthesizer without changing it; reset-style transitions are learned as
guarded bodies; constant sides are produced; nothing changes outside installed(); the cross1 plugins restore state."""
import hashlib
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'SM-0'))


class TestCond(unittest.TestCase):
    def test_reset_learned_as_guarded_body(self):
        from rei import engine  # noqa: F401
        import tasks as TK
        from rei import induce, induce_sm as S, induce_cond as C
        from rei.solver import language, ab_ctx
        from exnihilo.cosmos import execute, dump
        before = induce.synthesize
        TK.GEN_VERSION = 2
        t = {x['id']: x for x in TK.dev_tasks()[0]}['SM0-D3-reset5-T']
        mids = [c['input'] for c in t['cases']]; outs = [c['output'] for c in t['cases']]
        fits = lambda p, cs: all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cs)
        with language(), ab_ctx():
            plain = next((p for p in S.SMInducer('SM2', i1=False).cores(mids, outs, time.perf_counter() + 20, 0)
                          if fits(p, t['cases'])), None)
            with C.installed():
                self.assertIs(induce.synthesize, C.synthesize)
                got = next((p for p in S.SMInducer('SM2', i1=False).cores(mids, outs, time.perf_counter() + 20, 0)
                            if fits(p, t['cases'])), None)
            hidden_ok = got is not None and fits(got, t['hidden'])
        self.assertIs(induce.synthesize, before)
        self.assertIsNone(plain)                                  # outside the I1 grammar without conditionals
        self.assertIsNotNone(got)
        self.assertTrue(hidden_ok)
        self.assertIn('d_ifn', dump(got))
        self.assertEqual(hashlib.sha256((ROOT / 'rei' / 'induce.py').read_bytes()).hexdigest(),
                         '8442a2710f44ee66323f3ee854b3f80ffbebf31856bbe7f4d6e012a8586f91fa')

    def test_plugins_restore(self):
        from rei import engine  # noqa: F401
        from rei import solver, deduce, induce, induce_sm, sm_plugins
        from exnihilo import cosmos
        s0, d0, i0, r0 = solver.Rei.solve, deduce.INDUCE, induce.synthesize, (solver.DEDUCE, solver.REIBEST)
        old = solver.DEDUCE, solver.REIBEST
        solver.DEDUCE = 0.1; solver.REIBEST = {**solver.REIBEST, 'BESTD': (sm_plugins.DECOMPOSE_PLAN, False)}
        try:
            p = sm_plugins.all_sm()
            with p:
                self.assertIsNot(solver.Rei.solve, s0)
                self.assertIn('e_bfs', cosmos.HIGHER)
                self.assertEqual(solver.DEDUCE, 0.2)
                self.assertTrue(p.stats()['rebalanced'])
            self.assertIs(solver.Rei.solve, s0); self.assertIs(deduce.INDUCE, d0); self.assertIs(induce.synthesize, i0)
            self.assertNotIn('e_bfs', cosmos.HIGHER); self.assertEqual(solver.DEDUCE, 0.1)
            self.assertIsNone(induce_sm.ACQUIRED)
        finally:
            solver.DEDUCE, solver.REIBEST = old
        self.assertEqual((solver.DEDUCE, solver.REIBEST), r0)


if __name__ == '__main__':
    unittest.main()
