"""CONST-1 / COMPOSE-1 prototypes (rei/const1.py, rei/compose1.py): solvers, scoping, switch-off inertness, stages."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def T(f, xs):
    return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


XS = [[3, 1, 2, 9], [5, 4, 9, 1, 0], [7, 7, 0, 2], [2, 8, 6]]


class SolverTest(unittest.TestCase):
    def test_constraint_solvers(self):
        from rei import const1 as K
        self.assertEqual(K.s_add([(1, 38), (5, 42)]), [(37,)])
        self.assertEqual(K.s_affine([(1, 17), (2, 29), (5, 65)]), [(12, 5)])
        self.assertEqual(K.s_mod([(17, 2), (33, 3), (9, 9)]), [(15,)])
        self.assertIn((8,), K.s_fdiv([(17, 2), (33, 4), (9, 1)]))
        self.assertEqual(K.s_modadd([(1, 4), (9, 2), (24, 7)]), [(3, 10)])
        self.assertEqual(K.s_min([(3, 3), (50, 20), (19, 19)]), [(20,)])
        self.assertEqual(K.s_gt([30, 41], [10, 20, 25])[0], (25,))
        self.assertEqual(K.s_add([(1, 2), (5, 7)]), [])                  # inconsistent: no solution, nothing tested

    def test_sizes_and_expand(self):
        from rei import const1 as K
        self.assertEqual(K.nodes(K.digits(37)), 11)
        self.assertEqual(K.nodes(K.digits(250)), 17)
        p = ['h_map', ['add', ['input'], ['c_37']], ['input']]
        self.assertEqual(K.sizes(p)['expanded_nodes'], 15)
        self.assertEqual(K.compacted(K.expand(p)), p)
        self.assertEqual(K.literals_in(p), {37})


class ScopingTest(unittest.TestCase):
    def test_switches_off_patch_nothing(self):
        from rei import const1, compose1, deduce, solver
        before = (solver.Rei._solve, solver.Rei.learn, solver._fits, deduce.K, deduce.deduce)
        with const1.installed(), compose1.installed():
            during = (solver.Rei._solve, solver.Rei.learn, solver._fits, deduce.K, deduce.deduce)
        self.assertEqual(before, during)
        self.assertEqual(before, (solver.Rei._solve, solver.Rei.learn, solver._fits, deduce.K, deduce.deduce))

    def test_literals_never_left_installed(self):
        from rei import const1
        from exnihilo import cosmos
        from rei.solver import Rei, language
        rei = Rei()
        ops0 = set(cosmos.OPS)
        with language(), const1.installed(S=True, A=True, B=True, C=True):
            rei._load_memory()
            p = const1.stage(rei, T(lambda x: [3 * v + 250 for v in x], XS), 5.0, [])
            self.assertIsNotNone(p)
            self.assertEqual(const1.LAST['hypotheses'], 1)
            self.assertFalse({o for o in cosmos.OPS if o.startswith('c_')})
        self.assertEqual(set(cosmos.OPS), ops0)


class PluginTest(unittest.TestCase):
    def test_solve_body_for_induce(self):
        from rei import const1
        from exnihilo import cosmos
        rows = [{'a': 1, 'b': 5}, {'a': 4, 'b': 2}, {'a': 9, 'b': 0}]
        V = [('a', ['d_head', ['input']]), ('b', ['d_last', ['input']])]
        with const1.installed(A=True):
            b = const1.solve_body(rows, [3 * r['b'] + 25 for r in rows], V)
        self.assertEqual(b, ['add', ['d_mul', ['d_last', ['input']], ['c_3']], ['c_25']])
        self.assertFalse([o for o in cosmos.OPS if o.startswith('c_')])


class PartialTest(unittest.TestCase):
    def test_constraints(self):
        from rei import compose1 as C
        self.assertEqual(C._constraints('max', [3, 5], [3, 5]), [('le', 3), ('le', 5)])   # no forced position: A = y
        self.assertIsNone(C._constraints('max', [4], [3]))
        self.assertEqual(C._constraints('min', [6, 2], [3, 2]), [('f', 3), ('ge', 2)])
        self.assertEqual(C._constraints('mul', [0, 2, 0], [0, 6, 0]), [('any', None), ('f', 3), ('any', None)])
        self.assertIsNone(C._constraints('mul', [0], [1]))                 # a = 0, y != 0: reject
        self.assertIsNone(C._constraints('mul', [2], [5]))                 # inexact division: reject

    def test_partial_route(self):
        from rei import compose1
        from rei.solver import Rei, language
        rei = Rei()
        t = T(lambda x: [max(a, b) for a, b in zip(x, x[::-1])], XS)
        with language(), compose1.installed(S=True, witness=True, partial=True):
            rei._load_memory()
            p = compose1.stage(rei, t, 20.0, None)
        self.assertEqual(compose1.LAST['how'], 'partial')
        self.assertEqual(p[1], ['d_max', ['d_tail', ['flatten', ['input']]]])
        self.assertLessEqual(compose1.LAST['p_postings_read'], compose1.LAST['p_worst_case'])


class RankerHookTest(unittest.TestCase):
    def test_ranker_orders_remainder_only(self):
        from rei import compose1
        from rei.solver import Rei, language
        rei = Rei()
        t = T(lambda x: [(a * b) % 7 for a, b in zip(x, x[::-1])], XS)     # non-invertible body: remainder territory
        calls = []

        def ranker(same, ys):
            calls.append(len(same))
            return [(i, j) for i in range(min(len(same), 15)) for j in range(i + 1, min(len(same), 15))][:100]
        with language(), compose1.installed(S=True, pair=True):
            rei._load_memory()
            compose1.RANKER = ranker
            try:
                compose1.stage(rei, t, 20.0, None)
            finally:
                compose1.RANKER = None
        self.assertTrue(calls)                                          # consulted only for the pairing remainder
        self.assertLessEqual(compose1.LAST['pairs'], 100)


class StageTest(unittest.TestCase):
    def test_compose_complement(self):
        from rei import compose1
        from rei.solver import Rei, language
        rei = Rei()
        with language(), compose1.installed(S=True):
            rei._load_memory()
            p = compose1.stage(rei, T(lambda x: [a + b for a, b in zip(x, x[::-1])], XS), 20.0, None)
        self.assertEqual(p[0], 'e_mapi')                                # base-language form: storable by REI's stages
        self.assertEqual(compose1.LAST['how'], 'complement')
        from rei.solver import ab_ctx, _fits
        t = T(lambda x: [a + b for a, b in zip(x, x[::-1])], XS)
        with language(), ab_ctx():
            self.assertTrue(_fits(p, t['cases']))                      # executes in REI's own context, no typed operators
        with language(), compose1.installed(S=True, rep='typed'):
            q = compose1.stage(rei, t, 20.0, None)
        self.assertEqual(q[0], 'e_mapn')

    def test_solve_routes_and_ok(self):
        from rei import const1
        from rei.solver import Rei, language
        rei = Rei()
        t = T(lambda x: [(v + 7) % 10 for v in x], XS)
        with language(), const1.installed(S=True, A=True, C=True):
            r = rei.solve(t, 5.0)
            self.assertEqual(r['via'], 'const1')
            self.assertTrue(r['ok']([{'input': [44, 3], 'output': [1, 0]}]))


if __name__ == '__main__':
    unittest.main()
