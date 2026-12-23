"""TRACKER-SEL: oracle headroom of per-event geometric-vs-GRU selection, and (only if rule 1 passes) a cheap selector.

    python -I experiments/TRACKER-SEL/headroom.py LQ1_DIR OUT_DIR [--smoke]
LQ1_DIR holds LIQUID-1's saved files: data/val.pkl, data/test.pkl, models/gru.pt (+ lstm.pt, cfc-32.pt optional) and
models/metrics.json. Frozen rule: experiments/TRACKER-SEL/PREREG.md (committed before any number).
Writes OUT_DIR/per_event.jsonl.gz (errors and pre-reappearance features per event; no positions) and OUT_DIR/HEADROOM.json.
"""
import argparse
import gzip
import importlib.util
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
FEATURES = ('ticks_unseen', 'frames_unseen', 'walked_mm', 'turned_steps', 'fit_share_unseen', 'fit_share_before',
            'irregular')
H_MIN, A_MIN = 0.25, 250.0           # PREREG rule 1
MIN_LEAF, MAX_DEPTH = 50, 3


def _train_module():
    spec = importlib.util.spec_from_file_location('liq_train', ROOT / 'experiments' / 'LIQUID-1' / 'train.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def features(e, s):
    """Only what REI knows before the object reappears (frames up to k_end - 1)."""
    k = e['k_end']
    lo = max(0, k - (e['gap_frames'] if e['type'] == 'natural' else e['span']))
    hid = range(lo + 1, k)                              # unseen frames before the reappearance frame
    before = range(max(1, lo - 4), lo + 1)
    fit = lambda ks: (sum(s['T'][j] is not None for j in ks) / len(ks)) if len(ks) else 0.0
    ticks = s['ticks'][k - 1] - s['ticks'][lo] if k - 1 > lo else 0
    walked = sum(abs(s['x'][j][5]) * 500 * (s['ticks'][j] - s['ticks'][j - 1]) for j in hid)
    turned = sum(abs(s['x'][j][11] * 16) for j in hid if s['x'][j][8])
    return {'ticks_unseen': ticks, 'frames_unseen': len(hid), 'walked_mm': walked, 'turned_steps': turned,
            'fit_share_unseen': fit(hid), 'fit_share_before': fit(before),
            'irregular': float(len(hid) > 0 and ticks / max(1, len(hid)) > 1)}


def med(v):
    return statistics.median(v) if v else None


def p90(v):
    return sorted(v)[int(0.9 * (len(v) - 1))] if v else None


def bins(e):
    out = ['all', e['source']]
    if e['source'] == 'kinematic':
        out.append('moving' if e['moving'] else 'static_kin')
    if e['type'] == 'synthetic':
        out.append(f'span{e["span"]}')
    else:
        t = e['ticks_hidden']
        out.append('natural_lt10' if t < 10 else 'natural_10_29' if t < 30 else 'natural_ge30')
    return out


def headroom_table(rows, a='geometric', b='gru'):
    by = {}
    for r in rows:
        for c in bins(r['event']):
            by.setdefault(c, []).append(r)
    out = {}
    for c, rs in sorted(by.items()):
        ea = [r['err'][a] for r in rs]; eb = [r['err'][b] for r in rs]
        orc = [min(x, y) for x, y in zip(ea, eb)]
        best = min(med(ea), med(eb))
        out[c] = {'n': len(rs), 'median_geometric': round(med(ea), 1), 'median_gru': round(med(eb), 1),
                  'median_oracle': round(med(orc), 1), 'H': round(1 - med(orc) / best, 4) if best else None,
                  'A_mm': round(best - med(orc), 1), 'p90_geometric': round(p90(ea), 1), 'p90_gru': round(p90(eb), 1),
                  'p90_oracle': round(p90(orc), 1), 'gru_closer_share': round(sum(y < x for x, y in zip(ea, eb)) / len(rs), 4)}
        if all('constvel' in r['err'] for r in rs):
            o3 = [min(r['err']['geometric'], r['err']['constvel'], r['err']['gru']) for r in rs]
            out[c]['median_oracle3'] = round(med(o3), 1)
    return out


# ---- the selector: a depth <= 3 tree, greedy splits at deciles, minimizing sum log(1 + chosen error) ---------------------
def _cost(rs):
    g = sum(math.log1p(r['err']['geometric']) for r in rs); n = sum(math.log1p(r['err']['gru']) for r in rs)
    return (g, 'geometric') if g <= n else (n, 'gru')


def fit_tree(rs, depth=0):
    cost, pick = _cost(rs)
    node = {'pick': pick, 'n': len(rs)}
    if depth >= MAX_DEPTH or len(rs) < 2 * MIN_LEAF:
        return node
    best = None
    for f in FEATURES:
        vals = sorted(r['feat'][f] for r in rs)
        for q in range(1, 10):
            th = vals[int(q * len(vals) / 10)]
            L = [r for r in rs if r['feat'][f] <= th]; R = [r for r in rs if r['feat'][f] > th]
            if len(L) < MIN_LEAF or len(R) < MIN_LEAF:
                continue
            c = _cost(L)[0] + _cost(R)[0]
            if c < cost - 1e-9 and (best is None or c < best[0]):
                best = (c, f, th, L, R)
    if best is None:
        return node
    _, f, th, L, R = best
    return {'feature': f, 'threshold': th, 'n': len(rs), 'le': fit_tree(L, depth + 1), 'gt': fit_tree(R, depth + 1)}


def choose(tree, feat):
    while 'feature' in tree:
        tree = tree['le'] if feat[tree['feature']] <= tree['threshold'] else tree['gt']
    return tree['pick']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lq1'); ap.add_argument('out'); ap.add_argument('--smoke', action='store_true')
    a = ap.parse_args()
    import torch
    T = _train_module()
    lq1, out = Path(a.lq1), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    metrics = json.loads((lq1 / 'models' / 'metrics.json').read_text(encoding='utf-8'))
    res = {'prereg': 'experiments/TRACKER-SEL/PREREG.md', 'smoke': a.smoke, 'H_MIN': H_MIN, 'A_MIN': A_MIN}
    (out / 'per_event.jsonl.gz').unlink(missing_ok=True)
    splits = {}
    for split in ('val', 'test'):
        d = T.load(lq1 / 'data' / f'{split}.pkl')
        if a.smoke:
            d['events'] = d['events'][:1500]
        idx = T.seq_index(d)
        err = {m: T.baseline_errors(d, m) for m in ('geometric', 'constvel')}
        for name in ('gru', 'lstm', 'cfc-32'):
            info = metrics['models'].get(name)
            p = lq1 / 'models' / f'{name}.pt'
            if info is None or not p.exists():
                continue
            net = T.Net(info['kind'], info['units']); net.load_state_dict(torch.load(p, map_location='cpu')); net.eval()
            err[name] = T.net_errors(net, d)
        rows = []
        for i, e in enumerate(d['events']):
            s = idx[(e['source'], e['seed'], e['token'])]
            rows.append({'event': e, 'err': {m: v[i] for m, v in err.items()}, 'feat': features(e, s)})
        splits[split] = rows
        # integrity: regenerated per-condition medians equal LIQUID-1's metrics.json (full run only)
        if not a.smoke:
            chk = {}
            for m in ('geometric', 'gru'):
                ref = (metrics['baselines'][m] if m in metrics['baselines'] else metrics['models'][m])[split]['all']['median_mm']
                got = round(med(err[m]), 1)
                chk[m] = {'liquid1': ref, 'regenerated': got, 'equal': abs(ref - got) <= 0.1}
            res[f'integrity_{split}'] = chk
        with gzip.open(out / 'per_event.jsonl.gz', 'at', encoding='utf-8') as f:
            for r in rows:
                e = r['event']
                f.write(json.dumps({'split': split, 'source': e['source'], 'seed': e['seed'], 'token': e['token'],
                                    'k_end': e['k_end'], 'type': e['type'], 'span': e['span'], 'moving': e['moving'],
                                    'err': {k: round(v, 1) for k, v in r['err'].items()}, 'feat': r['feat']}) + '\n')
        print(split, len(rows), 'events', flush=True)
    test = splits['test']
    tab = headroom_table(test)
    res['test_headroom'] = tab
    res['val_headroom'] = headroom_table(splits['val'])
    allr = tab['all']
    real = allr['H'] is not None and allr['H'] >= H_MIN and allr['A_mm'] >= A_MIN
    res['rule1'] = {'H': allr['H'], 'A_mm': allr['A_mm'], 'best_single': 'geometric' if allr['median_geometric'] <= allr['median_gru'] else 'gru',
                    'real_headroom': real}
    if real:
        tree = fit_tree(splits['val'])
        sel = [r['err'][choose(tree, r['feat'])] for r in test]
        best = min(allr['median_geometric'], allr['median_gru'])
        pl = [i for i, r in enumerate(test) if r['event']['source'] == 'planet']
        pl_best = min(med([test[i]['err']['geometric'] for i in pl]), med([test[i]['err']['gru'] for i in pl])) if pl else None
        pl_sel = med([sel[i] for i in pl]) if pl else None
        ca = med(sel) <= best - 0.5 * allr['A_mm']
        cb = pl_best is None or pl_sel <= max(1.10 * pl_best, pl_best + 50)
        by = {}
        for r, x in zip(test, sel):
            for c in bins(r['event']):
                by.setdefault(c, []).append(x)
        res['rule2'] = {'tree': tree, 'selector_median': round(med(sel), 1), 'target_median': round(best - 0.5 * allr['A_mm'], 1),
                        'planet_selector_median': pl_sel and round(pl_sel, 1), 'planet_best_single_median': pl_best and round(pl_best, 1),
                        'a_recovers_half': ca, 'b_planet_guard': cb, 'captures_headroom': ca and cb,
                        'gru_chosen_share': round(sum(choose(tree, r['feat']) == 'gru' for r in test) / len(test), 4),
                        'selector_by_condition': {c: round(med(v), 1) for c, v in sorted(by.items())}}
        res['verdict'] = 'REAL HEADROOM; selector ' + ('CAPTURES IT' if ca and cb else 'DOES NOT CAPTURE IT')
    else:
        res['verdict'] = 'NO ACTIONABLE HEADROOM (selector not evaluated)'
    (out / 'HEADROOM.json').write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('rule1', 'verdict')}, indent=1))
    print({c: (v['H'], v['A_mm']) for c, v in tab.items()})
    print('TRACKER-SEL VERDICT:', res['verdict'])


if __name__ == '__main__':
    main()
