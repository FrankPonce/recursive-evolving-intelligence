"""PARALLEL-B (rei/portfolio.py): the single-task portfolio.

- executors on synthetic members: the forked executor gives the sequential executor's result and charges under a work
  budget (members after the winner never charged); under a wall budget it runs members concurrently, waits for earlier
  members only, cancels later ones and stops at the deadline (fork tests need os.fork: Linux)
- the switch: off by default; 'auto' needs >= 2 cores (REI_CPU_SHARE rule), never under the legacy switch
- REI solves under a work budget (single-shot profile, MH2V installed: selection mode, every member's fit goes to MH2V's
  selection): the sequential portfolio is deterministic, the forked one gives identical rows (Linux); with the portfolio
  off (and with 'auto' on one core) solves are the serial ones
"""
import json
import os
import subprocess
import sys
import time
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class _Exh(BaseException):
    pass


class _Meter:
    def __init__(self):
        self.c = {'a': 0, 'b': 0}; self.limit = 10 ** 9

    def units(self):
        return self.c['a'] + 2 * self.c['b']

    def charge(self, k):
        self.c[k] += 1
        if self.limit is not None and self.units() > self.limit:
            raise _Exh(k)


def _member(name, steps, fit_at, meter, sleep=0.0):
    def member(cap):
        for i in range(steps):
            if meter is not None: meter.charge('a' if i % 2 else 'b')
            if sleep: time.sleep(sleep)
            if fit_at is not None and i == fit_at: return {'program': [name, i], 'via': name}
        return None
    return member


def _pf():
    """rei.portfolio with a stand-in rei.work (no REI import needed for the executor tests)"""
    import importlib.util
    saved = sys.modules.get('rei.work')
    fake = types.ModuleType('rei.work'); fake.WorkExhausted = _Exh; fake.SCALE = 1000
    sys.modules['rei.work'] = fake
    spec = importlib.util.spec_from_file_location('_pf_test', ROOT / 'rei' / 'portfolio.py')
    pf = importlib.util.module_from_spec(spec); spec.loader.exec_module(pf)
    return pf, saved


SOLVE = r'''
import sys, json
sys.path.insert(0, {root!r})
from rei import solver, work as W, portfolio as PF
from rei.solver import Rei, language
xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6, 4, 1]]
fs = [lambda x: sorted(x)[::-1], lambda x: sum(x) - max(x), lambda x: x[::2] + x[1::2], lambda x: [len(x)] * 2,
      lambda x: [v for v in x if v % 2] or [0]]
rei = Rei(mode='single-shot'); rows = []
with language():
    for f in fs:
        m = W.Meter()
        with W.work_mode(m), rei.exam():
            r = rei.solve({{'cases': [{{'input': x, 'output': f(x)}} for x in xs]}}, 2.0)
        rows.append([m.solves[-1]['units'], json.dumps(r.get('program')), r.get('via'), r['ok']([{{'input': x, 'output': f(x)}} for x in xs])])
print(json.dumps({{'rows': rows, 'portfolio': PF.STATS, 'selected': bool(PF.LAST.get('selected'))}}))
'''


