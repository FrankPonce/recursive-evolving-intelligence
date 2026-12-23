"""TEXTBOOK-3 (experiments/TEXTBOOK-3/last.py): the textbook after REI's ordinary stages. Made-up tasks. REI_BACKEND picks the backend
of the solves (python by default)."""
import contextlib
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)] + [str(ROOT / 'experiments' / d) for d in ('TEXTBOOK-1', 'TEXTBOOK-3', 'EXT-3')]
import last as L  # noqa: E402
import offer as T  # noqa: E402
from rei import scheduler, work as W  # noqa: E402
from rei.solver import Rei  # noqa: E402
from exnihilo import cosmos, reasoning  # noqa: E402

XS = [[4, 9, 2, 7, 5], [1, 8, 3, 3, 6, 2], [12, 5, 7], [3, 1, 4, 1, 5, 9, 2], [10, 20, 6, 8], [7, 7, 1, 0, 2, 5]]
HID = [[2, 11, 5, 3, 8, 8], [9, 4, 16, 1], [6, 0, 13, 2, 7, 1, 5]]
F = {e['name']: e for e in T.book()}
SECS = 6.0


def task(g, i='made-up'): return {'id': i, 'cases': [{'input': x, 'output': g(x)} for x in XS], 'hidden': [{'input': x, 'output': g(x)} for x in HID]}


def shuffled(xs): return F['interleave_halves']['fn'](xs)[::-1]


def nothing_fits(xs): return [(x * 7919 + 31 * i * i + len(xs) ** 5) % 1009 for i, x in enumerate(xs)]


def arm(place='last', name='PICK6', **env): return mock.patch.dict(os.environ, {'REI_TEXTBOOK': name, 'REI_TEXTBOOK_PLACE': place, **env})


def mine(): return [n for n in cosmos.OPS if n.startswith('d_tb_')]


def setUpModule():
    """these tests compare an experiment's harness with REI without the textbook, whatever her default is"""
    from rei import defaults
    p = mock.patch.object(defaults, 'TEXTBOOK_DEFAULT', {'single-shot': '', 'lifelong': ''}); p.start(); unittest.addModuleCleanup(p.stop)


