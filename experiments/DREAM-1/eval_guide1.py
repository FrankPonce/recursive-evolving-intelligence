"""DREAM-1 evaluation (development, descriptive): does dream data help GUIDE-1 rank useful intermediate values on REI's
own held-out solutions?

DreamCoder's claim (supplement S4.6): fantasies give the recognition model a large, varied dataset, which matters for
data efficiency. The analogue here, entirely offline:
  test   GUIDE-1 examples (MBX's from_program) from a held-out 20 % of the REPLAY records (REI's actual solutions)
  arms   R    replays only (the other 80 %)
         RD   R plus dreams
         RDS  R plus dreams plus cross-type specializations
         D    dreams only (no replays)
Leakage control: a dream or specialization whose ancestry (origin.parents, transitively) contains a held-out replay is
excluded from every arm, and the split is by record (all examples of one record fall on one side). Metrics: MBX's trainer's AUC on
the test examples (BUSTLE value ranking), and mean bits per node of the held-out programs under a bigram recognition
model Q(child | parent, argidx [, io signature]) fitted on each arm (DreamCoder's own recognition target). Several split seeds; the mean and range are reported. This is a development
diagnostic, not a confirmatory test: the real test is solves at equal work with GUIDE-1 in search (MBX, Verda).

  python -I experiments/DREAM-1/eval_guide1.py BATCH_DIR [--guidance-path D:/Repos/rei-wt-mainmerge/rei] [--splits 3]
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def ancestry(recs):
    by_id = {r['id']: r for r in recs}
    memo = {}

    def anc(i):
        if i in memo:
            return memo[i]
        memo[i] = set()
        out = set()
        for p in (by_id[i]['origin'].get('parents') or []) if i in by_id else []:
            out |= {p} | anc(p)
        memo[i] = out
        return out
    return {r['id']: anc(r['id']) for r in recs}


def inline(p, deps, depth=0):
    """p with every named library call replaced by its body (bodies are list -> list over their input)."""
    if not (isinstance(p, list) and p and isinstance(p[0], str)) or p == ['input'] or depth > 12:
        return p
    kids = [inline(c, deps, depth) for c in p[1:]]
    if p[0] in deps:
        from rei.replay import compose
        return compose(inline(deps[p[0]], deps, depth + 1), kids[0])
    return [p[0], *kids]


def coarse(sig):
    """length relation and permutation entries of the property signature (MBX registry v1 indices 1, 2, 3, 10)."""
    return tuple(sig[i] for i in (1, 2, 3, 10) if i < len(sig))


def bigram_bits(train, test, alpha=0.5):
    """DreamCoder's recognition target as a count model: Q(child | parent, argidx) (unconditional) and Q(child | parent,
    argidx, io signature) backed off to it (conditional), additive smoothing over the full vocabulary. Returns mean bits
    per node of the test programs (canonical targets)."""
    import math
    vocab = {b[1] for r in train + test for b in r['bigrams']}
    V = len(vocab) + 1
    uni, cond, cu, cc = {}, {}, {}, {}
    for r in train:
        sig = coarse(r['properties'])
        for par, ch, ar in r['bigrams']:
            k = (par, ar); uni.setdefault(k, {}); uni[k][ch] = uni[k].get(ch, 0) + 1; cu[k] = cu.get(k, 0) + 1
            kc = (par, ar, sig); cond.setdefault(kc, {}); cond[kc][ch] = cond[kc].get(ch, 0) + 1; cc[kc] = cc.get(kc, 0) + 1
    bu = bc = n = 0
    for r in test:
        sig = coarse(r['properties'])
        for par, ch, ar in r['bigrams']:
            k = (par, ar); pu = (uni.get(k, {}).get(ch, 0) + alpha) / (cu.get(k, 0) + alpha * V)
            kc = (par, ar, sig); m = cc.get(kc, 0)
            pc = (cond.get(kc, {}).get(ch, 0) + 4 * pu) / (m + 4)          # Dirichlet backoff to the unconditional
            bu -= math.log2(pu); bc -= math.log2(pc); n += 1
    return round(bu / max(1, n), 4), round(bc / max(1, n), 4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('batch')
    ap.add_argument('--guidance-path', default=None, help="a directory holding MBX's rei/guidance (until it is merged)")
    ap.add_argument('--splits', type=int, default=3)
    ap.add_argument('--max-candidates', type=int, default=1500)
    ap.add_argument('--json', default=None)
    ap.add_argument('--alpha', type=float, default=0.5)
    a = ap.parse_args()
    import rei
    if a.guidance_path:
        rei.__path__.append(a.guidance_path)
    import numpy as np
    from rei import replay
    from rei.guidance import train as T
    recs = list(replay.read_records(a.batch))
    anc = ancestry(recs)
    ex = replay.to_guide1(a.batch, seed=0, max_candidates=a.max_candidates)
    by_rec = {}
    for e in ex:
        by_rec.setdefault(e['provenance']['dream1'], []).append(e)
    kind = {r['id']: r['kind'] for r in recs}
    by_id = {r['id']: r for r in recs}
    targets = {}
    for task, tgt in replay.training_examples(a.batch):
        rec = by_id[tgt['id']]
        targets[tgt['id']] = {'bigrams': replay.bigrams(inline(tgt['program'], rec['deps'])),
                              'properties': task['properties']}
    replays = sorted(r['id'] for r in recs if r['kind'] == 'replay' and r['id'] in by_rec)
    results = []
    for s in range(a.splits):
        rr = random.Random(f'dream1-eval-{s}'); ids = replays[:]; rr.shuffle(ids)
        test = set(ids[:len(ids) // 5]); train_r = set(ids[len(ids) // 5:])
        clean = {i for i in by_rec if kind[i] != 'replay' and not (anc[i] & test)}
        arms = {'R': train_r, 'RD': train_r | {i for i in clean if kind[i] == 'dream'},
                'RDS': train_r | clean, 'D': {i for i in clean if kind[i] == 'dream'}}
        test_ex = [e for i in sorted(test) for e in by_rec[i]]
        Xt, yt = T._matrix(test_ex)
        row = {'split': s, 'test_records': len(test), 'test_examples': len(test_ex), 'excluded_leaky':
               sum(1 for i in by_rec if kind[i] != 'replay' and anc[i] & test)}
        for arm, keep in arms.items():
            tr = [e for i in sorted(keep) for e in by_rec[i]]
            X, y = T._matrix(tr)
            w, b = T.fit_lr(X, y)
            sc = 1.0 / (1.0 + np.exp(-(Xt @ w + b)))
            tr_recs = [targets[i] for i in sorted(keep)]
            bu, bc = bigram_bits(tr_recs, [targets[i] for i in sorted(test)], a.alpha)
            row[arm] = {'records': len(keep), 'examples': len(tr), 'auc': round(float(T.auc(list(sc), list(yt))), 4),
                        'bits_uncond': bu, 'bits_cond': bc}
        results.append(row)
        print(json.dumps(row))
    mean = lambda arm, k: round(sum(r[arm][k] for r in results) / len(results), 4)
    summ = {arm: {'mean_auc': mean(arm, 'auc'), 'min_auc': min(r[arm]['auc'] for r in results),
                  'mean_bits_uncond': mean(arm, 'bits_uncond'), 'mean_bits_cond': mean(arm, 'bits_cond')}
            for arm in ('R', 'RD', 'RDS', 'D')}
    print(json.dumps(summ))
    if a.json:
        with open(a.json, 'w', encoding='utf-8', newline='') as f:
            f.write(json.dumps({'splits': results, 'summary': summ, 'batch': str(a.batch)}, indent=1) + '\n')


if __name__ == '__main__':
    main()
