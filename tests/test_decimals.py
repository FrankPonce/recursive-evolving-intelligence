"""TYPES-1 step 3 (rei/decimals.py, DECIMALS-RULE.md): the comparison, the lookup key, which tasks are taken, one function for the visible and the
hidden check, and integer tasks unchanged with the switch on and after decimal tasks in the same process. Made-up tasks only."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rei import engine  # noqa: E402,F401
from rei import decimals as DEC, lang_str as LS, native_run, seqtypes as ST, solver, types1 as T, work  # noqa: E402
from exnihilo import backward, cosmos, reasoning  # noqa: E402

INF, NAN = float('inf'), float('nan')


def task(pairs, **k): return dict({'cases': [{'input': a, 'output': b} for a, b in pairs]}, **k)


INTEGER = [task([([3, 1, 2], [1, 2, 3]), ([5, 4], [4, 5]), ([9, 7, 8, 1], [1, 7, 8, 9])]), task([(3, 9), (4, 16), (7, 49)]), task([([1, 5, 2, 9], [5, 9]), ([4, 4, 7], [7]), ([10, 0, 2], [10])])]
MEAN = task([([1, 2], 1.5), ([4, 4, 4], 4.0), ([1, 2, 4], 7 / 3), ([10, 5], 7.5)])
SOLVES = [('mean', MEAN, [([5, 6], 5.5), ([1, 1, 2], 4 / 3), ([8, 8], 8.0)]),
          ('total', task([([.1, .2], .3), ([1.5, 2.5], 4), ([1.25], 1.25), ([2, .5, 1], 3.5)]), [([.7, .1], .8), ([3.0, 1], 4)]),
          ('ratio', task([([7, 2], 3.5), ([9, 3], 3.0), ([1, 3], 1 / 3), ([10, 4], 2.5)], arity=2), [([2, 3], 2 / 3), ([8, 4], 2.0)])]


class Decimals(unittest.TestCase):
    def setUp(self): self.old = T.SWITCH[0], T.DECIMALS[0]; T.SWITCH[0] = T.DECIMALS[0] = True

    def tearDown(self): T.SWITCH[0], T.DECIMALS[0] = self.old

    def solve(self, t, secs=6.0, mode='single-shot'):
        rei = solver.Rei(mode=mode); m = work.Meter()
        with solver.language(), work.work_mode(m), rei.exam(): r = rei.solve(t, secs)
        return rei, r, m.units()

    def native(self):
        solver.Rei()                                                       # loads the default backend
        if native_run.RN is None: self.skipTest('no native build')
        self.assertTrue(hasattr(native_run.RN, 'key_text'), 'the native build is older than rei/decimals.py: build it again')
        return native_run.RN

    def test_comparison(self):
        yes = [(1, 1.0), (4.0, 4), (.1 + .2, .3), (1e-6, 0.0), (1000.0001, 1000.0), (0.0, -0.0), (1e12, 1e12), (1e12 - 1e4, 1e12)]
        no = [(1.1e-6 * 2, 0.0), (1000.0002, 1000.0), (True, 1.0), (1.0, True), (INF, INF), (NAN, NAN), (1.0, INF), (1.1e12, 1.1e12), ('1', 1.0), ([1.0], 1.0), (None, 0.0)]
        for a, b in yes: self.assertTrue(DEC.close(a, b), (a, b))
        for a, b in no: self.assertFalse(DEC.close(a, b), (a, b))
        t = ST.Tup((ST.Int, ST.Dec))
        self.assertTrue(DEC.same([3, .3], [3, .1 + .2], t)); self.assertFalse(DEC.same([3.0, .3], [3, .3], t)); self.assertFalse(DEC.same([3], [3, .3], t))
        self.assertFalse(DEC.same(1.0, 1, ST.Int)); self.assertFalse(DEC.same(True, 1, ST.Int)); self.assertFalse(DEC.same([1.0], [1.0, 2.0], ST.Seq(ST.Dec)))

    def test_key(self):
        for a, b in [(4, 4.0), (0, -0.0), (.1 + .2, .3), ([1.0, [2.0]], [1, [2]]), (1 / 3, round(1 / 3, 12)), (1234567.1 + 1e-9, 1234567.1)]: self.assertEqual(DEC.key(a), DEC.key(b))
        for a, b in [(.3, .30000001), (123456789012, 123456789013), (True, 1), ('4.0', 4)]: self.assertNotEqual(DEC.key(a), DEC.key(b))
        with self.assertRaises(ValueError): DEC.key(INF)
        with self.assertRaises(ValueError): DEC.key([NAN])
        r = random.Random(5)
        for _ in range(20000):                                             # the same key never joins two decimals the check would tell apart
            v = r.uniform(-1, 1) * 10 ** r.randint(-9, 12); w = v + r.uniform(-1, 1) * 10 ** r.randint(-13, 3)
            if abs(w) <= 1e12 and DEC.key(v) == DEC.key(w): self.assertTrue(DEC.close(v, w), (v, w))

    def test_which_tasks_are_taken(self):
        d = T.enter(MEAN); self.assertTrue(d.dec); self.assertEqual((d.types['in'], d.types['out'], d.types['decimals']), ('Seq[Int]', 'Dec', True))
        self.assertEqual(T.enter(task([((1, 2.5), (2, 1.5)), ((3, 4.0), (6, 2.0))])).types['out'], 'Seq[Dec]')
        self.assertFalse(T.enter(task([('ab', 'ba'), ('cd', 'dc')])).dec)
        for t in INTEGER: self.assertIsNone(T.enter(t))
        for a, b in [((1, 1e-7), (2, 2e-7)), ((1, INF), (2, 1.0)), ((1, NAN), (2, 1.0)), ((1, 2e12), (2, 1.5)), ((1, True), (2, 1.5))]:
            self.assertIsNone(T.enter(task([a, b])), (a, b))                # too close to tell apart, infinite, too large, mixed with true/false
        self.assertIsNotNone(T.enter(task([(1, 4), (2, 4.0), (3, .5)])))    # 4 and 4.0 are the same value, not two that are too close
        T.DECIMALS[0] = False; self.assertIsNone(T.enter(MEAN)); T.DECIMALS[0] = True; T.SWITCH[0] = False; self.assertFalse(T.enabled())

    def test_unseen_decimals_in_an_integer_task_stay_exact(self):
        _, r, _ = self.solve(INTEGER[1], 1.0); self.assertNotIn('door', r)
        self.assertTrue(r['ok']([{'input': 5, 'output': 25}])); self.assertFalse(r['ok']([{'input': 5, 'output': 25.0}]))

    def test_solves_answers_and_leaves_nothing(self):
        before = (dict(cosmos.OPS), dict(cosmos.HIGHER), backward.dump, reasoning.fits, native_run.SAME, work.MEMO_CONCEPTS, cosmos.DUMP_NATIVE)
        for name, t, unseen in SOLVES:
            for mode in ('single-shot', 'lifelong'):
                rei, r, _ = self.solve(t, mode=mode); self.assertIsNotNone(r['program'], (name, mode)); cs = [{'input': a, 'output': b} for a, b in unseen]
                self.assertTrue(r['ok'](cs), (name, mode)); self.assertTrue(all(T.right(rei, r, c) for c in cs))
                for c in cs: self.assertIs(type(T.answer(rei, r, c['input'])), float)
                for bad in (INF, NAN, 2e12, True, None, 'x', [1.5]): self.assertFalse(r['ok']([{'input': cs[0]['input'], 'output': bad}]), bad)
                rei.learn(t, r['program'])
        self.assertEqual(before, (dict(cosmos.OPS), dict(cosmos.HIGHER), backward.dump, reasoning.fits, native_run.SAME, work.MEMO_CONCEPTS, cosmos.DUMP_NATIVE))

    def test_visible_and_hidden_check_are_one_function(self):
        rei, r, _ = self.solve(SOLVES[1][1]); near, far = {'input': [1.5, 1], 'output': 2.5 + 9e-7}, {'input': [1.5, 1], 'output': 2.5 + 9e-6}
        self.assertTrue(r['ok']([near])); self.assertTrue(T.right(rei, r, near)); self.assertFalse(r['ok']([far])); self.assertFalse(T.right(rei, r, far))
        for shift, want in ((9e-7, True), (9e-6, False)):                   # the same shifts in the visible cases
            t = task([(a, b + shift) for a, b in (([.5, .25], .75), ([1.5, 2.5], 4.0), ([1.25], 1.25), ([2, .5, 1], 3.5))])
            d = T.enter(t); q = {'program': ['sum', ['input']], 'via': 'bidir', 'door': d}
            self.assertEqual(all(DEC.same(T.run(rei, q, c['input']), c['output'], d.to) for c in d.task['cases']), want)
            with solver.language(), DEC.active(d.to): self.assertEqual((solver._fits(q['program'], d.task['cases']), native_run.first_fit(cosmos.execute, [['length', ['input']], q['program']], d.task['cases'])[1] == 'fits'), (want, want))
        real, calls = DEC.same, []
        try:
            DEC.same = lambda *a: calls.append(1) or False
            self.assertFalse(r['ok']([near])); self.assertFalse(T.right(rei, r, near)); _, q, _ = self.solve(SOLVES[1][1], .3); self.assertIsNone(q['program'])
        finally: DEC.same = real
        self.assertGreater(len(calls), 3)

    def test_operators_compute_as_python(self):
        """inside a decimal task only lookups are rounded: unique and sort use the kernel's own exact text"""
        x = [.1 + .2, .3, .3]
        with solver.language(), DEC.active(ST.Dec):
            self.assertEqual(cosmos.execute(['unique', ['input']], x, {}), [.1 + .2, .3]); self.assertEqual(backward.dump(x), backward.dump([.3] * 3)); self.assertNotEqual(cosmos.dump(x), backward.dump(x))

    def test_division(self):
        from rei import to_python as TP
        env = {}; exec('\n'.join(TP._per_task('d_quot')[1]), env)  # noqa: S102
        for a, b in [(6, 3), (7, 2), (-7, 2), (1.5, .5), (6, 3.0), (1, 3), (0, 5)]:
            v = LS._quot(a, b); self.assertEqual((v, type(v)), (env['_d_quot'](a, b),) + (type(v),)); self.assertEqual(v, a / b)
        for a, b in [(1, 0), (1, 0.0), (True, 2), (1, 'x')]:
            for f in (LS._quot, env['_d_quot']):
                with self.assertRaises(ValueError): f(a, b)
        self.assertTrue(LS.uses_layer(['d_quot', ['input'], ['input']]))

    def test_native_comparison_and_key(self):
        rn, r = self.native(), random.Random(8)
        def number():  # noqa: E306
            k = r.random()
            if k < .1: return r.choice((0, 0.0, -0.0, 1, 1.0, -1.0, 1e12, -1e12, 1e12 + 1, 1.0000000000000002e12, 2.0 ** -10, 3 * 2.0 ** -11, 2.0 ** -30, 5e-10, 1.5e-9, 9.9999999995, 1e-300, INF, -INF, NAN))
            if k < .3: return r.randint(-10 ** r.randint(1, 13), 10 ** r.randint(1, 13))
            if k < .5: return r.randint(-9999, 9999) / 2 ** r.randint(0, 40)                    # many exact halves
            return round(r.uniform(-1, 1) * 10 ** r.randint(-8, 12), r.randint(0, 12))
        left = 0
        for _ in range(60000):
            v = number(); w = v
            if v == v and abs(v) < 1e13: w = r.choice((v, float(v), v + r.uniform(-3e-6, 3e-6), v * (1 + r.uniform(-3e-7, 3e-7)), v + 1e-6 + 1e-7 * abs(v), v + 1e-6, number()))
            self.assertEqual(rn.same_value(v, w, 'D'), DEC.close(v, w), (v, w)); self.assertEqual(rn.same_value(w, v, 'D'), DEC.close(w, v), (w, v))
            if v != v or abs(v) == INF: self.assertIsNone(rn.key_text(v)); continue
            got = rn.key_text([v, {'a': v}]); left += got is None
            if got is not None: self.assertEqual(got, cosmos.dump_python(DEC.rounded([v, {'a': v}])), v)
        self.assertLess(left, 9000)                                                             # exact halves are left to Python
        for t in ('Seq[Dec]', 'Tup[Int,Dec]', 'Seq[Tup[Dec,Bool]]', 'Seq[Int]', 'Tup[Dec,Seq[Dec]]'):
            t = ST.parse_type(t); nt = DEC.native_type(t)
            vs = [[], [1], [1, 2.0], [1.0, 2.0], [1, 2], [1, 2.0000001], [1, 2.1], [True, 1.0], [[1, True]], [[1.0, True]], [[1.0, 1]], [2.0, [1.0]], [2, [1]], 3, 'ab', None, [1, INF]]
            for a in vs:
                for b in vs: self.assertEqual(rn.same_value(a, b, nt), DEC.same(a, b, t), (a, b, ST.fmt_type(t)))
        with self.assertRaises(ValueError): rn.same_value(1, 1, 'X')

    def test_native_and_python_solves_are_identical(self):
        """the same program, route and work, whichever language compares, enumerates and runs"""
        self.native(); more = [task([([1.5, 2, .25], [3.0, 4, .5]), ([4, .1], [8.0, .2]), ([.3, .7, 1], [.6, 1.4, 2])]), task([(2.5, 2), (3.99, 3), (7.0, 7), (.5, 0)]),
                task([([3.5, 1.25, 2.0], [1.25, 2.0, 3.5]), ([9.5, .5], [.5, 9.5]), ([4.0, 4.5, 1.0], [1.0, 4.0, 4.5])])]
        for i, t in enumerate([t for _, t, _u in SOLVES] + more):
            rows = []
            for DEC.NATIVE[0] in (True, False):
                try: _, r, u = self.solve(t, 1.5); rows.append((cosmos.dump(r['program']), r['via'], u, r.get('exact')))
                finally: DEC.NATIVE[0] = True
            self.assertEqual(*rows, i)

    def test_integer_tasks_are_identical_also_after_decimal_tasks(self):
        def rows():
            out = []
            for mode in ('single-shot', 'lifelong'):
                for t in INTEGER: _, r, u = self.solve(t, .6, mode); out.append((mode, cosmos.dump(r['program']), r['via'], u))
            return out
        T.SWITCH[0] = T.DECIMALS[0] = False; off = rows(); T.SWITCH[0] = T.DECIMALS[0] = True; self.assertEqual(rows(), off)
        for _, t, _u in SOLVES: self.solve(t, 1.0)
        self.assertEqual(rows(), off)


if __name__ == '__main__': unittest.main()
