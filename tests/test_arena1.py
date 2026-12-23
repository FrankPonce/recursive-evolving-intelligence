"""ARENA-1: the shared runner, the verdict rule and the checkpoint scan (no outside code, no REI solve)."""
import collections
import importlib.util
import json
import pickle
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

X = Path(__file__).resolve().parents[1] / 'experiments' / 'ARENA-1'


def mod(name):
    s = importlib.util.spec_from_file_location('arena1_' + name, X / f'{name}.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


FAKE = r'''
import sys, time
sys.path.insert(0, sys.argv[1])
import wire
class F:
    def hello(self): print('noise on stdout'); return {'system': 'fake'}
    def reset(self): self.p = None; return {'ok': True}
    def solve(self, inputs, outputs, limit, max_values=None):
        k = inputs[0][0]
        if k == 'hang': time.sleep(60)
        if k == 'die': sys.exit(3)
        if k == 'none': return {'found': False, 'solve_s': 0.0}
        self.p = k; return {'found': True, 'solve_s': 0.0, 'program': k}
    def apply(self, inputs):
        # 'good' upper-cases; 'overfit' only knows the visible word; 'lie' claims a program that does not fit; 'one' gives 1 for True
        f = {'good': lambda a: a[1].upper(), 'overfit': lambda a: 'AB', 'lie': lambda a: 'no', 'one': lambda a: 1}[self.p]
        return {'outputs': [{'v': f(a)} for a in inputs]}
wire.serve(F())
'''


class Runner(unittest.TestCase):
    def test_runner(self):
        A = mod('arena')
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); (d / 'fake.py').write_bytes(FAKE.encode())
            ks = ['good', 'hang', 'overfit', 'die', 'lie', 'none', 'one']
            vis = [{'id': k, 'set': 's', 'inputs': [[k, 'ab']], 'outputs': [True if k == 'one' else 'AB']} for k in ks]
            hid = [{'id': k, 'inputs': [[k, 'ab'], [k, 'cd']], 'outputs': ['AB', 'CD']} for k in ks]
            for n, rows in (('v', vis), ('h', hid)): (d / n).write_bytes(''.join(json.dumps(r) + '\n' for r in rows).encode())
            old = A.GRACE; A.GRACE = 1.0
            args = [str(d / 'o.jsonl'), '--tasks', str(d / 'v'), '--hidden', str(d / 'h'), '--limit', '1', '--label', 't', '--', sys.executable, '-I', str(d / 'fake.py'), str(X)]
            try: A.main(args)
            finally: A.GRACE = old
            out = [json.loads(l) for l in open(d / 'o.jsonl', encoding='utf-8')]; r = {x['id']: x for x in out if 'id' in x}
            self.assertEqual(list(r), ks); self.assertEqual(out[-1]['starts'], 3)          # hang and die each cost one restart
            self.assertTrue(r['good']['fit'] and r['good']['hidden']); self.assertEqual(r['good']['n_new_hidden'], 1)
            self.assertTrue(r['overfit']['fit']); self.assertFalse(r['overfit']['hidden'])  # a wrong fit
            self.assertFalse(r['lie']['fit']); self.assertFalse(r['one']['fit'])            # claims are checked; 1 is not True
            for k in ('hang', 'die'): self.assertIn('error', r[k])
            self.assertFalse(r['none']['found']); self.assertNotIn('error', r['none'])
            with self.assertRaises(SystemExit): A.main(args)                                # never overwrites a run

    def test_adapter_file_parses_as_python38(self):
        import ast
        for f in ('wire.py', 'adapter_beam.py'): ast.parse((X / f).read_text(encoding='utf-8'), feature_version=(3, 8))


class Rule(unittest.TestCase):
    def runs(self, n, total=127, t=1.0):
        return [{i: {'found': i < n, 'fit': True, 'wall_s': t} for i in range(total)} for _ in range(3)]

    def test_verdicts(self):
        Z = mod('analyze')
        self.assertEqual(Z.verdict(self.runs(40), self.runs(92))['verdict'], 'REI BEHIND')
        self.assertEqual(Z.verdict(self.runs(92), self.runs(40))['verdict'], 'REI AHEAD')
        self.assertEqual(Z.verdict(self.runs(45), self.runs(40))['verdict'], 'NO CLEAR DIFFERENCE')   # 5 to 0: p = 0.0625
        self.assertEqual(Z.verdict(self.runs(46), self.runs(40))['verdict'], 'REI AHEAD')             # 6 to 0: p = 0.03125
        lost = self.runs(92)
        for i in range(4): lost[0][120 + i]['error'] = 'x'
        self.assertIn('WITHHELD', Z.verdict(self.runs(40), lost)['verdict'])

    def test_limit_and_p(self):
        Z = mod('analyze'); r = {'found': True, 'fit': True}
        self.assertTrue(Z.solved(dict(r, wall_s=30.9), 30)); self.assertFalse(Z.solved(dict(r, wall_s=31.1), 30)); self.assertFalse(Z.solved(dict(r, wall_s=1.1), 1))
        self.assertEqual(Z.mcnemar(0, 0), 1.0); self.assertAlmostEqual(Z.mcnemar(1, 9), 0.021484375)


    def test_full_report_runs(self):
        import contextlib
        import io
        Z = mod('analyze')
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)

            def write(name, n, sets=(('sygus', 89), ('new', 38)), t=0.5):
                rows = [{'id': f'{s}{i}', 'set': s, 'n_inputs': 1 + i % 3, 'n_new_hidden': int(s == 'new'), 'wall_s': t, 'found': i < n,
                         'fit': True, 'hidden': True} for s, m in sets for i in range(m)]
                (d / f'{name}.jsonl').write_text('\n'.join(map(json.dumps, [{'n_tasks': len(rows)}, *rows, {'footer': True}])), encoding='utf-8')
            for k in range(3): write(f'rei-30-r{k}', 10); write(f'cbgpu-60-r{k}', 30)
            for s in (1, 3, 10, 60): write(f'rei-{s}-r0', 10)
            write('cbcpu-60-r0', 20)
            for s in range(1, 6): write(f'repro-sygus-s{s}', 67, (('sygus', 89),)); write(f'repro-new-s{s}', 29, (('new', 38),))
            out = io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(Z.full(d), 0)
            self.assertIn('"verdict": "REI BEHIND"', out.getvalue())
            self.assertIn('WHERE set new {"both": 10, "only_rei": 0, "only_other": 20, "neither": 8}', out.getvalue())
            write('repro-sygus-s1', 0, (('sygus', 89),)); out = io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(Z.full(d), 1)
            self.assertIn('WITHHELD', out.getvalue()); self.assertNotIn('PRIMARY', out.getvalue())


class Checkpoint(unittest.TestCase):
    def test_scan(self):
        I = mod('inspect_ckpt')

        class Evil:
            def __reduce__(self): return (subprocess.getoutput, ('echo x',))
        with tempfile.TemporaryDirectory() as d:
            for proto in (2, 4):
                for obj, rc in ((collections.OrderedDict(a=1), 0), ({'a': Evil()}, 1), ({'a': 1}, 1)):
                    p = Path(d) / 'f'; p.write_bytes(pickle.dumps(obj, protocol=proto)); self.assertEqual(I.main(str(p)), rc)
            p.write_bytes(pickle.dumps(collections.OrderedDict(), protocol=2)); self.assertEqual(I.main(str(p), '0' * 40), 1)


if __name__ == '__main__':
    unittest.main()
