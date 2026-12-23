"""ORACLE-2 (experiments/ORACLE-2): synthetic families only. Resolution, placebo, injection cleanup, and the frozen verdict
on synthetic rows (BUILD / DROP / MIXED, losses, the lesson counts). The solver-level controls are oracle2_check.py."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
X2 = ROOT / 'experiments' / 'ORACLE-2'
sys.path.insert(0, str(X2))


def _rows(out, s, arm, recs):
    d = Path(out) / f'ss_{s}_{arm}'; d.mkdir(parents=True)
    with open(d / 'rows-w0.jsonl', 'w', encoding='utf-8') as f:
        for r in recs:
            f.write(json.dumps(r) + '\n')


def _row(k, found, hid):
    return {'id': k, 'found': found, 'fit': found or None, 'hidden_kernel': hid if found else None,
            'oracle2': {'task_found': True}}


class TestPieces(unittest.TestCase):
    def test_resolve_placebo_alone(self):
        import oracle2 as O
        import oracle2_check as C
        root = str(C.fake_dir())
        fams = O._families(root)
        self.assertEqual(O.resolve(fams, 'X0A:X0-A-L1-01')[0], 'X0')
        self.assertEqual(O.resolve(fams, 'NOPE:x'), (None, None))
        pl, rej = O.placebo(fams, 'X0', ['c1'], 'X0A:X0-A-L0-01')
        self.assertGreaterEqual(rej, 0)
        self.assertNotIn(('Y0', 'c1'), pl)
        al = O.alone_tasks(root)
        self.assertIn('X0A:X0-A-L0-01', al[('X0', 'c1')])


class TestVerdict(unittest.TestCase):
    def _run(self, a, d, b, p):
        import oracle2_check as C
        root = str(C.fake_dir())
        out = tempfile.mkdtemp()
        keys = ['X0A:X0-A-L0-01', 'X0A:X0-A-L1-01', 'X0B:X0-B-L0-01']
        for arm, spec in (('A', a), ('D', d), ('B', b), ('P', p)):
            _rows(out, 'dev592', arm, [_row(k, *spec[i]) for i, k in enumerate(keys)])
        r = subprocess.run([sys.executable, '-I', str(X2 / 'verdict_oracle2.py'), out, root], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        return json.loads((Path(out) / 'verdict.json').read_text(encoding='utf-8')), r.stdout

    def test_build(self):
        v, _ = self._run(a=[(True, True), (False, False), (False, False)], d=[(True, True), (True, True), (True, True)],
                         b=[(True, True)] * 3, p=[(True, True), (False, False), (False, False)])
        self.assertEqual(v['pooled']['U'], 2)
        self.assertEqual(v['verdict'], 'BUILD')

    def test_drop(self):
        v, _ = self._run(a=[(True, True), (False, False), (False, False)], d=[(True, True), (False, False), (False, False)],
                         b=[(True, True)] * 3, p=[(True, True), (False, False), (False, False)])
        self.assertEqual(v['verdict'], 'DROP')

    def test_mixed_placebo_explains_gain_and_losses_counted(self):
        v, out = self._run(a=[(True, True), (False, False), (False, False)], d=[(False, False), (True, True), (True, True)],
                           b=[(True, True)] * 3, p=[(True, True), (True, True), (True, True)])
        self.assertEqual(v['verdict'], 'MIXED')                  # D - P = 0 < 20 % of U
        self.assertEqual(v['pooled']['loss_D'], 1)
        self.assertIn('lesson', v)
        self.assertNotIn('def ', out)                            # no code in the output


if __name__ == '__main__':
    unittest.main()
