"""WITNESS-2 reading (docs/research/witness-2.md section 6): counts per arm and the pre-stated reading rule.
    py -3.12 -I read_w2.py SM_DIR REG_DIR [OUT_JSON]"""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path


def rows(d):
    out = {}
    for f in sorted(Path(d).glob('rows-w*.jsonl')):
        for line in f.read_text().splitlines():
            r = json.loads(line)
            if 'task' in r:
                out[(r['arm'], r['task'])] = r
    return out, len(list(Path(d).glob('*.error')))


def main():
    sm, e1 = rows(sys.argv[1]); reg, e2 = rows(sys.argv[2])
    out = {'error_files': e1 + e2}
    for name, R in (('sm', sm), ('reg', reg)):
        ids = sorted({t for _, t in R}); arms = sorted({a for a, _ in R})
        H = lambda a: sum(bool(R[(a, t)]['hidden_ok']) for t in ids)
        out[name] = {a: {'hidden': H(a), 'wrong_fits': sum(bool(R[(a, t)]['fit']) and not R[(a, t)]['hidden_ok'] for t in ids),
                         'median_units': statistics.median(R[(a, t)]['units'] for t in ids),
                         'errors': sum(str(R[(a, t)]['via']).startswith('error') for t in ids),
                         'state_changes': sum(not R[(a, t)]['state_unchanged'] for t in ids)} for a in arms}
        for a, b in (('B1+W2', 'B1'), ('B1+M2r+W2', 'B1+M2r')):
            out[name][f'{a} vs {b}'] = {'gains': sorted(t for t in ids if R[(a, t)]['hidden_ok'] and not R[(b, t)]['hidden_ok']),
                                        'losses': sorted(t for t in ids if R[(b, t)]['hidden_ok'] and not R[(a, t)]['hidden_ok'])}
        ws = Counter()
        for (a, t), r in R.items():
            if a == 'B1+W2' and r.get('witness_stats'):
                ws.update(r['witness_stats'])
        out[name]['witness_outcomes_B1+W2'] = dict(sorted(ws.items()))
    r, s = out['reg'], out['sm']
    rule1 = (r['B1+W2']['hidden'] - r['B1']['hidden'] >= 3 and len(r['B1+W2 vs B1']['losses']) <= 2
             and r['B1+W2']['wrong_fits'] <= r['B1']['wrong_fits'] + 1 and r['B1+W2']['median_units'] <= 1.05 * r['B1']['median_units'])
    rule2 = r['B1+M2r+W2']['hidden'] >= r['B1+M2r']['hidden'] and s['B1+M2r+W2']['hidden'] >= s['B1+M2r']['hidden']
    out['reading_rule'] = {'1_regression_gain': rule1, '2_on_top_of_B1+M2r': rule2, 'carry_forward': rule1 and rule2}
    txt = json.dumps(out, indent=1)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(txt)
    print(txt)


if __name__ == '__main__':
    main()
