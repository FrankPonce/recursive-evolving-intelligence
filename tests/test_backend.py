"""REI's default backend (rei/backend.py): native3 for a plain Rei() when rei_native is importable; REI_BACKEND=python
(or backend.apply('python')) forces the Python reference; a runner that configured switches itself keeps them. The default
path equals the Python reference on a work-mode smoke (programs, routes, hidden validity, every logical counter)."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from tests.native_build import needs_native  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

PROBE = r'''
import json, os, sys
from rei import engine
from rei import backend, solver
import rei.work as W
if os.environ.get('RUNNER_SETS'):
    solver.BIDIR_ENUMERATOR = None; W.MEMO_CONCEPTS = False         # a runner configuring its own (Python) setup
from rei.solver import Rei, language
from exnihilo.cosmos import dump
rei = Rei(memory=False, components=('deduce', 'bidir', 'reibest'))
sw = backend._switches()
rows = []
if os.environ.get('SOLVE'):
    tasks = []
    for k, f in enumerate((lambda x: [v * 2 for v in x], lambda x: sorted(x)[::-1], lambda x: [v + k for k, v in enumerate(x)],
                           lambda x: [sum(x)] * len(x), lambda x: [v for v in x if v % 3 == 0], lambda x: [max(x) - v for v in x])):
        xs = [[(7 * i + 3 * k + j) % 23 for j in range(3 + (i + k) % 4)] for i in range(6)]
        tasks.append({'cases': [{'input': x, 'output': f(x)} for x in xs[:4]], 'hidden': [{'input': x, 'output': f(x)} for x in xs[4:]]})
    with language():
        for t in tasks:
            m = W.Meter()
            with W.work_mode(m), rei.exam():
                r = rei.solve({'cases': t['cases']}, 1.0)
            rows.append([r['via'], dump(r['program']), bool(r['program'] is not None and r['ok'](t['hidden'])), m.snapshot()['logical']])
print(json.dumps({'applied': backend.APPLIED[0], 'bidir': getattr(sw['solver.BIDIR_ENUMERATOR'], '__name__', None),
                  'reibest': sw['solver.REIBEST_NATIVE'], 'deduce': sw['deduce.NATIVE'], 'memo': sw['work.MEMO_CONCEPTS'], 'rows': rows}))
'''


def probe(**env):
    e = dict(os.environ, PYTHONPATH=str(ROOT), **env)
    e.pop('REI_BACKEND', None) if 'REI_BACKEND' not in env else None
    out = subprocess.run([sys.executable, '-c', PROBE], cwd=ROOT, env=e, capture_output=True, text=True, check=True, timeout=900)
    return json.loads(out.stdout.strip().splitlines()[-1])


class BackendTest(unittest.TestCase):
    @needs_native
    def test_default_is_native3(self):
        r = probe()
        self.assertEqual(r['applied'], 'native3')
        self.assertEqual((r['bidir'], r['reibest'], r['deduce'], r['memo']), ('NativeEnumerator', True, True, True))

    def test_missing_build_is_loud_once_and_recorded(self):
        code = ("import sys; sys.modules['rei_native'] = None; from rei.solver import Rei; Rei(); Rei(); from rei import backend, runinfo; "
                "a = runinfo.applied(); print(a['backend'], a['native_missing'])")
        run = lambda **e: subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True, timeout=120,
                                         env=dict({k: v for k, v in os.environ.items() if k != 'REI_BACKEND'}, **e))
        p = run(); self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr.count('WITHOUT ITS NATIVE BACKEND'), 1, p.stderr); self.assertRegex(p.stdout, '^python ModuleNotFoundError')
        p = run(REI_BACKEND='python'); self.assertEqual((p.stderr, p.stdout.split()), ('', ['python', 'None']))       # chosen: silent

    def test_force_python(self):
        r = probe(REI_BACKEND='python')
        self.assertEqual(r['applied'], 'python')
        self.assertEqual((r['bidir'], r['reibest'], r['deduce']), (None, False, False))

    def test_runner_configuration_respected(self):
        r = probe(RUNNER_SETS='1')
        self.assertEqual(r['applied'], 'runner-configured')
        self.assertEqual((r['bidir'], r['reibest'], r['memo']), (None, False, False))

    @needs_native
    def test_default_equals_python_on_a_smoke(self):
        a, b = probe(SOLVE='1'), probe(SOLVE='1', REI_BACKEND='python')
        self.assertEqual(a['applied'], 'native3'); self.assertEqual(b['applied'], 'python')
        self.assertEqual(len(a['rows']), 6)
        self.assertEqual(a['rows'], b['rows'])


if __name__ == '__main__':
    unittest.main()
