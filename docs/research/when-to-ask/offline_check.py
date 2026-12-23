"""WHEN-TO-ASK offline check (PLAN-offline-check.md, committed before this ran). Counts only.

    py -3.12 docs/research/when-to-ask/offline_check.py RUN_DIR ORACLE_IDS.json --json OUT.json

RUN_DIR: FAILURE-PROFILER dev592 output (rows-w*.jsonl, trace-w*.jsonl). ORACLE_IDS.json: {'solved_with_own_concepts':
[...], 'not_solved': [...]} with keys 'src|id' (scoring only). Signals use visible material and REI's own search only.
Self-contained (numpy); one process.
"""
import collections
import glob
import json
import sys
from pathlib import Path

import numpy as np

SCALE = 1e11
SIGNALS = ('near_miss', 'unusual_repetition', 'compose1_ended_early', 'depth_reached', 'structure',
           'own_record_on_signature', 'kind_change')
FAMS = ('S0', 'S1', 'S2', 'S3')


def load(run):
    rows = {}
    for f in sorted(glob.glob(str(Path(run) / 'rows-w*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l); rows[r['id']] = r
    eps = collections.defaultdict(list)
    for f in sorted(glob.glob(str(Path(run) / 'trace-w*.jsonl'))):
        inst, tag, n = {}, {}, 0
        for l in open(f, encoding='utf-8'):
            if not l.strip():
                continue
            e = json.loads(l)
            if e['kind'] == 'TASK_RECEIVED':                # episode = (file, occurrence): ids repeat across workers
                n += 1; inst[e['episode']] = (f, n); tag[(f, n)] = (e.get('provenance') or {}).get('tag')
            k = inst.get(e['episode'])
            if k is not None and tag.get(k) is not None:
                e['_ep'] = k; eps[tag[k]].append(e)
    return rows, eps


def stages(ev):
    starts = {(e['_ep'], e['event']): e for e in ev if e['kind'] == 'STRATEGY_STARTED'}
    out = []
    for e in ev:
        o = e.get('outputs') or {}
        if e['kind'] != 'STRATEGY_FINISHED' or o.get('skipped') or 'stop' not in o:
            continue
        s = starts.get((e['_ep'], (e.get('deps') or [None])[0]))
        if s is None:
            continue
        out.append({'src': e.get('source'), 'stop': o.get('stop'), 'spent': (e.get('work_units') or 0) - (s.get('work_units') or 0),
                    'generated': o.get('generated'), 'new': o.get('new_behaviours'), 'level_done': o.get('level_done'),
                    'pb': o.get('partial_best'), 'pc': o.get('partial_cases')})
    return out


def root(ev):
    return next(((e.get('inputs') or {}) for e in ev if e['kind'] == 'TASK_RECEIVED'), {})


def features(rows, eps):
    # run-wide references from REI's own traces (every traced task, solved or not)
    nov = collections.defaultdict(list)
    for ev in eps.values():
        for s in stages(ev):
            if s['new'] is not None and (s['generated'] or 0) >= 200:
                nov[s['src']].append(s['new'] / s['generated'])
    med = {k: float(np.median(v)) for k, v in nov.items()}
    solved = {i: bool(r.get('found') and r.get('hidden_kernel')) for i, r in rows.items()}
    sig_of = {i: root(eps[i]).get('signature') for i in rows if i in eps}
    by_sig = collections.defaultdict(list)
    for i, s in sig_of.items():
        by_sig[s].append(i)
    feats = {}
    for i in rows:
        ev = eps.get(i) or []
        st = stages(ev); rt = root(ev)
        f = dict.fromkeys(SIGNALS, None)
        ps = [s['pb'] / s['pc'] for s in st if s['pc']]
        f['near_miss'] = max(ps) if ps else None
        cand = [s for s in st if s['new'] is not None and (s['generated'] or 0) >= 200]
        if cand:
            m = max(cand, key=lambda s: s['spent'])
            if med.get(m['src']):
                f['unusual_repetition'] = (m['new'] / m['generated']) / med[m['src']]
        c1 = [s for s in st if s['src'] == 'compose1']
        f['compose1_ended_early'] = float(any(s['stop'] == 'space' for s in c1)) if c1 else None
        bd = [s['level_done'] for s in st if s['src'] == 'bidir' and s['level_done'] is not None]
        f['depth_reached'] = float(max(bd)) if bd else None
        rel = rt.get('relations')
        f['structure'] = float(len(rel)) if isinstance(rel, list) else None
        others = [j for j in by_sig.get(sig_of.get(i), []) if j != i]
        f['own_record_on_signature'] = (sum(solved[j] for j in others) / len(others)) if others else None
        ik, ok = rt.get('input_kinds'), rt.get('output_kinds')
        f['kind_change'] = float(sorted(ik) != sorted(ok)) if ik and ok else None
        feats[i] = f
    return feats


def auroc(y, s):
    y = np.asarray(y); s = np.asarray(s, float)
    pos, neg = s[y == 1], s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return None
    order = np.argsort(np.concatenate([pos, neg]), kind='mergesort')
    allv = np.concatenate([pos, neg])[order]
    ranks = np.empty(len(allv)); i = 0
    while i < len(allv):                                    # average ranks for ties
        j = i
        while j + 1 < len(allv) and allv[j + 1] == allv[i]:
            j += 1
        ranks[i:j + 1] = (i + j) / 2 + 1; i = j + 1
    r = np.empty(len(allv)); r[order] = ranks
    rp = r[:len(pos)].sum()
    return float((rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def fill(col, train_idx):
    vals = [col[k] for k in train_idx if col[k] is not None]
    m = float(np.median(vals)) if vals else 0.0
    return [m if v is None else v for v in col]


def logistic(X, y, l2=1.0, iters=3000, lr=0.1):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd; w = np.zeros(Z.shape[1]); b = 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        g = p - y
        w -= lr * (Z.T @ g / len(y) + l2 * w / len(y)); b -= lr * g.mean()
    return lambda Xn: ((Xn - mu) / sd) @ w + b


def evaluate(ids, y, fam, cols):
    """Out-of-family scores for each single signal (direction fitted on training families) and the combination."""
    n = len(ids); out = {}
    for name in list(SIGNALS) + ['combination']:
        oof = np.zeros(n); per_fam = {}
        for F in FAMS:
            tr = [k for k in range(n) if fam[k] != F]; te = [k for k in range(n) if fam[k] == F]
            if name == 'combination':
                X = np.array([fill(cols[s], tr) for s in SIGNALS]).T
                model = logistic(X[tr], y[tr])
                sc = model(X[te])
            else:
                v = np.array(fill(cols[name], tr))
                a = auroc(y[tr], v[tr])
                sgn = 1.0 if (a is None or a >= 0.5) else -1.0
                sc = sgn * v[te]
            oof[te] = sc
            per_fam[F] = auroc(y[te], sc)
        order = np.argsort(-oof, kind='mergesort')
        top = order[:50]; bottom = order[::-1][:50]
        out[name] = {'auroc_pooled': auroc(y, oof), 'auroc_by_family': per_fam,
                     'precision_top50_opened': float(y[top].mean()), 'precision_top50_not_opened': float(1 - y[bottom].mean()),
                     'missing': sum(v is None for v in cols[name]) if name in cols else 0}
        r = out[name]
        r['lead_whether'] = bool(r['auroc_pooled'] is not None and r['auroc_pooled'] >= 0.65 and r['precision_top50_opened'] >= 0.85
                                 and all(a is not None and a > 0.5 for a in per_fam.values()))
        r['lead_when_not'] = bool(r['auroc_pooled'] is not None and r['auroc_pooled'] >= 0.65 and r['precision_top50_not_opened'] >= 0.45)
    return out


def main(argv):
    rows, eps = load(argv[0])
    lab = json.load(open(argv[1], encoding='utf-8'))
    pos = {k.split('|', 1)[1] for k in lab['solved_with_own_concepts']}; neg = {k.split('|', 1)[1] for k in lab['not_solved']}
    feats = features(rows, eps)
    ids = sorted(i for i in feats if i in pos or i in neg)
    y = np.array([1 if i in pos else 0 for i in ids]); fam = [i.split(':')[0][:2] for i in ids]
    cols = {s: [feats[i][s] for i in ids] for s in SIGNALS}
    res = evaluate(ids, y, fam, cols)
    summary = {'tasks': len(ids), 'opened': int(y.sum()), 'base_rate': round(float(y.mean()), 4),
               'per_family': {F: {'tasks': sum(f == F for f in fam), 'opened': int(sum(y[k] for k in range(len(ids)) if fam[k] == F))} for F in FAMS},
               'traced': sum(i in eps for i in ids), 'signals': res}
    print(json.dumps({k: v for k, v in summary.items() if k != 'signals'}))
    print(f"{'signal':26s} {'AUROC':>6s} {'S0':>5s} {'S1':>5s} {'S2':>5s} {'S3':>5s} {'P@50 open':>9s} {'P@50 not':>8s} {'miss':>4s}  lead")
    for k, r in res.items():
        pf = r['auroc_by_family']; fmt = lambda a: '  -  ' if a is None else f'{a:5.2f}'
        print(f"{k:26s} {r['auroc_pooled']:6.3f} {fmt(pf['S0'])} {fmt(pf['S1'])} {fmt(pf['S2'])} {fmt(pf['S3'])} "
              f"{r['precision_top50_opened']:9.2f} {r['precision_top50_not_opened']:8.2f} {r['missing']:4d}  "
              f"{'whether' if r['lead_whether'] else ''}{' when-not' if r['lead_when_not'] else ''}")
    if '--json' in argv:
        Path(argv[argv.index('--json') + 1]).write_text(json.dumps(summary, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1:])
