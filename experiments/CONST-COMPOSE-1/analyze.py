"""Analysis of the CONST-1 / COMPOSE-1 static screen (gates: docs/research/const-1-proposal.md §6,
compose-1-proposal.md §6). Reads rows-*.jsonl from one or more screen output directories.

    python -I analyze.py DIR [DIR ...] [--identity A,B] [--replicate DIR2] [--json OUT.json]
--replicate: every arm present in DIR2 is compared row by row (identity fields) with the same arm in DIR (determinism).
"""
import argparse, json, statistics as S, sys
from collections import defaultdict
from pathlib import Path

ID_FIELDS = ('via', 'fit', 'hidden_ok', 'prog', 'allowance_units', 'units', 'overshoot_units', 'accepted', 'exhausted',
             'exhausted_at', 'logical', 'fp_before', 'fp_after')
STREAM = lambda s: s[:2]


def load(dirs):
    rows, ends = {}, []
    for d in dirs:
        for p in sorted(Path(d).glob('rows-*.jsonl')):
            for line in open(p, encoding='utf-8'):
                r = json.loads(line)
                if 'arm' in r:
                    rows[(r['arm'], r['session'], r['task'])] = r
                else:
                    ends.append(r)
    return rows, ends


def by_arm(rows):
    out = defaultdict(dict)
    for (arm, s, t), r in rows.items():
        out[arm][(s, t)] = r
    return out


def identity(A, B):
    common = sorted(set(A) & set(B)); diff = []
    for k in common:
        d = [f for f in ID_FIELDS if A[k].get(f) != B[k].get(f)]
        if d:
            diff.append((k, d))
    return {'common': len(common), 'only_a': len(set(A) - set(B)), 'only_b': len(set(B) - set(A)), 'differing': len(diff),
            'examples': diff[:10]}


def med(xs):
    xs = [x for x in xs if x is not None]
    return S.median(xs) if xs else None


def summary(R):
    rs = list(R.values())
    sol = [r for r in rs if r['fit'] and r['hidden_ok']]
    out = {'n': len(rs), 'fit': sum(r['fit'] for r in rs), 'H': len(sol), 'WF': sum(r['fit'] and not r['hidden_ok'] for r in rs),
           'units_med_solved': med([r['units'] for r in sol]), 'units_total': sum(r['units'] or 0 for r in rs),
           'exhausted': sum(bool(r['exhausted']) for r in rs), 'overshoot_max': max((r['overshoot_units'] or 0) for r in rs) if rs else 0,
           'fp_changed': sum(r['fp_before'] != r['fp_after'] for r in rs),
           'via': dict(sorted(defaultdict(int, {}).items()))}
    via = defaultdict(lambda: [0, 0])
    for r in rs:
        if r['fit']:
            via[r['via']][0] += 1; via[r['via']][1] += r['hidden_ok']
    out['via'] = {k: {'fit': v[0], 'hidden_valid': v[1]} for k, v in sorted(via.items())}
    st = defaultdict(lambda: [0, 0])
    for (s, t), r in R.items():
        st[STREAM(s)][0] += 1; st[STREAM(s)][1] += bool(r['fit'] and r['hidden_ok'])
    out['by_stream'] = {k: v[1] for k, v in sorted(st.items())}
    peaks = [r.get('peak_bytes') for r in rs if r.get('peak_bytes')]
    if peaks:
        out['peak_bytes_med'] = med(peaks); out['peak_bytes_max'] = max(peaks)
    return out


def contrast(A, B):
    """A against B on common tasks: gains, losses, net, WF delta, per-stream net."""
    common = set(A) & set(B)
    h = lambda r: bool(r['fit'] and r['hidden_ok'])
    gains = [k for k in common if h(A[k]) and not h(B[k])]; losses = [k for k in common if h(B[k]) and not h(A[k])]
    ps = defaultdict(int)
    for k in gains: ps[STREAM(k[0])] += 1
    for k in losses: ps[STREAM(k[0])] -= 1
    wf = lambda R: sum(R[k]['fit'] and not R[k]['hidden_ok'] for k in common)
    both = [k for k in common if h(A[k]) and h(B[k])]
    ratio = med([A[k]['units'] / B[k]['units'] for k in both if B[k]['units']])
    return {'common': len(common), 'gains': len(gains), 'losses': len(losses), 'net': len(gains) - len(losses),
            'H_a': sum(h(A[k]) for k in common), 'H_b': sum(h(B[k]) for k in common), 'WF_delta': wf(A) - wf(B),
            'net_by_stream': dict(sorted(ps.items())), 'units_ratio_med_both_solved': ratio,
            'gain_tasks': sorted(gains)[:40], 'loss_tasks': sorted(losses)[:40]}


