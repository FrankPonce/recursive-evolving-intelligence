"""COMPONENT-1: stage 1's grammar check and one toy step; stage 2's three arms end to end on a toy (small budgets; real
solves)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'experiments' / 'COMPONENT-1'))
import comp1 as C1  # noqa: E402
import comp1_static as CS  # noqa: E402
import diag6 as D6  # noqa: E402
import killtest as KT  # noqa: E402

X = ['input']
H = {'h_map', 'h_filter'}
T4 = ['sum', ['h_map', ['add', ['d_mul', X, X], ['d_k1', X]], ['delta', X]]]
TOYS = str(ROOT / 'experiments' / 'LESSONS-3' / 'toys')


class Grammar(unittest.TestCase):
    def test_sizes_and_membership(self):
        fo = {'sum', 'delta', 'add'}
        self.assertEqual(CS.grammar_size(['h_map', [D6.PIECE, 1], ['delta', X]], fo, H), (True, 3))
        self.assertEqual(CS.grammar_size(['add', ['sum', X], ['lit', 3]], fo, H), (True, 3))
        self.assertEqual(CS.grammar_size(['add', ['sum', X], ['lit', 12]], fo, H)[0], False)       # not a digit
        self.assertEqual(CS.grammar_size(['h_map', ['add', [D6.PIECE, 1], X], X], fo, H)[0], False)  # body not a piece


class Toys(unittest.TestCase):
    def test_static_job_on_a_toy_step(self):
        steps = KT.cut(T4, H); paths = [s['path'] for s in steps]
        i, body = paths.index((1,)), paths.index((1, 1))
        r = CS.job((TOYS, 'T4', i, 'not_found', {body: 'kept'}))
        self.assertNotIn('error', r, r.get('error'))
        self.assertTrue(r['grammar_ok']); self.assertEqual(r['size'], 3)
        self.assertTrue(r['inside']); self.assertTrue(r['found']); self.assertTrue(r['exact'])

    def test_three_arms_on_a_toy(self):
        import lessons3 as L3
        saved = (L3.SECS, L3.RELEARN)
        L3.SECS, L3.RELEARN = 2.0, 1.0
        try:
            rows = [C1.chain((TOYS, 'T4', arm, 2.0, 1.0)) for arm in C1.ARMS]
        finally:
            L3.SECS, L3.RELEARN = saved
        for r in rows:
            self.assertNotIn('error', r, r.get('error'))
            self.assertTrue(r['steps'])
            self.assertTrue(all('via' in s for s in r['steps']))
        base, pieces, level3 = rows
        self.assertEqual(base.get('pre_pieces', 0), 0)
        self.assertGreater(pieces.get('pre_pieces', 0), 0)
        self.assertGreater(level3.get('pre_level3', 0), 0)


def _static_row(cid, step, group, inside, size, done=4):
    return {'id': cid, 'step': step, 'group': group, 'kept_children': 2, 'grammar_ok': size is not None, 'size': size,
            'level_done': done, 'candidates': 100, 'work': 1.5, 'found': inside, 'exact': inside, 'inside': inside}


def _chain_row(cid, arm, acquired, steps):
    return {'id': cid, 'arm': arm, 'acquired': acquired, 'kept_wrong_concept': False, 'work': 3.0, 'store_failed': 0,
            'pre_pieces': 1 if arm != 'SEEDED+H' else 0, 'pre_pieces_found': 1 if arm != 'SEEDED+H' else 0,
            'pre_level3': 1 if arm.endswith('LEVEL3') else 0, 'steps': steps}


def _step(i, kept, exact, via, pre=None, found=False):
    return {'i': i, 'kept': kept, 'gate': kept, 'exact': exact, 'via': via, 'pre': pre, 'pre_found': found}


class Writing(unittest.TestCase):
    """co1 stopped in stage 1's writing (a tuple-keyed Counter reached json.dumps): summaries and files on made-up rows."""

    def test_stage1_summary_and_files(self):
        import json, tempfile, contextlib, io
        rows = [_static_row('M02', 3, 'not_found', True, 4), _static_row('M01', 1, 'gate_rejected', False, None),
                _static_row('M01', 2, 'not_found', True, 3, done=3)]
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            s = CS.write_outputs(Path(d), rows)
            json.dumps(s)
            back = json.loads((Path(d) / 'static-summary.json').read_text(encoding='utf-8'))
            self.assertEqual(json.loads((Path(d) / 'targets.json').read_text(encoding='utf-8')),
                             [{'id': 'M01', 'step': 1}, {'id': 'M01', 'step': 2}, {'id': 'M02', 'step': 3}])
            self.assertEqual(len((Path(d) / 'static.jsonl').read_text(encoding='utf-8').splitlines()), 3)
        self.assertEqual(back['status'], 'measured'); self.assertEqual(back['inside'], 2)
        self.assertEqual(back['by_group'], {'gate_rejected:outside': 1, 'not_found:inside': 2})
        self.assertEqual(back['kill1'], 'KILLED')                  # 2 of 3 inside is below 12
        err = CS.summarize(rows + [{'id': 'M03', 'step': 0, 'group': 'not_found', 'error': 'KeyError at x.py:1'}])
        self.assertEqual(err['status'], 'NO MEASUREMENT'); json.dumps(err)

    def test_stage2_summary_and_files(self):
        import json, tempfile, contextlib, io
        rows = []
        for cid, acq in (('M01', (False, True, True)), ('M02', (True, True, False))):
            for arm, a in zip(C1.ARMS, acq):
                pre = 'pieces' if arm != 'SEEDED+H' else None
                rows.append(_chain_row(cid, arm, a, [_step(0, True, True, 'enumerate'),
                                                     _step(1, a, a, pre or 'bidir', pre, bool(pre))]))
        targets = [{'id': 'M01', 'step': 1}, {'id': 'M02', 'step': 1}]
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            s = C1.write_outputs(Path(d), rows, targets)
            json.dumps(s)
            back = json.loads((Path(d) / 'summary.json').read_text(encoding='utf-8'))
            self.assertEqual(len((Path(d) / 'rows.jsonl').read_text(encoding='utf-8').splitlines()), 6)
        self.assertEqual(back['b_vs_a']['wins'], 1); self.assertEqual(back['b_vs_a']['losses'], 0)
        self.assertEqual(back['kill2_b']['targets_seen'], 2); self.assertEqual(back['kill2_b']['targets_kept_exact'], 2)
        self.assertTrue(back['kill2_b']['killed'])                 # 2 of the targets kept and exact is below 6
        self.assertEqual(back['SEEDED+H+PIECES']['via_kept'], {'enumerate': 2, 'pieces': 2})

    def test_stage1_toy_run_from_the_command_line(self):
        """What the smoke now runs: comp1_static.py run --toy, its exit code and its three files."""
        import json, subprocess, tempfile
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, str(ROOT / 'experiments' / 'COMPONENT-1' / 'comp1_static.py'), 'run',
                                '--material', TOYS, '--out', d, '--workers', '1', '--toy'],
                               capture_output=True, text=True, cwd=str(ROOT), timeout=600)
            self.assertEqual(r.returncode, 0, r.stdout[-500:] + r.stderr[-1500:])
            s = json.loads((Path(d) / 'static-summary.json').read_text(encoding='utf-8'))
            self.assertEqual(json.loads((Path(d) / 'targets.json').read_text(encoding='utf-8'))[0]['id'], 'T4')
        self.assertEqual(s['status'], 'measured'); self.assertEqual(s['inside'], 1)


if __name__ == '__main__':
    unittest.main()
