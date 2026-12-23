"""12 made-up rules, whole-list form against position-table form, today's single-shot default (MAP.md). WIDER-FORMS."""
import sys,time,random,json
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[2]))
from rei import backend, engine
backend.apply('native3')
from rei import solver, work as W, deduce, const1, compose1, neuro_c2, multihyp
from exnihilo import reasoning
R=random.Random(11)
def mk(): return [R.randrange(0,30) for _ in range(R.randrange(4,9))]
MAP={'x+i':lambda v:[x+i for i,x in enumerate(v)],'i-x':lambda v:[i-x for i,x in enumerate(v)],'x*(i+1)':lambda v:[x*(i+1) for i,x in enumerate(v)],
 'x-left(0)':lambda v:[x-(v[i-1] if i else 0) for i,x in enumerate(v)],'2x-l-r':lambda v:[2*x-v[max(i-1,0)]-v[min(i+1,len(v)-1)] for i,x in enumerate(v)],
 'x-min':lambda v:[x-min(v) for x in v],'mirror sum':lambda v:[x+v[-1-i] for i,x in enumerate(v)]}
KEEP={'i>2':lambda v:[i>2 for i in range(len(v))],'x>left':lambda v:[i>0 and x>v[i-1] for i,x in enumerate(v)],'x>i':lambda v:[x>i for i,x in enumerate(v)],
 'peak':lambda v:[x>=v[max(i-1,0)] and x>=v[min(i+1,len(v)-1)] for i,x in enumerate(v)],'above mean':lambda v:[x*len(v)>sum(v) for x in v]}
seen={}
def wrap(mod,name,label):
    f=getattr(mod,name)
    def g(*a,**k):
        t=W.active().units() if W.active() else 0
        try: return f(*a,**k)
        finally: seen[label]=seen.get(label,0)+((W.active().units() if W.active() else 0)-t)/1e11
    setattr(mod,name,g)
wrap(deduce,'deduce','deduce'); wrap(const1,'stage','const1') if hasattr(const1,'stage') else None
wrap(compose1,'stage','compose1') if hasattr(compose1,'stage') else None
wrap(neuro_c2,'stage','nc2'); wrap(solver.Rei,'_bidir','bidir')
for k in list(reasoning.PEERS): 
    f=reasoning.PEERS[k]; reasoning.PEERS[k]=(lambda f,k:(lambda *a,**q:_t(f,k,a,q)))(f,k)
def _t(f,k,a,q):
    t=W.active().units() if W.active() else 0
    try: return f(*a,**q)
    finally: seen[k]=seen.get(k,0)+((W.active().units() if W.active() else 0)-t)/1e11
solver.warm_process(1.0); rei=solver.Rei(mode='single-shot')
def run(name,form,cases,hid,sec=10.0,**kw):
    seen.clear(); m=W.Meter(); t=time.time()
    with solver.language(),W.work_mode(m),rei.exam(): r=rei.solve(dict(cases=cases,**kw),sec)
    p=r.get('program'); ok=False
    if p is not None:
        try:
            with solver.language(): ok=bool(r['ok'](hid))
        except Exception as e: ok=repr(e)
    print(f'{name:12s} {form:7s} rows={len(cases):3d} fit={p is not None!s:5} hidden={ok!s:5} via={r.get("via")} units={(m.solves[-1]["units"] or 0)/1e11:.1f} wall={time.time()-t:.1f}',{k:round(v,2) for k,v in seen.items() if v>.005},json.dumps(p)[:150],flush=True)
for name,f in {**MAP,**KEEP}.items():
    vis=[mk() for _ in range(6)]; hid=[mk() for _ in range(20)]; keep=name in KEEP
    out=(lambda v:[x for x,k in zip(v,f(v)) if k]) if keep else f
    run(name,'whole',[{'input':v,'output':out(v)} for v in vis],[{'input':v,'output':out(v)} for v in hid])
    T=lambda vs:[{'input':[i,v],'output':y} for v in vs for i,y in enumerate(f(v))]
    run(name,'table',T(vis),T(hid)); 
    if name in('x+i','x>left'): run(name,'typed',T(vis),T(hid),types={'scheme':'seqtypes-v0','in':'Pack[Int,Seq[Int]]','out':'Bool' if keep else 'Int'})
