"""Import order must not matter (P0 screen crash, 2026-12-20): importing rei.bench or rei.native_backward FIRST (before
rei.solver) once re-entered rei.solver mid-import, whose snapshot_pristine() read a partially initialized
rei.native_backward (AttributeError: no attribute 'B_scan'). Each order runs in a FRESH process, then one single-shot
solve on native3 when rei_native is importable (else on the Python backend)."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = r'''
import sys
sys.path.insert(0, {root!r})
first = {first!r}
try:
    __import__(first)
except ImportError as e:                       # rei_native absent: the native module cannot be imported at all
    if 'rei_native' not in str(e):
        raise
    first = 'skipped (' + str(e) + ')'
from rei import backend
try:
    backend.apply('native3'); used = 'native3'
except ImportError:
    backend.apply('python'); used = 'python'
from rei.solver import Rei, language
task = {{'cases': [{{'input': x, 'output': [2 * v for v in x]}} for x in ([1, 2], [3, 0, 5], [7], [4, 4, 1])]}}
from rei.work import Meter, work_mode
rei = Rei(mode='single-shot')
with language(), rei.exam():
    with work_mode(Meter()):                   # deterministic v7 allowance (a 1 s wall budget is flaky in a cold process)
        r = rei.solve(task, 5.0)
    assert r['program'] is not None, 'no program'
    assert r['ok']([{{'input': [9, 1], 'output': [18, 2]}}]), 'wrong program'
print('IMPORT-ORDER OK', first, used)
'''


class ImportOrderTest(unittest.TestCase):
    def _run(self, first):
        code = SCRIPT.format(root=str(ROOT), first=first)
        p = subprocess.run([sys.executable, '-I', '-c', code], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertIn('IMPORT-ORDER OK', p.stdout)
        return p.stdout

    def test_bench_first(self):
        self._run('rei.bench')

    def test_native_backward_first(self):
        self._run('rei.native_backward')

    def test_native_exec_first(self):
        self._run('rei.native_exec')

    def test_solver_first(self):
        self._run('rei.solver')


if __name__ == '__main__':
    unittest.main()
