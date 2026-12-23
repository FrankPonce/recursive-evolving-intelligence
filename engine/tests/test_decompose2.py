import random
import unittest

from exnihilo import decompose2, positional, pulsar, reasoning
from exnihilo.genesis import Genesis

G = Genesis()


def task(f, seed, n=8):
    rng = random.Random(seed); xs = [[rng.randint(-9, 9) for _ in range(rng.randint(1, 7))] for _ in range(n)]
    return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


def kadane_scan(x):
    out, s = [], 0
    for v in x: s = max(s + v, 0); out.append(s)
    return out


class Decompose2Test(unittest.TestCase):
    def setUp(self): pulsar.profile('accelerated')
    def tearDown(self): pulsar.profile('legacy')

    def test_observations_order_goal_kinds(self):
        o = decompose2.observe([[1, 2, 3]], [[1, 3, 6]])            # same length, consistent per element
        self.assertTrue(o['same_length'])
        o2 = decompose2.observe([[1, 1]], [[1, 2]])                  # equal elements, different outputs: state
        self.assertFalse(o2['element_consistent'])
        p = decompose2.priorities(o2); self.assertLess(p['scan0'], p['map'])
        self.assertEqual(set(decompose2.priorities(o2, deliberate=False).values()), {0})

    def test_conditional_and_stateful(self):
        with positional.installed():
            for f in (lambda x: [v * 2 if v > 0 else abs(v) for v in x], kadane_scan):
                a = reasoning.run('decompose-v2', G, task(f, 1), 12)
                self.assertIsNotNone(a['program'], f)
                self.assertTrue(reasoning.fits('decompose-v2', G, a['program'], task(f, 2)['cases']), a['program'])


if __name__ == '__main__':
    unittest.main()
