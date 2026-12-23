"""Regression (2026-12-20, found by MBX): under the native3 default, a work-mode solve followed by wall-clock solves in
the same process left the native fit scan permanently on its Python fallback ('execute patched without a meter'):
native adapters imported lazily inside a work-mode solve captured None as the engine's original execute. The Python
fallback is exact but slow, so later wall-clock solves lost most of their time and acquired no witness statistics.
Fix: rei.work.pristine() (originals captured outside any work mode, or at the outermost work_mode entry).

Each check runs in a fresh process: a work-mode solve first, then (a) wall-clock solves (exam, then learning) and
(b) a second work-mode solve. Required, for native3 and for the Python reference alike: the exam leaves the engine state
unchanged, the learning solves acquire witness statistics, no native component falls back after the work-mode solve
(native3), and the second work-mode solve is identical across the two backends (programs, routes, logical counters).
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from tests.native_build import needs_native  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

PROBE = r'''
import json
from rei import engine
from rei.solver import Rei, language
from rei.work import Meter, work_mode
from exnihilo.lineage import full_hash
from exnihilo.cosmos import dump
from rei import backend
T0 = {'cases': [{'input': x, 'output': sorted(x, reverse=True)[1:]} for x in ([3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8])]}
rei0 = Rei(memory=False, components=('deduce', 'bidir'))
with language(), work_mode(Meter()):
    rei0.solve(T0, 0.3)                                   # the work-mode solve first (imports native adapters lazily)
import sys
NFS = sys.modules.get('rei.native_fitscan'); NB = sys.modules.get('rei.native_backward')
fb0 = (dict(NFS.FALLBACKS) if NFS else {}, dict(NB.FALLBACKS) if NB else {})
xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6]]
fs = [lambda x: [v * 3 + 1 for v in x], lambda x: [v - 7 for v in x[::-1]]]
tasks = [{'cases': [{'input': x, 'output': f(x)} for x in xs]} for f in fs]
a, fresh = Rei(memory=False, components=('bidir',)), Rei(memory=False, components=('bidir',))   # (Rei is built outside language())
with language():
    h0 = full_hash(a.g.state)
    with a.exam():
        for t in tasks: a.solve(t, 2.0)
    exam_unchanged = full_hash(a.g.state) == h0
    for t in tasks: a.solve(t, 2.0)
    acquired = a.witness_stats() != fresh.witness_stats()
fb1 = (dict(NFS.FALLBACKS) if NFS else {}, dict(NB.FALLBACKS) if NB else {})
c = Rei(memory=False, components=('deduce', 'bidir'))
m = Meter()
with language(), work_mode(m):
    r = c.solve(tasks[0], 1.0)
print(json.dumps({'backend': backend.APPLIED[0], 'exam_unchanged': exam_unchanged, 'acquired': acquired,
                  'new_fallbacks': [{k: v - f0.get(k, 0) for k, v in f1.items() if v - f0.get(k, 0)} for f0, f1 in zip(fb0, fb1)],
                  'second': [r['via'], dump(r['program']), m.snapshot()['logical']]}))
'''


def probe(**env):
    e = dict(os.environ, PYTHONPATH=str(ROOT), **env)
    if 'REI_BACKEND' not in env:
        e.pop('REI_BACKEND', None)
    out = subprocess.run([sys.executable, '-c', PROBE], cwd=ROOT, env=e, capture_output=True, text=True, check=True, timeout=900)
    return json.loads(out.stdout.strip().splitlines()[-1])


@needs_native
class NativeAfterWorkModeTest(unittest.TestCase):
    def test_wall_clock_after_work_mode(self):
        n, p = probe(), probe(REI_BACKEND='python')
        self.assertEqual((n['backend'], p['backend']), ('native3', 'python'))
        for r in (n, p):
            self.assertTrue(r['exam_unchanged'], r['backend'])
            self.assertTrue(r['acquired'], r['backend'])
        self.assertEqual(n['new_fallbacks'], [{}, {}])               # no native fallback after the work-mode solve
        self.assertEqual(n['second'], p['second'])                   # deterministic work-mode solve: native3 = Python


if __name__ == '__main__':
    unittest.main()
