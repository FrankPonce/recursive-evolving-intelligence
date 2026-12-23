import json
import random
import unittest

from exnihilo import folds, pulsar, semantic_memory as SM, strict
from exnihilo.genesis import Genesis, _ctx
from exnihilo.lineage import Lineage
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
X = ['input']


def fork():
    return Lineage(str(ROOT / 'lineage' / 'rei')).fork()


class SemanticMemoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    @classmethod
    def tearDownClass(cls): pulsar.profile('legacy')

    def test_remember_requires_two_fitting_cases(self):
        g = fork()
        with folds.installed(), _ctx(g.state['substrate']):
            self.assertIsNone(SM.remember(g, ['reverse', X], [{'input': [1, 2], 'output': [2, 1]}]))
            self.assertIsNone(SM.remember(g, ['reverse', X], [{'input': [1, 2], 'output': [1, 2]}, {'input': [3], 'output': [3]}]))
            eid = SM.remember(g, ['reverse', X], [{'input': [1, 2], 'output': [2, 1]}, {'input': [3, 4, 5], 'output': [5, 4, 3]}])
            self.assertTrue(eid.startswith('sem_')); self.assertEqual(eid, SM.remember(g, ['reverse', X], [{'input': [1, 2], 'output': [2, 1]}, {'input': [7, 8], 'output': [8, 7]}]))

    def test_activation_recalls_and_composes(self):
        g = fork(); rm = ['e_scan0', ['d_max', X], X]
        task = {'cases': [{'input': i, 'output': o} for i, o in ([[3, 1, 4, 1, 5], [5, 5, 5, 5, 5]], [[2, 7, 6, 3], [3, 6, 7, 7]], [[1, 2], [2, 2]], [[9, 1, 1], [1, 1, 9]])]}
        with folds.installed(), _ctx(g.state['substrate']), strict.installed('strict-v1'):
            SM.remember(g, rm, [{'input': [3, 1, 4], 'output': [3, 3, 4]}, {'input': [2, 7, 6], 'output': [2, 7, 7]}], 'taught')
            act = SM.activate(g, task)
            self.assertEqual(act[0]['program'], rm); self.assertEqual(act[0]['how'], 'after reverse'); self.assertEqual(act[0]['score'], 1.0)
            p, info = SM.search(g, task, 10000, act); self.assertEqual(info['via'], 'recall')
            self.assertEqual(p, ['e_scan0', ['d_max', X], ['reverse', X]])
            rnd = SM.activate(g, task, limit=2, rng=random.Random(0)); self.assertEqual(len(rnd), 1)   # only one memory exists

    def test_restart_reproduces_activation(self):
        g = fork()
        with folds.installed(), _ctx(g.state['substrate']):
            SM.remember(g, ['sort', X], [{'input': [2, 1], 'output': [1, 2]}, {'input': [3, 1, 2], 'output': [1, 2, 3]}])
            task = {'cases': [{'input': [5, 4], 'output': [5, 4]}, {'input': [1, 3, 2], 'output': [3, 2, 1]}]}
            a = SM.activate(g, task); tmp = ROOT / 'forks' / '_test_restart.json'; tmp.parent.mkdir(exist_ok=True); g.save(str(tmp))
            b = SM.activate(Genesis.load(str(tmp)), task); tmp.unlink()
            self.assertEqual(json.dumps(a), json.dumps(b))


class SelectiveMemoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    @classmethod
    def tearDownClass(cls): pulsar.profile('legacy')

    def test_credit_and_archive_keep_useful_and_taught(self):
        g = fork(); X2 = [{'input': [1, 2, 3], 'output': None}, {'input': [4, 5], 'output': None}]
        progs = [['reverse', X], ['sort', X], ['unique', X], ['d_tail', X]]
        with folds.installed(), _ctx(g.state['substrate']):
            from exnihilo.cosmos import execute
            ids = [SM.remember(g, q, [{'input': c['input'], 'output': execute(q, c['input'], {})} for c in X2], 'taught' if q == ['d_tail', X] else 'acquired') for q in progs]
            task = {'cases': [{'input': [3, 1, 2], 'output': [2, 1, 3]}, {'input': [9, 8], 'output': [8, 9]}]}
            act = SM.activate(g, task, limit=4, selective=True)
            p, info = SM.search(g, task, 5000, act); self.assertEqual(p, ['reverse', X])
            self.assertEqual(SM.credit(g, p, act, info), [ids[0]])
            dropped = SM.consolidate_memory(g, cap=2)
            voc = g.state['rei']['vocabulary']
            self.assertEqual(voc[ids[0]]['status'], 'provisional'); self.assertEqual(voc[ids[3]]['status'], 'provisional')   # useful, taught
            self.assertEqual(len(dropped), 2); self.assertTrue(all(voc[d]['status'] == 'archived' for d in dropped))
            self.assertIn(ids[1], voc)                                                                             # archived, not deleted


class RecallGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    @classmethod
    def tearDownClass(cls): pulsar.profile('legacy')

    def test_guard_prefers_a_simpler_program(self):
        g = fork(); bloated = ['reverse', ['reverse', ['reverse', X]]]
        task = {'cases': [{'input': [1, 2, 3], 'output': [3, 2, 1]}, {'input': [4, 5], 'output': [5, 4]}, {'input': [7], 'output': [7]}]}
        with folds.installed(), _ctx(g.state['substrate']), strict.installed('strict-v1'):
            SM.remember(g, bloated, task['cases'], 'taught')
            act = SM.activate(g, task)
            p0, i0 = SM.search(g, task, 50000, act); self.assertEqual(p0, bloated); self.assertEqual(i0['via'], 'recall')
            p1, i1 = SM.search(g, task, 50000, act, guard_cands=20000, plain_share=0.5)
            self.assertEqual(p1, ['reverse', X]); self.assertEqual(i1['via'], 'guard'); self.assertEqual(i1['replaced'], 'recall')


if __name__ == '__main__':
    unittest.main()
