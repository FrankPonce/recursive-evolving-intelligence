"""COVER-4 summary: the frozen specialist rule of experiments/COVER-4/RULE.md (committed before any result), applied to
the bench_mode rows written by verda_cover4.sh. Correct / wrong / unanswered per arm, set and routed class.

    python -I experiments/COVER-4/cover4_summary.py results/cover4 [--unit-ok 1|0]
"""
import json
import sys
from pathlib import Path

B = 'NEW+ALL+M2r+W2'
SPEC = ('NEW+ALL+M2r+W2+D(COVERs)', 'NEW+ALL+M2r+W2+D(COVER4)')
REF = 'NEW+ALL+M2r+W2+COVER4'
SETS = ('ss_dev592', 'ss_dev83', 'ss_sm55')


def rows(d):
    out = {}
    for f in sorted(Path(d).glob('rows-w*.jsonl')):
        for line in f.read_text(encoding='utf-8').splitlines():
            if line.strip():
                r = json.loads(line)
                out[(r['arm'], r['id'])] = r
    return out


def cls(r):
    if r.get('fit') is True and r.get('hidden_kernel') is True:
        return 'correct'
    if r.get('fit') is True and r.get('hidden_kernel') is False:
        return 'wrong'
    return 'unanswered'


def main(argv):
    root = Path(argv[0])
    unit_ok = '--unit-ok' not in argv or argv[argv.index('--unit-ok') + 1] == '1'
    R = {s: rows(root / s) for s in SETS}
    missing = [s for s in SETS if not R[s]]
    rep = {'unit_gate': unit_ok, 'missing_sets': missing}
    if missing:
        rep['verdict'] = f'incomplete: {missing}'
        return rep
    route = {}
    route_mismatch = 0
    for s in SETS:
        for (a, i), r in R[s].items():
            if a in SPEC:
                k = (s, i)
                v = r.get('route') not in (None, 'not routed')
                if k in route and route[k] != v:
                    route_mismatch += 1
                route[k] = v
    arms = sorted({a for s in SETS for a, _ in R[s]})
    table, tot = {}, {}
    for s in SETS:
        ids = sorted({i for a, i in R[s] if a == B})
        for a in arms:
            for c in ('routed', 'other'):
                sel = [i for i in ids if route.get((s, i), False) == (c == 'routed') and (a, i) in R[s]]
                cnt = {'correct': 0, 'wrong': 0, 'unanswered': 0}
                for i in sel:
                    cnt[cls(R[s][(a, i)])] += 1
                table.setdefault(a, {}).setdefault(s, {})[c] = cnt
    for a in arms:
        tot[a] = {c: {k: sum(table[a][s][c][k] for s in SETS) for k in ('correct', 'wrong', 'unanswered')} for c in ('routed', 'other')}
        tot[a]['all'] = {k: tot[a]['routed'][k] + tot[a]['other'][k] for k in ('correct', 'wrong', 'unanswered')}
    integ = {}
    for a in arms:                                   # bench_mode's own counts (summary.json), per set, summed
        integ[a] = {'compiled_disagree': 0, 'errors': 0}
        for s in SETS:
            f = root / s / 'summary.json'
            arms_s = json.loads(f.read_text(encoding='utf-8'))['arms'] if f.exists() else {}
            for k in ('compiled_disagree', 'errors'):
                integ[a][k] += int((arms_s.get(a) or {}).get(k) or 0)
    rep.update(table=table, totals=tot, integrity=integ, route_mismatch=route_mismatch,
               routed_counts={s: sum(v for (ss, _), v in route.items() if ss == s) for s in SETS})
    ident = {}
    for a in SPEC:
        same = n = 0
        for s in SETS:
            for i in {i for x, i in R[s] if x == B}:
                if not route.get((s, i), False) and (a, i) in R[s]:
                    n += 1
                    same += all(R[s][(a, i)].get(k) == R[s][(B, i)].get(k) for k in ('fit', 'hidden_kernel', 'program'))
        ident[a] = {'non_routed': n, 'identical': same}
    rep['non_routed_identity'] = ident
    checks = {}
    for a in SPEC:
        if a not in tot:
            continue
        c = {'1_routed_gain': tot[a]['routed']['correct'] > tot[B]['routed']['correct'],
             '2_non_routed_not_lower_every_set': all(table[a][s]['other']['correct'] >= table[B][s]['other']['correct'] for s in SETS),
             '3_dev592_dev83_not_lower': all(sum(table[a][s][c_]['correct'] for c_ in ('routed', 'other')) >=
                                             sum(table[B][s][c_]['correct'] for c_ in ('routed', 'other')) for s in ('ss_dev592', 'ss_dev83')),
             '4_integrity': route_mismatch == 0 and integ[a]['compiled_disagree'] == 0 and integ[a]['errors'] == 0
                            and integ[B]['compiled_disagree'] == 0 and integ[B]['errors'] == 0,
             '5_unit_gate': unit_ok}
        c['advances'] = all(c.values())
        checks[a] = c
    rep['rule'] = checks
    adv = [a for a in checks if checks[a]['advances']]
    if adv:
        best = max(adv, key=lambda a: (tot[a]['routed']['correct'], -tot[a]['routed']['wrong']))
        rep['verdict'] = (f'{best} advances as a SPECIALIST (routed tasks only): routed correct/wrong/unanswered '
                          f'{tot[best]["routed"]} vs B {tot[B]["routed"]}; overall {tot[best]["all"]} vs B {tot[B]["all"]}')
        rep['advance'] = best
    else:
        rep['verdict'] = 'no specialist arm advances under the frozen rule (recorded as a negative)'
        rep['advance'] = None
    return rep


if __name__ == '__main__':
    r = main(sys.argv[1:])
    (Path(sys.argv[1]) / 'COVER4_SUMMARY.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
    print(json.dumps({k: r[k] for k in ('verdict', 'totals', 'rule', 'route_mismatch', 'routed_counts', 'non_routed_identity') if k in r}, indent=1))
