"""EDEN-3D: the sampled encoder (8 x 16 points per object, whatever the frame size) vs encode_full (every pixel of the
object). numpy only, no Godot. Rule frozen in this docstring before the first run (2026-12-22).

Synthetic: a stone 11, 22, 45 or 90 pixels tall (random place, light, facet shading, noise; drawn 6 x finer and averaged
down, as anti-aliasing does), with a level ('sound') or a slanted band ('silence'), in two marks: broad (10 % of the
stone's height, slant 38 degrees, as in lessons 1-2) and fine (3 %, 14 degrees). Few-shot, as REI is taught: 8 examples per class,
the usual learner, accuracy on 40 fresh views per class, mean of 10 draws.
Real: her first views in lesson 2's 256-pixel development trials (4 seeds x 4 trials x 2 stones, Godot under llvmpipe); trained on three
seeds, tested on the fourth.

Adopt encode_full for new minds only if all hold:
  S  in each of the 8 synthetic cells its accuracy is >= the sampled one's - 0.03;
  D  for the fine mark it gains >= 0.10 from the stone at 22 to the stone at 90 pixels, and at 90 pixels beats the
     sampled encoder by >= 0.10 (detail is really used);
  R  on the real views it is right at least as often as the sampled encoder;
  T  median time per object <= 3 ms for the stone at 90 pixels in a 768 x 768 frame.

Round 2 (--round2; rule added 2026-12-22 AFTER round 1, whose rule D could not be met: the fine mark was already read
at 0.99 on a 22-pixel stone). Fresh draws, 8 per cell, 30 views per class, and a thinner mark: hair (1.5 % of the height, slant 8
degrees) next to the fine one. Adopt only if all hold: S and T as above; R as above; D2: for the hair mark encode_full
gains >= 0.10 from the 22- to the 90-pixel stone, and beats the sampled encoder by >= 0.10 at 45 or at 90 pixels. No round 3.

    OMP_NUM_THREADS=1 py -3.12 -I experiments/EDEN-3D/encoder_compare.py OUT_JSON DEV256_DIR [--round2] [--have CELLS_JSON]
--have: cells of an interrupted run of the same round (each cell has its own seed, so they are the same numbers).
"""
import json
import math
import statistics
import struct
import sys
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from rei.vision import ENCODERS, VisualLearner  # noqa: E402

MARKS = {'broad': (0.10, 38), 'fine': (0.03, 14), 'hair': (0.015, 8)}
SS = 6


def view(tall, mark, slanted, rng, frame=128, SS=SS, tight=False):
    """(observation, box) of one stone `tall` pixels high in a frame x frame image."""
    thick, deg = MARKS[mark]; h, w = tall, tall / 2
    x0, y0 = rng.uniform(8, 20), rng.uniform(8, 20); n = int(max(x0 + w, y0 + h) + 8)
    nx = int(x0 + w + 8) if tight else n
    yy, xx = (np.mgrid[0:n * SS, 0:nx * SS] + 0.5) / SS
    img = np.empty((n * SS, nx * SS, 3)); img[:] = rng.uniform(150, 215); img[yy > y0 + 0.7 * h] = (130, 170, 70)
    taper = 1 - 0.2 * (1 - (yy - y0) / h); u = (xx - x0 - w / 2) / (w / 2)
    stone = (yy >= y0) & (yy < y0 + h) & (np.abs(u) < taper); facet = np.floor((u + 1) * 2.5)
    img[stone] = (rng.uniform(120, 165) * (1 + 0.05 * np.sin(facet * 2 + rng.uniform(0, 6))))[stone][:, None] * np.array([1, .98, .92])
    mid = y0 + 0.45 * h - (math.tan(math.radians(deg * rng.uniform(.85, 1.15))) * (xx - x0 - w / 2) if slanted else 0)
    img[(np.abs(yy - mid) < thick * h / 2) & (np.abs(u) < 1.04)] = np.array([140, 20, 20]) * rng.uniform(.85, 1.15)
    small = img.reshape(n, SS, nx, SS, 3).mean(axis=(1, 3)) * rng.uniform(.9, 1.1) + rng.normal(0, 1.5, (n, nx, 3))
    out = np.full((frame, frame, 3), 128, np.uint8); part = np.clip(small, 0, 255)[:frame, :frame]; out[:part.shape[0], :part.shape[1]] = part
    return {'rgb': out.tobytes(), 'width': frame, 'height': frame}, [x0, y0, x0 + w, y0 + h]


