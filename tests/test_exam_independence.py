"""Under Rei.exam() a task's result, its charged units and its allowance depend on the task and on REI's state before the
exam only: not on earlier exam tasks, their order, or how many workers share them (audit D6).

A "worker" here is a Rei of its own that gets every k-th task (bench_mode.job_plan's deal); experiments/AUDIT-FIXES runs the
same comparison with real worker processes. MH2's learned policy is forced to skip, so every solved task pays META1V2's work
bank: without that, whether the bank moves at all would depend on the few tasks used here."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CODE = r'''
import sys, json, pickle
sys.path.insert(0, {root!r})
from rei import solver, work as W, context as CX, meta1
from rei.solver import Rei, language
meta1.decide = lambda *a, **k: False
mode = {mode!r}
xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6, 4, 1]]
fs = {{'max': lambda x: max(x), 'len': lambda x: len(x), 'hard': lambda x: [(sum(x) * 7 + 3 * i) % 97 for i in range(3)],
      'tail': lambda x: x[1:], 'double': lambda x: [v * 2 for v in x], 'rev': lambda x: sorted(x)[::-1]}}
task = lambda f: {{'cases': [{{'input': x, 'output': f(x)}} for x in xs]}}
solver.warm_process(0.3)
first = Rei(mode=mode)
if mode == 'lifelong':
    CX.configure(first, vocab='local', scope='all')
    with language():
        for f in (fs['rev'], fs['double']):                      # something for LIB-BOUND to offer
            with W.work_mode(W.Meter()): r = first.solve(task(f), 1.0)
            first.learn(task(f), r['program'], r['via'])
snap = pickle.dumps(first)
lb = lambda r: json.dumps((r.ctx or {{}}).get('libbound'), sort_keys=True)
def run(order, workers):
    rows, same = {{}}, True
    for w in range(workers):
        rei = pickle.loads(snap); before = lb(rei)
        with language():
            for name in order[w::workers]:
                m = W.Meter()
                with W.work_mode(m), rei.exam():
                    r = rei.solve(task(fs[name]), 1.0)
                s = m.solves[-1]; b = meta1.LAST_TASK or {{}}
                rows[name] = [s['units'], s['allowance_units'], json.dumps(r.get('program')), r.get('via'), b.get('bonus')]
        same = same and lb(rei) == before
    return rows, same
names = list(fs)
out = {{'one': run(names, 1), 'reversed': run(names[::-1], 1), 'three': run(names, 3)}}
print(json.dumps(out))
'''


def run(mode):
    e = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}
    p = subprocess.run([sys.executable, '-I', '-c', CODE.format(root=str(ROOT), mode=mode)], cwd=ROOT, env=e, capture_output=True, text=True, timeout=600)
    assert p.returncode == 0, p.stderr[-3000:]
    return json.loads(p.stdout.strip().splitlines()[-1])


class ExamIndependenceTest(unittest.TestCase):
    def check(self, mode):
        r = run(mode)
        one = r['one'][0]
        for other in ('reversed', 'three'):
            diff = {k: (one[k], r[other][0][k]) for k in one if one[k] != r[other][0][k]}
            self.assertEqual(diff, {}, f'{mode}: rows that depend on the {other} run')
        self.assertEqual(len({v[1] for v in one.values()}), 1)             # every task had the same allowance
        self.assertTrue(all(r[k][1] for k in r), f'{mode}: exam tasks changed LIB-BOUND\'s state')

    def test_single_shot(self):
        self.check('single-shot')

    def test_lifelong(self):
        self.check('lifelong')


if __name__ == '__main__':
    unittest.main()
