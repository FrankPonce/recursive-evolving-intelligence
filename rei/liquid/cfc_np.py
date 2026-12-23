"""LIQUID-1 CPU runtime: the CfC cell (closed-form continuous-time, Hasani et al., Nature Machine Intelligence 2022) in
plain numpy, for weights exported by experiments/LIQUID-1/train.py. No PyTorch at run time.

Equations: the ncps CfCCell in its default mode (https://github.com/mlech26l/ncps, ncps/torch/cfc_cell.py, commit
a9f7ddd, Apache-2.0; third_party/README.md):
    u = [x ; h]
    z = lecun_tanh(W_bb u + b_bb)                       (one backbone layer; lecun_tanh(v) = 1.7159 tanh(0.666 v))
    f1 = tanh(W_1 z + b_1); f2 = tanh(W_2 z + b_2)
    g = sigmoid((W_a z + b_a) * t + (W_b z + b_b))      t = elapsed time since the previous step (irregular sampling)
    h' = f1 * (1 - g) + g * f2
    y = W_o h' + b_o                                    (readout: the object's relative position / 10 m)
"""
from __future__ import annotations

import json

import numpy as np


def lecun_tanh(v):
    return 1.7159 * np.tanh(0.666 * v)


class CfC:
    def __init__(self, weights):
        w = weights if isinstance(weights, dict) else json.loads(open(weights, encoding='utf-8').read())
        self.meta = {k: w[k] for k in ('units', 'in_dim', 'version', 'ts_scale') if k in w}
        A = lambda k: np.asarray(w[k], dtype=np.float64)
        self.Wbb, self.bbb = A('bb_w'), A('bb_b')
        self.W1, self.b1, self.W2, self.b2 = A('ff1_w'), A('ff1_b'), A('ff2_w'), A('ff2_b')
        self.Wa, self.ba, self.Wb, self.bb = A('ta_w'), A('ta_b'), A('tb_w'), A('tb_b')
        self.Wo, self.bo = A('out_w'), A('out_b')
        self.units = self.W1.shape[0]
        self.ts_scale = w.get('ts_scale', 1.0)

    def params(self):
        return sum(a.size for a in (self.Wbb, self.bbb, self.W1, self.b1, self.W2, self.b2, self.Wa, self.ba, self.Wb, self.bb,
                                    self.Wo, self.bo))

    def step(self, x, h, t):
        """One step for a batch: x [B, in], h [B, units], t [B] elapsed ticks -> (y [B, 2], h' [B, units], parts)."""
        u = np.concatenate([x, h], axis=1)
        z = lecun_tanh(u @ self.Wbb.T + self.bbb)
        f1 = np.tanh(z @ self.W1.T + self.b1)
        f2 = np.tanh(z @ self.W2.T + self.b2)
        g = 1.0 / (1.0 + np.exp(-((z @ self.Wa.T + self.ba) * (t[:, None] * self.ts_scale) + (z @ self.Wb.T + self.bb))))
        h2 = f1 * (1 - g) + g * f2
        y = h2 @ self.Wo.T + self.bo
        return y, h2, {'backbone': z, 'f1': f1, 'f2': f2, 'gate': g}

    def run(self, xs, ts):
        """A whole sequence for one object: xs [T, in], ts [T] -> predictions [T, 2]."""
        h = np.zeros((1, self.units))
        out = []
        for x, t in zip(xs, ts):
            y, h, _ = self.step(np.asarray([x], dtype=np.float64), h, np.asarray([t], dtype=np.float64))
            out.append(y[0])
        return np.asarray(out)
