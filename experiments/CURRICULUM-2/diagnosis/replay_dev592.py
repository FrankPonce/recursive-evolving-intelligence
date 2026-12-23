"""Where the taught arm lost dev592 solves (CURRICULUM-2 full stage; dev592 only, never the test problems).

    python replay_dev592.py REPO MODE OUT.jsonl RUN_OUTPUT IO_DIR ['["task id", ...]']

MODE main: every lost task and every fifth task whose cost doubled, solved again as BASE and TAUGHT, with the pre-stages only
(procedures hidden from ordinary search), with ordinary search widened only (no pre-stages), and with the placebo procedures;
then the composition stage alone with the whole 10 s. MODE each: widening by one procedure at a time, for the tasks named.
RUN_OUTPUT holds learned-*.json and the dev592 rows; IO_DIR the eight S*-io.json files. Needs the native build. One process."""
import sys,json,time,collections,contextlib
from pathlib import Path
ROOT=Path(sys.argv[1]); sys.path.insert(0,str(ROOT)); O=Path(sys.argv[4]); DATA=Path(sys.argv[5]); S=1e11
from rei import engine,backend
backend.apply('native3')
from rei import solver,taught,argcompose,work as W
from exnihilo import cosmos
R=collections.defaultdict(dict)
for f in O.glob('dev592-w?.jsonl'):
    for l in f.read_text().splitlines(): r=json.loads(l); R[r['id']][r['arm']]=r
T={f"{f.name[:-8]}:{t['id']}":t for f in DATA.glob('S[0-3][AB]-io.json') for t in json.loads(f.read_text(encoding='utf-8'))['tasks']}
good=lambda r:r['fit'] and r['hidden']
lost=sorted(i for i,v in R.items() if good(v['BASE']) and not good(v['TAUGHT']))
dbl=sorted(i for i,v in R.items() if good(v['BASE']) and good(v['TAUGHT']) and v['TAUGHT']['units']>=2*v['BASE']['units'])
def rei_with(arm,only=None):
    r=solver.Rei(); s=json.loads((O/f'learned-{arm}.json').read_text()); p=s['procedures']
    if only is not None: p={n:x for n,x in p.items() if n in only}
    taught.load_state(r,p); return r,{n:i for i,n in s['names'].items()}
solver.warm_process(1.0)
real_off=taught.offered
@contextlib.contextmanager
def none(rei,task):
    hide={n:cosmos.OPS.pop(n) for n in list(rei.learned_procedures) if n in cosmos.OPS}
    try: yield
    finally: cosmos.OPS.update(hide)
def solve(rei,t,pre=True,widen=True,on=True,secs=10.0):
    taught.offered=real_off if widen else none
    taught.SHARE,taught.ARGCOMPOSE_SHARE=(0.2,0.05) if pre else (0.0,0.0)
    m=W.Meter()
    with taught.installed() if on else contextlib.nullcontext():
        with W.work_mode(m),rei.exam(): r=rei.solve({'cases':t['cases']},secs)
    p=r.get('program'); ok=p is not None and bool(r['ok'](t['cases'])) and bool(r['ok'](t.get('hidden',[])))
    return {'u':round((m.solves[-1]['units'] or 0)/S,2),'via':r.get('via'),'ok':ok}
out=open(sys.argv[3],'w')
base=solver.Rei(); tr,names=rei_with('TAUGHT'); pl,_=rei_with('PLACEBO')
SEQ=[n for n in sorted(tr.learned_procedures) if tr.learned_procedures[n]['types']['in']=='Seq[Int]']
single={n:rei_with('TAUGHT',{n})[0] for n in SEQ} if sys.argv[2]!='main' else {}
with solver.language():
    if sys.argv[2]=='main':
        for i in lost+dbl[::5]:
            t=T[i]; w=time.time(); row={'id':i,'lost':i in lost,'run':{a:[round(R[i][a]['units']/S,2),R[i][a]['via']] for a in('BASE','TAUGHT')}}
            row['base']=solve(base,t,on=False); row['taught']=solve(tr,t); row['pre']=solve(tr,t,widen=False); row['widen']=solve(tr,t,pre=False)
            row['placebo']=solve(pl,t); row['placebo_widen']=solve(pl,t,pre=False)
            # could any procedure, or composition of procedures, solve it: the composition stage alone with the whole budget
            with tr._named(),real_off(tr,{'cases':t['cases']}): 
                row['fits_type']=sorted(names[n] for n in tr.learned_procedures if n in cosmos.OPS)
            if i in lost:
                m=W.Meter()
                with W.work_mode(m),tr.exam(),tr._named():
                    with solver.ab_ctx(): p=taught.compose(tr,{'cases':t['cases']},10.0)
                    v=None
                    if p is not None:
                        with solver.ab_ctx():
                            try: v=all(cosmos.dump(cosmos.execute(p,c['input'],{}))==cosmos.dump(c['output']) for c in t.get('hidden',[]))
                            except Exception: v=False
                row['compose_alone']=[p is not None,v]
            row['wall']=round(time.time()-w,1); out.write(json.dumps(row)+'\n'); out.flush()
    else:
        for i in json.loads(sys.argv[6]):
            row={'id':i}
            for n in SEQ: row[names[n]]=solve(single[n],T[i],pre=False)
            out.write(json.dumps(row)+'\n'); out.flush()
