"""META-1 Stages A and B (PREREG.md, frozen rule): paired outcomes on GENERATED tasks -> per-decision headroom at matched
total work -> the chosen decision's predictor -> offline gate on the held-out generated split.

    python -I experiments/META-1/analyze.py RESULTS_DIR TASKS.jsonl [OUT.json]
RESULTS_DIR/work_<B>/ (bench_mode rows, every arm at work budget B; B in BUDGETS). Hidden cases of generated tasks are the
labels; dev material is never read here.
"""
import glob
import json
import math
import sys
from pathlib import Path

DEF = 'NEW+ALL+M2r+W2'
DECISIONS = {                      # decision: (arm without the action, applicable(row_without, row_default))
    'mh2': ('NEW+ALL+M2r+W2-noMH2V', lambda w, d: bool(w.get('found'))),           # after an incumbent: alternatives or not
    'nc2': ('NEW+ALL+M2r+W2-preNC2', lambda w, d: not w.get('found')),             # after an ordinary failure: NC2 or stop
    'spec': ('NEW+ALL+M2r+W2-noSPEC', lambda w, d: routed(d)),       # routed by rei/sm_router.py: COVER-4 or not
}
def routed(r):
    return r.get('route') not in (None, '', 'not routed')      # bench_mode: the router's reason, or 'not routed'


BUDGETS = (10.0, 10.5, 11.0, 11.5, 12.0, 13.0)
SCALE = 1e11                       # work units per reference second (rei/work.py)
MIN_HEADROOM = 2                   # tasks, train split: below this no decision is pursued
VIAS = ('deduce', 'bidir', 'compose1', 'const1', 'decompose', 'conceptgraph', 'macfac', 'cover', 'multihyp', 'neuro_c2')


def rows(d):
    R = {}
    for f in glob.glob(str(Path(d) / 'rows-*.jsonl')):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                if 'arm' in r:
                    R[(r['arm'], r['id'])] = r
    return R


def hv(r):
    return int(bool(r.get('hidden_kernel')))


def wrong(r):
    return int(r.get('fit') is True and r.get('hidden_kernel') is False)


def nodes(p):
    return 1 + sum(nodes(c) for c in p[1:]) if isinstance(p, list) and p and isinstance(p[0], str) else 1


def _kind(v):
    return 'bool' if type(v) is bool else 'int' if type(v) is int else 'list' if isinstance(v, list) else 'str' if isinstance(v, str) else 'other'


def task_features(t):
    """visible cases only"""
    cs = t['cases']; xs = [c['input'] for c in cs]; ys = [c['output'] for c in cs]
    ik = {_kind(x) for x in xs}; ok = {_kind(y) for y in ys}
    L = lambda v: len(v) if isinstance(v, (list, str)) else 1
    lx = sum(L(x) for x in xs) / len(xs); ly = sum(L(y) for y in ys) / len(ys)
    nums = [abs(v) for v in sum([x if isinstance(x, list) else [x] for x in xs + ys], []) if type(v) is int]
    sub = sum(1 for x, y in zip(xs, ys) if isinstance(x, list) and isinstance(y, list) and all(e in x for e in y)) / len(cs)
    return [len(cs) / 24.0, ik == {'list'}, ok == {'list'}, ok == {'int'}, ok == {'bool'}, math.log1p(lx) / 3, math.log1p(ly) / 3,
            (ly / lx) if lx else 0.0, len({json.dumps(y) for y in ys}) / len(ys), len({L(y) for y in ys}) == 1, sub,
            math.log1p(max(nums + [0])) / 5]


def row_features(dec, w, d, budget):
    """decision-time information only: for mh2 / nc2 the solve without the action up to the decision point; for spec the
    route (the activation decision precedes the solve)"""
    route = routed(d)
    if dec == 'spec':
        return [route]
    via = str(w.get('via') or '').split(':')[-1]
    f = [min(1.5, (w.get('units') or 0) / (budget * SCALE)), route, math.log1p(sum(w.get('par_searches') or [0])) / 3]
    if dec == 'mh2':
        prog = json.loads(w['program']) if w.get('program') else None
        f += [math.log1p(nodes(prog)) / 3 if prog else 0.0] + [via.startswith(v) for v in VIAS]
    return f


