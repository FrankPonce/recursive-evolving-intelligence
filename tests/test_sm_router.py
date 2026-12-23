"""COVER-4 specialist dispatch: the router routes state-machine tasks from their VISIBLE structure or a declared type,
never from ids or hidden data; ordinary integer-list tasks are not routed; dispatch installs COVER only for routed tasks;
COVER-4 ranks competing trees by structural cost and requires stability outside the finite-table regime."""
import random
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'SM-0'))


def _int_task(f, seed=0, n=6):
    rng = random.Random(seed)
    xs = [[rng.randrange(0, 100) for _ in range(rng.randint(4, 9))] for _ in range(n)]
    return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


class TestRouter(unittest.TestCase):
    def test_sm_dev_routed_int_tasks_not(self):
        from rei import engine  # noqa: F401
        from rei import sm_router as R
        import tasks as TK
        TK.GEN_VERSION = 2
        ts = TK.dev_tasks()[0]
        routed = {t['id']: R.route({'cases': t['cases']})['route'] for t in ts}
        self.assertGreaterEqual(sum(routed.values()), 45, sorted(k for k, v in routed.items() if not v))
        for f in (lambda x: [v + 3 for v in x], lambda x: [v for v in x if v > 50], lambda x: x[::-1],
                  lambda x: [sum(x)], lambda x: sorted(x)):
            self.assertFalse(R.route(_int_task(f))['route'])

    def test_decision_ignores_ids_and_hidden(self):
        from rei import engine  # noqa: F401
        from rei import sm_router as R
        import tasks as TK
        TK.GEN_VERSION = 2
        for t in TK.dev_tasks()[0][:20]:
            a = R.route({'cases': t['cases']})
            b = R.route({'id': 'other-name', 'family': 'x', 'cases': t['cases'], 'hidden': t['hidden'] * 2})
            self.assertEqual((a['route'], a['reason']), (b['route'], b['reason']))

    def test_declared_type(self):
        from rei import engine  # noqa: F401
        from rei import sm_router as R
        t = _int_task(lambda x: [v + 3 for v in x])
        self.assertTrue(R.route(dict(t, type='Seq[State]'))['route'])
        self.assertTrue(R.route(t, declared='state_machine')['route'])
        self.assertFalse(R.route(dict(t, type='exact list map'))['route'])   # tokens, not substrings ('exact')


class TestDispatchAndRank(unittest.TestCase):
    def test_dispatch_installs_cover_only_when_routed(self):
        from rei import engine  # noqa: F401
        from rei import defaults, induce as I, cover as V
        import tasks as TK
        TK.GEN_VERSION = 2
        sm = TK.dev_tasks()[0][0]
        before = I.synthesize
        with defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('D_COVER4',)), {'cases': sm['cases']}):
            self.assertIs(I.synthesize, V.synthesize); self.assertTrue(V.RANK)
        self.assertIs(I.synthesize, before); self.assertFalse(V.RANK)
        with defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('D_COVER4',)),
                                _int_task(lambda x: [v + 3 for v in x])):
            self.assertIs(I.synthesize, before)                                # not routed: the profile unchanged

    def test_default_profile_includes_specialist_legacy_excludes(self):
        """COVER-4 adopted: the single-shot DEFAULT profile routes to COVER-4; NO_SPECIALIST is the pre-COVER-4 profile;
        an explicit synthesizer-slot extra replaces the specialist; the legacy switch runs no single-shot mechanism."""
        from rei import engine  # noqa: F401
        from rei import defaults as D, induce as I, cover as V
        import tasks as TK
        TK.GEN_VERSION = 2
        sm = {'cases': TK.dev_tasks()[0][0]['cases']}
        before = I.synthesize
        self.assertEqual(D.DEFAULT_SPECIALISTS, ('D_COVER4',))
        # since P1 CANDIDATES the default also carries MH2V (DEFAULT_SELECTION); NO_MH2V removes it
        # NC2 is in the default (DEFAULT_NC2, NEURO-C2 RESULT4.md); NO_NC2 removes it
        self.assertEqual(D.profile_extras(()), ('D_COVER4', 'MH2V') + D.DEFAULT_NC2 + D.DEFAULT_META1)
        self.assertEqual(D.profile_extras(('NO_MH2V', 'NO_NC2')), ('D_COVER4',))
        self.assertEqual(D.profile_extras(('MULTIHYP', 'NO_NC2')), ('MULTIHYP', 'D_COVER4'))
        self.assertEqual(D.profile_extras(('NO_SPECIALIST', 'NO_MH2V', 'NO_NC2')), ())
        self.assertEqual(D.profile_extras(('COND', 'NO_MH2V', 'NO_NC2')), ('COND',))
        with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=None), sm):
            self.assertIs(I.synthesize, V.synthesize); self.assertTrue(V.RANK)          # default: specialist on
        with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=None), _int_task(lambda x: [v + 3 for v in x])):
            self.assertIs(I.synthesize, before)                                          # not routed: unchanged
        with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('NO_SPECIALIST',)), sm):
            self.assertIs(I.synthesize, before)                                          # the pre-COVER-4 profile
        self.assertIs(I.synthesize, before); self.assertFalse(V.RANK)
        try:
            D.apply(legacy=True)
            with D.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=None), sm) as mode:
                self.assertEqual(mode, 'legacy')
                self.assertIs(I.synthesize, before)                                      # legacy: no specialist
        finally:
            D.apply(legacy=False)

    def test_rank_prefers_cheap_tree_and_requires_stability(self):
        from rei import engine  # noqa: F401
        from rei import induce as I, cover as V
        from rei.solver import language, ab_ctx
        from exnihilo.cosmos import execute, dump
        g = I.Grammar(variables=[('x', ['input'])], constants=list(range(0, 11)))
        f = lambda v: 2 * v if v < 5 else v - 3
        xs = list(range(0, 30))
        with language(), ab_ctx():
            try:
                V.RANK = True
                body = V.synthesize([{'x': v} for v in xs], [f(v) for v in xs], g, I.Budget(deadline=time.perf_counter() + 20))
            finally:
                V.RANK = False
            gen = body is not None and all(execute(body, v, {}) == f(v) for v in range(0, 60))
        self.assertIsNotNone(body)
        self.assertTrue(gen)
        self.assertLessEqual(dump(body).count('d_ifn'), 1)                     # the cheap one-predicate tree wins
        # stability: rows in the non-finite regime whose only fitting tree isolates arbitrary pieces are rejected
        rng = random.Random(4)
        ys = list(range(0, 40)); noise = {v: rng.choice([0, 1]) for v in ys}
        g2 = I.Grammar(variables=[('x', ['input'])], constants=list(range(0, 3)))
        with language(), ab_ctx():
            try:
                V.RANK = True
                b2 = V.synthesize([{'x': v} for v in ys], [noise[v] for v in ys], g2, I.Budget(deadline=time.perf_counter() + 20))
            finally:
                V.RANK = False
        self.assertIsNone(b2)


if __name__ == '__main__':
    unittest.main()