def no_regression(c):
    return c['losses'] <= max(1, 0.05 * c['H_b']) and c['WF_delta'] <= 2


def const_measures(R):
    progs = [r for r in R.values() if r['fit'] and r.get('sizes')]
    withc = [r for r in progs if r['sizes']['constants']]
    big = [r for r in withc if any(abs(c) >= 10 for c in r['sizes']['constants'])]
    st = [r['const_stage'] for r in R.values() if r.get('const_stage')]
    return {'programs': len(progs), 'with_constants': len(withc), 'with_constant_ge10': len(big),
            'nodes_med': med([r['sizes']['nodes'] for r in withc]), 'compact_med': med([r['sizes']['compact_nodes'] for r in withc]),
            'expanded_med': med([r['sizes']['expanded_nodes'] for r in withc]),
            'expanded_over_caps': sum(not r['sizes']['expanded_within_caps'] for r in withc),
            'stage_runs': len(st), 'stage_found': sum(bool(s.get('found')) for s in st),
            'hyp_med': med([s.get('hypotheses') for s in st]), 'verified_med': med([s.get('verified') for s in st]),
            'derivations_med': med([s.get('derivations') for s in st]), 'stage_exhausted': sum(bool(s.get('exhausted')) for s in st),
            'found_by_skeleton': dict(sorted(defaultdict(int, {}).items()))}


def compose_measures(R):
    st = [r['compose_stage'] for r in R.values() if r.get('compose_stage')]
    how = defaultdict(int)
    for s in st:
        if s.get('how'): how[s['how']] += 1
    return {'stage_runs': len(st), 'found': dict(how), 'lists_med': med([s.get('lists') for s in st]),
            'visited_med': med([s.get('visited') for s in st]), 'probes_med': med([s.get('probes') for s in st]),
            'hits_total': sum(s.get('hits', 0) for s in st), 'verified_total': sum(s.get('verified', 0) for s in st),
            'witness_goals_total': sum(s.get('witness_goals', 0) for s in st), 'witness_hits_total': sum(s.get('witness_hits', 0) for s in st),
            'pairs_total': sum(s.get('pairs', 0) for s in st), 'table_key_bytes_med': med([s.get('table_key_bytes') for s in st]),
            'table_med': med([s.get('table') for s in st])}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('dirs', nargs='+'); ap.add_argument('--identity'); ap.add_argument('--json')
    ap.add_argument('--replicate')
    a = ap.parse_args()
    rows, ends = load(a.dirs); A = by_arm(rows)
    rep = {'arms': {k: summary(v) for k, v in sorted(A.items())}, 'ends': ends}
    if a.identity:
        x, y = a.identity.split(',')
        rep['identity'] = identity(A[x], A[y])
    if a.replicate:
        rows2, _ = load([a.replicate]); A2 = by_arm(rows2)
        rep['replicate'] = {arm: identity(A[arm], A2[arm]) for arm in A2 if arm in A}
    rep['contrasts'] = {}
    pairs = [('K-A', 'B0'), ('K-S', 'B0'), ('K-SA', 'K-S'), ('K-SB', 'K-S'), ('K-SC', 'K-S'), ('K-SABC', 'B0'), ('K-SABC', 'B1'),
             ('P-S', 'B0'), ('P-S', 'B1'), ('P-noidx', 'P-S'), ('P-wit', 'P-S'), ('P-pair', 'P-S'), ('P-concat', 'B0'), ('P-zipn', 'B0'),
             ('B1', 'B0'), ('B1+K-SABC', 'B1'), ('B1+P-S', 'B1')]
    for x, y in pairs:
        if x in A and y in A:
            c = contrast(A[x], A[y]); c['no_regression'] = no_regression(c); rep['contrasts'][f'{x} vs {y}'] = c
    for arm in A:
        if arm.startswith('K') or arm.startswith('B'):
            rep['arms'][arm]['const'] = const_measures(A[arm])
        if 'P-' in arm:
            rep['arms'][arm]['compose'] = compose_measures(A[arm])
    out = json.dumps(rep, indent=1, default=str)
    if a.json:
        Path(a.json).write_text(out)
    print(out)


if __name__ == '__main__':
    main()
