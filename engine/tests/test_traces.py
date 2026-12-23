import random
import unittest

from exnihilo import traces
from exnihilo.cosmos import dump, execute
from exnihilo.genesis import Genesis


def by_cases_task(seed=0, n=8):
    """Reverse when the first element is even, sort otherwise: no single base operator fits, two fit complementary subsets."""
    rng = random.Random(seed); cases = []
    while len(cases) < n:
        x = [rng.randint(0, 9) for _ in range(5)]
        if x == sorted(x) or x == x[::-1] or sorted(x) == x[::-1]: continue
        cases.append({'input': x, 'output': x[::-1] if x[0] % 2 == 0 else sorted(x)})
    if len({c['input'][0] % 2 for c in cases}) < 2: return by_cases_task(seed + 1, n)
    return {'cases': cases}


class TracesTest(unittest.TestCase):
    def setUp(self): self.g = Genesis()

    def test_complementary_masks_for_a_task_by_cases(self):
        p, e = traces.search(self.g, by_cases_task(), cands=3000); a = traces.attempt(p, e)
        self.assertIsNone(p); self.assertEqual(a['outcome'], 'partial fits only'); self.assertTrue(a['complementary_pair'])

    def test_masks_equal_a_direct_per_case_check(self):
        task = by_cases_task(3); p, e = traces.search(self.g, task, cands=2000)
        for m, info in e.trace['masks'].items():
            direct = 0
            for i, c in enumerate(task['cases']):
                try: ok = dump(execute(info['program'], c['input'], {})) == dump(c['output'])
                except Exception: ok = False
                direct |= ok << i
            self.assertEqual(direct, m)

    def test_traced_and_plain_visit_the_same_candidates(self):
        task = by_cases_task(5)
        p1, e1 = traces.search(self.g, task, cands=2500, traced=True); p2, e2 = traces.search(self.g, task, cands=2500, traced=False)
        self.assertEqual((p1, e1.generated, e1.done), (p2, e2.generated, e2.done))

    def test_solved_task_is_recorded_as_solved(self):
        rng = random.Random(1); task = {'cases': [{'input': x, 'output': x[::-1]} for x in ([rng.randint(0, 9) for _ in range(4)] for _ in range(6))]}
        p, e = traces.search(self.g, task, cands=500); self.assertIsNotNone(p); self.assertEqual(traces.attempt(p, e)['outcome'], 'solved')


if __name__ == '__main__':
    unittest.main()
