"""CURIOSITY (rei/curiosity.py; experiments/CURIOSITY): topics and the graded signal use only what REI can see; the
first check's stop rule computes as frozen."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
X = ['input']


class SignalTest(unittest.TestCase):
    def test_topic_uses_visible_cases_only(self):
        from rei import curiosity as C
        a = {'cases': [{'input': [3, 1, 2], 'output': [1, 2]}, {'input': [5, 4], 'output': [4]}], 'hidden': [{'input': [1], 'output': [9, 9]}]}
        b = {'cases': a['cases']}
        self.assertEqual(C.topic(a), C.topic(b))                                   # hidden cases play no part
        self.assertEqual(C.topic(a), 'list|list|<c|sub|srt')
        self.assertEqual(C.topic({'cases': [{'input': [1, 2], 'output': 3}]}), 'list|int|n/a|new')

    def test_similarity_and_grade(self):
        from rei import curiosity as C
        self.assertEqual(C.similarity([1, 2, 3], [1, 2, 3]), 1.0)
        self.assertAlmostEqual(C.similarity([1, 9, 3], [1, 2, 3]), 2 / 3)
        self.assertAlmostEqual(C.similarity([1, 2], [1, 2, 3, 4]), 0.5)
        self.assertEqual(C.similarity(5, 6), 0.0)
        self.assertEqual(C.grade(True, 0.2), 1.0); self.assertEqual(C.grade(False, 1.0), 0.99)

    def test_partial_on_learned_entries(self):
        from rei import onerei, curiosity as C
        from rei.solver import Rei, language, lib_name
        rei = Rei()
        with language():
            L = onerei.Learner(rei, on=True)
            rei.library = [['reverse', X], ['d_tail', X]]
            L.items = {lib_name(e): {'level': 0, 'kind': 'whole', 'offers': 0, 'uses': 0} for e in rei.library}
            task = {'cases': [{'input': [1, 2, 3], 'output': [3, 2, 9]}, {'input': [4, 5], 'output': [5, 4]}]}
            p, who = C.partial(L, task)
        self.assertAlmostEqual(p, (2 / 3 + 1) / 2, places=5); self.assertEqual(who, lib_name(['reverse', X]))
        L.items = {}
        self.assertEqual(C.partial(L, task), (0.0, None))

    def test_practiced_rule_is_fixed(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('cur_check', ROOT / 'experiments/CURIOSITY/check.py')
        M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
        self.assertEqual(M.practiced('list|list|=|sub'), M.practiced('list|list|=|sub'))
        keys = [f'k{i}' for i in range(200)]
        self.assertTrue(60 < sum(map(M.practiced, keys)) < 140)                      # about half


class StopRuleTest(unittest.TestCase):
    def _run(self, moving):
        rows = []
        for t in range(8):                                                           # 8 practiced topics, 4 rested
            for rnd in range(1, 5):
                for k in range(3):
                    p = 0.1 + (0.2 * rnd if (t < moving and k == 0) else 0.0)
                    rows.append({'shard': 2, 'round': rnd, 'topic': f'T{t}', 'practiced': True, 'id': f'T{t}-{k}',
                                 'solved': False, 'partial': p, 'grade': min(p, 0.99)})
        for t in range(4):
            for rnd in range(1, 5):
                for k in range(3):
                    rows.append({'shard': 2, 'round': rnd, 'topic': f'R{t}', 'practiced': False, 'id': f'R{t}-{k}',
                                 'solved': False, 'partial': 0.1, 'grade': 0.1})
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'rows-s2.jsonl').write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')
            out = subprocess.run([sys.executable, '-I', str(ROOT / 'experiments/CURIOSITY/check_summary.py'), d],
                                 capture_output=True, text=True, check=True).stdout
        return json.loads(out)

    def test_go_when_enough_topics_move(self):
        rep = self._run(moving=3)                                                    # 3 of 8 = 37.5 %
        self.assertEqual(rep['by group']['practiced']['moving'], 3)
        self.assertTrue(all(rep['rule'].values())); self.assertTrue(rep['verdict'].startswith('GO'))

    def test_stop_when_almost_nothing_moves(self):
        rep = self._run(moving=1)                                                    # 1 of 8 = 12.5 %
        self.assertTrue(rep['verdict'].startswith('STOP'))


if __name__ == '__main__':
    unittest.main()
