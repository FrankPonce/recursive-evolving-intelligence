"""PY-TO-RUST stage 1b: COMPOSE-1 and NEURO-C2 with the Rust enumerator equal the Python one."""
import contextlib
import json
import os
import random
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from rei import compose1, neuro_c2, portfolio, solver, stage_pools, work
from exnihilo import search

ROOT = Path(__file__).resolve().parents[1]
try:
    from rei.native_enum import NativeEnumerator
except Exception:  # noqa: BLE001  (no native build)
    NativeEnumerator = None
F = [lambda x: x[::-1] + x, lambda x: sorted(x) + [len(x)], lambda x: [a * 3 + 1 for a in x if a % 2], lambda x: [sum(x)] * 3 + x[1:], lambda x: [a * a - b for a, b in zip(x, x[::-1])]]
XS = [[3, 1, 2], [5, 4, 9, 9], [7, 2], [1, 0, 6, 8, 2]]
TASKS = [{'cases': [{'input': x, 'output': f(x)} for x in XS]} for f in F]


@unittest.skipIf(NativeEnumerator is None, 'no native build')
class StagePools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from exnihilo import pulsar
        pulsar.profile('accelerated'); cls.rei = solver.Rei()      # the solver's own profile; Rei() applies the default backend

    def setUp(self):
        self.wall = stage_pools.WALL; stage_pools.WALL = 'python'
        self.old = stage_pools.MODE, stage_pools.LOG, solver.BIDIR_ENUMERATOR
        if solver.BIDIR_ENUMERATOR is None: solver.BIDIR_ENUMERATOR = NativeEnumerator

    def tearDown(self): stage_pools.WALL = self.wall; stage_pools.MODE, stage_pools.LOG, solver.BIDIR_ENUMERATOR = self.old

    def run_stage(self, module, mode, task, secs, allowance=None):
        stage_pools.MODE = mode; module.LAST = None; m = work.Meter()
        if allowance is not None: m.limit = round(allowance * work.SCALE)
        with solver.language(), work.work_mode(m):
            try: p = module.stage(self.rei, task, secs)
            except work.WorkExhausted as e: p = f'exhausted: {e}'
        return json.dumps([p, {k: m.c[k] for k in work.COUNTERS}, module.LAST], sort_keys=True, default=str)

    def test_stages_equal_and_every_run_checked(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d, 'log'); stage_pools.LOG = str(log); n = 0
            for module in (compose1, neuro_c2):
                for task in TASKS:
                    for secs, allowance in ((0.5, None), (0.5, 0.02)):
                        a, b, c = (self.run_stage(module, m, task, secs, allowance) for m in ('python', 'native', 'check')); n += 1
                        self.assertEqual(a, b); self.assertEqual(a, c)
            rows = log.read_text(encoding='utf-8').splitlines()
        self.assertGreaterEqual(len(rows), 2 * n - n); self.assertEqual([r for r in rows if not r.startswith('same ')], [])
        self.assertTrue(any('stopped=candidate' in r for r in rows)); self.assertTrue(any(int(r.split('programs=')[1].split()[0]) > 100 for r in rows))

    def test_check_reports_a_planted_difference(self):
        real = NativeEnumerator.trials

        class Wrong(NativeEnumerator):
            @property
            def trials(self): return real.fget(self)[1:]
        with tempfile.TemporaryDirectory() as d:
            log = Path(d, 'log'); stage_pools.LOG = str(log); solver.BIDIR_ENUMERATOR = Wrong
            self.run_stage(compose1, 'check', TASKS[0], 0.5)
            self.assertIn('DIFFERENT compose1', log.read_text(encoding='utf-8')); self.assertIn('trials', log.read_text(encoding='utf-8'))

    def test_who_builds(self):
        with solver.language(), work.work_mode(work.Meter()):
            stage_pools.MODE = 'native'; self.assertIsInstance(stage_pools.enumerator(XS, 't'), NativeEnumerator)
            stage_pools.MODE = 'python'; self.assertIs(type(stage_pools.enumerator(XS, 't')), search.Enumerator)
            stage_pools.MODE = 'native'; solver.BIDIR_ENUMERATOR = None; self.assertIs(type(stage_pools.enumerator(XS, 't')), search.Enumerator)

    def built(self, f):
        """the classes of the stage enumerators made while f() runs"""
        real, seen = stage_pools.enumerator, []

        def spy(*a):
            e = real(*a); seen.append(type(e)); return e
        stage_pools.enumerator = spy
        try: f()
        except work.WorkExhausted: pass
        finally: stage_pools.enumerator = real
        return set(seen)

    def test_who_builds_follows_the_limits_of_the_call(self):
        """A faster enumerator under real time only makes a pool the stage has no time to test (job nc21: ten times larger, budget overrun, nothing found)."""
        def limited(virtual):
            m = work.Meter(); m.limit = 5 * work.SCALE; return work.work_mode(m, virtual=virtual)
        python, native, checked = {search.Enumerator}, {NativeEnumerator}, {stage_pools.Checked}
        for mode, rust in (('native', native), ('check', checked)):
            stage_pools.MODE = mode; make = lambda: self.built(lambda: stage_pools.enumerator(XS, 't'))
            with solver.language():
                self.assertEqual(make(), python)                                         # real time only
                with work.work_mode(work.Meter()): self.assertEqual(make(), rust)         # work only
                with limited(True): self.assertEqual(make(), rust)
                with work.work_mode(work.Meter(), virtual=False): self.assertEqual(make(), python)      # real time, work only counted
                with limited(False): self.assertEqual(make(), python)                    # both limits
                with work.work_mode(work.Meter()):                                       # a portfolio member with a wall deadline
                    old = portfolio.MEMBER_ONLY[0]
                    try:
                        portfolio.MEMBER_ONLY[0] = (0, 1e12); self.assertEqual(make(), python)
                        portfolio.MEMBER_ONLY[0] = (0, None); self.assertEqual(make(), rust)
                    finally: portfolio.MEMBER_ONLY[0] = old
                self.assertEqual(make(), python)                                         # and back

    def test_rust_pools_under_real_time(self):
        """REI_STAGE_POOLS_WALL=native: the Rust enumerator, ended in time for the rest of the stage; the stage keeps its budget and its answer"""
        stage_pools.MODE = 'native'; stage_pools.WALL = 'native'; task = TASKS[0]
        with solver.language():
            for module in (compose1, neuro_c2):
                made = []; real = stage_pools.enumerator
                stage_pools.enumerator = lambda *a: made.append(real(*a)) or made[-1]
                try: t = time.perf_counter(); p = module.stage(self.rei, task, 4.0); t = time.perf_counter() - t
                finally: stage_pools.enumerator = real
                self.assertIsInstance(made[0], NativeEnumerator); self.assertIsInstance(made[0].enough, stage_pools.Room); self.assertIsNotNone(p); self.assertLess(t, 4.2)
            with work.work_mode(work.Meter()): self.assertIsNone(stage_pools.real_deadline(5.0)); self.assertIsNone(stage_pools.enumerator(XS, 't', task['cases'], None).enough)
            end = stage_pools.real_deadline(0.0); e = stage_pools.enumerator(XS, 't', task['cases'], end); e.run(30.0); self.assertLess(e.n, 20000)       # no time for the rest: ends at the first look
            old = portfolio.MEMBER_ONLY[0]
            try:
                portfolio.MEMBER_ONLY[0] = (0, time.time() + 1.0)
                with work.work_mode(work.Meter()): self.assertLess(stage_pools.real_deadline(50.0), time.perf_counter() + 1.1)
            finally: portfolio.MEMBER_ONLY[0] = old

    def test_a_stage_without_time_left_ends(self):
        """the test of the pool ends with the stage's real time, with either enumerator"""
        real = stage_pools.real_deadline; stage_pools.real_deadline = lambda s: time.perf_counter() - 1.0
        try:
            with solver.language():
                for module in (compose1, neuro_c2): self.assertIsNone(module.stage(self.rei, TASKS[0], 0.5)); self.assertTrue(module.LAST['exhausted'])
        finally: stage_pools.real_deadline = real

    def test_room_looks_at_the_clock_between_samples(self):
        """a run whose programs get slow after a sample ends with the time, not at the next sample"""
        class E:
            n, trials = 5000, [{'program': ['input']}] * 5000
        room = stage_pools.Room(time.perf_counter() + 5.0, TASKS[0]['cases']); self.assertFalse(room(E)); self.assertGreater(room.next, 6000)
        E.n = 6000; self.assertFalse(room(E)); room.deadline = time.perf_counter(); self.assertTrue(room(E))
        E.n, E.trials = 100000, [{'program': ['input']}] * 5000             # most programs tried repeat a behaviour: only new ones are tested later
        room = stage_pools.Room(time.perf_counter() + 5.0, TASKS[0]['cases']); room.at, room.kept = 100000, 0.05; self.assertFalse(room(E)); room.each = 1e-4; E.n = 101000; self.assertFalse(room(E))

    def test_the_pool_of_nc2_ends_with_the_time(self):
        """the table and its sort stop at the deadline; the stage then ends without an answer and in time"""
        with solver.language(), solver.ab_ctx():
            e = NativeEnumerator({'t': {'train': XS, 'probe': XS}}, []); e.enough = lambda e: e.n >= 20000; e.run(60.0); ys = [c['output'] for c in TASKS[0]['cases']]; now = time.perf_counter
            self.assertGreater(len(e.trials), 1000); self.assertIsNone(neuro_c2.pool_from_enumerator(e, XS, ys, end=now() + 1e-3))
            a, b = (neuro_c2.pool_from_enumerator(e, XS, ys, end=t) for t in (None, now() + 60.0)); self.assertEqual(a.progs, b.progs); self.assertGreater(a.n, 100)
        real = neuro_c2.pool_from_enumerator; neuro_c2.pool_from_enumerator = lambda *a, **k: None
        try:
            with solver.language(), work.work_mode(work.Meter()): self.assertIsNone(neuro_c2.stage(self.rei, TASKS[4], 0.5)); self.assertTrue(neuro_c2.LAST['exhausted'])
        finally: neuro_c2.pool_from_enumerator = real

    def test_whole_solves(self):
        """The same through Rei.solve, in one process: work limit, both limits, real time, work limit again."""
        stage_pools.MODE = 'native'; rei = solver.Rei(mode='single-shot'); task = TASKS[4]

        def solve(meter=None, virtual=True):
            def go():
                with work.work_mode(meter, virtual=virtual) if meter is not None else contextlib.nullcontext(), rei.exam(): rei.solve(task, 1.0)
            with solver.language(): return self.built(go)
        both = work.Meter(); both.limit = 50 * work.SCALE
        self.assertEqual(solve(work.Meter()), {NativeEnumerator})
        self.assertEqual(solve(both, virtual=False), {search.Enumerator})
        self.assertEqual(solve(), {search.Enumerator})
        self.assertEqual(solve(work.Meter()), {NativeEnumerator})

    def test_switch(self):
        code = 'from rei import stage_pools; print(stage_pools.MODE)'; env = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}
        go = lambda **e: subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=dict(env, **e), capture_output=True, text=True)
        self.assertEqual(go().stdout.strip(), 'native'); self.assertEqual(go(REI_STAGE_POOLS='python').stdout.strip(), 'python')
        self.assertNotEqual(go(REI_STAGE_POOLS='rust').returncode, 0)


class Smallest(unittest.TestCase):
    def test_equal_to_the_full_sort(self):
        from exnihilo import cosmos
        rng = random.Random(7); ops = ['d_tail', 'd_head', 'sum', 'sort', 'reverse']

        def program(d): return ['input'] if d == 0 else ['concat', program(rng.randrange(d)), program(rng.randrange(d))] if rng.random() < 0.4 else [rng.choice(ops), program(d - 1)]
        for n in (0, 1, 7, 9000):
            progs = [program(rng.randrange(5)) for _ in range(n)]; full = sorted(progs, key=lambda p: (cosmos.size(p), cosmos.dump(p)))
            for cap in (1, 5, 400, 20000):
                for end in (None, time.perf_counter() + 60.0): self.assertEqual([id(p) for p in neuro_c2.smallest(progs, cap, end)], [id(p) for p in full[:cap]])
        self.assertIsNone(neuro_c2.smallest(progs, 400, time.perf_counter() - 1.0))


if __name__ == '__main__': unittest.main()
