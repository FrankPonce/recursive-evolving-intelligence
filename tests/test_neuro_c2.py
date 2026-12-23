"""NEURO-C2 (rei/neuro_c2.py): UniqueRandomizer, type masks, proposals, on-policy positives, integration order."""
import math
import random
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
X = ['input']


def tiny_pool():
    from rei import neuro_c2 as N
    xs = [[3, 1, 2], [5, 4]]; ys = [[3, 1, 2, 2, 1, 3], [5, 4, 4, 5]]
    from rei.solver import ab_ctx
    from exnihilo import cosmos
    with ab_ctx():
        ents = [(p, [cosmos.execute(p, x, {}) for x in xs], 0) for p in
                (X, ['reverse', X], ['d_head', X], ['length', X], ['d_gt', ['d_head', X], ['d_last', X]])]
    return N.Pool(ents, ys), xs, ys



_PINNED = []


def setUpModule():          # these tests exercise one mechanism on a bare REI: the earlier lifelong path (REI_LIFELONG=ll)
    from rei import defaults
    _PINNED.append(defaults.LIFELONG_ONE); defaults.LIFELONG_ONE = False


def tearDownModule():
    from rei import defaults
    defaults.LIFELONG_ONE = _PINNED.pop()

class SamplerTest(unittest.TestCase):
    def test_unique_randomizer_no_repeats_and_exhaustion(self):
        from rei.neuro_c2 import UniqueRandomizer
        ur = UniqueRandomizer(random.Random(3)); seen = set()
        for _ in range(50):
            if ur.exhausted():
                break
            seq = []
            for depth in range(2):
                i = ur.sample([0.5, 0.3, 0.2]) if ur.needs_probabilities() else ur.sample()
                seq.append(i)
            ur.complete()
            self.assertNotIn(tuple(seq), seen); seen.add(tuple(seq))
        self.assertEqual(len(seen), 9)                           # all 3 x 3 tuples, each once
        self.assertTrue(ur.exhausted())


class PoolTest(unittest.TestCase):
    def test_type_mask_and_proposals(self):
        from rei import neuro_c2 as N
        from rei.solver import language
        with language():
            pool, xs, ys = tiny_pool()
            vf = [N.value_features(pool, i) for i in range(pool.n)]
            zs = N.position_logits(pool, 'concat', 0, [], None, vf)
            self.assertTrue(all((z == -math.inf) == (pool.kinds[i] != 'list') for i, z in enumerate(zs)))
            beam = N.propose(pool, 'concat', None, vf, k=4, mode='beam')
            samp = N.propose(pool, 'concat', None, vf, k=4, rng=random.Random(0))
        self.assertEqual(len(set(samp)), len(samp))
        self.assertTrue(all(pool.kinds[i] == 'list' for t in beam + samp for i in t))

    def test_search_finds_concat_and_records_positive_when_missing(self):
        from rei import neuro_c2 as N
        from rei.solver import language
        with language():
            pool, xs, ys = tiny_pool()
            task = {'cases': [{'input': x, 'output': y} for x, y in zip(xs, ys)]}
            p = N.search(pool, task, time.perf_counter() + 20, time.perf_counter, None, random.Random(0))
            self.assertEqual(p[0], 'concat')
            pool2, _, _ = tiny_pool(); samples = []
            enc = lambda q: tuple(N.dump(v) for v in q)
            trace = [{'op': 'd_gt', 'arg_encs': [enc(pool2.values[3]), enc(pool2.values[2])]}]
            N.search(pool2, task, time.perf_counter() + 20, time.perf_counter, None, random.Random(0), trace=trace,
                     samples=samples, mode='beam')
        self.assertTrue(samples and all(s['key'].startswith('d_gt/') for s in samples))
        for s in samples:
            self.assertTrue(0 <= s['positive'] < len(s['rows']))

    def test_generated_tasks_are_deterministic(self):
        from rei import neuro_c2 as N
        from rei.solver import language
        with language():
            a = N.generate_task(random.Random(5)); b = N.generate_task(random.Random(5))
        self.assertEqual(N.dump(a[0]['cases'] if a else None), N.dump(b[0]['cases'] if b else None))


class PlacementTest(unittest.TestCase):
    def test_unused_placement_keeps_the_base_solve_identical(self):
        """v2: the ordinary solve gets the full allowance (identical charges and outcome); NEURO-C2 only afterwards."""
        from rei import neuro_c2 as N, solver, work
        from rei.solver import Rei, language
        real = solver.Rei._solve
        seen = []

        def base(self, task, seconds, offer=None):
            seen.append(seconds)
            work.active().charge('executions', 1000)
            return {'program': None, 'via': None, 'ok': lambda c: False}
        solver.Rei._solve = base
        try:
            rei = Rei()
            t = {'cases': [{'input': [1, 2], 'output': [2, 1, 2]}, {'input': [3], 'output': [3, 3]}]}
            with language(), N.installed(S=True):
                m = work.Meter()
                with work.work_mode(m), rei.exam():
                    rei.solve(t, 1.0)
        finally:
            solver.Rei._solve = real
        self.assertEqual(seen, [1.0])                              # full allowance, not 90 %
        self.assertEqual(N.SWITCHES['placement'], 'unused')


