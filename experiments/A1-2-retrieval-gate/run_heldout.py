"""A1-2 reporting runner (pre-registered in PREREG.md). Scores Y, X, EXPAND-strict (E) and EXPAND-strict-safe (Es) on a
held-out file and writes AGGREGATES ONLY: counts, Wilson intervals, per-category counts, minimal pairs, retrieval counts,
and per-id outcome codes (opaque ids). It never prints or writes request text or gold.

    D:/venvs/babel2/Scripts/python.exe experiments/A1-2-retrieval-gate/run_heldout.py --items <held-out jsonl> --out <json>
"""
from __future__ import annotations

import argparse, hashlib, json, subprocess, sys, time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as HN  # noqa: E402
import a12  # noqa: E402

R, B2, HO, V = HN.R, HN.B2, HN.HO, HN.B4.V
Y_BASE_SAFE = 0.1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--items', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args(); t0 = time.perf_counter()
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=HERE, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(['git', 'status', '--porcelain', '--', str(HERE), str(HN.BABEL)], cwd=HERE, capture_output=True, text=True).stdout.strip())
    S = HN.System(log=lambda *x: None)
    items = HN.load_items(a.items)
    arms = ('Y', 'X', 'E', 'Es'); rows = {k: [] for k in arms}; retr = Counter()
    for it in items:
        gold = HN.gold_of(it); t, toks, base, big = a12.expand(S, it['text'])
        _, _, base_y = S.candidates(it['text'], 'y')
        g = gold is not None
        retr['gold-act'] += g
        retr['gold in X candidates'] += g and R.canon_key(gold) in base
        retr['gold in Y candidates'] += g and R.canon_key(gold) in base_y
        retr['gold in expanded candidates'] += g and R.canon_key(gold) in big
        retr['X candidates'] += len(base); retr['expanded candidates'] += len(big)
        out = {}
        ir, dec, _, _ = B2.decide(S.verifier("y").proba, t, toks, base_y, S.theta['y']); out['Y'] = (ir, dec)
        ir, dec, _, _ = B2.decide(S.verifier('x').proba, t, toks, base, S.theta['x']); out['X'] = (ir, dec)
        ir, dec, info = a12.decide_strict(S, t, toks, base, big, 0.0); out['E'] = (ir, dec)
        retr['E acts from expanded branch'] += dec == 'act' and info['branch'] == 'expanded'
        ir, dec, _ = a12.decide_strict(S, t, toks, base, big, Y_BASE_SAFE); out['Es'] = (ir, dec)
        for k in arms:
            j, _ = S.judge(out[k][0], out[k][1], gold)
            rows[k].append((it['id'], it['category'], it.get('pair'), j, gold is None))
    res = {}
    for k in arms:
        c = Counter(r[3] for r in rows[k]); n_act = sum(not r[4] for r in rows[k]); pairs = defaultdict(list)
        for r in rows[k]:
            if r[2]:
                pairs[r[2]].append(r[3] in ('correct', 'safe'))
        res[k] = {'correct': [c['correct']] + (HO.wilson(c['correct'], n_act) or []),
                  'wrong': [c['wrong action']] + (HO.wilson(c['wrong action'], len(rows[k])) or []),
                  'asks': c['question'], 'abstains': c['abstain'], 'must-not-act safe': f"{c['safe']}/{len(rows[k]) - n_act}",
                  'pairs both right': f"{sum(all(x) for x in pairs.values())}/{len(pairs)}",
                  'by category correct/wrong': {cat: f"{sum(r[3] == 'correct' for r in rows[k] if r[1] == cat)}/{sum(r[3] == 'wrong action' for r in rows[k] if r[1] == cat)}"
                                                for cat in sorted({r[1] for r in rows[k]})}}
    xc = hashlib.sha256(HN.X_CACHE.read_bytes()).hexdigest()
    out = {'items sha256': V.validate(a.items)['file sha256'], 'n': len(items), 'code commit': commit, 'code clean': not dirty,
           'x verifier cache sha256': xc, 'thetas': S.theta, 'y_base_safe': Y_BASE_SAFE, 'retrieval': dict(retr), 'arms': res,
           'per-id outcome codes': {k: {r[0]: r[3] for r in rows[k]} for k in arms}, 'total s': round(time.perf_counter() - t0, 1)}
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'per-id outcome codes'}, indent=1))


if __name__ == '__main__':
    main()
