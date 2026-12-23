"""WHY-MISSED (experiments/WHY-MISSED/PLAN.md) on made-up tasks: one planted case per cause, step structure, the report,
the kill test's rule, and tracing neutral (equal charged work and program with the watcher off and on, both backends)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / 'tools', ROOT / 'experiments' / 'WHY-MISSED'):
    sys.path.insert(0, str(p))
from rei import solver, whymissed as WM  # noqa: E402

XS = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6]]
IN = ['input']
rev = lambda x: x[::-1]  # noqa: E731
hard = lambda x: [(3 * v * v + v + 11) % 23 for v in x]  # noqa: E731


def concept(f, u=lambda x: x, **kw): return {'kind': 'concept', 'u': [u(x) for x in XS], 'v': [f(u(x)) for x in XS], **kw}
def join(f): return {'kind': 'join', 'u': None, 'v': [f(x) for x in XS]}
def task(f): return {'cases': [{'input': x, 'output': f(x)} for x in XS]}


class TestSteps(unittest.TestCase):
    def test_structure_and_bypass(self):
        a, b, f = sorted, rev, lambda x: sorted(x) + x[::-1]
        st = WM.prepare(task(f), [concept(a), concept(b), join(f)])
        self.assertEqual([s['in'] for s in st], [[-1], [-1], [0, 1]])
        self.assertEqual(WM.first_missed(st, {1: []}), 0)
        self.assertIsNone(WM.first_missed(st, {2: []}))                 # the answer was produced: earlier steps are bypassed
        self.assertEqual(WM.first_missed(st, {0: [], 1: []}), 2)

    def test_refuses_unusable_steps(self):
        with self.assertRaises(ValueError): WM.prepare(task(rev), [concept(sorted)])
        with self.assertRaises(ValueError): WM.prepare(task(rev), [concept(rev, hard), join(rev)])


class TestCauses(unittest.TestCase):
    """The watched state is planted, so each verdict is known; the asking is real."""

    @classmethod
    def setUpClass(cls): cls.rei = solver.Rei(mode='single-shot')

    def ask(self, f, steps, produced=(), done=9, max_size=48, reps=None, offered=(), found=False, wrong=False, library=None, cut=False):
        w = WM.Watch(self.rei, task(f), steps)
        for i in produced: w.produced[i] = ['bidir']
        w.offered = None if offered is None else set(offered); w.offer_cut = cut
        if library is not None: w.library = library
        with solver.language():
            with WM._context(self.rei, w): _, _, pools = WM.ask_enumerator(w.cases, 50)
            w.bidir = {'done': done, 'reps': reps or {}, 'max_size': max_size, 'prune': 'novelty', 'pools': pools}
            r = WM.diagnose(self.rei, w, found, wrong, cands=3000, seconds=0.05)
        json.dumps(r); return r

    def test_f_wrong_program(self):
        r = self.ask(rev, [concept(rev)], produced=[0], found=True, wrong=True)
        self.assertEqual(r['cause'], 'f'); self.assertIsNone(r['first'])

    def test_c_answer_kept_but_not_returned(self):
        self.assertEqual(self.ask(rev, [concept(rev)], produced=[0])['cause'], 'c')

    def test_c_refused_by_her_own_rule(self):
        r = self.ask(rev, [concept(rev)], max_size=1)
        self.assertEqual((r['cause'], r['reason']), ('c', 'refused before running: size'))

    def test_b_level_not_reached(self):
        r = self.ask(rev, [concept(rev)], done=0)
        self.assertEqual(r['cause'], 'b'); self.assertEqual((r['steps'][0]['needs_level'], r['steps'][0]['done_level']), (1, 0))

    def test_within_levels_yet_not_kept_is_cannot_tell(self):
        self.assertEqual(self.ask(rev, [concept(rev)])['cause'], '?')

    def test_a_generator_gap(self):
        f = lambda x: x[::-1] + x  # noqa: E731
        r = self.ask(f, [concept(f)])
        self.assertEqual((r['cause'], r['reason']), ('a', 'the forward generator never puts the bare input last'))

    def test_a_witness_outside_and_b_witness_inside(self):
        out = self.ask(hard, [concept(hard, witness=['no_such_operator', IN])])
        self.assertEqual((out['cause'], out['reason']), ('a', 'operator outside the vocabulary'))
        ins = self.ask(hard, [concept(hard, witness=['reverse', IN])])
        self.assertEqual(ins['cause'], 'b')

    def test_d_owned_not_offered(self):
        lib = [['reverse', IN]]
        r = self.ask(rev, [concept(rev)], library=lib)
        self.assertEqual((r['cause'], r['steps'][0]['not_offered']), ('d', 'not a learned entry'))
        self.assertEqual(self.ask(rev, [concept(rev)], library=lib, offered=None)['cause'], '?')
        self.assertEqual(self.ask(rev, [concept(rev)], library=lib, cut=True)['cause'], '?')      # a cut list proves nothing

    def test_e_join_never_tried(self):
        f = lambda x: sorted(x) + x[::-1]  # noqa: E731
        r = self.ask(f, [concept(sorted), concept(rev), join(f)], produced=[0, 1], done=2,
                     reps={0: ['sort', IN], 1: ['reverse', IN]})
        self.assertEqual((r['first'], r['cause']), (2, 'e'))

    def test_unknown_piece_is_cannot_tell(self):
        r = self.ask(hard, [concept(hard)])
        self.assertEqual((r['cause'], r['reason']), ('?', 'not built when asked (form or depth)'))


_CHILD = r"""
import contextlib, json, sys
sys.path.insert(0, sys.argv[1])
from rei import backend as B
B.apply(sys.argv[3])
from rei import observe, solver, whymissed as WM, work as W
xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6]]
f = lambda x: [a + b for a, b in zip(sorted(x), x)] + [max(x)]
task = {'cases': [{'input': x, 'output': f(x)} for x in xs]}
steps = [{'kind': 'concept', 'u': xs, 'v': [sorted(x) for x in xs]}, {'kind': 'join', 'u': None, 'v': [f(x) for x in xs]}]
rei = solver.Rei(mode='single-shot'); on = sys.argv[2] == 'on'; m = W.Meter()
with solver.language(), observe.recording('DETAILED' if on else 'OFF'):
    with (WM.watching(rei, task, steps) if on else contextlib.nullcontext()) as w, W.work_mode(m):
        r = rei.solve(task, 0.4)
