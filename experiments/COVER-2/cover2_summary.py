"""COVER-2 summary: applies the frozen default-on rule of experiments/COVER-2/RULE.md (committed before any result) to the
bench_mode summaries written by verda_cover2.sh.

    python -I experiments/COVER-2/cover2_summary.py results/cover2 [--unit-ok 1|0]
"""
import json
import sys
from pathlib import Path

BASE = 'NEW+ALL+M2r+W2'
EXTRAS = {'NEW+ALL+M2r+W2+COND': 1, 'NEW+ALL+M2r+W2+CONDs': 1, 'NEW+ALL+M2r+W2+COVER': 1, 'NEW+ALL+M2r+W2+CV': 1,
          'NEW+ALL+M2r+W2+COVER+M': 2}
SETS = ('ss_dev592', 'ss_dev83', 'ss_sm55')
KEYS = ('tasks', 'hidden_valid', 'wrong_fit', 'compiled_disagree', 'errors')


def main(argv):
    root = Path(argv[0])
    unit_ok = '--unit-ok' not in argv or argv[argv.index('--unit-ok') + 1] == '1'
    per = {}
    for s in SETS:
        f = root / s / 'summary.json'
        if not f.exists():
            per[s] = None
            continue
        arms = json.loads(f.read_text(encoding='utf-8'))['arms']
        per[s] = {a: {k: arms[a].get(k, 0) for k in KEYS} for a in arms}
    missing = [s for s in SETS if per[s] is None]
    rep = {'sets': per, 'missing_sets': missing, 'unit_gate': unit_ok}
    if missing:
        rep['verdict'] = f'incomplete: missing {missing}; no decision'
        return rep
    tot = lambda a, k: sum(per[s][a][k] for s in SETS)  # noqa: E731
    arms = [BASE] + [a for a in EXTRAS if all(a in per[s] for s in SETS)]
    rep['totals'] = {a: {k: tot(a, k) for k in KEYS} for a in arms}
    checks = {}
    base_integrity = tot(BASE, 'compiled_disagree') == 0 and tot(BASE, 'errors') == 0
    for a in arms[1:]:
        c = {'1_not_lower_on_any_set': all(per[s][a]['hidden_valid'] >= per[s][BASE]['hidden_valid'] for s in SETS),
             '2_higher_in_total': tot(a, 'hidden_valid') > tot(BASE, 'hidden_valid'),
             '3_wrong_fits_not_higher': tot(a, 'wrong_fit') <= tot(BASE, 'wrong_fit'),
             '4_unit_gate': unit_ok,
             '5_integrity': base_integrity and tot(a, 'compiled_disagree') == 0 and tot(a, 'errors') == 0}
        c['qualifies'] = all(c.values())
        checks[a] = c
    rep['rule'] = checks
    q = [a for a in checks if checks[a]['qualifies']]
    if q:
        best = max(q, key=lambda a: (tot(a, 'hidden_valid'), -tot(a, 'wrong_fit'), -EXTRAS[a]))
        rep['verdict'] = (f'adopt {best} into the single-shot default ({tot(best, "hidden_valid")} hidden-valid / '
                          f'{tot(best, "wrong_fit")} wrong fits vs {BASE} {tot(BASE, "hidden_valid")} / {tot(BASE, "wrong_fit")})')
        rep['adopt'] = best
    else:
        rep['verdict'] = f'no extra qualifies: the single-shot default stays {BASE} (recorded as a negative)'
        rep['adopt'] = None
    return rep


if __name__ == '__main__':
    r = main(sys.argv[1:])
    out = Path(sys.argv[1]) / 'COVER2_SUMMARY.json'
    out.write_text(json.dumps(r, indent=1), encoding='utf-8')
    print(json.dumps(r, indent=1))
