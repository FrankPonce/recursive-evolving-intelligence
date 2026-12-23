"""A1-3 reporting runner (pre-registered in PREREG.md). Arms: Y (BABEL-2), X (BABEL-X), E (A1-2's EXPAND-strict on X),
X2 (BABEL-X retrained on internal + DeepSeek + Sonnet wording), E2 (EXPAND-strict on X2). AGGREGATES ONLY: counts,
Wilson intervals, per-category counts, minimal pairs, retrieval counts, opaque per-id outcome codes. Never text or gold.

    D:/venvs/babel2/Scripts/python.exe experiments/A1-3-cue-gate/run_heldout3.py --items <held-out jsonl> --out <json>
"""
from __future__ import annotations

import argparse, hashlib, json, subprocess, sys, time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness3 as H3  # noqa: E402
import a13  # noqa: E402
a12 = a13.a12
R, B2, HO, V = H3.R, H3.B2, H3.HO, H3.B4.V
DS = 'D:/automata-eval/babel-train/ingested-deepseek-v1.json'
SN = 'D:/automata-eval/babel-train/ingested-sonnet-v1.json'
X2_CACHE = 'D:/automata-eval/babel/a1-3-cache/x2-verifier.pt'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--items', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args(); t0 = time.perf_counter()
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=HERE, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(['git', 'status', '--porcelain', '--', str(HERE), str(HERE.parent / 'A1-2-retrieval-gate'), str(H3.BABEL)],
                                cwd=HERE, capture_output=True, text=True).stdout.strip())
    S1 = H3.System(log=lambda *x: None, externals=[DS])
    S2 = H3.System(log=lambda *x: None, externals=[DS, SN], cache=X2_CACHE)
    items = H3.load_items(a.items)
    arms = ('Y', 'X', 'E', 'X2', 'E2'); rows = {k: [] for k in arms}; retr = Counter()
    for it in items:
        gold = H3.gold_of(it); g = gold is not None; retr['gold-act'] += g; out = {}
        _, _, base_y = S1.candidates(it['text'], 'y')
        for tag, S in (('', S1), ('2', S2)):
            t, toks, base, big = a12.expand(S, it['text'])
            retr[f'gold in X{tag} candidates'] += g and R.canon_key(gold) in base
            retr[f'gold in expanded{tag} candidates'] += g and R.canon_key(gold) in big
            ir, dec, _, _ = B2.decide(S.verifier('x').proba, t, toks, base, S.theta['x']); out['X' + tag] = (ir, dec)
            ir, dec, info = a12.decide_strict(S, t, toks, base, big); out['E' + tag] = (ir, dec)
            retr[f'E{tag} acts from expanded branch'] += dec == 'act' and info['branch'] == 'expanded'
            if tag == '':
                ir, dec, _, _ = B2.decide(S1.verifier('y').proba, t, toks, base_y, S1.theta['y']); out['Y'] = (ir, dec)
        for k in arms:
            j, _ = S1.judge(out[k][0], out[k][1], gold)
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
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    out = {'items sha256': V.validate(a.items)['file sha256'], 'n': len(items), 'code commit': commit, 'code clean': not dirty,
           'x cache sha256': sha(S1.x_cache), 'x2 cache sha256': sha(X2_CACHE), 'sonnet ingest sha256': sha(SN),
           'thetas': {'X': S1.theta, 'X2': S2.theta}, 'retrieval': dict(retr), 'arms': res,
           'per-id outcome codes': {k: {r[0]: r[3] for r in rows[k]} for k in arms}, 'total s': round(time.perf_counter() - t0, 1)}
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'per-id outcome codes'}, indent=1))


if __name__ == '__main__':
    main()
