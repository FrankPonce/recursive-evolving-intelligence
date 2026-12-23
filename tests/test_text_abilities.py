"""TEXT-ABILITIES (experiments/TEXT-ABILITIES): runner, scorer and writer's check, on synthetic rows and toy pairs only."""
import copy
import importlib
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'experiments' / 'TEXT-ABILITIES'
NAMES = ('common', 'run', 'score', 'check_tasks', 'smoke_check', 'make_toys')


def load():
    """the experiment's modules under their own short names, without leaving them in sys.modules (other experiments have a `common`)"""
    keep = {n: sys.modules.pop(n) for n in NAMES if n in sys.modules}; sys.path.insert(0, str(HERE))
    try: return [importlib.import_module(n) for n in NAMES]
    finally:
        sys.path.remove(str(HERE))
        for n in NAMES: sys.modules.pop(n, None)
        sys.modules.update(keep)


C, RUN, SCORE, CHECK, SMOKE, TOYS = load()


def design():
    """88 empty-handed tasks with the shape of the design: integers only, no text rule"""
    out = []
    for a in C.ABILITIES:
        for k in range(4):
            for role in C.ROLES:
                extra = CHECK.EXTRA.get(a, 0) if role == 'control' else 0
                ti = 'Int' if not extra else 'Pack[' + ','.join(['Int'] * (1 + extra)) + ']'
                x = lambda i: i if not extra else [i] * (1 + extra)  # noqa: B023, E731
                out.append({'id': f'{a}-{k}-{role}', 'pair': f'{a}-{k}', 'ability': a, 'role': role, 'types': {'in': ti, 'out': 'Int'}, 'constants': [],
                            'cases': [{'input': x(i), 'output': i} for i in range(5)], 'hidden': [{'input': x(i), 'output': i} for i in range(5, 15)]})
    return out


def row(t, right, wrong=False, constants=0): return {'id': t['id'], 'right': right, 'wrong': wrong, 'inside': {'constants': constants}}


def result(gaps, closed=(), reverse=(), lost_controls=(), c_right=(), c_wrong=()):
    """rows of the three arms: every pair solved, except the tests in `gaps`; controls in `reverse` (test solved) and `lost_controls` (both not)"""
    ts = design(); miss = set(gaps) | {x.replace('test', 'control') for x in reverse} | {y for x in lost_controls for y in (x, x.replace('test', 'control'))}
    A = [row(t, t['id'] not in miss) for t in ts]
    B = [row(t, t['id'] in closed) for t in C.select(ts, 'B', A)]
    a = {r['id']: r for r in A}
    cc = [row(t, (a[t['id']]['right'] or t['id'] in c_right) and t['id'] not in c_wrong, t['id'] in c_wrong, 1) for t in C.select(ts, 'C')]
    return ts, {'A': A, 'B': B, 'C': cc}


def tests_of(*abilities, n=4): return [f'{a}-{k}-test' for a in abilities for k in range(n)]


