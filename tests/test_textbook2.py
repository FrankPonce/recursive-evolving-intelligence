"""TEXTBOOK-2 (experiments/TEXTBOOK-2): the helpers and the rule on made-up rows and made-up session files."""
import contextlib
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location('textbook2_confirm', ROOT / 'experiments' / 'TEXTBOOK-2' / 'confirm.py'); C = importlib.util.module_from_spec(_s); _s.loader.exec_module(C)


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as t: return f(*a), t.getvalue()


def setUpModule():
    """these tests compare an experiment's harness with REI without the textbook, whatever her default is"""
    from rei import defaults
    p = mock.patch.object(defaults, 'TEXTBOOK_DEFAULT', {'single-shot': '', 'lifelong': ''}); p.start(); unittest.addModuleCleanup(p.stop)


class TestTextbook2(unittest.TestCase):
    def test_textbook_and_picker_are_textbook1s(self):                               # C.code also pins the solver of its own run, which has moved on
        for f, h in C.FILES.items(): self.assertEqual(C.sha(ROOT / 'experiments' / 'TEXTBOOK-1' / f), h)

    def test_stage(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); (d / 'fam' / 'F').mkdir(parents=True); io_ = {}
            for s in C.IO:
                b = json.dumps({'tasks': [{'id': f'{s}-{i}', 'cases': [{'input': [i], 'output': [i]}], 'hidden': []} for i in range(74)]}).encode()
                (d / 'fam' / 'F' / f'{s}-io.json').write_bytes(b); io_[s] = hashlib.sha256(b).hexdigest()[:16]
            self.assertEqual(quiet(C.stage, d / 'fam', d / 'x')[0], 1)                 # not the recorded files
            with mock.patch.object(C, 'IO', io_):
                rc, t = quiet(C.stage, d / 'fam', d / 'all'); self.assertEqual((rc, t), (0, 'tasks: 1184 from 16 sessions, 296 to repeat\n'))
                self.assertEqual(quiet(C.stage, d / 'fam', d / 'few', 32)[0], 0); self.assertEqual(len((d / 'few' / 'all.jsonl').read_text().splitlines()), 32)

    def test_strip_and_same(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            for n, extra in (('A', 'x'), ('B', 'x'), ('D', 'y')):
                (d / n).mkdir(); rows = [{'id': 'F0A:1', 'fit': True, 'hidden_kernel': True, 'wall_s': len(n), 'program': json.dumps(['d_tb_unique', ['input']]), 'via': extra, 'textbook': {'offered': 6, 'picker_visits': 9, 'names': ['unique']}},
                                         {'id': 'F0A:2', 'error': 'ValueError: [1, 2, 3]'}]
                (d / n / 'rows-w0.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
            self.assertEqual(quiet(C.strip, d, 'A', d)[0], 0); t = (d / 'A.jsonl').read_text(encoding='utf-8')
            for secret in ('unique', 'program', '[1', 'via'): self.assertNotIn(secret, t)
            self.assertTrue(json.loads(t.splitlines()[0])['uses_function'])
            self.assertEqual((quiet(C.same, d, 'A', 'B')[0], quiet(C.same, d, 'A', 'D')[0]), (0, 1))

    def test_the_rule(self):
        def r(score, gained, lost): return {'score': score, 'p': C.V.sign_p(gained, lost), 'gained': gained, 'lost': lost, 'more_wrong': (gained - lost - score) // 2}
        self.assertEqual([C.decide(r(*x), pl) for x, pl in (((5, 5, 0), 4), ((5, 5, 0), 5), ((4, 4, 0), 0), ((0, 8, 0), -9))], ['CONFIRMED', 'NOT ABOVE PLACEBO', 'PROMISING', 'NO GAIN'])
        self.assertTrue(C.elsewhere(r(20, 25, 5))[0]); self.assertFalse(C.elsewhere(r(-1, 0, 1))[0])
        self.assertFalse(C.elsewhere(r(-6, 1, 7))[0]); self.assertEqual(C.flip_p([1] * 8), 1 / 256)

    def test_final(self):
        ids = [f'F{f}A:{i}' for f in range(8) for i in range(10)]
        def run(pick, smoke=False, equal=True, drop=0):
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / 'checks.json').write_text(json.dumps({'tasks': len(ids), 'repeat_equal': equal}), encoding='utf-8')
                for a, good in (('BASE', ids[:5]), ('PICK6', pick), ('PLACEBO', ids[1:5])):
                    (Path(d) / f'{a}.jsonl').write_text(''.join(json.dumps({'id': i, 'fit': i in good, 'hidden_kernel': i in good, 'offered': 6 * (a != 'BASE'), 'uses_function': a != 'BASE', 'units': 10 ** 11, 'wall_s': 1.0}) + '\n' for i in ids[drop if a == 'PICK6' else 0:]), encoding='utf-8')
                (rc, t) = quiet(C.final, d, smoke); return rc, json.loads((Path(d) / 'verdict.json').read_text(encoding='utf-8')), t
        rc, v, t = run(ids[:5] + ids[10:80:3]); self.assertEqual((rc, v['word'], v['sm55_block_lifted'], v['arms']['PICK6']['positive_families']), (0, 'CONFIRMED', True, 7)); self.assertIn('no longer blocks', t)
        rows = [x for x in t.splitlines() if x.startswith('| ')]; self.assertEqual({x.count('|') for x in rows[:4]}, {20})
        self.assertIsNone(run(ids[:40], smoke=True)[1]['word'])
        for bad in ({'equal': False}, {'drop': 1}): rc, v, _ = run(ids[:40], **bad); self.assertEqual((rc, v['word']), (1, None))


if __name__ == '__main__':
    unittest.main()
