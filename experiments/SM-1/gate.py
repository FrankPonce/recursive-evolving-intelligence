"""SM-1 Stage A gate (docs/research/sm-1-prereg.md section 6), frozen with the preregistration.

    py -3.12 -I gate.py SM_DIR REG_DIR REP_DIR [OUT_JSON]
      SM_DIR   screen.py output on SM dev (arms B0,B1,I1,M1,M2,B1+M2,B2X4,OFF)
      REG_DIR  screen.py output on the 592-task integer-list dev screen (arms B0,OFF,M1,M2)
      REP_DIR  determinism replicate: arm M2 on SM dev with a different dealing
"""
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNDETERMINED = {'SM0-D2-modk53-P', 'SM0-D2-modk53-O', 'SM0-D3-reset5-P', 'SM0-D3-reset5-O', 'SM0-D4-track6-O'}
KEY = ('task', 'fit', 'hidden_ok', 'program', 'units')


def rows(d):
    out, errs = {}, list(Path(d).glob('*.error'))
    for f in sorted(Path(d).glob('rows-w*.jsonl')):
        for line in f.read_text().splitlines():
            r = json.loads(line)
            if 'task' in r:
                out[(r['arm'], r['task'])] = r
    return out, len(errs)


def H(R, arm, ids):
    return sum(bool(R[(arm, i)]['hidden_ok']) for i in ids)


def WF(R, arm, ids):
    return sum(bool(R[(arm, i)]['fit']) and not R[(arm, i)]['hidden_ok'] for i in ids)


def same(a, b):
    return all(json.dumps(a.get(k), sort_keys=True) == json.dumps(b.get(k), sort_keys=True) for k in KEY)


