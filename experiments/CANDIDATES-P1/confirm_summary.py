"""MH2V default confirmation summary (CONFIRM.md, frozen rule).

    python -I confirm_summary.py RESULTS_DIR     (work_{dev592,dev83,sm55}/ and wall_dev83/ from bench_mode)
"""
import glob, json, sys
from pathlib import Path

NEW, OLD = 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2-preMH2V'


def rows(d):
    out = []
    for f in glob.glob(str(Path(d) / 'rows-*.jsonl')):
        out += [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]
    return [r for r in out if 'arm' in r]


def tally(rs, arm):
    R = {r['id']: r for r in rs if r['arm'] == arm}
    return R, sum(bool(r.get('hidden_kernel')) for r in R.values()), sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in R.values())


def main():
    root = Path(sys.argv[1]); rep = {'work': {}, 'losses': [], 'gains': []}
    wf = {NEW: 0, OLD: 0}; c1 = True
    for s in ('dev592', 'dev83', 'sm55'):
        rs = rows(root / f'work_{s}')
        if not rs:
            rep['work'][s] = 'missing'; c1 = False; continue
        Rn, hn, wn = tally(rs, NEW); Ro, ho, wo = tally(rs, OLD)
        wf[NEW] += wn; wf[OLD] += wo; c1 = c1 and hn >= ho
        mh = [r['mh'] for r in Rn.values() if r.get('mh')]
        rep['work'][s] = {'new': [hn, wn], 'current': [ho, wo], 'tasks': [len(Rn), len(Ro)],
                          'selection changes': sum(bool(m.get('replaced')) for m in mh),
                          'oracle any (new arm)': sum(bool((r.get('mh_oracle') or {}).get('any')) for r in Rn.values())}
        for i in Rn:
            a, b = bool(Rn[i].get('hidden_kernel')), bool(Ro.get(i, {}).get('hidden_kernel'))
            if a != b:
                (rep['gains'] if a else rep['losses']).append({'set': s, 'task': i, 'new_via': Rn[i].get('via'), 'current_via': Ro.get(i, {}).get('via')})
    wr = rows(root / 'wall_dev83')
    if wr:
        _, hwn, wwn = tally(wr, NEW); _, hwo, wwo = tally(wr, OLD)
        rep['wall_dev83'] = {'new': [hwn, wwn], 'current': [hwo, wwo]}; c3 = hwn >= hwo
    else:
        rep['wall_dev83'] = 'missing'; c3 = False
    c2 = wf[NEW] <= wf[OLD]
    rep['wrong fits (work, total)'] = wf
    rep['rule'] = {'hidden-valid not lower on any work set': c1, 'total wrong fits not higher': c2, 'wall dev83 not lower': c3}
    rep['verdict'] = 'KEEP MH2V IN THE DEFAULT' if (c1 and c2 and c3) else 'REMOVE MH2V FROM THE DEFAULT (DEFAULT_SELECTION = ())'
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
