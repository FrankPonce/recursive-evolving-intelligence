"""Item 1, scheduler phase accounting (rei/scheduler.metered_phase, rei/libbound PHASE_METER / PHASE_ELIGIBLE) and
META1V2's work bank across save / restart / continuation.

- metered_phase: a phase's work is bounded by its own share; running it out ends the phase only and restores the
  allowance; exhausting the solve's own allowance still propagates
- regression (VOCAB-P7 RESULT-LB: SM55 deduce losses): SM0-D3-reset3-P, solved by deduce with the whole allowance, is lost
  when a LIB-BOUND v1 split removes nothing usable (the bounded phase then runs the whole allowance: the reserve phase
  never runs); PHASE_ELIGIBLE runs one phase and recovers it; PHASE_METER stops the bounded phase at its share
- continuity: a persistent Rei that saves, restarts and continues has the same rows (units, programs, bonus, bank) as an
  uninterrupted one under a work budget, in both modes
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PHASE = r'''
import sys, json
sys.path.insert(0, {root!r})
from rei import solver, work as W, context as CX, libbound as LB
from rei.solver import Rei, language
d = json.load(open({io!r}, encoding='utf-8'))
t = [x for x in d['tasks'] if x['id'] == {tid!r}][0]
solver.warm_process(1.0)
rei = CX.configure(Rei(mode='single-shot'), vocab='local', scope='all')
CX.LIB_BOUND = LB.Config(version=1)
out = []
with language():
    for elig, meter in {modes!r}:
        LB.PHASE_ELIGIBLE, LB.PHASE_METER = elig, meter
        m = W.Meter()
        with W.work_mode(m), rei.exam():
            r = rei.solve({{'cases': t['cases']}}, 10.0)
        st = rei.ctx['stats'][-1]
        out.append({{'via': r.get('via'), 'exhausted': m.solves[-1]['exhausted'], 'hidden_ok': bool(r['program']) and bool(r['ok'](t['hidden'])),
                    'phase': st.get('libbound_phase'), 'bounded_exhausted': st.get('libbound_phase_exhausted'), 'usable': st.get('libbound_usable_removed')}})
print(json.dumps(out))
'''

BANK = r'''
import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, {root!r})
from rei import solver, work as W, meta1, context as CX
from rei.life import start
from rei.solver import Rei, language
xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6, 4, 1]]
fs = [lambda x: sorted(x)[::-1], lambda x: sum(x) - max(x), lambda x: x[::2] + x[1::2], lambda x: [len(x)] * 2,
      lambda x: [v for v in x if v % 2] or [0], lambda x: [(sum(x) * 7 + 3 * i) % 97 for i in range(3)]]
tasks = [{{'cases': [{{'input': x, 'output': f(x)}} for x in xs]}} for f in fs]
mode = {mode!r}
def session(path, restart_at, drop=None):
    rei = Rei(persistent=True, lineage=path, mode=mode); rows = []
    if mode == 'lifelong': CX.configure(rei, vocab='local', scope='all')
    else: rei._meta1_bank = {{'bank': 4.0 * meta1.SCALE, 'unit': 'units'}}     # a positive bank: solves are paid a bonus
    for i, t in enumerate(tasks):
        if i == restart_at:
            rei.commit('test', {{'at': i}})
            rei = Rei(persistent=True, lineage=path, mode=mode)               # a restart: a new instance from the lineage
            if drop == 'bank': rei._meta1_bank = None
            if drop == 'teach': rei._teach_store = None
        with language():
            m = W.Meter(); meta1.LAST_TASK = None
            with W.work_mode(m):
                r = rei.solve(t, 1.0)                                    # not in exam(): there every task has an empty bank
            if mode == 'lifelong' and r.get('program') is not None: rei.learn(t, r['program'], r['via'])
        b = meta1.LAST_TASK or {{}}
        rows.append([m.solves[-1]['units'], json.dumps(r.get('program')), r.get('via'), b.get('bonus'), b.get('bank_after')])
    return rows
solver.warm_process(1.0)
out = {{}}
with tempfile.TemporaryDirectory() as d:
    for name, cut, drop in {sessions!r}:
        p = Path(d) / name; start(p); out[name] = session(p, cut, drop)
print(json.dumps(out))
'''


def run(code, timeout=1800):
    e = dict(os.environ); e.pop('REI_PORTFOLIO', None); e['REI_LIMITS'] = 'seq-8192'
    p = subprocess.run([sys.executable, '-I', '-c', code], cwd=ROOT, env=e, capture_output=True, text=True, timeout=timeout)
    assert p.returncode == 0, p.stderr[-2500:]
    return json.loads(p.stdout.strip().splitlines()[-1])


class PhaseAccountingTest(unittest.TestCase):
    def test_metered_phase(self):
        code = ('import sys, json; sys.path.insert(0, %r)\n'
                'from rei import solver, work as W, scheduler as S\n'
                'm = W.Meter(); out = {}\n'
                'with W.work_mode(m):\n'
                '    m.limit = m.units() + 10 * W.SCALE\n'
                '    lim = m.limit; u0 = m.units()\n'
                '    with S.metered_phase(1.0) as st:\n'
                '        while True: m.charge("executed", 1000)\n'
                '    out["exhausted"] = st["exhausted"]; out["bounded"] = m.units() - u0 <= 1.1 * W.SCALE; out["restored"] = m.limit == lim\n'
                '    try:\n'
                '        with S.metered_phase(100.0):\n'
                '            while True: m.charge("executed", 1000)\n'
                '    except W.WorkExhausted: out["outer"] = True\n'
                '    out["restored2"] = m.limit == lim\n'
                'print(json.dumps(out))') % str(ROOT)
        self.assertEqual(run(code), {'exhausted': True, 'bounded': True, 'restored': True, 'outer': True, 'restored2': True})

    def test_regression_pointless_split(self):
        io = ROOT / 'experiments' / 'SM-0' / 'dev' / 'SM0-D3-io.json'
        today, eligible, metered = run(PHASE.format(root=str(ROOT), io=str(io), tid='SM0-D3-reset3-P',
                                                    modes=[(False, False), (True, False), (False, True)]))
        # today: the split removed nothing usable, the bounded phase ran the whole allowance, the reserve never ran
        self.assertEqual((today['hidden_ok'], today['exhausted'], today['phase']), (False, True, None))
        # split only when the removed knowledge could serve the task: one phase, deduce recovers it
        self.assertEqual((eligible['hidden_ok'], eligible['via'], eligible['phase'], eligible['usable']), (True, 'deduce', 'single', 0))
        # the bounded phase's work share enforced at the meter: it stops there and the reserve phase runs
        self.assertTrue(metered['bounded_exhausted'])

    def test_meta1_bank_continuity(self):
        """single-shot default (META1V2 bank, TEACH): saved, restarted and continued = uninterrupted; controls: a restart
        that loses the bank, or the record of which entries TEACH installed, does not reproduce the rows"""
        r = run(BANK.format(root=str(ROOT), mode='single-shot', sessions=[
            ('whole', None, None), ('cut2', 2, None), ('cut4', 4, None), ('nobank', 2, 'bank'), ('noteach', 2, 'teach')]))
        self.assertTrue(all(row[3] > 0 for row in r['whole']), r['whole'])               # every solve was paid a bonus
        self.assertEqual(r['cut2'], r['whole'])
        self.assertEqual(r['cut4'], r['whole'])
        self.assertNotEqual(r['nobank'], r['whole'])
        self.assertNotEqual(r['noteach'], r['whole'])

    def test_lifelong_continuity(self):
        """lifelong default (LIB-BOUND state, TEACH, learning after each solve): restarted = uninterrupted"""
        r = run(BANK.format(root=str(ROOT), mode='lifelong', sessions=[('whole', None, None), ('cut3', 3, None)]))
        self.assertEqual(r['cut3'], r['whole'])


if __name__ == '__main__':
    unittest.main()
