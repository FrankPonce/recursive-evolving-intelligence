"""Exclusive-time labels: rei_native calls, procedure bodies, stages. PROCEDURE-WALL (DIAGNOSIS.md).

    python profile_solve.py TREE MODE OUT.json IDS.json DATA
MODE: default (single-shot) | BASE, taught, pre, widen (CURRICULUM-2, lifelong profile) | ssbase, relevant (CURRICULUM-2b's tree).
DATA: folder with dev/S*-io.json, cross1/strings_dev.jsonl and learned-TAUGHT.json. TREE needs its native build. One process."""
import sys,json,time,collections,contextlib,random
from pathlib import Path
ROOT=Path(sys.argv[1]); MODE=sys.argv[2]; OUT=sys.argv[3]; IDS=json.load(open(sys.argv[4])); D=Path(sys.argv[5])
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'native/rei_native/target/pyimport'))
import rei_native
pc=time.perf_counter
EX=collections.Counter(); N=collections.Counter(); ST=[]; cur=['py']; last=[pc()]
def push(l):
    t=pc(); EX[cur[0]]+=t-last[0]; ST.append(cur[0]); cur[0]=l; last[0]=t; N[l]+=1
def pop():
    t=pc(); EX[cur[0]]+=t-last[0]; cur[0]=ST.pop(); last[0]=t
def timed(label,f):
    def g(*a,**k):
        a=[getattr(x,'_real',x) if type(x) is Proxy else x for x in a]
        push(label)
        try: return f(*a,**k)
        finally:
            pop()
    return g
class Proxy:
    def __init__(s,real,label): s.__dict__['_real']=real; s.__dict__['_label']=label
    def __getattr__(s,n):
        v=getattr(s._real,n)
        if callable(v):
            v=timed(s._label,v); s.__dict__[n]=v
        return v
    def __setattr__(s,n,v): setattr(s._real,n,v)
for n in dir(rei_native):
    v=getattr(rei_native,n)
    if n.startswith('_') or n in('source_hash','unicode_version'): continue
    if isinstance(v,type):
        def mk(v=v,n=n):
            c=timed('native:'+n+'.new',v)
            return lambda *a,**k: Proxy(c(*a,**k),'native:'+n)
        setattr(rei_native,n,mk())
    elif callable(v): setattr(rei_native,n,timed('native:'+n,v))
from rei import engine,backend
backend.apply('native3')
from rei import solver,work as W
from exnihilo import cosmos
REC=[]; SEEN=collections.Counter(); BYPROC=collections.Counter(); BYPN=collections.Counter(); BYPV=collections.Counter(); WHERE=collections.Counter(); WHEREN=collections.Counter(); rnd=random.Random(1); STAGE=['plan']; TID=['']; T0R=[0]
taught=None; DEP=[0]; NEST=[0,0.0]
if MODE!='default':
    from rei import taught
    real_run=taught.run
    def run(p,x,h=None):
        n=NAME.get(id(p)); m=W.active(); DEP[0]+=1; top=DEP[0]==1; v0=m.c['visits_logical'] if m else 0; t=pc(); push('body')
        try: return real_run(p,x,h)
        finally:
            pop(); d=pc()-t; DEP[0]-=1
            if not top: NEST[0]+=1; NEST[1]+=d; 
            if top: BYPROC[n]+=d; BYPN[n]+=1; WHERE[STAGE[0]]+=d; WHEREN[STAGE[0]]+=1
            if m and top: BYPV[n]+=m.c['visits_logical']-v0
            if top: SEEN[(TID[0],n,json.dumps(x))]+=1
            if not top: pass
            elif len(REC)<4000: REC.append((n,x))
            elif rnd.random()<4000/BYPN.total(): REC[rnd.randrange(4000)]=(n,x)
    taught.run=run; NAME={}
    rc=taught.compose
    def compose(*a,**k):
        o=STAGE[0]; STAGE[0]='compose'; push('py:compose')
        try: return rc(*a,**k)
        finally: pop(); STAGE[0]=o
    taught.compose=compose
S=1e11; T={}
for f in (D/'dev').glob('S*-io.json'):
    for t in json.loads(f.read_text(encoding='utf-8'))['tasks']: T[f"{f.name[:-8]}:{t['id']}"]=t
for f in (D/'cross1/strings_dev.jsonl',):
    for l in f.read_text(encoding='utf-8').splitlines(): t=json.loads(l); T[t.get('id')]=t
solver.warm_process(1.0)
if MODE in('BASE','taught','pre','widen'): rei=solver.Rei()
else: rei=solver.Rei(mode='single-shot')
ctx=contextlib.nullcontext(); names={}
if MODE in('taught','pre','widen','relevant'):
    s=json.loads((D/'learned-TAUGHT.json').read_text()); names={n:i for i,n in s['names'].items()}
    taught.load_state(rei,s['procedures']); NAME.update({id(r['program']):names[n] for n,r in s['procedures'].items()})
    if MODE=='relevant':
        from rei import relevant; ctx=relevant.installed(); rs=relevant.stage
        def stage(*a):
            o=STAGE[0]; STAGE[0]='relevant'; push('py:relevant')
            try: return rs(*a)
            finally: pop(); STAGE[0]=o
        relevant.stage=stage
    else: ctx=taught.installed()
    real_off=taught.offered
    @contextlib.contextmanager
    def none(r,task):
        hide={n:cosmos.OPS.pop(n) for n in list(r.learned_procedures) if n in cosmos.OPS}
        try: yield
        finally: cosmos.OPS.update(hide)
    if MODE=='pre': taught.offered=none
    if MODE=='widen': taught.SHARE=taught.ARGCOMPOSE_SHARE=0.0
lang=solver.language() if MODE!='default' else contextlib.nullcontext()
EX.clear(); N.clear(); out=[]
with lang,ctx:
    for i in IDS:
        t=T[i]; m=W.Meter(); TID[0]=i; push('x'); pop(); e0=dict(EX); w=pc(); c0=time.process_time()
        with W.work_mode(m),rei.exam(): r=rei.solve({'cases':t['cases']},10.0)
        push('x'); pop(); w=pc()-w
        ok=r.get('program') is not None and bool(r['ok'](t['cases']))
        out.append({'id':i,'wall':w,'cpu':time.process_time()-c0,'u':(m.solves[-1]['units'] or 0)/S,'via':r.get('via'),'ok':ok,'c':dict(m.c),'ex':{k:v-e0.get(k,0) for k,v in EX.items()}})
        push('judge'); pop()
json.dump({'mode':MODE,'rows':out,'n':dict(N),'proc_s':dict(BYPROC),'proc_n':dict(BYPN),'proc_visits':dict(BYPV),'where_s':dict(WHERE),'where_n':dict(WHEREN),
 'distinct':len(SEEN),'calls':sum(SEEN.values()),'rec':REC},open(OUT,'w'))
W0=sum(r['wall'] for r in out); print(MODE,'wall',round(W0,2),'units',round(sum(r['u'] for r in out),1),'solved',sum(r['ok'] for r in out))
tot=collections.Counter()
for r in out:
    for k,v in r['ex'].items(): tot[k]+=v
for k,v in tot.most_common(14): print('  %-28s %7.2f s %5.1f%%  n=%d'%(k,v,100*v/W0,N[k]))
if BYPN: print('  bodies by stage',{k:(round(WHERE[k],2),WHEREN[k]) for k in WHERE},'nested',NEST,'distinct',len(SEEN),'of',sum(SEEN.values())); print('  by procedure',{k:(round(v,2),BYPN[k],BYPV[k]) for k,v in BYPROC.most_common()})
