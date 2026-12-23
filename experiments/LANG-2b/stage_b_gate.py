"""LANG-2b Stage B gate (docs/research/lang-2b-prereg.md section 5.2), from cascade trajectory outputs (arms FIXED = B0,
B1, B2X2 / B2X4 = B2 diagnostic, I1). Exams = cold starts + eval L3 + controls, hidden-valid.

    py -3.12 -I stage_b_gate.py OUT_DIR[,OUT_DIR2] --arm I1 [--dev-streams N] [--out GATE.json]
    py -3.12 -I stage_b_gate.py --check
"""
import collections
import glob
import json
import sys
from pathlib import Path


def rows_of(dirs, arm):
    out = collections.defaultdict(list)          # stream -> rows
    for d in dirs:
        for p in glob.glob(str(Path(d) / f'{arm}__*.jsonl')):
            out[Path(p).stem.split('__', 1)[1]] = [json.loads(l) for l in open(p, encoding='utf-8')]
    return out


def exams(rs):
    return [r for r in rs if r.get('kind') == 'solve' and r['phase'] != 'learn']


def per(rs, key):
    c = collections.Counter()
    for r in exams(rs):
        c[r[key]] += bool(r['hidden_ok'])
    return c


def controls(rs):
    return sum(bool(r['hidden_ok']) for r in exams(rs) if r['level'] == 'control')


def wrong(rs):
    return sum(bool(r['fit']) and not r['hidden_ok'] for r in exams(rs))


def gate(arms, n_dev_streams, dev_names=None):
    A, B0, B1 = arms['ARM'], arms['B0'], arms['B1']
    streams = sorted(set(A) & set(B0) & set(B1))
    tot = {k: sum(sum(bool(r['hidden_ok']) for r in exams(v[s])) for s in streams) for k, v in arms.items() if v}
    base = max(tot['B0'], tot['B1'])
    fam = collections.Counter(); fam_b = collections.Counter()
    for s in streams:
        fam.update(per(A[s], 'family'))
        b0, b1 = per(B0[s], 'family'), per(B1[s], 'family')
        for f in set(b0) | set(b1):
            fam_b[f] += 0
        fb = b0 if sum(b0.values()) >= sum(b1.values()) else b1
        fam_b.update(fb)
    diffs = {f: fam[f] - fam_b[f] for f in set(fam) | set(fam_b)}
    ctrl = {s: controls(A[s]) - controls(B0[s]) for s in streams}
    wr = {s: wrong(A[s]) - wrong(B0[s]) for s in streams}
    reuse_solves = [r for s in streams for r in A[s] if r.get('kind') == 'solve' and r.get('hidden_ok') and (r.get('reuse_induced') or 0) > 0]
    reuse_fams = {r['family'] for r in reuse_solves}
    checks = {'1a exams arm - max(B0, B1) >= +3': tot['ARM'] - base >= 3,
              '1b positive in >= 3 families, none negative by more than 1': sum(d > 0 for d in diffs.values()) >= 3 and min(diffs.values(), default=0) >= -1,
              '2a controls not lower than B0 by more than 1 per stream': all(v >= -1 for v in ctrl.values()),
              '2b wrong generalizations not higher than B0 by more than 1 per stream': all(v <= 1 for v in wr.values()),
              '3 reuse of induced knowledge: >= 4 hidden-valid solves in >= 2 families': len(reuse_solves) >= 4 and len(reuse_fams) >= 2}
    construction_only = all(v for k, v in checks.items() if not k.startswith('3')) and not checks['3 reuse of induced knowledge: >= 4 hidden-valid solves in >= 2 families']
    verdict = ('inconclusive (fewer than 4 development streams)' if n_dev_streams < 4 else
               'pass (integrity checked separately, section 6)' if all(checks.values()) else
               'construction only (no acquisition claim; section 5.2 item 3)' if construction_only else 'fail')
    b2 = {k: tot[k] for k in ('B2X2', 'B2X4') if k in tot}
    return {'streams': streams, 'exam totals': tot, 'family differences (arm - better of B0/B1)': diffs,
            'controls diff per stream': ctrl, 'wrong-generalization diff per stream': wr,
            'induced solves (hidden-valid)': sum(bool(r.get('induced')) and bool(r.get('hidden_ok')) for s in streams for r in A[s] if r.get('kind') == 'solve'),
            'hidden-valid solves reusing induced knowledge': len(reuse_solves), 'families with such reuse': sorted(reuse_fams),
            'checks': checks, 'verdict': verdict,
            'B2 diagnostic (never a comparison baseline, prereg section 2)': {'exam totals': b2,
                                                                             'arm - B2X4': (tot['ARM'] - b2['B2X4']) if 'B2X4' in b2 else None}}


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'MBX-A0-S0-diagnostics'))
    import run as D
    dirs = sys.argv[1].split(',')
    arm = D.opt('--arm', 'I1')
    arms = {'ARM': rows_of(dirs, arm), 'B0': rows_of(dirs, 'FIXED'), 'B1': rows_of(dirs, 'B1'),
            'B2X2': rows_of(dirs, 'B2X2'), 'B2X4': rows_of(dirs, 'B2X4')}
    n_dev = int(D.opt('--dev-streams', '0'))
    g = gate(arms, n_dev)
    out = {'arm': arm, 'development streams completed (declared)': n_dev, **g}
    if D.opt('--out'):
        Path(D.opt('--out')).write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def check():
    def solve(fam, lvl, ok, phase='eval', induced=False, reuse=0, fit=None):
        return {'kind': 'solve', 'family': fam, 'level': lvl, 'phase': phase, 'hidden_ok': ok,
                'fit': ok if fit is None else fit, 'induced': induced, 'reuse_induced': reuse}
    base = [solve(f, 3, False) for f in ('S0', 'S1', 'S2', 'S3')] + [solve('S0', 'control', True)]
    arm = [solve(f, 3, True, reuse=1 if f in ('S0', 'S1') else 0) for f in ('S0', 'S1', 'S2', 'S3')] + [solve('S0', 'control', True)]
    arms = {'ARM': {'s': arm}, 'B0': {'s': base}, 'B1': {'s': base}, 'B2X2': {}, 'B2X4': {}}
    g = gate(arms, 4)
    assert g['checks']['1a exams arm - max(B0, B1) >= +3'] and g['checks']['1b positive in >= 3 families, none negative by more than 1']
    assert not g['checks']['3 reuse of induced knowledge: >= 4 hidden-valid solves in >= 2 families']
    assert g['verdict'].startswith('construction only'), g['verdict']
    assert gate(arms, 2)['verdict'].startswith('inconclusive')
    print('stage_b_gate check PASSED')


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check()
    else:
        main()
