"""Stage A gates of CONST-1 and COMPOSE-1, applied exactly as frozen (docs/research/const-1-proposal.md §6,
compose-1-proposal.md §6; frozen 2026-12-20, before any screen result). Reads screen rows; prints and writes the verdicts.

    python -I gates.py FULL_DIR --det DET_DIR --mem MEM_DIR --out GATES.json

Definitions (§6): H = hidden-valid solves; WF = visible-fit, hidden-wrong; net = gains - losses per task against the
comparator; stream = S0..S3 (A and B pooled). "No regression" = losses <= max(1, 5 % of the comparator's H) and
WF delta <= +2. For "H - max(H(B0), H(B1))" the per-stream test compares the arm with the baseline of larger total H
(B1 if tied totals favour neither: the stricter one per stream is reported too).
"""
import argparse, json, statistics as S, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze as A  # noqa: E402

STREAMS = ('S0', 'S1', 'S2', 'S3')


def h(r):
    return bool(r['fit'] and r['hidden_ok'])


def H(R):
    return sum(h(r) for r in R.values())


def WF(R):
    return sum(bool(r['fit'] and not r['hidden_ok']) for r in R.values())


def by_stream(R):
    out = dict.fromkeys(STREAMS, 0)
    for (s, t), r in R.items():
        out[s[:2]] += h(r)
    return out


def no_regr(arm, comp):
    c = A.contrast(arm, comp)
    ok = c['losses'] <= max(1, 0.05 * c['H_b']) and c['WF_delta'] <= 2
    return ok, c


def units_to_solve_const10(arm, comp):
    """Median units-to-solve ratio (arm / comparator) on tasks both solve hidden-valid where the ARM's program contains
    a constant >= 10 (compact view: digit-built constants count by value)."""
    ks = [k for k in set(arm) & set(comp) if h(arm[k]) and h(comp[k]) and arm[k].get('sizes')
          and any(abs(c) >= 10 for c in arm[k]['sizes']['constants'])]
    if not ks:
        return None, 0
    a = S.median(arm[k]['units'] for k in ks); b = S.median(comp[k]['units'] for k in ks)
    return (a / b if b else None), len(ks)


