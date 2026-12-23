"""TYPES-1 (rei/types1.py): which tasks the front door takes, conversion there and back, the rule for unseen values, solves in both modes, nothing
left behind, and identical results on integer-list tasks with the switch on and off. Made-up tasks only."""
import json
import os
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))

from rei import engine  # noqa: E402,F401
from rei import lang_str as LS, seqtypes as ST, solver, types1 as T, work  # noqa: E402
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402


def task(pairs, **k): return dict({'cases': [{'input': a, 'output': b} for a, b in pairs]}, **k)


INTEGER = [task([([3, 1, 2], [1, 2, 3]), ([5, 4], [4, 5]), ([9, 7, 8, 1], [1, 7, 8, 9])]), task([([3, 1, 2], 6), ([5, 4], 9), ([1], 1)]),
           task([([1, 2, 3, 4], [2, 4]), ([6, 7, 9], [6]), ([5, 8, 10], [8, 10])]), task([([3, 1], True), ([5, 9], False), ([4, 2, 1], True)]),
           task([(3, 9), (4, 16), (7, 49)]), task([([1, 5, 2, 9], [5, 9]), ([4, 4, 7], [7]), ([10, 0, 2], [10])])]


class Base(unittest.TestCase):
    def setUp(self): self.old = T.SWITCH[0], T.DECIMALS[0], solver._portfolio.PORTFOLIO; T.SWITCH[0], T.DECIMALS[0] = True, False; solver._portfolio.PORTFOLIO = '0'
    def tearDown(self): T.SWITCH[0], T.DECIMALS[0], solver._portfolio.PORTFOLIO = self.old


class Door(Base):
    def types(self, *pairs, **k):
        d = T.enter(task(pairs, **k)); return d and (d.types['in'], d.types['out'])

    def test_integer_tasks_and_unsupported_kinds_are_left_alone(self):
        for t in INTEGER: self.assertIsNone(T.enter(t))
        for x, y in ((1.5, 2), ([1, 2.5], 1), ({'a': 1}, 1), (None, 1), ([1, None], 1), ([1, 'a', [2]], None), ({1, 2}, 1), ([[1, 2], 3], 1), ([[1], [2, 3]], 2), ((1, 2.5), 1),
                     (['a', 1.5], 1)):
            self.assertIsNone(T.enter(task([(x, y), (x, y)])), x)
        enc = ST.declare([{'input': 'ab', 'output': 'b'}], ST.Str, ST.Str); self.assertIsNone(T.enter(enc))      # already encoded, as before TYPES-1
        self.assertIsNone(T.enter(dict(INTEGER[0], packing={'scheme': 'args-v1', 'arity': 2, 'kinds': ['int', 'int']})))
        T.SWITCH[0] = False; self.assertIsNone(T.enter(task([('ab', 'b')])))

    def test_kinds(self):
        self.assertEqual(self.types((True, False), (False, True)), ('Bool', 'Bool'))
        self.assertEqual(self.types((True, 2), (4, 8)), ('Int', 'Int'))
        self.assertEqual(self.types(([True, False], 1), ([], 0)), ('Seq[Flag]', 'Int'))
        self.assertEqual(self.types(([1, True], [1, 1]), ([2], [2])), ('Seq[Int]', 'Seq[Int]'))
        self.assertEqual(self.types(((1, 2), (2, 1)), ((3, 4), (4, 3))), ('Seq[Int]', 'Seq[Int]'))
        self.assertEqual(self.types((('ab', 3), 3), (('c', 4), 4)), ('Pack[Str,Int]', 'Int'))
        self.assertEqual(self.types(([('ab', 3), ('c', 4)], ['ab', 'c']), ([], [])), ('Seq[Tup[Str,Int]]', 'Seq[Str]'))
        self.assertEqual(self.types(([1, 2], 3), ([4, 5], 9), arity=2), ('Pack[Int,Int]', 'Int'))
        self.assertEqual(self.types(([[1, 2], True], [2]), ([[4], False], []), arity=2), ('Pack[Seq[Int],Bool]', 'Seq[Int]'))
        raw = {'scheme': ST.SCHEME, 'in': 'Seq[Seq[Int]]', 'out': 'Int', 'raw': True}
        self.assertEqual(self.types(([[1], [2, 3]], 2), types=raw), ('Seq[Seq[Int]]', 'Int'))
        with self.assertRaises(ValueError): T.enter(task([([1, 2, 3], 3)], arity=2))
        self.assertIsNone(T.enter(task([([1], (1,)), ([2], [2])])))                           # an output that is now a tuple, now a list
        self.assertIsNone(T.enter(task([('x', ((1, 2), [3]))])))

    def test_there_and_back(self):
        for y in (True, 5, 'ab', '', (1, 2), [1, 2], [True, False], (True, False), ['a', ''], ('a', 1), ('a', (1, 2)), [(1, 2), (3, 4)], [('a', True), ('b', False)]):
            d = T.enter(task([('x', y), ('zz', y)])); self.assertIsNotNone(d, y)
            enc = d.cases([{'input': 'q', 'output': y}])[0]['output']
            self.assertEqual(repr(d.value(enc)), repr(y)); json.dumps(enc)

    def test_unseen_values(self):
        d = T.enter(task([((1, 2), (2, 1)), ((3, 4), (4, 3))])); fits = lambda x, y: bool(d.cases([{'input': x, 'output': y}]))  # noqa: E731
        self.assertTrue(fits((True, 2), (2, True))); self.assertTrue(fits([1, 2], (2, 1)))
        for x, y in (((1, 2), [2, 1]), ((1, 'a'), ('a', 1)), ((1, 2.5), (2.5, 1)), (3, (1,)), ((1, 2), 3)):
            with self.assertRaises(ValueError): fits(x, y)
        d = T.enter(task([(True, False), (False, True)])); self.assertEqual(d.cases([{'input': 1, 'output': 0}]), [{'input': True, 'output': False}])
        with self.assertRaises(ValueError): d.cases([{'input': 2, 'output': False}])

    def test_the_hidden_cases_do_not_travel_with_the_task(self):
        self.assertNotIn('hidden', T.enter(task([('ab', 'b')], hidden=[1])).task)


