"""RELATIVE-1 step 0 (STEP0.md): made-up lists only. Existing operators against plain Python, in the Python kernel and native3.

    python experiments/RELATIVE-1/step0.py        about 1 minute, one process
"""
import sys, random, itertools, collections, json
from pathlib import Path
R=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(R),str(R/'native/rei_native/target/pyimport')]
from rei import engine, backend, solver, native_exec as nx, deduce as D
backend.apply('native3'); solver.warm_process(1.0); solver.Rei(mode='single-shot')
from rei.work import counting_execute
from exnihilo import cosmos
from exnihilo.cosmos import substitute, dump, size
ERR=D.ERR+(MemoryError,); X=['input']
ROW=['d_tail',['flatten',X]]; V=['d_head',ROW]; A=['d_last',ROW]; NO=['d_even',['d_k1',X]]
def neg(p): return ['equal',p,NO]
P={'gt':(['d_gt',V,A],lambda v,a:v>a),'lt':(['d_gt',A,V],lambda v,a:v<a),'eq':(['equal',V,A],lambda v,a:v==a),
   'ne':(neg(['equal',V,A]),lambda v,a:v!=a),'ge':(neg(['d_gt',A,V]),lambda v,a:v>=a),'le':(neg(['d_gt',V,A]),lambda v,a:v<=a)}
M={'sub':(['subtract',V,A],lambda v,a:v-a),'add':(['sum',ROW],lambda v,a:v+a),'fdiv':(['d_fdiv',V,A],lambda v,a:v//a),'mod':(['d_mod',V,A],lambda v,a:v%a)}
AG={'sum':sum,'length':len,'d_max':max,'d_min':min,'d_head':lambda x:x[0],'d_last':lambda x:x[-1]}
def rows(g): return ['zip',X,['d_scan',['d_cons',[g,X],['h_map',['d_k0',X],X]]]]
def rev_rows(g): return ['zip',['reverse',X],rows(g)[2]]                 # reversed answer: reverse the list, not the result
def short(p):
    """A digit constant ignores its argument: read the input there instead of the whole chain (same value, less depth)."""
    return [p[0],X] if p[0].startswith('d_k') and p[0][3:].isdigit() else [p[0],*map(short,p[1:])]
def filt(g,b): return ['e_mapi',V,['e_filteri',b,rows(g)]]
def mapp(g,b): return ['e_mapi',b,rows(g)]
r=random.Random(3)
def inp(n): return [r.randint(-60,60) for _ in range(n)]
L=[[],[0],[5],[-3,-3],[0,0,0]]+[inp(r.randint(1,12)) for _ in range(40)]+[inp(300)]
got=[0]; py=counting_execute(lambda k:got.__setitem__(0,got[0]+k))
c=collections.Counter(); cost=collections.defaultdict(list); emp=collections.Counter()
with solver.language(), solver.ab_ctx():
    K=nx.kernel(); assert K is not None
    ST=D.STRUCT([]); chains=[X]+ST+[substitute(b,a) for a in ST for b in ST][::7]
    progs=[(k,g,n,(filt if k=='filter' else mapp)(g,b),f) for g in AG for k,T in (('filter',P),('map',M)) for n,(b,f) in T.items()]
    print('forms',len(progs),'sizes',sorted({size(p) for *_,p,_ in progs}))
    for k,g,n,p,f in progs:
        for q in chains:
            t=substitute(p,q)
            try: size(t)
            except ValueError: c['too large']+=1; continue
            for x in (L if q==X else L[:14]):
                try: s=cosmos.execute(q,x,{})
                except ERR: continue
                try: a=AG[g](s); want=[v for v in s if f(v,a)] if k=='filter' else [f(v,a) for v in s]
                except (ValueError,IndexError,ZeroDivisionError): want=None
                got[0]=0
                try: y=py(t,x,{})
                except ERR as e: y=None
                n1=got[0]; st,v,n2=K.execute_one(t,x,None)
                c['runs']+=1; c['native aborted']+=st==2
                if st!=2 and ((v if st==0 else None)!=y or n1!=n2 or (st==0 and dump(v)!=dump(y))): c['native differs']+=1
                if want is None and y is not None and not s: emp[g,k,'gives',str(y)]+=1; continue
                if y!=want: c['differs from Python meaning',k,n,g]+=1
                if q==X and x and want is not None: cost[k,len(x)].append(n1)
    # reversed answers: the same rows with the list reversed inside
    for g in AG:
        for n,(b,f) in P.items():
            t=['e_mapi',V,['e_filteri',b,rev_rows(g)]]; u=['reverse',filt(g,b)]
            for x in L:
                def go(p):
                    try: return py(p,x,{})
                    except ERR: return None
                got[0]=0; y=go(t); n1=got[0]; st,v,n2=K.execute_one(t,x,None); c['reversed runs']+=1; c['reversed differs']+=y!=go(u) or (v if st==0 else None)!=y or n1!=n2
    # the plain forms, for the price
    for nm,p in (('h_filter constant threshold',['h_filter',['d_gt',X,D.K(17)],X]),('relative gt',filt('d_head',P['gt'][0])),('relative map',mapp('d_head',M['sub'][0]))):
        for n in (5,8,12,300):
            got[0]=0; py(p,list(range(20,20+n)),{}); print(nm,'length',n,'visits',got[0])
    # which chains fit
    full={}
    for d in range(4):
        cs=[X]
        for _ in range(d): cs=[substitute(b,a) for a in cs for b in ST]
        for nm,pp in (('gt',filt('d_head',P['gt'][0])),('ge',filt('d_head',P['ge'][0])),('map',mapp('d_head',M['sub'][0]))):
            for suf in (0,1):
                ok=0
                for q in cs:
                    t=substitute(pp,q); t=t if not suf else substitute(['e_mapi',V,['e_filteri',P[nm][0],rev_rows('d_head')]] if nm!='map' else ['e_mapi',M['sub'][0],rev_rows('d_head')],q)
                    try: size(t); ok+=1
                    except ValueError: pass
                fit=0
                for q in cs:
                    t=short(substitute(pp,short(q)))
                    try: size(t); fit+=1
                    except ValueError: continue
                    if not suf and fit%97==1:
                        for x in L[5:9]:
                            def go(p):
                                try: return cosmos.execute(p,x,{})
                                except ERR: return None
                            s=go(q); w=None if s is None or not s else [v for v in s if (v>s[0] if nm=='gt' else v>=s[0])] if nm!='map' else [v-s[0] for v in s]
                            c['short runs']+=1; c['short differs']+=w is not None and go(t)!=w
                full[f'{nm} depth {d} reverse {suf}']=f'{ok}/{len(cs)}, constants shortened {fit}/{len(cs)}'
assert not c['native differs'] and not c['reversed differs'] and not c['short differs'] and not any(k[0]=='differs from Python meaning' for k in c if isinstance(k,tuple))
print(dict(c)); print(dict(emp)); print(json.dumps(full,indent=0))
print(json.dumps(filt('d_head',P['gt'][0])))
# the same program as standalone Python (rei/to_python.py)
from rei import to_python
f=to_python.load(to_python.compile_program(filt('d_head',P['gt'][0])).source if hasattr(to_python.compile_program(filt('d_head',P['gt'][0])),'source') else to_python.compile_program(filt('d_head',P['gt'][0])))
assert f([5,9,2,7])==[9,7]; print('exported Python agrees')
