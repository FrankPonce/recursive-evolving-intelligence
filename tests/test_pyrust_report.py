"""PY-TO-RUST's profiler counts every second once, however deep Rust calls nest (job ptr1 failed its own check because the
report added a nested call's time to the call around it as well). A stand-in rei_native, whose `outer` calls Python back, which
calls `inner`, runs under the real hook in its own process; the real report reads what the hook wrote. No REI, no kernel."""
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'experiments' / 'PY-TO-RUST'

FAKE = {
    'rei_native.py': 'import functools, time\nouter = functools.partial(sorted, [0])\ninner = functools.partial(time.sleep)\n',
    'rei/__init__.py': '',
    'rei/bench.py': 'def missing_language(): return []\n',
    'rei/solver.py': '''import time
import rei_native


def warm_process(s): pass


def busy(s):
    t = time.perf_counter() + s
    while time.perf_counter() < t: pass


def back(x):
    busy(.15); rei_native.inner(.3)
    return 0


class Rei:
    def solve(self, task, seconds):
        busy(.2); rei_native.outer(key=back); rei_native.inner(.1)
''',
    'main.py': '''import sys
sys.path.insert(0, sys.argv[1])
import rei_native
from rei import solver
rei_native.inner(.05)                      # outside a solve: in neither measure
for _ in range(2): solver.Rei().solve({'cases': [{'input': [1], 'output': [1]}]}, 1)
''',
}


def load_report():
    s = importlib.util.spec_from_file_location('pyrust_report', HERE / 'report.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


class NestedRust(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); d = Path(cls.tmp.name)
        for name, text in FAKE.items():
            p = d / 'src' / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding='utf-8')
        env = {**os.environ, 'PYTHONPATH': str(HERE / 'hook'), 'PYRUST_OUT': str(d / 'prof')}
        r = subprocess.run([sys.executable, str(d / 'src' / 'main.py'), str(d / 'src')], env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr
        cls.report = load_report(); cls.T = cls.report.load(d / 'prof')

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def section(self, T):
        J = {}
        with contextlib.redirect_stdout(io.StringIO()): ok = self.report.section('x', T, J)
        return ok, J['x']

    def test_each_second_counts_once(self):
        T = self.T; ok, J = self.section(T)
        self.assertEqual(T['stat']['solves'], 2); self.assertEqual(T['rust_n'], {'rust:outer': 2, 'rust:inner': 4})
        old = sum(T['inc'][k] for k in T['rust_s'])                     # what the report summed before
        self.assertTrue(ok)
        self.assertLess(abs(J['in_rust_s'] - J['rust_clock_s']), .15 * J['rust_clock_s'])
        self.assertGreater(old, 1.3 * J['rust_clock_s'])                # so the old sum fails the 25 % check here
        self.assertLess(J['in_rust_s'], J['sampled_s'])

    def test_called_back_is_python_only(self):
        T = self.T; _, J = self.section(T)
        back = T['stat']['called_back_s']; leaf = sum(v for k, v in T['self'].items() if k[2].startswith('rust:') and not k[1].startswith('outside'))
        self.assertAlmostEqual(back + leaf, J['in_rust_s'], places=6)   # Rust itself + Python under it = time in Rust calls
        self.assertTrue(.2 < back < .5, back)                          # 2 x 0.15 s, not the 2 x 0.45 s of the callback

    def test_tolerance_is_still_25_percent(self):
        for f, want in ((1.2, True), (1.3, False)):
            T = {**self.T, 'stat': dict(self.T['stat'])}; T['stat']['in_rust_s'] = f * sum(T['rust_s'].values())
            self.assertEqual(self.section(T)[0], want)

    def test_offer_extrapolation(self):
        rows = [{'kind': 'solve', 'si': i // 4, 'eligible': 10 * i, 'units_outside_solves': int(1e9 * i), 'wall_s': 5} for i in range(8)] + [{'kind': 'session', 'library': 100, 'learned_items': 40}]
        T = {'offer': {**{f'{i} offer, running entries': .01 * i for i in range(8)}, **{f'{i} offer, ranking': .00002 * 10 * i * (10 * i + 60) for i in range(8)}}}; J = {}
        with contextlib.redirect_stdout(io.StringIO()): self.report.offer(rows, T, J)
        c = J['offer']['per_entry']
        for k, want in (('charged', .001), ('running entries', .001), ('ranking', .00002)): self.assertAlmostEqual(c[k], want, places=9)
        self.assertAlmostEqual(J['offer']['sessions'][2]['entries'], 55)

    def test_old_recordings_are_refused(self):
        T = {**self.T, 'stat': {k: v for k, v in self.T['stat'].items() if k != 'in_rust_s'}}
        with self.assertRaises(SystemExit): self.section(T)


if __name__ == '__main__': unittest.main()