def collect(root, tasks):
    """per decision: [{task, split, budget, features, dhv, dwrong, dunits, hv_with, hv_without, ...}] over every budget"""
    out = {k: [] for k in DECISIONS}; base = {}
    for B in BUDGETS:
        R = rows(Path(root) / f'work_{B:g}')
        if not R:
            continue
        for tid, t in tasks.items():
            d = R.get((DEF, tid))
            if d is None:
                continue
            base[(B, tid)] = d
            for dec, (arm, app) in DECISIONS.items():
                w = R.get((arm, tid))
                if w is None:
                    continue
                out[dec].append({'task': tid, 'split': t['split'], 'budget': B, 'applicable': app(w, d),
                                 'features': [float(v) for v in task_features(t) + row_features(dec, w, d, B)],
                                 'with': d, 'without': w,
                                 'dhv': hv(d) - hv(w), 'dwrong': wrong(d) - wrong(w), 'dunits': (d.get('units') or 0) - (w.get('units') or 0)})
    return out, base


def simulate(samples, base, split, policy):
    """per budget: (hidden-valid, wrong, units) when `policy(sample)` decides whether the action runs on each task"""
    res = {}
    for B in BUDGETS:
        S = [s for s in samples if s['budget'] == B and s['split'] == split]
        if not S:
            continue
        h = w = u = 0
        for s in S:
            r = s['with'] if (not s['applicable'] or policy(s)) else s['without']   # not applicable: the action never runs
            h += hv(r); w += wrong(r); u += r.get('units') or 0
        res[B] = (h, w, u)
    return res


def matched(res, units_fixed):
    """the largest budget whose total units do not exceed the fixed policy's at 10 s"""
    ok = [B for B, (_, _, u) in res.items() if u <= units_fixed]
    return (max(ok), res[max(ok)]) if ok else (None, None)


def oracle(s):
    return (s['dhv'], -s['dwrong'], -s['dunits']) > (0, 0, 0)


# ---- Stage B predictor (numpy) -----------------------------------------------------------------------------------------
def fit_logistic(X, y, l2=1e-2, steps=2000, lr=0.5):
    import numpy as np
    X = np.asarray(X, float); y = np.asarray(y, float)
    mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd
    Z = np.hstack([Z, np.ones((len(Z), 1))]); W = np.zeros(Z.shape[1])
    pos = max(1.0, y.sum()); neg = max(1.0, len(y) - y.sum()); cw = np.where(y > 0, len(y) / (2 * pos), len(y) / (2 * neg))
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(Z @ W)))
        W -= lr * ((Z.T @ (cw * (p - y))) / len(y) + l2 * np.r_[W[:-1], 0])
    return {'mu': mu.tolist(), 'sd': sd.tolist(), 'w': W.tolist()}


def fit_linear(X, y, l2=1e-2):
    import numpy as np
    X = np.asarray(X, float); y = np.asarray(y, float)
    mu, sd = X.mean(0), X.std(0) + 1e-9; Z = np.hstack([(X - mu) / sd, np.ones((len(X), 1))])
    W = np.linalg.solve(Z.T @ Z + l2 * np.eye(Z.shape[1]), Z.T @ y)
    return {'mu': mu.tolist(), 'sd': sd.tolist(), 'w': W.tolist()}


def apply(m, x, logistic=True):
    z = sum(w * ((v - mu) / sd) for w, v, mu, sd in zip(m['w'], x, m['mu'], m['sd'])) + m['w'][-1]
    return 1 / (1 + math.exp(-max(-60, min(60, z)))) if logistic else z


