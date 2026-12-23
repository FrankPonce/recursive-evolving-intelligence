"""HIDE-1, added after the run (2026-12-23): is the near-miss gain only the position of the missing piece (inner f or outer g)?
Refits from the saved rows with the true position as an extra feature (an oracle), and predicts position from search features.
    py -3.12 position_check.py ROWS.jsonl  (run from the repository root)"""
import json, sys
sys.path.insert(0, 'experiments/HIDE-1')
import hide1 as H
rows = [json.loads(x) for x in open(sys.argv[1], encoding='utf-8') if x.strip()]
tr, se, un, tt = H.split_items(rows)
for it in tr + un:
    it['x'] = dict(it['x'], **{'o:inner': int(it['cond'] == 'F')})
keys = sorted({k for it in tr for k in it['x']})
kt = [k for k in keys if k.startswith('t:')]; ki = [k for k in keys if k.startswith('i:')]; ks = [k for k in keys if k.startswith('s:')]
classes = sorted({it['label'] for it in tr})
D = [it for it in un if it['disc']]
def acc(cols, items=D, lab=lambda it: it['label'], cl=classes):
    f = H.fit_logreg(H._matrix(tr, cols), [lab(it) for it in tr], cl)
    return round(sum(p == lab(it) for p, it in zip(f(H._matrix(items, cols)), items)) / len(items), 4)
near = ['s:near_exact', 's:near_sim']
print('M3 + true position (oracle):', acc(kt + ki + ['o:inner']))
print('M4 + true position:', acc(kt + ki + ks + ['o:inner']))
pos = lambda it: 'inner' if it['cond'] == 'F' else 'outer'
print('position from near misses only:', acc(near, lab=pos, cl=['inner', 'outer']))
print('position from all search features:', acc(ks, lab=pos, cl=['inner', 'outer']))
import statistics
for c in ('F', 'G'):
    v = [it['x']['s:near_sim'] for it in D if it['cond'] == c]; e = [it['x']['s:near_exact'] for it in D if it['cond'] == c]
    print(c, 'near_sim median', round(statistics.median(v), 3), 'near_exact mean', round(statistics.mean(e), 3))
import collections
print('labels by position (disc unseen):', {c: dict(collections.Counter(it['label'] for it in D if it['cond'] == c)) for c in 'FG'})
