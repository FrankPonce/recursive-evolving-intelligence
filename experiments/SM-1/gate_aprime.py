"""SM-1 Stage A' gate and readings (docs/research/sm-1-prereg.md section 10).

    py -3.12 -I gate_aprime.py SM_DIR REG_DIR [OUT_JSON]
      SM_DIR   screen.py on SM dev, arms M2s,B1r,B1+M2r,B1+M2sr,B0,B1,M2
      REG_DIR  screen.py on the 592-task integer-list screen, arms I1,M2s,B1,B1r,B1+M2r,B1+M2sr,B0
Stage A's rows for the identity checks are read from this repo (results/stageA/sm, results/stageA/reg_summary.json).
"""
import hashlib
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNDETERMINED = {'SM0-D2-modk53-P', 'SM0-D2-modk53-O', 'SM0-D3-reset5-P', 'SM0-D3-reset5-O', 'SM0-D4-track6-O'}


def rows(d):
    out = {}
    for f in sorted(Path(d).glob('rows-w*.jsonl')):
        for line in f.read_text().splitlines():
            r = json.loads(line)
            if 'task' in r:
                out[(r['arm'], r['task'])] = r
    return out, len(list(Path(d).glob('*.error')))


def H(R, arm, ids):
    return sum(bool(R[(arm, t)]['hidden_ok']) for t in ids)


def WF(R, arm, ids):
    return sum(bool(R[(arm, t)]['fit']) and not R[(arm, t)]['hidden_ok'] for t in ids)


def main():
    sm, e1 = rows(sys.argv[1]); reg, e2 = rows(sys.argv[2])
    a_sm, _ = rows(HERE / 'results' / 'stageA' / 'sm')
    a_reg = {(r['arm'], r['task']): r for r in json.loads((HERE / 'results' / 'stageA' / 'reg_summary.json').read_text())}
    ids = sorted({t for _, t in sm}); rids = sorted({t for _, t in reg})
    fmt = {t: sm[('B0', t)]['format'] for t in ids}
    learn = [t for t in ids if fmt[t] in ('T', 'C1')]; pred = [t for t in ids if fmt[t] in ('P', 'O')]
    pred_id = [t for t in pred if t not in UNDETERMINED]
    base = lambda S: max(H(sm, 'B0', S), H(sm, 'B1', S))
    base_arm = 'B1' if H(sm, 'B1', ids) > H(sm, 'B0', ids) else 'B0'
    sm_arms = sorted({a for a, _ in sm}); reg_arms = sorted({a for a, _ in reg})
    out = {'sm_counts': {a: {'all': H(sm, a, ids), 'learn': H(sm, a, learn), 'predict': H(sm, a, pred),
                             'predict_identified': H(sm, a, pred_id), 'wrong_fits': WF(sm, a, ids),
                             **{f: H(sm, a, [t for t in ids if fmt[t] == f]) for f in ('T', 'P', 'O', 'C1', 'C2')}}
                         for a in sm_arms},
           'reg_counts': {a: {'hidden': H(reg, a, rids), 'wrong_fits': WF(reg, a, rids),
                              'median_units': statistics.median(reg[(a, t)]['units'] for t in rids)} for a in reg_arms}}
    # M2s gates
    sm_gain = sum(bool(sm[('M2s', t)]['hidden_ok']) and bool(sm[('M2s', t)].get('sm_induced')) and not sm[(base_arm, t)]['hidden_ok'] for t in learn)
    g = {'learn_gain': H(sm, 'M2s', learn) - base(learn), 'learn_gain_from_sm': sm_gain,
         'predict_gain': H(sm, 'M2s', pred) - base(pred),
         'predict_gain_identified': H(sm, 'M2s', pred_id) - max(H(sm, 'B0', pred_id), H(sm, 'B1', pred_id)),
         'wrong_fits': WF(sm, 'M2s', ids), 'base_arm': base_arm, 'base_wrong_fits': WF(sm, base_arm, ids)}
    rb, rm = out['reg_counts']['B0'], out['reg_counts']['M2s']
    g['regression'] = {'B0': rb, 'M2s': rm}
    ident = {}
    for arm in ('B0', 'B1', 'M2'):
        ident[f'SM {arm}'] = sum(any(json.dumps(sm[(arm, t)].get(k)) != json.dumps(a_sm.get((arm, t), {}).get(k, 'MISSING'))
                                     for k in ('fit', 'hidden_ok', 'program', 'units')) for t in ids)
    ident['REG B0'] = sum(any(reg[('B0', t)].get(k) != a_reg.get(('B0', t), {}).get(k, 'MISSING') for k in ('fit', 'hidden_ok', 'prog', 'units'))
                          for t in rids)
    allr = list(sm.values()) + list(reg.values())
    integ = {'error_files': e1 + e2, 'errors': sum(str(r['via']).startswith('error') for r in allr),
             'state_changes': sum(not r['state_unchanged'] for r in allr),
             'over_allowance_accepts': sum(bool(r['fit']) and (r.get('overshoot_units') or 0) > 0 for r in allr),
             'differences_from_stage_A': ident}
    integ_ok = (integ['error_files'] == integ['errors'] == integ['state_changes'] == integ['over_allowance_accepts'] == 0
                and all(v == 0 for v in ident.values()))
    g['pass'] = {'1_learn': g['learn_gain'] >= 3 and sm_gain >= 2, '2_predict': g['predict_gain'] >= 3 and g['predict_gain_identified'] >= 3,
                 '3_wrong_fits': g['wrong_fits'] <= g['base_wrong_fits'] + 1,
                 '4_regression': rm['hidden'] >= rb['hidden'] - 2 and rm['wrong_fits'] <= rb['wrong_fits'] + 2 and rm['median_units'] <= 1.05 * rb['median_units'],
                 '5_integrity': integ_ok}
    out['M2s_gate'] = g; out['integrity'] = integ
    out['M2s_passes_stage_A_prime'] = all(g['pass'].values())
    # tuning readings (not gates)
    tun = {}
    for arm in ('B1+M2r', 'B1+M2sr'):
        d_sm = H(sm, arm, ids) - max(H(sm, 'B1', ids), H(sm, 'B1r', ids))
        d_reg = H(reg, arm, rids) - max(H(reg, 'B1', rids), H(reg, 'B1r', rids))
        tun[arm] = {'sm_minus_max_B1_B1r': d_sm, 'reg_minus_max_B1_B1r': d_reg, 'additive_by_rule': d_sm >= 3 and d_reg >= 0}
    tun['B1r_minus_B1'] = {'sm': H(sm, 'B1r', ids) - H(sm, 'B1', ids), 'reg': H(reg, 'B1r', rids) - H(reg, 'B1', rids)}
    out['tuning_readings'] = tun
    out['I1_exact_static_on_592'] = {'I1': H(reg, 'I1', rids), 'stage_A_M1_and_M2': 129, 'stage_A_B0': 114,
                                     'I1_minus_B0': H(reg, 'I1', rids) - H(reg, 'B0', rids)}
    txt = json.dumps(out, indent=1)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(txt)
    print(txt)


if __name__ == '__main__':
    main()
