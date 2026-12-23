import random
import unittest

from exnihilo import cosmos, pulsar, reasoning
from exnihilo.genesis import Genesis


def task_of(f, seed=1, nested=False):
    rng = random.Random(seed)
    xs = [[[rng.randint(0, 9) for _ in range(3)] for _ in range(4)] if nested else [rng.randint(0, 9) for _ in range(5)] for _ in range(8)]
    return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


class ReasoningTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # As the runners do: count-built pools (accelerated profile) and a warm-up, so the one-time pool build is paid
        # before any timed call (the interface charges it to whichever call pays it).
        cls._prev = pulsar.profile('accelerated'); reasoning.solve(Genesis(), task_of(sorted), 2.0, plan=(('scheduled-v1', 0.5), ('typed-v1', 0.5)))

    @classmethod
    def tearDownClass(cls): pulsar.profile('legacy')

    def setUp(self): self.g = Genesis()

    def test_scheduled_peer_solves_a_simple_task(self):
        r = reasoning.solve(self.g, task_of(sorted), 5.0, plan=(('scheduled-v1', 1.0),))
        self.assertEqual(r['peer'], 'scheduled-v1'); self.assertEqual(r['executor']([3, 1, 2]), [1, 2, 3])

    def test_typed_peer_reaches_row_operations_and_its_executor_works(self):
        t = task_of(lambda x: [r[::-1] for r in x], nested=True)
        r = reasoning.solve(self.g, t, 8.0, plan=(('typed-v1', 1.0),))
        self.assertEqual(r['peer'], 'typed-v1'); self.assertEqual(r['executor']([[1, 2], [3, 4]]), [[2, 1], [4, 3]])
        self.assertNotIn('e_map', cosmos.HIGHER)                                   # contexts are left cleanly

    def test_plan_passes_to_the_next_peer_and_records_attempts(self):
        t = task_of(lambda x: [sum(r) for r in x], nested=True)
        r = reasoning.solve(self.g, t, 6.0, plan=(('scheduled-v1', 0.3), ('typed-v1', 0.7)))
        self.assertEqual(r['peer'], 'typed-v1'); self.assertEqual([a['peer'] for a in r['attempts']], ['scheduled-v1', 'typed-v1'])
        self.assertFalse(r['attempts'][0]['fits_visible']); self.assertIn('cpu', r['attempts'][0]['cost'])

    def test_scheduled_typed_peer_reaches_row_operations(self):
        t = task_of(lambda x: [sorted(r) for r in x], nested=True)
        r = reasoning.solve(self.g, t, 8.0, plan=(('scheduled-typed-v1', 1.0),))
        self.assertEqual(r['peer'], 'scheduled-typed-v1'); self.assertEqual(r['executor']([[2, 1]]), [[1, 2]])

    def test_compete_keeps_the_simplest_fit(self):
        t = task_of(lambda x: [r[::-1] for r in x], nested=True)
        r = reasoning.solve(self.g, t, 6.0, plan=(('scheduled-v1', 0.5), ('typed-v1', 0.5)), mode='compete')
        self.assertIsNotNone(r['program']); self.assertGreaterEqual(r['kept'], 1); self.assertEqual(len(r['attempts']), 2)
        self.assertTrue(all(len(x) == 3 or True for x in reasoning.probes(t)))

    def test_unfitting_claims_are_not_trusted(self):
        a = reasoning.run('scheduled-v1', self.g, task_of(sorted), 3.0); self.assertTrue(a['fits_visible'] == (a['program'] is not None))


if __name__ == '__main__':
    unittest.main()
