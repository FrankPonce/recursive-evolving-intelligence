"""CURIOSITY first check: summary and the frozen stop rule (PLAN.md section 2).

    python -I experiments/CURIOSITY/check_summary.py RESULTS_DIR
Per shard and topic: G_r = mean grade of the topic's tasks in round r (rei/curiosity.grade). A topic MOVES if
|G_r - G_(r-1)| >= MOVE for some r >= 2. Its graded part MOVES if, over its tasks unsolved in both rounds r-1 and r, the
mean |partial_r - partial_(r-1)| >= MOVE for some r >= 2 (movement not explained by new solves).
GO if, pooled over shards, at least 25 % of PRACTICED topics move AND at least 10 % of them move in the graded part;
otherwise STOP CURIOSITY at the check.
"""
import glob
import json
import sys
from pathlib import Path

MOVE = 0.05
SHARE_MOVE = 0.25
SHARE_PARTIAL = 0.10


def main():
    root = Path(sys.argv[1]); rows, cons, meta = [], [], []
    for f in sorted(glob.glob(str(root / 'rows-s*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                (rows if 'round' in r else cons if 'after_round' in r else meta).append(r)
    per = {}
    for r in rows:
        per.setdefault((r['shard'], r['topic']), {'practiced': r['practiced'], 'rounds': {}}) \
           .setdefault('rounds', {}).setdefault(r['round'], {})[r['id']] = r
    out = {'topics': {}, 'by group': {}}
    for (sh, key), d in per.items():
        R = sorted(d['rounds'])
        G = {k: sum(x['grade'] for x in d['rounds'][k].values()) / len(d['rounds'][k]) for k in R}
        dg = [abs(G[k] - G[k_]) for k_, k in zip(R, R[1:])]
        dp = []
        for k_, k in zip(R, R[1:]):
            both = [i for i in d['rounds'][k] if i in d['rounds'][k_] and not d['rounds'][k][i]['solved'] and not d['rounds'][k_][i]['solved']]
            dp.append(sum(abs(d['rounds'][k][i]['partial'] - d['rounds'][k_][i]['partial']) for i in both) / len(both) if both else 0.0)
        out['topics'][f'{sh}:{key}'] = {'practiced': d['practiced'], 'grade by round': [round(G[k], 4) for k in R],
                                        'moves': bool(dg) and max(dg) >= MOVE, 'graded part moves': bool(dp) and max(dp) >= MOVE,
                                        'solved by round': [sum(x['solved'] for x in d['rounds'][k].values()) for k in R],
                                        'tasks': len(d['rounds'][R[0]])}
    for grp, flag in (('practiced', True), ('rested', False)):
        T = [t for t in out['topics'].values() if t['practiced'] == flag]
        out['by group'][grp] = {'topics': len(T), 'moving': sum(t['moves'] for t in T),
                                'moving share': round(sum(t['moves'] for t in T) / len(T), 3) if T else None,
                                'graded part moving': sum(t['graded part moves'] for t in T),
                                'graded part share': round(sum(t['graded part moves'] for t in T) / len(T), 3) if T else None}
    P = out['by group']['practiced']
    units = sum(r.get('units') or 0 for r in rows); units_p = sum(r.get('units_partial') or 0 for r in rows)
    out['signal cost: partial units / solve units'] = round(units_p / units, 4) if units else None
    out['consolidations'] = cons
    out['material'] = meta
    out['rule'] = {f'practiced topics moving >= {SHARE_MOVE:.0%}': bool(P['topics']) and P['moving share'] >= SHARE_MOVE,
                   f'practiced topics whose graded part moves >= {SHARE_PARTIAL:.0%}': bool(P['topics']) and P['graded part share'] >= SHARE_PARTIAL}
    out['verdict'] = 'GO: the graded signal moves; the selector can be built' if all(out['rule'].values()) else \
        'STOP CURIOSITY at the check: the graded signal does not move enough to rank topics'
    R_ = out['by group']['rested']
    if R_['topics'] and P['topics'] and R_['moving share'] is not None and R_['moving share'] >= P['moving share']:
        out['warning'] = 'rested topics move as much as practiced ones: the signal may track library growth, not practice'
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
