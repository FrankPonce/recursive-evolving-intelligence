"""The spawn pool's start-up and failures (rei/portfolio_pool.py), with fake workers: a few lines of Python that speak the
pool's protocol and misbehave on request, so no test here starts a real REI worker."""
import json
import os
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FAKE = r'''
import sys, os, time, struct, pickle
ready, mb, job = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
def send(o): b = pickle.dumps(o); sys.stdout.buffer.write(struct.pack('<Q', len(b)) + b); sys.stdout.buffer.flush()
def recv():
    h = sys.stdin.buffer.read(8)
    if len(h) < 8: os._exit(0)
    return pickle.loads(sys.stdin.buffer.read(struct.unpack('<Q', h)[0]))
if ready < 0: os._exit(3)
time.sleep(ready); send(('ready', mb))
while True:
    m = recv()
    if m[0] == 'stop': break
    if m[0] != 'run': continue
    if job == 'die': os._exit(3)
    if job == 'error': send((m[1], 'error', 'boom', None)); continue
    if job == 'late': time.sleep(max(0, m[7] - time.time()) + 20)
    send((m[1], 'ok', None, {}))
'''

HEAD = r'''
import sys, json, time, threading
sys.path.insert(0, {root!r})
from rei import solver, work as W, portfolio as PF, portfolio_pool as PP, meta1
from rei.solver import Rei, language
PP.WORKER_CODE = {fake!r}; PP.FREE_MB = 0
real, procs = PP.subprocess.Popen, []
def popen(args, **k):
    p = real(list(args) + FAKE_ARGS, **k); procs.append(p); return p
PP.subprocess.Popen = popen
xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6, 4, 1]]
hard = {{'cases': [{{'input': x, 'output': [(sum(x) * 7 + 3 * i) % 97 for i in range(3)]}} for x in xs]}}
easy = {{'cases': [{{'input': x, 'output': sum(x) - max(x)}} for x in xs]}}
rei = Rei(mode='single-shot'); PF.PORTFOLIO = '0'; solver.warm_process(0.2)
inside = [0.0]                                    # time a solve spends in the pool's own start-of-solve code
def timed(f):
    def g(*a, **k):
        t = time.perf_counter()
        try: return f(*a, **k)
        finally: inside[0] += time.perf_counter() - t
    return g
PP._pre_solve, PP.choose = timed(PP._pre_solve), timed(PP.choose)
def solve(task, secs=0.5, work=False, bank=None):
    def run():                                    # exam() starts every task with an empty bank: a test's bank is set inside it
        if bank is not None: rei._meta1_bank = dict(bank)
        return rei.solve(task, secs)
    m = W.Meter() if work else None; inside[0] = 0.0; PF.LAST.clear(); t = time.perf_counter()
    with language():
        if work:
            with W.work_mode(m), rei.exam(): r = run()
        else:
            with rei.exam(): r = run()
    return dict(wall=time.perf_counter() - t, inside=inside[0], ex=PF.LAST.get('executor'), program=json.dumps(r.get('program')),
                units=m.solves[-1]['units'] if m else None, bank=dict(meta1.LAST_TASK or {{}}), procs=len(procs))
def done(**k):
    print(json.dumps(dict(k, pids=[p.pid for p in procs], failed=PP._STATE['failed'], stats=PP.STATS)), flush=True)
'''


def scenario(body, ready=0.0, mb=50.0, job='ok'):
    code = HEAD.format(root=str(ROOT), fake=FAKE).replace('FAKE_ARGS', repr([str(ready), str(mb), job])) + body
    e = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}
    p = subprocess.run([sys.executable, '-I', '-c', code], cwd=ROOT, env=e, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr[-3000:]
    r = json.loads(p.stdout.strip().splitlines()[-1])
    r['log'] = [l for l in p.stderr.splitlines() if 'portfolio pool' in l]
    return r


def alive(pid):
    if os.name == 'nt':
        import ctypes
        k = ctypes.windll.kernel32; k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x1000, False, pid)
        if not h: return False
        c = ctypes.c_ulong(); k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(c)); k.CloseHandle(ctypes.c_void_p(h))
        return c.value == 259
    try: os.kill(pid, 0); return True
    except ProcessLookupError: return False


