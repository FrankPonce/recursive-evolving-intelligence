"""Verdict of verda_pool_startup.sh (rule in its header):  python -I pool_verdict.py OUT ARM RUNS"""
import collections
import glob
import json
import statistics as st
import sys

out, arm, runs = sys.argv[1], sys.argv[2], int(sys.argv[3])


def load(name):
    by = [[json.loads(l) for l in open(f, encoding='utf-8') if l.strip()] for f in sorted(glob.glob(f'{out}/{name}/rows-w*.jsonl'))]
    rs = [r for w in by for r in w]
    if not rs: sys.exit(f'{name}: no rows')
    return {'hv': sum(bool(r.get('hidden_kernel')) for r in rs), 'wf': sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in rs),
            'wall': st.mean(r['wall_s'] for r in rs), 'max': max(r['wall_s'] for r in rs), 'first': [round(w[0]['wall_s'], 1) for w in by if w],
            'ex': dict(collections.Counter((r.get('portfolio') or {}).get('executor', 'serial') for r in rs))}


R = {x: [load(f'wall_{x}_{r}') for r in range(1, (1 if x == 'cold' else runs) + 1)] for x in ('serial', 'fork', 'spawn', 'cold')}
med = {x: (st.median(q['hv'] for q in v), st.median(q['wf'] for q in v)) for x, v in R.items()}
for x, v in R.items():
    print(f"{x:6s} hidden-valid {[q['hv'] for q in v]} (median {med[x][0]}), wrong fits {[q['wf'] for q in v]} (median {med[x][1]}), "
          f"mean wall {[round(q['wall'], 2) for q in v]} s, longest task {[round(q['max'], 1) for q in v]} s, first task per worker {[q['first'] for q in v]}, runners {v[0]['ex']}")
ident = open(f'{out}/identity.txt', encoding='utf-8').read().strip()
top = max(q['max'] for x in ('serial', 'fork') for q in R[x])
a = 'ROWS IDENTICAL' in ident
b = abs(med['spawn'][0] - med['fork'][0]) <= 1 and med['spawn'][1] <= med['fork'][1] + 1
c = all(q['max'] <= top + 1 for x in ('spawn', 'cold') for q in R[x])
warm = all(set(q['ex']) == {'spawn'} for q in R['spawn'])
print(f'(a) work-budget rows: {ident}: {a}\n(b) spawn within 1 of fork: {b}\n(c) no spawn or cold task over {top + 1:.1f} s: {c}\nwarm arm ran every task on the pool: {warm}')
print('PARITY:', 'YES' if a and b and c and warm else 'NO')
print('PAYS (against serial):', 'YES' if med['spawn'][0] > med['serial'][0] and med['spawn'][1] <= med['serial'][1] else 'NO',
      f"(hidden-valid {med['serial'][0]} -> {med['spawn'][0]}, wrong fits {med['serial'][1]} -> {med['spawn'][1]}, "
      f"mean wall {st.mean(q['wall'] for q in R['serial']):.1f} -> {st.mean(q['wall'] for q in R['spawn']):.1f} s per task)")
