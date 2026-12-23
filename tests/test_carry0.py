"""CARRY-0's runner on made-up tasks (small budgets): rows hold ids, flags and counts only; the summary and files are written."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'experiments' / 'CARRY-0'))
import carry0 as C0  # noqa: E402


def _task(i, f):
    xs = [[3, 1, 2], [5, 4, 4, 9], [7, 0, 6, 2, 8], [1, 2], [9, 9, 1, 3], [4, 6, 2, 0, 1, 5], [8, 3], [2, 7, 5, 1]]
    cs = [{'input': x, 'output': f(x)} for x in xs]
    return {'id': f'T{i}', 'cases': cs[:6], 'hidden': cs[6:]}


TASKS = [_task(0, lambda x: sorted(x)[::-1]), _task(1, lambda x: sum(sorted(x)[1:])), _task(2, lambda x: [v * 3 + 1 for v in x])]
TARGETS = [{'id': 'T0', 'line': 'no_answer', 'LAST': 'none'}, {'id': 'T1', 'line': 'no_answer', 'LAST': 'right'},
           {'id': 'T2', 'line': 'wrong', 'LAST': 'wrong'}]


class Runner(unittest.TestCase):
    def test_jobs_summary_and_files(self):
        rows = [C0.job((t, x['line'], (0.2,))) for t, x in zip(TASKS, TARGETS)]
        for r in rows:
            self.assertNotIn('error', r, r.get('error'))
            self.assertEqual(len(r['settings']), 2)                       # one budget, fix off and on
            text = json.dumps(r)
            for t in TASKS:
                self.assertNotIn(json.dumps(t['cases'][0]['input']), text)    # no inputs in a row
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            s = C0.write_outputs(Path(d), rows, TARGETS, (0.2,))
            back = json.loads((Path(d) / 'summary.json').read_text(encoding='utf-8'))
        self.assertEqual(back['tasks'], 3); self.assertEqual(back['by_line'], {'no_answer': 2, 'wrong': 1})
        self.assertIn(back['kill']['verdict'], ('PASSED', 'NOT WORTH BUILDING FOR SINGLE SHOT'))
        self.assertIn('budget 0.2 s, measured', s); self.assertIn('budget 0.2 s, fix', s)

    def test_targets_file(self):
        t = json.loads((ROOT / 'experiments' / 'CARRY-0' / 'targets.json').read_text(encoding='utf-8'))
        lines = [x['line'] for x in t['tasks']]
        self.assertEqual(lines.count('no_answer'), 404); self.assertEqual(lines.count('wrong'), 13)
        self.assertEqual(set(t['tasks'][0]), {'id', 'line', 'PICK6', 'LAST', 'BASE'})


if __name__ == '__main__':
    unittest.main()
