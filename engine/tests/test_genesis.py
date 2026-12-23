"""Genesis organism: persistence, learning changes state, reasoning, hypotheses/experiments."""
import os
import tempfile
import unittest

from exnihilo.genesis import Genesis, task_key
from exnihilo.cosmos import execute
from exnihilo.domains import installed
from exnihilo.substrates import A3

LISTS = [[3, 1, 4, 1, 5], [2, 7, 1, 8], [9, 9, 3], [6, 0, 6, 5, 2], [4, 8, 15, 16, 23, 42]]


def task(prog, tid):
    with installed(A3): return {'id': tid, 'cases': [{'input': x, 'output': execute(prog, x, {})} for x in LISTS]}


class GenesisTests(unittest.TestCase):
    def setUp(self):
        concept = ['reverse', ['d_tail', ['input']]]
        self.train = [task(concept, 'c'), task(['sort', concept], 'c-sort'), task(['d_init', concept], 'c-init'),
                      task(['unique', concept], 'c-uniq')]

    def test_save_load_roundtrip_preserves_state(self):
        g = Genesis(); g.learn(self.train, seconds=1.0, rounds=1)
        with tempfile.TemporaryDirectory() as d:
            h = g.save(os.path.join(d, 'o.json')); g2 = Genesis.load(os.path.join(d, 'o.json'))
        self.assertEqual(h, g2.state_hash()); self.assertEqual(g.state['library'], g2.state['library'])

    def test_learning_changes_state_and_records_history(self):
        g = Genesis(); h0 = g.state_hash(); rep = g.learn(self.train, seconds=1.0, rounds=2)
        self.assertGreater(rep[0]['solved_total'], 0); self.assertNotEqual(h0, g.state_hash())
        self.assertEqual(g.state['history'][-1]['event'], 'learn')
        self.assertIn(task_key(self.train[0]), g.state['solved'])

    def test_reason_solves_and_policies_run(self):
        g = Genesis(); g.learn(self.train, seconds=1.0, rounds=1)
        for pol in ('plain', 'knowledge', 'portfolio'):
            p = g.reason(self.train[0], seconds=1.0, policy=pol)
            self.assertIsNotNone(p, pol)

    def test_experiment_splits_and_update_filters(self):
        g = Genesis(); hs = [['reverse', ['input']], ['sort', ['input']]]
        x = g.experiment(hs, [[1, 1, 1], [3, 1, 2]])   # on [1,1,1] both agree: uninformative
        self.assertEqual(x, [3, 1, 2])
        with installed(A3): y = execute(['sort', ['input']], x, {})
        self.assertEqual(g.update(hs, x, y), [['sort', ['input']]])
        self.assertIsNone(g.experiment(hs, [[1, 1, 1]]))


if __name__ == '__main__':
    unittest.main()
