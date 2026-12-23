"""ABSTRACT-1 (rei/abstract1.py): signatures, anti-unification, switch-off inertness, retrieval and instantiation."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
XS = [[3, 1, 2, 9], [5, 4, 9, 1, 0], [7, 7, 0, 2], [2, 8, 6]]


def T(f):
    return {'cases': [{'input': x, 'output': f(x)} for x in XS]}


class AbstractTest(unittest.TestCase):
    def test_signature_domain_neutral(self):
        from rei import abstract1 as A
        ints = A.signature(T(lambda x: [sum(x[:i + 1]) for i in range(len(x))])['cases'])
        self.assertEqual(ints[:4], ('list', 'eq', 'new', 'state'))
        chars = [{'input': list('abca'), 'output': list('acba')}, {'input': list('xyz'), 'output': list('zyx')}]
        self.assertEqual(A.signature(chars)[:3], ('list', 'eq', 'perm'))      # sequences of any element type
        self.assertEqual(A.signature(T(lambda x: x[1:])['cases'])[:3], ('list', 'd-1', 'sub'))

    def test_lgg_typed_holes(self):
        from rei import abstract1 as A
        X = ['input']
        p = ['h_map', ['add', X, ['c_3']], ['reverse', X]]
        q = ['h_map', ['d_mul', X, X], ['reverse', X]]
        s, holes = A.lgg(p, q)
        self.assertEqual(s, ['h_map', ['?', 0, 'body:h_map'], ['reverse', X]])
        s2, _ = A.lgg(['d_take', X, ['c_3']], ['d_take', X, ['c_7']])
        self.assertEqual(s2, ['d_take', X, ['?', 0, 'const']])
        self.assertIsNotNone(A.match(s2, ['d_take', X, ['c_5']]))
        self.assertIsNone(A.match(s2, ['d_take', X, ['d_head', X]]))          # const holes take constants only

    def test_switch_off_patches_nothing(self):
        from rei import abstract1, solver
        before = (solver.Rei._solve, solver.Rei.learn, solver.Rei.consolidate, solver.Rei._load_memory)
        with abstract1.installed():
            self.assertEqual(before, (solver.Rei._solve, solver.Rei.learn, solver.Rei.consolidate, solver.Rei._load_memory))

    def test_instantiate_corpus_schema(self):
        from rei import abstract1 as A
        from rei.solver import Rei, language
        rei = Rei()
        with language():
            rei._load_memory(); A.build(rei)
            self.assertTrue(0 < len(rei.schemas) <= A.MAX_SCHEMAS)
            with A.installed(S=True), rei.exam():
                p, sid = A.stage(rei, T(lambda x: [42] + x), 2.0)
        self.assertIsNotNone(p)
        self.assertIsNotNone(sid)


if __name__ == '__main__':
    unittest.main()
