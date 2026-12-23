"""rei/kinds.py: taught functions on text, true/false, pairs, tuples; and the kinds textbook volume 2 needs at the front door (rei/types1.py)."""
import unittest

from rei import engine  # noqa: F401
from rei import kinds as K, seqtypes as ST, solver, taught, types1 as T
from exnihilo import cosmos

X = ['input']
GRID = [[(1, 2, 3), (4, 5, 6)], [(7, 8, 9), (1, 0, 2), (3, 3, 3)], [(5, 1, 4)]]
PAIRS = [[('ab', 3), ('c', 5)], [('x', 1), ('yy', 9), ('z', 2)], [('q', 7)]]


def door(xs, f, **kw): return T.enter({'cases': [{'input': x, 'output': f(x)} for x in xs], **kw})


class Kinds(unittest.TestCase):
    def setUp(self): self.old = T.SWITCH[0]; T.SWITCH[0] = True
    def tearDown(self): T.SWITCH[0] = self.old

    def test_front_door_holds_grids_pairs_and_dictionaries(self):
        for xs, f, i, o in ((GRID, lambda g: [r[::-1] for r in g], 'Seq[Seq[Int]]', 'Seq[Seq[Int]]'), (PAIRS, lambda p: p[::-1], 'Seq[Tup[Str,Int]]', 'Seq[Tup[Str,Int]]'),
                            (PAIRS, lambda p: [(v, k) for k, v in p], 'Seq[Tup[Str,Int]]', 'Seq[Tup[Int,Str]]'), (PAIRS + [[]], len, 'Seq[Tup[Str,Int]]', 'Int')):
            d = door(xs, f); self.assertEqual((d.types['in'], d.types['out']), (i, o))
            for c, x in zip(d.task['cases'], xs): self.assertEqual(d.value(c['output']), f(x))      # tuples come back as tuples

    def test_there_and_back(self):
        for a, v, k in (('str', 'hé', [104, 233]), ('bool', True, True), ('list[bool]', [True, False], [1, 0]), ('tuple[int, ...]', (1, 2, 3), [1, 2, 3]),
                        ('list[tuple[str, int]]', [('ab', 3)], [[[97, 98], 3]]), ('tuple[str, bool]', ('a', True), [[97], True]), ('tuple[int, bool]', (4, True), [4, 1]),
                        ('list[tuple[int, ...]]', [(1, 2), (3, 4)], [[1, 2], [3, 4]]), ('float', .5, .5)):
            p = K.parse(a); self.assertEqual(repr(K.give(v, p)), repr(k)); self.assertEqual(repr(K.take(k, p)), repr(v))
        for a, v in (('int', True), ('str', [-1]), ('tuple[int, int]', [1, 2, 3]), ('list[int]', [[1]])):
            with self.assertRaises(ValueError): K.take(v, K.parse(a))
        for a in ('dict[str, int]', 'int | None', 'Optional[int]', 'list'):
            with self.assertRaises(ValueError): K.parse(a)

    def test_the_operator_gives_what_the_front_door_expects(self):
        fs = ((PAIRS, lambda p: [(k, v > 2) for k, v in p], 'list[tuple[str, int]]', 'list[tuple[str, bool]]'), (GRID, lambda g: list(zip(*g)), 'list[tuple[int, ...]]', 'list[tuple[int, ...]]'),
              (['ab', 'b', 'xyx'], lambda s: s == s[::-1], 'str', 'bool'), (['a b', 'c'], str.split, 'str', 'list[str]'), ([[1, 2], [3]], lambda x: [v > 1 for v in x], 'list[int]', 'list[bool]'))
        for xs, f, i, o in fs:
            d = door(xs, f); _, _, call = K.operator(f, (i,), o)
            for c in d.task['cases']: self.assertEqual(repr(call(c['input'])), repr(c['output']))
            self.assertEqual(K.arguments(d.task, (i,)), [(X,)]); self.assertTrue(K.result_fits(d.task, o))
        with self.assertRaises(ValueError): K.operator(lambda s: 1 // 0, ('str',), 'int')[2]([97])

    def test_arguments_by_kind(self):
        d = door([['ab', 3, 'c'], ['x', 1, 'yy']], lambda x: x[0] * x[1] + x[2], arity=3)
        a, n, b = (['d_a0l', X], ['d_a1n', X], ['d_a2l', X])
        self.assertEqual(K.arguments(d.task, ('str', 'int')), [(a, n), (b, n)])
        self.assertEqual(K.arguments(d.task, ('str', 'str')), [(a, b), (b, a)])
        self.assertEqual(K.arguments(d.task, ('list[int]',)), [])
        self.assertEqual(K.arguments({'cases': [{'input': [1], 'output': 1}]}, ('list[int]',)), [])       # an integer-list task has no types

    def test_a_solve_uses_an_offered_function(self):
        """an installed operator is found by the ordinary search and the answer comes back in the caller's kinds"""
        def initials(p): return ''.join(k[0] for k, v in sorted(p, key=lambda e: -e[1]) if k).upper()
        name = 'd_tk_initials'; cosmos.OPS[name] = K.operator(initials, ('list[tuple[str, int]]',), 'str')
        old = solver._portfolio.PORTFOLIO; solver._portfolio.PORTFOLIO = '0'
        try:
            t = {'cases': [{'input': x, 'output': initials(x)} for x in PAIRS]}; rei = solver.Rei(mode='single-shot')
            with solver.language(), rei.exam():
                r = rei.solve(t, 3)
                self.assertIn(name, repr(r['program'])); new = [('ok', 1), ('go', 8)]
                self.assertTrue(r['ok']([{'input': new, 'output': 'GO'}])); self.assertFalse(r['ok']([{'input': new, 'output': 'OG'}]))
        finally: cosmos.OPS.pop(name, None); solver._portfolio.PORTFOLIO = old

    def test_front_door_operators_are_known_to_entries(self):
        for n in ('d_b2n', 'd_quot'):
            self.assertNotIn(n, cosmos.OPS); where, spec = taught.solve_only_spec(n); self.assertEqual((where, spec[1]), ('ops', 'number'))
        need = solver._solve_only_needs(['h_map', ['d_b2n', ['equal', X, X]], X]); self.assertEqual(list(need), ['d_b2n'])
        with solver.ab_ctx():
            self.assertEqual(solver._with_ops(need, lambda: cosmos.execute(['h_map', ['d_b2n', ['equal', X, X]], X], [4, 5], {})), [1, 1])


if __name__ == '__main__': unittest.main()
