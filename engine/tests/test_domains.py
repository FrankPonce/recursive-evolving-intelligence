import random
import unittest
from exnihilo import cosmos
from exnihilo.domains import discover, installed, lumped_pairs, split


def profiles(n=40, seed=5):
    rng = random.Random(seed); out = []
    while len(out) < n:
        p = [rng.choice([0, 1, 1, 2, 3]) for _ in range(6)]
        if p not in out: out.append(p)
    return out


class DomainTests(unittest.TestCase):
    def test_split_validates_and_is_disjoint(self):
        a, b, c = split(profiles())
        self.assertFalse({str(x) for x in a} & {str(x) for x in c})
        with self.assertRaises(ValueError): split(profiles()[:5])
        with self.assertRaises(ValueError): split(profiles() + [profiles()[0]])

    def test_lumped_pairs_follow_baselines(self):
        xs = [[1, 2], [2, 1], [3, 0]]
        self.assertEqual(lumped_pairs([['sum', ['input']]], xs), [(0, 1), (0, 2), (1, 2)])
        self.assertEqual(lumped_pairs([['sum', ['input']], ['sort', ['input']]], xs), [(0, 1)])

    def test_dimensions_are_measurements_not_copies(self):
        r = discover(profiles(), [['sum', ['input']]], trials=200, seed=1)
        for d in r['unpriced_dimensions']:
            self.assertLessEqual(d['classes'], max(2, r['held_out'] // 4))
            self.assertFalse(cosmos.redundant(d['program']))
            a, b = d['example_pair']
            self.assertEqual(sum(a), sum(b), 'example pair must be lumped by the baseline')
            self.assertNotEqual(d['readings'][0], d['readings'][1])

    def test_domain_operators_are_temporary_and_namespaced(self):
        with self.assertRaises(ValueError):
            with installed({'sum': (('list',), 'number', sum)}): pass
        with installed({'d_peak': (('list',), 'number', lambda x: max(x) if x else 0)}):
            self.assertIn('d_peak', cosmos.OPS)
            self.assertEqual(cosmos.execute(['d_peak', ['input']], [1, 5, 2], {}), 5)
        self.assertNotIn('d_peak', cosmos.OPS)

    def test_deterministic(self):
        a = discover(profiles(), [['sum', ['input']]], trials=150, seed=2)
        b = discover(profiles(), [['sum', ['input']]], trials=150, seed=2)
        self.assertEqual(a, b)


if __name__ == '__main__':
    unittest.main()
