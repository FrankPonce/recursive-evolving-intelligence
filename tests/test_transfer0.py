"""TRANSFER-0 (rei/transfer0.py): capability inference, its soundness on character sequences, cross-type reuse."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
X = ['input']



_PINNED = []


def setUpModule():          # these tests exercise one mechanism on a bare REI: the earlier lifelong path (REI_LIFELONG=ll)
    from rei import defaults
    _PINNED.append(defaults.LIFELONG_ONE); defaults.LIFELONG_ONE = False


def tearDownModule():
    from rei import defaults
    defaults.LIFELONG_ONE = _PINNED.pop()

class InferTest(unittest.TestCase):
    def test_needs(self):
        from rei import transfer0 as T
        self.assertEqual(T.infer(['reverse', X])[1], set())
        self.assertEqual(T.infer(['unique', ['d_tail', X]])[1], {'eq'})
        self.assertEqual(T.infer(['h_map', ['add', X, ['d_k1', X]], X])[1], {'num'})
        self.assertEqual(T.infer(['d_take', X, ['subtract', ['length', X], ['d_k1', X]]])[1], set())   # structural
        self.assertEqual(T.infer(['e_mapi', ['d_head', X], X])[1], set())                                 # indices
        self.assertEqual(T.infer(['d_nsort', X])[1], {'num'})
        self.assertEqual(T.infer(['flatten', X])[1], {'atom'})
        self.assertIn('unknown', T.infer(['mystery_op', X])[1])
        self.assertEqual(T.generalized(['unique', X], [[1, 1, 2]])['type'], 'Seq[T] -> Seq[T] where T: eq')

    def test_soundness_on_text(self):
        """Every procedure judged text-compatible runs on character lists wherever it runs on same-shape integer lists."""
        from rei import transfer0 as T
        from rei.solver import Rei, language, ab_ctx
        from exnihilo import cosmos
        rei = Rei()
        progs = [p for p, _, _ in T.procedures(rei)]
        progs += [['unique', ['reverse', X]], ['d_every2', ['d_tail', X]], ['concat', X, ['reverse', X]],
                  ['h_filter', ['equal', X, ['d_head', X]], X], ['adjacent', ['unique', X]], ['d_cons', ['d_last', X], X]]
        rng = random.Random(7); checked = bad = 0
        with language(), ab_ctx():
            for p in progs:
                r = T.generalized(p, [[1, 2]])
                if not T.compatible(r, {'eq', 'atom'}, 'text'):
                    continue
                for _ in range(20):
                    xs = [rng.randint(0, 5) for _ in range(rng.randint(0, 7))]
                    cs = [chr(97 + v) for v in xs]
                    try:
                        cosmos.execute(p, xs, {})
                    except Exception:
                        continue
                    checked += 1
                    try:
                        cosmos.execute(p, cs, {})
                    except Exception:
                        bad += 1
        self.assertGreater(checked, 100)
        self.assertEqual(bad, 0)


class StageTest(unittest.TestCase):
    def test_cross_type_exact_reuse(self):
        from rei import transfer0 as T
        from rei.solver import Rei, language
        rei = Rei()
        p = ['unique', ['reverse', X]]
        rei.pool.append({'cases': [{'input': [3, 1, 3, 2], 'output': [2, 3, 1]}, {'input': [5, 5], 'output': [5]}],
                         'program': p, 'via': 'deduce', 'source': 'unit'})
        task = {'cases': [{'input': list('abca'), 'output': list('acb')}, {'input': list('zz'), 'output': ['z']}]}
        with language(), T.installed(S=True):
            rei._load_memory()
            r = rei.solve(task, 2.0)
        self.assertEqual(r['via'], 'transfer0')
        self.assertEqual(r['program'], p)                        # the concrete original, unchanged
        self.assertTrue(T.LAST['cross_type'])
        self.assertTrue(r['ok']([{'input': list('xyx'), 'output': list('xy')}]))

    def test_switch_off_patches_nothing(self):
        from rei import transfer0, solver
        before = solver.Rei._solve
        with transfer0.installed():
            self.assertIs(solver.Rei._solve, before)


class HoleTest(unittest.TestCase):
    def _rei_with(self, prog, cases):
        from rei.solver import Rei
        rei = Rei()
        rei.pool.append({'cases': cases, 'program': prog, 'via': 'deduce', 'source': 'unit'})
        return rei

    def test_punch_kinds(self):
        from rei import hole1
        kinds = [[k for k, _ in v] for v in hole1.punch(['h_map', ['add', X, ['d_k3', X]], ['reverse', X]])]
        self.assertIn(['fn'], kinds); self.assertIn(['binop'], kinds); self.assertIn(['int'], kinds)
        self.assertIn(['pred'], [[k for k, _ in v] for v in hole1.punch(['h_filter', ['d_gt', X, ['d_k5', X]], X])])

    def test_partial_reuse_fn_and_pred(self):
        from rei import transfer0 as T
        from rei.solver import language
        xs = [[3, 1, 2, 9], [5, 4, 9, 1, 0], [7, 7, 0, 2]]
        src = ['h_map', ['add', X, ['d_k3', X]], ['reverse', X]]          # learned: reverse then +3
        rei = self._rei_with(src, [{'input': x, 'output': [v + 3 for v in x[::-1]]} for x in xs])
        task = {'cases': [{'input': x, 'output': [7 * v - 2 for v in x[::-1]]} for x in xs]}   # new: reverse then 7x-2
        with language(), T.installed(S=True, partial=True):
            rei._load_memory()
            r = rei.solve(task, 3.0)
        self.assertEqual(r['via'], 'transfer0'); self.assertEqual(T.LAST['how'], 'partial')
        self.assertTrue(r['ok']([{'input': [10, 20], 'output': [138, 68]}]))
        fsrc = ['h_filter', ['d_gt', X, ['d_k5', X]], X]
        rei = self._rei_with(fsrc, [{'input': x, 'output': [v for v in x if v > 5]} for x in xs])
        task = {'cases': [{'input': x, 'output': [v for v in x if v % 3 == 1]} for x in xs]}
        with language(), T.installed(S=True, partial=True):
            rei._load_memory()
            r = rei.solve(task, 3.0)
        self.assertEqual(T.LAST['holes'], ['pred'])

    def test_plugin_contract(self):
        from rei import transfer0 as T, solver
        before = solver.Rei._solve
        pl = T.plugin(partial=True)
        with pl:
            self.assertIsNot(solver.Rei._solve, before)
        self.assertIs(solver.Rei._solve, before)
        self.assertIn('partial_by_kind', pl.stats())


if __name__ == '__main__':
    unittest.main()