def main():
    sm, e1 = rows(sys.argv[1]); reg, e2 = rows(sys.argv[2]); rep, e3 = rows(sys.argv[3])
    ids = sorted({t for _, t in sm})
    fmt = {t: sm[('B0', t)]['format'] for t in ids}
    learn = [t for t in ids if fmt[t] in ('T', 'C1')]
    pred = [t for t in ids if fmt[t] in ('P', 'O')]
    pred_id = [t for t in pred if t not in UNDETERMINED]
    out = {'counts': {}, 'gates': {}}
    for arm in ('B0', 'B1', 'I1', 'M1', 'M2', 'B1+M2', 'B2X4'):
        out['counts'][arm] = {'all': H(sm, arm, ids), 'learn': H(sm, arm, learn), 'predict': H(sm, arm, pred),
                              'predict_identified': H(sm, arm, pred_id), 'wrong_fits': WF(sm, arm, ids),
                              **{f: H(sm, arm, [t for t in ids if fmt[t] == f]) for f in ('T', 'P', 'O', 'C1', 'C2')}}
    base = lambda S: max(H(sm, 'B0', S), H(sm, 'B1', S))
    # G1
    m1_gain = H(sm, 'M1', learn) - base(learn)
    base_arm = 'B1' if H(sm, 'B1', ids) > H(sm, 'B0', ids) else 'B0'
    sm_only = sum(bool(sm[('M1', t)]['hidden_ok']) and bool(sm[('M1', t)].get('sm_induced'))
                  and not sm[(base_arm, t)]['hidden_ok'] for t in learn)
    g1 = {'M1_minus_base_learn': m1_gain, 'pass_margin': m1_gain >= 3,
          'gains_from_sm_hypotheses': sm_only, 'pass_sm_share': sm_only >= 2}
    g1['pass'] = g1['pass_margin'] and g1['pass_sm_share']
    # G2
    a = H(sm, 'M2', pred) - base(pred); b = H(sm, 'M2', pred) - H(sm, 'M1', pred)
    a_id = H(sm, 'M2', pred_id) - max(H(sm, 'B0', pred_id), H(sm, 'B1', pred_id))
    b_id = H(sm, 'M2', pred_id) - H(sm, 'M1', pred_id)
    g2 = {'M2_minus_base_predict': a, 'M2_minus_M1_predict': b, 'identified_M2_minus_base': a_id,
          'identified_M2_minus_M1': b_id}
    g2['pass'] = a >= 3 and b >= 2 and a_id >= 3 and b_id >= 2
    # G3
    g3 = {arm: {'wrong_fits': WF(sm, arm, ids), 'base_arm': base_arm, 'base_wrong_fits': WF(sm, base_arm, ids),
                'pass': WF(sm, arm, ids) <= WF(sm, base_arm, ids) + 1} for arm in ('M1', 'M2')}
    # G4
    rids = sorted({t for _, t in reg})
    off_ident = all(same(reg[('OFF', t)], reg[('B0', t)]) for t in rids)
    med = lambda arm: statistics.median(reg[(arm, t)]['units'] for t in rids)
    g4 = {'tasks': len(rids), 'OFF_identical_to_B0': off_ident, 'B0': {'hidden': H(reg, 'B0', rids), 'wrong_fits': WF(reg, 'B0', rids), 'median_units': med('B0')}}
    for arm in ('M1', 'M2'):
        g4[arm] = {'hidden': H(reg, arm, rids), 'wrong_fits': WF(reg, arm, rids), 'median_units': med(arm)}
        g4[arm]['pass'] = (off_ident and g4[arm]['hidden'] >= g4['B0']['hidden'] - 2
                           and g4[arm]['wrong_fits'] <= g4['B0']['wrong_fits'] + 2
                           and g4[arm]['median_units'] <= 1.05 * g4['B0']['median_units'])
    # G5
    allr = list(sm.values()) + list(reg.values())
    rep_diff = sum(not same(rep[('M2', t)], sm[('M2', t)]) for t in ids if ('M2', t) in rep)
    g5 = {'error_files': e1 + e2 + e3, 'errors': sum(str(r['via']).startswith('error') for r in allr),
          'state_changes': sum(not r['state_unchanged'] for r in allr),
          'over_allowance_accepts': sum(bool(r['fit']) and (r.get('overshoot_units') or 0) > 0 for r in allr),
          'OFF_vs_B0_SM_differences': sum(not same(sm[('OFF', t)], sm[('B0', t)]) for t in ids),
          'replicate_rows': sum(1 for t in ids if ('M2', t) in rep), 'replicate_differences': rep_diff}
    g5['pass'] = (all(v == 0 for k, v in g5.items() if k not in ('replicate_rows', 'pass')) and g5['replicate_rows'] == len(ids))
    out['gates'] = {'G1': g1, 'G2': g2, 'G3': g3, 'G4': g4, 'G5': g5}
    out['decision'] = {'M1_passes_stage_A': g1['pass'] and g3['M1']['pass'] and g4['M1']['pass'] and g5['pass'],
                       'M2_passes_stage_A': g2['pass'] and g3['M2']['pass'] and g4['M2']['pass'] and g5['pass']}
    out['descriptive'] = {'M1_1x_vs_B2X4_learn': [H(sm, 'M1', learn), H(sm, 'B2X4', learn)],
                          'M2_1x_vs_B2X4_predict': [H(sm, 'M2', pred), H(sm, 'B2X4', pred)],
                          'long_hidden_valid': {arm: sum(bool(sm[(arm, t)].get('long_ok')) for t in ids) for arm in ('B0', 'B1', 'M1', 'M2', 'B2X4')},
                          'solved_by_arm': {arm: sorted(t for t in ids if sm[(arm, t)]['hidden_ok']) for arm in ('B0', 'B1', 'I1', 'M1', 'M2', 'B1+M2', 'B2X4')}}
    txt = json.dumps(out, indent=1)
    if len(sys.argv) > 4:
        Path(sys.argv[4]).write_text(txt)
    print(txt)


if __name__ == '__main__':
    main()
