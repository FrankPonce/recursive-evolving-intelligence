"""The textbook on text, true/false, tuples, grids, pairs, decimals and several arguments (rei/textbook_kinds.py). Made-up tasks."""
import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'EXT-3')]
from rei import kinds as K, textbook as B, textbook_kinds as TK, to_python as TP, types1, work as W  # noqa: E402
from rei.solver import Rei  # noqa: E402

OWN = {e['name']: e for e in B.book() if e['kinds']}


def value(f, *a):
    try: return f(*a)
    except Exception: return 'error'  # noqa: BLE001


def task(xs, f, hidden=(), **kw): return {'cases': [{'input': x, 'output': f(*x) if 'arity' in kw else f(x)} for x in xs], 'hidden': [{'input': x, 'output': f(*x) if 'arity' in kw else f(x)} for x in hidden], **kw}


class TestTheBook(unittest.TestCase):
    def test_worked_examples_and_compiled(self):
        """the author's own example of every function of volumes 3 and 4, by the operator and by its compiled form"""
        n = 0
        for number, file, _ in B.VOLUMES[2:]:
            s = importlib.util.spec_from_file_location(f'examples_{number}', B.SHELF / file); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
            for e in OWN.values():
                if e['volume'] != number: continue
                xs, y = m.EXAMPLES[e['base']]; vs = [K.give(x, a) for x, a in zip(xs, e['parsed'])]; want = K.give(y, e['gives']); n += 1
                name, (ins, out, call) = B.spec(e); (i2, o2), lines = TP._per_task(name); ns = {}; exec('\n'.join(lines), ns)  # noqa: S102  (REI's own shipped files)
                self.assertEqual((ins, out), (i2, o2)); self.assertEqual(repr(call(*vs)), repr(want), name); self.assertEqual(repr(ns['_' + name](*vs)), repr(want), name)
                bad = [[[-1]]] * len(vs); self.assertEqual(value(call, *bad), value(ns['_' + name], *bad), name)
        self.assertGreater(n, 150)

    def test_a_built_in_k(self):
        e = OWN['power']; name, (ins, out, call) = B.spec(e, 3); ns = {}; exec('\n'.join(TP._per_task(name)[1]), ns)  # noqa: S102
        self.assertEqual((name, ins, out, call(5), ns['_' + name](5)), ('d_tb_power_k3', ('number',), 'number', 125, 125))
        self.assertEqual(B.parse(name), (e, 3))

    def test_large_arguments_never_hang(self):
        for e in OWN.values():
            if set(e['args']) <= {'int'}: value(TK.apply, e, [10 ** 12] * len(e['args']), lambda v: None)


class TestSolves(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import bench_mode
        from rei import solver
        bench_mode.configure(os.environ.get('REI_BACKEND') or 'python'); cls.language = staticmethod(solver.language); solver.warm_process(0.2)

    def solve(self, t, place, secs=6.0, **env):
        m = W.Meter(); rei = Rei(memory=False, mode='single-shot'); B.LAST = None
        with mock.patch.object(types1, 'SWITCH', [True]), mock.patch.dict(os.environ, {'REI_TEXTBOOK': place, 'REI_TEXTBOOK_VOLUMES': '1-4', 'REI_TEXTBOOK_PROBE': '1', **env}), self.language():
            with W.work_mode(m), rei.exam(): r = rei.solve({k: v for k, v in t.items() if k != 'hidden'}, secs)
            return r, r['program'] is not None and bool(r['ok'](t['hidden'])), m.solves[-1]['units'] / W.SCALE, B.LAST

    def test_kinds(self):
        text = (['one two', 'a bc def', 'red', 'x y z w'], ['big old cat', 'q r'])
        grid = ([[(1, 2, 3), (4, 5, 6)], [(7, 8, 9), (1, 0, 2), (3, 3, 3)], [(5, 1), (4, 2)]], [[(9, 8), (7, 6), (5, 4)]])
        for name, xs, hidden, kw in (('capitalize_words', *text, {}), ('transpose', *grid, {}), ('greatest_common_divisor', [(12, 18), (7, 21), (35, 10), (9, 4)], [(48, 36), (13, 5)], {'arity': 2}),
                                     ('is_prime', [2, 9, 13, 21, 25, 31], [49, 37, 1], {})):
            if name not in OWN: self.fail(name)
            for place in B.PLACES:
                r, right, units, last = self.solve(task(xs, OWN[name]['fn'], hidden, **kw), place); print(name, place, r['via'], r['program'], round(units, 2), last and last['names'])
                self.assertTrue(right, (name, place, r, last)); self.assertLessEqual(units, 6.05)

    def test_off(self):
        with mock.patch.object(TK, 'ON', [False]): self.assertIsNone(TK.typed({'cases': [{'input': 3, 'output': True}]}))
        self.assertIsNone(TK.typed({'cases': [{'input': [3], 'output': [4]}]})); self.assertIsNone(TK.typed({'cases': [{'input': [3], 'output': 4}]}))
        self.assertEqual(TK.typed({'cases': [{'input': [3], 'output': True}]})['types']['out'], 'Bool')


if __name__ == '__main__': unittest.main()
