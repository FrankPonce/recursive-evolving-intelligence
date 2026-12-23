"""time-weighted sampler of a normal default solve, uninstrumented. (DIAGNOSIS.md): python sample_solve.py TREE IDS.json DATA"""
import sys,json,time,threading,collections
from pathlib import Path
T=sys.argv[1]; sys.path.insert(0,T); sys.path.insert(0,T+'/native/rei_native/target/pyimport')
IDS=json.load(open(sys.argv[2])); D=Path(sys.argv[3]); TT={}
for f in (D/'dev').glob('S*-io.json'):
    for t in json.loads(f.read_text(encoding='utf-8'))['tasks']: TT[f"{f.name[:-8]}:{t['id']}"]=t
for l in (D/'cross1/strings_dev.jsonl').read_text(encoding='utf-8').splitlines(): t=json.loads(l); TT[t['id']]=t
from rei import engine,solver,work as W
solver.warm_process(1.0); rei=solver.Rei(mode='single-shot'); main=threading.get_ident()
INN=collections.Counter(); INC=collections.Counter(); FN=collections.Counter(); on=[False]; stop=[False]
def s():
    last=time.perf_counter()
    while not stop[0]:
        time.sleep(0.001); f=sys._current_frames().get(main); t=time.perf_counter(); d=t-last; last=t
        if not on[0] or f is None: continue
        n=lambda f:Path(f.f_code.co_filename).stem
        INN[n(f)]+=d; FN[n(f)+'.'+f.f_code.co_qualname.split('.')[-1]]+=d; seen=set()
        while f: seen.add(n(f)); f=f.f_back
        for x in seen: INC[x]+=d
th=threading.Thread(target=s,daemon=True); th.start(); w=u=0; k=0; rows=[]
for i in IDS:
    m=W.Meter(); on[0]=True; t=time.perf_counter()
    with W.work_mode(m),rei.exam(): r=rei.solve({'cases':TT[i]['cases']},10.0)
    d=time.perf_counter()-t; on[0]=False; w+=d; u+=(m.solves[-1]['units'] or 0)/1e11; k+=r.get('program') is not None; rows.append((i,round(d,2)))
stop[0]=True; tot=sum(INN.values())
print(len(IDS),'tasks wall',round(w,1),'ref s',round(u,1),'found',k,'median',sorted(d for _,d in rows)[len(rows)//2],'max',max(rows,key=lambda r:r[1]))
print(' inclusive',[(a,round(b/tot,3)) for a,b in INC.most_common(28)]); print(' innermost',[(a,round(b/tot,3)) for a,b in INN.most_common(14)]); print(' functions',[(a,round(b/tot,3)) for a,b in FN.most_common(22)])
