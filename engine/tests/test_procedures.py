import json
import random
import unittest
from pathlib import Path

from exnihilo import procedures, pulsar
from exnihilo.genesis import Genesis

ROOT = Path(__file__).resolve().parents[1]


def laws(n=120):
    L = json.loads((ROOT / 'results' / 'ob2-factorial-2026-12-02' / 'laws.json').read_text())['certified']
    rng = random.Random(431); idx = list(range(len(L))); rng.shuffle(idx); return [L[i] for i in idx[:n]]


class ProceduresTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    @classmethod
    def tearDownClass(cls): pulsar.profile('legacy')

    def test_validation(self):
        for bad in ([], [['nope']], [['search', 1, 5]], [['keep', 2]], [['reset']] * 9):
            with self.assertRaises(ValueError): procedures.validate(bad)

    def test_known_procedure_acquires_patterns_and_programs(self):
        r = procedures.run([['antiunify'], ['search', 16, 15], ['rescore'], ['keep', 0.05]], Genesis(), laws(), budget_cpu=60)
        kinds = {c['kind'] for c in r['candidates']}; self.assertIn('pattern', kinds); self.assertIn('program', kinds)
        self.assertTrue(all(c['coverage'] >= 0.05 * 120 for c in r['candidates']))

    def test_budget_exhausted_skips_later_steps(self):
        r = procedures.run([['search', 8, 2], ['search', 8, 2]], Genesis(), laws(), budget_cpu=1.0)
        self.assertEqual(r['log'][1].get('skipped'), 'budget')

    def test_residual_shrinks_the_pool_and_budget_is_enforced(self):
        r = procedures.run([['antiunify'], ['residual'], ['search', 8, 30]], Genesis(), laws(), budget_cpu=0.5)
        self.assertLess(r['log'][1]['pool'], 120)
        self.assertLess(r['log'][2]['cpu'], 1.5)                             # the search was cut to the remaining budget, not given 30 s


    def test_control_validation(self):
        ok = [['if', ['pool', '>=', 0.5], [['antiunify']], [['repeat', 2, [['search', 8, 2]]]]]]
        procedures.validate(ok)
        deep = [['if', ['pool', '<', 0.5], [['repeat', 2, [['if', ['gain', '<', 0.1], [['reset']], [['reset']]]]]], [['reset']]]]
        for bad in (deep, [['if', ['pool', '<', 0.33], [['reset']], [['reset']]]], [['if', ['family', '<', 0.5], [['reset']], [['reset']]]],
                    [['repeat', 4, [['reset']]]], [['repeat', 3, [['reset']] * 6]], [['if', ['pool', '<', 0.5], [], [['reset']]]]):
            with self.assertRaises(ValueError): procedures.validate(bad)

    def test_branches_follow_observations(self):
        L = laws(60)
        r = procedures.run([['if', ['pool', '>=', 0.9], [['antiunify']], [['reset']]]], Genesis(), L, budget_cpu=30)
        self.assertEqual(r['log'][0]['branch'], 'then'); self.assertTrue(r['candidates'])
        r = procedures.run([['antiunify'], ['if', ['explained', '>=', 0.05], [['residual']], [['reset']]],
                            ['if', ['gain', '>=', 0.05], [['reset']], [['residual']]]], Genesis(), L, budget_cpu=30)
        branches = [x['branch'] for x in r['log'] if 'branch' in x]
        self.assertEqual(branches, ['then', 'then']); self.assertEqual(r['log'][-1]['pool'], len(L))

    def test_normalise_control(self):
        self.assertEqual(procedures.normalise([['repeat', 1, [['antiunify']]]]), [['antiunify']])
        self.assertEqual(procedures.normalise([['antiunify'], ['residual'], ['search', 16, 5], ['reset'], ['residual']]), [['antiunify'], ['residual'], ['search', 16, 5]])
        self.assertEqual(procedures.normalise([['antiunify'], ['if', ['pool', '<', 0.5], [['residual']], [['rescore'], ['residual']]], ['search', 8, 5]]), [['antiunify'], ['residual'], ['search', 8, 5]])

    def test_finalisation_is_reserved(self):
        L = laws(60); proc = [['search', 8, 30], ['keep', 0.5]]
        r = procedures.run(proc, Genesis(), L, budget_cpu=1.0)
        self.assertTrue(r['bound']); self.assertEqual(r['log'][-1].get('skipped'), 'budget')      # old semantics: keep vanished
        r = procedures.run(proc, Genesis(), L, budget_cpu=1.0, finalize=True, reserve=0.2)
        self.assertTrue(r['bound']); self.assertNotIn('skipped', r['log'][-1])                 # keep ran
        self.assertTrue(all(c['coverage'] >= 0.5 * len(L) for c in r['candidates']))

if __name__ == '__main__':
    unittest.main()
