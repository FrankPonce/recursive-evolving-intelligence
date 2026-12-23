import random
import unittest

from exnihilo import decompose, pulsar, reasoning
from exnihilo.genesis import Genesis

G = Genesis()


def task(f, seed=1, n=8):
    rng = random.Random(seed); xs = [[rng.randint(-9, 9) for _ in range(rng.randint(1, 6))] for _ in range(n)]
    return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


class DecomposeTest(unittest.TestCase):
    def setUp(self): pulsar.profile('accelerated')
    def tearDown(self): pulsar.profile('legacy')

    def test_goals_from_semantics(self):
        ev = [[1, -2, 3], [4]]; gl = decompose.goals(['input'], ev, [[2, -4, 6], [8]])
        self.assertIn('map', [g.kind for g in gl])                         # same lengths, consistent element spec
        gl = decompose.goals(['input'], ev, [[1, 3], [4]])
        self.assertIn('filter', [g.kind for g in gl])                      # order-preserving subsequence
        self.assertEqual(decompose.goals(['input'], [[1, 1]], [[2, 3]]), [])  # equal elements, different outputs: no map

    def test_body_found_on_task_elements(self):
        for f in (lambda x: [max(v, 0) * 2 for v in x], lambda x: [v for v in x if v * v > 10], lambda x: sum(v * v - 1 for v in x)):
            t = task(f)
            a = reasoning.run('decompose-v1', G, t, 8)
            self.assertIsNotNone(a['program'], f)
            hidden = task(f, seed=2)
            self.assertTrue(reasoning.fits('decompose-v1', G, a['program'], hidden['cases']), a['program'])


if __name__ == '__main__':
    unittest.main()