print('RESULT ' + json.dumps({'units': m.units(), 'charged': {k: m.c[k] for k in W.COUNTERS}, 'program': r.get('program'), 'via': r.get('via'),
                              'probe': observe.STEP_PROBE is None, 'seen': on and 0 in w.produced and w.errors == 0}))
"""


class TestNeutral(unittest.TestCase):
    def _solve(self, how, backend):
        o = subprocess.run([sys.executable, '-c', _CHILD, str(ROOT), how, backend], capture_output=True, text=True,
                           env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
        line = next((l for l in o.stdout.splitlines() if l.startswith('RESULT ')), None)
        self.assertIsNotNone(line, o.stderr[-2000:])
        return json.loads(line[7:])

    def _same(self, backend):
        a, b = self._solve('off', backend), self._solve('on', backend)
        for k in ('units', 'charged', 'program', 'via'): self.assertEqual(a[k], b[k], k)
        self.assertTrue(a['probe'] and b['probe'])                      # off by default, and removed after a watched solve
        self.assertTrue(b['seen'])

    def test_python(self): self._same('python')

    def test_native3(self):
        try: from rei import native_enum  # noqa: F401
        except ImportError: self.skipTest('no native core here')
        self._same('native3')


class TestReportAndRule(unittest.TestCase):
    def test_report(self):
        import why_report as WR
        row = lambda i, cause=None: {'id': i, 'arm': 'X', 'solved': cause is None, 'n_steps': 1, 'first': None if cause is None else 0,  # noqa: E731
                                     'steps': [{'kind': 'concept', 'produced': cause is None, 'owned': False, 'offered': None}],
                                     **({} if cause is None else {'cause': cause, 'reason': 'r'})}
        with tempfile.TemporaryDirectory() as d:
            for n, rows in (('b', [row('S0A:1', 'b'), row('S0B:2', '?')]), ('a', [row('S0A:1'), row('S0B:2', '?')])):
                (Path(d) / n).mkdir(); (Path(d) / n / 'why-w0.jsonl').write_text('\n'.join(map(json.dumps, rows)))
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()): r = WR.main([f'{d}/b', f'{d}/a'])
        self.assertEqual((r['before']['causes']['b'], r['after']['causes']['b']), (1, 0))
        self.assertEqual(r['moves'], {'b -> solved': 1}); self.assertEqual(r['before']['by_family'], {'S0': {'b': 1, '?': 1}})
        self.assertFalse(r['after']['informative'])

    def test_five_steps(self):
        import why_report as WR
        s = lambda cid, **k: {'kind': 'concept', 'cid': cid, 'produced': False, 'owned': False, 'offered': None, 'right_before': False, 'wrong_before': False, **k}  # noqa: E731
        t = lambda i, *st: ((None, f'S0A:{i}'), {'id': f'S0A:{i}', 'solved': False, 'level': 2, 'single_concept': False, 'steps': list(st)})  # noqa: E731
        own = {'owned': True, 'right_before': True}
        rows = dict([t(1, s('a', **own, offered=True, called=False), s('b', right_before=True)), t(2, s('a', **own, offered=False, not_offered='demoted')),
                     t(3, s('b', wrong_before=True), s('c')), t(4, s('a', **own, offered=True, called=True)),
                     ((None, 'S0A:5'), {'id': 'S0A:5', 'solved': True, 'level': 1, 'single_concept': True, 'stored': 'unknown operator', 'steps': []})])
        c = WR.chain(rows)
        self.assertEqual([c['tasks_by_earliest_break'][k] for k in WR.CHAIN], [1, 0, 1, 1, 0, 1])
        self.assertEqual([c['concepts'][k] for k in WR.CHAIN], [1, 1, 1, 1, 1, 1])
        self.assertEqual((c['failed_tasks'], c['all_concepts_right_before'], c['not_offered_because']), (4, 3, {'demoted': 1}))
        self.assertEqual(c['right_before_but_not_produced_now'], 4)
        self.assertEqual(c['single_concept_tasks'], {'all': 1, 'right': 1, 'right_kept': {'unknown operator': 1}})

    def test_kill_rule_and_draw(self):
        import predict as P
        base = {'self_solved': 0, 'self_solved_right': 0, 'not_storable': 0, 'concepts': 4}
        rows = lambda op, rn, cl: [{**base, 'claimed': cl, 'claim_opens': i < op, 'random_opens': i < rn} for i in range(100)]  # noqa: E731
        self.assertEqual(P.verdict(rows(80, 60, 3))['verdict'], 'SURVIVES')
        self.assertEqual(P.verdict(rows(79, 10, 3))['verdict'], 'DEAD')
        self.assertEqual(P.verdict(rows(90, 71, 3))['verdict'], 'DEAD')
        self.assertEqual(P.verdict(rows(100, 0, 4))['verdict'], 'DEAD')
        opened = {f't{i}': 1 if i < 150 else 3 for i in range(200)}; d = P.draw(opened, 100)
        self.assertEqual((len(d), sum(opened[t] == 1 for t in d), d), (100, 75, P.draw(dict(reversed(opened.items())), 100)))


if __name__ == '__main__':
    unittest.main()
