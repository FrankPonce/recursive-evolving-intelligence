import unittest

from exnihilo import antiunify as AU

I = ['input']


class AntiUnifyTest(unittest.TestCase):
    def test_skeleton_keeps_equal_operators_equal(self):
        self.assertEqual(AU.skeleton(['reverse', ['reverse', I]], I), (['V0', ['V0', 'X']], 'X'))
        self.assertEqual(AU.skeleton(['columns', ['sort', ['unique', I]]], ['columns', I]), (['V0', ['V1', ['V2', 'X']]], ['V0', 'X']))

    def test_learn_and_rewrite_generalise_to_new_operators(self):
        laws = [(['a', ['b', ['c', I]]], ['a', I]), (['d', ['e', ['f', I]]], ['d', I]), (['g', ['g', I]], I)]
        pats = AU.learn(laws, min_share=0.5); self.assertEqual(len(pats), 1)
        self.assertEqual(AU.rewrite(pats[0], ['x', ['y', ['z', ['w', I]]]]), ['x', ['w', I]])
        self.assertIsNone(AU.rewrite(pats[0], ['x', ['y', I]]))

    def test_equal_variable_constraint(self):
        pat = AU.skeleton(['reverse', ['reverse', I]], I)
        self.assertEqual(AU.rewrite(pat, ['sort', ['sort', ['delta', I]]]), ['delta', I])
        self.assertIsNone(AU.rewrite(pat, ['sort', ['reverse', I]]))


if __name__ == '__main__':
    unittest.main()
