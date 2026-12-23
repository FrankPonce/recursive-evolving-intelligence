"""TEXTBOOK-3 (experiments/TEXTBOOK-3/check.py): the helpers and the rule on made-up rows."""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location('textbook3_check', ROOT / 'experiments' / 'TEXTBOOK-3' / 'check.py'); C = importlib.util.module_from_spec(_s); _s.loader.exec_module(C)
IDS = [f'F0A:{i}' for i in range(40)]
CALL = json.dumps(['reverse', ['d_tb_window_sums_k3', ['input']]])


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as t: return f(*a), t.getvalue()


def row(i, ok=None, ran=False, start=8.0, **more):
    return {'id': i, 'found': ok is not None, 'fit': ok is not None, 'hidden_kernel': ok, 'via': 'deduce' if ok is not None else None, 'units': 9 * 10 ** 11, 'wall_s': 1.0, 'program': CALL if ran and ok is not None else 'null',
            'scheduler': {'reserve': 2.0 * ran}, 'textbook': {'ran': ran, 'offered': 6 * ran, 'picker_visits': 9, 'start_s': start, 'names': ['unique', 'window_sums k=3']}, **more}


def put(d, name, rows):
    (Path(d) / name).mkdir(parents=True); (Path(d) / name / 'rows-w0.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')


class TestCheck(unittest.TestCase):
    def test_code(self): self.assertEqual(quiet(C.code)[0], 0)

    def test_identity(self):
        def run(base, last):
            with tempfile.TemporaryDirectory() as d:
                put(d, 'BASE', base); put(d, 'LAST', last); return quiet(C.identity, d, 'BASE', 'LAST', 8.0)[0]
        none = row('b'); turn = row('b', True, ran=True)
        self.assertEqual(run([row('a', True), none], [row('a', True), turn]), 0)
        self.assertEqual(run([row('a', True), none], [row('a', True, units=1), turn]), 1)            # an ordinary answer changed
        self.assertEqual(run([row('b', True)], [turn]), 0)                                          # a late answer, lost to the 8 s
        self.assertEqual(run([row('b', True, units=7 * 10 ** 11)], [turn]), 1)                      # not late
        self.assertEqual(run([row('b', True)], [row('b', True, ran=True, start=5.0)]), 1)            # the stages had ended: they should have found it
        self.assertEqual(run([row('b', True, via='neuro_c2')], [row('b', True, ran=True, start=5.0)]), 0)
        self.assertEqual(run([row('a')], []), 1)

    def test_strip(self):
        with tempfile.TemporaryDirectory() as d:
            put(d, 'LAST', [row('F0A:0', True, ran=True), row('F0A:1', error='ValueError: [1, 2, 3]')]); t = Path(d) / 'tasks.jsonl'
            t.write_text(''.join(json.dumps({'id': f'F0A:{i}', 'cases': [{'input': [1, 2], 'output': [7, 8, 9]}] * 4}) + '\n' for i in range(2)), encoding='utf-8')
            self.assertEqual(quiet(C.strip, d, t, 'LAST', Path(d) / 'out')[0], 0); text = (Path(d) / 'out' / 'LAST.jsonl').read_text(encoding='utf-8'); r = json.loads(text.splitlines()[0])
            for secret in ('window', 'unique', 'program', '[1', '[7'): self.assertNotIn(secret, text)
            self.assertEqual([r[k] for k in ('cases', 'out_values', 'distinct_outputs', 'size', 'functions', 'fixed_k', 'rank', 'uses_function')], [4, 12, 1, 3, 1, True, 1, True])

    def test_the_rule(self):
        def c(score, gained, lost): return {'score': score, 'p': C.V.sign_p(gained, lost)}
        self.assertEqual([C.decide(c(*a), c(b, 0, 0))[0] for a, b in (((9, 9, 0), 1), ((9, 9, 0), 0), ((4, 4, 0), 5), ((0, 9, 0), 5))], ['LAST IS THE CANDIDATE', 'PICK6 STAYS THE CANDIDATE', 'LAST ENDS', 'LAST ENDS'])
        self.assertTrue(C.warning(c(0, 0, 0)).startswith('WARNING')); self.assertEqual(C.warning(c(1, 1, 0)), 'no warning from F')

    def test_speed(self):
        rows = {'BASE': {1: {'wall_s': 10.0}}, **{a: {1: {'wall_s': 20.0, 'times': {'picker': 1.0, 'stage': 6.0, 'functions': f, 'calls': 100000}}} for a, f in (('PICK6', 4.0), ('LAST', 1.0))}}
        s = C.speed(rows, {'per_call_us': 5.0}); self.assertEqual([(s[a]['operators_share'], s[a]['rust'], s[a]['rest_s']) for a in ('PICK6', 'LAST')], [(0.45, True, 4.5), (0.15, False, 7.5)])

    def test_final(self):
        def run(last, pick, smoke=False, **bad):
            with tempfile.TemporaryDirectory() as d:
                d = Path(d); q = {'tasks': len(IDS), 'identity': True, 'repeat': True, **bad}
                (d / 'checks.json').write_text(json.dumps({'dev': q, 'f': q}), encoding='utf-8'); (d / 'handover.json').write_text('{"per_call_us": 1.0}', encoding='utf-8')
                for s in ('dev', 'f', 'timed'):
                    (d / s).mkdir()
                    for a, good in (('BASE', IDS[:6]), ('PICK6', pick), ('LAST', last)):
                        (d / s / f'{a}.jsonl').write_text(''.join(json.dumps({'id': i, 'fit': i in good, 'hidden_kernel': i in good, 'via': 'deduce', 'units': 10 ** 11, 'wall_s': 1.0 + (a != 'BASE'), 'uses_function': i in good and i not in IDS[:6], 'cases': 8,
                                                                         'out_values': 40, 'distinct_outputs': 8, 'size': 3, 'functions': 1, 'fixed_k': False, 'rank': 0, 'behaviors': 1}) + '\n' for i in IDS), encoding='utf-8')
                (rc, t) = quiet(C.final, d, smoke); return rc, json.loads((d / 'verdict.json').read_text(encoding='utf-8')), t
        rc, v, t = run(IDS[1:20], IDS[:15]); self.assertEqual((rc, v['word'], v['f']), (0, 'LAST IS THE CANDIDATE', 'no warning from F')); self.assertIn('BASE answers LAST lost: 1: deduce by 1.0 s, now none', t)
        self.assertEqual(v['sets']['dev']['by_property']['LAST']['cases above 7'], {'right': 14, 'wrong': 0})
        self.assertEqual(run(IDS[:15], IDS[:20])[1]['word'], 'PICK6 STAYS THE CANDIDATE'); self.assertIsNone(run(IDS, IDS, smoke=True)[1]['word'])
        for bad in ({'identity': False}, {'repeat': False}, {'tasks': 41}): rc, v, _ = run(IDS, IDS[:9], **bad); self.assertEqual((rc, v['word']), (1, None))


if __name__ == '__main__':
    unittest.main()
