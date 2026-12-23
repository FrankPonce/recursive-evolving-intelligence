"""TEXTBOOK-DEFAULT's verdict code (experiments/TEXTBOOK-DEFAULT/gate.py) on made-up summaries."""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location('tbd_gate', ROOT / 'experiments/TEXTBOOK-DEFAULT/gate.py'); G = importlib.util.module_from_spec(_s); _s.loader.exec_module(G)


_s = importlib.util.spec_from_file_location('tbd_gate2', ROOT / 'experiments/TEXTBOOK-DEFAULT/gate2.py'); G2 = importlib.util.module_from_spec(_s); _s.loader.exec_module(G2)


def cmp(score, p=0.001, gained=9, lost=0): return {'score': score, 'p': p, 'gained': gained, 'lost': lost, 'more_wrong': 0}


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()): return f(*a)


def results(d, last_first=-3, scores=(30, 28), wall=((10, 9, 11), (11, 12, 10), (10, 10, 10)), life=(2, 1), bad=None, skip=()):
    """the nine parts; wall: solves of today, first, last in the three runs; life: extra right of first, last; bad: (part, check) that fails"""
    arm = {'right': 5, 'wrong': 1, 'wall_s': 9.0, 'median_wall_s': 0.5, 'units_s': 1.0}; sets = {'tasks': 9, 'arms': {a: arm for a in G.ARMS}, 'last against first': cmp(last_first), **{f'{p} against today': cmp(s) for p, s in zip(G.PLACES, scores)}}
    for part in G.PARTS:
        if part in skip: continue
        q = Path(d, part); q.mkdir(); kind, _, name = part.partition('-'); c = {f'{name}: fine': True}; data = {}
        if kind == 'single': c = {'REI_TEXTBOOK=0: same': True, 'the 724, first: rows': True, 'the 724, last: rows': True, 'first, Gate 0: same': True, 'last, Gate 0: same': True}; data['sets'] = {'dev': sets, 'f': sets}
        if kind == 'wall': data['arms'] = {a: {'right': wall[i][int(name) - 1], 'wrong': 0, 'wall_s': 5.0, 'median_wall_s': 1.0, 'longest_s': 10.2} for i, a in enumerate(G.ARMS)}
        if kind == 'life':
            n = 4 + dict(zip(G.PLACES, life)).get(name, 0)
            (q / 'rows.jsonl').write_text(''.join(json.dumps({'key': f'S0-S3_XYZW|0|learn|t{i}|1', 'fit': i < n, 'hidden_ok': i < n, 'units': 1, 'wall_s': 1, 'cpu_s': 1, 'level': 0}) + '\n' for i in range(8)), encoding='utf-8')
        if bad and bad[0] == part: c[bad[1]] = False
        quiet(G.save, q, part, c) if not data else quiet(lambda: G.save(q, part, c, **data))


class TestGate(unittest.TestCase):
    def verdict(self, **k):
        with tempfile.TemporaryDirectory() as d:
            results(d, **k); rc = quiet(G.final, d); return rc, json.loads(Path(d, 'verdict.json').read_text(encoding='utf-8'))

    def chosen(self, **k): _, v = self.verdict(**k); return v['order'][0], v['single_shot'], v['lifelong']

    def test_the_rule(self):
        self.assertEqual(self.verdict()[0], 0); self.assertEqual(self.chosen(), ('first', 'first', 'first'))
        self.assertEqual(self.chosen(last_first=1), ('last', 'last', 'last'))
        self.assertEqual(self.chosen(life=(0, 1)), ('first', 'first', 'off'))
        slow = ((10, 9, 11), (9, 12, 9), (10, 10, 10))
        self.assertEqual(self.chosen(wall=slow), ('first', 'last', 'last')); self.assertEqual(self.chosen(wall=slow, scores=(30, 0)), ('first', 'off', 'off'))
        self.assertEqual(self.chosen(wall=((10, 9, 11), (9, 9, 9), (9, 9, 12))), ('first', 'off', 'off'))
        self.assertEqual(self.chosen(scores=(0, 28)), ('first', 'off', 'off'))           # the fallback is for the clock alone

    def test_whose_check_failed(self):
        for part, check, now in (('single', 'last, Gate 0: x', 'first'), ('single', 'the 724, last: x', 'first'), ('unit-last', 'last: x', 'first'), ('life-last', 'x', 'first'), ('single', 'first, Gate 0: x', 'off'),
                                 ('single', 'REI_TEXTBOOK=0: x', 'off'), ('unit-first', 'first: x', 'off'), ('wall-2', 'today: x', 'off')):
            rc, v = self.verdict(bad=(part, check)); self.assertEqual((rc, v['single_shot']), (1, now), (part, check))

    def test_a_part_is_missing(self):
        rc, v = self.verdict(skip=('wall-2',)); self.assertEqual(rc, 1); self.assertIn('no verdict: wall-2 missing', v['verdict']); self.assertNotIn('single_shot', v)

    def test_second_run(self):
        """gate2.py: rule 1 names the candidate; then its own checks, its score and its unit suites decide, with no fallback"""
        def verdict(**k):
            with tempfile.TemporaryDirectory() as d:
                results(d, **k); rc = quiet(G2.main, d); f = Path(d, 'verdict.json'); return rc, json.loads(f.read_text(encoding='utf-8')) if f.exists() else None
        skip = ('life-today', 'life-first', 'life-last', 'wall-1', 'wall-2', 'wall-3')
        for k, want in (({}, ('first', 0)), ({'last_first': 0}, ('first', 0)), ({'last_first': 1}, ('last', 0)), ({'scores': (0, 28)}, ('first', 1)), ({'last_first': 1, 'scores': (30, 0)}, ('last', 1)),
                        ({'bad': ('unit-last', 'last: x')}, ('first', 0)), ({'bad': ('single', 'the 724, last: x')}, ('first', 0)), ({'bad': ('single', 'first, Gate 0: x')}, ('first', 1)),
                        ({'bad': ('single', 'REI_TEXTBOOK=0: x')}, ('first', 1))):
            rc, v = verdict(skip=skip, **k); self.assertEqual((v['candidate'], rc), want, k)
        with tempfile.TemporaryDirectory() as d:
            results(d, skip=skip); f = Path(d, 'unit-first', 'summary.json'); s = json.loads(f.read_text(encoding='utf-8')); s['checks'] = {'first: x': False}; s['failing'] = ['tests/test_x.py']; f.write_text(json.dumps(s), encoding='utf-8')
            self.assertEqual(quiet(G2.main, d), 1); self.assertIn('test_x', Path(d, 'verdict.json').read_text(encoding='utf-8'))
        self.assertEqual(verdict(skip=(*skip, 'unit-last')), (1, None))

    def test_flip(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'rei').mkdir(); f = Path(d, 'rei/defaults.py'); f.write_text(f'a\n{G.LINE}\nb\n', encoding='utf-8')
            self.assertEqual(G.flip(d, 'first', 'off'), 0); self.assertIn("{'single-shot': 'first', 'lifelong': ''}", f.read_text(encoding='utf-8')); self.assertEqual(quiet(G.flip, d, 'last', 'last'), 1)


if __name__ == '__main__':
    unittest.main()
