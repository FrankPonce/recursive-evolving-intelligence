"""ASK-SPEC unit gate (experiments/ASK-SPEC/PLAN.md): spec kinds on synthetic pools, owned vs counted, duplicates kept
once, the frozen scoring rule, and the observation-only guarantee (no solver module imports rei.specgap; importing it
changes nothing in the solver)."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'ASK-SPEC'))

X = ['input']
CASES = [{'input': [3, 1, 2], 'output': [9, 1, 4]}, {'input': [5, 7], 'output': [25, 49]},
         {'input': [6, 2, 8], 'output': [36, 4, 64]}]


def no_owned(pairs):
    return False


class TestDerive(unittest.TestCase):
    def setUp(self):
        from rei import specgap
        self.S = specgap

    def kinds(self, task, pool, owned=no_owned):
        return self.S.derive(task, pool, owned)

    def test_map_spec(self):
        pool = [(X, [c['input'] for c in CASES])]
        specs = self.kinds({'cases': CASES}, pool)
        m = [s for s in specs if s['kind'] == 'map']
        self.assertEqual(len(m), 1)
        self.assertTrue(m[0]['counted']); self.assertEqual(m[0]['distinct'], 7)
        self.assertIn([3, 9], m[0]['element_pairs'])
        self.assertEqual(m[0]['list_pairs'][0], [[3, 1, 2], [9, 1, 4]])
        owned = self.kinds({'cases': CASES}, pool, owned=lambda pairs: True)
        self.assertTrue(all(not s['counted'] and s['owned'] for s in owned if s['kind'] == 'map'))

    def test_filter_spec(self):
        cases = [{'input': [1, 4, 2, 7], 'output': [4, 2]}, {'input': [9, 6, 3], 'output': [6]},
                 {'input': [8, 5], 'output': [8]}]
        specs = self.kinds({'cases': cases}, [(X, [c['input'] for c in cases])])
        f = [s for s in specs if s['kind'] == 'filter']
        self.assertEqual(len(f), 1); self.assertTrue(f[0]['counted'])
        self.assertIn([4, True], f[0]['element_pairs']); self.assertIn([7, False], f[0]['element_pairs'])
        clash = [{'input': [1, 2], 'output': [1]}, {'input': [2, 1], 'output': [2]}]   # 1 kept once, dropped once
        self.assertFalse([s for s in self.kinds({'cases': clash}, [(X, [c['input'] for c in clash])]) if s['kind'] == 'filter'])

    def test_branch_spec_owned_when_remainder_in_pool(self):
        cases = [{'input': [1, 2], 'output': [1, 2, 7]}, {'input': [5], 'output': [5, 7]}, {'input': [3, 3, 4], 'output': [3, 3, 4, 7]},
                 {'input': [6, 0], 'output': [6, 0, 7]}]
        ident = (X, [c['input'] for c in cases])
        specs = self.kinds({'cases': cases}, [ident])
        b = [s for s in specs if s['how'] == 'concat-prefix']
        self.assertEqual(len(b), 1); self.assertEqual(b[0]['list_pairs'][1], [[5], [7]]); self.assertTrue(b[0]['counted'])
        specs = self.kinds({'cases': cases}, [ident, (['k7'], [[7]] * 4)])
        b = [s for s in specs if s['how'] == 'concat-prefix']
        self.assertTrue(b[0]['owned']); self.assertFalse(b[0]['counted'])

    def test_too_few_points_not_counted_and_duplicates_once(self):
        cases = [{'input': [1], 'output': [2]}, {'input': [2], 'output': [3]}]
        pool = [(X, [[1], [2]]), (['sort', X], [[1], [2]])]       # same values: one spec
        specs = self.kinds({'cases': cases}, pool)
        m = [s for s in specs if s['kind'] == 'map']
        self.assertEqual(len(m), 1); self.assertFalse(m[0]['counted'])   # 2 distinct points < 4
        c = self.S.summarize(specs)
        self.assertEqual(c['counted'], 0)


class TestScore(unittest.TestCase):
    def test_frozen_rule(self):
        import importlib.util                     # by file path: a bare `import score` may get another test's `score`
        spec = importlib.util.spec_from_file_location('askspec_score', ROOT / 'experiments' / 'ASK-SPEC' / 'score.py')
        SC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SC)
        labels = {'solved_with_own_concepts': [f'S0A|S0A:t{i}' for i in range(10)], 'not_solved': [f'S0A|S0A:u{i}' for i in range(10)]}
        summ = [{'id': f'S0A:t{i}', 'counts': {'counted': 1}} for i in range(10)] + \
               [{'id': f'S0A:u{i}', 'counts': {'counted': 1 if i < 4 else 0}} for i in range(10)]
        m = {f'S0A:t{i}': {'own_match': i < 4, 'placebo_match': i < 1} for i in range(10)}
        r = SC.score(summ, labels, m)
        self.assertEqual((r['M1_own_match_share_of_opened'], r['spec_rate_opened'], r['spec_rate_not_opened']), (0.4, 1.0, 0.4))
        self.assertTrue(r['condition_1'] and r['condition_2'] and r['condition_3']); self.assertTrue(r['verdict'].startswith('GO'))
        m2 = {k: dict(v, placebo_match=True) for k, v in m.items()}
        self.assertEqual(SC.score(summ, labels, m2)['verdict'], 'NO-GO')    # placebo matches as often


class TestObservationOnly(unittest.TestCase):
    def test_no_solver_module_imports_specgap(self):
        for f in (ROOT / 'rei').glob('*.py'):
            if f.name == 'specgap.py':
                continue
            self.assertIsNone(re.search(r'\bspecgap\b', f.read_text(encoding='utf-8')), f.name)

    def test_import_changes_nothing(self):
        from rei import solver, work
        before = (solver.Rei.solve, solver.Rei._solve, work.Meter.charge if hasattr(work.Meter, 'charge') else None)
        import importlib
        import rei.specgap
        importlib.reload(rei.specgap)
        after = (solver.Rei.solve, solver.Rei._solve, work.Meter.charge if hasattr(work.Meter, 'charge') else None)
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()
