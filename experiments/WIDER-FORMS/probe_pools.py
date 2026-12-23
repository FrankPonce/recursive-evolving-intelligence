"""Which simple row bodies today's fixed pools contain (MAP.md). Bodies are made up from general programming practice. WIDER-FORMS."""
import sys,time,collections,contextlib
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[2]))
from rei import backend, engine
backend.apply('native3')
from rei import solver
from exnihilo import cosmos,search,typed,folds,numeric,strict,pulsar
from exnihilo.genesis import _ctx
rei=solver.Rei(mode='single-shot')
print('cap',pulsar.POOL)
with solver.language(), solver.ab_ctx():
    print('bidir HIGHER',{k:v[:4] for k,v in sorted(cosmos.HIGHER.items())})
    pl=search.make_pools_count(pulsar.POOL['cap']); print({k:(len(v),collections.Counter(l for _,l in v)) for k,v in pl.items()})
with solver.language():
  with contextlib.ExitStack() as st:
    st.enter_context(folds.installed()); st.enter_context(numeric.installed()); st.enter_context(_ctx(rei.g.state['substrate'])); st.enter_context(typed.installed()); st.enter_context(strict.installed('strict-v1'))
    print('decompose HIGHER',{k:v[:4] for k,v in sorted(cosmos.HIGHER.items())}); print(len(cosmos.OPS), sorted(cosmos.OPS))
    t=time.time(); pools={**search.make_pools_count(pulsar.POOL['cap']),**typed.row_pools()}; print('t',time.time()-t,{k:(len(v),dict(collections.Counter(l for _,l in v))) for k,v in pools.items()})
    W=[[1,5,2],[5,5,9],[7,3,3],[2,8,4],[9,1,1],[0,4,4],[3,3,3],[6,2,8],[4,7,7],[8,8,1]]; I=[[0,5],[1,2],[2,9],[3,3],[4,1],[5,8],[6,6],[7,0],[8,2],[9,4]]
    fam={'I number':(I,{'i':lambda i,x:i,'x+i':lambda i,x:x+i,'x-i':lambda i,x:x-i,'i-x':lambda i,x:i-x,'x*i':lambda i,x:x*i,'x*(i+1)':lambda i,x:x*(i+1),'x+2i':lambda i,x:x+2*i,'x+i%2':lambda i,x:x+i%2,'x if i even else 0':lambda i,x:x if i%2==0 else 0,'max(x,i)':lambda i,x:max(x,i)}),
     'I bool':(I,{'i even':lambda i,x:i%2==0,'i>2':lambda i,x:i>2,'i%3==0':lambda i,x:i%3==0,'x>i':lambda i,x:x>i,'x==i':lambda i,x:x==i,'(x+i) even':lambda i,x:(x+i)%2==0,'i even and x>4':lambda i,x:i%2==0 and x>4}),
     'W number':(W,{'x-l':lambda l,x,r:x-l,'r-l':lambda l,x,r:r-l,'l+r':lambda l,x,r:l+r,'l+x+r':lambda l,x,r:l+x+r,'max':lambda l,x,r:max(l,x,r),'max(l,x)':lambda l,x,r:max(l,x),'l*x':lambda l,x,r:l*x,'2x-l-r':lambda l,x,r:2*x-l-r,'|x-l|':lambda l,x,r:abs(x-l),'median':lambda l,x,r:sorted((l,x,r))[1]}),
     'W bool':(W,{'x>l':lambda l,x,r:x>l,'x>r':lambda l,x,r:x>r,'x>=l':lambda l,x,r:x>=l,'x!=l':lambda l,x,r:x!=l,'x==r':lambda l,x,r:x==r,'x>l and x>r':lambda l,x,r:x>l and x>r,'x-l>2':lambda l,x,r:x-l>2,'(x-l) even':lambda l,x,r:(x-l)%2==0,'l+r>x':lambda l,x,r:l+r>x})}
    for name,(rows,fs) in fam.items():
        kind='bool' if 'bool' in name else 'number'; tab={}
        for q,l in pools[('list',kind)]:
            try: o=cosmos.dump([cosmos.execute(q,r,{}) for r in rows])
            except Exception: continue
            tab.setdefault(o,(l,cosmos.dump(q)))
        for n,f in fs.items(): print(name,'|',n,'|',tab.get(cosmos.dump([f(*r) for r in rows]),'ABSENT'))
