"""ABSTRACT-1 one-run report: the readings and decision rule fixed in docs/research/abstract-1-proposal.md §5.

    python -I abstract1_report.py RESULTS_DIR      (RESULTS_DIR holds static-dev/, static-ext3/, traj/)
"""
import glob
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze as A  # noqa: E402


def static(d):
    if not Path(d).is_dir():
        return None
    rows, ends = A.load([d]); R = A.by_arm(rows)
    out = {'H_WF': {k: (sum(bool(r['fit'] and r['hidden_ok']) for r in v.values()), sum(bool(r['fit'] and not r['hidden_ok']) for r in v.values()))
                    for k, v in sorted(R.items())}}
    if 'B1+X1' in R and 'B1' in R:
        c = A.contrast(R['B1+X1'], R['B1'])
        out['B1+X1 vs B1'] = {k: c[k] for k in ('gains', 'losses', 'net', 'WF_delta', 'units_ratio_med_both_solved')}
    for arm in ('X1', 'B1+X1'):
        if arm in R:
            ab = [r for r in R[arm].values() if r['via'] == 'abstract1']
            out[f'{arm} abstract1 route (fit, hidden-valid)'] = (len(ab), sum(bool(r['hidden_ok']) for r in ab))
            st = [r['abstract_stage'] for r in R[arm].values() if r.get('abstract_stage')]
            out[f'{arm} tasks with a retrieved schema'] = sum(bool(s.get('retrieved')) for s in st)
    if 'OFF' in R:
        out['identity B0 vs OFF'] = A.identity(R['B0'], R['OFF'])['differing']
    return out


def traj(d):
    if not Path(d).is_dir():
        return None
    arms = defaultdict(list)
    for p in glob.glob(str(Path(d) / '*__*.jsonl')):
        arms[Path(p).stem.split('__')[0]] += [json.loads(l) for l in open(p, encoding='utf-8')]
    out = {}
    for arm, rs in sorted(arms.items()):
        ex = [r for r in rs if r.get('kind') == 'solve' and r['phase'] != 'learn']
        ses = [r for r in rs if r.get('kind') == 'session']
        ctrl = defaultdict(int)
        for r in ex:
            if r['level'] == 'control' and r['hidden_ok']:
                ctrl[r['si']] += 1
        ab = [r for r in rs if r.get('kind') == 'solve' and r.get('abstract1')]
        out[arm] = {'exams_hidden_valid': sum(bool(r['hidden_ok']) for r in ex),
                    'wrong_generalizations': sum(bool(r['fit']) and not r['hidden_ok'] for r in ex),
                    'controls_by_session': [ctrl[i] for i in range(8)],
                    'abstract1_solves (all / hidden-valid / exams hidden-valid)': (len(ab), sum(bool(r['hidden_ok']) for r in ab),
                                                                                  sum(bool(r['hidden_ok']) for r in ab if r['phase'] != 'learn')),
                    'schemas_by_session (mean over streams)': [round(sum(s.get('schemas', 0) for s in ses if s['si'] == i) / max(1, sum(1 for s in ses if s['si'] == i)), 1) for i in range(8)] if ses and 'schemas' in ses[0] else None,
                    'schema_uses_end': sum(s.get('schema_uses', 0) for s in ses if s['si'] == 7) if ses and 'schemas' in ses[0] else None}
    if 'B1' in out and 'B1+X1' in out:
        # per-stream controls / wrong generalizations against B1 (the stand-in for the new default)
        per = {}
        for p in glob.glob(str(Path(d) / 'B1__*.jsonl')):
            st = Path(p).stem.split('__')[1]
            q = Path(d) / f'B1+X1__{st}.jsonl'
            if not q.exists():
                continue
            a = [json.loads(l) for l in open(q, encoding='utf-8')]; b = [json.loads(l) for l in open(p, encoding='utf-8')]
            ea = [r for r in a if r.get('kind') == 'solve' and r['phase'] != 'learn']; eb = [r for r in b if r.get('kind') == 'solve' and r['phase'] != 'learn']
            per[st] = {'controls': sum(bool(r['hidden_ok']) for r in ea if r['level'] == 'control') - sum(bool(r['hidden_ok']) for r in eb if r['level'] == 'control'),
                       'wrong_gen': sum(bool(r['fit']) and not r['hidden_ok'] for r in ea) - sum(bool(r['fit']) and not r['hidden_ok'] for r in eb)}
        d_ex = out['B1+X1']['exams_hidden_valid'] - out['B1']['exams_hidden_valid']
        reuse = out['B1+X1']['abstract1_solves (all / hidden-valid / exams hidden-valid)'][1]
        ok_guard = all(v['controls'] >= -1 and v['wrong_gen'] <= 1 for v in per.values())
        decision = ('promising (preregister Stage B with transfer material)' if d_ex >= 3 and ok_guard and reuse >= 4 else
                    'negative (below B1; check controls by session for interference)' if d_ex < 0 else 'not promising (no trajectory gain)')
        out['B1+X1 vs B1'] = {'exam delta': d_ex, 'per stream': per, 'guards ok': ok_guard, 'hidden-valid schema reuse': reuse,
                              'decision (fixed rule, §5)': decision}
    return out


def main():
    d = Path(sys.argv[1])
    rep = {'static dev': static(d / 'static-dev'), 'static EXT-3': static(d / 'static-ext3'), 'trajectories': traj(d / 'traj')}
    print(json.dumps(rep, indent=1, default=str))


if __name__ == '__main__':
    main()
