"""NATIVE-CORE 2c: running programs with one call into Rust gives what one execute per input gives: values, exceptions, charges, the
place where an allowance ends, strict-mode counts."""
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rei import native_meter, native_run, solver, work
from exnihilo import cosmos, strict
from exnihilo.cosmos import dump
from tests.native_build import needs_native

ROOT = Path(__file__).resolve().parents[1]
X = ['input']
INPUTS = [[], [0], [3, 1, 2], [5, 4, 9, 9], [-7, 2.5, 0], [1, True], [[1, 2], [3]], ['a', '\x7f'], 7, 0, -2.5, 'abc', True, None, {'a': 1}, [10**12, 3], [10**15], [999999999999.96875], float('nan'), (1, 2), [1] * 300]


def program(r, kind='list', depth=0):
    """a random program over the installed operators, mostly well typed"""
    if depth > 3 or r.random() < 0.2: return list(X)
    if r.random() < 0.03: return r.choice(([], ['nothing', X], ['input', X], X * 2, 'input', ['d_tail'], [5]))
    if cosmos.HIGHER and r.random() < 0.15:
        n = r.choice(sorted(cosmos.HIGHER)); fin, fout, args, out, _ = cosmos.HIGHER[n]
        return [n, program(r, fout, depth + 1), *(program(r, a, depth + 1) for a in args)]
    names = [n for n, v in cosmos.OPS.items() if v[1] in (kind, '*')] if r.random() < 0.95 else list(cosmos.OPS)
    n = r.choice(sorted(names) or sorted(cosmos.OPS)); return [n, *(program(r, a, depth + 1) for a in cosmos.OPS[n][0])]


def result(f, *a):
    try: v = f(*a)
    except BaseException as e: return 'raised', type(e).__name__, str(e)  # noqa: BLE001  (WorkExhausted is one)
    return 'returned', repr(v), repr(type(v))