class Score(unittest.TestCase):
    def group(self, g, **k):
        v = SCORE.verdict(*result(**k)); return v['groups'][g], v

    def test_number_is_six(self):
        g = tests_of('T5', 'T9')
        for n, want in ((5, 'NO BUILD PROPOSAL (gap too small)'), (6, 'BUILD PROPOSAL JUSTIFIED')):
            s, v = self.group('bodies', gaps=g[:n]); self.assertEqual((s['net'], s['result']), (n, want))
        self.assertEqual(v['first'], ['bodies'])

    def test_reversed_pairs_and_slow_ones_are_taken_out(self):
        g = tests_of('T5', 'T9')
        self.assertEqual(self.group('bodies', gaps=g[:6], reverse=g[6:7])[0]['net'], 5)
        self.assertEqual(self.group('bodies', gaps=g[:7], closed=g[:2])[0]['net'], 5)
        self.assertEqual(self.group('bodies', gaps=g[:7], closed=g[:1])[0]['result'], 'BUILD PROPOSAL JUSTIFIED')

    def test_constants_need_both(self):
        g = tests_of('T2', 'T3', 'T4')
        for solved, wrong, score, ok in ((6, 0, 6, True), (5, 0, 5, False), (8, 1, 6, True), (7, 1, 5, False)):
            s, v = self.group('constants', gaps=g, c_right=g[:solved], c_wrong=g[solved:solved + wrong])
            self.assertEqual(v['constants_handed_in']['score'], score); self.assertEqual(s['result'] == 'BUILD PROPOSAL JUSTIFIED', ok, (solved, wrong))
        g5 = g[:5]; self.assertIn('gap too small', self.group('constants', gaps=g5, c_right=g5)[0]['result'])

    def test_a_control_lost_in_arm_c_costs(self):
        g = tests_of('T2', 'T3', 'T4')
        _, v = self.group('constants', gaps=g, c_right=g[:8], c_wrong=['T2-0-control'])
        self.assertEqual(v['constants_handed_in'], {'extra_right': 7, 'extra_wrong': 1, 'score': 5})

    def test_few_controls_means_not_measured(self):
        g = tests_of('T7', 'T8')
        self.assertEqual(self.group('conditions', gaps=[], lost_controls=g[:5])[0]['result'], 'NOT MEASURED')
        self.assertEqual(self.group('conditions', gaps=[], lost_controls=g[:4])[0]['result'], 'NO BUILD PROPOSAL (gap too small)')

    def test_order_and_expectations(self):
        _, v = self.group('bodies', gaps=tests_of('T5', 'T9')[:6] + tests_of('T7', 'T8'))
        self.assertEqual((v['justified'], v['first']), (['bodies', 'conditions'], ['conditions']))
        self.assertEqual((v['as_expected']['T1'], v['as_expected']['T2'], v['as_expected']['T5'], v['as_expected']['T6']), (True, False, True, None))
        self.assertIn('| T5 | 0 of 4 | 4 of 4 |', SCORE.table(v))

    def test_incomplete_gives_no_verdict(self):
        ts, rows = result(gaps=tests_of('T5')); cfg = {a: {'arm': a, 'secs': C.SECS[a], 'backend': 'native3', 'toy': False, 'tasks_sha256': 'x'} for a in 'ABC'}
        self.assertEqual(SCORE.complete(ts, rows, cfg, 'x'), [])
        for arm in 'ABC':
            r = copy.deepcopy(rows); r[arm][0] = {'id': r[arm][0]['id'], 'error': 'ValueError'}; self.assertTrue(SCORE.complete(ts, r, cfg, 'x'), arm)
            r = copy.deepcopy(rows); r[arm].pop(); self.assertTrue(SCORE.complete(ts, r, cfg, 'x'), arm)
            r = copy.deepcopy(rows); r[arm].append(r[arm][0]); self.assertTrue(SCORE.complete(ts, r, cfg, 'x'), arm)
            for k, v in (('secs', 9.0), ('backend', 'python'), ('toy', True), ('tasks_sha256', 'y')):
                self.assertTrue(SCORE.complete(ts, rows, {**cfg, arm: {**cfg[arm], k: v}}, 'x'), (arm, k))
        r = copy.deepcopy(rows); r['C'][0]['inside']['constants'] = 0; self.assertTrue(SCORE.complete(ts, r, cfg, 'x'))
        self.assertTrue(SCORE.complete(ts[:-2], rows, cfg, 'x'))


