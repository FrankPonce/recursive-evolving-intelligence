"""CURRICULUM-2: the two operators, the private vocabulary, the learner on invented lessons (no syllabus title), use of the
stored procedures, and compilation."""
import importlib.util
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei import engine  # noqa: E402,F401
from rei import patterns, seqtypes as ST, solver, taught, to_python as TP  # noqa: E402
from exnihilo import cosmos  # noqa: E402


def load(name):
    """This experiment's file by path, under a name of its own: other experiments also have a run.py, and test modules share a process."""
    spec = importlib.util.spec_from_file_location(f'curriculum2_{name}', ROOT / 'experiments' / 'CURRICULUM-2' / f'{name}.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


C, run = load('check_lessons'), load('run')
X = ['input']
A0, A1, A2 = ['d_a0n', X], ['d_a1n', X], ['d_a2n', X]
FOLDER = ROOT / 'tests' / 'data' / 'curriculum2'


def draw(t, rng):
    return rng.randint(0, 12) if t == ('Int',) else [rng.randint(-9, 9) for _ in range(rng.randint(0, 10))]


class Operators(unittest.TestCase):
    ADD = ['e_each', ['d_single', ['add', A0, A1]], ['d_a1n', X], ['d_a0l', X]]
    KEEP = ['e_each', ['d_ifl', ['d_gt', A1, A0], ['d_single', A1], ['d_tail', ['d_single', A0]]], ['d_a1n', X], ['d_a0l', X]]
    # powers of two up to the limit: state [p, 0], go while p < ctx
    LOOP = ['e_loop', ['pair', ['d_gt', A1, ['d_a0n', ['d_a0l', X]]], ['pair', ['d_mul', ['d_k2', X], ['d_a0n', ['d_a0l', X]]], ['d_k0', X]]],
            ['pair', ['length', ['d_a0l', X]], ['pair', ['d_k1', X], ['d_k0', X]]], ['d_a1n', X]]

    def test_semantics_and_types(self):
        x = [[4, -1, 9], 3]; t = ST.parse_type('Pack[Seq[Int],Int]')
        self.assertEqual(taught.run(self.ADD, x), [7, 2, 12])
        self.assertEqual(taught.run(self.KEEP, x), [4, 9])
        self.assertEqual(taught.run(self.LOOP, x), [4, 0])
        self.assertEqual(taught.run(self.LOOP, [[1], 100]), [2, 0])
        self.assertEqual(ST.fmt_type(ST.infer(self.ADD, t)), 'Seq[Int]')
        self.assertEqual(ST.fmt_type(ST.infer(self.KEEP, t)), 'Seq[Int]')
        self.assertEqual(ST.fmt_type(ST.infer(self.LOOP, t)), 'Tup[Int,Int]')

    def test_bounds(self):
        forever = ['e_loop', ['pair', ['equal', X, X], ['d_a0l', X]], ['pair', ['d_a1n', X], ['d_a0l', X]], X]
        with self.assertRaises(ValueError): taught.run(forever, [[1], 10 ** 9])         # fuel, not time
        with self.assertRaises(ValueError): taught.run(['e_loop', X, ['pair', ['d_a0l', X], ['d_a0l', X]], X], [[1], 2])

    def test_private(self):
        before = (dict(cosmos.OPS), dict(cosmos.HIGHER))
        taught.run(self.ADD, [[1], 2])
        try: taught.run(['d_nth', X, X], [1])
        except ValueError: pass
        self.assertEqual((cosmos.OPS, cosmos.HIGHER), before)
        for n in ('e_each', 'e_loop'):
            self.assertNotIn(n, cosmos.HIGHER)


class Learner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rei = solver.Rei(mode='single-shot', memory=False); cls.plain = solver.Rei(mode='single-shot', memory=False)
        cls.known, cls.lessons, cls.records = {}, {}, {}
        with solver.language():
            for i, d in C.load(FOLDER).items():
                cls.lessons[i] = C.Lesson(d, cls.lessons)
                cls.records[i] = patterns.learn(cls.rei, C.student_view(d), cls.known, 0.0)

    def test_every_invented_lesson_is_constructed_from_its_steps(self):
        rng = random.Random(3)
        for i, L in self.lessons.items():
            with self.subTest(i):
                self.assertEqual(self.records[i]['route'], 'steps', self.records[i]['provenance'])
                f = taught.tables()[0][self.known[i]][2]
                g = TP.load(TP.compile_program([self.known[i], X], 'own', taught=self.rei.learned_procedures))
                h = TP.load(TP.compile_program([self.known[i], X], 'reibest', taught=self.rei.learned_procedures))
                for _ in range(40):
                    a = [draw(t, rng) for t in L.argtypes]
                    if i == 'evens-then-odds': a = [sorted(map(abs, v), reverse=True) for v in a]      # its stated inputs
                    x = a if L.multi else a[0]; want = C.plain(L.ref(*a))
                    self.assertEqual(f(x), want); self.assertEqual(g(x), want); self.assertEqual(h(x), want)

    def test_provenance(self):
        p = self.records['halving-steps']['provenance']
        self.assertIn('update turns', p['constructed']['halvings']); self.assertIsNone(p['failed'])
        self.assertEqual(patterns.calls_of(self.rei, self.known['walk-top']), {self.known['clamped-walk']})

    def test_a_missing_requirement_fails_and_is_named(self):
        d = json.loads((FOLDER / 'walk-top.json').read_text(encoding='utf-8'))
        with solver.language():
            r = patterns.acquire(self.rei, C.student_view(d), {})
        self.assertIsNone(r['program']); self.assertEqual(r['provenance']['failed']['part'], 'required lesson clamped-walk')

    def test_views_never_carry_rules_and_calls_need_not_be_told(self):
        views = run.lesson_views(FOLDER)
        text = json.dumps(views)
        for word in ('python', '"start_', 'while', 'at_most"', 'title', 'notes', 'calls'):
            self.assertNotIn(word, text.replace('"at_most": ', ''), word)
        self.assertEqual(set(run.examples_view(views['walk-top'])), {'id', 'types', 'args', 'requires', 'cases'})
        with solver.language():
            r = patterns.acquire(self.rei, views['walk-top'], self.known)
        self.assertIsNone(r['provenance']['failed']); self.assertIsNotNone(r['program'])

    def solve(self, rei, f, inputs, tin, tout, seconds=10.0):
        from rei.work import Meter, work_mode
        cases = [{'input': x, 'output': f(x)} for x in inputs]; m = Meter()
        with solver.language(), taught.installed(), work_mode(m), rei.exam():
            r = rei.solve({'cases': cases, 'types': {'scheme': ST.SCHEME, 'in': tin, 'out': tout}}, seconds)
            return r, m.units()

    def test_composition_uses_stored_procedures(self):
        walk = lambda xs: self.lessons['clamped-walk'].ref(xs)  # noqa: E731
        turns = lambda n, b: self.lessons['halving-steps'].ref(n, b)  # noqa: E731
        inputs = [[[3, -5, 2, 6, -1], 2], [[1, 1, -1, 4], 3], [[9, 9], 1], [[-3, 8, 2], -2]]
        r, _ = self.solve(self.rei, lambda x: turns(max(walk(x[0])), x[1]), inputs, 'Pack[Seq[Int],Int]', 'Int')
        self.assertEqual(r['via'], 'taught'); self.assertTrue(r['ok']([{'input': [[5, 5, 5], 4], 'output': 16}]))
        src = TP.compile_result(self.rei, r)
        self.assertEqual(TP.load(src)([[5, 5, 5], 4]), 16)

    def test_a_rei_without_procedures_is_unchanged(self):
        """Same program, route and charged work with and without the taught profile installed, and the same operators."""
        from rei.work import Meter, work_mode
        xs = [[3, 1, 2], [5, 4], [9, 7, 8]]; t = {'cases': [{'input': x, 'output': sum(sorted(x)[:2])} for x in xs]}; got = []
        for on in (False, True, False):
            m = Meter()
            with solver.language(), work_mode(m), self.plain.exam():
                names = set(cosmos.OPS), set(cosmos.HIGHER)
                if on:
                    with taught.installed():
                        self.assertEqual((set(cosmos.OPS), set(cosmos.HIGHER)), names); r = self.plain.solve(t, 0.5)
                else: r = self.plain.solve(t, 0.5)
            got.append((r['program'], r['via'], m.units()))
        self.assertEqual(got[0], got[1]); self.assertEqual(got[0], got[2])


    def test_a_solve_does_not_depend_on_earlier_solves_or_arms(self):
        """One process serves every arm: program, route and charged work are the same in any order, taught or not."""
        fs = {'walk': lambda x: self.lessons['clamped-walk'].ref(x), 'rev': lambda x: x[::-1], 'low': lambda x: sum(sorted(x)[:2]), 'none': lambda x: [(sum(x) * 7 + 3 * i) % 97 for i in range(3)]}
        xs = [[3, -5, 2, 6, -1], [1, 1, -1, 4], [9, 9], [-3, 8, 2]]; outs = {'walk': 'Seq[Int]', 'rev': 'Seq[Int]', 'low': 'Int', 'none': 'Seq[Int]'}

        def rows(order):
            got = {}
            for name, arm in order:
                r, units = self.solve(self.rei if arm else self.plain, fs[name], xs, 'Seq[Int]', outs[name], 0.5)
                got[name, arm] = (json.dumps(r['program']), r['via'], units)
            return got
        order = [(n, arm) for n in fs for arm in (True, False)]
        one = rows(order)
        self.assertIn(self.known['clamped-walk'], one['walk', True][0])
        self.assertEqual(rows(order[::-1]), one)


if __name__ == '__main__':
    unittest.main()
