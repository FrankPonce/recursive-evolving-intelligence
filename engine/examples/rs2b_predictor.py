"""RS2-B — learned prediction of developmental value (Cosmos; 2026-12-01; dev pilot).

Astra: expensive counterfactual evaluations should not be thrown away; use them as training evidence for a cheap
predictor of which macros are developmentally valuable, then apply it to FRESH worlds without retraining.

  1. Training worlds (ids 0..N-1 per family): checkpoint + pool exactly as in RS2; each macro gets cheap features
     from probes, and an expensive label = randomized-subset counterfactual credit (subsets x rollout steps).
  2. Predictors, fit on the pooled training macros of all families:
       ridge      linear ridge regression on standardized features (pure Python)
       stump      the single feature (and sign) with the best rank agreement to the labels (executable symbolic rule)
       afford     the existing heuristic (features['gain']), no training
  3. Test worlds (ids 100..100+N-1, never seen in training): each policy keeps K macros; the predictor pays only its
     probe steps; downstream exploration of B - cost steps; hidden-target endpoint. Training cost is reported
     separately (one-time, amortizable across all test worlds).

  python examples/rs2b_predictor.py run OUT.json [--worlds 12] [--reps 4] [--workers 18] [--subsets 32] [--rollout 2000]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rs1_v2 as R  # noqa: E402
import rs2_counterfactual as C  # noqa: E402

FEATS = ('gain', 'craft', 'applicable', 'length', 'cross', 'reuse', 'kinds', 'crafts_in', 'gathers_in')
VARIANTS = ('distract', 'decoy', 'entangled', 'complementary')
POLICIES = ('none', 'random', 'afford', 'ridge', 'stump', 'cf-item')
# v2 controls (Astra): shuffled labels, minimal 2-feature ridge, leave-one-family-out, learning curve, and afford with
# extra downstream steps (prices the predictor's gain in environment steps, for amortization)
CONTROLS = ('ridge-shuf', 'ridge2', 'ridge-lofo', 'ridge-n3', 'ridge-n6', 'afford+2k', 'afford+4k', 'afford+8k')


def features(w, pool, hist, states, seed, probes):
    rng = random.Random(seed); F = []; cost = 0
    for p in pool:
        m = p['macro']; craft = gain = appl = 0.0; n = 0
        for s in rng.sample(states, min(probes, len(states))):
            a0 = len(R.actions(w, s)); t0 = len(s[1]); full = True
            for a in m:
                a = tuple(a)
                if a not in R.actions(w, s): full = False; break
                s = R.step(w, s, a); cost += 1
            n += 1; craft += len(s[1]) > t0; gain += len(R.actions(w, s)) - a0; appl += full
        F.append({'gain': gain / n, 'craft': craft / n, 'applicable': appl / n, 'length': len(m), 'cross': float(p['cross']),
                  'reuse': C.occurrences(hist, m), 'kinds': len({a[0] for a in m}), 'crafts_in': sum(a[0] == 'c' for a in m),
                  'gathers_in': sum(a[0] == 'g' for a in m)})
    return F, cost


def checkpoint(v, wi, s1):
    w = R.make_world(1000 + wi, v); _, tg = R.enabling_value(w)
    _, pool, hist, states = C.explore(w, s1, seed=wi * 7919, collect=True)
    return w, set(tg), C.dedupe(pool, 32), hist, states


def label_job(a):
    v, wi, o = a
    w, _, pool, hist, states = checkpoint(v, wi, o['s1'])
    F, _ = features(w, pool, hist, states, wi, o['probes'])
    rng = random.Random(wi); idx = list(range(len(pool))); runs = []
    for j in range(o['subsets']):
        sub = rng.sample(idx, min(o['k'], len(idx)))
        got, _, _, _ = C.explore(w, o['rollout'], wi * 1000 + j, [pool[i]['macro'] for i in sub]); runs.append((sub, len(got)))
    mean = sum(r[1] for r in runs) / len(runs); out = []
    for i in idx:
        inn = [r[1] for r in runs if i in r[0]]
        if inn: out.append((F[i], sum(inn) / len(inn) - mean))
    return {'variant': v, 'world': wi, 'samples': out, 'cost_steps': o['subsets'] * o['rollout']}


def solve(A, b):
    n = len(b); M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c and M[c][c]:
                f = M[r][c] / M[c][c]; M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] if M[i][i] else 0.0 for i in range(n)]


def fit(samples, lam=1.0, feats=FEATS):
    X = [[f[k] for k in feats] for f, _ in samples]; y = [v for _, v in samples]; d = len(feats)
    mu = [sum(r[j] for r in X) / len(X) for j in range(d)]
    sd = [max(1e-9, (sum((r[j] - mu[j]) ** 2 for r in X) / len(X)) ** 0.5) for j in range(d)]
    Z = [[(r[j] - mu[j]) / sd[j] for j in range(d)] for r in X]
    A = [[sum(z[i] * z[j] for z in Z) + (lam if i == j else 0) for j in range(d)] for i in range(d)]
    bvec = [sum(z[i] * t for z, t in zip(Z, y)) for i in range(d)]; wts = solve(A, bvec)
    def rank_agree(j):  # Spearman-like agreement of feature j with labels
        def ranks(v): o = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); [r.__setitem__(i, k) for k, i in enumerate(o)]; return r
        a = ranks([r[j] for r in X]); b = ranks(y); n = len(y); ma = sum(a) / n
        cov = sum((x - ma) * (z - ma) for x, z in zip(a, b)); var = sum((x - ma) ** 2 for x in a) or 1
        return cov / var
    agree = {feats[j]: round(rank_agree(j), 3) for j in range(d)}
    best = max(agree, key=lambda k: abs(agree[k]))
    return {'ridge': {'mu': mu, 'sd': sd, 'w': wts, 'feats': list(feats)}, 'stump': {'feature': best, 'sign': 1 if agree[best] > 0 else -1}, 'agreement': agree}


def score(model, pol, f):
    if pol == 'afford': return f['gain']
    if pol == 'stump': return model['stump']['sign'] * f[model['stump']['feature']]
    r = model['ridge']; return sum(wt * (f[k] - m) / s for wt, k, m, s in zip(r['w'], r.get('feats', FEATS), r['mu'], r['sd']))


def test_job(a):
    v, wi, rep, o, model = a
    w, tg, pool, hist, states = checkpoint(v, wi, o['s1']); rows = []
    F, fcost = features(w, pool, hist, states, wi * 100 + rep, o['probes'])
    for pol in POLICIES:
        rng = random.Random(wi * 100 + rep); idx = list(range(len(pool)))
        if pol == 'none' or not pool: keep, cost = [], 0
        elif pol == 'random': keep, cost = [pool[i]['macro'] for i in rng.sample(idx, min(o['k'], len(idx)))], 0
        elif pol == 'cf-item':
            keep, cost = C.retain(w, 'cf-item', pool, hist, states, o['k'], wi * 100 + rep, 8, 500, o['probes'])
        else:
            keep = [pool[i]['macro'] for i in sorted(idx, key=lambda i: (-score(model, pol, F[i]), rng.random()))[:o['k']]]; cost = fcost
        got, _, _, _ = C.explore(w, max(0, o['budget'] - cost), seed=wi * 100 + rep + 50_000, macros=keep)
        rows.append({'variant': v, 'world': wi, 'rep': rep, 'policy': pol, 'charged_steps': cost, 'targets_total': len(tg),
                     'targets': sum(t in got for t in tg)})
    return rows


def test_job_v2(a):
    v, wi, rep, o, M = a
    w, tg, pool, hist, states = checkpoint(v, wi, o['s1']); rows = []
    F, fcost = features(w, pool, hist, states, wi * 100 + rep, o['probes'])
    for pol in ('none', 'random', 'afford', 'ridge') + CONTROLS:
        rng = random.Random(wi * 100 + rep); idx = list(range(len(pool))); extra = 0
        if pol == 'none' or not pool: keep, cost = [], 0
        elif pol == 'random': keep, cost = [pool[i]['macro'] for i in rng.sample(idx, min(o['k'], len(idx)))], 0
        else:
            if pol.startswith('afford'):
                model, sp = None, 'afford'; extra = int(pol.split('+')[1][:-1]) * 1000 if '+' in pol else 0
            else:
                model, sp = M[f'{pol}:{v}' if pol == 'ridge-lofo' else pol], 'ridge'
            keep = [pool[i]['macro'] for i in sorted(idx, key=lambda i: (-score(model, sp, F[i]), rng.random()))[:o['k']]]; cost = fcost
        got, _, _, _ = C.explore(w, max(0, o['budget'] - cost + extra), seed=wi * 100 + rep + 50_000, macros=keep)
        rows.append({'variant': v, 'world': wi, 'rep': rep, 'policy': pol, 'charged_steps': cost - extra, 'targets_total': len(tg),
                     'targets': sum(t in got for t in tg)})
    return rows


def main_controls(argv):
    """Controls run: labels computed once (or loaded from --labels), many fits, one test pass on fresh worlds."""
    out = Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    NW = int(opt('--worlds', 12)); reps = int(opt('--reps', 4)); W = int(opt('--workers', 18)); lab_path = opt('--labels', None)
    o = {'s1': 3000, 'budget': 8000, 'k': 4, 'probes': 12, 'subsets': int(opt('--subsets', 32)), 'rollout': int(opt('--rollout', 2000))}
    t0 = time.perf_counter()
    if lab_path and Path(lab_path).exists(): lab = json.loads(Path(lab_path).read_text(encoding='utf-8'))
    else:
        with Pool(W) as p: lab = p.map(label_job, [(v, wi, o) for v in VARIANTS for wi in range(NW)], chunksize=1)
        if lab_path: Path(lab_path).write_text(json.dumps(lab), encoding='utf-8')
    S = lambda pred: [s for L in lab if pred(L) for s in L['samples']]
    allS = S(lambda L: True); ys = [v for _, v in allS]; random.Random(99).shuffle(ys); shuf = [(f, y) for (f, _), y in zip(allS, ys)]
    M = {'ridge': fit(allS), 'ridge-shuf': fit(shuf), 'ridge2': fit(allS, feats=('gain', 'gathers_in')),
         'ridge-n3': fit(S(lambda L: L['world'] < 3)), 'ridge-n6': fit(S(lambda L: L['world'] < 6))}
    for v in VARIANTS: M[f'ridge-lofo:{v}'] = fit(S(lambda L, v=v: L['variant'] != v))
    jobs = [(v, 100 + wi, r, o, M) for v in VARIANTS for wi in range(NW) for r in range(reps)]
    with Pool(W) as p: rows = [x for rs in p.map(test_job_v2, jobs, chunksize=1) for x in rs]
    pols = ('none', 'random', 'afford', 'ridge') + CONTROLS; summ = {}; pairs = {}
    for v in VARIANTS:
        pw = {}
        for pol in pols:
            Rw = [x for x in rows if x['variant'] == v and x['policy'] == pol]
            pw[pol] = [100 * sum(x['targets'] / max(x['targets_total'], 1) for x in Rw if x['world'] == 100 + wi) / reps for wi in range(NW)]
            summ[f'{v}:{pol}'] = round(sum(pw[pol]) / NW, 1)
        for a, b in [('ridge', 'afford'), ('ridge-shuf', 'afford'), ('ridge', 'ridge-shuf'), ('ridge2', 'afford'), ('ridge', 'ridge2'),
                     ('ridge-lofo', 'afford'), ('ridge-n3', 'afford'), ('ridge-n6', 'afford'),
                     ('ridge', 'afford+2k'), ('ridge', 'afford+4k'), ('ridge', 'afford+8k')]:
            d = [x - y for x, y in zip(pw[a], pw[b])]
            pairs[f'{v}:{a}-{b}'] = {'mean_pp': round(sum(d) / NW, 1), 'ci95': R.boot(d), 'worlds_better': sum(x > 0 for x in d), 'worlds_worse': sum(x < 0 for x in d)}
    res = {'status': 'development (RS2-B controls)', 'options': o, 'label_cost_steps_per_training_world': o['subsets'] * o['rollout'],
           'training_worlds': {'ridge': 4 * NW, 'ridge-n3': 12, 'ridge-n6': 24, 'ridge-lofo': 3 * NW},
           'models': {k: {'agreement': m['agreement'], 'w': [round(x, 3) for x in m['ridge']['w']], 'feats': m['ridge']['feats']} for k, m in M.items()},
           'wall': round(time.perf_counter() - t0, 1), 'summary': summ, 'paired': pairs, 'rows': rows}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, x in summ.items(): print(k, x)
    for k, x in pairs.items(): print(k, x)


def main(argv):
    if argv[1] == 'controls': return main_controls(argv)
    out = Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    NW = int(opt('--worlds', 12)); reps = int(opt('--reps', 4)); W = int(opt('--workers', 18))
    o = {'s1': 3000, 'budget': 8000, 'k': 4, 'probes': 12, 'subsets': int(opt('--subsets', 32)), 'rollout': int(opt('--rollout', 2000))}
    t0 = time.perf_counter()
    with Pool(W) as p: lab = p.map(label_job, [(v, wi, o) for v in VARIANTS for wi in range(NW)], chunksize=1)
    samples = [s for L in lab for s in L['samples']]; model = fit(samples)
    train_cost = sum(L['cost_steps'] for L in lab)
    jobs = [(v, 100 + wi, r, o, model) for v in VARIANTS for wi in range(NW) for r in range(reps)]
    with Pool(W) as p: rows = [x for rs in p.map(test_job, jobs, chunksize=1) for x in rs]
    summ = {}; pairs = {}
    for v in VARIANTS:
        pw = {}
        for pol in POLICIES:
            Rw = [x for x in rows if x['variant'] == v and x['policy'] == pol]
            pw[pol] = [100 * sum(x['targets'] / max(x['targets_total'], 1) for x in Rw if x['world'] == 100 + wi) / reps for wi in range(NW)]
            summ[f'{v}:{pol}'] = {'targets_pp': round(sum(pw[pol]) / NW, 1), 'charged_steps': round(sum(x['charged_steps'] for x in Rw) / len(Rw))}
        for a, b in (('ridge', 'afford'), ('stump', 'afford'), ('ridge', 'random'), ('ridge', 'none'), ('afford', 'none'), ('afford', 'random'), ('cf-item', 'afford')):
            d = [x - y for x, y in zip(pw[a], pw[b])]
            pairs[f'{v}:{a}-{b}'] = {'mean_pp': round(sum(d) / NW, 1), 'ci95': R.boot(d), 'worlds_better': sum(x > 0 for x in d), 'worlds_worse': sum(x < 0 for x in d)}
    res = {'status': 'development (RS2-B pilot)', 'options': o, 'train_worlds_per_family': NW, 'training_samples': len(samples),
           'training_cost_steps': train_cost, 'model': model, 'wall': round(time.perf_counter() - t0, 1), 'summary': summ, 'paired': pairs, 'rows': rows}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print('model', json.dumps({k: model[k] for k in ('stump', 'agreement')}), 'ridge w', [round(x, 3) for x in model['ridge']['w']])
    for k, x in summ.items(): print(k, x)
    for k, x in pairs.items(): print(k, x)


if __name__ == '__main__':
    main(sys.argv)
