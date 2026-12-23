"""STEPPING-STONES: every subcommand (witness, alone, lessons, exam, summary) starts and finishes in a FRESH process
(no path set by the test runner), on a tiny material in the custodian's file layout (concepts.json, concepts.py with
draw / draw_hidden by id returning tuples, witnesses.json with 'witnesses', a constant as ['lit', n]) and a tiny
development set. Sealed or custodian material is never used here."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STONES = ROOT / 'experiments' / 'STEPPING-STONES' / 'stones.py'

CONCEPTS_PY = r'''
import random
def _f(i, x):
    if i in ('C1',): return sum(x[::-1]) + 1
    if i in ('C1.p1',): return x[::-1]
    if i in ('C1.q1',): return list(x)
    if i in ('C1.t1',): return sum(x[::-1]) + 1 + len(x)
    if i in ('C1.t2',): return sum(sorted(x)[::-1]) + 1
    raise KeyError(i)
def draw(i, rng):
    out, seen = [], set()
    while len(out) < 8:
        x = [rng.randint(0, 9) for _ in range(rng.randint(1, 6))]
        if repr(x) not in seen: seen.add(repr(x)); out.append((x, _f(i, x)))
    return out
def draw_hidden(i, rng, n=32, exclude=()):
    ex = {repr(x) for x in exclude}; out = []
    while len(out) < n:
        wide = len(out) >= n // 4
        x = [rng.randint(-30, 60) for _ in range(rng.randint(0, 12))] if wide else [rng.randint(0, 9) for _ in range(rng.randint(1, 6))]
        if repr(x) in ex: continue
        ex.add(repr(x)); out.append((x, _f(i, x), 'wide' if wide else 'as shown'))
    return out
'''
CONCEPTS = {'concepts': [{'id': 'C1', 'group': 'long', 'types': ['Seq[Int]', 'Int'], 'nodes': 5,
                          'parts': [{'id': 'C1.p1', 'types': ['Seq[Int]', 'Seq[Int]'], 'nodes': 2}],
                          'placebo_parts': [{'id': 'C1.q1', 'types': ['Seq[Int]', 'Seq[Int]'], 'nodes': 2}],
                          'transfer': [{'id': 'C1.t1', 'types': ['Seq[Int]', 'Int'], 'nodes': 5, 'shape': 'chain'},
                                       {'id': 'C1.t2', 'types': ['Seq[Int]', 'Int'], 'nodes': 4, 'shape': 'input'}]}]}
WITNESSES = {'format': 'test', 'note': 'toy', 'witnesses': {
    'C1': ['add', ['sum', ['reverse', ['input']]], ['lit', 1]],
    'C1.p1': ['reverse', ['input']], 'C1.q1': ['reverse', ['reverse', ['input']]],
    'C1.t1': ['add', ['@C1', ['input']], ['length', ['input']]],
    'C1.t2': ['@C1', ['sort', ['input']]]}}


class TestFreshProcesses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='stones-cli-'))
        mat = cls.tmp / 'custodian'; mat.mkdir()
        (mat / 'concepts.py').write_text(CONCEPTS_PY, encoding='utf-8')
        (mat / 'concepts.json').write_text(json.dumps(CONCEPTS), encoding='utf-8')
        (mat / 'witnesses.json').write_text(json.dumps(WITNESSES), encoding='utf-8')
        dev = cls.tmp / 'dev'; dev.mkdir()
        xs = [[3, 1, 2], [5, 2, 7], [0, 4], [9, 9, 4, 1], [2, 8]]
        (dev / 'S0A-io.json').write_text(json.dumps({'tasks': [{'id': 't0', 'cases': [{'input': x, 'output': x[::-1]} for x in xs],
                                                                'hidden': [{'input': [1, 2, 3], 'output': [3, 2, 1]}]}]}), encoding='utf-8')
        cls.mat, cls.dev, cls.out = mat / 'concepts.py', dev, cls.tmp / 'out'

    def run_cmd(self, *args):
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH',)}
        env['PYTHONIOENCODING'] = 'utf-8'
        r = subprocess.run([sys.executable, str(STONES), *args], capture_output=True, text=True, env=env, cwd=str(self.tmp))
        self.assertEqual(r.returncode, 0, (args[0], r.stderr[-1500:]))
        return r.stdout

    def test_all_subcommands(self):
        out = self.run_cmd('witness', '--material', str(self.mat), '--witnesses', str(self.mat.with_name('witnesses.json')), '--out', str(self.out))
        self.assertIn('"not_exact": 0', out)
        self.run_cmd('alone', '--material', str(self.mat), '--out', str(self.out), '--budgets', '1')
        self.run_cmd('lessons', '--material', str(self.mat), '--out', str(self.out), '--T', '2', '--arms', 'A,B')
        self.run_cmd('exam', '--out', str(self.out), '--sets', f'dev592|io|{self.dev}|S0A-io.json')
        self.run_cmd('summary', '--out', str(self.out))


if __name__ == '__main__':
    unittest.main()
