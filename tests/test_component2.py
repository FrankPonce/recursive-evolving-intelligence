"""COMPONENT-2 (experiments/COMPONENT-2/): the material reaches comp1.chain as COMPOUND-1's full lesson with nothing held, and the rule. Made-up concepts only."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in ('COMPOUND-1', 'COMPONENT-2'): sys.path.insert(0, str(ROOT / 'experiments' / p))
import comp2 as C  # noqa: E402


class SameLessonTest(unittest.TestCase):
    def test_seeded_h_equals_compound_1s_full_lesson_with_nothing_held(self):
        import compound as X
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'store').mkdir(); o = {'material': 'toys', 'out': d, 'procedure': 'seeded-h', 'secs': 2.0, 'relearn': 1.0, 'places': 6, 'pair': {}}
            theirs = [X.job(('B', i, 'NONE-FULL', o)) for i in ('P-B1', 'Q-B1')] + [X.job(('A', 'P-A1', 'A', o))]; ours = [C.job(('toys', i, C.H, 2.0, 1.0)) for i in ('P-B1', 'Q-B1', 'P-A1')]
            self.assertTrue(all('error' not in r for r in theirs + ours), (theirs, ours)); (Path(d) / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in ours), encoding='utf-8'); (Path(d) / 'cp.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in theirs), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()): r = C.identity(d, Path(d) / 'cp.jsonl')
        self.assertEqual((r['compared'], r['of these equal'] + r['of those equal'], r['different']), (3, 3, [])); self.assertGreater(C.asked(ours[0]), 1)

    def test_the_piece_first_arm_runs_its_stage_and_the_control_gets_no_lesson(self):
        p = C.job(('toys', 'P-B1', C.P, 2.0, 1.0)); n = C.job(('toys', 'P-B1', C.NO, 2.0, 1.0)); self.assertNotIn('error', p); self.assertNotIn('error', n)
        self.assertGreater(p['pre_pieces'], 0); self.assertEqual((n['arm'], C.asked(n), p['batch'], p['uses_a'], p['domain']), (C.NO, 0, 'B', True, 'P'))


class RuleTest(unittest.TestCase):
    def rows(self, wins, losses, wrong=0, n=20):
        out = []
        for i in range(n):
            for x in (C.H, C.P, C.NO):
                out.append({'id': f'B{i:02}', 'arm': x, 'batch': 'B', 'domain': f'D{i // 4}', 'earlier': False, 'uses_a': i % 4 > 0, 'types_fallback': 0, 'backend': 'native3', 'work': 1.0, 'taught_outer': 3 if x != C.NO else 0,
                            'acquired': (x == C.P and i < wins) or (x == C.H and wins <= i < wins + losses), 'kept_wrong_concept': x == C.P and n - wrong <= i})
        return out + [{**r, 'id': 'A' + r['id'], 'batch': 'A', 'acquired': r['arm'] == C.P} for r in out if r['id'] < 'B08']

    def verdict(self, rows):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            (Path(d) / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8'); return C.verdict(d)

    def test_batch_b_alone_decides(self):
        go = self.verdict(self.rows(5, 0)); self.assertEqual((go['verdict'], go['batch B (the rule)']['wins'], go['beside it']['batch A']['wins']), ('GO', 5, 8))
        self.assertEqual(go['beside it']['batch B, domain as the unit']['domains_up'], 2)
        self.assertEqual([self.verdict(self.rows(*x))['verdict'] for x in ((4, 0), (0, 0), (2, 3), (5, 0, 3))], ['PROMISING', 'DROP', 'DROP', 'DROP'])      # batch A's eight wins change none of them
        r = self.rows(5, 0); r[0]['error'] = 'X'; self.assertEqual(self.verdict(r)['verdict'], 'INVALID'); self.assertEqual(self.verdict(self.rows(5, 0)[1:])['verdict'], 'INVALID')


class FrozenCodeTest(unittest.TestCase):
    def test_the_procedure_is_the_one_component_1_measured(self):
        """rei/lessons.py and the chain as at 1286aa7 (run co2), byte for byte. Changed after the run: once the files in the
        tree have moved on (a later default), the recorded hashes are checked against that commit; without its history
        the test fails, so a replay from an archive still needs the frozen tree (11bd13c)."""
        import hashlib
        import subprocess
        want = json.loads((ROOT / 'experiments' / 'COMPONENT-2' / 'procedure.sha256.json').read_text(encoding='utf-8'))
        have = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in want}
        if have != want and (ROOT / 'experiments' / 'COMPONENT-2' / 'RESULT.md').exists():
            for f in want:
                commit = '1286aa7' if subprocess.run(['git', 'cat-file', '-e', f'1286aa7:{f}'], cwd=ROOT, capture_output=True).returncode == 0 else '11bd13c'
                blob = subprocess.run(['git', 'show', f'{commit}:{f}'], cwd=ROOT, capture_output=True).stdout
                have[f] = hashlib.sha256(blob).hexdigest()
        self.assertEqual(have, want)


if __name__ == '__main__':
    unittest.main()