class SeedTest(unittest.TestCase):
    """NC2's answer on a task does not depend on what ran before it (task order, worker assignment)."""
    T = {'cases': [{'input': [4, 1, 7], 'output': [7, 1, 4, 4, 1, 7]}, {'input': [2, 9], 'output': [9, 2, 2, 9]},
                   {'input': [5, 3, 8, 6], 'output': [6, 8, 3, 5, 5, 3, 8, 6]}]}
    U = {'cases': [{'input': [3, 1], 'output': [4]}, {'input': [6, 2, 2], 'output': [10]}]}

    def _stage(self, task, stage_runs):
        from rei import neuro_c2 as N, work
        from rei.solver import language
        N.STATS['stage_runs'] = stage_runs
        with language():
            m = work.Meter()
            with work.work_mode(m):
                p = N.stage(None, task, 0.5)
        return N.dump(p) if p is not None else None, N.LAST.get('proposals'), N.LAST.get('pool')

    def test_same_task_same_result_whatever_ran_before(self):
        from rei import neuro_c2 as N
        old = dict(N.SWITCHES)
        self._stage(self.U, 0)            # warm-up: a process's first stage pays one-time costs (not the sampler's doing)
        out = {}
        try:
            for mode in ('task', 'count'):
                N.SWITCHES['seed'] = mode
                first = self._stage(self.T, 0)
                self._stage(self.U, 3)                             # something else runs in between
                later = self._stage(self.T, 57)                    # and the process-wide stage count moved on
                out[mode] = (first, later)
        finally:
            N.SWITCHES.clear(); N.SWITCHES.update(old)
        self.assertEqual(out['task'][0], out['task'][1])          # per-task seed: the same answer and proposals
        self.assertIsNotNone(out['task'][0][0])
        self.assertNotEqual(out['count'][0], out['count'][1])     # the old counter seed depended on what ran before

    def test_row_holds_no_process_count(self):
        """The merge gate of 2026-12-22 failed on this: the row kept a process-wide total (AUDIT-FIXES run 1)."""
        from rei import neuro_c2 as N
        self._stage(self.U, 0)
        self._stage(self.T, 0); first = dict(N.LAST)
        N.STATS['proposals'] += 12345                              # as if other tasks had run in this process
        self._stage(self.T, 0); later = dict(N.LAST)
        self.assertEqual(first, later)
        self.assertGreater(first['proposals'], 0)

    def test_seed_from_visible_cases_only(self):
        from rei import neuro_c2 as N
        self.assertEqual(N.task_seed(self.T), N.task_seed({'cases': [dict(c) for c in self.T['cases']], 'hidden': [{'input': [0], 'output': [0]}]}))
        self.assertNotEqual(N.task_seed(self.T), N.task_seed(self.U))
        self.assertEqual(N.SWITCHES['seed'], 'task')               # the default

    def test_old_seed_extra(self):
        from types import SimpleNamespace
        from rei import defaults, neuro_c2 as N
        with defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=None)):
            self.assertEqual(N.SWITCHES['seed'], 'task')
        with defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('NC2_OLDSEED',))):
            self.assertEqual(N.SWITCHES['seed'], 'count')
        self.assertEqual(N.SWITCHES['seed'], 'task')


class IntegrationTest(unittest.TestCase):
    def test_switch_off_and_profile(self):
        from rei import neuro_c2, solver, defaults
        before = solver.Rei._solve
        with neuro_c2.installed():
            self.assertIs(solver.Rei._solve, before)
        self.assertEqual(defaults.DEFAULT_NC2, ('NC2',))               # in the default (RESULT4, PREREG4)
        self.assertEqual(defaults.profile_extras(()), ('D_COVER4', 'MH2V', 'NC2') + defaults.DEFAULT_META1)
        self.assertEqual(defaults.profile_extras(('NC2',)).count('NC2'), 1)
        self.assertNotIn('NC2', defaults.profile_extras(('NO_NC2',)))  # the opt-out (bench arm -preNC2)
        self.assertEqual(defaults.profile_extras(('NO_NC2',)), ('D_COVER4', 'MH2V') + defaults.DEFAULT_META1)

    def test_legacy_runs_no_nc2(self):
        from types import SimpleNamespace
        from rei import defaults, solver
        base = solver.Rei._solve
        from rei import neuro_c2
        with defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=None)):
            self.assertIsNot(solver.Rei._solve, base)
            self.assertTrue(neuro_c2.SWITCHES['S'])                 # NC2 on in the default, scorer v2, placement 'unused'
            self.assertEqual(neuro_c2.SWITCHES['placement'], 'unused')
        self.assertFalse(neuro_c2.SWITCHES['S'])
        with defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('NO_NC2',))):
            self.assertFalse(neuro_c2.SWITCHES['S'])                # the opt-out
        old = defaults.LEGACY
        defaults.LEGACY = True
        try:
            with defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=None)) as mode:
                self.assertEqual(mode, 'legacy'); self.assertIs(solver.Rei._solve, base)
        finally:
            defaults.LEGACY = old

    def test_ordinary_solver_first(self):
        from rei import neuro_c2 as N
        from rei.solver import Rei, language
        rei = Rei(); runs0 = N.STATS['stage_runs']
        t = {'cases': [{'input': [3, 1, 2], 'output': [2, 1, 3]}, {'input': [5, 4], 'output': [4, 5]}]}
        with language(), N.installed(S=True):
            rei._load_memory()
            r = rei.solve(t, 5.0)
        self.assertIsNotNone(r['program'])
        self.assertEqual(N.STATS['stage_runs'], runs0)               # solved by REI's ordinary solver: no NEURO-C2 run


if __name__ == '__main__':
    unittest.main()
