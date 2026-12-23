"""GUIDE-2b unit gate (experiments/GUIDE-2b/PLAN.md): the in-task heap replay equals replay.replay exactly on random fixed
keys (reachable and unreachable targets); vectorized PRE scores equal per-row scores; the Python feature path equals the
reference; the charge formula; deterministic worlds and the smoke salt; the shared split and replay are imported
unchanged; no solver module imports the harness."""
import json
import random
import re
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / 'experiments' / 'SMALL-GUIDE', ROOT / 'experiments' / 'GUIDE-2b'):
    sys.path.insert(0, str(p))
import guide2b as G  # noqa: E402
import featk  # noqa: E402
import replay as RP  # noqa: E402


class TestRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from rei import solver
        cls.rei = solver.Rei(mode='single-shot')
        with G.vocabulary(cls.rei, 'base'):
            cls.rec = RP.record(G.world_inputs(3), max_level=3, cap=4000)
        cls.enc = featk.encode(cls.rec.keys)
        deep = [v for v in range(cls.rec.n) if cls.rec.vlevel[v] >= 2]
        cls.targets = random.Random(0).sample(deep, 4)

    def test_heap_equals_replay(self):
        import dataclasses
        rec = self.rec; rng = np.random.default_rng(1)
        cut = rec.res != self.targets[0]          # a record in which the first target is never produced: unreachable
        unreach = dataclasses.replace(rec, op=rec.op[cut], args=rec.args[cut], res=rec.res[cut], level=rec.level[cut])
        for r, t in [(rec, t) for t in self.targets] + [(unreach, self.targets[0])]:
            for _ in range(3):
                k = rng.random(len(r.res)) * 3 + r.level
                want = RP.replay(r, t, k); got = G.heap_replay(r, t, lambda rows: k[rows])
                self.assertEqual(tuple(map(int, want[:3])) + (bool(want[3]),), tuple(map(int, got[:3])) + (bool(got[3]),))
        self.assertFalse(RP.replay(unreach, self.targets[0], unreach.level.astype(float))[3])

    def test_pre_vectorized_equals_rows(self):
        rec = self.rec; t = self.targets[0]; tf = G.TargetFeats(self.enc, rec.keys[t], want_rel=False)
        rows = list(range(0, len(rec.res), 37))
        ck = [[(int(tf.code[a]), int(tf.kind[a])) if a >= 0 else (-1, -1) for a in rec.args[i]] for i in rows]
        ops = [rec.names[rec.op[i]] for i in rows]
        descs = {n: np.array([hash(n) % 2, 1], np.uint8) for n in rec.names}
        tab = G.PreTable(descs).fit([{'op': ops, 'ck': ck, 'y': [1] + [0] * (len(rows) - 1)}], epochs=2)
        allv = tab.score_all(rec.names, rec.op, rec.args, tf.code, tf.kind)
        np.testing.assert_allclose(allv[rows], tab.score_rows(ops, ck), rtol=1e-9, atol=1e-9)

    def test_score_rows_subset(self):
        rec = self.rec; t = self.targets[2]; tf = G.TargetFeats(self.enc, rec.keys[t])
        rows = np.arange(0, len(rec.res), 13)
        ck = [[(int(tf.code[a]), int(tf.kind[a])) if a >= 0 else (-1, -1) for a in rec.args[i]] for i in rows]
        descs = {n: np.array([hash(n) % 2, 1], np.uint8) for n in rec.names}
        M = {'PRE': G.PreTable(descs).fit([{'op': [rec.names[rec.op[i]] for i in rows], 'ck': ck, 'y': [1] + [0] * (len(rows) - 1)}], epochs=1),
             'FREQ': {rec.names[0]: 3}}
        for arm in ('PRE', 'FREQ'):
            full = G.score_arm(arm, M, rec, tf, None)
            np.testing.assert_allclose(G.score_arm(arm, M, rec, tf, None, rows=rows), full[rows])

    def test_target_flagged(self):
        self.assertFalse(G.target_flagged(self.enc, self.rec.keys[self.targets[0]]))
        self.assertTrue(G.target_flagged(self.enc, json.dumps([1.5] * self.enc['nex'])))

    def test_python_features_path(self):
        rec = self.rec; t = self.targets[1]
        code, kind, T, D = featk.features(self.enc, rec.keys[t], True, native=False)
        ref = featk.python_features(rec.keys, rec.keys[t], True)
        for i in range(0, rec.n, 11):
            self.assertEqual((int(code[i]), int(kind[i])), ref[i][:2])
            np.testing.assert_array_equal(T[i], ref[i][2]); np.testing.assert_array_equal(D[i], ref[i][3])


