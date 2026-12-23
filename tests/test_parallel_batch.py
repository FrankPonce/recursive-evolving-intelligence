"""PARALLEL-C: batched evaluation in the native Search (rei.native_factorial.PARALLEL_BATCH) is exact. Search level:
native batched = native unbatched (= the Python reference) over factorial_equiv's configurations and variants (slices,
work mode, an allowance running out, resumed slices, Enumerator.run), batch sizes 8 / 64 and 1 / 2 threads, both
profiles. Solve level: REI solves under a work budget with batching on (2 threads) give the same programs and charged
units as with it off, and batches really ran.
PARALLEL-ADAPTIVE (REI_PARALLEL_BATCH=auto): searches batch only on inputs of at least PARALLEL_MIN_ELEMENTS elements
on average; adaptive search runs (and runs switching batching on and off between slices) = unbatched; adaptive solves
on long inputs batch and equal unbatched ones; on short inputs they do not batch; the thread rule max(1, C // N)."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from tests.native_build import needs_native  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
H = ROOT / 'native' / 'harness'


def run(args, env=None):
    e = dict(os.environ, PYTHONPATH=str(ROOT), **(env or {}))
    return subprocess.run([sys.executable, '-I'] + [str(a) for a in args], cwd=ROOT, env=e, capture_output=True, text=True, timeout=3000)


SOLVE = r'''
import sys, json
sys.path.insert(0, {root!r})
from rei import solver, work as W, native_factorial as NF
from rei.solver import Rei, language
xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6, 4, 1]]
if {long!r}:
    xs = [[(v * 7 + j) % 23 for j in range(30)] for v in range(4)]
fs = [lambda x: sorted(x)[::-1], lambda x: [v * 2 for v in x][1:], lambda x: sum(x) - max(x), lambda x: x[::2] + x[1::2],
      lambda x: [a + b for a, b in zip(x, x[1:])]]
rei = Rei(); rows = []
with language():
    for f in fs:
        m = W.Meter()
        with W.work_mode(m), rei.exam():
            r = rei.solve({{'cases': [{{'input': x, 'output': f(x)}} for x in xs]}}, 2.0)
        rows.append([m.solves[-1]['units'], json.dumps(r.get('program')), r.get('via')])
print(json.dumps({{'rows': rows, 'batches': NF.PAR_STATS[0], 'searches': NF.PAR_SEARCHES}}))
'''


@needs_native
class ParallelBatchTest(unittest.TestCase):
    def test_search_batched_equals_unbatched(self):
        for prof, extra in (('legacy-256', ['--batches', '8,64,auto']), ('seq-8192', ['--compact', '--batches', '8,auto', '--seqlen', '8'])):
            p = run([H / 'batch_equiv.py', '--limits', prof, '--tasks', '3', '--cands', '600', '--threads', '1,2'] + extra)
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            self.assertIn('mismatching 0', p.stdout, p.stdout[-2500:])

    def solves(self, mode, long=False):
        env = dict(os.environ, REI_PARALLEL_BATCH=mode, REI_PARALLEL_THREADS='2')
        p = subprocess.run([sys.executable, '-I', '-c', SOLVE.format(root=str(ROOT), long=long)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_solves_batched_equal_unbatched(self):
        off, on = self.solves('0'), self.solves('64')
        self.assertGreater(on['batches'], 0)                       # batching really ran
        self.assertEqual(off['batches'], 0)
        self.assertEqual(off['rows'], on['rows'])                  # same programs, same charged units

    def test_adaptive_solves(self):
        short = self.solves('auto')
        self.assertEqual(short['batches'], 0)                      # short inputs: no search batched
        self.assertEqual(short['searches'][1], 0)
        off, auto = self.solves('0', long=True), self.solves('auto', long=True)
        self.assertGreater(auto['batches'], 0)                     # long inputs (30 elements): batched
        self.assertGreater(auto['searches'][1], 0)
        self.assertEqual(off['rows'], auto['rows'])

    def test_thread_rule(self):
        code = ('import os, sys; sys.path.insert(0, %r); from rei import native_factorial as NF; '
                'NF.PARALLEL_THREADS = 0; os.environ["REI_CPU_SHARE"] = sys.argv[1]; n = NF.parallel_threads(); '
                'c = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(); '
                'NF.PARALLEL_BATCH = "auto"; print(n == max(1, c // int(sys.argv[1])), NF.batch_size_for([list(range(40))]) == (NF.AUTO_BATCH if n >= 2 else 0))') % str(ROOT)
        for share in ('1', '2', '1000'):
            env = dict(os.environ); env.pop('REI_PARALLEL_THREADS', None)
            p = subprocess.run([sys.executable, '-I', '-c', code, share], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
            self.assertEqual(p.stdout.split(), ['True', 'True'], p.stdout + p.stderr[-1500:])


if __name__ == '__main__':
    unittest.main()
