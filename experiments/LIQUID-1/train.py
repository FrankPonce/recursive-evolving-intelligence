"""LIQUID-1 P1 trainer and evaluator (offline, PyTorch; Verda). Reads gen_data.py output.

    python -I experiments/LIQUID-1/train.py DATA_DIR OUT_DIR [--epochs 12] [--smoke]
Models (one output head: the object's relative position / 10 m at every frame):
    CfC-32, CfC-64, CfC-128   ncps CfCCell default mode (commit a9f7ddd, Apache-2.0), one lecun-tanh backbone layer of
                              the same width; the elapsed time since the previous frame enters the gate (irregular sampling)
    GRU, LSTM                 hidden sizes chosen so the parameter count matches CfC-64 (+-3 %)
Training: windows of 128 frames (stride 64) from training sequences; occlusion augmentation hides the object's
observations on random spans (and on half the natural reappearance frames); MSE on frames the object was truly seen,
hidden frames weighted x4. Adam 3e-3, batch 128, the epoch with the lowest validation loss kept. Every model gets the
same inputs (rei/liquid/features.py); CfC additionally gets the elapsed time as its timespan (its defining input).
Evaluation (same events as rei/liquid/baselines.py): the prediction at k_end with the object's observations hidden
on (k_end - span, k_end]; errors in mm; medians per condition. CfC size selection on VALIDATION events only (PREREG.md).
Writes OUT_DIR/metrics.json (and per-event errors), cfc-<n>.json exports, the numpy runtime parity / latency check.
"""
import argparse
import json
import math
import pickle
import random
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from rei.liquid import baselines as B, features as F  # noqa: E402

WIN, STRIDE, BATCH = 128, 64, 128
TS_SCALE = 0.25


def lecun_tanh(x):
    return 1.7159 * torch.tanh(0.666 * x)


class CfCCell(nn.Module):
    """ncps CfCCell, default mode, one backbone layer (adapted: Apache-2.0, see third_party/README.md)."""

    def __init__(self, in_dim, units, backbone=None):
        super().__init__()
        bb = backbone or units
        self.units = units
        self.bb = nn.Linear(in_dim + units, bb)
        self.ff1, self.ff2 = nn.Linear(bb, units), nn.Linear(bb, units)
        self.ta, self.tb = nn.Linear(bb, units), nn.Linear(bb, units)
        for m in (self.bb, self.ff1, self.ff2, self.ta, self.tb):
            nn.init.xavier_uniform_(m.weight); nn.init.zeros_(m.bias)

    def forward(self, x, h, t):
        z = lecun_tanh(self.bb(torch.cat([x, h], 1)))
        f1, f2 = torch.tanh(self.ff1(z)), torch.tanh(self.ff2(z))
        g = torch.sigmoid(self.ta(z) * t[:, None] + self.tb(z))
        return f1 * (1 - g) + g * f2


class Net(nn.Module):
    def __init__(self, kind, units, in_dim=F.IN_DIM):
        super().__init__()
        self.kind, self.units = kind, units
        if kind == 'cfc':
            self.cell = CfCCell(in_dim, units)
        elif kind == 'gru':
            self.cell = nn.GRUCell(in_dim, units)
        else:
            self.cell = nn.LSTMCell(in_dim, units)
        self.out = nn.Linear(units, 2)

    def forward(self, x, ts):
        """x [B, T, in], ts [B, T] elapsed ticks -> y [B, T, 2]"""
        Bn, T, _ = x.shape
        h = x.new_zeros(Bn, self.units); c = x.new_zeros(Bn, self.units)
        ys = []
        for k in range(T):
            if self.kind == 'cfc':
                h = self.cell(x[:, k], h, ts[:, k] * TS_SCALE)
            elif self.kind == 'gru':
                h = self.cell(x[:, k], h)
            else:
                h, c = self.cell(x[:, k], (h, c))
            ys.append(self.out(h))
        return torch.stack(ys, 1)


