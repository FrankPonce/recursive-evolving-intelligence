"""META-1 Stage C summary (PREREG.md, frozen rule): learned MH2 policy at the matched budget vs the fixed policy.

    python -I summary_c.py RESULTS_DIR
RESULTS_DIR: work_fixed_<set>/ (default, work 10 s), work_learned_<set>/ (META1, work B_L) for set in dev592 / dev83 /
sm55; wall_fixed_r{1,2,3}/ and wall_learned_r{1,2,3}/ (dev83, wall 10 s and B_L s, interleaved).
"""
import glob, json, sys
from pathlib import Path

FIXED, LEARNED = 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2+META1'
SETS = ('dev592', 'dev83', 'sm55')


def rows(d, arm):
    R = {}
    for f in glob.glob(str(Path(d) / 'rows-*.jsonl')):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                if r.get('arm') == arm:
                    R[r['id']] = r
    return R


def stats(R):
    return {'tasks': len(R), 'hidden_valid': sum(bool(r.get('hidden_kernel')) for r in R.values()),
            'wrong': sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in R.values()),
            'units': sum(r.get('units') or 0 for r in R.values()), 'wall_s': round(sum(r.get('wall_s') or 0 for r in R.values()), 3),
            'mh2 skipped by the policy': sum(((r.get('mh') or {}).get('note') == 'policy skip') for r in R.values()),
            'mh2 ran': sum(bool(r.get('mh')) and (r.get('mh') or {}).get('note') != 'policy skip' for r in R.values())}


def median(v):
    return sorted(v)[len(v) // 2] if len(v) == 3 else None


def main():
    root = Path(sys.argv[1]); rep = {'work': {}, 'diffs': []}
    ok_sets = True; tot = {'fixed': {'hidden_valid': 0, 'wrong': 0, 'units': 0}, 'learned': {'hidden_valid': 0, 'wrong': 0, 'units': 0}}
    for s in SETS:
        F, L = rows(root / f'work_fixed_{s}', FIXED), rows(root / f'work_learned_{s}', LEARNED)
        if not F or not L:
            rep['work'][s] = 'missing'; ok_sets = False; continue
        sf, sl = stats(F), stats(L)
        rep['work'][s] = {'fixed (10 s)': sf, 'learned (B_L)': sl}
        ok_sets = ok_sets and sl['hidden_valid'] >= sf['hidden_valid']
        for k in ('hidden_valid', 'wrong', 'units'):
            tot['fixed'][k] += sf[k]; tot['learned'][k] += sl[k]
        for i in F:
            a, b = bool(F[i].get('hidden_kernel')), bool(L.get(i, {}).get('hidden_kernel'))
            if a != b:
                rep['diffs'].append({'set': s, 'task': i, 'fixed': [F[i].get('via'), a], 'learned': [L.get(i, {}).get('via'), b],
                                     'learned mh': (L.get(i, {}).get('mh') or {}).get('note')})
    rep['total (work)'] = tot
    wall = {}
    for name, arm in (('fixed', FIXED), ('learned', LEARNED)):
        runs = [stats(rows(root / f'wall_{name}_r{k}', arm)) for k in (1, 2, 3) if rows(root / f'wall_{name}_r{k}', arm)]
        wall[name] = {'runs (hidden-valid, wrong, total wall s)': [[r['hidden_valid'], r['wrong'], r['wall_s']] for r in runs],
                      'median total wall s': median([r['wall_s'] for r in runs]), 'median hidden-valid': median([r['hidden_valid'] for r in runs])}
    rep['wall_dev83 (3 interleaved runs each)'] = wall
    f, l = wall['fixed'], wall['learned']
    rep['rule'] = {
        '1 total work not above the fixed policy (matched work)': ok_sets and tot['learned']['units'] <= tot['fixed']['units'],
        '2 hidden-valid not lower on any set': ok_sets,
        '3 hidden-valid higher in total': tot['learned']['hidden_valid'] > tot['fixed']['hidden_valid'],
        '4 wrong fits not higher in total': tot['learned']['wrong'] <= tot['fixed']['wrong'],
        '5 median total wall not above the fixed policy (matched latency)': None not in (f['median total wall s'], l['median total wall s']) and l['median total wall s'] <= f['median total wall s'],
        '6 median wall hidden-valid not lower': None not in (f['median hidden-valid'], l['median hidden-valid']) and l['median hidden-valid'] >= f['median hidden-valid']}
    failed = [k for k, v in rep['rule'].items() if not v]
    rep['verdict'] = 'ADOPT THE LEARNED MH2 POLICY' if not failed else 'KEEP THE FIXED POLICY (opt-in META1); failed: ' + '; '.join(failed)
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
