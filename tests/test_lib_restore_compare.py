"""LIB-RESTORE compare.py: clock fields ignored, changed rows and the paired net by distinct task. No solving."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'LIB-RESTORE'))
import compare as C  # noqa: E402


def write(d, name, rows):
    Path(d, name).write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')


class Compare(unittest.TestCase):
    def test_single_ignores_clock(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            write(a, 'rows-w0.jsonl', [{'arm': 'X', 'id': 't1', 'fit': True, 'wall_s': 1.0}])
            write(b, 'rows-w0.jsonl', [{'arm': 'X', 'id': 't1', 'fit': True, 'wall_s': 9.0}])
            self.assertTrue(C.single(a, b)['identical'])
            write(b, 'rows-w0.jsonl', [{'arm': 'X', 'id': 't1', 'fit': False, 'wall_s': 9.0}])
            self.assertFalse(C.single(a, b)['identical'])

    def test_life_net_by_task(self):
        s = lambda t, ok, fit=True: {'kind': 'solve', 'task_id': t, 'hidden_ok': ok, 'visible_fit': fit, 'cpu_s': 1}  # noqa: E731
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            write(a, 'ONE__S.jsonl', [s('t1', False), s('t2', True), s('t3', False, False), {'kind': 'session', 'wall_s': 3}])
            write(b, 'ONE__S.jsonl', [s('t1', True), s('t2', True), s('t3', False, True), {'kind': 'session', 'wall_s': 5}])
            r = C.life(a, b)
            self.assertEqual((r['changed_rows'], r['wins'], r['losses'], r['extra_wrong_tasks'], r['net']), (2, 1, 0, 0, 1))   # t1's wrong fell, t3's rose

    def test_gate(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            write(a, 'ONE__S0-S3_XYZW.jsonl', [{'kind': 'solve', 'x': 1, 'wall_s': 1}])
            write(b, 'ONE__S0-S3_XYZW.jsonl', [{'kind': 'solve', 'x': 1, 'wall_s': 2}])
            self.assertTrue(C.gate(a, b, 'S0-S3:XYZW')['identical'])


if __name__ == '__main__':
    unittest.main()
