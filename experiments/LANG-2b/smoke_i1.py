"""LANG-2b I1 development smoke: REI's full ordinary solve (deduce -> bidir -> REI-best, native2, work budget) on
SYNTHETIC single-concept tasks written here (not reference material), from a captured development REI state, with
induction off (B0) and on (I1), at 1x and 4x the ordinary 10-reference-second allowance. Private branches
(rei/intervene.branch): nothing is learned, contamination is checked, hidden cases are judged uncharged.

This is a smoke (does I1 run inside the real solver, charged and deterministic, and what does it reach?), not the
preregistered Stage A, whose target set T is custodian-defined.

    py -3.12 -I smoke_i1.py OUT_JSON --capture DEV_CAPTURE.pkl.gz [--scales 1,4]
"""
import gzip
import json
import pickle
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'MBX-A0-S0-diagnostics'))
import run as D  # noqa: E402

CONCEPTS = {     # synthetic, written for this smoke; grouped by the construct they need
    'window: neighbour sum': lambda xs: [(xs[i - 1] if i else xs[i]) + (xs[i + 1] if i + 1 < len(xs) else xs[i]) for i in range(len(xs))],
    'window: max of neighbours': lambda xs: [max(xs[i - 1] if i else xs[i], xs[i + 1] if i + 1 < len(xs) else xs[i]) for i in range(len(xs))],
    'window: x minus left': lambda xs: [xs[i] - (xs[i - 1] if i else xs[i]) for i in range(len(xs))],
    'window: 2x - right': lambda xs: [2 * xs[i] - (xs[i + 1] if i + 1 < len(xs) else xs[i]) for i in range(len(xs))],
    'pairs: sum of adjacent': lambda xs: [xs[i] + xs[i + 1] for i in range(len(xs) - 1)],
    'pairs: difference + 3': lambda xs: [xs[i + 1] - xs[i] + 3 for i in range(len(xs) - 1)],
    'pairs: product mod 10': lambda xs: [(xs[i] * xs[i + 1]) % 10 for i in range(len(xs) - 1)],
    'triples: middle sum': lambda xs: [xs[i - 1] + xs[i] + xs[i + 1] for i in range(1, len(xs) - 1)],
    'map: 3x + 1 mod 7': lambda xs: [(3 * v + 1) % 7 for v in xs],
    'map: x squared minus x': lambda xs: [v * v - v for v in xs],
    'map: (x + 4) div 3': lambda xs: [(v + 4) // 3 for v in xs],
    'map: plain +5 (deduce already)': lambda xs: [v + 5 for v in xs],
}


def task_of(fn, seed):
    rng = random.Random(seed)

    def draw(lo, hi):
        return [rng.randint(lo, hi) for _ in range(rng.randint(4, 9))]
    return {'id': 'SMOKE', 'level': 1, 'cases': [{'input': x, 'output': fn(x)} for x in (draw(0, 30) for _ in range(8))],
            'hidden': [{'input': x, 'output': fn(x)} for x in (draw(0, 60) for _ in range(12))]}


def main():
    out = Path(sys.argv[1])
    D._init('native2')
    from rei import deduce, induce, intervene as I
    cap0 = pickle.load(gzip.open(D.opt('--capture')))
    scales = [float(s) for s in D.opt('--scales', '1,4').split(',')]
    rows = []
    for k, (name, fn) in enumerate(CONCEPTS.items()):
        task = task_of(fn, 100 + k)
        cap = dict(cap0, task=pickle.dumps(task))
        for arm in ('B0', 'I1'):
            for sc in scales:
                patches = [] if arm == 'B0' else [(deduce, 'INDUCE', induce.Inducer('I1'))]
                b = I.branch(cap, patches=patches, seconds_scale=sc)
                rows.append({'concept': name, 'arm': arm, 'scale': sc, 'fit': b['program'] is not None,
                             'hidden_ok': bool(b.get('hidden_ok')), 'via': b.get('via'),
                             'units': (b['solve'] or {}).get('units'), 'contaminated': b['contaminated'],
                             'program_size': None if b['program_full'] is None else _size(b['program_full'])})
                print(json.dumps(rows[-1]), flush=True)
    summary = {}
    for arm in ('B0', 'I1'):
        for sc in scales:
            rs = [r for r in rows if r['arm'] == arm and r['scale'] == sc]
            summary[f'{arm} @ {sc}x'] = {'hidden-valid': sum(r['hidden_ok'] for r in rs), 'visible fit': sum(r['fit'] for r in rs),
                                         'via deduce': sum(r['via'] == 'deduce' for r in rs),
                                         'contaminated': sum(r['contaminated'] for r in rs), 'of': len(rs)}
    out.write_text(json.dumps({'summary': summary, 'rows': rows}, indent=1))
    print(json.dumps(summary, indent=1))


def _size(t):
    return 1 + sum(_size(c) for c in t[1:] if isinstance(c, list)) if isinstance(t, list) else 0


if __name__ == '__main__':
    main()