class TestPlumbing(unittest.TestCase):
    def test_worlds_and_salts(self):
        self.assertEqual(G.world_inputs(7), G.world_inputs(7))
        self.assertNotEqual(G.world_inputs(7), G.world_inputs(8))
        self.assertNotEqual(G.world_inputs(7, 'guide-2b-worlds-v1'), G.world_inputs(7, G.SMOKE_SALT))   # both salts named: the smoke exports GUIDE2B_SALT
        self.assertEqual(len(G.world_inputs(7)), 5)
        self.assertEqual({G.world_vocab(w) for w in range(40)}, {'base', 'taught'})

    def test_shared_modules(self):
        import split
        self.assertEqual(split.SALT, 'small-guide-split-v1')
        self.assertEqual(G.BAR, 5.0)
        self.assertEqual(sorted(featk.C_ORDER), sorted(featk.C.RELATIONS))

    def test_charge(self):
        C = {'t_native_us': 0.5, 'us_per_choice': {'PRE': 0.1, 'SOFT': 0.2}, 'us_per_value_bits': 1.0, 'us_per_value_all': 2.0,
             'python_us_per_value_bits': 10.0, 'python_us_per_value_all': 40.0, 't_python_us': 100.0}
        r = {'taken': 100, 'scored': 1000, 'values': 50, 'fixed_s': 0.0, 'flag_share': 0.0}
        self.assertEqual(G.charge(r, 'TODAY', C), 100)
        self.assertAlmostEqual(G.charge(r, 'PRE', C), 100 + (1000 * 0.1 + 50 * 1.0) / 0.5)
        self.assertAlmostEqual(G.charge({**r, 'flag_share': 0.5}, 'SOFT', C), 100 + (1000 * 0.2 + 50 * (1.0 + 20.0)) / 0.5)
        self.assertAlmostEqual(G.charge({**r, 'fixed_s': 1e-6}, 'PRE', C), 100 + (100 + 50 + 1) / 0.5)
        self.assertEqual(G.charge(r, 'PRE', C, 'picks'), 100)
        self.assertAlmostEqual(G.charge(r, 'PRE', C, 'python_python'), 100 + (100 + 50 * 10.0) / 100.0)
        self.assertEqual(G.charge(r, 'UNIFORM', C), 100)
        C2 = {**C, 'fixed_us_per_target': {'PRE': 5.0}, 'encode_us_per_value': 3.0}
        self.assertAlmostEqual(G.charge(r, 'PRE', C2), 100 + (100 + 50 + 5.0) / 0.5)          # per-target intercept
        self.assertAlmostEqual(G.charge(r, 'PRE', C2, 'gate_encode'), 100 + (100 + 50 * 4.0 + 5.0) / 0.5)
        self.assertEqual(G.charge(r, 'FREQ', C2, 'gate_encode'), G.charge(r, 'FREQ', C2))

    def test_targets_filters(self):
        self.assertTrue(G.constant_value(json.dumps([3, 3, 3])))
        self.assertFalse(G.constant_value(json.dumps([[1], [2]])))

    def test_no_solver_module_imports_the_harness(self):
        for f in (ROOT / 'rei').glob('*.py'):
            self.assertIsNone(re.search(r'\bguide2b\b|\bfeatk\b', f.read_text(encoding='utf-8')), f.name)


if __name__ == '__main__':
    unittest.main()
