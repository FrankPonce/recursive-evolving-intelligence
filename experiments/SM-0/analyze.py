"""SM-0 analysis: applies the go rule (sm-0-proposal.md 6.2) and the failure classification (6.3) exactly as committed
before the screen was read (98a4376). Inputs: results_refs.json (refs.py), results/screen1x and results/screen4x
(screen.py), results_diag.json (diag.py).

    py -3.12 -I analyze.py [OUT_JSON]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ABILITY = {'T': 'learn', 'P': 'predict', 'O': 'predict', 'C1': 'plan', 'C2': 'plan'}
FORMATS = ('T', 'P', 'O', 'C1', 'C2')


def rows(d):
    out = {}
    for f in sorted((HERE / d).glob('rows-w*.jsonl')):
        for line in f.read_text().splitlines():
            r = json.loads(line)
            if 'task' in r:
                out[r['task']] = r
    return out


def main():
    refs = {r['id']: r for r in json.loads((HERE / 'results_refs.json').read_text())}
    s1, s4 = rows('results/screen1x'), rows('results/screen4x')
    diag = {r['id']: r for r in json.loads((HERE / 'results_diag.json').read_text())}
    ids = sorted(refs)
    assert set(ids) == set(s1) == set(s4), 'screens and refs must cover the same tasks'
    # expressible in the CURRENT language (C2 never: e_bfs is a prototype)
    expr = {i: bool(refs[i]['within_caps']) and refs[i]['format'] != 'C2' for i in ids}
    rep = {'n': len(ids), 'per_format': {}, 'per_ability': {}, 'per_class': {}}
    for f in FORMATS:
        sel = [i for i in ids if refs[i]['format'] == f]
        rep['per_format'][f] = {'tasks': len(sel), 'expressible_now': sum(expr[i] for i in sel),
                                'fit_1x': sum(s1[i]['fit'] for i in sel), 'hidden_1x': sum(s1[i]['hidden_ok'] for i in sel),
                                'long_1x': sum(bool(s1[i]['long_ok']) for i in sel),
                                'fit_4x': sum(s4[i]['fit'] for i in sel), 'hidden_4x': sum(s4[i]['hidden_ok'] for i in sel),
                                'long_4x': sum(bool(s4[i]['long_ok']) for i in sel),
                                'wrong_fit_1x': sum(s1[i]['fit'] and not s1[i]['hidden_ok'] for i in sel),
                                'wrong_fit_4x': sum(s4[i]['fit'] and not s4[i]['hidden_ok'] for i in sel)}
    H, S1, S4 = {}, {}, {}
    for a in ('learn', 'predict', 'plan'):
        sel = [i for i in ids if ABILITY[refs[i]['format']] == a]
        E = sum(expr[i] for i in sel)
        S1[a] = sum(s1[i]['hidden_ok'] for i in sel); S4[a] = sum(s4[i]['hidden_ok'] for i in sel)
        H[a] = sum(expr[i] and not s1[i]['hidden_ok'] for i in sel)
        rep['per_ability'][a] = {'tasks': len(sel), 'E_expressible_now': E, 'S_1x': S1[a], 'S_4x': S4[a], 'H_headroom': H[a],
                                 'solved_without_ref': [i for i in sel if s1[i]['hidden_ok'] and not expr[i]]}
    for i in ids:
        c = s1[i]['class']
        d = rep['per_class'].setdefault(c, Counter())
        d['tasks'] += 1; d['expressible_now'] += expr[i]; d['hidden_1x'] += s1[i]['hidden_ok']; d['hidden_4x'] += s4[i]['hidden_ok']
    Ht, dS = sum(H.values()), sum(S4.values()) - sum(S1.values())
    go = Ht >= 8 and dS <= Ht / 2
    no_prim = {'learn': H['learn'], 'predict': H['predict']}         # plan needs e_bfs (C2) under 6.2 rule 2
    first = max(no_prim, key=lambda a: (no_prim[a], a == 'learn'))
    rep['go_rule'] = {'H_total': Ht, 'S4_minus_S1': dS, 'half_H': Ht / 2, 'go': go, 'first_ability': first,
                      'C1_headroom': sum(expr[i] and not s1[i]['hidden_ok'] for i in ids if refs[i]['format'] == 'C1')}
    # failure classification at 4x (6.3)
    labels, detail = {}, defaultdict(list)
    for i in ids:
        r4 = s4[i]
        if r4['hidden_ok']:
            continue
        f = refs[i]['format']
        dg = diag.get(i, {})
        ident = dg.get('ident')
        if f in ('P', 'O') and ident is not None and ident.get('Q_min') is not None and not ident.get('first_generalizes'):
            lab = 'evidence'
        elif f == 'C2':
            lab = 'missing primitive'
        elif not refs[i]['within_caps']:
            lab = 'representation (' + '+'.join(refs[i]['binding']) + ')'
        else:
            small = refs[i]['nodes'] <= 15
            sub = 'ref<=15' if small else 'ref>15'
            if f in ('T', 'C1'):
                ind = {x['grammar']: x for x in dg.get('induce', [])}
                gs = [g for g in ('I1', 'I1+cond') if ind.get(g, {}).get('hidden_ok')]
                sub += ', synthesize finds body: ' + (gs[0] if gs else 'no')
            lab = 'search reach (' + sub + ')'
        if r4['fit']:
            lab = 'wrong fit: ' + ('evidence' if lab == 'evidence' else 'overfit')
        labels[i] = lab; detail[lab.split(' (')[0]].append(i)
    rep['failures_4x'] = dict(Counter(labels.values()))
    rep['failures_4x_by_format'] = {f: dict(Counter(v for k, v in labels.items() if refs[k]['format'] == f)) for f in FORMATS}
    rep['failure_labels'] = labels
    # diagnostics summaries
    ind_sum = {}
    for g in ('I1', 'I1+cond'):
        for f in ('T', 'C1'):
            sel = [diag[i] for i in ids if refs[i]['format'] == f and i in diag]
            hits = [x for d in sel for x in d.get('induce', []) if x['grammar'] == g]
            ind_sum[f'{f} {g}'] = {'tasks': len(sel), 'body_found': sum(x.get('body') is not None for x in hits),
                                   'hidden_ok': sum(bool(x.get('hidden_ok')) for x in hits),
                                   'long_ok': sum(bool(x.get('long_ok')) for x in hits)}
    rep['diag_induce'] = ind_sum
    idn = [(i, diag[i]['ident']) for i in ids if 'ident' in diag.get(i, {})]
    rep['diag_ident'] = {f: {'tasks': sum(refs[i]['format'] == f for i, _ in idn),
                             'Q_min_equals_true_Q': sum(refs[i]['format'] == f and d.get('Q_min') == d.get('true_Q') for i, d in idn),
                             'first_generalizes': sum(refs[i]['format'] == f and bool(d.get('first_generalizes')) for i, d in idn),
                             'all_generalize': sum(refs[i]['format'] == f and bool(d.get('all_generalize')) for i, d in idn),
                             'cap_hit': sum(refs[i]['format'] == f and bool(d.get('cap_hit')) for i, d in idn),
                             'undetermined (cap hit, no machine found)': sum(refs[i]['format'] == f and d.get('Q_min') is None for i, d in idn)}
                         for f in ('P', 'O')}
    rep['solved'] = {i: {'1x': s1[i]['hidden_ok'], '4x': s4[i]['hidden_ok'], 'via_4x': s4[i]['via'], 'program_4x': s4[i]['program']}
                     for i in ids if s1[i]['hidden_ok'] or s4[i]['hidden_ok'] or s1[i]['fit'] or s4[i]['fit']}
    rep['integrity'] = {'state_changed': sum(not r['state_unchanged'] for r in list(s1.values()) + list(s4.values())),
                        'errors': sum(str(r['via']).startswith('error') for r in list(s1.values()) + list(s4.values())),
                        'over_allowance': sum((r.get('overshoot_units') or 0) > 0 and r['fit'] for r in list(s1.values()) + list(s4.values()))}
    rep['wall_s'] = {'1x': round(sum(r['wall'] for r in s1.values())), '4x': round(sum(r['wall'] for r in s4.values()))}
    txt = json.dumps(rep, indent=1, default=str)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(txt)
    print(txt)


if __name__ == '__main__':
    main()
