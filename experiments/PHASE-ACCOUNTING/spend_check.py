"""Descriptive check made after the verdict: work spent per arm, and which solves METER loses.
Run from the folder that holds life_BASE, life_METER and life_BOTH (raw rows, kept outside git)."""
import json,glob
from collections import Counter,defaultdict
D={}
for arm in ('BASE','METER','BOTH'):
    R=[]
    for f in sorted(glob.glob(f'life_{arm}/FIXED__*.jsonl')):
        for i,l in enumerate(open(f,encoding='utf-8')):
            r=json.loads(l)
            if r.get('effective_allowance_units'): r['_f']=f.split('__')[-1]; R.append(r)
    D[arm]=R
    x=[r['units']/r['effective_allowance_units'] for r in R]
    print(arm,len(R),'units',round(sum(r['units'] for r in R)/1e11),'allowed',round(sum(r['effective_allowance_units'] for r in R)/1e11),'max ratio',round(max(x),4),'n>1.001',sum(v>1.001 for v in x),'n>1.05',sum(v>1.05 for v in x),'found past allowance',sum(v>1 and r['fit'] is True for v,r in zip(x,R)),'wall',round(sum(r['wall_s'] for r in R)))
    print('  by phase valid',dict(Counter(r['phase'] for r in R if r.get('hidden_ok') is True)))
    s=[v for v,r in zip(x,R) if r.get('hidden_ok') is True]; print('  valid solves by share of allowance used',[sum(a<=v<b for v in s) for a,b in ((0,.1),(.1,.4),(.4,.6),(.6,.8),(.8,1.0001),(1.0001,9))])
k=lambda r:(r['_f'],r['session'],r['phase'],r['task_id'])
B={k(r):r for r in D['BASE']}; M={k(r):r for r in D['METER']}
print('keys unique',len(B)==len(D['BASE']),len(set(B)&set(M)))
lost=[B[q] for q in B if q in M and B[q].get('hidden_ok') is True and M[q].get('hidden_ok') is not True]
gain=[M[q] for q in B if q in M and M[q].get('hidden_ok') is True and B[q].get('hidden_ok') is not True]
print('lost',len(lost),Counter(r['via'] for r in lost).most_common(6),'distinct tasks',len({r['task_id'] for r in lost}),'gained',len(gain))
print('lost: share of allowance used in BASE',[sum(a<=r['units']/r['effective_allowance_units']<b for r in lost) for a,b in ((0,.4),(.4,.6),(.6,.8),(.8,1.01))], 'by',Counter((r.get('libbound') or {}).get('outcome') for r in lost))