def combined(arm, B0, B1):
    hb0, hb1 = H(B0), H(B1)
    best = B1 if hb1 >= hb0 else B0
    sa, sb, s0, s1 = by_stream(arm), by_stream(best), by_stream(B0), by_stream(B1)
    diff = {s: sa[s] - sb[s] for s in STREAMS}
    strict = {s: sa[s] - max(s0[s], s1[s]) for s in STREAMS}
    c0 = A.contrast(arm, B0)
    checks = {
        'H - max(H_B0, H_B1) >= 3': (H(arm) - max(hb0, hb1), H(arm) - max(hb0, hb1) >= 3),
        'positive in >= 2 of 4 streams (vs best baseline)': (diff, sum(v > 0 for v in diff.values()) >= 2),
        'no stream negative by more than 1 (vs best baseline)': (diff, all(v >= -1 for v in diff.values())),
        'WF delta vs B0 <= +2': (WF(arm) - WF(B0), WF(arm) - WF(B0) <= 2),
        'losses vs B0 <= max(1, 5% of H_B0)': ((c0['losses'], max(1, 0.05 * hb0)), c0['losses'] <= max(1, 0.05 * hb0)),
    }
    return {'pass': all(v[1] for v in checks.values()), 'checks': {k: {'value': v[0], 'ok': v[1]} for k, v in checks.items()},
            'best_baseline': 'B1' if best is B1 else 'B0', 'per_stream_vs_stricter_of_B0_B1': strict}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('full'); ap.add_argument('--det'); ap.add_argument('--mem'); ap.add_argument('--out')
    a = ap.parse_args()
    rows, ends = A.load([a.full]); R = A.by_arm(rows)
    acct = sorted({e.get('accounting') for e in ends}); rates = sorted({e.get('rates') for e in ends})
    out = {'accounting': acct, 'rates': rates, 'tasks_per_arm': {k: len(v) for k, v in R.items()},
           'H_WF': {k: (H(v), WF(v)) for k, v in sorted(R.items())}, 'H_by_stream': {k: by_stream(v) for k, v in sorted(R.items())}}
    # ---- I. integrity (both proposals) ----
    idn = A.identity(R['B0'], R['OFF'])
    b0max = max(r['overshoot_units'] or 0 for r in R['B0'].values())
    bound = max(2 * b0max, b0max + 10 ** 9)
    over = {k: max(r['overshoot_units'] or 0 for r in v.values()) for k, v in R.items()}
    fp = {k: sum(r['fp_before'] != r['fp_after'] for r in v.values()) for k, v in R.items()}
    integ = {'identity B0 vs OFF': {'value': (idn['common'], idn['differing']), 'ok': idn['differing'] == 0 and idn['common'] == 592},
             'exam fingerprints unchanged (all arms)': {'value': sum(fp.values()), 'ok': sum(fp.values()) == 0},
             'overshoot bound max(2 x B0 max, B0 max + 1e9)': {'value': {'bound': bound, 'arm_max': max(over.values()),
                                                                          'worst_arm': max(over, key=over.get)},
                                                               'ok': max(over.values()) <= bound},
             'completion >= 500 of 592 in every arm': {'value': min(len(v) for v in R.values()), 'ok': min(len(v) for v in R.values()) >= 500}}
    if a.det:
        rd, _ = A.load([a.det]); D = A.by_arm(rd)
        rep = {arm: A.identity(R[arm], D[arm]) for arm in D}
        integ['determinism replicate'] = {'value': {k: (v['common'], v['differing']) for k, v in rep.items()},
                                          'ok': all(v['differing'] == 0 and v['common'] > 0 for v in rep.values())}
    out['integrity'] = integ; out['integrity_pass'] = all(v['ok'] for v in integ.values())
    # ---- CONST-1 II ----
    K = {}
    ok, c = no_regr(R['K-S'], R['B0'])
    K['S (K-S vs B0), reported only'] = {'contrast': c}
    ok1, c1 = no_regr(R['K-SA'], R['K-S']); ok2, c2 = no_regr(R['K-A'], R['B0'])
    u1, n1 = units_to_solve_const10(R['K-SA'], R['K-S']); u2, n2 = units_to_solve_const10(R['K-A'], R['B0'])
    benefit = (c1['net'] >= 2 or c2['net'] >= 2 or (u1 is not None and u1 <= 0.9) or (u2 is not None and u2 <= 0.9))
    K['A'] = {'pass': ok1 and ok2 and benefit, 'no_regression': {'K-SA vs K-S': ok1, 'K-A vs B0': ok2},
              'net': {'K-SA vs K-S': c1['net'], 'K-A vs B0': c2['net']},
              'units_ratio_const>=10': {'K-SA vs K-S': (u1, n1), 'K-A vs B0': (u2, n2)},
              'contrasts': {'K-SA vs K-S': c1, 'K-A vs B0': c2}}
    okb, cb = no_regr(R['K-SB'], R['K-S'])
    K['B'] = {'pass': okb and cb['net'] >= 2, 'no_regression': okb, 'net': cb['net'], 'contrast': cb}
    okc, cc = no_regr(R['K-SC'], R['K-S'])
    st = lambda arm: [r['const_stage'] for r in R[arm].values() if r.get('const_stage')]
    med = lambda xs: S.median(xs) if xs else None
    K['C'] = {'pass': okc and cc['net'] >= 2, 'no_regression': okc, 'net': cc['net'], 'contrast': cc,
              'reported_hypotheses_median': {'K-S': med([s['hypotheses'] for s in st('K-S')]), 'K-SC': med([s['hypotheses'] for s in st('K-SC')])},
              'reported_stage_exhausted': {'K-S': sum(bool(s['exhausted']) for s in st('K-S')), 'K-SC': sum(bool(s['exhausted']) for s in st('K-SC'))}}
    K['combined (K-SABC)'] = combined(R['K-SABC'], R['B0'], R['B1'])
    K['reported: B1+K-SABC vs B1'] = A.contrast(R['B1+K-SABC'], R['B1'])
    out['CONST-1'] = K
    # ---- COMPOSE-1 II ----
    P = {'mechanism (P-S)': combined(R['P-S'], R['B0'], R['B1'])}
    both = [k for k in set(R['P-S']) & set(R['P-noidx']) if h(R['P-S'][k]) and h(R['P-noidx'][k])]
    ua = S.median(R['P-S'][k]['units'] for k in both); ub = S.median(R['P-noidx'][k]['units'] for k in both)
    P['indexing pays (P-S vs P-noidx)'] = {'pass': ua <= ub and H(R['P-S']) >= H(R['P-noidx']),
                                           'median_units_both_solved': (ua, ub, len(both)), 'H': (H(R['P-S']), H(R['P-noidx'])),
                                           'contrast': A.contrast(R['P-S'], R['P-noidx']),
                                           'visited_median': (med([r['compose_stage']['visited'] for r in R['P-S'].values() if r.get('compose_stage')]),
                                                              med([r['compose_stage']['visited'] for r in R['P-noidx'].values() if r.get('compose_stage')]))}
    okw, cw = no_regr(R['P-wit'], R['P-S'])
    P['witnesses (P-wit vs P-S)'] = {'pass': okw and cw['net'] >= 1, 'net': cw['net'], 'no_regression': okw, 'contrast': cw}
    P['pairing (P-pair vs P-S), reported only'] = A.contrast(R['P-pair'], R['P-S'])
    if a.mem:
        rm, _ = A.load([a.mem]); M = A.by_arm(rm)
        pk = lambda arm: [r['peak_bytes'] for r in M[arm].values() if r.get('peak_bytes')]
        m0, m1 = S.median(pk('B0')), S.median(pk('P-S'))
        P['memory guard (P-S median peak <= 2 x B0)'] = {'pass': m1 <= 2 * m0, 'median_peak_bytes': {'B0': m0, 'P-S': m1, 'B1': S.median(pk('B1'))},
                                                         'max_peak_bytes': {k: max(pk(k)) for k in ('B0', 'B1', 'P-S')}}
    for x in ('P-concat', 'P-zipn', 'P-typed'):
        P[f'reported: {x} vs B0'] = A.contrast(R[x], R['B0'])
    P['reported: B1+P-S vs B1'] = A.contrast(R['B1+P-S'], R['B1'])
    out['COMPOSE-1'] = P
    s = json.dumps(out, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(s)
    print(s)


if __name__ == '__main__':
    main()
