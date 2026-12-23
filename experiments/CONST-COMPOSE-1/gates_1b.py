"""COMPOSE-1b gates, applied exactly as frozen (docs/research/compose-1b-prereg.md §5, frozen 2026-12-20 with Astra's
corrections, before any implementation result). Primary material: spent F (custodian); the development tasks are
secondary and reported only.

    python -I gates_1b.py FULL_DIR --det DET_DIR --mem MEM_DIR [--material F|DEV] [--out GATES.json]

Binding gates (pass requires all): I integrity; II mechanism; II partial lookup adds; II memory guard. P-1b vs P-SWP is
descriptive. Families = the session name's first two characters (F0..F7; S0..S3 on development material).
"""
import argparse, json, statistics as S, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze as A  # noqa: E402


def h(r):
    return bool(r['fit'] and r['hidden_ok'])


def H(R):
    return sum(h(r) for r in R.values())


def WF(R):
    return sum(bool(r['fit'] and not r['hidden_ok']) for r in R.values())


def fam(R, fams):
    out = dict.fromkeys(fams, 0)
    for (s, t), r in R.items():
        out[s[:2]] += h(r)
    return out


def med(xs):
    xs = [x for x in xs if x is not None]
    return S.median(xs) if xs else None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('full'); ap.add_argument('--det'); ap.add_argument('--mem')
    ap.add_argument('--material', default='F'); ap.add_argument('--out')
    a = ap.parse_args()
    rows, ends = A.load([a.full]); R = A.by_arm(rows)
    fams = sorted({s[:2] for arm in R.values() for (s, t) in arm})
    n_tasks = max(len(v) for v in R.values())
    out = {'material': a.material, 'status': 'development screening' + (' (primary)' if a.material == 'F' else ' (secondary, reported only)'),
           'accounting': sorted({e.get('accounting') for e in ends}), 'rates': sorted({e.get('rates') for e in ends}),
           'families': fams, 'tasks': n_tasks, 'H_WF': {k: (H(v), WF(v)) for k, v in sorted(R.items())},
           'H_by_family': {k: fam(v, fams) for k, v in sorted(R.items())}}
    # I. integrity
    idn = A.identity(R['B0'], R['OFF'])
    b0max = max(r['overshoot_units'] or 0 for r in R['B0'].values())
    bound = max(2 * b0max, b0max + 10 ** 9)
    over = {k: max(r['overshoot_units'] or 0 for r in v.values()) for k, v in R.items()}
    fp = sum(r['fp_before'] != r['fp_after'] for v in R.values() for r in v.values())
    comp = min(len(v) for v in R.values()) / n_tasks
    I = {'identity B0 vs OFF': {'value': (idn['common'], idn['differing']), 'ok': idn['differing'] == 0 and idn['common'] == n_tasks},
         'exam fingerprints unchanged': {'value': fp, 'ok': fp == 0},
         'overshoot within bound': {'value': {'bound': bound, 'max': max(over.values()), 'arm': max(over, key=over.get)}, 'ok': max(over.values()) <= bound},
         'completion >= 85% in every arm': {'value': round(comp, 4), 'ok': comp >= 0.85}}
    if a.det:
        rd, _ = A.load([a.det]); D = A.by_arm(rd)
        rep = {arm: A.identity(R[arm], D[arm]) for arm in D}
        I['determinism replicate (P-1b, every 4th task)'] = {'value': {k: (v['common'], v['differing']) for k, v in rep.items()},
                                                            'ok': bool(rep) and all(v['differing'] == 0 and v['common'] > 0 for v in rep.values())}
    else:
        I['determinism replicate (P-1b, every 4th task)'] = {'value': None, 'ok': False}
    out['I integrity'] = I
    # II. mechanism
    P, B0, B1, SW = R['P-1b'], R['B0'], R['B1'], R['P-SW']
    hb0, hb1 = H(B0), H(B1); best = B1 if hb1 >= hb0 else B0
    fp_, fb = fam(P, fams), fam(best, fams); diff = {f: fp_[f] - fb[f] for f in fams}
    c0 = A.contrast(P, B0)
    mech = {'H - max(H_B0, H_B1) >= 3': (H(P) - max(hb0, hb1), H(P) - max(hb0, hb1) >= 3),
            'positive in >= 3 families (vs better baseline)': (diff, sum(v > 0 for v in diff.values()) >= 3),
            'no family negative by more than 1': (diff, all(v >= -1 for v in diff.values())),
            'WF delta vs B0 <= +2': (WF(P) - WF(B0), WF(P) - WF(B0) <= 2),
            'losses vs B0 <= max(1, 5% of H_B0)': ((c0['losses'], max(1, 0.05 * hb0)), c0['losses'] <= max(1, 0.05 * hb0))}
    out['II mechanism'] = {'pass': all(v[1] for v in mech.values()), 'better_baseline': 'B1' if best is B1 else 'B0',
                           'checks': {k: {'value': v[0], 'ok': v[1]} for k, v in mech.items()}}
    cs = A.contrast(P, SW)
    nr = cs['losses'] <= max(1, 0.05 * cs['H_b']) and cs['WF_delta'] <= 2
    out['II partial lookup adds (P-1b vs P-SW)'] = {'pass': nr and cs['net'] >= 2, 'net': cs['net'], 'no_regression': nr,
                                                    'contrast': cs}
    if a.mem:
        rm, _ = A.load([a.mem]); M = A.by_arm(rm)
        pk = lambda arm: [r['peak_bytes'] for r in M.get(arm, {}).values() if r.get('peak_bytes')]
        rs = lambda arm: [r.get('rss_peak_bytes') for r in M.get(arm, {}).values() if r.get('rss_peak_bytes')]
        m0, m1 = med(pk('B0')), med(pk('P-1b'))
        out['II memory guard (binding)'] = {'pass': m0 is not None and m1 is not None and m1 <= 2 * m0,
                                           'median_tracemalloc_peak': {'B0': m0, 'P-1b': m1, 'P-SW': med(pk('P-SW'))},
                                           'max_tracemalloc_peak': {k: max(pk(k), default=None) for k in ('B0', 'P-1b', 'P-SW')},
                                           'peak_rss_bytes (process high-water, recorded only)': {k: max(rs(k), default=None) for k in ('B0', 'P-1b', 'P-SW')}}
    else:
        out['II memory guard (binding)'] = {'pass': False, 'note': 'no --mem run'}
    # descriptive
    both = [k for k in set(P) & set(R['P-SWP']) if h(P[k]) and h(R['P-SWP'][k])]
    out['descriptive: P-1b vs P-SWP'] = {'H': (H(P), H(R['P-SWP'])), 'contrast': A.contrast(P, R['P-SWP']),
                                        'median_units_both_solved': (med([P[k]['units'] for k in both]), med([R['P-SWP'][k]['units'] for k in both]), len(both))}
    st = [r['compose_stage'] for r in P.values() if r.get('compose_stage')]
    how = defaultdict(int)
    for r in P.values():
        if r['via'] == 'compose1' and h(r):
            how[(r['compose_stage'] or {}).get('how')] += 1
    keys = ('p_A', 'p_forced', 'p_postings_read', 'p_rarest_total', 'p_survivors', 'p_comparisons', 'p_index_entries', 'p_self', 'p_worst_case')
    tot = {k: sum(s.get(k, 0) for s in st) for k in keys}
    out['descriptive: partial-lookup work (P-1b)'] = {'totals': tot, 'hidden-valid routes': dict(how),
                                                      'observed (postings read + comparisons) / worst case': ((tot['p_postings_read'] + tot['p_comparisons']) / tot['p_worst_case']) if tot['p_worst_case'] else None,
                                                      'median per run': {k: med([s.get(k) for s in st]) for k in keys}}
    out['descriptive: B1+P-1b vs B1'] = A.contrast(R['B1+P-1b'], B1) if 'B1+P-1b' in R else None
    binding = {'I integrity': all(v['ok'] for v in I.values()), 'II mechanism': out['II mechanism']['pass'],
               'II partial lookup adds': out['II partial lookup adds (P-1b vs P-SW)']['pass'],
               'II memory guard': out['II memory guard (binding)']['pass']}
    out['binding gates'] = binding
    out['verdict'] = ('inconclusive' if not binding['I integrity'] else 'pass' if all(binding.values()) else 'fail')
    if a.material != 'F':
        out['verdict'] += ' (secondary material: reported only, never gated)'
    s = json.dumps(out, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(s)
    print(s)


if __name__ == '__main__':
    main()