class PoolStartupTest(unittest.TestCase):
    def gone(self, r):
        self.assertTrue(r['pids'])
        end = time.time() + 3
        while any(map(alive, r['pids'])) and time.time() < end: time.sleep(0.05)
        self.assertEqual([p for p in r['pids'] if alive(p)], [])

    def test_slow_start_delays_no_solve_and_no_bank(self):
        """workers that take 60 s to start, so none is ready before the solves end however slow the machine: solves run
        serially meanwhile, spend under 0.25 s in pool code, and the bank pays the bonus the solve used, not a start-up;
        leaving while workers are still starting leaves no process behind"""
        r = scenario("PF.PORTFOLIO = 'spawn'; bank = {'bank': 5.0, 'unit': 'seconds'}\n"
                     "s = [solve(hard, bank=bank), solve(hard, bank=bank)]; done(s=s, settled=PP._STATE['settled'])", ready=60.0)
        self.assertFalse(r['settled'])
        for x in r['s']:
            self.assertIsNone(x['ex'])                                          # serial
            self.assertLess(x['inside'], 0.25)
            self.assertLess(x['wall'], 30.0)                                    # far less than one worker's start-up
            self.assertEqual(x['bank']['bank_before'], 5.0); self.assertGreater(x['bank']['bonus'], 0)     # the bank is in use
            self.assertGreater(x['bank']['withdrawn'], 0)                       # and this unsolved task draws on it
            self.assertLessEqual(x['bank']['withdrawn'], x['bank']['bonus'] + 2.0)      # 2 s: overshoot on a loaded machine
        self.assertEqual(len(r['pids']), 2)                                     # at most two starting at once
        self.assertEqual(r['log'], [])
        self.gone(r)

    def test_start_is_capped_and_clean(self):
        r = scenario("PP.WORKERS = 5; seen = []; PP.start(); t = time.time()\n"
                     "while not PP._STATE['settled'] and time.time() < t + 30:\n"
                     "    seen.append(sum(not w.ready for w in list(PP._POOL))); time.sleep(0.02)\n"
                     "PF.PORTFOLIO = 'spawn'; s = solve(hard); done(peak=max(seen), n=len(PP._POOL), s=s)", ready=0.4)
        self.assertEqual((r['n'], r['peak'], r['s']['ex']), (5, 2, 'spawn'))
        self.gone(r)

    def test_failures_fall_back_to_serial(self):
        """dies while starting / never ready / too much memory: one line, serial solves, no second attempt"""
        body = "PF.PORTFOLIO = 'spawn'; %s; a = solve(hard); n = PP.prepare(20); b = solve(hard); done(a=a, n=n, b=b)"
        cases = ((dict(ready=-1), 'pass', 'died while starting'), (dict(ready=60), 'PP.START_TIMEOUT = 0.5', 'not ready after'),
                 (dict(mb=400), 'pass', 'allows only 2 workers'))
        with ThreadPoolExecutor(2) as ex:
            rs = list(ex.map(lambda c: scenario(body % c[1], **c[0]), cases))
        for r, (_, _, why) in zip(rs, cases):
            self.assertEqual((r['n'], r['a']['ex'], r['b']['ex']), (0, None, None), why)
            self.assertEqual(len(r['log']), 1, r['log']); self.assertIn(why, r['log'][0])
            self.assertLessEqual(len(r['pids']), 3)
            self.gone(r)

    def test_worker_lost_during_a_solve(self):
        """its member runs in the parent instead: the work-budget row equals the sequential runner's; later solves are serial
        (work budget: the sequential runner)"""
        for job in ('die', 'error'):
            r = scenario("PP.WORKERS = 2; PF.PORTFOLIO = 'seq'; a = [solve(easy, 0.5, True) for _ in range(3)]\n"
                         "rei = Rei(mode='single-shot'); PF.PORTFOLIO = 'spawn'; PP.prepare(20)\n"
                         "b = [solve(easy, 0.5, True) for _ in range(3)]; done(a=a, b=b)", job=job)
            self.assertEqual([x['ex'] for x in r['b']], ['spawn', 'seq', 'seq'], job)
            self.assertEqual([(x['units'], x['program']) for x in r['b']], [(x['units'], x['program']) for x in r['a']], job)
            self.assertEqual(len(r['log']), 1, r['log'])
            self.gone(r)

    def test_straggler_never_blocks_the_next_solve(self):
        r = scenario("PP.WORKERS = 2; PF.PORTFOLIO = 'spawn'; PP.prepare(20); PP.GRACE = 0.0\n"
                     "s = [solve(hard) for _ in range(3)]; done(s=s)", job='late')
        self.assertEqual([x['ex'] for x in r['s'][:2]], ['spawn', None])         # both workers busy: serial, at once
        self.assertTrue(all(x['inside'] < 0.25 and x['wall'] < 10.0 for x in r['s']), r['s'])      # the members run 20 s more
        self.assertGreaterEqual(r['stats']['replaced'], 1)
        self.assertEqual(r['log'], [])
        self.gone(r)

    @unittest.skipIf(hasattr(os, 'fork'), 'the default uses fork here')
    def test_default_waits_for_a_third_solve(self):
        r = scenario("PF.PORTFOLIO = 'auto'; s = [solve(hard, 0.3) for _ in range(3)]; time.sleep(0.3); done(s=s, n=len(procs))")
        self.assertEqual([x['procs'] for x in r['s'][:2]], [0, 0])
        self.assertGreater(r['n'], 0)
        self.gone(r)


if __name__ == '__main__':
    unittest.main()
