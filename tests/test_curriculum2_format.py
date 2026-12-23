"""CURRICULUM-2's lesson and test-problem checkers accept a good file and reject each kind of fault."""
import copy
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent.parent / 'experiments' / 'CURRICULUM-2'
sys.path.insert(0, str(HERE))
import check_lessons as CL  # noqa: E402
import check_tests as CT  # noqa: E402
sys.path[:] = [p for p in sys.path if p != str(HERE)]     # leave no folder behind in which another test's `import run` could end up

GOOD = json.loads((HERE / 'example' / 'lessons' / 'alternating-gap.json').read_text(encoding='utf-8'))
HALVE = {'format': CL.FORMAT, 'id': 'halving-example', 'title': '', 'notes': '', 'types': {'in': 'Seq[Int]', 'out': 'Seq[Int]'},
         'args': ['xs'], 'requires': ['alternating-gap'],
         'reference_python': 'def solve(xs):\n n = len(xs)\n out = [n]\n while n > 0:\n  n //= 2\n  out.append(n)\n return out',
         'cases': [{'input': [1] * n, 'edge': n < 2} for n in (0, 1, 5, 9)],
         'steps': [{'name': 'zero', 'pattern': 'direct', 'reads': ['xs'], 'type': 'Int', 'python': '0 * alternating_gap(xs, 0)'},
                   {'name': 'size', 'pattern': 'direct', 'reads': ['xs', 'zero'], 'type': 'Int', 'python': 'len(xs) + zero'},
                   {'name': 'halves', 'pattern': 'repeat', 'reads': ['size'], 'type': 'Seq[Int]', 'start': {'left': 'size'},
                    'while': 'left > 0', 'update': {'left': 'left // 2'}, 'at_most': 'size + 1', 'result': {'var': 'left', 'take': 'history'}}],
         'trace_cases': [3]}


def problems(d, earlier=None):
    try:
        return CL.Lesson(d, earlier or {}).check()
    except CL.Bad as e:
        return [str(e)]


class Lessons(unittest.TestCase):
    def test_example(self):
        self.assertEqual(problems(copy.deepcopy(GOOD)), [])

    def test_repeat_and_required_lesson(self):
        d = copy.deepcopy(HALVE)
        self.assertEqual(CL.Lesson(d, {'alternating-gap': CL.Lesson(GOOD, {})}).check(fill=True), [])
        self.assertEqual(d['traces'][0]['steps']['halves']['value'], [9, 4, 2, 1, 0])
        self.assertIn('not an earlier lesson', problems(d)[0])

    def test_faults(self):
        def fault(edit):
            d = copy.deepcopy(GOOD); edit(d); return problems(d)
        step = lambda i, k, v: lambda d: d['steps'][i].__setitem__(k, v)  # noqa: E731
        for name, edit in {
            'wrong output': lambda d: d['cases'][0].__setitem__('output', 99),
            'steps differ from the reference': step(0, 'python', 'abs(item - c) <= 4'),
            'stale trace': lambda d: d['traces'][0]['steps']['gap_total'].__setitem__('value', 7),
            'type': step(0, 'type', 'Int'),
            'unread name': step(1, 'python', 'item * c'),
            'loop in expression': step(1, 'python', 'sum([x for x in near_items])'),
            'attribute': step(1, 'python', 'near_items.count(item)'),
            'too large': step(1, 'python', '+'.join(['item'] * 10)),
            'program field': lambda d: d.__setitem__('program', ['input']),
            'import': lambda d: d.__setitem__('reference_python', 'import os\ndef solve(xs, c):\n return 0'),
            'one edge case': lambda d: d['cases'][1].pop('edge'),
            'unused step': step(2, 'reads', ['xs']),
        }.items():
            with self.subTest(name): self.assertTrue(fault(edit))

    def test_student_view_has_no_rules(self):
        text = json.dumps(CL.student_view(GOOD))
        for word in ('python', 'solve', 'title', 'notes', 'abs(', '% 2', '"start": {"total": "0"}'):
            self.assertNotIn(word, text)
        self.assertIn('"before"', text)

    def test_syllabus_types_parse(self):
        for x in json.loads((HERE / 'SYLLABUS.json').read_text(encoding='utf-8'))['lessons']:
            CL.parse_type(x['in']); CL.parse_type(x['out']); self.assertTrue(CL.ID.match(x['id']))


class Problems(unittest.TestCase):
    ROW = {'format': CT.FORMAT, 'id': 't-1', 'kind': 'direct', 'titles': ['count-value'], 'types': {'in': 'Pack[Seq[Int],Int]', 'out': 'Int'},
           'args': ['xs', 'k'], 'statement': 'secret words', 'reference_python': 'def solve(xs, k):\n return len(xs) * k',
           'inputs_python': 'def make(rng, n):\n return [[rng.randint(-9, 9) for _ in range(n)], rng.randint(0, 5)]',
           'visible_inputs': [[[], 1], [[1], 2], [[1, 2], 3], [[4], 0], [[5, 5], 5], [[1, 2, 3], 1]]}

    def run_file(self, row):
        with tempfile.TemporaryDirectory() as t:
            p = pathlib.Path(t) / 'x.jsonl'; p.write_text(json.dumps(row) + '\n', encoding='utf-8')
            r = subprocess.run([sys.executable, str(HERE / 'check_tests.py'), str(p), '--syllabus', str(HERE / 'SYLLABUS.json'), '--fill'],
                               capture_output=True, text=True)
            return r, json.loads(p.read_text(encoding='utf-8'))

    def test_fill_prints_no_content(self):
        r, d = self.run_file(self.ROW)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((len(d['visible']), len(d['hidden'])), (6, 25))
        self.assertNotIn('secret', r.stdout); self.assertNotIn('solve', r.stdout)

    def test_faults(self):
        for k, v in (('titles', ['nope']), ('kind', 'control'), ('reference_python', 'def solve(xs, k):\n return xs'), ('visible_inputs', [])):
            with self.subTest(k): self.assertEqual(self.run_file(dict(self.ROW, **{k: v}))[0].returncode, 1)


if __name__ == '__main__':
    unittest.main()