def n_params(m):
    return sum(p.numel() for p in m.parameters())


def matched(kind, target):
    best = None
    for u in range(8, 400):
        d = abs(n_params(Net(kind, u)) - target)
        if best is None or d < best[0]:
            best = (d, u)
    return best[1]


# ---- data ---------------------------------------------------------------------------------------------------------------
def load(path):
    with open(path, 'rb') as f:
        return pickle.load(f)


def seq_arrays(s, hide=None):
    x = np.asarray(F.masked(s, hide[0], hide[1]) if hide else s['x'], dtype=np.float32)
    t = np.diff([s['ticks'][0]] + s['ticks']).astype(np.float32); t[0] = 1.0
    y = np.asarray([v if v is not None else [0.0, 0.0] for v in s['y']], dtype=np.float32)
    m = np.asarray(s['seen'], dtype=np.float32)
    return x, t, y, m


def augment(s, rng):
    """Hide the object's observations on random spans (and some natural reappearances); returns (x, t, y, weight)."""
    x, t, y, m = seq_arrays(s)
    hid = np.zeros(len(m), dtype=bool)
    k = 1
    while k < len(m):
        if rng.random() < 0.04:
            L = rng.choice([3, 8, 20, 40, 80]); hid[k:k + L] = True; k += L
        k += 1
    for k in range(1, len(m)):
        if m[k] and not m[k - 1] and rng.random() < 0.5:
            hid[k] = True
    last = None
    for k in range(len(m)):
        if hid[k]:
            x[k, 0] = 0.0; x[k, 1] = 0.0; x[k, 2] = 0.0
            x[k, 4] = math.log1p(s['ticks'][k] - last) / 4 if last is not None else 0.0
        elif m[k]:
            last = s['ticks'][k]
        elif last is not None:
            x[k, 4] = math.log1p(s['ticks'][k] - last) / 4
    w = m * np.where(hid, 4.0, 1.0)
    return x, t, y, w.astype(np.float32)


