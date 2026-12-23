"""P2+P4 shared reasoning scheduler (rei/scheduler.py): budget-preserving stage allowances and the specialist interface.

The two tests about the reserve run with the textbook off and in both places (REI_TEXTBOOK; rei/textbook.py): placed last, it is a
specialist itself, with a reserve of its own.

- no specialist: the record shows today's caps given unchanged, no displacement, no specialist ran
- an installed specialist runs after ordinary reasoning fails, on its reserve from the tail only: every non-tail stage's
  cap is identical to the run without it; its accepted candidate is the answer with its own checker; the record logs it
- a specialist that runs out of its allowance ends itself, not the solve (no exhaustion of the solve)
- REI_SPECIALISTS installs registered specialists (cond); unknown names are an error
- with the PARALLEL-B portfolio (sequential executor), specialists are members after the baseline ones and their shares
  come from the tail member's
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RUN = r'''
import sys, json, random
sys.path.insert(0, {root!r})
from rei import solver, work as W, scheduler as SCH, specialists as SP, portfolio as PF
from rei.solver import Rei, language
rng = random.Random(5)
xs = [[rng.randrange(50) for _ in range(5)] for _ in range(4)]
task = {{'cases': [{{'input': x, 'output': [rng.randrange(1000) for _ in range(3)]}} for x in xs]}}   # no program fits
mode = {mode!r}

class Magic(SP.Specialist):
    name = 'magic'; share = 0.2
    def propose(self, task, snap, budget, cancel):
        yield SP.SCH.Candidate(['magic'], 'magic', complexity=1, work=budget.spent(), deps=())
    def fits(self, p, cases):
        return p == ['magic']

class Hog(SP.Specialist):
    name = 'hog'; share = 0.1
    def propose(self, task, snap, budget, cancel):
        m = W.active()
        while True:
            m.charge('structural')
        yield None

rei = Rei(mode='single-shot'); out = {{}}
specs = {{'none': [], 'magic': [Magic()], 'hog': [Hog(), Magic()]}}[mode]
with language(), SCH.install(*specs):
    m = W.Meter()
    with W.work_mode(m), rei.exam():
        r = rei.solve(task, 1.0)
    rec = m.solves[-1]
    out = {{'via': r.get('via'), 'ok': r['ok'](task['cases']), 'exhausted': rec['exhausted'], 'units': rec['units'],
           'allow': rec['allowance_units'], 'sched': SCH.row_fields()}}
    if {portfolio!r}:
        with SCH.solve_scope(1.0):
            ms = PF.members(rei, task, [[n, ['input']] for n in rei.names()])
        out['members'] = [(n, round(s, 6)) for n, s, _ in ms]
print(json.dumps(out))
'''


def run(mode, portfolio=False, env=None, executor='0'):
    """executor: REI_PORTFOLIO for the solve ('0' = the serial path; 'seq' / 'fork' = specialists as portfolio members)"""
    e = dict(os.environ, **(env or {}))
    e.pop('REI_SPECIALISTS', None)
    e['REI_PORTFOLIO'] = executor
    p = subprocess.run([sys.executable, '-I', '-c', RUN.format(root=str(ROOT), mode=mode, portfolio=portfolio)], cwd=ROOT, env=e,
                       capture_output=True, text=True, timeout=1800)
    assert p.returncode == 0, p.stderr[-2500:]
    return json.loads(p.stdout.strip().splitlines()[-1])


TEXTBOOK = (('0', [], 0.0), ('first', [], 0.0), ('last', ['textbook'], 0.2))      # REI_TEXTBOOK, its specialists, its reserve (x 1.0 s)


class SchedulerTest(unittest.TestCase):
    def test_no_specialist(self):
        for place, own, reserve in TEXTBOOK:
            with self.subTest(textbook=place):
                r = run('none', env={'REI_TEXTBOOK': place})
                s = r['sched']
                self.assertEqual(r['via'], None)
                self.assertEqual([e['name'] for e in s['specialists']], own)
                self.assertEqual(s['displacement_s'], 0)
                self.assertTrue(all(v['today'] == v['given'] for v in s['caps'].values()))
                self.assertAlmostEqual(s['reserve'], reserve)
                self.assertLessEqual(r['units'], 1.05 * r['allow'])

    def test_specialist_on_reserve(self):
        for place, own, reserve in TEXTBOOK:
            with self.subTest(textbook=place):
                base, r = run('none', env={'REI_TEXTBOOK': place}), run('magic', env={'REI_TEXTBOOK': place})
                self.assertEqual(r['via'], 'magic')
                self.assertTrue(r['ok'])                                 # checked by the specialist's own checker
                self.assertFalse(r['exhausted'])
                s = r['sched']
                self.assertAlmostEqual(s['reserve'], 0.2 + reserve)     # 0.2 x S0 (1.0 s), beside the textbook's own
                self.assertEqual([e['name'] for e in s['specialists']], ['magic'])
                self.assertTrue(s['specialists'][0]['accepted'])
                for k, v in base['sched']['caps'].items():              # every non-tail stage keeps today's cap
                    if k != 'reibest-tail':
                        self.assertEqual(s['caps'][k], v, k)
                self.assertLessEqual(r['units'], r['allow'])

    def test_exhausted_specialist(self):
        r = run('hog')
        self.assertFalse(r['exhausted'])                                 # the solve was not exhausted
        names = [(e['name'], e.get('exhausted'), e['accepted']) for e in r['sched']['specialists']]
        self.assertEqual(names[0], ('hog', True, False))
        if len(names) > 1:                                               # the next specialist still had time left
            self.assertEqual(r['via'], 'magic')

    def test_specialists_in_portfolio(self):
        """the same semantics through the PARALLEL-B portfolio (sequential runner; forked too where fork exists): a
        specialist answers only when no baseline member fits, its record entry reaches the solve's record, and a specialist
        that runs out of its allowance ends itself, not the solve"""
        for ex, (place, own, _) in [(ex, t) for ex in ['seq'] + (['fork'] if hasattr(os, 'fork') else []) for t in TEXTBOOK]:
            r = run('magic', executor=ex, env={'REI_TEXTBOOK': place})
            self.assertEqual(r['via'], 'magic', ex)
            self.assertTrue(r['ok'])
            self.assertEqual([e['name'] for e in r['sched']['specialists']], ['magic'] + own, ex)      # every specialist is a member
            self.assertEqual([e['accepted'] for e in r['sched']['specialists']], [True] + [False] * len(own))
            self.assertLessEqual(r['units'], r['allow'])
            h = run('hog', executor=ex, env={'REI_TEXTBOOK': place})
            self.assertFalse(h['exhausted'], ex)
            names = [(e['name'], e.get('exhausted'), e['accepted']) for e in h['sched']['specialists']]
            self.assertEqual(names[0], ('hog', True, False), ex)
            self.assertEqual(h['via'], 'magic', ex)

    def test_env_install(self):
        code = 'import sys; sys.path.insert(0, %r); from rei import solver, scheduler as S; print([s.name for s in S.SPECIALISTS])' % str(ROOT)
        p = subprocess.run([sys.executable, '-I', '-c', code], cwd=ROOT, env=dict(os.environ, REI_SPECIALISTS='cond'), capture_output=True, text=True, timeout=600)
        self.assertEqual(p.stdout.strip(), "['cond']", p.stderr[-1500:])
        p = subprocess.run([sys.executable, '-I', '-c', code], cwd=ROOT, env=dict(os.environ, REI_SPECIALISTS='nosuch'), capture_output=True, text=True, timeout=600)
        self.assertNotEqual(p.returncode, 0)

    def test_portfolio_members(self):
        r = run('magic', portfolio=True)
        names = [n for n, _ in r['members']]
        self.assertEqual(names[-1], 'magic')                             # after the baseline members
        base = dict(run('none', portfolio=True)['members'])
        got = dict(r['members'])
        tail = names[-2]
        self.assertAlmostEqual(got[tail], base[tail] - 0.2, places=6)    # the reserve comes from the tail member only
        for n in names[:-2]:
            self.assertAlmostEqual(got[n], base[n], places=6)


if __name__ == '__main__':
    unittest.main()
