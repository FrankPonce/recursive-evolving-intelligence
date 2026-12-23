"""TEXT-ABILITIES: the converter for the writer's file format, on made-up values only."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_text_abilities import C, HERE, RUN, load  # noqa: F401  (`common` is not left in sys.modules)

keep = sys.modules.pop('common', None); sys.path.insert(0, str(HERE))
try: import convert_v1 as V
finally:
    sys.path.remove(str(HERE)); sys.modules.pop('common', None); sys.path[:] = [p for p in sys.path if p != str(HERE)]
    if keep is not None: sys.modules['common'] = keep


def v1():
    ts = []
    for i, a in enumerate(C.ABILITIES):
        for k in range(4):
            for role in C.ROLES:
                n = len(ts) + 1; two = role == 'control'
                case = lambda j: {'input': ['ab' * (j + 1)] + ([j] if two else []), 'output': 'b' + 'a' * j}  # noqa: B023, E731
                ts.append({'id': f'X{n:02}', 'pair': i * 4 + k + 1, 'ability': a, 'role': role, 'types': {'in': ['str', 'int'][:1 + two], 'out': 'str'},
                           'cases': [case(j) for j in range(5)], 'hidden': [case(j) for j in range(5, 15)]})
    ts[0]['types'] = {'in': ['int'], 'out': 'str'}                       # one task has no text argument
    for j, c in enumerate(ts[0]['cases'] + ts[0]['hidden']): c['input'] = [j]
    ks = {t['id']: ['qq', 'rr'][:V.N_CONST[t['ability']]] for t in ts if t['role'] == 'test' and t['ability'] in C.GROUPS['constants']}
    return {'format': 'text-abilities-v1', 'tasks': ts}, {'format': 'text-abilities-constants-v1', 'constants': ks}


class Convert(unittest.TestCase):
    def test_form_and_the_frozen_runner_accepts_it(self):
        a, k = v1(); out = V.convert(a, k); RUN.validate(out, False)
        self.assertEqual((out[0]['types'], out[0]['cases'][3]['input']), ({'in': 'Int', 'out': 'Str'}, 3))
        self.assertEqual((out[1]['types']['in'], out[1]['cases'][1]['input']), ('Pack[Str,Int]', ['abab', 1]))
        self.assertEqual([t['id'] for t in out], [t['id'] for t in a['tasks']]); self.assertEqual(sum(bool(t['constants']) for t in out), 12)
        self.assertEqual([len(C.select(out, x)) for x in 'AC'], [88, 24])
        self.assertIsNone(RUN.one(out[0], 'A', 0.1, []).get('error'))         # a solve without a text argument runs

    def test_refusals_hold_no_content(self):
        def bad(f):
            a, k = copy.deepcopy(v1()); f(a['tasks'], k['constants'])
            with self.assertRaises(ValueError) as e: V.convert(a, k)
            self.assertNotIn('abab', str(e.exception)); self.assertNotIn('qq', str(e.exception))
        bad(lambda t, k: k.popitem()); bad(lambda t, k: k.update(X02=['qq'])); bad(lambda t, k: k.update({next(iter(k)): ['qq' * 5, 'q']}))
        bad(lambda t, k: k.update({next(iter(k)): ['qq']})); bad(lambda t, k: t[1]['cases'][1]['input'].pop()); bad(lambda t, k: t[1]['cases'][1].update(output=True))
        bad(lambda t, k: t[2].update(rule='abab')); bad(lambda t, k: t[1]['hidden'].pop()); bad(lambda t, k: t.pop())

    def test_command(self):
        a, k = v1()
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); (d / 'a').write_text(json.dumps(a), encoding='utf-8'); (d / 'k').write_text(json.dumps(k), encoding='utf-8')
            go = lambda h, o: subprocess.run([sys.executable, '-I', str(HERE / 'convert_v1.py'), str(d / 'a'), h, str(d / 'k'), str(d / o)], capture_output=True, text=True)  # noqa: E731
            h = hashlib.sha256((d / 'a').read_bytes()).hexdigest(); p = go(h, 'o'); self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn('TASKS_SHA256=' + hashlib.sha256((d / 'o').read_bytes()).hexdigest(), p.stdout); self.assertNotIn('abab', p.stdout)
            self.assertNotEqual(go(h, 'o').returncode, 0); self.assertNotEqual(go('0' * 64, 'o2').returncode, 0)


if __name__ == '__main__':
    unittest.main()
