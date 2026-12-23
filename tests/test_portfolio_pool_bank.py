"""META1V2's work bank (rei/meta1.py) and the spawn pool (rei/portfolio_pool.py).

A spawned worker replays the outermost solve through the bank wrapper, so it reads (and withdraws from) the bank of its
OWN copy of the Rei object. These tests look inside real workers: for every member run they compare the bank, the extended
allowance and the member's time cap with the parent's, over solves that move the bank, and compare the rows with the
sequential runner's (and the forked executor's where fork exists)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# run in the parent and (prepended to the worker's start code) in every worker: two members only (two workers), and one
# log line per portfolio invocation (parent) or member run (worker)
PROBE = r'''
import json as _j, os as _o, time as _t
from rei import portfolio as _PF, meta1 as _M
_who, _members, _run, _rm = {who!r}, _PF.members, _PF.run, _PF._run_member
def _log(**k):
    with open({log!r} + str(_o.getpid()), 'a') as f: f.write(_j.dumps(dict(k, who=_who, pid=_o.getpid(), t=_t.time())) + '\n')
_PF.members = lambda *a, **k: _members(*a, **k)[:2]
def _run2(ms, seconds, how, meter, *a, **k):
    if how in ('spawn', 'member', 'seq', 'fork'):
        t = _M.LAST_TASK or {{}}
        _log(how=how, seconds=seconds, bonus=t.get('bonus'), bank=t.get('bank_before'), limit=meter.limit if meter else None,
             left=(_PF.MEMBER_ONLY[0][1] - _t.time()) if how == 'member' and _PF.MEMBER_ONLY[0][1] else None)
    return _run(ms, seconds, how, meter, *a, **k)
def _rm2(fn, cap, meter, units):
    if _who == 'worker': _log(how='cap', cap=cap, units=units)
    return _rm(fn, cap, meter, units)
_PF.run, _PF._run_member = _run2, _rm2
'''

CODE = r'''
import sys, json
sys.path.insert(0, {root!r})
from rei import solver, work as W, portfolio as PF, portfolio_pool as PP, meta1
from rei.solver import Rei, language
probe = {probe!r}
real_popen = PP.subprocess.Popen
def popen(args, **k):
    args = list(args); args[3] = args[3].replace('from rei import portfolio_pool;', 'from rei import solver; exec(' + repr(probe['worker']) + '); from rei import portfolio_pool;')
    return real_popen(args, **k)
PP.subprocess.Popen = popen; PP.WORKERS, PP.FREE_MB = 2, 0
exec(probe['parent'])
xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6, 4, 1]]
fs = [lambda x, s=s: [(sum(x) * 7 + s + 3 * i) % 97 for i in range(3)] for s in (1, 2, 3)]      # unsolvable: the bank is spent
modes = {modes!r}                                 # work-budget runners to compare; the wall part always uses the pool
reis = {{m: Rei(mode='single-shot') for m in modes + ['wall']}}
out = {{}}
PF.PORTFOLIO = '0'; solver.warm_process(0.5)
assert PP.prepare() == 2
bank = [None]
def banked(rei, task):                            # exam() gives every task an empty bank: this test carries one itself
    rei._meta1_bank = dict(bank[0]); r = rei.solve(task, 1.0); bank[0] = dict(rei._meta1_bank)
    return r
def solve(rei, f, meter):
    task = {{'cases': [{{'input': x, 'output': f(x)}} for x in xs]}}
    if meter is None:
        with rei.exam(): r = banked(rei, task)
    else:
        with W.work_mode(meter), rei.exam(): r = banked(rei, task)
    return [meter.solves[-1]['units'] if meter else None, json.dumps(r.get('program')), meta1.LAST_TASK['bonus'], meta1.LAST_TASK['bank_after']]
with language():
    for mode in modes:
        PF.PORTFOLIO = mode; rei = reis[mode]
        bank[0] = {{'bank': 5.0 * meta1.SCALE, 'unit': 'units'}}
        out[mode] = [solve(rei, f, W.Meter()) for f in fs]
    PF.PORTFOLIO = 'spawn'; rei = reis['wall']
    bank[0] = {{'bank': 0.0, 'unit': 'seconds'}}; solve(rei, fs[0], None)      # first solve: the lazy memory load changes the state key
    bank[0] = {{'bank': 5.0, 'unit': 'seconds'}}
    out['wall'] = [solve(rei, f, None) for f in fs]
print(json.dumps(out))
'''


def go(modes, log):
    probe = {w: PROBE.format(who=w, log=log) for w in ('parent', 'worker')}
    e = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}
    p = subprocess.run([sys.executable, '-I', '-c', CODE.format(root=str(ROOT), probe=probe, modes=modes)], cwd=ROOT, env=e,
                       capture_output=True, text=True, timeout=600)
    assert p.returncode == 0, p.stderr[-3000:]
    lines = sorted((json.loads(l) for q in Path(log).parent.glob(Path(log).name + '*') for l in q.read_text().splitlines()), key=lambda l: l['t'])
    solves = []                                   # [(the parent's pool dispatch, the member replays it caused)]
    for l in lines:
        if l['how'] == 'spawn': solves.append((l, []))
        elif l['how'] == 'member': solves[-1][1].append(l)
    return json.loads(p.stdout.strip().splitlines()[-1]), solves


class PoolBankTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.modes = ['seq', 'spawn'] + (['fork'] if hasattr(os, 'fork') else [])
        cls.rows, cls.solves = go(cls.modes, str(Path(cls.tmp.name) / 'log.jsonl'))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_worker_bank_is_the_parents(self):
        """every member replay starts from the parent's bank and gets the parent's bonus, work and wall budgets alike"""
        self.assertEqual(len(self.solves), 7)                                  # 3 work, 1 + 3 wall
        self.assertGreater(len({p['bank'] for p, _ in self.solves}), 4)         # the bank really moved between solves
        for k, (parent, members) in enumerate(self.solves):
            self.assertEqual(len(members), 2)
            for m in members:
                self.assertEqual((m['bank'], m['bonus']), (parent['bank'], parent['bonus']), f'solve {k}')

    def test_extended_allowance(self):
        """what the bank wrapper changes for a worker: work budget, the same seconds and meter limit as the parent; wall
        budget, the member's time is the parent's deadline (its bonus included), never the worker's own"""
        for k, (parent, members) in enumerate(self.solves):
            for m in members:
                if parent['limit'] is not None:
                    self.assertEqual((m['seconds'], m['limit']), (parent['seconds'], parent['limit']), f'solve {k}')
                elif k > 3:                                                    # wall, pool warm, bonus > 0
                    self.assertGreater(parent['bonus'], 0)
                    self.assertGreater(m['left'], 1.0)                          # more than the base second
                    self.assertLessEqual(m['left'], 0.95 * parent['seconds'] + 0.05)

    def test_rows(self):
        """work budget: spawned (and forked) rows equal the sequential runner's while the bank moves"""
        for mode in self.modes[1:]:
            self.assertEqual(self.rows[mode], self.rows['seq'], mode)


if __name__ == '__main__':
    unittest.main()
