import json,glob,sys,collections as C
def load(d):
    R={}; T=C.Counter()
    for f in sorted(glob.glob(d+'/*_S0-S3_*.jsonl')):
        o=f[-10:-6]; n=C.Counter()
        for l in open(f,encoding='utf-8'):
            r=json.loads(l); T[r['kind']]+=1
            if r['kind']!='solve': continue
            k=(o,r['phase'],r['task_id']); n[k]+=1; R[k+(n[k],)]=r
    return R,T
(a,ta),(b,tb)=load('one'),load('ll'); assert a.keys()==b.keys(); print(len(a),ta,tb,sum('error' in r for r in list(a.values())+list(b.values())))
ok=lambda r:bool(r['fit'] and r['hidden_ok']); bad=lambda r:bool(r['fit'] and not r['hidden_ok'])
def line(name,ks):
    ks=list(ks); A=sum(ok(a[k]) for k in ks),sum(bad(a[k]) for k in ks); B=sum(ok(b[k]) for k in ks),sum(bad(b[k]) for k in ks)
    print(name,'n',len(ks),'ONE',A,'LL',B,'won',sum(ok(a[k]) and not ok(b[k]) for k in ks),'lost',sum(ok(b[k]) and not ok(a[k]) for k in ks),'net',A[0]-B[0]-2*(A[1]-B[1]))
line('all',a)
for i,n in ((0,'order'),(1,'phase')):
    for v in sorted({k[i] for k in a}): line(n+' '+str(v),[k for k in a if k[i]==v])
for v in sorted({(k[1],a[k]['level']) for k in a},key=str): line(str(v),[k for k in a if (k[1],a[k]['level'])==v])
print('wall h',sum(r['wall_s'] for r in a.values())/3600,sum(r['wall_s'] for r in b.values())/3600)
