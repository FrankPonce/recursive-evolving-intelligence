"""RELATIVE-1: how often is a relative core behind ONE structural step reached inside deduce's 2-second share? (REACH.md)
Made-up tasks only; about 10 seconds:  python experiments/RELATIVE-1/reach.py"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import tests.test_relative1 as T, random, collections, itertools, time
from rei import backend, deduce as D, solver, work as W
from exnihilo.cosmos import dump, substitute, IDENT, execute
backend.apply('native3')
r=random.Random(77)
STEP={'sort':sorted,'tail':lambda x:x[1:],'init':lambda x:x[:-1],'every2':lambda x:x[::2],'take5':lambda x:x[:5],'drop2':lambda x:x[2:]}
forms=[('f',i) for i in range(6)]+[('m',i) for i in range(5)]
pick=[(s,g,forms[(3*i+j*5)%11]) for i,s in enumerate(STEP) for j,g in enumerate(T.AGG)]
def early(task,lib,seconds):
    """prototype: once the input state has failed, one relative pass over all one-step states"""
    dl=D.time.perf_counter()+seconds; xs=[c['input'] for c in task['cases']]; o=[c['output'] for c in task['cases']]; ro=[y[::-1] for y in o]
    p=real(task,lib,seconds,max_chain=0)
    if p is not None: return p
    seen={dump(xs)}
    for op in D.STRUCT(lib):
        m2=D.run(op,xs)
        if m2 is None or not all(isinstance(v,list) for v in m2) or dump(m2) in seen: continue
        seen.add(dump(m2)); p=D._relative(task,[(substitute(op,IDENT),m2)],o,ro,dl)
        if p is not None: return p
real=D.deduce; c=collections.Counter(); extra=[]
t0=time.time()
for s,g,(k,i) in pick:
    f=(lambda x:T.keep(STEP[s](x),T.AGG[g](STEP[s](x)),i)) if k=='f' else (lambda x:[T.BODY[i](v,T.AGG[g](STEP[s](x))) for v in STEP[s](x)])
    xs=[[r.randint(1,60) for _ in range(r.randint(6,11))] for _ in range(8)]; hid=[[r.randint(1,60) for _ in range(r.randint(6,11))] for _ in range(32)]
    if len({dump(f(x)) for x in xs})<4: c['skipped, trivial']+=1; continue
    c['tasks']+=1
    for name,fn in (('switch off',real),('build, AMENDMENT-1',real),('prototype, answers at once',early)):
        with T.switch(name!='switch off'),T.single_shot_core():
            D.RELATIVE_STATS.update(tries=0,units=0,answers=0); m=W.Meter()
            with solver.language(),solver.ab_ctx():
                with W.work_mode(m): p=fn(T.task(f,xs),[],2.0)
                ok=p is not None and all(execute(p,x,{})==f(x) for x in hid)
        c[name,'right' if ok else 'wrong' if p else 'none']+=1
        if name[0]=='b': extra.append(D.RELATIVE_STATS['units']/1e11)
    if time.time()-t0>100: print('stopped early'); break
print(dict(c),'| relative work per task in the build, reference s: median',round(sorted(extra)[len(extra)//2],3),'largest',round(max(extra),3), round(time.time()-t0))
