"""NC2 default confirmation summary (CONFIRM.md, frozen rule).

    python -I confirm_summary.py RESULTS_DIR     (work_{dev592,dev83,sm55}/ and wall_dev83/ from bench_mode)
"""
import glob, json, sys
from pathlib import Path

NEW, OLD = 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2-preNC2'
RUN2 = ('S0-B-C-06', 'S0-B-L2-02', 'c174')        # run 2's NC2 tasks (RESULT2.md); dev83 id matched by suffix


def rows(d):
    out = []
    for f in glob.glob(str(Path(d) / 'rows-*.jsonl')):
        out += [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]
    return [r for r in out if 'arm' in r]


def tally(rs, arm):
    R = {r['id']: r for r in rs if r['arm'] == arm}
    return R, sum(bool(r.get('hidden_kernel')) for r in R.values()), sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in R.values())


def main():
    root = Path(sys.argv[1]); rep = {'work': {}, 'losses': [], 'gains': [], 'nc2 answers': []}
    wf = {NEW: 0, OLD: 0}; c1 = True
    for s in ('dev592', 'dev83', 'sm55'):
        rs = rows(root / f'work_{s}')
        if not rs:
            rep['work'][s] = 'missing'; c1 = False; continue
        Rn, hn, wn = tally(rs, NEW); Ro, ho, wo = tally(rs, OLD)
        wf[NEW] += wn; wf[OLD] += wo; c1 = c1 and hn >= ho
        rep['work'][s] = {'new': [hn, wn], 'current': [ho, wo], 'tasks': [len(Rn), len(Ro)]}
        for i, r in Rn.items():
            if r.get('via') == 'neuro_c2':
                rep['nc2 answers'].append({'set': s, 'task': i, 'hidden_valid': bool(r.get('hidden_kernel')), 'nc2': r.get('nc2')})
            a, b = bool(r.get('hidden_kernel')), bool(Ro.get(i, {}).get('hidden_kernel'))
            if a != b:
                (rep['gains'] if a else rep['losses']).append({'set': s, 'task': i, 'new_via': r.get('via'), 'current_via': Ro.get(i, {}).get('via')})
    rep['run 2 tasks recur'] = {t: any(str(x['task']).endswith(t) and x['hidden_valid'] for x in rep['nc2 answers']) for t in RUN2}
    wr = rows(root / 'wall_dev83')
    if wr:
        _, hwn, wwn = tally(wr, NEW); _, hwo, wwo = tally(wr, OLD)
        rep['wall_dev83'] = {'new': [hwn, wwn], 'current': [hwo, wwo]}; c3 = hwn >= hwo
    else:
        rep['wall_dev83'] = 'missing'; c3 = False
    c2 = wf[NEW] <= wf[OLD]
    rep['wrong fits (work, total)'] = wf
    rep['rule'] = {'hidden-valid not lower on any work set': c1, 'total wrong fits not higher': c2, 'wall dev83 not lower': c3}
    rep['verdict'] = 'KEEP NC2 IN THE DEFAULT' if (c1 and c2 and c3) else 'REMOVE NC2 FROM THE DEFAULT (DEFAULT_NC2 = ())'
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
