"""EDEN-3D item 3d: full-refit VisualLearner vs IncrementalLearner on one long stream of outcomes (numpy only, no
Godot, one BLAS thread). Rule frozen in this docstring before the first run (2026-12-22).

Stream: synthetic 64 x 64 views of a stone (random place, size, light, noise) with a painted band: horizontal =
'sound' (10 % of examples), diagonal = silence (90 %). From example 1500 a new look also sounds: a horizontal band low on
the stone (half of the sounds). Evaluation every 100 examples on 200 fresh views per class (balanced accuracy at p >= 0.5).
The full refit runs only up to example 600 (its cost grows with every example); the incremental learner to 3000.

Switch the default to the incremental learner only if all hold:
  Q  at every checkpoint up to 600, incremental balanced accuracy >= full refit - 0.02;
  L  incremental median update time over the last 500 examples <= 1.5 x its median over examples 300-800 (bounded cost),
     and < the full refit's median update time over examples 500-600;
  A  within 200 examples after the new look appears, incremental accuracy on the new sounding look >= 0.9.

    OMP_NUM_THREADS=1 py -3.12 -I experiments/EDEN-3D/learner_compare.py [OUT_JSON]
"""
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from rei.vision import IncrementalLearner, VisualLearner, encode  # noqa: E402

FULL_MAX, N, SHIFT = 600, 3000, 1500


def view(kind, rng):
    """One synthetic view: kind 'ring' (horizontal band), 'slash' (diagonal), 'low' (horizontal band low on the stone)."""
    img = np.full((64, 64, 3), rng.uniform(120, 220), float)
    img[40:] = [90 + rng.uniform(-20, 20), 140, 60]                            # ground
    h = rng.integers(26, 36); w = rng.integers(10, 15); x0 = rng.integers(15, 35); y0 = rng.integers(12, 22)
    stone = rng.uniform(110, 170); img[y0:y0 + h, x0:x0 + w] = stone * np.array([1.0, 0.98, 0.93])
    img[y0:y0 + h, x0:x0 + w // 3] *= 1.15                                      # one lit side
    band = np.array([140, 25, 25]) * rng.uniform(0.8, 1.2); t = max(2, h // 10)
    if kind in ('ring', 'low'):
        yb = y0 + int(h * (0.45 if kind == 'ring' else 0.8)); img[yb:yb + t, x0:x0 + w] = band
    else:
        for k in range(w):
            yb = y0 + int(h * 0.3) + int(k * h * 0.4 / w); img[yb:yb + t, x0 + k] = band
    img = np.clip(img * rng.uniform(0.85, 1.15) + rng.normal(0, 4, img.shape), 0, 255).astype(np.uint8)
    fr = {'rgb': img.tobytes(), 'width': 64, 'height': 64, 'timestamp': 0, 'id': 0, 'hfov_deg': 120.0}
    return encode(fr, [x0, y0, x0 + w, y0 + h])


def main():
    rng = np.random.default_rng(7)
    evals = {k: [view(k, np.random.default_rng(1000 + i)) for i in range(200)] for k in ('ring', 'slash', 'low')}

    def bacc(m, sounds):
        pos = [m.predict(z) >= 0.5 for k in sounds for z in evals[k]]; neg = [m.predict(z) < 0.5 for z in evals['slash']]
        return (sum(pos) / len(pos) + sum(neg) / len(neg)) / 2

    def acc(m, kind):
        return sum((m.predict(z) >= 0.5) == (kind != 'slash') for z in evals[kind]) / 200
    full, inc = VisualLearner(), IncrementalLearner()
    t_full, t_inc, curve, new_look = [], [], [], None
    for i in range(1, N + 1):
        sounds = rng.random() < 0.10
        kind = ('low' if (i > SHIFT and rng.random() < 0.5) else 'ring') if sounds else 'slash'
        z = view(kind, rng); y = int(sounds)
        if i <= FULL_MAX:
            t0 = time.perf_counter(); full.learn(z, y); t_full.append(time.perf_counter() - t0)
        t0 = time.perf_counter(); inc.learn(z, y); t_inc.append(time.perf_counter() - t0)
        if i % 100 == 0:
            snd = ('ring', 'low') if i > SHIFT else ('ring',)
            row = {'i': i, 'inc_bacc': round(bacc(inc, snd), 4), 'inc_low': round(acc(inc, 'low'), 4)}
            if i <= FULL_MAX:
                row['full_bacc'] = round(bacc(full, snd), 4)
            if i > SHIFT and new_look is None and row['inc_low'] >= 0.9:
                new_look = i - SHIFT
            curve.append(row)
    med = lambda xs: statistics.median(xs) * 1000  # noqa: E731
    res = {'Q': all(r['inc_bacc'] >= r['full_bacc'] - 0.02 for r in curve if 'full_bacc' in r),
           'L': med(t_inc[-500:]) <= 1.5 * med(t_inc[300:800]) and med(t_inc[-500:]) < med(t_full[500:600]),
           'A': new_look is not None and new_look <= 200,
           'new_look_learned_after': new_look,
           'update_ms': {'inc_300_800': round(med(t_inc[300:800]), 3), 'inc_last_500': round(med(t_inc[-500:]), 3),
                         'full_0_100': round(med(t_full[:100]), 3), 'full_500_600': round(med(t_full[500:600]), 3)},
           'sizes': {'inc_buffer': [len(inc.buffer[0]), len(inc.buffer[1])], 'inc_protos': len(inc.protos), 'journal': len(inc.journal)},
           'curve': curve}
    res['switch'] = res['Q'] and res['L'] and res['A']
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'experiments/EDEN-3D/results/learner_compare.json'
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'curve'}))
    for r in curve:
        print(r)


if __name__ == '__main__':
    main()
