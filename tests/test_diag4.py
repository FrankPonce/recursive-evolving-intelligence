"""LESSONS-3 diagnosis 4: case statistics and target selection. No solving."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-3'))
import diag4 as D4  # noqa: E402


class Stats(unittest.TestCase):
    def test_bool_cases_and_shift(self):
        vis = [{'input': [1, 2], 'output': True}, {'input': [3, 4], 'output': True}, {'input': [5, 1], 'output': False}]
        gate = [{'input': [], 'output': False}, {'input': [9, 9, 9, 9], 'output': True}, {'input': [-7], 'output': False}]
        s = D4.case_stats(vis, gate, [])
        self.assertEqual((s['true'], s['false'], s['distinct_outputs']), (2, 1, 2))
        self.assertEqual(s['gate_len_outside'], 3)
        self.assertTrue(s['empty_in_gate_not_visible'])
        self.assertEqual(s['gate_inputs_outside_range'], 2)          # 9 and -7 lie outside 1..5

    def test_targets(self):
        step = lambda i, **k: dict({'i': i, 'root': False, 'kind': 'element', 'size': 4, 'children': 0, 'children_bare': 0,  # noqa: E731
                                    'children_kept': 0, 'found': True, 'gate': True, 'kept': True}, **k)
        rows = [{'id': 'a', 'arm': 'SEEDED+H', 'acquired': False,
                 'trace': [{'i': 0, 'skip': 'bare', 'children': 0, 'children_bare': 0, 'children_kept': 0, 'root': False},
                           step(1), step(2, gate=False, kept=False), step(3, root=True, found=False, kept=False, children=1)]}]
        self.assertEqual(D4.targets(rows), [('a', 1, 'found, rejected by the gate')])


if __name__ == '__main__':
    unittest.main()
