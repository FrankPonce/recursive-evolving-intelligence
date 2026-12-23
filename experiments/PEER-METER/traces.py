"""Spent against allotted per strategy, when each find came, and which finds became answers: from the saved OBSERVATORY traces
(development tasks, work 10 s). Run from the repository root: python -I experiments/PEER-METER/traces.py"""
import json,gzip,glob,collections,sys
S=1e11
for st in ('trace_dev592','trace_dev83'):
    base=f'experiments/OBSERVATORY/results/run1/{st}/'
    ev=collections.defaultdict(list)
    for f in glob.glob(base+'trace-w*.jsonl*'):
        for l in (gzip.open if f.endswith('gz') else open)(f,'rt',encoding='utf-8'):
            if l.strip():
                e=json.loads(l); ev[(f,e['episode'])].append(e)
    if st=='trace_dev592':
        ex=[e for v in ev.values() for e in v if e['kind']=='STRATEGY_FINISHED' and 'macfac' in str(e.get('source'))][:1]; print(json.dumps(ex)[:900])
    P=collections.defaultdict(list)
    for k,es in ev.items():
        starts={e['event']:e for e in es if e['kind']=='STRATEGY_STARTED'}
        for e in es:
            if e['kind']!='STRATEGY_FINISHED': continue
            s=starts.get((e.get('deps') or [None])[0])
            if s is None: continue
            o=e.get('outputs') or {}; cap=(s.get('inputs') or {}).get('seconds') or (s.get('outputs') or {}).get('seconds')
            P[e.get('source') or e.get('mechanism')].append((k,((e.get('work_units') or 0)-(s.get('work_units') or 0))/S,cap,bool(o.get('found')),o.get('via') or (o.get('info') or {}).get('via'),(s.get('work_units') or 0)/S,o))
    print('=====',st,'episodes',len(ev))
    for p,rs in sorted(P.items(),key=lambda t:-sum(r[1] for r in t[1])):
        sp=sum(r[1] for r in rs); cap=sum(r[2] or 0 for r in rs); f=[r for r in rs if r[3]]
        print(f'{p:18} runs {len(rs):4} spent {sp:8.1f} allotted {cap:8.1f} ratio {sp/cap if cap else 0:5.2f} finds {len(f):3} finds after its share {sum(1 for r in f if r[2] and r[1]>r[2]):3} ref s per find {sp/max(1,len(f)):7.1f}')
        if p in('macfac-v1','conceptgraph-v1','decompose-v1'):
            print('     finds (spent/allotted):',sorted((round(r[1]/r[2],2),r[4]) for r in f if r[2])[:60])
print('\n######## final answers')
for st in ('trace_dev592','trace_dev83'):
    base=f'experiments/OBSERVATORY/results/run1/{st}/'
    tot=collections.Counter(); late=[]
    for f in sorted(glob.glob(base+'trace-w*.jsonl*')):
        w=f.replace('\\','/').split('trace-w')[-1].split('.')[0]
        rows=[json.loads(l) for l in open(base+f'rows-w{w}.jsonl',encoding='utf-8')]
        eps=collections.OrderedDict()
        for l in (gzip.open if f.endswith('gz') else open)(f,'rt',encoding='utf-8'):
            if l.strip(): e=json.loads(l); eps.setdefault(e['episode'],[]).append(e)
        assert len(eps)==len(rows),(len(eps),len(rows))
        for r,es in zip(rows,eps.values()):
            starts={e['event']:e for e in es if e['kind']=='STRATEGY_STARTED'}; over=0; n=0; found=False; first=True
            for e in es:
                if e['kind']!='STRATEGY_FINISHED' or e.get('source') not in('macfac-v1','conceptgraph-v1'): continue
                s=starts[(e['deps'])[0]]; cap=s['inputs'].get('seconds') or (s['outputs'] or {}).get('seconds'); sp=(e['work_units']-s['work_units'])/S; n+=1
                over+=max(0,sp-cap)
                if e['outputs'].get('found') and sp>cap: late.append((e['source'],round(cap,3),round(sp,2),r.get('via'),bool(r.get('hidden_kernel')),r.get('fit'),r['id'][:14] if st!='trace_dev83' else ''))
            if n:
                k='solved' if r.get('hidden_kernel') and r.get('fit') else 'wrong' if r.get('fit') else 'unsolved'
                tot[k]+=1; tot[k+' overrun s']+=over; tot[k+' unused s']+=max(0,10-r['units']/S); tot[k+' exhausted']+=bool(r['exhausted'])
        tot['all']+=len(rows)
    print(st,{k:round(v,1) for k,v in sorted(tot.items())}); 
    fin=[x for x in late if x[3] and x[0].split('-')[0] in x[3]]
    print('late finds',len(late),'that are the final answer',len(fin),'of them hidden-valid',sum(x[4] for x in fin))
    for x in late: print('  ',x[:6])

print('\n######## finds beyond 1.5 x the share, and the overrun by how the solve ended')
for st in ('trace_dev592','trace_dev83'):
    base=f'experiments/OBSERVATORY/results/run1/{st}/'; g=collections.defaultdict(list); ov=collections.Counter()
    for f in sorted(glob.glob(base+'trace-w*.jsonl*')):
        w=f.replace('\\','/').split('trace-w')[-1].split('.')[0]; rows=[json.loads(l) for l in open(base+f'rows-w{w}.jsonl',encoding='utf-8')]
        eps=collections.OrderedDict()
        for l in (gzip.open if f.endswith('gz') else open)(f,'rt',encoding='utf-8'):
            if l.strip(): e=json.loads(l); eps.setdefault(e['episode'],[]).append(e)
        for r,es in zip(rows,eps.values()):
            starts={e['event']:e for e in es if e['kind']=='STRATEGY_STARTED'}; o=0
            for e in es:
                if e['kind']!='STRATEGY_FINISHED' or e.get('source') not in('macfac-v1','conceptgraph-v1'): continue
                s=starts[e['deps'][0]]; cap=s['inputs'].get('seconds') or (s['outputs'] or {}).get('seconds'); sp=(e['work_units']-s['work_units'])/S; o+=max(0,sp-cap)
                if e['outputs'].get('found') and sp>cap*1.5: g[e['source']].append((round(cap,2),round(sp,2),'cap in cands',int(cap*12000),'generated',e['outputs'].get('generated'),r.get('via')))
            k='unsolved' if not r.get('fit') else 'solved'
            ov[(k,'exhausted' if r.get('exhausted') else 'not exhausted','episodes')]+=1; ov[(k,'exhausted' if r.get('exhausted') else 'not exhausted','overrun s')]+=o
    print(st,{' '.join(k):round(v,1) for k,v in sorted(ov.items())})
    for k,v in g.items():
        for x in v: print('  ',k,x)