@needs_native
class NativeRun(unittest.TestCase):
    def setUp(self):
        solver.BIDIR_ENUMERATOR or solver.Rei()                            # the default backend
        from rei.native_enum import rei_native
        self.rn = rei_native; self.old = native_run.MODE, native_run.LOG, dict(native_run.COUNTS); native_meter.install(self.rn); self.used = 0

    def tearDown(self):
        native_run.MODE, native_run.LOG = self.old[:2]; native_run.COUNTS.update(self.old[2]); native_run.install(self.rn)

    def mode(self, m): native_run.MODE = m; native_run.install(self.rn)

    def session(self, mode, calls, limit=None, defer=0, change=None):
        """the results of `calls` (functions of the current execute) under one new meter, and all it was charged"""
        self.mode(mode); m = work.Meter(); strict.COUNTS.clear(); strict.DETAIL.clear()
        with work.work_mode(m):
            if change: change(m)
            m.limit, m.defer = limit, defer
            self.used += mode == 'native' and cosmos.execute.runner is not None and cosmos.execute.runner.kernel() is not None
            out = [result(c, cosmos.execute) for c in calls]; m.limit = None
        return out, list(m.c.items()), dict(strict.COUNTS), dict(strict.DETAIL)

    def same(self, calls, **k):
        want = self.session('python', calls, **k)
        for mode in ('native', 'check'):
            got = self.session(mode, calls, **k)
            for i, (a, b) in enumerate(zip(got[0], want[0])): self.assertEqual(a, b, (mode, i))
            self.assertEqual(got[1:], want[1:], mode)
        return want

    def calls(self, r, n):
        out = []
        for _ in range(n):
            p = program(r); xs = [r.choice(INPUTS) for _ in range(r.randrange(5))]; good = []
            for x in xs:
                try: y = work.pristine()['execute'](p, x, {})
                except Exception: y = r.choice(INPUTS)  # noqa: BLE001
                good.append({'input': x, 'output': y if r.random() < 0.85 else r.choice(INPUTS)})
            others = [program(r) for _ in range(6)] + [p]
            out += [lambda f, p=p, xs=xs: [f(p, x, {}) for x in xs], lambda f, p=p, xs=xs: native_run.run_all(f, p, xs), lambda f, p=p, c=good: native_run.fits(f, p, c),
                    lambda f, q=others, c=good: native_run.first_fit(f, q, c)]
            if xs: out.append(lambda f, p=p, x=xs[0]: f(p, x, {}))
        return out

    def test_random_programs(self):
        r = random.Random(1)
        with solver.ab_ctx():
            kinds = {x[0] for _ in range(12) for x in self.same(self.calls(r, 60))[0]}
        self.assertEqual(kinds, {'returned', 'raised'}); self.assertEqual(self.used, 12)

    def test_where_the_allowance_ends(self):
        r = random.Random(2); ends = set()
        with solver.ab_ctx():
            for i in range(60):
                calls = self.calls(r, 6); rate = work.Meter().units_rate
                got = self.same(calls, limit=r.randrange(1, 60) * rate['executions'] + r.randrange(400) * rate['visits_logical'], defer=int(i % 10 == 0))
                ends |= {x[2] for x in got[0] if x[1] == 'WorkExhausted'}
        self.assertEqual(ends, {'executions', 'visits_logical'}); self.assertEqual(self.used, 60)

    def learned(self):
        """a learned operator that charges its own work through work mode's execute, and one that fails on some inputs"""
        def twice(x): return cosmos.execute(['concat', X, X], x, {})
        def fails(x):
            if len(x) > 2: raise KeyError('mine')
            return cosmos.execute(['reverse', X], x, {})
        return {'t_twice': (('list',), 'list', twice), 't_fails': (('list',), 'list', fails)}

    def test_operators_in_python(self):
        r = random.Random(3)
        with solver.ab_ctx():
            new = self.learned(); cosmos.OPS.update(new)
            try:
                p = ['concat', ['t_twice', X], ['t_fails', ['d_tail', X]]]; xs = [[1, 2], [3], [4, 5, 6], [1, 2, 3, 4]]
                fixed = [lambda f: native_run.run_all(f, p, xs), lambda f: native_run.run_all(f, p, xs[:3]), lambda f: native_run.fits(f, p, [{'input': [1, 2], 'output': [1, 2, 1, 2, 2]}])]
                got = self.same(fixed)[0]; self.assertEqual(got[0][:2], ('raised', 'KeyError')); self.assertEqual([x[0] for x in got[1:]], ['returned'] * 2); self.assertEqual(got[2][1], 'True')
                rate = work.Meter().units_rate['executions']
                for k in range(1, 40): self.same(fixed, limit=k * rate // 2)
                for _ in range(4): self.same(self.calls(r, 40))
                self.mode('native'); m = work.Meter()
                with work.work_mode(m):                                     # the operator's own exception object comes through
                    e = KeyError('this one'); cosmos.OPS['t_fails'] = (('list',), 'list', lambda x: (_ for _ in ()).throw(e))
                    with self.assertRaises(KeyError) as c: native_run.run_all(cosmos.execute, ['t_fails', X], [[1]])
                    self.assertIs(c.exception, e)
            finally:
                for n in new: del cosmos.OPS[n]

    def test_strict_mode(self):
        r = random.Random(4); back = 0
        with solver.ab_ctx(), strict.installed('strict-v1'):
            for _ in range(8):
                got = self.same(self.calls(r, 40)); back += dict(got[1])['exec_python']
        self.assertGreater(back, 50); self.assertGreater(self.used, 0)       # calls the kernel gave back, and Python ran

    def test_who_stays_in_python(self):
        calls = [lambda f: native_run.run_all(f, ['reverse', X], [[1, 2], [3]]), lambda f: f(['reverse', X], [1, 2], {})]
        with solver.ab_ctx():
            log = []
            def logging(m):
                real = m.charge
                def charge(k, n=1): log.append(k); real(k, n)
                m.charge = charge
            self.same(calls, change=logging); self.assertEqual(self.used, 0); n = len(log); self.assertEqual(n % 3, 0); self.assertEqual(log[:n // 3], log[n // 3:2 * n // 3])

            def cancelable(m):
                cls = type(m)
                class Cancelable(cls):
                    def charge(self, k, n=1): cls.charge(self, k, n)
                m.__class__ = Cancelable
            self.same(calls, change=cancelable); self.assertEqual(self.used, 0)
            m = work.Meter()
            with work.work_mode(m):
                f = cosmos.execute
            self.assertEqual(vars(f), {})                                     # nothing kept after the block

    def test_without_a_meter(self):
        r = random.Random(5); kernel = work.pristine()['execute']
        with solver.ab_ctx():
            for c in self.calls(r, 300):
                self.mode('python'); want = result(c, kernel); self.mode('native'); self.assertEqual(result(c, kernel), want)
            self.assertIsNotNone(native_run._find(kernel, [])[0])
            m = work.Meter()                                                # the kernel's own execute charges nothing, also in work mode
            with work.work_mode(m): self.assertEqual(native_run.run_all(kernel, ['reverse', X], [[1, 2]]), [[2, 1]]); self.assertEqual(sum(m.c.values()), 0)

    def test_real_time_ends_a_scan(self):
        progs = [['reverse', X]] * 200000; cases = [{'input': [1, 2, 3], 'output': [1]}]
        with solver.ab_ctx():
            for mode in ('native', 'python'):
                self.mode(mode); i, how = native_run.first_fit(work.pristine()['execute'], progs, cases, 0.02); self.assertEqual(how, 'time'); self.assertGreater(i, 0); self.assertLess(i, len(progs))
                self.assertEqual(native_run.first_fit(work.pristine()['execute'], progs[:300], cases, 60.0), (300, 'none'))

    def test_a_program_changed_in_place_is_read_again(self):
        self.mode('native'); p = ['reverse', X]
        with solver.ab_ctx(), work.work_mode(work.Meter()):
            self.assertEqual(native_run.run_all(cosmos.execute, p, [[1, 2]]), [[2, 1]]); p[0] = 'd_tail'; self.assertEqual(native_run.run_all(cosmos.execute, p, [[1, 2]]), [[2]])

    def test_the_stages_catch_what_a_scan_catches(self):
        from rei import compose1, neuro_c2
        self.assertEqual(set(compose1.ERR), set(native_run.ERR)); self.assertEqual(set(neuro_c2.ERR), set(native_run.ERR))

    def test_check_mode_reports_a_planted_difference(self):
        with tempfile.TemporaryDirectory() as d, solver.ab_ctx():
            native_run.LOG = str(Path(d, 'log')); self.mode('check')
            with work.work_mode(work.Meter()):
                self.assertEqual(native_run.run_all(cosmos.execute, X, [[1]]), [[1]]); self.assertFalse(Path(d, 'log').exists())
                class Wrong:
                    MeterCore = self.rn.MeterCore; run_all = staticmethod(lambda *a: [[2]])
                native_run.RN = Wrong; self.assertEqual(native_run.run_all(cosmos.execute, X, [[1]]), [[1]])
            self.assertIn('DIFFERENT run_all', Path(d, 'log').read_text(encoding='utf-8'))

    def test_solves_are_equal(self):
        """answers, routes and charged work of whole solves with the stages that use the calls"""
        from rei import compose1, neuro_c2
        xs = [[3, 1, 2], [5, 4, 9, 9], [7, 2], [1, 0, 6, 8, 2]]; got = {}
        fs = [lambda x: x[::-1] + x, lambda x: sorted(x) + [len(x)], lambda x: [a + b for a, b in zip(x, x[::-1])], lambda x: [a * a - b + 7 for a, b in zip(x, x[::-1])]]
        with tempfile.TemporaryDirectory() as d:
            native_run.LOG = str(Path(d, 'log')); before = sum(native_run.COUNTS.values())
            for mode in ('python', 'python', 'native', 'check'):           # the first pass fills the process caches: cache_build_calls counts their builds
                self.mode(mode); got[mode] = []
                for f in fs:
                    task = {'cases': [{'input': x, 'output': f(x)} for x in xs]}
                    for run in (lambda rei: rei.solve(task, 1.0), lambda rei: compose1.stage(rei, task, 1.0), lambda rei: neuro_c2.stage(rei, task, 1.0)):
                        m = work.Meter(); rei = solver.Rei(mode='single-shot')
                        with solver.language(), work.work_mode(m), rei.exam():
                            m.limit = None; a = run(rei)
                        got[mode].append(json.dumps([a.get('program') if isinstance(a, dict) else a, m.c]))
            self.assertFalse(Path(d, 'log').exists())
        self.assertEqual(got['native'], got['python']); self.assertEqual(got['check'], got['python']); self.assertGreater(sum(native_run.COUNTS.values()), before + 1000)

    def test_switches(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}
        code = 'from rei import solver, native_enum, native_run; print(native_run.MODE, native_run.RN is not None)'
        go = lambda c=code, **e: subprocess.run([sys.executable, '-c', c], cwd=ROOT, env=dict(env, **e), capture_output=True, text=True)
        self.assertEqual(go().stdout.strip(), 'native True'); self.assertEqual(go(REI_RUN='check').stdout.strip(), 'check True')
        self.assertEqual(go(REI_RUN='python').stdout.strip(), 'python False'); self.assertEqual(go(REI_LEGACY_DEFAULTS='1').stdout.strip(), 'python False')
        self.assertEqual(go(REI_LEGACY_DEFAULTS='1', REI_RUN='native').stdout.strip(), 'native True'); self.assertNotEqual(go(REI_RUN='rust').returncode, 0)
        self.assertEqual(go('from rei import backend; backend.apply("python"); ' + code).stdout.strip(), 'native False')


if __name__ == '__main__': unittest.main()
