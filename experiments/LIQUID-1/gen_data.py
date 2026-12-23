"""LIQUID-1 data: observation streams -> per-object sequences and evaluation events (pickled; no RGB, no hidden state).

    python -I experiments/LIQUID-1/gen_data.py OUT_DIR [--kin-train 800] [--kin-val 120] [--kin-test 240]
                                               [--planet-train 6] [--planet-test 3] [--planet-acts 300] [--workers 4]
Seeds (disjoint layouts): kinematic train 0.., val 50000.., test 90000..; planet world seeds train 1.., test 101..
(a planet seed regenerates the landscape's scattered layout; starting places differ by seed). Half of the kinematic
streams sample observations at irregular intervals; test streams are 2x longer (long occlusions, accumulated drift).
Events per test sequence: natural reappearances, and synthetic occlusions of 5, 20 and 60 frames ending on a sighting
whose span the object was visible through. Conditions recorded per event (evaluation only): source, moving (kinematic
world truth label), irregular, span frames, elapsed ticks, distance walked and steps turned while hidden.
"""
import argparse
import json
import pickle
import random
import sys
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _kin(args):
    seed, frames, irregular = args
    from rei.liquid import streams, features as F
    st = streams.kinematic_stream(seed, frames=frames, irregular=irregular)
    truth = st[-1]['_truth']
    for fr in st:
        fr.pop('_truth', None)
    return {'source': 'kinematic', 'seed': seed, 'irregular': irregular, 'seqs': F.object_sequences(st), 'truth': truth}


def _planet(args):
    seed, acts, start = args
    from rei.liquid import streams, features as F
    st = streams.planet_stream(seed=seed, acts=acts, start=start)
    return {'source': 'planet', 'seed': seed, 'irregular': False, 'seqs': F.object_sequences(st), 'truth': {}}


def events(stream_rec, rng):
    from rei.liquid import features as F
    out = []
    for tok, s in stream_rec['seqs'].items():
        moving = stream_rec['truth'].get(tok, 'unknown') not in ('static', 'unknown')
        for k, gap in F.reappearances(s):
            out.append({'token': tok, 'k_end': k, 'span': 1, 'type': 'natural', 'gap_frames': gap})
        seen_idx = [k for k, v in enumerate(s['seen']) if v]
        for span in (5, 20, 60):
            cands = [k for k in seen_idx if k - span >= 1 and all(s['seen'][k - span:k + 1])]
            if cands:
                k = rng.choice(cands)
                out.append({'token': tok, 'k_end': k, 'span': span, 'type': 'synthetic', 'gap_frames': span})
        for e in out:
            if e['token'] == tok:
                e['moving'] = moving
    for e in out:
        s = stream_rec['seqs'][e['token']]
        lo = e['k_end'] - e['gap_frames'] if e['type'] == 'natural' else e['k_end'] - e['span']
        lo = max(lo, 0)
        e['ticks_hidden'] = s['ticks'][e['k_end']] - s['ticks'][lo]
        e['walked_mm'] = sum(abs(s['x'][k][5]) * 500 * (s['ticks'][k] - s['ticks'][k - 1]) for k in range(lo + 1, e['k_end'] + 1))
        e['turned_steps'] = sum(abs(s['x'][k][11] * 16) for k in range(lo + 1, e['k_end'] + 1) if s['x'][k][8])
        e.update(source=stream_rec['source'], seed=stream_rec['seed'], irregular=stream_rec['irregular'])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--kin-train', type=int, default=800); ap.add_argument('--kin-val', type=int, default=120)
    ap.add_argument('--kin-test', type=int, default=240); ap.add_argument('--planet-train', type=int, default=6)
    ap.add_argument('--planet-test', type=int, default=3); ap.add_argument('--planet-acts', type=int, default=300)
    ap.add_argument('--workers', type=int, default=1)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    jobs = {'train': [('k', (s, 200, s % 2 == 1)) for s in range(a.kin_train)] +
                     [('p', (1 + s, a.planet_acts, 3 * s)) for s in range(a.planet_train)],
            'val': [('k', (50000 + s, 200, s % 2 == 1)) for s in range(a.kin_val)],
            'test': [('k', (90000 + s, 400, s % 2 == 1)) for s in range(a.kin_test)] +
                    [('p', (101 + s, a.planet_acts, 7 * s)) for s in range(a.planet_test)]}
    manifest = {}
    for split, js in jobs.items():
        fn = [(_kin if t == 'k' else _planet, arg) for t, arg in js]
        if a.workers > 1:
            with get_context('spawn').Pool(a.workers) as pool:
                recs = pool.starmap(_call, fn)
        else:
            recs = [_call(f, arg) for f, arg in fn]
        rng = random.Random(f'liquid-events-{split}')
        evs = [e for r in recs for e in events(r, rng)] if split != 'train' else []
        with open(out / f'{split}.pkl', 'wb') as f:
            pickle.dump({'streams': recs, 'events': evs}, f)
        manifest[split] = {'streams': len(recs), 'sequences': sum(len(r['seqs']) for r in recs), 'events': len(evs),
                           'by_source': {s: sum(r['source'] == s for r in recs) for s in ('kinematic', 'planet')}}
        print(split, manifest[split], flush=True)
    (out / 'manifest.json').write_text(json.dumps({'args': vars(a), 'splits': manifest}, indent=1), encoding='utf-8')


def _call(f, arg):
    return f(arg)


if __name__ == '__main__':
    main()
