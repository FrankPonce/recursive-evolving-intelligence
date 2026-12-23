"""Where macfac-v1 and conceptgraph-v1 spend metered work, per phase and per candidate (single-shot default, native3).

    python -I experiments/PEER-METER/probe.py sm | N   SECONDS      sm: every 4th SM-0 dev task; N: 5 synthetic hard tasks with N cases
"""
import sys, json, random, glob, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from rei import solver, work as W, native_factorial as NF, meta1
from rei.solver import Rei, language
from exnihilo import reasoning, macfac, concept_graph as KG, semantic_memory as SM
part, secs = sys.argv[1], float(sys.argv[2])
rec=[]; cur=[None]
def meter_wrap(obj, name, tag):
    f=getattr(obj,name)
    def g(*a,**k):
        m=W.active()
        if m is None or cur[0] is None: return f(*a,**k)
        c0=dict(m.c); u0=m.units()
        try: return f(*a,**k)
        finally:
            d=cur[0]['parts'].setdefault(tag,collections.Counter()); d['s']+=(m.units()-u0)/W.SCALE; d['calls']+=1
            for x in ('generated','executed','visits_logical','executions'): d[x]+=m.c[x]-c0[x]
    setattr(obj,name,g)
for n in dir(NF):
    c=getattr(NF,n)
    if isinstance(c,type) and 'slice' in vars(c): meter_wrap(c,'slice','slice')
meter_wrap(macfac,'encode','encode'); meter_wrap(macfac,'activate','activate'); meter_wrap(SM,'_plain','plain (incl. its slice)')
meter_wrap(KG.Graph, 'add_base_ops', 'graph: operators'); meter_wrap(KG.Graph, 'add_memories', 'graph: memories')
from rei import native_kgsearch as NK
nc0=NK._native_chains
def nc(chains,cases):
    run=nc0(chains,cases)
    if run is None: return None
    class B: pass
    b=B(); b.run=run; meter_wrap(b,'run','chain checks')
    def go(used,limit):
        r=b.run(used,limit); cur[0]['parts']['chain checks']['checks']+=r[1]; return r
    return go
NK._native_chains=nc
run0=reasoning.run
def run(peer,g,task,seconds,measure_memory=False):
    m=W.active()
    if m is None: return run0(peer,g,task,seconds,measure_memory)
    cur[0]=r={'peer':peer,'cap':seconds,'parts':{}}; rec.append(r); u0=m.units(); a=None
    try: a=run0(peer,g,task,seconds,measure_memory); return a
    finally:
        r['spent']=(m.units()-u0)/W.SCALE; r['done']=a is not None; r['found']=bool(a and a['fits_visible']); r['generated']=(a and a['info'] or {}).get('generated'); r['via']=(a and a['info'] or {}).get('via'); cur[0]=None
reasoning.run=run
if part=='sm':
    ts=[t for f in sorted(glob.glob(str(ROOT)+'/experiments/SM-0/dev/SM0-*-io.json')) for t in json.load(open(f))['tasks']][::4]
else:
    rnd=random.Random(5); n=int(part)
    fs=[lambda x:[(v*v+3*i)%7 for i,v in enumerate(x)], lambda x:[sum(x[:i+1])%5 for i in range(len(x))], lambda x:[(sum(x)*7+3*i)%97 for i in range(3)],
        lambda x:sorted(x,key=lambda v:(v%3,-v)), lambda x:[max(x[max(0,i-2):i+1])-min(x) for i in range(len(x))]]
    ts=[]
    for f in fs:
        xs=[[rnd.randint(0,20) for _ in range(rnd.randint(2,9))] for _ in range(n)]
        ts.append({'cases':[{'input':x,'output':f(x)} for x in xs]})
solver.warm_process(0.3); rei=Rei(mode='single-shot')
with language():
    for t in ts:
        m=W.Meter()
        with W.work_mode(m), rei.exam(): rei.solve(t,secs)
agg={}
for r in rec:
    a=agg.setdefault(r['peer'],{'n':0,'cap':0,'spent':0,'gen_cap':0,'found':0,'cut':0,'parts':{}}); a['n']+=1;a['cap']+=r['cap'];a['spent']+=r['spent'];a['found']+=r['found'];a['cut']+=not r['done'];a['gen_cap']+=int(r['cap']*12000)
    for k,v in r['parts'].items(): a['parts'].setdefault(k,collections.Counter()).update(v)
print('==',part,'tasks',len(ts),'secs',secs)
for p,a in agg.items():
    print(p,{k:round(v,2) for k,v in a.items() if k!='parts'},'ratio',round(a['spent']/max(a['cap'],1e-9),2))
    for k,v in a['parts'].items():
        print('    ',k,{x:round(y,3) for x,y in v.items()},'us/generated',round(1e6*v['s']/max(1,v['generated']),1),'visits/executed',round(v['visits_logical']/max(1,v['executed']),1),'exec share',round(v['executed']/max(1,v['generated']),2))
