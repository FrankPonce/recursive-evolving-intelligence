"""NEURO-C2 offline training (numpy; CrossBeam-style on-policy iterations). Generated tasks from KNOWN programs only
(rei/neuro_c2.generate_task); no development or benchmark material is read.

    python -I experiments/NEURO-C2/train.py OUT_MODEL.json [--iters 3] [--tasks 150] [--seed 1] [--eval 60]

Each iteration: collect samples with the current model (deterministic beam; a ground-truth tuple missing from the beam
is added as the positive and counted as a missed action), then fit each (operator, position) pointer scorer by
softmax regression over the masked candidates (full-batch gradient descent, L2). Evaluation on held-out generated tasks
(a different seed): positive-in-beam rate and search solve rate within a fixed real-time budget per task.
"""
import argparse
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def fit(samples, prev=None, steps=300, lr=0.5, l2=1e-3):
    import numpy as np
    from rei import neuro_c2 as N
    by = defaultdict(list)
    for s in samples:
        by[s['key']].append(s)
    w = dict((prev or {}).get('w', {}))
    for key, ss in sorted(by.items()):
        d = len(ss[0]['rows'][0])
        W = np.array(w.get(key, [0.0] * d), dtype=float)
        mats = [(np.array(s['rows'], dtype=float), s['positive']) for s in ss]
        for _ in range(steps):
            g = l2 * W
            for M, pos in mats:
                z = M @ W; z -= z.max(); p = np.exp(z); p /= p.sum()
                g += (M.T @ p - M[pos]) / len(mats)
            W -= lr * g
        w[key] = [round(float(v), 6) for v in W]               # fixed rounding: identical scores everywhere
    return {'feature_version': N.FEATURE_VERSION, 'w': w}


def evaluate(model, n, seed, seconds=1.0):
    from exnihilo import search as S
    from rei import neuro_c2 as N
    from rei.solver import ab_ctx
    rng = random.Random(seed); solved = tried = 0
    while tried < n:
        g = N.generate_task(rng, depth=1 if rng.random() < 0.6 else 2)
        if g is None:
            continue
        task, _ = g; tried += 1
        xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
        with ab_ctx():
            e = S.Enumerator({'t': {'train': xs, 'probe': xs}}, []); e.run(0.0); e.run(0.05)
            pool = N.pool_from_enumerator(e, xs, ys, cap=150)
            p = N.search(pool, task, time.perf_counter() + seconds, time.perf_counter, model, random.Random(tried))
        solved += p is not None
    return {'tasks': tried, 'solved': solved}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--iters', type=int, default=3)
    ap.add_argument('--tasks', type=int, default=150); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--eval', type=int, default=60)
    a = ap.parse_args()
    from rei import engine  # noqa: F401
    from rei import neuro_c2 as N
    from rei.solver import language
    log = []
    model = None
    with language():
        base = evaluate(None, a.eval, 10_000 + a.seed)
        log.append({'iter': 0, 'eval_untrained': base})
        print('untrained', base, flush=True)
        allsamp = []
        for it in range(1, a.iters + 1):
            t0 = time.time()
            samples, info = N.collect(a.tasks, a.seed * 100 + it, model)
            allsamp += samples
            model = fit(allsamp, model)
            ev = evaluate(model, a.eval, 10_000 + a.seed)
            rec = {'iter': it, 'collect': info, 'samples': len(allsamp), 'eval': ev, 'seconds': round(time.time() - t0, 1)}
            log.append(rec); print(rec, flush=True)
    model.update(version='nc2-' + __import__('hashlib').sha256(json.dumps(model['w'], sort_keys=True).encode()).hexdigest()[:12],
                 trained_on='generated tasks from known programs (rei/neuro_c2.generate_task), seeds '
                            f'{a.seed * 100 + 1}..{a.seed * 100 + a.iters}', training_log=log)
    Path(a.out).write_text(json.dumps(model, sort_keys=True), encoding='utf-8')
    print('wrote', a.out)


if __name__ == '__main__':
    main()