class TestLast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import bench_mode
        from rei import solver
        bench_mode.configure(os.environ.get('REI_BACKEND') or 'python')
        cls.language = staticmethod(solver.language)
        solver.warm_process(0.2)

    def solve(self, t, secs=SECS):
        """one solve as bench_mode.py does it"""
        rei = Rei(memory=False); rei.mode = 'single-shot'; m = W.Meter(); lib = list(rei.library); hook = reasoning.TAIL_RESERVE[0], scheduler.first_baseline
        with self.language(), (L.ctx(rei, t) if os.environ.get('REI_TEXTBOOK_PLACE') else contextlib.nullcontext({})) as info:
            with W.work_mode(m), rei.exam(): r = rei.solve({'cases': t['cases']}, secs)
            mh = dict(getattr(rei, '_multihyp_last', None) or {}); mh.pop('_runs', None)
            out = {'fit': r['program'] is not None and bool(r['ok'](t['cases'])), 'right': bool(r['program'] is not None and r['ok'](t['hidden'])),
                   'via': r['via'], 'program': json.dumps(r['program']), 'mh': json.dumps(mh, sort_keys=True, default=str), **{k: m.solves[-1][k] for k in ('units', 'exhausted')}}
            left = mine(); sched = scheduler.row_fields()
        self.assertEqual((mine(), scheduler.SPECIALISTS, (reasoning.TAIL_RESERVE[0], scheduler.first_baseline)), ([], [], hook)); self.assertEqual(rei.library[:len(lib)], lib)
        return out, dict(info), left, sched

    def test_an_ordinary_answer_is_untouched(self):
        vias = set()
        for g in (lambda x: [a + 5 for a in x], lambda x: sorted(x)[::-1], lambda x: [a for a in x if a > 4], lambda x: x + x[::-1], lambda x: x[1:3], lambda x: [a % 3 for a in x]):
            plain = self.solve(task(g))[0]; self.assertTrue(plain['fit'], plain); vias.add(plain['via'])
            with arm(): got, info, left, sched = self.solve(task(g))
            self.assertEqual(got, plain); self.assertFalse(info['ran']); self.assertEqual((info['picker_visits'], left, sched['specialists']), (0, [], []))
        print('answered by', sorted(vias)); self.assertGreater(len(vias), 1)

    def test_a_function_after_the_ordinary_stages(self):
        t = task(shuffled); plain = self.solve(t)[0]; self.assertFalse(plain['right'])
        with arm(): got, info, left, sched = self.solve(t); again = self.solve(t)[0]
        self.assertTrue(got['right'], (got, info, sched)); self.assertEqual(got, again)
        self.assertIn('interleave_halves', info['names']); self.assertIn('d_tb_interleave_halves', got['program']); self.assertTrue(left)
        self.assertLessEqual(info['start_s'], 0.8 * SECS * 1.01); (s,) = sched['specialists']
        self.assertTrue(s['accepted']); self.assertLessEqual(s['work_s'], 0.2 * SECS)
        self.assertGreaterEqual(s['work_s'], info['picker_visits'] * W.RATES['visits_logical'] * 0.999)
        self.assertLessEqual(got['units'], SECS * W.SCALE)
        with arm(REI_TEXTBOOK_TIMES='1'): timed, info, *_ = self.solve(t)
        self.assertEqual(timed, got); self.assertTrue(info['times']['calls'] and all(info['times'][k] > 0 for k in ('picker', 'stage', 'functions')))

    def test_nothing_found(self):
        from rei import neuro_c2 as N
        t = task(nothing_fits); seen = []; stage = N.stage
        with arm(), mock.patch.object(N, 'stage', lambda *a, **k: (seen.append((mine(), W.active().seconds())), stage(*a, **k))[1]): got, info, left, sched = self.solve(t)
        self.assertFalse(got['fit']); self.assertTrue(info['ran']); self.assertEqual(left, []); self.assertFalse(sched['specialists'][0]['accepted'])
        self.assertTrue(all(ops == [] for ops, _ in seen)); print('NEURO-C2 starts at', [round(s, 2) for _, s in seen], 'of', SECS, sched)

    def test_tasks_it_cannot_take(self):
        for g in (lambda x: sum(x) * 7919 % 1009, lambda x: [[a] for a in nothing_fits(x)]):
            plain = self.solve(task(g), 2.0)[0]
            with arm(): got, info, left, sched = self.solve(task(g), 2.0)
            self.assertEqual(got, plain); self.assertEqual((info['takes'], info['ran'], left, sched['reserve']), (False, False, [], 0.0))

    def test_an_allowance_the_picker_uses_up(self):
        with arm(): got, info, left, sched = self.solve(task(shuffled), 0.02)
        self.assertEqual((got['program'], left), ('null', []))

    def test_place_first_is_textbook_1(self):
        def rows(**env):
            with mock.patch.dict(os.environ, env):
                rei = Rei(memory=False); rei.mode = 'single-shot'; m = W.Meter(); t = task(shuffled)
                with self.language(), (L if 'REI_TEXTBOOK_PLACE' in env else T).ctx(rei, t) as info:
                    with W.work_mode(m), rei.exam(): r = rei.solve({'cases': t['cases']}, 3.0)
                    ok = r['ok'](t['hidden'])
                times = info.pop('times', None); return (json.dumps(r['program']), ok, m.solves[-1]['units'], info), times
        old = rows(REI_TEXTBOOK='PICK6')[0]; self.assertTrue(old[1])
        self.assertEqual(rows(REI_TEXTBOOK='PICK6', REI_TEXTBOOK_PLACE='first')[0], old)
        new, times = rows(REI_TEXTBOOK='PICK6', REI_TEXTBOOK_PLACE='first', REI_TEXTBOOK_TIMES='1'); self.assertEqual(new, old); self.assertGreater(times['calls'], 0)

    def test_wrong_settings(self):
        for a in (arm('middle'), arm(name='ALL50')):
            with a, self.assertRaises(ValueError), L.ctx(None, task(shuffled)): pass


if __name__ == '__main__':
    unittest.main()
