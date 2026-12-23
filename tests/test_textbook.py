"""TEXTBOOK-1 (experiments/TEXTBOOK-1): charging, limits, the picker, installation and removal, made-up tasks. REI_BACKEND picks the
backend of the solves (python by default)."""
import contextlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'TEXTBOOK-1'), str(ROOT / 'experiments' / 'EXT-3')]
import offer as T  # noqa: E402
from rei import work as W  # noqa: E402
from rei.solver import Rei  # noqa: E402
from exnihilo import cosmos  # noqa: E402

XS = [[4, 9, 2, 7, 5], [1, 8, 3, 3, 6, 2], [12, 5, 7], [3, 1, 4, 1, 5, 9, 2], [10, 20, 6, 8], [7, 7, 1, 0, 2, 5]]
HID = [[2, 11, 5, 3, 8, 8], [9, 4, 16, 1], [6, 0, 13, 2, 7, 1, 5]]
F = {e['name']: e for e in T.book()}


def task(g, i='made-up'): return {'id': i, 'cases': [{'input': x, 'output': g(x)} for x in XS], 'hidden': [{'input': x, 'output': g(x)} for x in HID]}


def shuffled(xs): return F['interleave_halves']['fn'](xs)[::-1]


def windows(xs): return [x + 1 for x in F['window_sums']['fn'](xs, 3)]


def arm(name, **env): return mock.patch.dict(os.environ, {'REI_TEXTBOOK': name, **env})


def setUpModule():
    """these tests compare an experiment's harness with REI without the textbook, whatever her default is"""
    from rei import defaults
    p = mock.patch.object(defaults, 'TEXTBOOK_DEFAULT', {'single-shot': '', 'lifelong': ''}); p.start(); unittest.addModuleCleanup(p.stop)


class TestOperators(unittest.TestCase):
    def test_the_book_is_frozen(self):
        self.assertEqual((len(T.book()), sum(e['param'] for e in T.book())), (100, 29))
        self.assertLessEqual(T.QUADRATIC | T.ROOTS, set(F))
        with mock.patch.object(T, '_BOOK', []), mock.patch.object(T, 'SHA256', '0'), self.assertRaises(ValueError): T.book()

    def test_charge_and_limits(self):
        def run(name, xs, k=None):
            v = []
            try: y = T.apply(F[name], xs, k, v.append)
            except ValueError: y = 'error'
            return y, sum(v)
        self.assertEqual(run('smooth', [4, 9, 2, 7]), ([6, 5, 6, 4], 2))                # 5 steps read, 4 values returned
        self.assertEqual(run('smooth', list(range(800)))[1], 101 + 100)
        self.assertEqual(run('count_inversions', [2] * 40), (0, 201 + 1))              # its double loop
        self.assertEqual(run('repeat_each', [1, 2], 10 ** 9), ('error', 1))
        self.assertEqual(run('divisor_counts', [10 ** 12]), ('error', 1))
        self.assertEqual(run('scale', [10 ** 12], 9)[0], 'error')
        self.assertEqual(run('running_products', [10 ** 6] * 3)[0], 'error')
        self.assertEqual(run('smooth', [1, True]), ('error', 1))
        self.assertEqual(run('smooth', [[1], [2]]), ('error', 1))
        self.assertEqual(run('scale', [1], 2.0), ('error', 1))
        for e in T.book():                                                              # never changes its input
            x = [3, 1, 2]; T.apply(e, x, 2 if e['param'] else None, lambda v: None); self.assertEqual(x, [3, 1, 2])

    def test_an_execution_is_charged(self):
        with arm('ALL50'), T.ctx(Rei(memory=False), task(sorted)):
            m, plain = W.Meter(), W.Meter()
            with W.work_mode(m): self.assertEqual(cosmos.execute(['d_tb_interleave_halves', ['input']], [4, 9, 2, 7], {}), [4, 2, 9, 7])
            with W.work_mode(plain): cosmos.execute(['reverse', ['input']], [4, 9, 2, 7], {})
            self.assertEqual(m.c['visits_logical'] - plain.c['visits_logical'], 2)


