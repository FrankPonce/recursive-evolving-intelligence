"""COND-1 + COVER reading (docs/research/cover-1.md section 5): counts and the pre-stated reading rule.
    py -3.12 -I read_cover.py SM_DIR REG_DIR [OUT_JSON]"""
import json
import statistics
import sys
from pathlib import Path

BASE, ARMS = 'B1+M2r+W2', ('B1+M2r+C+W2', 'B1+M2r+Cs+W2', 'B1+M2r+V+W2', 'B1+M2r+CV+W2')


def rows(d):
    out = {}
    for f in sorted(Path(d).glob('rows-w*.jsonl')):
        for line in f.read_text(encoding='utf-8').splitlines():
            r = json.loads(line)
            if 'task' in r:
                out[(r['arm'], r['task'])] = r
    return out, len(list(Path(d).glob('*.error')))


def main():
    sm, e1 = rows(sys.argv[1]); reg, e2 = rows(sys.argv[2])
    out = {'error_files': e1 + e2}
    for name, R in (('sm', sm), ('reg', reg)):
        ids = sorted({t for _, t in R})
        H = lambda a: sum(bool(R[(a, t)]['hidden_ok']) for t in ids)
        WF = lambda a: sum(bool(R[(a, t)]['fit']) and not R[(a, t)]['hidden_ok'] for t in ids)
        out[name] = {a: {'hidden': H(a), 'wrong_fits': WF(a), 'median_units': statistics.median(R[(a, t)]['units'] for t in ids),
                         'errors': sum(str(R[(a, t)]['via']).startswith('error') for t in ids),
                         'state_changes': sum(not R[(a, t)]['state_unchanged'] for t in ids)} for a in (BASE,) + ARMS}
        for a in ARMS:
            out[name][f'{a} vs {BASE}'] = {'gains': sorted(t for t in ids if R[(a, t)]['hidden_ok'] and not R[(BASE, t)]['hidden_ok']),
                                           'losses': sorted(t for t in ids if R[(BASE, t)]['hidden_ok'] and not R[(a, t)]['hidden_ok'])}
    rule = {}
    for a in ARMS:
        r, s = out['reg'], out['sm']
        rule[a] = {'regression_gain_ge_3': r[a]['hidden'] - r[BASE]['hidden'] >= 3,
                   'regression_no_loss': r[a]['hidden'] >= r[BASE]['hidden'] - 2 and len(r[f'{a} vs {BASE}']['losses']) <= 2,
                   'wrong_fits': r[a]['wrong_fits'] <= r[BASE]['wrong_fits'] + 1 and s[a]['wrong_fits'] <= s[BASE]['wrong_fits'] + 1,
                   'work': r[a]['median_units'] <= 1.05 * r[BASE]['median_units'],
                   'sm_gain_ge_3': s[a]['hidden'] - s[BASE]['hidden'] >= 3}
        rule[a]['carry_forward'] = (rule[a]['regression_no_loss'] and rule[a]['wrong_fits'] and rule[a]['work']
                                    and (rule[a]['regression_gain_ge_3'] or rule[a]['sm_gain_ge_3']))
    out['reading_rule'] = rule
    txt = json.dumps(out, indent=1)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(txt, encoding='utf-8')
    print(txt)


if __name__ == '__main__':
    main()
