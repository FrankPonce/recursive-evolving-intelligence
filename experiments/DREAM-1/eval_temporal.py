"""DREAM-1 temporal evaluation (development, descriptive): does sleep data generated from REI's PAST knowledge predict
the programs she found LATER? DreamCoder's premise is exactly this: dreams sampled from the current library should
train a recognition model that helps on tasks not yet solved.

  past    REI's living lineage at checkpoint --past (read-only): its solutions, named library and acquired memories
          (the library at that checkpoint was mined only from solutions found up to then: no leakage from the future)
  future  solutions in checkpoint --future that are not in --past (REI's later, real acquisitions)
  data    one DREAM-1 batch from `past` (replays R, dreams D, specializations S)
  metric  mean bits per node of the future programs (library calls inlined with the future library, so names born
          later are not free) under a bigram recognition model Q(child | parent, argidx [, coarse io signature]) fitted
          on each arm: R, R+D, R+D+S, D. Several smoothing constants. With MBX's rei/guidance importable
          (--guidance-path), also GUIDE-1's value-ranking AUC on the future programs' examples.

  python -I experiments/DREAM-1/eval_temporal.py OUT --past 0003 --future 0007 [--dreams 2000] [--guidance-path P]
"""
import argparse
import glob
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def checkpoint(prefix):
    f = sorted(glob.glob(str(ROOT / 'lineage' / 'rei' / 'checkpoints' / f'{prefix}-*.json')))
    if len(f) != 1:
        raise SystemExit(f'checkpoint {prefix}: {f}')
    d = json.loads(Path(f[0]).read_text(encoding='utf-8'))
    s = d['rei'].get('solver') or {}
    return SimpleNamespace(pool=s.get('pool') or [], solutions=s.get('solutions') or [], library=s.get('library') or [],
                           g=SimpleNamespace(state=d), name=Path(f[0]).name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--past', default='0003')
    ap.add_argument('--future', default='0007')
    ap.add_argument('--dreams', type=int, default=2000)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--guidance-path', default=None)
    ap.add_argument('--alphas', default='0.05,0.5,2.0')
    a = ap.parse_args()
    import rei
    if a.guidance_path:
        rei.__path__.append(a.guidance_path)
    from rei import replay
    from exnihilo.cosmos import dump
    from eval_guide1 import bigram_bits, inline
    past, fut = checkpoint(a.past), checkpoint(a.future)
    out = Path(a.out)
    man = replay.generate(past, cfg=replay.Config(seed=a.seed, dreams=a.dreams, depth3=True), out_dir=out / 'past',
                          force=True, note=f'eval_temporal past={past.name}')
    seen = {dump(p) for p in past.solutions}
    later = [p for p in fut.solutions if dump(p) not in seen]
    flib = replay.library_of(fut)
    srcs = [replay.Source(f'future:{i}', 'solution', p) for i, p in enumerate(later)]
    tman = replay.generate(sources=srcs, lib=flib, cfg=replay.Config(seed=a.seed, dreams=0, specialize=False),
                           out_dir=out / 'future', force=True, note=f'eval_temporal future={fut.name} (test targets)')
    recs = list(replay.read_records(out / 'past'))
    test = list(replay.read_records(out / 'future'))
    tgt = lambda r: {'bigrams': replay.bigrams(inline(r['program'], r['deps'])), 'properties': r['properties']}
    arms = {'R': [r for r in recs if r['kind'] == 'replay'],
            'RD': [r for r in recs if r['kind'] in ('replay', 'dream')],
            'RDS': recs, 'D': [r for r in recs if r['kind'] == 'dream']}
    T = [tgt(r) for r in test]
    res = {'past': past.name, 'future': fut.name, 'past_batch': man['batch'], 'future_targets': len(T),
           'later_solutions': len(later), 'arms': {k: len(v) for k, v in arms.items()}, 'bits': {}}
    for al in [float(x) for x in a.alphas.split(',')]:
        res['bits'][al] = {k: bigram_bits([tgt(r) for r in v], T, al) for k, v in arms.items()}
    if a.guidance_path:
        import numpy as np
        from rei.guidance import train as G
        ex = replay.to_guide1(out / 'past', seed=0, max_candidates=1500)
        tex = replay.to_guide1(out / 'future', seed=0, max_candidates=1500)
        Xt, yt = G._matrix(tex)
        res['auc'] = {}
        for k, v in arms.items():
            ids = {r['id'] for r in v}
            X, y = G._matrix([e for e in ex if e['provenance']['dream1'] in ids])
            w, b = G.fit_lr(X, y)
            res['auc'][k] = round(float(G.auc(list(1 / (1 + np.exp(-(Xt @ w + b)))), list(yt))), 4)
    text = json.dumps(res, indent=1, sort_keys=True) + '\n'
    with open(out / 'eval_temporal.json', 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    print(text)


if __name__ == '__main__':
    main()
