"""NC2 per-task seed confirmation summary (SEED.md, frozen rule).

    python -I seed_summary.py RESULTS_DIR     (work_{dev592,dev83,sm55}/ two arms; layout2_{dev592,dev83,sm55}/ new arm)
"""
import glob, json, sys
from pathlib import Path

NEW, OLD = 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2-oldNC2seed'


def rows(d):
    out = []
    for f in glob.glob(str(Path(d) / 'rows-*.jsonl')):
        out += [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]
    return [r for r in out if 'arm' in r]


def tally(rs, arm):
    R = {r['id']: r for r in rs if r['arm'] == arm}
    return (R, sum(bool(r.get('hidden_kernel')) for r in R.values()),
            sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in R.values()))


def nc2_outcome(r):
    return (r.get('via') == 'neuro_c2', r.get('program') if r.get('via') == 'neuro_c2' else None, (r.get('nc2') or {}).get('found'))


def main():
    root = Path(sys.argv[1]); rep = {'work': {}, 'nc2 answers': [], 'diffs': [], 'order independence': {}}
    wf = {NEW: 0, OLD: 0}; c1 = True
    for s in ('dev592', 'dev83', 'sm55'):
        rs = rows(root / f'work_{s}')
        if not rs:
            rep['work'][s] = 'missing'; c1 = False; continue
        Rn, hn, wn = tally(rs, NEW); Ro, ho, wo = tally(rs, OLD)
        wf[NEW] += wn; wf[OLD] += wo; c1 = c1 and hn >= ho
        rep['work'][s] = {'per-task seed': [hn, wn], 'old seed': [ho, wo], 'tasks': [len(Rn), len(Ro)]}
        for i in Rn:
            for arm, R in ((NEW, Rn), (OLD, Ro)):
                if R.get(i, {}).get('via') == 'neuro_c2':
                    rep['nc2 answers'].append({'set': s, 'task': i, 'arm': arm, 'hidden_valid': bool(R[i].get('hidden_kernel'))})
            if bool(Rn[i].get('hidden_kernel')) != bool(Ro.get(i, {}).get('hidden_kernel')):
                rep['diffs'].append({'set': s, 'task': i, 'per-task seed': [Rn[i].get('via'), Rn[i].get('hidden_kernel')],
                                     'old seed': [Ro.get(i, {}).get('via'), Ro.get(i, {}).get('hidden_kernel')]})
        l2 = rows(root / f'layout2_{s}')
        if l2:
            R2 = {r['id']: r for r in l2 if r['arm'] == NEW}
            ran = [i for i in Rn if Rn[i].get('nc2') or (R2.get(i) or {}).get('nc2')]
            dif = [{'task': i, 'layout1': nc2_outcome(Rn[i]), 'layout2': nc2_outcome(R2.get(i, {})),
                    'workers': [Rn[i].get('worker'), (R2.get(i) or {}).get('worker')]}
                   for i in ran if nc2_outcome(Rn[i]) != nc2_outcome(R2.get(i, {}))]
            rep['order independence'][s] = {'tasks where NC2 ran': len(ran), 'identical NC2 outcome': len(ran) - len(dif), 'differences': dif}
    rep['wrong fits (work, total)'] = wf
    rep['rule'] = {'hidden-valid not lower on any work set': c1, 'total wrong fits not higher': wf[NEW] <= wf[OLD]}
    rep['verdict'] = 'MERGE THE PER-TASK SEED' if all(rep['rule'].values()) else 'KEEP THE OLD SEED'
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