class Tasks(unittest.TestCase):
    def test_arms(self):
        ts, rows = result(gaps=['T5-1-test'], reverse=['T9-0-test'])
        self.assertEqual([len(C.select(ts, a, rows['A'])) for a in 'ABC'], [88, 1, 24])
        self.assertEqual({t['ability'] for t in C.select(ts, 'C')}, {'T2', 'T3', 'T4'})

    def test_pairs(self):
        ts = design(); C.check_design(ts)
        for bad in (ts[:-1], ts + ts[:1], ts[2:], [dict(ts[0], ability='T2')] + ts[1:], [{k: v for k, v in ts[0].items() if k != 'hidden'}] + ts[1:]):
            with self.assertRaises(ValueError): C.check_design(bad)

    def test_writers_check(self):
        ts = design(); n = CHECK.N_CONST
        for t in ts:
            if t['role'] == 'test' and t['ability'] in n: t['constants'] = ['#', '%'][:n[t['ability']]]
        f = {t['id']: (lambda *a: a[0]) for t in ts}
        faults = CHECK.faults(ts, f)
        self.assertTrue(faults); self.assertTrue(all('T3' in x for x in faults), faults)      # integers hold no delimiter; everything else is in order
        ts = [t for t in ts if t['ability'] != 'T3']
        only = lambda tasks, fs: [x for x in CHECK.faults(tasks, fs) if 'pairs per ability' not in x]  # noqa: E731
        self.assertEqual(only(ts, f), [])
        t = copy.deepcopy(ts); t[0]['cases'][0]['output'] = 99; self.assertEqual(only(t, f), ['line 1: case 1: the function gives another output'])
        t = copy.deepcopy(ts); t[0]['hidden'][0] = t[0]['cases'][0]; self.assertEqual(only(t, f), ['line 1: an input occurs twice'])
        t = copy.deepcopy(ts); t[0]['constants'] = []; self.assertEqual(only(t, f), ['line 1: 1 different fixed text(s) needed'])
        self.assertEqual(only(ts, {**f, ts[0]['id']: lambda *a: 1 / 0})[0], 'line 1: case 1: the function fails: ZeroDivisionError')

    def test_messages_hold_no_task_content(self):
        t = design(); t[0]['types'] = {'in': 'Str', 'out': 'Int'}; t[0]['cases'][0]['input'] = 4711
        with self.assertRaises(ValueError) as e: RUN.validate(t, False)
        self.assertNotIn('4711', str(e.exception))


class Runner(unittest.TestCase):
    """real solves on two toy pairs; the gates themselves run in the smoke, on both backends"""

    def test_constant_is_handed_in_and_removed(self):
        from exnihilo import cosmos
        from rei import lang_str as LS
        toys = {t['id']: t for t in TOYS.toys()}; RUN.validate(list(toys.values()), True); before = set(cosmos.OPS), LS.task_context
        c = RUN.one(toys['toy2-test'], 'C', 0.5, ['kx'])
        self.assertIsNone(c.get('error'), c.get('trace')); self.assertTrue(c['right']); self.assertIn('d_kt6b78', c['program']); self.assertEqual(c['inside']['constants'], 1)
        a = RUN.one(toys['toy2-test'], 'A', 0.2, ['kx'])
        self.assertIsNone(a.get('error'), a.get('trace')); self.assertFalse(a['right']); self.assertEqual(a['inside']['constants'], 0)
        self.assertEqual((set(cosmos.OPS), LS.task_context), before)

    def test_an_exception_becomes_a_row_error(self):
        t = dict(TOYS.toys()[0], types={'in': 'Int', 'out': 'Str'}); self.assertEqual(RUN.one(t, 'A', 0.1, [])['error'], 'ValueError')
        self.assertEqual(RUN.one(TOYS.toys()[0], 'C', 0.1, ['far too long'])['error'], 'ValueError')

    def test_smoke_gates_fail_on_an_error(self):
        ok = {'inside': {}, 'error': None}
        rows = {f'toy_{a}_{b}': [dict(ok, id=str(i)) for i in range(6)] for a in 'AC' for b in ('native3', 'python')}; rows['toy_B_native3'] = [dict(ok, id='0', error='KeyError')]
        self.assertFalse(dict(SMOKE.gates(rows))['no row has an error'])


if __name__ == '__main__':
    unittest.main()
