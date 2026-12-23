import unittest

from exnihilo import guidance, pulsar, reasoning
from exnihilo.genesis import Genesis

TASK = {'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3]}, {'input': [5, 4], 'output': [4, 5]}, {'input': [2, 9, 7], 'output': [2, 7, 9]}]}


class RecognitionPeerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    @classmethod
    def tearDownClass(cls): pulsar.profile('legacy')

    def test_no_prior_is_uniform_and_solves(self):
        g = Genesis(); a = reasoning.run('contextual-v1', g, TASK, 5.0)
        self.assertTrue(a['fits_visible']); self.assertIsNone(a['info']['prior'])

    def test_prior_is_read_from_vocabulary(self):
        g = Genesis(); g.state['rei'] = {'vocabulary': {
            'rec1': {'kind': 'recognition-prior', 'status': 'provisional', 'created': 1.0, 'payload': {'adj': [['sort', 0, 'input', 0]]}},
            'rec0': {'kind': 'recognition-prior', 'status': 'archived', 'created': 2.0, 'payload': {'adj': []}}}}
        self.assertEqual(reasoning.recognition_prior(g)[0], 'rec1')
        a = reasoning.run('contextual-v1', g, TASK, 5.0)
        self.assertTrue(a['fits_visible']); self.assertEqual(a['info']['prior'], 'rec1')

    def test_fit_context_tiers(self):
        adj = guidance.fit_context([['sort', ['input']], ['sort', ['input']], ['reverse', ['sort', ['input']]]])
        self.assertTrue(set(adj.values()) <= {0, 1}); self.assertIn(('sort', 0, 'input'), adj)


if __name__ == '__main__':
    unittest.main()


class LibraryPeerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    @classmethod
    def tearDownClass(cls): pulsar.profile('legacy')

    def test_scheduled_lib_uses_a_taught_macro(self):
        Q = [[[3, 1, 4, 1, 5], [5, 5, 5, 5, 5]], [[2, 7, 6, 3], [3, 6, 7, 7]], [[1, 2], [2, 2]], [[9, 1, 1], [1, 1, 9]]]
        task = {'cases': [{'input': i, 'output': o} for i, o in Q]}
        g = Genesis(); g.state['library'] = [{'body': ['e_scan0', ['d_max', ['input']], ['input']], 'cost': 1, 'born': 0}]
        a = reasoning.run('scheduled-lib-v1', g, task, 5.0)
        self.assertTrue(a['fits_visible']); self.assertEqual(a['info']['macros'], 1); self.assertLess(a['info']['generated'], 5000)