def main():
    root, tpath = Path(sys.argv[1]), Path(sys.argv[2])
    tasks = {}
    for l in open(tpath, encoding='utf-8'):
        if l.strip():
            t = json.loads(l); tasks[t['id']] = t
    S, base = collect(root, tasks)
    rep = {'tasks': {'train': sum(t['split'] == 'train' for t in tasks.values()), 'heldout': sum(t['split'] == 'heldout' for t in tasks.values())},
           'budgets_found': sorted({B for (B, _) in base})}
    fixed = {sp: sum(1 for (B, tid), r in base.items() if B == 10.0 and tasks[tid]['split'] == sp) for sp in ('train', 'heldout')}
    U = {sp: sum(r.get('units') or 0 for (B, tid), r in base.items() if B == 10.0 and tasks[tid]['split'] == sp) for sp in ('train', 'heldout')}
    H = {sp: sum(hv(r) for (B, tid), r in base.items() if B == 10.0 and tasks[tid]['split'] == sp) for sp in ('train', 'heldout')}
    Wf = {sp: sum(wrong(r) for (B, tid), r in base.items() if B == 10.0 and tasks[tid]['split'] == sp) for sp in ('train', 'heldout')}
    rep['fixed policy at 10 s (hidden-valid, wrong, units)'] = {sp: [H[sp], Wf[sp], U[sp]] for sp in H}
    # budget curve of the default (train): marginal hidden-valid per work unit, 10 -> 12 s
    curve = {B: (sum(hv(r) for (b, tid), r in base.items() if b == B and tasks[tid]['split'] == 'train'),
                 sum(r.get('units') or 0 for (b, tid), r in base.items() if b == B and tasks[tid]['split'] == 'train')) for B in rep['budgets_found']}
    rep['default budget curve (train: hidden-valid, units)'] = {f'{B:g}': v for B, v in curve.items()}
    lam = ((curve[12.0][0] - curve[10.0][0]) / (curve[12.0][1] - curve[10.0][1])) if 12.0 in curve and 10.0 in curve and curve[12.0][1] > curve[10.0][1] else 0.0
    rep['lambda (hidden-valid per work unit, train curve 10 -> 12 s)'] = lam
    # Stage A: per-decision increments and oracle headroom at matched work (train)
    stageA = {}
    for dec, ss in S.items():
        tr10 = [s for s in ss if s['budget'] == 10.0 and s['split'] == 'train']
        app = [s for s in tr10 if s['applicable']]
        res = simulate(ss, base, 'train', oracle); Bm, val = matched(res, U['train'])
        stageA[dec] = {'applicable at 10 s': len(app), 'gains': sum(s['dhv'] > 0 for s in app), 'losses': sum(s['dhv'] < 0 for s in app),
                       'wrong +/-': [sum(s['dwrong'] > 0 for s in app), sum(s['dwrong'] < 0 for s in app)],
                       'action work share of the default': round(sum(max(0, s['dunits']) for s in app) / max(1, U['train']), 4),
                       'work on zero-increment runs share': round(sum(max(0, s['dunits']) for s in app if s['dhv'] == 0 and s['dwrong'] == 0) / max(1, U['train']), 4),
                       'oracle matched budget': Bm, 'oracle at matched budget (hv, wrong, units)': val,
                       'headroom (hv vs fixed)': (val[0] - H['train']) if val else None}
    rep['stage A (train)'] = stageA
    cands = [(v['headroom (hv vs fixed)'], v['work on zero-increment runs share'], d) for d, v in stageA.items() if v['headroom (hv vs fixed)'] is not None]
    cands.sort(reverse=True)
    if not cands or cands[0][0] < MIN_HEADROOM:
        rep['stage A verdict'] = f'NO DECISION WITH RECOVERABLE HEADROOM (>= {MIN_HEADROOM} on train at matched work): stop, report'
        print(json.dumps(rep, indent=1, default=str)); _write(rep); return
    dec = cands[0][2]
    rep['stage A verdict'] = f'PURSUE {dec}'
    # Stage B: predictor of the chosen decision's increment and cost (train, every budget, applicable samples)
    tr = [s for s in S[dec] if s['split'] == 'train' and s['applicable']]
    X = [s['features'] for s in tr]
    mg = fit_logistic(X, [s['dhv'] > 0 or (s['dhv'] == 0 and s['dwrong'] < 0) for s in tr])
    ml = fit_logistic(X, [s['dhv'] < 0 or (s['dhv'] == 0 and s['dwrong'] > 0) for s in tr])
    mc = fit_linear(X, [s['dunits'] for s in tr])
    model = {'decision': dec, 'gain': mg, 'loss': ml, 'cost': mc, 'lambda': lam, 'n_train': len(tr)}

    def learned(s):
        return apply(mg, s['features']) - apply(ml, s['features']) >= lam * max(0.0, apply(mc, s['features'], logistic=False))
    res = simulate(S[dec], base, 'heldout', learned); Bm, val = matched(res, U['heldout'])
    ores = simulate(S[dec], base, 'heldout', oracle); oBm, oval = matched(ores, U['heldout'])
    run10 = sum(1 for s in S[dec] if s['split'] == 'heldout' and s['budget'] == 10.0 and s['applicable'] and learned(s))
    app10 = sum(1 for s in S[dec] if s['split'] == 'heldout' and s['budget'] == 10.0 and s['applicable'])
    g1 = val is not None and val[0] > H['heldout']; g2 = val is not None and val[1] <= Wf['heldout']
    rep['stage B (held-out)'] = {'decision': dec, 'learned matched budget': Bm, 'learned (hv, wrong, units)': val,
                                 'fixed (hv, wrong, units)': [H['heldout'], Wf['heldout'], U['heldout']],
                                 'oracle matched budget': oBm, 'oracle (hv, wrong, units)': oval,
                                 'action run at 10 s (learned / applicable)': [run10, app10],
                                 'gate': {'hidden-valid higher than fixed at matched work': g1, 'wrong fits not higher': g2}}
    rep['stage B verdict'] = 'GATE PASSED: build the online policy for Stage C' if (g1 and g2) else 'GATE FAILED: record, no Stage C'
    rep['model'] = model
    print(json.dumps(rep, indent=1, default=str)); _write(rep)


def _write(rep):
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(rep, indent=1, default=str), encoding='utf-8')


if __name__ == '__main__':
    main()
