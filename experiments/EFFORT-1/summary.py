"""EFFORT-1 test summary (TEST-PLAN.md, frozen rule): BANKT (bonus only to flagged tasks) vs today's default.

    python -I summary_default.py RESULTS_DIR     (work_{dev592,dev83,sm55}/ and wall_dev83_r{1,2,3}/, both arms in each)
"""
import glob, json, sys
from pathlib import Path

NEW, OLD = 'NEW+ALL+M2r+W2+BANKT', 'NEW+ALL+M2r+W2'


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
    B = [r['meta1_bank'] for r in R.values() if r.get('meta1_bank')]
    return {'tasks': len(R), 'hidden_valid': sum(bool(r.get('hidden_kernel')) for r in R.values()),
            'wrong': sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in R.values()),
            'units': sum(r.get('units') or 0 for r in R.values()), 'wall_s': round(sum(r.get('wall_s') or 0 for r in R.values()), 3),
            'mh2 skipped': sum((r.get('mh') or {}).get('note') == 'policy skip' for r in R.values()),
            'bank: deposited': round(sum(b.get('deposited', 0) for b in B), 3), 'bank: bonus paid': round(sum(b.get('bonus', 0) for b in B), 3),
            'bank: solves with a bonus': sum(b.get('bonus', 0) > 0 for b in B), 'bank: withdrawn': round(sum(b.get('withdrawn', 0) for b in B), 3),
            'flagged': sum(bool(b.get('flagged')) for b in B), 'unflagged': sum(b.get('flagged') is False for b in B)}


def median(v):
    return sorted(v)[len(v) // 2] if len(v) == 3 else None


def main():
    root = Path(sys.argv[1]); rep = {'work': {}, 'diffs': []}
    ok = True; tot = {'new': [0, 0, 0], 'current': [0, 0, 0]}
    for s in ('dev592', 'dev83', 'sm55'):
        N, O = rows(root / f'work_{s}', NEW), rows(root / f'work_{s}', OLD)
        if not N or not O:
            rep['work'][s] = 'missing'; ok = False; continue
        sn, so = stats(N), stats(O)
        rep['work'][s] = {'BANKT': sn, 'default': so}
        ok = ok and sn['hidden_valid'] >= so['hidden_valid']
        for k, i in (('hidden_valid', 0), ('wrong', 1), ('units', 2)):
            tot['new'][i] += sn[k]; tot['current'][i] += so[k]
        for i in O:
            a, b = bool(N.get(i, {}).get('hidden_kernel')), bool(O[i].get('hidden_kernel'))
            wa = N.get(i, {}).get('fit') is True and N.get(i, {}).get('hidden_kernel') is False
            wb = O[i].get('fit') is True and O[i].get('hidden_kernel') is False
            if a != b or wa != wb:
                rep['diffs'].append({'set': s, 'task': i, 'new': [N.get(i, {}).get('via'), a, wa], 'current': [O[i].get('via'), b, wb],
                                     'new mh': (N.get(i, {}).get('mh') or {}).get('note'), 'bank': N.get(i, {}).get('meta1_bank')})
    rep['total (work): hidden-valid, wrong, units'] = tot
    wall = {}
    for name, arm in (('new', NEW), ('current', OLD)):
        runs = [stats(rows(root / f'wall_dev83_r{k}', arm)) for k in (1, 2, 3) if rows(root / f'wall_dev83_r{k}', arm)]
        wall[name] = {'runs (hidden-valid, wrong, total wall s)': [[r['hidden_valid'], r['wrong'], r['wall_s']] for r in runs],
                      'median total wall s': median([r['wall_s'] for r in runs]), 'median hidden-valid': median([r['hidden_valid'] for r in runs])}
    rep['wall_dev83 (3 runs, arms rotated)'] = wall
    n, c = wall['new'], wall['current']
    rep['rule'] = {
        '1 hidden-valid not lower on any set': ok,
        '2 hidden-valid higher in total': ok and tot['new'][0] > tot['current'][0],
        '3 total wrong fits not higher': ok and tot['new'][1] <= tot['current'][1],
        '4 total work units not higher': ok and tot['new'][2] <= tot['current'][2],
        '5 median total wall not higher': None not in (n['median total wall s'], c['median total wall s']) and n['median total wall s'] <= c['median total wall s'],
        '6 median wall hidden-valid not lower': None not in (n['median hidden-valid'], c['median hidden-valid']) and n['median hidden-valid'] >= c['median hidden-valid']}
    failed = [k for k, v in rep['rule'].items() if not v]
    rep['verdict'] = 'BANKT ENTERS THE DEFAULT' if not failed else 'BANKT STAYS OPT-IN; failed: ' + '; '.join(failed)
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