def solves(mode, share=None):
    env = dict(os.environ, REI_PORTFOLIO=mode)
    if share is not None: env['REI_CPU_SHARE'] = share
    p = subprocess.run([sys.executable, '-I', '-c', SOLVE.format(root=str(ROOT))], cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
    assert p.returncode == 0, p.stderr[-2000:]
    return json.loads(p.stdout.strip().splitlines()[-1])


class PortfolioTest(unittest.TestCase):
    def setUp(self):
        self.pf, self.saved = _pf()

    def tearDown(self):
        if self.saved is None: sys.modules.pop('rei.work', None)
        else: sys.modules['rei.work'] = self.saved

    def work_run(self, how, specs, share=0.25):
        m = _Meter()
        ms = [(n, share, _member(n, st, fa, m)) for n, st, fa in specs]
        r = self.pf.run(ms, 1000.0, how, m)
        return (r or {}).get('program'), dict(m.c), dict(self.pf.LAST)

    def test_executors_work_budget(self):
        specs = [('m0', 40, None), ('m1', 30, 20), ('m2', 2000, 5), ('m3', 10, 3)]
        seq = self.work_run('seq', specs)
        self.assertEqual(seq[0], ['m1', 20])                         # priority order, not finish order
        self.assertEqual(seq[1], {'a': 30, 'b': 31})                 # m0 (40 charges) + m1 (21); m2, m3 never charged
        exh = self.work_run('seq', [('x0', 10 ** 6, None), ('x1', 5, 3)], share=0.001)
        self.assertEqual(exh[0], ['x1', 3])                          # an exhausted member does not end the portfolio
        if hasattr(os, 'fork'):
            self.assertEqual(self.work_run('fork', specs)[:2], seq[:2])
            self.assertEqual(self.work_run('fork', [('x0', 10 ** 6, None), ('x1', 5, 3)], share=0.001)[:2], exh[:2])

    def test_executors_collect_all(self):
        """selection mode: every member runs (no cancellation), every member is charged, fork = seq"""
        specs = [('m0', 40, None), ('m1', 30, 20), ('m2', 200, 5), ('m3', 10, 3)]

        def go(how):
            m = _Meter()
            ms = [(n, 0.25, _member(n, st, fa, m)) for n, st, fa in specs]
            got = self.pf.run(ms, 1000.0, how, m, collect=lambda res: ([r and r.get('program') for r in res], None, 0))
            return got, dict(m.c)
        seq = go('seq')
        self.assertEqual(seq[0], [None, ['m1', 20], ['m2', 5], ['m3', 3]])
        self.assertEqual(seq[1], {'a': 20 + 10 + 3 + 2, 'b': 20 + 11 + 3 + 2})   # all charged: m0 40, m1 21, m2 6, m3 4 charges
        if hasattr(os, 'fork'):
            self.assertEqual(go('fork'), seq)

    @unittest.skipUnless(hasattr(os, 'fork'), 'fork executor: Linux')
    def test_fork_wall_budget(self):
        t = time.time()
        ms = [(n, 0.25, _member(n, st, fa, None, 0.01)) for n, st, fa in [('w0', 50, None), ('w1', 400, 10), ('w2', 5000, 3), ('w3', 10 ** 6, None)]]
        r = self.pf.run(ms, 5.0, 'fork', None)
        self.assertEqual(r['program'], ['w1', 10])                   # w2 fits first in time but w1 has priority
        self.assertLess(time.time() - t, 2.5)                        # waited for w0 (0.5 s) only, w2 and w3 cancelled
        t = time.time()
        r = self.pf.run([(n, 0.5, _member(n, 10 ** 6, fa, None, 0.01)) for n, fa in [('d0', None), ('d1', 2)]], 1.0, 'fork', None)
        self.assertEqual(r['program'], ['d1', 2])                    # the deadline ends the wait for d0
        self.assertLess(time.time() - t, 1.8)

    def test_count_physical(self):
        """the core count counts physical cores: SMT siblings once; without a topology, the CPU count"""
        cp = self.pf.count_physical
        self.assertEqual(cp([0, 1, 2, 3], core_of=lambda c: (0, c // 2)), 2)          # 2 cores x 2 threads
        self.assertEqual(cp([0, 1], core_of=lambda c: (0, 0)), 1)                     # one core's two siblings: 1
        self.assertEqual(cp([0, 8], core_of=lambda c: (0, c % 8)), 1)                 # Linux numbering: cpu n and n + 8
        self.assertEqual(cp([0, 1, 2], core_of=lambda c: (c, 0)), 3)                  # three packages
        self.assertEqual(cp([0, 1, 2], core_of=lambda c: None), 3)                    # no topology: CPU count

    def test_auto_not_under_work_budget(self):
        """'auto' stays serial while a work meter is active (explicit 'any' / 'fork' / 'seq' are not affected)"""
        code = ('import os, sys; sys.path.insert(0, %r); os.environ["REI_CPU_SHARE"] = "1"\n'
                'from rei import solver, portfolio as P, multihyp as MH, work as W\n'
                'cm = MH.installed(S=True, version="mh2", selector="verifier"); cm.__enter__()\n'
                'free = P.auto_blocked()\n'
                'm = W.Meter()\n'
                'with W.work_mode(m):\n'
                '    m.limit = m.units() + 10 ** 12; inside = P.auto_blocked(); e = P.executor()\n'
                '    P.PORTFOLIO = "seq"; forced = P.executor()\n'
                'print("|".join(map(str, (free, inside, e, forced))))') % str(ROOT)
        e = dict(os.environ); e.pop('REI_PORTFOLIO', None); e.pop('REI_LEGACY_DEFAULTS', None)
        p = subprocess.run([sys.executable, '-I', '-c', code], cwd=ROOT, env=e, capture_output=True, text=True, timeout=600)
        free, inside, ex, forced = p.stdout.strip().split('|')
        self.assertIn(free, ('None', 'one core'), p.stderr[-1500:])                     # 'one core' on a 1-core machine
        self.assertEqual((inside, ex), ('work budget', 'None'))                         # under a work meter: serial
        self.assertEqual(forced, 'seq')                                                 # explicit executors still allowed

    def test_switch(self):
        """default 'auto': the portfolio with the selector on >= 2 cores (fork available, MH2 / MH2V installed); serial with
        one core per worker, without a selector, under REI_PORTFOLIO=0 and under REI_LEGACY_DEFAULTS=1"""
        code = ('import os, sys; sys.path.insert(0, %r); os.environ["REI_CPU_SHARE"] = sys.argv[1]; '
                'from rei import solver, portfolio as P, multihyp as MH; d = P.PORTFOLIO; c = P.cores(); e0 = P.executor(); '
                'cm = MH.installed(S=True, version="mh2", selector="verifier"); cm.__enter__(); e1 = P.executor(); cm.__exit__(None, None, None); '
                'print(d, c, e0, e1)') % str(ROOT)

        def go(share, **env):
            e = dict(os.environ); e.pop('REI_PORTFOLIO', None); e.pop('REI_LEGACY_DEFAULTS', None); e.update(env)
            p = subprocess.run([sys.executable, '-I', '-c', code, share], cwd=ROOT, env=e, capture_output=True, text=True, timeout=600)
            out = p.stdout.split()
            self.assertEqual(len(out), 4, p.stdout + p.stderr[-1500:])
            return out
        d, c, e0, e1 = go('1')
        self.assertEqual(d, 'auto')                                   # the default
        self.assertEqual(e0, 'None')                                  # no selector installed: serial
        self.assertEqual(e1, 'fork' if hasattr(os, 'fork') and int(c) >= 2 else 'None')
        self.assertEqual(go('100000')[3], 'None')                     # one core per worker: serial
        self.assertEqual(go('1', REI_PORTFOLIO='0')[3], 'None')       # switched off
        self.assertEqual(go('1', REI_LEGACY_DEFAULTS='1')[3], 'None')  # the legacy switch keeps serial
        d, c, e0, e1 = go('1', REI_PORTFOLIO='any')                   # the PARALLEL-B opt-in, also without a selector
        self.assertEqual(e0, 'fork' if hasattr(os, 'fork') and int(c) >= 2 else 'None')

    def test_solves(self):
        off = solves('0')
        self.assertEqual(off['portfolio']['solves'], 0)
        self.assertEqual(solves('auto', share='100000')['rows'], off['rows'])   # one core: serial, identical rows
        seq = solves('seq')
        self.assertGreater(seq['portfolio']['solves'], 0)
        self.assertTrue(seq['selected'])                                      # MH2V in the profile: selection mode
        self.assertTrue(all(r[3] for r in seq['rows'] if r[1] != 'null'))     # every returned program fits
        self.assertEqual(solves('seq')['rows'], seq['rows'])                  # deterministic
        if hasattr(os, 'fork'):
            fk = solves('fork')
            self.assertGreater(fk['portfolio']['forked'], 0)
            self.assertEqual(fk['rows'], seq['rows'])                         # forked = sequential under a work budget


if __name__ == '__main__':
    unittest.main()
