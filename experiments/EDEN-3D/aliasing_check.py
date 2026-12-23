"""Was lesson 1 fragile to anti-aliasing because the encoder read single points? (saved frames only, headless)

Lesson 1 gave 20/24 with a window renderer (MSAA 2x) and 12/24 with an offscreen one without anti-aliasing. Hypothesis: 8 x 16
point samples skip or alias the thin band, so the mark was unreliable without anti-aliasing. Material: the frames her test
decisions consumed in both runs (marks visible), with the boxes she used. Written before the first run (2026-12-22):

  balanced  train on half the seeds, test on the other half, both ways (rings on both sides in training)
  one side  train only on frames with the ring on one side, test on the other side, both ways (lesson 1's teaching)
Score: of two stones in a frame, the ring gets the higher prediction.
The hypothesis predicts: the sampled encoder does clearly worse without anti-aliasing (>= 0.15), and reading every pixel removes
most of that gap. If the sampled encoder reads both renderers equally well when balanced, sampling alone was not the reason.

    OMP_NUM_THREADS=1 py -3.12 -I experiments/EDEN-3D/aliasing_check.py OUT_JSON [--as-taught]
--as-taught (exploratory, added after the first run): lesson 1's own teaching, five rings on one side and one slash on the
other, drawn 60 times; tested on the frames with the ring on the other side.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from encoder_compare import fit, load  # noqa: E402
from rei.vision import ENCODERS  # noqa: E402

R = Path(__file__).resolve().parent / 'results'


def frames(run):
    out = []; skipped = 0
    for s in json.loads((R / run / 'visual_task.json').read_text(encoding='utf-8'))['seeds']:
        for t in s['rows']:
            d = t['decision']
            if t['phase'] != 'test' or not d or len(d['candidates']) != 2:
                skipped += t['phase'] == 'test'; continue
            p = [q for q in (R / run / f"seed{s['seed']}").glob('consumed_*') if q.stem.endswith(f"tick{d['timestamp']}")]
            if not p:
                skipped += 1; continue
            c = sorted(d['candidates'], key=lambda c: c['box'][0])           # left stone first
            out.append((s['seed'], t['ring_side'], load(p[0]), [x['box'] for x in c]))
    return out, skipped


def as_taught():
    out = {}
    for run in ('visual', 'visual_confirm'):
        F, _ = frames(run)
        for e, enc in ENCODERS.items():
            Z = [(side, [enc(o, b) for b in boxes]) for _, side, o, boxes in F]; rng = random.Random(0); ok = n = 0
            for _ in range(60):
                s = rng.choice(['left', 'right']); i = 0 if s == 'left' else 1
                pick = rng.sample([z for z in Z if z[0] == s], 6)
                m = fit([z[1][i] for z in pick[:5]] + [pick[5][1][1 - i]], [1] * 5 + [0])
                for side, zs in (z for z in Z if z[0] != s):
                    ok += (m.predict(zs[0]) > m.predict(zs[1])) == (side == 'left'); n += 1
            out[f'{run} {e}'] = round(ok / n, 3)
    return out


def main():
    if '--as-taught' in sys.argv:
        res = as_taught(); Path(sys.argv[1]).write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res)); return
    res = {}
    for run, name in (('visual', 'msaa'), ('visual_confirm', 'no_msaa')):
        F, skipped = frames(run); res[name] = {'frames': len(F), 'skipped': skipped, 'ring_left': sum(f[1] == 'left' for f in F)}
        for e, enc in ENCODERS.items():
            Z = [(seed, side, [enc(o, b) for b in boxes]) for seed, side, o, boxes in F]

            def score(train, test):
                X = [z for _, _, zs in train for z in zs]; y = [int((k == 0) == (side == 'left')) for _, side, _ in train for k in (0, 1)]
                m = fit(X, y); return [(m.predict(zs[0]) > m.predict(zs[1])) == (side == 'left') for _, side, zs in test]
            half = lambda k: [z for z in Z if z[0] % 2 == k]  # noqa: E731
            side = lambda s: [z for z in Z if z[1] == s]  # noqa: E731
            bal = score(half(0), half(1)) + score(half(1), half(0)); one = score(side('left'), side('right')) + score(side('right'), side('left'))
            res[name][e] = {'balanced': [sum(bal), len(bal)], 'one_side': [sum(one), len(one)]}
    Path(sys.argv[1]).write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
