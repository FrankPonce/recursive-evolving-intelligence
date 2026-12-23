"""BUILDERS-AT-STEPS (experiments/BUILDERS-AT-STEPS): made-up material only."""
import contextlib
import importlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'experiments' / 'BUILDERS-AT-STEPS'
sys.path.insert(0, str(HERE))
P, O, C, M, R = (importlib.import_module(n) for n in ('steps', 'order', 'ceiling', 'made_up', 'prepare'))


class Goals(unittest.TestCase):
    def test_every_inverse_goal_rebuilds_the_answer(self):
        for Y in ([[1, 2, 3], [4, 5]], [[7], [8]], [[1, 2], [3, 4]], [[], [1]]):
            gs = P.inverse_goals(Y); self.assertEqual(gs[0].kind, 'answer'); self.assertEqual(sum(g.kind == 'answer' for g in gs), 1 if all(y == y[::-1] for y in Y) else 2)
            for g in gs: self.assertEqual([g.build([l[j] for l in g.leaves]) for j in range(len(Y))], Y, g.text)

    def test_every_rest_goal_rebuilds_the_answer(self):
        Y = [[2, 6, 12], [4, 10]]; lists = [([[2], [4]], ['a']), ([[12], [10]], ['b']), ([[1, 2, 3], [2, 5]], ['c']), ([[9], [9]], ['d'])]; kinds = set()
        for g, q in P.rest_goals(lists, Y):
            a = next(v for v, p in lists if p == q); kinds.add(g.text)
            self.assertEqual([g.build([g.leaves[0][j], a[j]]) for j in range(2)], Y, g.text)
        self.assertEqual(kinds, {'prefix', 'suffix', 'sum', 'minus known', 'known minus', 'product'})

    def test_free_check(self):
        u = [[5, 1, 8], [2, 9]]
        for v, want in (([[1, 1, 1], [0, 0]], 'same'), ([[0, 0], [0]], 'shorter'), ([[5, 8], [2, 9]], 'kept'), ([[5, 8, 1, 1], [2]], None), ([3, 4], 'number'), ([[8, 5], [2, 9]], None)):
            self.assertEqual(O.relation(u, v), want)
        self.assertIsNone(O.relation([[5, 5, 1, 2]], [[5]]))                 # the same item both kept and dropped

    def test_gate_2_with_lost_tasks(self):
        for net, lost, want in ((20, 0, 'passed'), (19, 0, 'FAILED'), (21, 1, 'NOT'), (22, 1, 'passed'), (19, 1, 'NOT'), (18, 1, 'FAILED')):
            r = {'at 5.0 s': {'net': net}, 'errors': {'ValueError': lost}, 'default finds a program': 0, 'not reached': 0, 'broken': 0}
            self.assertIn('gate 2 ' + want, O.verdict(r))

    def test_recorded_values(self):
        fn, log = C.reference(['def h(v):\n    return [x + 1 for x in v]'], 'def solve(xs):\n    t = 0\n    for x in xs:\n        t = t + x\n    return h(h(xs[1:])) + [t]')
        cases = [{'input': x, 'output': fn(x)} for x in ([1, 2, 3], [4, 5, 6, 7, 8, 9])]; notes, good = C.recorded(fn, log, cases)
        self.assertTrue(good); self.assertIn('[[3,4],[6,7,8,9,10]]', notes); self.assertIn('[6,39]', notes); self.assertIn('[[4,5],[7,8,9,10,11]]', notes)


class Planted(unittest.TestCase):
    def test_both_measurements_and_no_secret(self):
        """K0 and K2 have a path, K1 and K3 have none; nothing but totals comes out."""
        with tempfile.TemporaryDirectory() as d:
            M.main(d); d = Path(d); out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                self.assertEqual(C.main([str(d / 'c.json'), '--tasks', str(d / 'ids.jsonl'), '--families', str(d / 'families'), '--made-up']), 0)
                O._R.clear()
                try: rows = [O.one(json.loads(l)) for l in (d / 'blind.jsonl').read_text().splitlines()]
                finally:
                    if 'lang' in O._R: O._R['lang'].__exit__(None, None, None); O._R.clear()
                res = O.total(rows, 0); print(json.dumps(res))
                with self.assertRaises(SystemExit): O.main([str(d / 'x.json'), '--tasks', str(d / 'ids.jsonl')])
                with self.assertRaises(SystemExit): O.main([str(d / 'x.json'), '--tasks', str(d / 'blind.jsonl')])
            c = json.loads((d / 'c.json').read_text()); text = out.getvalue() + json.dumps(c)
        self.assertEqual((c['tasks'], c['covered at 0.3 s'], c['error other'], c['reached']), (4, 2, 1, 3))
        self.assertEqual(res['errors'], {}); self.assertEqual(res['at 5.0 s'], {'right': 2, 'wrong': 0, 'net': 2}); self.assertEqual(res['broken'], 0)
        for w in M.SECRETS: self.assertNotIn(w, text)

    def test_prepare(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); (d / 'io').mkdir(); (d / 'rows').mkdir(); T = M.tasks(); old = R.COUNTS
            (d / 'io' / 'S0A-io.json').write_text(json.dumps({'tasks': [{'id': k, 'level': 1, 'uses': ['zebrafish_step'], **t} for k, t in T.items()]}))
            (d / 'rows' / 'rows-w0.jsonl').write_text(''.join(json.dumps({'id': 'S0A:' + k, 'fit': k in ('K0', 'K1'), 'hidden_kernel': k == 'K0'}) + '\n' for k in T) + '{"id": "other/1", broken\n')
            with contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit): R.main(d / 'io', d / 'rows', d / 'out')
                R.COUNTS = (4, 1, 1, 2)
                try: R.main(d / 'io', d / 'rows', d / 'out')
                finally: R.COUNTS = old
            with self.assertRaises(SystemExit): R.main(d / 'io', d / 'rows', HERE / 'x')
            b = [json.loads(l) for l in (d / 'out' / 'failed_blind.jsonl').read_text().splitlines()]
            self.assertEqual([set(t) for t in b], [{'cases', 'hidden'}] * 2)


if __name__ == '__main__':
    unittest.main()