SOLVES = [('second argument', task([([[5, 1, 9], 4], [9, 5, 13]), ([[0, 2], 7], [7, 9]), ([[3, 3, 1, 8], 1], [4, 4, 2, 9])], arity=2), ([[10, 20], 5], [15, 25])),
          ('filter', task([([[5, 1, 9], 4], [5, 9]), ([[10, 2, 7], 7], [10]), ([[3, 6, 1, 8], 2], [3, 6, 8])], arity=2), ([[1, 5, 3], 3], [5])),
          ('choice', task([([True, 3, 8], 3), ([False, 4, 9], 9), ([True, 7, 1], 7), ([False, 2, 6], 6)], arity=3), ([False, 5, 1], 1)),
          ('flags out', task([([5, -1, 9], [True, False, True]), ([0, 2], [False, True]), ([-3, 3, 1], [False, True, True])]), ([7, -7], [True, False])),
          ('flags in', task([([True, False, True], 2), ([False], 0), ([True, True, True, False], 3)]), ([False, True], 1)),
          ('tuple', task([((1, 2, 3), (3, 2, 1)), ((5, 9), (9, 5)), ((4, 4, 7, 0), (0, 7, 4, 4))]), ((8, 1), (1, 8))),
          ('text', task([('abc', 'cba'), ('xy', 'yx'), ('hello', 'olleh')]), ('pq', 'qp'))]


