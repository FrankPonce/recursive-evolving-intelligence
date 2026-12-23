"""ASK-1 pre-test (experiments/ASK1-PRETEST): SYNTHETIC families only. Case sets (deterministic, disjoint, nested by n),
the witness check, and the frozen verdict on synthetic rows (GO, SEARCH, LANGUAGE, INVALID control, INCOMPLETE)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
XD = ROOT / 'experiments' / 'ASK1-PRETEST'
sys.path.insert(0, str(XD))

FAM = {'family': 'Z0', 'concepts': {'c1': 'def c1(xs):\n    return xs[::-1]', 'c2': 'def c2(xs):\n    return [x + 1 for x in xs]'},
       'sessions': {'A': [], 'B': []}}


def fam_dir():
    d = Path(tempfile.mkdtemp(prefix='ask1-fake-'))
    (d / 'Z0.json').write_bytes(json.dumps(FAM).encode())
    return d


class TestCases(unittest.TestCase):
    def test_case_sets(self):
        import pretest as T
        fns = T.load_concepts(str(fam_dir()), ['Z0:c1'])
        v1, h1 = T.case_set(fns['Z0:c1'], 'Z0:c1', 0, None)
        v2, h2 = T.case_set(fns['Z0:c1'], 'Z0:c1', 0, None)
        v3, _ = T.case_set(fns['Z0:c1'], 'Z0:c1', 1, None)
        self.assertEqual((v1, h1), (v2, h2))                                   # deterministic
        self.assertNotEqual(v1, v3)                                            # independent sets
        self.assertFalse({repr(c['input']) for c in v1} & {repr(c['input']) for c in h1})   # disjoint
        self.assertTrue(all(c['output'] == c['input'][::-1] for c in v1 + h1))

    def test_express(self):
        import pretest as T
        d = fam_dir(); out = Path(tempfile.mkdtemp())
        g = out / 'g.json'; g.write_text(json.dumps({'H12': ['Z0:c1', 'Z0:c2'], 'E12': []}))
        w = out / 'w.json'
        w.write_text(json.dumps({'witnesses': {'Z0:c1': ['reverse', ['input']], 'Z0:c2': ['reverse', ['input']]}}))
        T.cmd_express([str(out), '--families', str(d), '--groups', str(g), '--witnesses', str(w), '--sets', '1'])
        ex = json.loads((out / 'express.json').read_text())
        self.assertEqual(ex['per_key']['Z0:c1']['witness'], 'verified')
        self.assertEqual(ex['per_key']['Z0:c2']['witness'], 'fails')
        self.assertEqual(ex['H12_with_verified_witness'], 1)


def _fake_run(first, verified=12, e_ok=12, fatal=False, drop=False):
    """first(key, set, n) -> first solving budget or None; builds OUT with config/status/rows/express."""
    out = Path(tempfile.mkdtemp())
    (out / 'search').mkdir(); (out / 'express').mkdir()
    H = [f'H:{i}' for i in range(12)]; E = [f'E:{i}' for i in range(12)]
    keys = H + E; budgets = [10.0, 60.0, 180.0, 600.0]; ns = [8, 16, 32]
    cfg = {'keys': keys, 'group_of': {k: ('H12' if k in H else 'E12') for k in keys}, 'budgets': budgets, 'sets': 3, 'ns': ns}
    (out / 'search' / 'config.json').write_text(json.dumps(cfg))
    (out / 'search' / 'status.json').write_text(json.dumps({'fatal': [{'done': 0}] if fatal else []}))
    with open(out / 'search' / 'rows.jsonl', 'w') as f:
        for k in keys:
            for s in range(3):
                for n in ns:
                    if drop and k == 'H:0' and s == 0 and n == 8:
                        continue
                    fb = first(k, s, n) if k in H else (10.0 if int(k.split(':')[1]) < e_ok else None)
                    for b in budgets:
                        ok = fb is not None and b >= fb
                        f.write(json.dumps({'key': k, 'set': s, 'n': n, 'budget': b, 'found': ok, 'fit': ok, 'hidden_ok': ok}) + '\n')
                        if ok:
                            break
    (out / 'express' / 'express.json').write_text(json.dumps({'H12_with_verified_witness': verified, 'H12_witness_fails': 0,
                                                              'H12_not_found_by_custodian': 12 - verified, 'sizes_verified': [], 'per_key': {}}))
    return out


def _verdict(out):
    r = subprocess.run([sys.executable, '-I', str(XD / 'verdict_pretest.py'), str(out)], capture_output=True, text=True)
    v = (out / 'verdict.json')
    return r, (json.loads(v.read_text()) if v.exists() else None)


class TestVerdict(unittest.TestCase):
    def test_go_with_cheapest_cell(self):
        out = _fake_run(lambda k, s, n: 60.0 if int(k.split(':')[1]) < 5 and n >= 16 else None)
        _, v = _verdict(out)
        self.assertTrue(v['verdict'].startswith('GO'))
        self.assertEqual(v['cheapest_go_cell'], [16, 60.0])

    def test_minority_of_sets_is_not_acquired(self):
        out = _fake_run(lambda k, s, n: 10.0 if s == 0 else None)                  # 1 of 3 sets only
        _, v = _verdict(out)
        self.assertEqual(v['acquired_any']['H12'], 0)
        self.assertTrue(v['verdict'].startswith('SEARCH'))

    def test_language_and_control(self):
        _, v = _verdict(_fake_run(lambda k, s, n: None, verified=5))
        self.assertEqual(v['verdict'], 'LANGUAGE IS THE LIMIT')
        _, v = _verdict(_fake_run(lambda k, s, n: None, e_ok=7))
        self.assertTrue(v['verdict'].startswith('INVALID'))

    def test_incomplete(self):
        r, _ = _verdict(_fake_run(lambda k, s, n: None, drop=True))
        self.assertIn('INCOMPLETE', r.stdout)
        r, _ = _verdict(_fake_run(lambda k, s, n: None, fatal=True))
        self.assertIn('INCOMPLETE', r.stdout)


if __name__ == '__main__':
    unittest.main()