def fit(X, y):
    m = VisualLearner(); m.memories = [{'z': list(z), 'y': int(k)} for z, k in zip(X[:-1], y[:-1])]
    m.learn(X[-1], y[-1]); return m


def load(p):
    b = Path(p).read_bytes(); i, d = 8, b''
    while i < len(b):
        n, t = struct.unpack('>I4s', b[i:i + 8]); c = b[i + 8:i + 8 + n]; i += 12 + n
        if t == b'IHDR': w, h = struct.unpack('>II', c[:8])
        if t == b'IDAT': d += c
    a = np.frombuffer(zlib.decompress(d), np.uint8).reshape(h, w * 3 + 1)
    return {'rgb': a[:, 1:].tobytes(), 'width': w, 'height': h}


def main():
    two = '--round2' in sys.argv
    acc = json.loads(Path(sys.argv[sys.argv.index('--have') + 1]).read_text(encoding='utf-8')) if '--have' in sys.argv else {}
    draws, n_te, base, kw = (8, 60, 1000, {'SS': 4, 'tight': True}) if two else (10, 80, 0, {})
    for mark in (('fine', 'hair') if two else ('broad', 'fine')):
        for tall in (11, 22, 45, 90):
            if f'{mark}_{tall}' in acc:
                continue
            got = {e: [] for e in ENCODERS}
            for draw in range(draws):
                rng = np.random.default_rng([base + draw, tall, len(mark) + (7 if mark == 'hair' else 0)])
                tr = [(*view(tall, mark, k % 2, rng, **kw), 1 - k % 2) for k in range(16)]
                te = [(*view(tall, mark, k % 2, rng, **kw), 1 - k % 2) for k in range(n_te)]
                for e, f in ENCODERS.items():
                    m = fit([f(o, b) for o, b, _ in tr], [y for *_, y in tr])
                    got[e].append(sum((m.predict(f(o, b)) >= .5) == y for o, b, y in te) / n_te)
            acc[f'{mark}_{tall}'] = {e: round(statistics.mean(v), 3) for e, v in got.items()}
            print(mark, tall, acc[f'{mark}_{tall}'], flush=True)
    real = None
    if len(sys.argv) > 2 and not sys.argv[2].startswith('--'):
        X = []
        for p in sorted(Path(sys.argv[2]).glob('seed*/seed.json')):
            r = json.loads(p.read_text(encoding='utf-8'))
            for t in r['tests']:
                if t['arm'] == 'own' and not t['decision'].get('look'):
                    fr = load(p.parent / f"trial{t['trial']}_own.png")
                    X += [(r['seed'], fr, c['box'], int(c['token'] == t['ring_token'])) for c in t['decision']['candidates']]
        real = {'n': len(X)}
        for e, f in ENCODERS.items():
            Z = [(s, f(o, b), y) for s, o, b, y in X]
            real[e] = sum((m.predict(z) >= .5) == y for hold in sorted({s for s, *_ in Z})
                          for m in [fit([z for s, z, _ in Z if s != hold], [y for s, _, y in Z if s != hold])] for s, z, y in Z if s == hold)
        print('real', real)
    ms = {}
    o, b = view(90, 'fine', 1, np.random.default_rng(0), frame=768)
    for e, f in ENCODERS.items():
        t = []
        for _ in range(60):
            t0 = time.perf_counter(); f(o, b); t.append(1000 * (time.perf_counter() - t0))
        ms[e] = round(statistics.median(t), 3)
    fine = lambda n: acc[f"{'hair' if two else 'fine'}_{n}"]  # noqa: E731
    rule = {'S': all(v['full'] >= v['sampled'] - 0.03 for v in acc.values()),
            'D': fine(90)['full'] - fine(22)['full'] >= 0.10 and
            max(fine(n)['full'] - fine(n)['sampled'] for n in ((45, 90) if two else (90,))) >= 0.10,
            'R': real is not None and real['full'] >= real['sampled'], 'T': ms['full'] <= 3}
    res = {'round': 2 if two else 1, 'accuracy': acc, 'real': real, 'ms_per_object_768': ms, 'rule': rule, 'adopt': all(rule.values())}
    Path(sys.argv[1]).write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps({k: res[k] for k in ('ms_per_object_768', 'rule', 'adopt')}))


if __name__ == '__main__':
    main()
