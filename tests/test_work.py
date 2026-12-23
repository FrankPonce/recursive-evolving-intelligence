import time
import os
import unittest
from unittest import mock

from rei import engine  # noqa: F401


class WorkModeTest(unittest.TestCase):
    TASK = {'cases': [{'input': x, 'output': sorted(x, reverse=True)[1:]} for x in ([3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8])]}

    def _solve(self, secs):
        from rei.solver import Rei, language
        from rei.work import Meter, work_mode
        rei = Rei(memory=False, components=('deduce', 'bidir'))
        m = Meter()
        with language(), work_mode(m):
            r = rei.solve(self.TASK, secs)
        return r, m

    def test_same_budget_same_search_and_counters(self):
        from exnihilo.cosmos import dump
        a, ma = self._solve(0.5)
        b, mb = self._solve(0.5)
        self.assertEqual(dump(a['program']), dump(b['program']))
        self.assertEqual(ma.snapshot()['logical'], mb.snapshot()['logical'])   # recorded-only cache stats may differ
        self.assertGreater(ma.seconds(), 0.0)

    def test_clocks_restored_and_pools_free(self):
        from exnihilo import search
        from rei import deduce, solver
        from rei.work import Meter, work_mode
        m = Meter()
        with work_mode(m):
            self.assertIsNot(solver.time, time)
            before = dict(m.c)
            m.limit = m.units() + 1                 # nor can it exhaust an allowance (cold-process regression)
            search.make_pools_count(50)                  # a pool build inside work mode charges nothing
            self.assertEqual({k: m.c[k] for k in m.snapshot()['logical']}, {k: before[k] for k in m.snapshot()['logical']})
            self.assertIn('search.make_pools_count', m.excluded)  # its real cost is recorded
            m.limit = None
        self.assertIs(solver.time, time)
        self.assertIs(deduce.time, time)

    def _visits(self, p, x, extra=None):
        from exnihilo import cosmos
        from rei import solver
        from rei.solver import ab_ctx, language
        from rei.work import Meter, work_mode
        m = Meter()
        with language(), ab_ctx(), work_mode(m):
            for k, v in (extra or {}).items(): cosmos.OPS[k] = v
            try: solver.execute(p, x, {})
            except ValueError: pass
            finally:
                for k in (extra or {}): del cosmos.OPS[k]
        return m.c['visits_logical'], m.c['executions']

    def test_higher_order_bodies_charged_per_element(self):
        p = ['h_map', ['add', ['input'], ['d_k1', ['input']]], ['input']]
        small, _ = self._visits(p, [1, 2, 3]); big, _ = self._visits(p, list(range(30)))
        self.assertEqual(big - small, 27 * 4)                     # 4 body nodes per extra element

    def test_failed_evaluation_charged(self):
        v, e = self._visits(['d_head', ['input']], [])
        self.assertEqual(e, 1); self.assertGreater(v, 0)

    def test_named_abstraction_charges_its_inner_nodes(self):
        from exnihilo import cosmos
        from rei import solver
        body = ['reverse', ['d_tail', ['d_nsort', ['input']]]]
        op = {'d_ltestabs': (('list',), 'list', lambda x: solver.execute(body, x, {}))}
        named, ne = self._visits(['d_ltestabs', ['input']], [3, 1, 2], op)
        inline, _ = self._visits(body, [3, 1, 2])
        self.assertEqual(named, inline + 2)                        # the call node and its input, plus the body
        self.assertEqual(ne, 2)

    def test_strict_allowance_bounded_overshoot(self):
        from rei.solver import Rei, language
        from rei.work import Meter, work_mode
        rei = Rei()
        task = {'cases': [{'input': x, 'output': [hash((tuple(x), i)) % 97 for i in range(len(x) + 2)]}
                          for x in ([3, 1, 2, 9], [5, 4, 9, 1, 0], [7, 7, 0])]}
        for mode, book in (('lifelong', ''), ('single-shot', '0'), ('single-shot', 'first'), ('single-shot', 'last')):   # REI_TEXTBOOK; '': her default
            with self.subTest(mode=mode, textbook=book), mock.patch.dict(os.environ, {'REI_TEXTBOOK': book}):
                m = Meter(); rei.mode = mode
                with language(), work_mode(m), rei.exam():
                    t0 = m.seconds(); r = rei.solve(task, 0.5); spent = m.seconds() - t0
                self.assertIsNone(r['program'])
                self.assertLessEqual(spent, 0.5 + 0.05)            # v3: at most one enumeration batch (64 candidates) or one charge

    def test_nested_engine_meter_does_not_recurse(self):
        from exnihilo import cosmos
        from rei import solver
        from rei.solver import ab_ctx, language
        from rei.work import Meter, work_mode
        m = Meter(); outer = {'nodes': 0, 'bytes': 0}
        with language(), ab_ctx(), work_mode(m):
            tok = cosmos._meter.set(outer)                         # an engine caller metering on its own
            try:
                out = solver.execute(['reverse', ['d_tail', ['input']]], [3, 1, 2], {})
            finally:
                cosmos._meter.reset(tok)
        self.assertEqual(out, [2, 1])
        self.assertEqual(outer['nodes'], 3)                        # the engine meter still counts, once
        self.assertEqual(m.c['visits_logical'], 3)                 # and work mode charges the same nodes, once

    def test_concept_memo_replays_strict_diagnostics(self):
        from exnihilo import concept_graph as KG, strict
        from rei.solver import ab_ctx, language
        from rei.work import Meter, work_mode, _CONCEPT_MEMO
        xs = [[[1], [2]], [[3], [4], [5]], [[6]], [[7], [8]], [1, 2, 3], [4, 5]]
        body = ['d_head', ['input']]                               # a list where a number is declared: strict rejects
        _CONCEPT_MEMO.clear()
        with language(), ab_ctx(), work_mode(Meter()), strict.installed('strict-v1'):
            strict.DETAIL_ON[0] = True
            try:
                deltas = []
                for _ in range(2):                                 # miss, then hit
                    c0, d0 = dict(strict.COUNTS), dict(strict.DETAIL)
                    r = KG.learn_concept('t', body, 'list', xs)
                    deltas.append(({k: strict.COUNTS[k] - c0.get(k, 0) for k in strict.COUNTS},
                                   {k: strict.DETAIL[k] - d0.get(k, 0) for k in strict.DETAIL}))
            finally:
                strict.DETAIL_ON[0] = False
        self.assertGreater(deltas[0][0]['type_rejected'], 0)
        self.assertEqual(deltas[0], deltas[1])


    def test_v6_process_cache_builds_uncharged(self):
        # CTX-1b diagnosis: typed.row_pools (per process and operator set) and macfac.encode (per process and memory) were
        # charged to whichever task built them first in a process, so charged work depended on the process's history
        from exnihilo import macfac, typed
        from rei.solver import Rei, language
        from rei.work import Meter, work_mode
        m = Meter(); rei = Rei(memory=True)
        with language(), work_mode(m):
            rei._load_memory()
            saved = dict(typed._ROW_POOLS); typed._ROW_POOLS.clear()
            try:
                before = dict(m.c); m.limit = m.units() + 1
                typed.row_pools()                                  # a fresh build inside a solve's allowance
                saved_mf = dict(macfac._CACHE); macfac._CACHE.clear()
                try: macfac.encode(rei.g)
                finally: macfac._CACHE.clear(); macfac._CACHE.update(saved_mf)
                m.limit = None
                self.assertEqual({k: m.c[k] for k in m.c if k != 'cache_build_calls'},
                                 {k: before[k] for k in before if k != 'cache_build_calls'})
                self.assertEqual(m.c['cache_build_calls'], before['cache_build_calls'] + 2)
            finally:
                typed._ROW_POOLS.clear(); typed._ROW_POOLS.update(saved)

    def test_v6_integer_units_exact(self):
        from rei.work import COUNTERS, RATES, SCALE, Meter
        m = Meter()
        for k in COUNTERS:
            self.assertAlmostEqual(m.units_rate[k], RATES[k] * SCALE, places=6)   # the calibrated rates are exact
            m.c[k] = 10 ** 9 + 7
        self.assertEqual(m.units(), sum(m.units_rate[k] * (10 ** 9 + 7) for k in COUNTERS))
        self.assertIsInstance(m.units(), int)

    def test_v6_acceptance_guard_and_solve_records(self):
        from rei import solver
        from rei.solver import Rei, language
        from rei.work import Meter, work_mode
        real = solver.Rei.solve

        def overspend(self_, task, seconds, *a, **k):     # found something, but spent past the allowance unchecked
            from rei import work
            mm = work.active(); mm.defer += 1
            try: mm.charge('executions', 10 ** 6)
            finally: mm.defer -= 1
            return {'program': ['input'], 'via': 'test', 'ok': lambda c: True}
        solver.Rei.solve = overspend
        try:
            m = Meter(); rr = Rei(memory=False, components=('deduce',))
            with language(), work_mode(m):
                r = rr.solve(self.TASK, 1.0)
        finally:
            solver.Rei.solve = real
        self.assertIsNone(r['program'])
        self.assertEqual(m.c['over_allowance_returns'], 1)
        self.assertEqual(m.c['exhausted'], 1)
        self.assertTrue(m.solves[-1]['exhausted'] and m.solves[-1]['spent'] > 1.0)


if __name__ == '__main__':
    unittest.main()
