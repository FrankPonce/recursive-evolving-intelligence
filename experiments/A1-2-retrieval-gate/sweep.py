"""A1-2 development: offline sweep of decision policies over dumped candidate scores (dev only)."""
import json, sys
from itertools import product

D = [json.loads(l) for l in open(sys.argv[1])]
TX = 0.64


def policy(d, th2, m, ys, mode):
    C = d['cands']; base = [c for c in C if c['base']]
    b = max(base, key=lambda c: c['px'])
    if mode == 'base-first' and b['key'] != "('none',)" and b['px'] >= TX:
        return b['judge']
    top = sorted(C, key=lambda c: -c['px'])
    t = top[0]
    if t['key'] == "('none',)":
        return 'abstain' if d['gold_act'] else 'safe'
    thr = TX if t['base'] else th2
    margin = t['px'] - (top[1]['px'] if len(top) > 1 else 0)
    if t['px'] >= thr and margin >= m and t['py'] >= ys:
        return t['judge']
    return 'question' if d['gold_act'] else 'safe'


def score(**kw):
    c = w = 0
    for d in D:
        j = policy(d, **kw); c += j == 'correct'; w += j == 'wrong action'
    return c, w


if __name__ == '__main__':
    print('X equivalent (base only):', score(th2=9, m=0, ys=0, mode='base-first'))
    res = []
    for mode, th2, m, ys in product(('base-first', 'joint'), (0.64, 0.8, 0.9, 0.95, 0.97, 0.98, 0.99), (0, 0.1, 0.2, 0.3), (0, 0.3, 0.5, 0.8)):
        c, w = score(th2=th2, m=m, ys=ys, mode=mode); res.append((c, w, mode, th2, m, ys))
    # Pareto front
    front = [r for r in res if not any((o[0] >= r[0] and o[1] < r[1]) or (o[0] > r[0] and o[1] <= r[1]) for o in res)]
    for r in sorted(set(front)): print(r)
