"""LESSONS-2 trace: the first-failure classes and the one-step-from-done count. No solving."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-2'))
import trace2 as T  # noqa: E402


def step(i, root=False, skip=None, found=True, gate=True, kept=True, ch=0, bare=0, ck=0, kind='outer', size=3):
    t = {'i': i, 'root': root, 'kind': kind, 'size': size, 'children': ch, 'children_bare': bare, 'children_kept': ck,
         'found': found, 'gate': gate, 'kept': kept, 'exact': kept, 'work': 1.0, 'in': 'list', 'out': 'list'}
    if skip:
        t = {'i': i, 'root': root, 'skip': skip, 'children': ch, 'children_bare': bare, 'children_kept': ck}
    return t


class First(unittest.TestCase):
    def test_classes(self):
        r = lambda *tr: {'id': 'a', 'arm': 'VISIBLE', 'acquired': False, 'trace': list(tr)}  # noqa: E731
        self.assertEqual(T.first_failure(r(step(0, skip='bare'), step(1, found=False, kept=False, ch=1, bare=1), step(2, root=True, found=False, kept=False, ch=1)))[0],
                         'not found in the work budget')
        self.assertEqual(T.first_failure(r(step(0, gate=False, kept=False), step(1, root=True, found=False, kept=False, ch=1)))[0],
                         'found, rejected by the gate')
        self.assertEqual(T.first_failure(r(step(0), step(1, root=True, found=False, kept=False, ch=1, ck=1)))[0],
                         'final join failed, all pieces kept')
        self.assertEqual(T.first_failure(r(step(0), step(1, root=True, kept=False, gate=False, ch=1, ck=1)))[0],
                         'final join found, rejected by the gate')
        self.assertEqual(T.first_failure({'acquired': True})[0], 'acquired')

    def test_summary_one_step(self):
        rows = [{'id': 'a', 'arm': 'VISIBLE', 'acquired': False, 'trace': [step(0), step(1, root=True, found=False, kept=False, ch=1, ck=1)]},
                {'id': 'b', 'arm': 'VISIBLE', 'acquired': False, 'trace': [step(0, found=False, kept=False), step(1, root=True, found=False, kept=False, ch=1)]},
                {'id': 'c', 'arm': 'VISIBLE', 'acquired': True, 'trace': [step(0, root=True)]}]
        s = T.summarize(rows)['VISIBLE']
        self.assertEqual(s['one_step_from_done'], 1)
        self.assertEqual(s['first_failure'], {'final join failed, all pieces kept': 1, 'not found in the work budget': 1})
        self.assertEqual(s['all_failed_steps'], {'root not found': 1, 'not found': 1, 'unreachable': 1})


if __name__ == '__main__':
    unittest.main()
