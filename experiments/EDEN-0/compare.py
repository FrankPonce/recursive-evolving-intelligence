"""EDEN-0 / ACTIVE-1 comparison: active vs random exploration at equal interaction budgets (frozen rule: RULE.md).
One process, sequential (laptop load rule). Development.

    py -3.12 -I experiments/EDEN-0/compare.py OUT_DIR [--families 11-22] [--budget 60]
"""
import json
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1]))
import demo  # noqa: E402


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    fams = '11-22'; budget = 60
    if '--families' in sys.argv:
        fams = sys.argv[sys.argv.index('--families') + 1]
    if '--budget' in sys.argv:
        budget = int(sys.argv[sys.argv.index('--budget') + 1])
    lo, hi = (int(v) for v in fams.split('-'))
    rows = []
    for f in range(lo, hi + 1):
        for mode in ('active', 'random'):
            t0 = time.time()
            try:
                r = demo.run(family=f, layout=1, transfer=2, level='E2', budget=budget, mode=mode, seed=f)
                r.pop('log'); err = None
            except Exception as e:  # noqa: BLE001
                r, err = {}, repr(e)
            rows.append({'family': f, 'mode': mode, 'error': err, 'wall_s': round(time.time() - t0, 1),
                         **{k: r.get(k) for k in ('explore_steps', 'identified_at_step', 'identification_after_explore',
                                                  'goal_A', 'transfer_identification_B', 'transfer_goal_B',
                                                  'prediction_errors', 'work_units')}})
            print(json.dumps(rows[-1]), flush=True)
    det = []
    for f in (lo, lo + 1):                                    # determinism: rerun 2 families (ACTIVE)
        r = demo.run(family=f, layout=1, transfer=2, level='E2', budget=budget, mode='active', seed=f); r.pop('log')
        a = next(x for x in rows if x['family'] == f and x['mode'] == 'active')
        det.append(all(r.get(k) == a.get(k) for k in ('explore_steps', 'identified_at_step', 'identification_after_explore',
                                                       'goal_A', 'transfer_goal_B', 'work_units')))
    I = lambda m: [x['identified_at_step'] or budget + 1 for x in rows if x['mode'] == m]  # noqa: E731
    F = {m: {x['family']: x['identification_after_explore'] or 0 for x in rows if x['mode'] == m} for m in ('active', 'random')}
    T = {m: sum(bool(x['transfer_goal_B']) for x in rows if x['mode'] == m) for m in ('active', 'random')}
    G = {m: sum(bool(x['goal_A']) for x in rows if x['mode'] == m) for m in ('active', 'random')}
    n = hi - lo + 1
    rule = {'1_median_I_lower': statistics.median(I('active')) < statistics.median(I('random')),
            '2_F_not_lower_in_8_of_12': sum(F['active'][f] >= F['random'][f] for f in F['active']) >= round(8 * n / 12),
            '3_transfer': T['active'] >= T['random'] and T['active'] >= round(9 * n / 12),
            '4_integrity': all(x['error'] is None for x in rows) and all(det)}
    rule['active_better'] = all(rule.values())
    summary = {'median_I': {m: statistics.median(I(m)) for m in ('active', 'random')}, 'I': {m: I(m) for m in ('active', 'random')},
               'F_mean': {m: round(statistics.mean(F[m].values()), 3) for m in F}, 'goal_A': G, 'transfer_goal_B': T,
               'determinism': det, 'rule': rule, 'rows': rows}
    (out / 'compare.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main()
