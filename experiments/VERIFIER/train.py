"""P3 VERIFIER trainer (offline; numpy). Reads gen.py rows, trains the MLP and a logistic-regression baseline on the
TRAIN split, fixes MARGIN and TAU on TUNE, reports on TEST, and exports the stdlib-runtime JSON model.

    python -I experiments/VERIFIER/train.py ROWS_DIR [ROWS_DIR ...] --out rei/verifier_model.json [--report R.json]

Only hypotheses that fit the visible cases are used (the runtime candidate set). Labels: passes every held-out case.
Choice of MARGIN (replace the incumbent only if p(best) >= p(incumbent) + MARGIN): maximize fixes - 2 x breaks on TUNE.
Abstention (TAU): enabled only if some TAU removes at least one wrong fit and loses NO correct fit on TUNE (the frozen
rule forbids any hidden-valid loss per set), the largest such TAU's wrong-fit removal is kept.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
HIDDEN = (32, 16)


def load_rows(dirs):
    rows = []
    for d in dirs:
        for p in sorted(Path(d).glob('rows-*.jsonl')):
            for l in open(p, encoding='utf-8'):
                if l.strip():
                    r = json.loads(l)
                    if 'error' not in r:
                        rows.append(r)
    seen, out = set(), []
    for r in rows:                                      # one row per task id (reruns: first kept)
        if r['id'] not in seen:
            seen.add(r['id']); out.append(r)
    return out


def tasks_of(rows, split):
    out = []
    for r in rows:
        if r['split'] != split:
            continue
        hs = [h for h in r.get('hyps', []) if h['fits_visible']]
        if hs:
            out.append({'id': r['id'], 'family': r['family'], 'hyps': hs, 'final_label': r.get('final_label')})
    return out


def matrix(tasks):
    X = np.array([h['features'] for t in tasks for h in t['hyps']], dtype=np.float64)
    y = np.array([h['label'] for t in tasks for h in t['hyps']], dtype=np.float64)
    return X, y


# ---- model ---------------------------------------------------------------------------------------------------------
def init(sizes, rng):
    return [{'W': rng.normal(0, np.sqrt(2.0 / a), (b, a)), 'b': np.zeros(b)} for a, b in zip(sizes, sizes[1:])]


def forward(layers, X):
    acts = [X]
    for i, L in enumerate(layers):
        z = acts[-1] @ L['W'].T + L['b']
        acts.append(np.maximum(z, 0) if i < len(layers) - 1 else z)
    return acts


def bce(z, y):
    return float(np.mean(np.maximum(z, 0) - z * y + np.log1p(np.exp(-np.abs(z)))))


def train(Xtr, ytr, Xva, yva, hidden, seed=0, lr=1e-3, wd=1e-4, batch=256, epochs=60, patience=5):
    rng = np.random.default_rng(seed)
    layers = init([Xtr.shape[1], *hidden, 1], rng)
    m = [{k: np.zeros_like(v) for k, v in L.items()} for L in layers]
    v = [{k: np.zeros_like(x) for k, x in L.items()} for L in layers]
    b1, b2, t = 0.9, 0.999, 0
    best, best_loss, bad = None, float('inf'), 0
    for ep in range(epochs):
        order = rng.permutation(len(Xtr))
        for s in range(0, len(order), batch):
            idx = order[s:s + batch]; acts = forward(layers, Xtr[idx])
            g = (1 / (1 + np.exp(-acts[-1][:, 0])) - ytr[idx])[:, None] / len(idx)
            t += 1
            for i in range(len(layers) - 1, -1, -1):
                gW = g.T @ acts[i]; gb = g.sum(0)
                if i > 0:
                    g = (g @ layers[i]['W']) * (acts[i] > 0)
                for k, gr in (('W', gW), ('b', gb)):
                    m[i][k] = b1 * m[i][k] + (1 - b1) * gr; v[i][k] = b2 * v[i][k] + (1 - b2) * gr * gr
                    mh = m[i][k] / (1 - b1 ** t); vh = v[i][k] / (1 - b2 ** t)
                    layers[i][k] -= lr * (mh / (np.sqrt(vh) + 1e-8) + (wd * layers[i][k] if k == 'W' else 0))
        loss = bce(forward(layers, Xva)[-1][:, 0], yva)
        if loss < best_loss - 1e-5:
            best_loss, bad = loss, 0
            best = [{k: x.copy() for k, x in L.items()} for L in layers]
        else:
            bad += 1
            if bad >= patience:
                break
    return best, best_loss, ep + 1


def probs(layers, X):
    return 1 / (1 + np.exp(-forward(layers, X)[-1][:, 0]))


def auc(p, y):
    pos, neg = p[y == 1], p[y == 0]
    if not len(pos) or not len(neg):
        return None
    allp = np.concatenate([pos, neg]); ranks = allp.argsort().argsort() + 1
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


# ---- task-level decisions ------------------------------------------------------------------------------------------
def decide(tasks, P, margin, tau=None):
    """Per task: (incumbent label, chosen label or None if abstained)."""
    out, k = [], 0
    for t in tasks:
        n = len(t['hyps']); p = P[k:k + n]; k += n
        inc = next(i for i, h in enumerate(t['hyps']) if h['incumbent']) if any(h['incumbent'] for h in t['hyps']) else 0
        best = max(range(n), key=lambda i: (round(float(p[i]), 9), t['hyps'][i]['incumbent']))
        ch = best if best != inc and p[best] >= p[inc] + margin else inc
        lab = t['hyps'][ch]['label'] if (tau is None or p[ch] >= tau) else None
        out.append((t['hyps'][inc]['label'], lab, t.get('final_label')))
    return out


def summarize(dec):
    inc_ok = sum(1 for a, _, _ in dec if a); ch_ok = sum(1 for _, b, _ in dec if b)
    fixes = sum(1 for a, b, _ in dec if not a and b); breaks = sum(1 for a, b, _ in dec if a and b is False)
    lost = sum(1 for a, b, _ in dec if a and b is None); removed = sum(1 for a, b, _ in dec if not a and b is None)
    occam = sum(1 for _, _, c in dec if c)
    return {'tasks': len(dec), 'incumbent_correct': inc_ok, 'occam_correct': occam, 'verifier_correct': ch_ok,
            'fixes': fixes, 'breaks': breaks, 'wrong_fits_incumbent': len(dec) - inc_ok,
            'wrong_fits_verifier': sum(1 for _, b, _ in dec if b is False),
            'abstained_correct_lost': lost, 'abstained_wrong_removed': removed}


def choose(tasks, P):
    best = None
    for mg in [0.0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 1.01]:
        s = summarize(decide(tasks, P, mg)); obj = s['fixes'] - 2 * s['breaks']
        if best is None or obj > best[0]:
            best = (obj, mg, s)
    margin = best[1]
    tau, abstain = 0.0, False
    for t in [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5]:
        s = summarize(decide(tasks, P, margin, t))
        if s['abstained_correct_lost'] == 0 and s['abstained_wrong_removed'] > 0:
            tau, abstain = t, True
        elif s['abstained_correct_lost'] > 0:
            break
    return margin, tau, abstain


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dirs', nargs='+'); ap.add_argument('--out', default=str(ROOT / 'rei' / 'verifier_model.json'))
    ap.add_argument('--report', default=None); ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args()
    from rei import verifier
    rows = load_rows(a.dirs)
    vers = {r.get('feature_version') for r in rows if r.get('hyps')}
    assert vers <= {verifier.FEATURE_VERSION}, f'feature versions {vers} != runtime {verifier.FEATURE_VERSION}'
    tr, tu, te = (tasks_of(rows, s) for s in ('train', 'tune', 'test'))
    Xtr, ytr = matrix(tr); Xtu, ytu = matrix(tu); Xte, yte = matrix(te)
    mu = Xtr.mean(0); sd = Xtr.std(0); sd[sd < 1e-6] = 1.0
    Z = lambda X: (X - mu) / sd
    report = {'rows': len(rows), 'hypotheses': {'train': len(ytr), 'tune': len(ytu), 'test': len(yte)},
              'positive_rate_train': float(ytr.mean()) if len(ytr) else None, 'models': {}}
    exported = None
    for name, hidden in (('logistic', ()), ('mlp', HIDDEN)):
        layers, vloss, ep = train(Z(Xtr), ytr, Z(Xtu), ytu, hidden, seed=a.seed)
        Ptu, Pte = probs(layers, Z(Xtu)), probs(layers, Z(Xte))
        margin, tau, abstain = choose(tu, Ptu)
        rep = {'epochs': ep, 'tune_bce': vloss, 'auc_tune': auc(Ptu, ytu), 'auc_test': auc(Pte, yte),
               'margin': margin, 'tau': tau, 'abstain': abstain,
               'tune': summarize(decide(tu, Ptu, margin)), 'test': summarize(decide(te, Pte, margin)),
               'test_with_abstain': summarize(decide(te, Pte, margin, tau if abstain else None))}
        report['models'][name] = rep
        if name == 'mlp':
            exported = (layers, margin, tau, abstain)
    layers, margin, tau, abstain = exported
    body = {'feature_version': verifier.FEATURE_VERSION, 'features': verifier.feature_names(),
            'mean': [round(float(x), 8) for x in mu], 'std': [round(float(x), 8) for x in sd],
            'layers': [{'W': [[round(float(w), 8) for w in row] for row in L['W']], 'b': [round(float(b), 8) for b in L['b']]}
                       for L in layers],
            'margin': margin, 'tau': tau, 'abstain': abstain, 'hidden': list(HIDDEN),
            'trained_on': {'dirs': [str(Path(d).name) for d in a.dirs], 'tasks': {'train': len(tr), 'tune': len(tu), 'test': len(te)},
                           'rows_sha256': hashlib.sha256(json.dumps(sorted(r['id'] for r in rows)).encode()).hexdigest()[:16]}}
    body['version'] = 'verifier-' + hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]
    Path(a.out).write_text(json.dumps(body, separators=(',', ':')), encoding='utf-8')
    report['exported'] = {'path': str(a.out), 'version': body['version']}
    txt = json.dumps(report, indent=1)
    if a.report:
        Path(a.report).write_text(txt, encoding='utf-8')
    print(txt)


if __name__ == '__main__':
    main()
