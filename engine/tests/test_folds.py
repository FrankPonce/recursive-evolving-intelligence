import random
import unittest

from exnihilo import cosmos, folds, typed
from exnihilo.cosmos import execute
from exnihilo.genesis import Genesis, _ctx


def task_of(f, seed=2):
    rng = random.Random(seed); xs = [[rng.randint(0, 9) for _ in range(rng.randint(2, 7))] for _ in range(8)]
    return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


class FoldTest(unittest.TestCase):
    def ex(self, p, x):
        with _ctx(Genesis().state['substrate']), typed.installed(), folds.installed(): return execute(p, x, {})

    def test_semantics(self):
        step = ['add', ['d_head', ['input']], ['d_last', ['input']]]
        self.assertEqual(self.ex(['e_fold0', step, ['input']], [1, 2, 3]), 6)
        self.assertEqual(self.ex(['e_scan0', step, ['input']], [1, 2, 3]), [1, 3, 6])
        self.assertEqual(self.ex(['e_reduce', ['d_max', ['input']], ['input']], [3, 9, 2]), 9)
        with self.assertRaises(ValueError): self.ex(['e_reduce', ['d_max', ['input']], ['input']], [])

    def test_running_sums_become_reachable(self):
        def run(x):
            out, s = [], 0
            for v in x: s += v; out.append(s)
            return out
        p, e = typed.search_typed(Genesis(), task_of(run), cands=20000, s2='v2', folds=True); self.assertIsNotNone(p)

    def test_installed_removed(self):
        with folds.installed(): self.assertIn('e_fold0', cosmos.HIGHER)
        self.assertNotIn('e_fold0', cosmos.HIGHER)


if __name__ == '__main__':
    unittest.main()
