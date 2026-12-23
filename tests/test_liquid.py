"""LIQUID-1 unit gate: streams (deterministic, percept schema, no truth in features), features (16 inputs, the object
excluded from its own scene-motion estimate, masking), the geometric baseline on a static rotating scene, the numpy CfC
against a direct transcription of the equations, and (where PyTorch is installed: the Verda gate) the trained network
against its numpy export."""
import importlib.util
import math
import random
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei.liquid import baselines as B, features as F, streams as S  # noqa: E402
from rei.liquid.cfc_np import CfC  # noqa: E402


def _static_turning_stream(n=30, hide_from=12, hide_to=20):
    """Six static objects; REI turns 2 steps per frame; object 'o0' is hidden on frames [hide_from, hide_to)."""
    rate = 2 * math.pi / 64
    objs = [(4000 + 700 * i, (-1) ** i * 600 * i) for i in range(6)]
    out, h = [], 0.0
    for k in range(n):
        if k:
            h += rate * 2
        seen = []
        for i, (x, y) in enumerate(objs):
            f, r = x * math.cos(h) + y * math.sin(h), x * math.sin(h) - y * math.cos(h)
            if i == 0 and hide_from <= k < hide_to:
                continue
            seen.append({'id': f'o{i}', 'at': [f, r, 0], 'radius': 200})
        out.append({'tick': k, 'self': {'speed': [0, 0]}, 'seen': seen, 'act': ['turn', {'steps': 2}] if k else ['wait', {}]})
    return out


class TestStreams(unittest.TestCase):
    def test_kinematic_deterministic_and_schema(self):
        a, b = S.kinematic_stream(5, frames=40), S.kinematic_stream(5, frames=40)
        self.assertEqual(a, b)
        for fr in a:
            self.assertTrue({'tick', 'self', 'seen', 'act'} <= set(fr))
            for s in fr['seen']:
                self.assertEqual(set(s), {'id', 'at', 'radius'})

    def test_features_shape_and_no_truth(self):
        st = S.kinematic_stream(6, frames=60, irregular=True)
        for fr in st:
            fr.pop('_truth')
        seqs = F.object_sequences(st)
        self.assertTrue(seqs)
        for s in seqs.values():
            self.assertTrue(all(len(r) == F.IN_DIM for r in s['x']))
            self.assertEqual(len(s['x']), len(s['y']))

    def test_object_excluded_from_its_ego_estimate(self):
        st = _static_turning_stream()
        st[5]['seen'][1]['at'] = [st[5]['seen'][1]['at'][0] + 5000, st[5]['seen'][1]['at'][1], 0]   # o1 jumps
        with_o1 = F.ego_motion(st[4], st[5]); without = F.ego_motion(st[4], st[5], exclude='o1')
        self.assertIsNotNone(without)
        self.assertAlmostEqual(abs(without[0]), 2 * 2 * math.pi / 64, places=6)     # the turn alone, o1's jump ignored
        self.assertNotEqual(with_o1, without)

    def test_masked_hides(self):
        st = _static_turning_stream()
        s = F.object_sequences(st)['o1']
        xs = F.masked(s, 10, 4)
        for k in range(7, 11):
            self.assertEqual(xs[k][:3], [0.0, 0.0, 0.0])
        self.assertEqual(xs[6][0], 1.0)


class TestBaselines(unittest.TestCase):
    def test_geometric_carries_static_object_through_turns(self):
        st = _static_turning_stream()
        s = F.object_sequences(st)['o0']
        k = 20 - s['start']                                # first frame seen again
        truth = [s['y'][k][0] * F.SCALE, s['y'][k][1] * F.SCALE]
        p = B.predict(s, k, 1, 'geometric')
        self.assertLess(math.dist(p, truth), 1.0)
        self.assertGreater(math.dist(B.predict(s, k, 1, 'last_seen'), truth), 500)


def _reference_cfc(w, x, h, t):
    """A direct transcription of the CfC equations in pure Python (no numpy)."""
    def mv(W, b, v):
        return [sum(a * c for a, c in zip(row, v)) + bb for row, bb in zip(W, b)]
    lt = lambda v: 1.7159 * math.tanh(0.666 * v)
    sg = lambda v: 1 / (1 + math.exp(-v))
    z = [lt(v) for v in mv(w['bb_w'], w['bb_b'], x + h)]
    f1 = [math.tanh(v) for v in mv(w['ff1_w'], w['ff1_b'], z)]
    f2 = [math.tanh(v) for v in mv(w['ff2_w'], w['ff2_b'], z)]
    a, b = mv(w['ta_w'], w['ta_b'], z), mv(w['tb_w'], w['tb_b'], z)
    g = [sg(ai * t * w['ts_scale'] + bi) for ai, bi in zip(a, b)]
    h2 = [p * (1 - q) + q * r for p, q, r in zip(f1, g, f2)]
    return mv(w['out_w'], w['out_b'], h2), h2


class TestRuntime(unittest.TestCase):
    def test_numpy_cfc_equals_equations(self):
        rng = random.Random(0); H, I = 6, F.IN_DIM
        r = lambda *s: [[rng.gauss(0, 0.4) for _ in range(s[1])] for _ in range(s[0])] if len(s) == 2 else [rng.gauss(0, 0.4) for _ in range(s[0])]
        w = {'units': H, 'in_dim': I, 'ts_scale': 0.25, 'bb_w': r(H, I + H), 'bb_b': r(H), 'ff1_w': r(H, H), 'ff1_b': r(H),
             'ff2_w': r(H, H), 'ff2_b': r(H), 'ta_w': r(H, H), 'ta_b': r(H), 'tb_w': r(H, H), 'tb_b': r(H), 'out_w': r(2, H), 'out_b': r(2)}
        m = CfC(w); h = [0.0] * H; hn = np.zeros((1, H))
        for step in range(5):
            x = [rng.gauss(0, 1) for _ in range(I)]; t = rng.choice([1, 2, 5])
            y_ref, h = _reference_cfc(w, x, h, t)
            y, hn, _ = m.step(np.asarray([x]), hn, np.asarray([float(t)]))
            self.assertLess(max(abs(a - b) for a, b in zip(y_ref, y[0])), 1e-9)

    @unittest.skipUnless(importlib.util.find_spec('torch'), 'PyTorch not installed (the Verda gate runs this)')
    def test_trained_network_matches_numpy_export(self):
        import torch
        spec = importlib.util.spec_from_file_location('liq_train', ROOT / 'experiments' / 'LIQUID-1' / 'train.py')
        T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
        torch.manual_seed(0); net = T.Net('cfc', 16)
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            w = T.export_cfc(net, os.path.join(d, 'c.json'))
        st = S.kinematic_stream(8, frames=50)
        for fr in st:
            fr.pop('_truth')
        s = next(iter(F.object_sequences(st).values()))
        x, t, _, _ = T.seq_arrays(s)
        with torch.no_grad():
            pt = net(torch.from_numpy(x[None]), torch.from_numpy(t[None]))[0].numpy()
        self.assertLess(float(np.abs(pt - CfC(w).run(x, t)).max()), 1e-5)
        for kind in ('gru', 'lstm'):
            u = T.matched(kind, T.n_params(T.Net('cfc', 64)))
            self.assertLess(abs(T.n_params(T.Net(kind, u)) / T.n_params(T.Net('cfc', 64)) - 1), 0.03)


if __name__ == '__main__':
    unittest.main()
