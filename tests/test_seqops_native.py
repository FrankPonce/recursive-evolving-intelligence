"""lang-str's operators natively (rei_native seqops.rs) and the layer on the native ports (rei.lang_str.NATIVE_LAYER):
operator-level equivalence, kernel executions with the layer installed, the forward enumerator on string tasks, and
string solves with the layer native = with the layer on the Python reference path (programs and charged units)."""
import json
import os
import random
import subprocess
import sys
import unittest
from pathlib import Path

from tests.native_build import needs_native  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
H = ROOT / 'native' / 'harness'


def run(args, env=None):
    e = dict(os.environ, PYTHONPATH=str(ROOT), **(env or {}))
    return subprocess.run([sys.executable, '-I'] + [str(a) for a in args], cwd=ROOT, env=e, capture_output=True, text=True, timeout=1800)


SOLVE = r'''
import sys, json
sys.path.insert(0, {root!r})
from rei import solver, lang_str, work as W
lang_str.NATIVE_LAYER = {native!r}
from rei.solver import Rei, language
words = ['hello world', 'abc def ghi', 'The Quick', 'x', 'a1b2 c3']
fs = [str.upper, lambda s: ' '.join(s.split()[::-1]), lambda s: str(sum(c.isdigit() for c in s)), lambda s: s.title()]
rei = Rei(mode='single-shot'); rows = []
with language():
    for f in fs:
        m = W.Meter()
        with W.work_mode(m), rei.exam():
            r = rei.solve({{'cases': [{{'input': w, 'output': f(w)}} for w in words]}}, 1.5)
        rows.append([m.solves[-1]['units'], json.dumps(r.get('program')), r.get('via')])
print(json.dumps({{'rows': rows, 'native': lang_str.native_layer() if {native!r} else False}}))
'''


@needs_native
class SeqopsNativeTest(unittest.TestCase):
    def test_operators_equal_python(self):
        for prof in ('seq-8192', 'legacy-256'):
            p = run([H / 'seqops_equiv.py', '--limits', prof, '--n', '400'])
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            self.assertIn('mismatching 0;', p.stdout, p.stdout[-2000:])

    def test_kernel_with_layer(self):
        from rei import engine, bench, limits, native_exec, seqops  # noqa: F401
        from exnihilo import cosmos
        rng = random.Random(3)
        S = ['d_words', 'd_runs', 'reverse', 'd_tail', 'sort', 'unique']
        progs = [['d_join', ['d_words', ['input']], ['d_ksp', ['input']]], ['h_map', ['d_cup', ['input']], ['input']],
                 ['d_count', ['input'], ['d_head', ['input']]], ['d_split', ['input'], ['d_ksp', ['input']]],
                 ['d_parse', ['h_filter', ['d_cdigit', ['input']], ['input']]], ['d_fmt', ['length', ['input']]],
                 ['d_rlast', ['d_runs', ['input']]], ['h_filter', ['d_cspace', ['input']], ['input']],
                 ['d_remove', ['input'], ['d_last', ['input']]], ['d_member', ['input'], ['d_k3', ['input']]]]
        progs += [[rng.choice(S), ['input']] for _ in range(6)]
        alph = [97, 65, 32, 49, 0xe9, 0x4e2d, 9, 0x2003, 0x660]
        xs = [[rng.choice(alph) for _ in range(n)] for n in (0, 5, 40, 300, 4096, 8192)] + [[1, True, 2.0], [[1], [2]], 'ab', 7]
        prev = limits.active()
        try:
            for prof in ('legacy-256', 'seq-8192'):
                limits.apply(prof)
                with bench._search_contexts(), seqops.installed():
                    K = native_exec.kernel()
                    self.assertIsNotNone(K)
                    for p in progs:
                        for x in xs:
                            meter = {'nodes': 0, 'bytes': 0}; tok = cosmos._meter.set(meter)
                            try:
                                py = (0, json.dumps(cosmos.execute(p, x, {})))
                            except (ValueError, TypeError, KeyError, OverflowError) as e:
                                py = (1, f'{type(e).__name__}: {e}')
                            finally:
                                cosmos._meter.reset(tok)
                            s, v, n = K.execute_one(p, x, None)
                            self.assertNotEqual(s, 2, p)
                            nat = (0, json.dumps(v)) if s == 0 else (1, f'{type(v).__name__}: {v}')
                            self.assertEqual((py, meter['nodes']), (nat, n), (prof, p, len(x) if isinstance(x, list) else x))
        finally:
            limits.apply(prev)

    def test_enumerator_on_string_tasks(self):
        p = run([H / 'enum_equiv.py', '--limits', 'seq-8192', '--strings', '11', '--strlen', '30', '--tasks', '11', '--cands', '800', '--speed', '200'])
        self.assertIn('0 with any mismatch', p.stdout, p.stdout[-1500:] + p.stderr[-1500:])

    def test_layer_native_equals_python_path(self):
        out = {}
        for native in (False, True):
            p = subprocess.run([sys.executable, '-I', '-c', SOLVE.format(root=str(ROOT), native=native)], cwd=ROOT, capture_output=True, text=True, timeout=1800)
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            out[native] = json.loads(p.stdout.strip().splitlines()[-1])
        self.assertTrue(out[True]['native'])                       # the layer really ran on the native ports
        self.assertEqual(out[False]['rows'], out[True]['rows'])    # same programs, same charged units


if __name__ == '__main__':
    unittest.main()
