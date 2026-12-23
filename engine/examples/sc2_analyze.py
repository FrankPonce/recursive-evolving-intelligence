"""SC-2 analysis, fixed before the material exists (PREREG_SC2.md, "Analysis").

  python examples/sc2_analyze.py RESULTS_DIR      # reads summary.json and rows.jsonl written by examples/sc_study.py --part sc2

Clean tasks = tasks no curriculum lesson solves outright on all 40 cases (the runner's overlap check).
Primary: KG against P on clean tasks, exact two-sided sign test on discordant tasks, alpha 0.05.
Secondary (Holm, family-wise alpha 0.05): KG > SG, KG > MEM-chain, KG > KG-noqual (one exact two-sided sign test each).
Descriptive: MFKG against KG (non-inferiority margin 1 task), KG-shuf, reliability, costs, task families.
"""
import json
import math
import sys
from pathlib import Path


def sign_p(w, l):
    n = w + l
    if n == 0: return 1.0
    k = min(w, l); return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    d = Path(sys.argv[1]); summ = json.loads((d / 'summary.json').read_text())
    rows = [json.loads(x) for x in (d / 'rows.jsonl').read_text().splitlines()]
    root = Path(__file__).resolve().parents[1]; fam = json.loads((root / 'data' / 'sc2-kimi' / 'index.json').read_text())
    arms = sorted({r['arm'] for r in rows}); tasks = sorted({r['task'] for r in rows}); clean = [t for t in tasks if t not in summ['overlap_with_lessons']]
    ok = {a: {r['task'] for r in rows if r['arm'] == a and r['hidden_valid']} for a in arms}

    def paired(a, b, on):
        w = sorted((ok[a] - ok[b]) & set(on)); l = sorted((ok[b] - ok[a]) & set(on))
        return {'a': a, 'b': b, 'gains': w, 'losses': l, 'n_gains': len(w), 'n_losses': len(l), 'p': round(sign_p(len(w), len(l)), 5)}

    prim = paired('KG', 'P', clean); prim['supported'] = prim['n_gains'] > prim['n_losses'] and prim['p'] < 0.05
    sec = [paired('KG', b, clean) for b in ('SG', 'MEM-chain', 'KG-noqual')]
    order = sorted(range(len(sec)), key=lambda i: sec[i]['p']); m = len(sec); stop = False
    for rank, i in enumerate(order):
        thr = 0.05 / (m - rank); s = sec[i]; s['holm_threshold'] = round(thr, 5)
        s['supported'] = (not stop) and s['n_gains'] > s['n_losses'] and s['p'] < thr
        if not s['supported']: stop = True
    vo = {a: sum(r['found'] is not None and not r['hidden_valid'] for r in rows if r['arm'] == a) for a in arms}
    solved_clean = {a: len(ok[a] & set(clean)) for a in arms}
    cost = {a: summ['arms'][a] for a in arms}
    out = {
        'tasks': len(tasks), 'clean': len(clean), 'overlap': summ['overlap_with_lessons'],
        'solved': {a: len(ok[a]) for a in arms}, 'solved_clean': solved_clean,
        'primary_KG_vs_P': prim, 'secondary_holm': sec,
        'MFKG_noninferior_to_KG': solved_clean.get('MFKG', 0) >= solved_clean.get('KG', 0) - 1,
        'reliability': {'visible_only': vo, 'KG_within_P_plus_2': vo.get('KG', 0) <= vo.get('P', 0) + 2},
        'costs': {a: {k: cost[a][k] for k in ('generated', 'activation_execs', 'storage_execs', 'cpu')} | {'cpu_per_solve': round(cost[a]['cpu'] / max(1, len(ok[a])), 2)} for a in arms},
        'families': {f: {a: len([t for t in ok[a] if fam.get(t) == f]) for a in arms} | {'n': sum(v == f for v in fam.values() if True)} for f in sorted(set(fam.values()))},
        'accessibility_4C': summ.get('accessibility_4C'),
    }
    (d / 'analysis.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