class TestPicker(unittest.TestCase):
    def test_finds_the_function_and_k(self):
        first = [(i, e) for i, e in enumerate(T.book())][:50]
        names = lambda picks: [(T.book()[i]['name'], k) for i, k in picks]  # noqa: E731
        for g, want in ((shuffled, ('interleave_halves', None)), (windows, ('window_sums', 3)), (F['digit_sums']['fn'], ('digit_sums', None))):
            a, v = T.pick(task(g)['cases'], first, 6)
            self.assertEqual((a, v), T.pick(task(g)['cases'], first, 6))
            self.assertIn(want, names(a)); self.assertLessEqual(len(a), 6); self.assertGreater(v, 0)
            print(f'picker: {v} visits = {v * W.RATES["visits_logical"]:.2f} s of the allowance')
        self.assertEqual(T.pick([{'input': 'ab', 'output': 'b'}], first, 6)[0], [])
        self.assertEqual(T.pick([{'input': [[1]], 'output': [1]}], first, 6)[0], [])


class TestSolves(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import bench_mode
        from rei import solver
        bench_mode.configure(os.environ.get('REI_BACKEND') or 'python')
        cls.language = staticmethod(solver.language)
        solver.warm_process(0.2)

    def solve(self, t, rei=None, secs=3.0):
        rei = rei or Rei(memory=False); rei.mode = 'single-shot'; m = W.Meter()
        with self.language(), (T.ctx(rei, t) if os.environ.get('REI_TEXTBOOK') else contextlib.nullcontext({})) as info:
            with W.work_mode(m), rei.exam(): r = rei.solve({'cases': t['cases']}, secs)
            return {'right': bool(r['program'] is not None and r['ok'](t['hidden'])), 'program': json.dumps(r['program']), 'units': m.solves[-1]['units'],
                    'info': dict(info)}

    def test_needs_the_function_and_leaves_nothing_behind(self):
        rei = Rei(memory=False); t = task(shuffled)
        off = self.solve(t, rei); self.assertFalse(off['right'])                        # this loads REI's own library
        lib, ops, mine = list(rei.library), dict(cosmos.OPS), set(vars(rei))
        with arm('PLACEBO'): self.assertFalse(self.solve(t, rei)['right'])
        with arm('PICK6'):
            a = self.solve(t, rei); self.assertTrue(a['right'], a); self.assertIn('interleave_halves', a['info']['names'])
            self.assertGreater(a['units'], a['info']['picker_visits'] * W.RATES['visits_logical'] * W.SCALE)
            self.assertTrue(self.solve(task(windows), rei)['right'])                    # a chosen k, and another task in between
            self.assertEqual(self.solve(t, rei), a)
        with tempfile.TemporaryDirectory() as d, arm('CEILING', REI_TEXTBOOK_FILE=str(Path(d) / 'marks.json')):
            (Path(d) / 'marks.json').write_text(json.dumps({'made-up': ['interleave_halves', 'window_sums']}), encoding='utf-8')
            c = self.solve(t, rei); self.assertTrue(c['right']); self.assertNotIn('names', c['info']); self.assertEqual(c['info']['offered'], 2)
            self.assertEqual(self.solve(dict(t, id='other'), rei)['info']['offered'], 0)
        self.assertEqual(self.solve(t, rei), off)
        self.assertEqual((list(rei.library), dict(cosmos.OPS), set(vars(rei))), (lib, ops, mine))

    def test_all50(self):
        with arm('ALL50'): self.assertTrue(self.solve(task(F['interleave_halves']['fn']))['right'])

    def test_an_allowance_the_picker_uses_up(self):
        with arm('PICK6'): r = self.solve(task(shuffled), secs=0.01)
        self.assertEqual((r['right'], r['program']), (False, 'null'))


class TestVerdict(unittest.TestCase):
    def test_the_rule(self):
        import verdict as V
        self.assertAlmostEqual(V.sign_p(5, 0), 1 / 32); self.assertAlmostEqual(V.sign_p(2, 1), 0.5); self.assertEqual(V.sign_p(0, 0), 1)
        def d(score, gained, lost, placebo=0, dev83=0): return V.decide('PICK6', {'PICK6': {'score': score, 'p': V.sign_p(gained, lost), 'sets': {'dev83': dev83, 'sm55': 0}}, 'PLACEBO': {'score': placebo}})
        self.assertEqual(d(6, 6, 0)[0], 'GOES FORWARD'); self.assertEqual(d(5, 5, 0)[0], 'PROMISING')          # p = 1/64 and 1/32
        self.assertEqual(d(6, 6, 0, placebo=6)[0], 'NOT ABOVE PLACEBO'); self.assertEqual(d(0, 9, 0)[0], 'NO GAIN')
        self.assertIn('not above PLACEBO', d(1, 1, 0, placebo=1)[1])
        w = d(9, 12, 0, dev83=-1); self.assertEqual(w[0], 'GOES FORWARD'); self.assertIn('WORSE on dev83 -1', w[1])

    def test_scores_and_checks(self):
        import contextlib as C
        import io
        import verdict as V
        ids = [f'S0A:{i}' for i in range(30)] + ['x1', 'x2', 'SM0-1']; prog = json.dumps(['reverse', ['d_tb_interleave_halves', ['input']]])
        def write(out, name, right, wrong=(), error=None, offered=1):
            d = Path(out) / name; d.mkdir()
            with open(d / 'rows-w0.jsonl', 'w', encoding='utf-8') as f:
                for i in (ids[:30] if name == 'CEILING' else ids):
                    r = {'id': i, 'fit': i in right or i in wrong, 'hidden_kernel': i in right, 'program': prog if i in right or i in wrong else None}
                    if name not in ('MAIN', 'BASE'): r['textbook'] = {'offered': offered, 'picker_visits': 1000}
                    if i == error: r = {'id': i, 'error': 'x'}
                    f.write(json.dumps(r) + '\n')
        def run(smoke=False, base=ids[:3], again=ids[:22], error=None):
            with tempfile.TemporaryDirectory() as out, C.redirect_stdout(io.StringIO()) as text:
                (Path(out) / 'tasks').mkdir(); (Path(out) / 'tasks' / 'all.jsonl').write_text(''.join(json.dumps({'id': i}) + '\n' for i in ids), encoding='utf-8')
                write(out, 'MAIN', ids[:3]); write(out, 'BASE', base); write(out, 'ALL50', ids[:2], wrong=['x1'])
                write(out, 'PICK6', ids[:22], wrong=['x2'], error=error); write(out, 'PICK6_again', again, wrong=['x2'], error=error); write(out, 'PLACEBO', ids[:3]); write(out, 'CEILING', ids[:25])
                rc = V.final(out, smoke); return rc, json.loads((Path(out) / 'verdict.json').read_text(encoding='utf-8')), text.getvalue()
        rc, v, text = run(); self.assertEqual(rc, 0, text)
        self.assertEqual((v['arms']['PICK6']['score'], v['arms']['PICK6']['sets']['dev83'], v['arms']['PICK6']['uses_function']), (17, -2, 19))
        self.assertEqual((v['arms']['ALL50']['score'], v['arms']['ALL50']['lost'], v['forward']), (-3, 1, ['PICK6'])); self.assertEqual(v['arms']['CEILING']['score'], 22); self.assertIn('WORSE on dev83 -2', text); self.assertNotIn('interleave', text)
        self.assertEqual(run(smoke=True)[1]['forward'], [])
        for bad in ({'base': ids[:2]}, {'again': ids[:21]}, {'error': 'x1'}): rc, v, _ = run(**bad); self.assertEqual((rc, v['forward']), (1, []))


if __name__ == '__main__':
    unittest.main()
