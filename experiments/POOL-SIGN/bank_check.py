"""POOL-SIGN, after the run: did the two arms share one META1V2 work bank, and what did that change? Reads saved rows only.

    py -3.12 experiments/POOL-SIGN/bank_check.py <pool-sign results dir> <STRING-FIX results dir> [out.json]

The second directory holds a run of the same default with one arm per process (base_dev592, base_dev83, base_sm55).
"""
import glob
import json
import sys

A, B = 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2+POOLSIGN'


def files(d):
    return [[json.loads(l) for l in open(f, encoding='utf-8')] for f in sorted(glob.glob(d + '/rows-w*.jsonl'))]


def main(pool, single):
    out = {'shared': {}, 'against_single_arm_run': {}}
    for s in ('dev592', 'dev83', 'sm55', 'strings', 'signed'):
        ws = files(f'{pool}/{s}')
        pairs = [(x['meta1_bank'], y['meta1_bank']) for w in ws for x, y in zip(w, w[1:]) if x['arm'] != y['arm']]
        by = {a: {r['id']: r for w in ws for r in w if r['arm'] == a} for a in (A, B)}
        gap = [abs(by[A][k]['meta1_bank']['bonus'] - by[B][k]['meta1_bank']['bonus']) for k in by[A]]
        out['shared'][s] = {
            'adjacent_rows_of_different_arms': len(pairs),
            'balance_carried_over': sum(abs(x['bank_after'] - y['bank_before']) < 2e-6 for x, y in pairs),
            'of_these_nonzero': sum(x['bank_after'] != 0 for x, _ in pairs),
            'max_bonus_gap_between_arms_s': round(max(gap), 3),
            'same_program': sum(by[A][k].get('program') == by[B][k].get('program') for k in by[A]), 'tasks': len(by[A])}
        if s in ('strings', 'signed'): continue
        one = {r['id']: r for w in files(f'{single}/base_{s}') for r in w if r['arm'] == A}; two = by[A]
        eq = [k for k in one if abs(one[k]['meta1_bank']['bonus'] - two[k]['meta1_bank']['bonus']) < 1e-6]
        ne = [k for k in one if k not in eq]
        agree = lambda ks: {'tasks': len(ks), 'same_units': sum(one[k]['units'] == two[k]['units'] for k in ks),
                            'same_program': sum(one[k].get('program') == two[k].get('program') for k in ks)}
        out['against_single_arm_run'][s] = {
            'hidden_valid_single_vs_shared': [sum(bool(r.get('hidden_kernel')) for r in x.values()) for x in (one, two)],
            'bonus_total_s_single_vs_shared': [round(sum(r['meta1_bank']['bonus'] for r in x.values()), 2) for x in (one, two)],
            'equal_bonus': agree(eq), 'different_bonus': agree(ne),
            'outcome_differs': {k: {n: {'hidden_valid': bool(r.get('hidden_kernel')), 'via': r.get('via'), 'units_s': round(r['units'] / 1e11, 3),
                                        'bank_before_s': r['meta1_bank']['bank_before'], 'bonus_s': r['meta1_bank']['bonus'],
                                        'deduce_cap_s': r['scheduler']['caps'].get('deduce', {}).get('given')}
                                    for n, r in (('single', one[k]), ('shared', two[k]))}
                                for k in one if bool(one[k].get('hidden_kernel')) != bool(two[k].get('hidden_kernel'))}}
    return out


if __name__ == '__main__':
    text = json.dumps(main(sys.argv[1], sys.argv[2]), indent=1) + '\n'
    print(text)
    if len(sys.argv) > 3: open(sys.argv[3], 'w', encoding='utf-8', newline='\n').write(text)