def windows(seqs, rng):
    out = []
    for s in seqs:
        x, t, y, w = augment(s, rng)
        for a in range(0, max(1, len(x) - WIN // 2), STRIDE):
            b = min(len(x), a + WIN)
            if w[a:b].sum() > 0:
                out.append((x[a:b], t[a:b], y[a:b], w[a:b]))
    return out


def batches(ws, rng, shuffle=True):
    idx = list(range(len(ws)))
    if shuffle:
        rng.shuffle(idx)
    for i in range(0, len(idx), BATCH):
        part = [ws[j] for j in idx[i:i + BATCH]]
        L = max(len(p[0]) for p in part)
        X = np.zeros((len(part), L, F.IN_DIM), np.float32); T = np.ones((len(part), L), np.float32)
        Y = np.zeros((len(part), L, 2), np.float32); Wt = np.zeros((len(part), L), np.float32)
        for k, (x, t, y, w) in enumerate(part):
            X[k, :len(x)] = x; T[k, :len(t)] = t; Y[k, :len(y)] = y; Wt[k, :len(w)] = w
        yield torch.from_numpy(X), torch.from_numpy(T), torch.from_numpy(Y), torch.from_numpy(Wt)


def loss_of(net, X, T, Y, Wt):
    P = net(X, T)
    return ((P - Y) ** 2).sum(-1).mul(Wt).sum() / Wt.sum().clamp(min=1.0)


def train(net, tr_seqs, va_seqs, epochs, seed):
    rng = random.Random(seed); torch.manual_seed(seed)
    opt = torch.optim.Adam(net.parameters(), lr=3e-3)
    va = windows(va_seqs, random.Random(7))
    best, best_state, hist = float('inf'), None, []
    t0 = time.process_time()
    for ep in range(epochs):
        net.train()
        for X, T, Y, Wt in batches(windows(tr_seqs, rng), rng):
            opt.zero_grad(); l = loss_of(net, X, T, Y, Wt); l.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step()
        net.eval()
        with torch.no_grad():
            vl = [float(loss_of(net, *b)) for b in batches(va, rng, shuffle=False)]
        v = sum(vl) / max(1, len(vl)); hist.append(round(v, 6))
        if v < best:
            best, best_state = v, {k: p.clone() for k, p in net.state_dict().items()}
    net.load_state_dict(best_state)
    return {'val_loss': best, 'history': hist, 'train_cpu_s': round(time.process_time() - t0, 1)}


# ---- evaluation ---------------------------------------------------------------------------------------------------------
def seq_index(d):
    return {(r['source'], r['seed'], t): s for r in d['streams'] for t, s in r['seqs'].items()}


def net_errors(net, d):
    idx = seq_index(d); out = []
    jobs = []
    for e in d['events']:
        s = idx[(e['source'], e['seed'], e['token'])]
        x, t, y, _ = seq_arrays(s, hide=(e['k_end'], e['span']))
        jobs.append((x[:e['k_end'] + 1], t[:e['k_end'] + 1], y[e['k_end']]))
    net.eval()
    with torch.no_grad():
        for i in range(0, len(jobs), 256):
            part = jobs[i:i + 256]; L = max(len(p[0]) for p in part)
            X = np.zeros((len(part), L, F.IN_DIM), np.float32); T = np.ones((len(part), L), np.float32)
            for k, (x, t, _) in enumerate(part):
                X[k, :len(x)] = x; T[k, :len(t)] = t               # right padding: the event frame is at len(x) - 1
            P = net(torch.from_numpy(X), torch.from_numpy(T)).numpy()
            for k, (x, t, y) in enumerate(part):
                out.append(float(np.hypot(*(P[k, len(x) - 1] - y))) * F.SCALE)
    return out


def baseline_errors(d, method):
    idx = seq_index(d); out = []
    for e in d['events']:
        s = idx[(e['source'], e['seed'], e['token'])]
        y = s['y'][e['k_end']]
        p = B.predict(s, e['k_end'], e['span'], method)
        out.append(math.hypot(p[0] - y[0] * F.SCALE, p[1] - y[1] * F.SCALE))
    return out


def conditions(e):
    c = {'all': True, e['source']: True, 'moving': e['source'] == 'kinematic' and e['moving'],
         'static_kin': e['source'] == 'kinematic' and not e['moving'], 'irregular': e['irregular'],
         'regular': not e['irregular'], 'natural': e['type'] == 'natural', 'synthetic': e['type'] == 'synthetic',
         'long': (e['type'] == 'synthetic' and e['span'] == 60) or (e['type'] == 'natural' and e['ticks_hidden'] >= 30),
         'short': e['ticks_hidden'] < 10, 'walked_far': e['walked_mm'] >= 5000, 'turned_much': e['turned_steps'] >= 16}
    if e['type'] == 'synthetic':
        c[f'span{e["span"]}'] = True
    return [k for k, v in c.items() if v]


def summarize(events, errs):
    by = {}
    for e, x in zip(events, errs):
        for c in conditions(e):
            by.setdefault(c, []).append(x)
    return {c: {'n': len(v), 'median_mm': round(statistics.median(v), 1), 'p90_mm': round(sorted(v)[int(0.9 * (len(v) - 1))], 1)}
            for c, v in sorted(by.items())}


def export_cfc(net, path):
    c = net.cell; tw = lambda m: m.weight.detach().double().tolist(); tb = lambda m: m.bias.detach().double().tolist()
    w = {'version': f'liquid1-cfc{net.units}', 'units': net.units, 'in_dim': F.IN_DIM, 'ts_scale': TS_SCALE,
         'bb_w': tw(c.bb), 'bb_b': tb(c.bb), 'ff1_w': tw(c.ff1), 'ff1_b': tb(c.ff1), 'ff2_w': tw(c.ff2), 'ff2_b': tb(c.ff2),
         'ta_w': tw(c.ta), 'ta_b': tb(c.ta), 'tb_w': tw(c.tb), 'tb_b': tb(c.tb), 'out_w': tw(net.out), 'out_b': tb(net.out)}
    Path(path).write_text(json.dumps(w), encoding='utf-8')
    return w


def runtime_check(net, w, d):
    """numpy CfC = torch CfC on real sequences; latency per object-step (batch 1 and batch 32)."""
    from rei.liquid.cfc_np import CfC
    m = CfC(w); diffs = []
    seqs = list(seq_index(d).values())[:8]
    for s in seqs:
        x, t, _, _ = seq_arrays(s)
        with torch.no_grad():
            pt = net(torch.from_numpy(x[None]), torch.from_numpy(t[None]))[0].numpy()
        pn = m.run(x, t)
        diffs.append(float(np.abs(pt - pn).max()))
    h = np.zeros((1, m.units)); x1 = np.zeros((1, F.IN_DIM)); t1 = np.ones(1)
    n = 3000; a = time.perf_counter()
    for _ in range(n):
        _, h, _ = m.step(x1, h, t1)
    lat1 = (time.perf_counter() - a) / n * 1e3
    h = np.zeros((32, m.units)); x32 = np.zeros((32, F.IN_DIM)); t32 = np.ones(32)
    a = time.perf_counter()
    for _ in range(n // 10):
        _, h, _ = m.step(x32, h, t32)
    lat32 = (time.perf_counter() - a) / (n // 10) * 1e3
    return {'max_abs_diff': max(diffs), 'ms_per_step_batch1': round(lat1, 4), 'ms_per_step_batch32': round(lat32, 4),
            'ms_per_object_step_batch32': round(lat32 / 32, 4), 'params': m.params(), 'param_bytes': m.params() * 8}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data'); ap.add_argument('out'); ap.add_argument('--epochs', type=int, default=12)
    ap.add_argument('--smoke', action='store_true'); ap.add_argument('--threads', type=int, default=0)
    a = ap.parse_args()
    if a.threads:
        torch.set_num_threads(a.threads)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tr, va, te = (load(Path(a.data) / f'{s}.pkl') for s in ('train', 'val', 'test'))
    tr_seqs = [s for r in tr['streams'] for s in r['seqs'].values()]
    va_seqs = [s for r in va['streams'] for s in r['seqs'].values()]
    target = n_params(Net('cfc', 64))
    specs = [('cfc', 32), ('cfc', 64), ('cfc', 128), ('gru', matched('gru', target)), ('lstm', matched('lstm', target))]
    res = {'data': json.loads((Path(a.data) / 'manifest.json').read_text()), 'models': {}, 'baselines': {}}
    for method in ('geometric', 'constvel', 'last_seen'):
        res['baselines'][method] = {'val': summarize(va['events'], baseline_errors(va, method)),
                                    'test': summarize(te['events'], baseline_errors(te, method))}
        print('baseline', method, res['baselines'][method]['test']['all'], flush=True)
    nets = {}
    for kind, units in specs:
        name = f'{kind}-{units}' if kind == 'cfc' else kind
        torch.manual_seed(0)
        net = Net(kind, units)
        info = train(net, tr_seqs, va_seqs, 1 if a.smoke else a.epochs, seed=1)
        vt = net_errors(net, va); tt = net_errors(net, te)
        res['models'][name] = {'kind': kind, 'units': units, 'params': n_params(net), **info,
                               'val': summarize(va['events'], vt), 'test': summarize(te['events'], tt)}
        nets[name] = net
        torch.save(net.state_dict(), out / f'{name}.pt')
        print(name, n_params(net), res['models'][name]['test']['all'], f"train {info['train_cpu_s']} s", flush=True)
    for name, net in nets.items():
        if net.kind == 'cfc':
            w = export_cfc(net, out / f'{name}.json')
            res['models'][name]['runtime'] = runtime_check(net, w, te)
    (out / 'metrics.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print('written', out / 'metrics.json')


if __name__ == '__main__':
    main()
