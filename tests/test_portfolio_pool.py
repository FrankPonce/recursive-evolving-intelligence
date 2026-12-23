"""PARALLEL-B without fork (rei/portfolio_pool.py): the warm spawn pool gives the sequential runner's rows under a work
budget (results, programs and charged units), across the first solve (lazy memory load replayed from the pre-solve
snapshot), nested portfolio invocations (replayed from the parent's log) and a second Rei object (snapshot re-sent), before
and after the pool is ready, and with fewer workers than members."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SOLVE = r'''
import sys, json
sys.path.insert(0, {root!r})
from rei import solver, textbook as T, work as W, portfolio as PF
from rei.solver import Rei, language
xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6, 4, 1]]
fs = [lambda x: sorted(x)[::-1], lambda x: [v for v in x if v % 2] or [0], lambda x, s=1: [(sum(x) * 7 + s + 3 * i) % 97 for i in range(3)]]
rows = []
from rei import portfolio_pool as PP
PP.WORKERS, PP.FREE_MB = 2, 0                      # two real workers: the members queue for them
reis = (Rei(mode='single-shot'), Rei(mode='single-shot'))
with language():
    for k, rei in enumerate(reis):
        if k and PF.PORTFOLIO == 'spawn': assert PP.prepare() == 2      # the first Rei ran before the pool was ready
        for f in fs:
            m = W.Meter()
            with W.work_mode(m), rei.exam():
                r = rei.solve({{'cases': [{{'input': x, 'output': f(x)}} for x in xs]}}, {seconds})
            rows.append([m.solves[-1]['units'], json.dumps(r.get('program')), r.get('via'), PF.LAST.get('executor'), (T.LAST or {{}}).get('offered', 0)])
print(json.dumps(rows))
'''


def solves(mode, seconds=1.0, **more):
    env = dict(os.environ, REI_PORTFOLIO=mode, **more)
    p = subprocess.run([sys.executable, '-I', '-c', SOLVE.format(root=str(ROOT), seconds=seconds)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
    assert p.returncode == 0, p.stderr[-2500:]
    return json.loads(p.stdout.strip().splitlines()[-1])


class PortfolioPoolTest(unittest.TestCase):
    def test_spawn_equals_sequential(self):
        seq, sp = solves('seq'), solves('spawn')
        self.assertEqual(sp[0][3], 'seq')                                # before readiness: the sequential runner
        self.assertTrue(all(r[3] == 'spawn' for r in sp[3:]), sp)        # after: the pool really ran
        self.assertEqual([r[:3] for r in sp], [r[:3] for r in seq])      # same units, programs, sources

    def test_with_the_textbook(self):
        """placement 'first' puts other functions into her library for every task: a worker must replay from her state without them,
        not from an earlier task's. 2 s: the picker finishes within its limit (at 1 s it is stopped and offers nothing)"""
        seq, sp = solves('seq', 2.0, REI_TEXTBOOK='first'), solves('spawn', 2.0, REI_TEXTBOOK='first')
        self.assertTrue(all(r[4] for r in sp), sp)                       # functions were offered in every solve
        self.assertTrue(all(r[3] == 'spawn' for r in sp[3:]), sp)
        self.assertEqual([r[:3] for r in sp], [r[:3] for r in seq])


if __name__ == '__main__':
    unittest.main()