class Solve(Base):
    def test_solves_answers_and_leaves_nothing(self):
        from rei import deduce
        before = set(cosmos.OPS), set(cosmos.HIGHER), solver.LANG_STR
        for mode in ('single-shot', 'lifelong'):
            for name, t, (x, y) in SOLVES:
                rei = solver.Rei(mode=mode); keep = repr(t)
                with solver.language(), work.work_mode(work.Meter()), rei.exam():
                    r = rei.solve(t, 2.0)
                    self.assertIsNotNone(r['program'], (mode, name))
                    self.assertTrue(r['ok']([{'input': x, 'output': y}]), (mode, name, r['program']))
                    self.assertFalse(r['ok']([{'input': x, 'output': 'no'}])); self.assertFalse(r['ok']([{'input': None, 'output': y}]))
                    self.assertEqual(repr(T.answer(rei, r, x)), repr(y), (mode, name))
                self.assertEqual(repr(t), keep); self.assertIsNone(deduce.ARGS); self.assertFalse(rei._types_inside)
                self.assertEqual((set(cosmos.OPS), set(cosmos.HIGHER), solver.LANG_STR), before)

    @unittest.skipUnless(hasattr(os, 'fork') and (os.cpu_count() or 1) > 1, 'needs fork and two cores')
    def test_parallel_workers(self):
        """a wall-clock solve split over forked workers: each inherits the task's operators"""
        solver._portfolio.PORTFOLIO = 'fork'
        for name, t, (x, y) in SOLVES:
            rei = solver.Rei(mode='single-shot')
            with solver.language(): r = rei.solve(t, 6.0)
            self.assertEqual(solver._portfolio.LAST.get('executor'), 'fork'); self.assertIsNotNone(r['program'], name)
            self.assertTrue(r['ok']([{'input': x, 'output': y}]), name); self.assertEqual(repr(T.answer(rei, r, x)), repr(y), name)

    def test_integer_tasks_are_identical(self):
        out = {}
        for on in (False, True):
            T.SWITCH[0] = on
            for mode in ('single-shot', 'lifelong'):
                for i, t in enumerate(INTEGER):
                    rei = solver.Rei(mode=mode); m = work.Meter()
                    with solver.language(), work.work_mode(m), rei.exam(): r = rei.solve(t, 0.6)
                    self.assertNotIn('door', r); out[on, mode, i] = dump(r['program']), r['via'], m.units()
        for (on, *k), v in out.items():
            if on: self.assertEqual(v, out[(False, *k)], k)

    def test_learning(self):
        rei = solver.Rei(mode='lifelong'); _, t, _ = SOLVES[5]
        with solver.language():
            rei.learn(t, ['reverse', ['input']]); n = len(rei.solutions)
            self.assertEqual(n, 1)                                                       # a program with ordinary operators is kept
            for p in (['d_b2n', ['input']], ['d_a0l', ['input']], ['d_split', ['input'], ['input']], None): rei.learn(t, p)
            self.assertEqual(len(rei.solutions), n)
            rei.learn(INTEGER[0], ['d_nsort', ['input']]); self.assertEqual(len(rei.solutions), n + 1)
            rei.consolidate()
            r = rei.solve(INTEGER[0], 0.5); self.assertIsNotNone(r['program'])

    def test_first_step_equals_compiled_python(self):
        """every form of the first step: the kernel's value and the compiled program's agree on random inputs"""
        from rei import to_python as TP
        rng = random.Random(1)
        for f in (lambda x, k: [v + k for v in x], lambda x, k: [v - k for v in x], lambda x, k: [k - v for v in x], lambda x, k: [v * k for v in x], lambda x, k: [max(v, k) for v in x],
                  lambda x, k: [v % k for v in x], lambda x, k: [v // k for v in x], lambda x, k: [v for v in x if v > k], lambda x, k: [v for v in x if v % k == 0],
                  lambda x, k: [v for v in x if v != k], lambda x, k: [v >= k for v in x][::-1], lambda x, k: [v % k == 0 for v in x]):
            make = lambda: [[rng.randint(-9, 12) for _ in range(rng.randint(3, 7))], rng.randint(1, 6)]  # noqa: E731
            xs = [make() for _ in range(12)]; d = T.enter(task([(x, f(*x)) for x in xs], arity=2))
            with solver.language(), LS.task_context(d.task), solver.ab_ctx():
                p = T.first_step(d.task, d.ti, d.to, float('inf')); self.assertIsNotNone(p)
                g = TP.load(TP.compile_program(p, 'own', literals=True))
                for x in [make() for _ in range(20)] + [[[], 3]]:
                    want = T.encode(f(*x), d.to); self.assertEqual(cosmos.execute(p, T.encode(x, d.ti), {}), want); self.assertEqual(g(T.encode(x, d.ti)), want)


class Switch(unittest.TestCase):
    def test_environment(self):
        code = 'from rei import engine, solver, types1; print(types1.enabled())'
        for env, want in (({}, 'True'), ({'REI_TYPES': '1'}, 'True'), ({'REI_TYPES': '1', 'REI_LEGACY_DEFAULTS': '1'}, 'False'), ({'REI_TYPES': '0'}, 'False')):
            base = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}
            p = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env={**base, **env}, capture_output=True, text=True); self.assertEqual(p.stdout.split()[-1:], [want], p.stderr[-400:])


if __name__ == '__main__':
    unittest.main()
