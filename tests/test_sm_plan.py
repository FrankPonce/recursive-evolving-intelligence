"""SM planning track: e_bfs semantics, exact translations, body extraction, graph, forward verification, and the SM3
planning hypothesis over acquired programs (and nothing without acquisition)."""
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'SM-0'))
I = ['input']
MOD5 = ['h_map', ['d_mod', I, ['d_k5', I]], ['d_scan', I]]                     # a prefix-sum counter as REI finds it
RESET5 = ['e_scan2', ['pair', ['d_ifn', ['equal', ['d_last', I], ['d_k2', I]], ['d_k0', I],
                               ['d_mod', ['add', ['d_head', I], ['d_last', I]], ['d_k5', I]]], ['d_k0', I]], I]


class TestPlan(unittest.TestCase):
    def test_bodies_translation_graph_verify(self):
        from rei import engine  # noqa: F401
        from rei import sm_plan as SP
        from rei.solver import language, ab_ctx
        bodies = SP.transition_bodies([MOD5, RESET5, ['e_scan2', ['pair', ['d_nth', I, ['d_k1', I]], ['d_last', I]], I]])
        self.assertEqual(len(bodies), 2)                               # the C1-style scan (pair(., d_last)) is excluded
        self.assertEqual(bodies[1], ['d_mod', ['add', ['d_head', I], ['d_last', I]], ['d_k5', I]])
        with language(), ab_ctx(), SP.installed():
            g = SP.transition_graph(bodies[1], 3)
            self.assertEqual(sorted(g), [0, 1, 2, 3, 4])
            self.assertEqual(SP.plan_on_graph(g, 3, 1), [1, 2])
            self.assertTrue(SP.verify_plan(bodies[1], 3, 1, [1, 2]))
            self.assertFalse(SP.verify_plan(bodies[1], 3, 1, [1]))
            from exnihilo.cosmos import execute
            self.assertEqual(execute(SP.plan_program(bodies[1], 3), [3, 1], {}), [1, 2])
            self.assertEqual(execute(SP.plan_program(bodies[0], 3), [4, 0], {}), [1])      # reset5: increment wraps 4 -> 0 (1 < reset 2)

    def test_plan_hypothesis_needs_acquisition(self):
        from rei import engine  # noqa: F401
        import tasks as TK
        from rei import induce_sm as S, sm_plan as SP
        from rei.solver import language, ab_ctx
        from exnihilo.cosmos import execute, dump
        TK.GEN_VERSION = 2
        t = {x['id']: x for x in TK.dev_tasks()[0]}['SM0-D2-modk53-C2']
        mids = [c['input'] for c in t['cases']]; outs = [c['output'] for c in t['cases']]
        fits = lambda p, cs: all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cs)
        try:
            with language(), ab_ctx(), SP.installed():
                S.ACQUIRED = None
                self.assertEqual(list(S.SMInducer('SM3', i1=False).cores(mids, outs, time.perf_counter() + 20, 0)), [])
                S.ACQUIRED = lambda: [RESET5, MOD5]
                got = list(S.SMInducer('SM3', i1=False).cores(mids, outs, time.perf_counter() + 20, 0))
                self.assertTrue(got and fits(got[0], t['cases']) and fits(got[0], t['hidden']))
        finally:
            S.ACQUIRED = None


if __name__ == '__main__':
    unittest.main()
