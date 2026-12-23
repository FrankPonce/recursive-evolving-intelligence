import random
import unittest

from exnihilo import cosmos, typed
from exnihilo.genesis import Genesis


def grid_task(f, seed=7):
    rng = random.Random(seed); xs = [[[rng.randint(0, 9) for _ in range(3)] for _ in range(4)] for _ in range(8)]
    return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


class TypedTest(unittest.TestCase):
    def setUp(self): self.g = Genesis()

    def test_row_operations_become_reachable(self):
        for f in (lambda x: [r[::-1] for r in x], lambda x: [sum(r) for r in x]):
            p, e = typed.search_typed(self.g, grid_task(f), cands=5000); self.assertIsNotNone(p)

    def test_installed_is_removed_afterwards(self):
        with typed.installed(): self.assertIn('e_map', cosmos.HIGHER)
        self.assertNotIn('e_map', cosmos.HIGHER)

    def test_fine_kinds(self):
        self.assertEqual(typed.fine_kind([[1, 2], [3]]), 'list<list<number>>'); self.assertEqual(typed.fine_kind([1, [2]]), 'list')
        self.assertEqual(typed.fine_kind([]), 'list'); self.assertEqual(typed.fine_kind(True), 'bool')

    def test_pruning_never_loses_a_flat_list_solution(self):
        rng = random.Random(1); task = {'cases': [{'input': x, 'output': sorted(x)[::-1]} for x in ([rng.randint(0, 9) for _ in range(5)] for _ in range(6))]}
        p1, _ = typed.search_typed(self.g, task, cands=4000, prune=True); p0, _ = typed.search_typed(self.g, task, cands=4000, prune=False)
        self.assertEqual(p1 is None, p0 is None)


if __name__ == '__main__':
    unittest.main()
