"""V4: typed invention ecology, matched counterfactual branches, retrospective product gates.
Generated programs are inert JSON. The trusted kernel is deliberately not evolvable.
"""
from __future__ import annotations
import argparse, collections, copy, hashlib, json, math, random, secrets, sqlite3, time
from contextvars import ContextVar
from pathlib import Path
from statistics import mean

MAX_NODES=48; MAX_DEPTH=9; MAX_ITEMS=256; MAX_VALUE_BYTES=65536; MAX_WORLD_DEPTH=3
IDENT=['input']
_meter=ContextVar('cosmos_work',default=None)
# Gen 30 option (state key 'self_relate', default off so earlier results replay unchanged): the current program may fill
# ANY argument slot (relating a value to a function of itself, e.g. index_of(x, max(x))), and a self-pair directly under
# `length` is allowed, since length(pair(q, q)) is a constant (the only way to build numbers in a DSL without literals).
SELF_RELATE=ContextVar('cosmos_self_relate',default=False)
def dump(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x): return hashlib.sha256(dump(x).encode()).hexdigest()
def kind(x):
    if type(x) is bool:return 'bool'
    if type(x) in (float,int):return 'number'
    if isinstance(x,str):return 'text'
    if isinstance(x,list):return 'list'
    if isinstance(x,dict):return 'record'
    if x is None:return 'null'
    raise ValueError('unsupported value')
def bounded(x,depth=0):
    if depth>8:raise ValueError('value depth')
    k=kind(x)
    if k=='number' and (abs(x)>1e12 or not math.isfinite(x)):raise ValueError('numeric bound')
    if k=='text' and len(x)>8192:raise ValueError('string bound')
    if k in ('record','list'):
        if len(x)>MAX_ITEMS:raise ValueError('collection bound')
        if k=='record' and any(not isinstance(key,str) or len(key)>8192 for key in x):raise ValueError('record key')
        for v in (x.values() if k=='record' else x):bounded(v,depth+1)
    if depth==0 and len(dump(x).encode())>MAX_VALUE_BYTES:raise ValueError('value bytes')
    return x

def need(x,k):
    if kind(x)!=k:raise ValueError('type mismatch')
    return x

def unique(x):return list({dump(v):v for v in x}.values())
def hist(x):return dict(collections.Counter(dump(v) for v in x))
def numeric(x):return all(kind(v)=='number' for v in x)
def nums(x):
    if not numeric(x):raise ValueError('numeric list required')
    return x

def join(a,b):
    # stable set intersection with values from first sequence
    right={dump(v) for v in b};return unique([v for v in a if dump(v) in right])
def pairs(x):return [[a,b] for a,b in zip(x,x[1:])]
def graph(x):
    if not all(isinstance(v,list) and len(v)==2 for v in x):raise ValueError('edge list required')
    g={}
    for a,b in x:
        a,b=dump(a),dump(b);g.setdefault(a,[]).append(b);g.setdefault(b,[])
    return {k:sorted(set(v)) for k,v in g.items()}
def columns(x):
    if not all(isinstance(v,dict) for v in x):raise ValueError('record list required')
    keys=sorted({k for v in x for k in v});return {k:[v.get(k) for v in x] for k in keys}
def rows(x):
    if not all(isinstance(v,list) for v in x.values()):raise ValueError('column record required')
    sizes={len(v) for v in x.values()}
    if len(sizes)>1:raise ValueError('ragged columns')
    return [{k:v[i] for k,v in x.items()} for i in range(next(iter(sizes),0))]
def token(x):return x.split()
def splitlines(x):return x.splitlines()
# Public, inspectable base affordances. New functions are dynamically learned and reusable.
# Types are structural JSON categories, not an unrestricted type system.
OPS={
 'reverse':(('list',),'list',lambda x:x[::-1]), 'unique':(('list',),'list',unique),
 'sort':(('list',),'list',lambda x:sorted(x,key=dump)),
 'histogram':(('list',),'record',hist), 'adjacent':(('list',),'list',pairs),
 'graph':(('list',),'record',graph), 'columns':(('list',),'record',columns),
 'flatten':(('list',),'list',lambda x:[b for a in x for b in (a if isinstance(a,list) else [a])]),
 'length':(('*',),'number',lambda x:len(x) if isinstance(x,(list,dict,str)) else 1),
 'sum':(('list',),'number',lambda x:sum(nums(x))), 'delta':(('list',),'list',lambda x:[b-a for a,b in zip(nums(x),x[1:])]),
 'keys':(('record',),'list',lambda x:sorted(x)), 'values':(('record',),'list',lambda x:[x[k] for k in sorted(x)]),
 'rows':(('record',),'list',rows), 'items':(('record',),'list',lambda x:[[k,x[k]] for k in sorted(x)]),
 'words':(('text',),'list',token), 'lines':(('text',),'list',splitlines),
 'chars':(('text',),'list',list),'lower':(('text',),'text',str.lower),
 'render':(('*',),'text',dump),'abs':(('number',),'number',abs),
 'add':(('number','number'),'number',lambda a,b:a+b),
 'subtract':(('number','number'),'number',lambda a,b:a-b),
 'concat':(('list','list'),'list',lambda a,b:a+b),'intersect':(('list','list'),'list',join),
 'pair':(('*','*'),'list',lambda a,b:[a,b]),
 'zip':(('list','list'),'list',lambda a,b:[list(t) for t in zip(a,b)]),
 'equal':(('*','*'),'bool',lambda a,b:dump(a)==dump(b)),
}

def size(p):
    """Reject oversized/deep trees before recursive inference or serialization."""
    count=0;stack=[(p,0)]
    while stack:
        node,depth=stack.pop();count+=1
        if count>MAX_NODES or depth>MAX_DEPTH:raise ValueError('program size/depth')
        if not isinstance(node,list) or not node or not isinstance(node[0],str):raise ValueError('program shape')
        if len(node)>4:raise ValueError('program arity')
        stack.extend((child,depth+1) for child in node[1:])
    return count

def refs(p):
    if not isinstance(p,list) or not p or not isinstance(p[0],str):raise ValueError('program shape')
    return ({p[0]} if p[0].startswith('p_') else set()).union(*(refs(x) for x in p[1:]))

# Abstractions may have several parameters (explore/multihole, H18-lite). Parameter 0 is the leaf ['input'] as before;
# parameters 1..n are hole leaves ['hole1'], ['hole2'], ... and the entry lists 'input_kinds'. Arity is data, not a
# fixed assumption: the state key 'max_holes' (default 1 = unary only, earlier results unchanged) caps what sleep invents.
HOLES={f'hole{i}':i for i in range(1,8)}


def arity_kinds(v):return tuple(v.get('input_kinds') or (v['input_kind'],))


def infer(p,k,lib,depth=0,hk=()):
    if depth==0:size(p)
    if depth>MAX_DEPTH or not isinstance(p,list) or not p or not isinstance(p[0],str):raise ValueError('program shape/depth')
    op=p[0]
    if op=='input':
        if len(p)!=1:raise ValueError('input arity')
        return k
    if op in HOLES:
        if len(p)!=1 or HOLES[op]>len(hk):raise ValueError('unbound hole')
        return hk[HOLES[op]-1]
    if op in lib:
        args=arity_kinds(lib[op]);out=lib[op]['output_kind']
    elif op in OPS:args,out,_=OPS[op]
    else:raise ValueError('unknown operator')
    if len(p)!=len(args)+1:raise ValueError('operator arity')
    for x,expected in zip(p[1:],args):
        actual=infer(x,k,lib,depth+1,hk)
        if expected not in ('*',actual):raise ValueError('type mismatch')
    return out

def execute(p,x,lib):
    bounded(x)
    if size(p)>MAX_NODES:raise ValueError('program size')
    expected=infer(p,kind(x),lib);fuel=256
    def ev(t,v,depth=0,h=()):
        nonlocal fuel
        fuel-=1
        if fuel<0 or depth>24:raise ValueError('expanded fuel')
        meter=_meter.get()
        if meter is not None:meter['nodes']+=1
        if t==IDENT:return v
        op=t[0]
        if op in HOLES:return h[HOLES[op]-1]
        args=[ev(a,v,depth+1,h) for a in t[1:]]
        if op in lib:out=ev(lib[op]['program'],args[0],depth+1,tuple(args[1:]))
        else:out=OPS[op][2](*args)
        bounded(out)
        if meter is not None:meter['bytes']+=len(dump(out).encode())
        return out
    out=ev(p,x)
    if kind(out)!=expected:raise ValueError('output type')
    return out

def compact(p,lib,depth=0):
    if depth>24:raise ValueError('expansion depth')
    size(p)
    if p==IDENT:return p
    children=[compact(c,lib,depth+1) for c in p[1:]]
    if p[0] not in lib:return [p[0],*children]
    def subst(q):return children[0] if q==IDENT else children[HOLES[q[0]]] if q[0] in HOLES else [q[0],*(subst(c) for c in q[1:])]
    out=subst(compact(lib[p[0]]['program'],lib,depth+1));size(out);return out

def ops(lib):return {**{k:(v[0],v[1]) for k,v in OPS.items()},**{k:(arity_kinds(v),v['output_kind']) for k,v in lib.items()}}

def substitute(p,q):
    return q if p==IDENT else [p[0],*(substitute(x,q) for x in p[1:])]

def wrap(r,p,k,lib,bank):
    current=infer(p,k,lib);choices=[]
    relate=SELF_RELATE.get()
    for op,(ins,out) in sorted(ops(lib).items()):
        for slot in (range(len(ins)) if relate else (0,)):
            if ins[slot] in ('*',current):choices.append((op,ins,slot))
    r.shuffle(choices)
    for op,ins,slot in choices:
        args=[]
        for i,want in enumerate(ins):
            if i==slot:args.append(p);continue
            options=[q for q in bank if want=='*' or infer(q,k,lib)==want]
            if not options:break
            args.append(r.choice(options))
        else:
            q=[op,*args]
            try:size(q);infer(q,k,lib);return q
            except ValueError:pass
    return p

# Independent observations: exact semantics on fixed probes and secondary effect descriptors.
def observe(x):
    k=kind(x);b=dump(x);n=len(x) if k in ('list','text','record') else 1
    return {'kind':k,'size':n,'json_bytes':len(b.encode()),'distinct':len({dump(v) for v in (x if k=='list' else list(x) if k in ('record','text') else [x])})}

def initial_cases():
    # Real data can be supplied instead; these are synthetic varied shapes.
    return {
      'text':{'train':['Red red blue','one two three','two two two','A B A C','x y z x'], 'probe':['red blue red','a a b c','One One two','z x x y']},
      'list':{'train':[[1,2,1,3],[2,4,8,2],[5,4,3,5],[0,0,1,2],[8,1,8,3]], 'probe':[[3,3,1,2],[4,2,4,1],[9,0,9,2],[2,5,2,6]]},
      'records':{'train':[[{'a':i,'b':i%2},{'a':i+1,'b':(i+1)%2}] for i in range(5)],'probe':[[{'a':i,'b':i%2},{'a':i+1,'b':(i+1)%2}] for i in range(20,24)]},
    }

def new_state(seed,cases):
    if not isinstance(cases,dict) or not 1<=len(cases)<=32:raise ValueError('need 1..32 roots')
    s={'seed':seed,'trial':0,'worlds':{},'lib':{},'trials':[],'strategies':[{'weights':[2,4,2,2],'selector':['add','reward',['div',1,['add',1,'uses']]],'uses':0,'reward':0.0}], 'proposals':[],'events':[]}
    for name,v in sorted(cases.items()):
        if not isinstance(name,str) or not name or name.startswith(('w_','p_')) or len(name)>80 or not isinstance(v,dict):raise ValueError('world shape')
        a,b=v['train'],v['probe']
        if not isinstance(a,list) or not isinstance(b,list) or not 3<=len(a)<=64 or not 3<=len(b)<=64:raise ValueError('split size')
        for x in a+b:bounded(x)
        if len({digest(x) for x in a})!=len(a) or len({digest(x) for x in b})!=len(b):raise ValueError('duplicate split values')
        if len({kind(x) for x in a+b})!=1 or {digest(x) for x in a}&{digest(x) for x in b}:raise ValueError('split overlap/type')
        s['worlds'][name]={'root':name,'recipe':[],'kind':kind(a[0]),'depth':0,'train':a,'born':0,'parent':None,'uses':0,'reward':0.0}
    return s

def world_inputs(world,roots,lib):
    values=roots[world['root']]['probe']
    for p in world['recipe']:values=[execute(p,x,lib) for x in values]
    return values

def rank_strategy(s,r):
    return max(range(len(s['strategies'])),key=lambda i:(s['strategies'][i]['reward']/(1+s['strategies'][i]['uses'])+math.sqrt(2*math.log(2+s['trial'])/(1+s['strategies'][i]['uses'])), -i))

MODES=('adaptive','fixed','random','random6','economy','grounded','portfolio')
LEARNING_MODES=('adaptive','economy','grounded','portfolio')


def step(s,seed=None,mode='adaptive'):
    if mode not in MODES:raise ValueError('mode')
    meter={'nodes':0,'bytes':0};token=_meter.set(meter);rtoken=SELF_RELATE.set(bool(s.get('self_relate')))
    try:entry=_step(s,seed,mode)
    finally:_meter.reset(token);SELF_RELATE.reset(rtoken)
    # Deterministic work proxy, not CPU time. Includes failed executions and law tests.
    work=max(1,meter['nodes']+math.ceil(meter['bytes']/256))
    entry['work']={**meter,'units':work}
    world=s['worlds'][entry['world']];world['work']=world.get('work',0)+work
    if entry.get('arm'):s['arms'][entry['arm']]['work']+=work
    return entry


def _step(s,seed=None,mode='adaptive'):
    # grounded: economy machinery, but novelty is judged by the end-to-end function on
    # root inputs across ALL worlds, and creating a world earns nothing by itself.
    # portfolio: grounded novelty, a blind arm (fresh shallow wraps over base ops plus
    # learned abstractions) and a grounded arm share budget by return per work unit.
    # Library growth comes only from periodic compression ("sleep"), not from promotion.
    portfolio=mode=='portfolio'
    grounded=mode in ('grounded','portfolio');economy=mode in ('economy','grounded','portfolio');adaptive=mode in LEARNING_MODES
    n=s['trial']+1;r=random.Random(seed if seed is not None else int(digest([s['seed'],n])[:16],16));full_lib=s['lib']
    lib={k:v for k,v in full_lib.items() if not v.get('retired')} if s.get('retired') else full_lib
    arm=None
    if portfolio:
        arms=s.setdefault('arms',{a:{'uses':0,'reward':0.0,'work':0} for a in ('blind','grounded','learned')});names=sorted(arms)
        if r.random()<.2:arm=r.choice(names)
        else:
            rates=[.01+(arms[a]['reward']+.1)/(arms[a]['uses']+1)/(1+arms[a]['work']/(arms[a]['uses']+1)/100) for a in names]
            arm=r.choices(names,weights=rates)[0]
    si=rank_strategy(s,r) if adaptive else 0;strategy=s['strategies'][si];weights=strategy['weights']
    # Explore all worlds, but favor those where discovery has occurred. New worlds are not forced to win.
    from . import dsl
    reserve=economy and n%5==1 and not portfolio
    worlds=sorted(wid for wid,w in s['worlds'].items() if not (reserve or arm in ('blind','learned')) or w['depth']==0);scores=[]
    fields=('reward','uses','depth','age')
    for wid0 in worlds:
        w0=s['worlds'][wid0];features={'reward':w0['reward']/(1+w0['uses']),'uses':w0['uses'],'depth':w0['depth'],'age':n-w0['born']}
        try:score=dsl.calc(strategy.get('selector',['add','reward',['div',1,['add',1,'uses']]]),features)
        except (ValueError,TypeError,KeyError,OverflowError,AttributeError):score=0
        scores.append(.1+max(0,min(10,score)))
    if economy and not grounded:
        scores=[.1+s['worlds'][wid]['reward']/(1+s['worlds'][wid].get('work',0)/100) for wid in worlds]
    if grounded:
        # Untried worlds start from the campaign-wide reward rate (an empirical
        # prior), not an optimism bonus that pays merely for being new.
        tot=sum(v['reward'] for v in s['worlds'].values());used=sum(v['uses'] for v in s['worlds'].values())
        prior=(tot+.1)/(used+1);scores=[]
        for wid0 in worlds:
            w0=s['worlds'][wid0];u=w0['uses']
            rate=(w0['reward']+prior)/(1+u);cost=1+w0.get('work',0)/(1+u)/100
            scores.append(.01+rate/cost)
    wid=r.choices(worlds,weights=scores if adaptive and not reserve and arm not in ('blind','learned') else None)[0];world=s['worlds'][wid];k=world['kind'];data=world['train']
    bank=[IDENT]+[[p,IDENT] for p,v in sorted(lib.items()) if v['input_kind']==k and len(arity_kinds(v))==1]
    blind=mode in ('random','random6') or arm in ('blind','learned')
    # Lifelong memory (exnihilo/memory.py): the memory-free arms never see imported entries nor abstractions
    # derived from them. A no-op when nothing was imported, so earlier results replay unchanged.
    if blind:bank=[IDENT];active=(memory_free(s,lib) if arm else {})
    elif mode=='fixed':active={};bank=[IDENT]
    else:active=lib
    if reserve:active={};bank=[IDENT]
    past=[t['program'] for t in s['trials'][-200:] if t.get('ok') and t['input_kind']==k and refs(t['program'])<=set(active)]
    bank+=past if not blind else []
    if economy:
        # A bounded, structurally deduplicated active bank; historical discoveries remain stored.
        bank=list({dump(q):q for q in bank}.values())
        bank=sorted(bank,key=lambda q:(size(q),dump(q)))[:64]
        if reserve:bank=[IDENT]
    move=r.choices(['fresh','wrap','reuse','compose'],weights=weights if adaptive else [2,4,2,2])[0]
    proposal=s['proposals'].pop(0) if s['proposals'] else None
    if proposal:
        if economy:active=lib;reserve=False
        wid=proposal['world'];world=s['worlds'][wid];k=world['kind'];data=world['train'];p=proposal['program'];move='proposal'
    else:
        p=IDENT if move=='fresh' or blind or reserve else r.choices(bank,weights=[max(.1,1+sum(s.get('causal_credit',{}).get(pid,0) for pid in refs(q))) for q in bank])[0]
        if arm=='learned':
            # Same length distribution as random6 (1..6), so any difference comes from
            # the learned operator choice alone.
            p=sample_chain(r,k,s.get('model',{}),r.randrange(1,7))
        elif move!='reuse' or p==IDENT:
            for _ in range(r.randrange(1,7) if mode=='random6' else r.randrange(1,4) if blind or reserve or move=='compose' else 1):p=wrap(r,p,k,active,bank+[p])
    raw=p;law=world.get('law')
    try:
        if law and infer(p,k,active)==k:p=substitute(law,p)
    except (ValueError,TypeError,KeyError,RecursionError):pass
    entry={'trial':n,'world':wid,'program':p,'input_kind':k,'strategy':si,'move':move,'ok':False};reward=0.0
    if economy:entry['exploration_reserve']=reserve
    if law:entry['before_world_law']=raw
    try:
        out=[execute(p,x,active) for x in data];outkind=kind(out[0]);sig=digest(out)
        if len({kind(x) for x in out})!=1:raise ValueError('heterogeneous output')
        effects=[observe(x) for x in out];invariants=[key for key in effects[0] if all(observe(x)[key]==m[key] for x,m in zip(data,effects))];changes=[key for key in effects[0] if any(observe(x)[key]!=m[key] for x,m in zip(data,effects))]
        # Distinct output alone is NOT equivalent to useful effect. Preserve it separately.
        novel=not any(t.get('signature')==sig and t['world']==wid for t in s['trials']) and sig!=digest(data)
        if grounded:
            seen=s.setdefault('root_signatures',{}).setdefault(world['root'],[])
            novel=(sig not in seen and sig!=digest(data) and sig!=digest(s['worlds'][world['root']]['train'])
                   and len({dump(x) for x in out})>1 and not (portfolio and (redundant(p) or (s.get('strict_redundant') and redundant_expanded(p,active)))))
            if novel:seen.append(sig)
        entry.update(ok=True,signature=sig,output_kind=outkind,novel=novel,invariants=invariants,changes=changes,dependencies=sorted(refs(p)))
        if novel:reward=.25
        if adaptive and novel and p!=IDENT and len({dump(x) for x in out})>1:
            # Canonical structural ID; do not promote trivial aliases or exact observed duplicate in same world.
            pid='p_'+digest([k,p])[:24]
            if not portfolio and pid not in lib and not (len(p)==2 and p[0] in lib and p[1]==IDENT):
                lib[pid]={'program':p,'input_kind':k,'output_kind':outkind,'dependencies':sorted(refs(p)),'world':wid,'born':n};entry['promoted']=pid;reward+=.25
            # A universe is a new domain + generation law. Its reachable action vocabulary is inferred from its type.
            # All descendants carry the full generating recipe, not just an artifact snapshot.
            # In addition to representation shifts, invent a state-transition law.
            # Admission requires closure on training cases and an actual second-state change.
            newlaw=None
            if outkind==k and not world.get('law'):
                try:
                    twice=[execute(p,x,lib) for x in out]
                    if twice!=out and all(kind(x)==k for x in twice):newlaw=p
                except (ValueError,TypeError,KeyError,OverflowError,RecursionError):pass
            # grounded: a world must be earned. It has to preserve information on
            # training inputs (no dead-end projections such as length) and the
            # derived population grows with sqrt(trials), so each world is explored.
            earned=True
            if grounded:
                derived=sum(v['depth']>0 for v in s['worlds'].values())
                earned=len({dump(x) for x in out})==len(out) and derived<2+int(math.sqrt(n))
            if earned and world['depth']<MAX_WORLD_DEPTH and (outkind!=k or newlaw):
                nw='w_'+digest([world['root'],world['recipe']+[p],newlaw])[:24]
                if nw not in s['worlds'] and not any(v['root']==world['root'] and digest(v['train'])==sig and v.get('law')==newlaw for v in s['worlds'].values()):
                    s['worlds'][nw]={'root':world['root'],'recipe':world['recipe']+[p],'kind':outkind,'depth':world['depth']+1,'train':out,'born':n,'parent':wid,'uses':0,'reward':0.0,'law':newlaw};entry['world_created']=nw;reward+=0 if grounded else .25
        # Relational affordances: preserve an independently measured property while changing another.
        if novel and invariants and changes:reward+=.1
    except (ValueError,TypeError,OverflowError,KeyError,RecursionError) as e:entry['error']=str(e)
    entry['reward']=reward;s['trial']=n;s['trials'].append(entry);strategy['uses']+=1;strategy['reward']+=reward;world['uses']+=1;world['reward']+=reward
    if adaptive and n%12==0:
        child=weights.copy();idx=r.randrange(len(child));child[idx]=max(1,min(12,child[idx]+r.choice([-2,-1,1,2])));new_selector,_=dsl.mutate(r,fields,strategy.get('selector',['add','reward',['div',1,['add',1,'uses']]]),r.choice(s['strategies']).get('selector',['add','reward',0]))
        s['strategies'].append({'weights':child,'selector':new_selector,'uses':0,'reward':0.0,'parent':si,'born':n})
    if portfolio:
        entry['arm']=arm;arms[arm]['uses']+=1;arms[arm]['reward']+=reward
        if s.get('delayed_credit') and reward and entry.get('ok'):
            # Delayed credit, part 2: a discovery that uses learned abstractions passes half
            # of its reward back to the arms that produced those abstractions' sources.
            used=[pid for pid in sorted(refs(p)) if pid in lib and 'abstraction' in lib[pid]]
            for pid in used:
                for a,share in lib[pid]['abstraction'].get('credit_arms',{}).items():
                    if a in arms:arms[a]['reward']+=.5*reward*share/len(used)
        if n%25==0:
            # Sleep is shared overhead, not the cost of whichever arm owns this trial.
            # Billing it to that arm skewed the bandit (and made results depend on caching).
            token=_meter.set(None)
            try:event=sleep(s,n)
            finally:_meter.reset(token)
            if event:entry['abstraction']=event
    return entry


def memory_patterns(s):
    """Programs of remembered abstractions imported into this run (empty without memory or when ungated)."""
    m=s.get('memory')
    if not m or s.get('memory_ungated'):return []
    return [s['lib'][p]['program'] for p in m.get('imported',[]) if p in s['lib']]


def memory_free(s,lib):
    if not memory_patterns(s):return lib
    return {k:v for k,v in lib.items() if not v.get('memory') and not v.get('memory_tainted')}


def _match(pat,t):
    if pat==IDENT:return True
    return isinstance(t,list) and len(t)==len(pat) and t[0]==pat[0] and all(_match(a,b) for a,b in zip(pat[1:],t[1:]))


def contains_memory(e,pats):
    """Does an expanded program apply a remembered abstraction anywhere (its hole matching any subtree)?
    Conservative: a blind rediscovery of the same pattern also counts as tainted."""
    stack=[e]
    while stack:
        q=stack.pop()
        if any(_match(p,q) for p in pats):return True
        stack.extend(c for c in q[1:] if isinstance(c,list))
    return False


def contains_sub(e,q):
    stack=[e]
    while stack:
        x=stack.pop()
        if x==q:return True
        stack.extend(c for c in x[1:] if isinstance(c,list))
    return False


def redundant(p):
    """Reward adversary: [op, q, q] carries no information beyond q (pair/zip/concat of a
    value with itself), yet serializes as a new behavior. Found by the engine exploiting it.
    Also: `render` serializes; any operator reading its text measures the encoding, not
    the value (e.g. length of JSON), an endless source of "new" distinctions. Found next."""
    stack=[(p,False,None)]
    while stack:
        q,below,parent=stack.pop()
        if len(q)==3 and dump(q[1])==dump(q[2]) and not (SELF_RELATE.get() and parent=='length'):return True
        if q[0]=='render' and below:return True
        stack.extend((c,True,q[0]) for c in q[1:])
    return False


def redundant_expanded(p,lib):
    """Adversary gap found 2026-12-01: an abstraction whose body ends in `render` (or a pair of a value with itself
    hidden behind a library call) passes `redundant` on the raw program. Check the expansion too (state key
    'strict_redundant'; off by default so earlier results replay unchanged)."""
    if not refs(p):return False
    try:return redundant(compact(p,lib))
    except ValueError:return False


def partition(outputs):
    """Which inputs a behavior tells apart. Invariant under any re-encoding (bijection)
    of outputs, so serialization tricks such as render/lower(render(.)) add nothing."""
    first={};return tuple(first.setdefault(dump(x),len(first)) for x in outputs)


UNDEFINED={'__undefined__':True}


def outputs(q,xs):
    """Outputs with failures kept as a value: where a function is undefined is a distinction too."""
    out=[]
    for x in xs:
        try:out.append(execute(q,x,{}))
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):out.append(UNDEFINED)
    return out


def conditions(s,root,generators=(),limit=32):
    """Gen 16, creating the conditions: close a root's training inputs under kind-preserving
    transforms (base operators, then the engine's own discovered kind-preserving programs).
    Built only from training data and the engine's own programs; probes/tasks never read."""
    w=s['worlds'][root];k=w['kind'];pool={dump(x):x for x in w['train']}
    base=[[op,IDENT] for op,(ins,outk,_) in sorted(OPS.items()) if len(ins)==1 and ins[0] in ('*',k) and outk==k]
    frontier=list(pool.values())
    for gen in base+list(generators):
        for x in list(frontier):
            if len(pool)>=limit:break
            try:
                y=execute(gen,x,{})
                if kind(y)==k:bounded(y);pool.setdefault(dump(y),y)
            except (ValueError,TypeError,KeyError,OverflowError,RecursionError):pass
    if len(pool)<limit:
        # Second generation: base transforms of already generated conditions.
        for gen in base:
            for x in list(pool.values()):
                if len(pool)>=limit:break
                try:
                    y=execute(gen,x,{})
                    if kind(y)==k:bounded(y);pool.setdefault(dump(y),y)
                except (ValueError,TypeError,KeyError,OverflowError,RecursionError):pass
    return [pool[key] for key in sorted(pool)][:limit]


_PARTITIONS={};_OUTPUTS={};_EXPANDED={};_CHILDREN={}


def outputs_of(q,conds,key):
    k=(dump(q),key)
    if k not in _OUTPUTS:
        if len(_OUTPUTS)>20000:_OUTPUTS.clear()
        _OUTPUTS[k]=outputs(q,conds)
    return _OUTPUTS[k]


def expanded(w,p,lib):
    """End-to-end base-operator program. Library entries are never modified once added,
    so the expansion of a given recipe+program is fixed; memoized outside state."""
    k=(dump(w['recipe']),dump(p))
    if k not in _EXPANDED:
        if len(_EXPANDED)>100000:_EXPANDED.clear()
        try:e=compact(compose_world(w,p),lib);size(e)
        except (ValueError,KeyError):e=None
        _EXPANDED[k]=e
    return _EXPANDED[k]


def partition_of(q,conds,key):
    """Memoized partition of a base-operator program on a condition set. Programs passed
    here contain no library references, so execution is pure and caching cannot change
    results; the memo lives outside campaign state, so replays are unaffected."""
    k=(dump(q),key)
    if k not in _PARTITIONS:
        if len(_PARTITIONS)>200000:_PARTITIONS.clear()
        _PARTITIONS[k]=partition(outputs(q,conds))
    return _PARTITIONS[k]


def child_partitions(q,conds,key,outk):
    """Partitions of every [op,q] for base unary op, computed by running q once
    ([op,q](x) == op(q(x))). Fixed for a fixed condition set, so memoized."""
    k=(dump(q),key)
    if k in _CHILDREN:return _CHILDREN[k]
    qout=outputs_of(q,conds,key);parts=set()
    for op,(ins,outk2,fn) in OPS.items():
        if len(ins)!=1 or ins[0] not in ('*',outk):continue
        out=[]
        for v in qout:
            if v is UNDEFINED:out.append(UNDEFINED);continue
            try:
                y=fn(v);bounded(y)
                out.append(y if kind(y)==outk2 else UNDEFINED)
            except (ValueError,TypeError,KeyError,OverflowError,RecursionError,AttributeError):out.append(UNDEFINED)
        parts.add(partition(out))
    if len(_CHILDREN)>20000:_CHILDREN.clear()
    _CHILDREN[k]=frozenset(parts);return _CHILDREN[k]


def model_key(prev,k):return prev+'|'+k


def fit_model(items,kinds):
    """Recognition-model-lite (after DreamCoder): counts of which operator wraps which,
    given the inner operator and its output kind, over the engine's own shortest
    program per discovered behavior. These counts are the learned weights; they are
    fitted from discoveries only (no probes, tasks or external data)."""
    counts={}
    def walk(q,rootk):
        if q==IDENT:return rootk,'input'
        ck,cop=walk(q[1],rootk)
        for extra in q[2:]:walk(extra,rootk)
        row=counts.setdefault(model_key(cop,ck),{});row[q[0]]=row.get(q[0],0)+1
        return infer(q,rootk,{}),q[0]
    for root,e in items:
        if redundant(e):continue
        try:walk(e,kinds[root])
        except (ValueError,KeyError):pass
    return {key:dict(sorted(row.items())) for key,row in sorted(counts.items())}


def sample_chain(r,k,model,length):
    """Grow a program outward one operator at a time, choosing each operator from the
    learned counts for (previous operator, current kind), with a uniform floor of 10%
    of the context's mass so unseen operators stay reachable. Binary operators take the
    root input as their second argument."""
    p=IDENT;prev='input';cur=k
    for _ in range(length):
        choices=[(op,ins) for op,(ins,_,_) in sorted(OPS.items()) if ins[0] in ('*',cur) and (len(ins)==1 or ins[1] in ('*',k))]
        if not choices:break
        row=model.get(model_key(prev,cur),{});floor=max(1,.1*sum(row.values()))
        op,ins=r.choices(choices,weights=[row.get(op,0)+floor for op,_ in choices])[0]
        q=[op,p] if len(ins)==1 else [op,p,IDENT]
        try:cur=infer(q,k,{})
        except ValueError:break
        p=q;prev=op
    return p


def sleep(s,n,candidates=20,max_library=64):
    """Compress the shortest end-to-end program per discovered root behavior, then
    promote the shared subprogram that opens the most new 1-step behaviors.

    Stitch/DreamCoder-style compression utility ranks candidates; the adjacent-possible
    count (exact, over every base unary operator on root training inputs) chooses.
    Probes and benchmark tasks are never read.
    """
    lib=s['lib']
    if s.get('retire'):
        # Retire abstractions that no trial has ever used, >=500 trials after birth.
        # Only never-referenced entries move, so no stored program can break; they stay
        # in s['retired'] as a record (purpose-free archive) but stop diluting search.
        used=set()
        for t in s['trials']:
            if t.get('novel'):
                try:used|=refs(t['program'])
                except ValueError:pass
        for pid in sorted(lib):
            v=lib[pid]
            if 'abstraction' in v and not v.get('retired') and pid not in used and n-v['born']>=500:
                # Retired entries stay resolvable (stored programs replay) but are hidden
                # from search; s['retired'] logs when.
                v['retired']=n;s.setdefault('retired',{})[pid]=n
    corpus={};arm_of={}
    for t in s['trials']:
        if not t.get('novel') or not t.get('ok'):continue
        w=s['worlds'].get(t['world'])
        if not w or w.get('law'):continue
        e=expanded(w,t['program'],lib)
        if e is None:continue
        key=(w['root'],t['signature'])
        if key not in corpus or size(e)<size(corpus[key][1]):corpus[key]=(w['root'],e);arm_of[key]=t.get('arm')
    pats=memory_patterns(s)
    # The learned arm is memory-free: its operator model never trains on programs that used remembered abstractions.
    s['model']=fit_model(sorted((v for v in corpus.values() if not (pats and contains_memory(v[1],pats))),key=lambda v:(v[0],dump(v[1]))),{r0:w['kind'] for r0,w in s['worlds'].items() if w['depth']==0})
    if sum(not v.get('retired') for v in lib.values())>=max_library:return None
    counts={}
    def subtrees(q):
        yield q
        for c in q[1:]:yield from subtrees(c)
    contributors={}
    for ckey0,(root,e) in corpus.items():
        for q in {dump(x):x for x in subtrees(e) if x!=IDENT and size(x)>=3 and not redundant(x)}.values():
            key=(root,dump(q));counts.setdefault(key,[q,0])[1]+=1
            if arm_of.get(ckey0):contributors.setdefault(key,{}).setdefault(arm_of[ckey0],0);contributors[key][arm_of[ckey0]]+=1
    known={dump(compact(v['program'],lib)) for v in lib.values()}
    # Richer self-made inputs so the space of distinctions does not saturate at 6 examples.
    generators={}
    for root,e in sorted(corpus.values(),key=lambda v:(size(v[1]),dump(v[1]))):
        try:
            if infer(e,s['worlds'][root]['kind'],{})==s['worlds'][root]['kind']:generators.setdefault(root,[]).append(e)
        except ValueError:pass
    roots={root for root,_ in corpus.values()}
    # Grow-only and persisted: once a root's condition set is full it never changes, so
    # memoized partitions stay valid for the rest of the campaign.
    sets=s.setdefault('condition_sets',{});cond={};ckey={}
    for root in sorted(roots):
        old=sets.get(root,[])
        if len(old)<32:
            have={dump(x) for x in old}
            fresh=conditions(s,root,[g for g in generators.get(root,[]) if not redundant(g)][:8])
            old=(old+[x for x in fresh if dump(x) not in have])[:32];sets[root]=old
        cond[root]=old;ckey[root]=digest(old)
    s['conditions']={root:len(v) for root,v in cond.items()}
    distinctions={}
    for root,e in corpus.values():distinctions.setdefault(root,set()).add(partition_of(e,cond[root],ckey[root]))
    ranked=sorted(((c-1)*(size(q)-1),root,q) for (root,_),(q,c) in counts.items() if c>=2 and dump(q) not in known)
    ranked=ranked[::-1][:candidates]
    if s.get('max_holes',1)>=2 and (n//25)%2==0:
        # H18-lite: every other sleep first tries to invent a multi-parameter abstraction (a new operator);
        # one abstraction per sleep either way, so library growth stays comparable with unary-only runs.
        event=binary_sleep(s,n,corpus,cond,ckey,distinctions,known)
        if event:s['events'].append(event);return event
    best=None
    for utility,root,q in ranked:
        rw=s['worlds'][root];data=cond[root]
        try:outk=infer(q,rw['kind'],{})
        except ValueError:continue
        if redundant(q) or len(set(partition_of(q,data,ckey[root])))<2:continue
        known_parts=distinctions.get(root,set())
        opened={part for part in child_partitions(q,data,ckey[root],outk) if len(set(part))>1 and part not in known_parts}
        score=(len(opened),utility,dump(q))
        if best is None or score>best[0]:best=(score,root,q,outk)
    # Compression alone is not enough: an abstraction must open at least one new distinction.
    if best is None or best[0][0]<1:return None
    (opened,utility,_),root,q,outk=best
    pid='p_'+digest([s['worlds'][root]['kind'],q])[:24]
    if pid in lib:return None
    shares=contributors.get((root,dump(q)),{});total=sum(shares.values()) or 1
    lib[pid]={'program':q,'input_kind':s['worlds'][root]['kind'],'output_kind':outk,'dependencies':[],'world':root,'born':n,
              'abstraction':{'compression':utility,'adjacent_possible':opened,'corpus':len(corpus),'conditions':len(cond[root]),
                             'credit_arms':{a:c/total for a,c in sorted(shares.items())}}}
    # Derived from memory = applies a remembered abstraction, or would not have reached the compression threshold
    # (>= 2 occurrences) from memory-free programs alone. Tainted abstractions are hidden from the memory-free arms.
    if pats and (contains_memory(q,pats) or sum(contains_sub(e,q) for r0,e in corpus.values() if r0==root and not contains_memory(e,pats))<2):
        lib[pid]['memory_tainted']=True
    if s.get('delayed_credit') and 'arms' in s:
        # Delayed credit, part 1: arms whose discoveries contained the abstraction share
        # a reward proportional to the distinctions it opened.
        for a,share in lib[pid]['abstraction']['credit_arms'].items():
            if a in s['arms']:s['arms'][a]['reward']+=.25*opened*share
    event={'trial':n,'abstraction':pid,'program':q,'root':root,'compression':utility,'adjacent_possible':opened}
    s['events'].append(event);return event

BINARY_SELECTORS=('affordance','compression','random')
_KINDS=('list','text','record','number','bool')


def _paths(q,path=()):
    yield path,q
    for i,c in enumerate(q[1:],1):yield from _paths(c,path+(i,))


def _replace(q,path,new):
    if not path:return new
    q=list(q);q[path[0]]=_replace(q[path[0]],path[1:],new);return q


def _contains_input(q):return q==IDENT or any(_contains_input(c) for c in q[1:])


def _fill(T,fillers):
    """Substitute hole leaves of a template by base programs (gives an ordinary end-to-end program)."""
    if T[0] in HOLES:return fillers[HOLES[T[0]]-1]
    return [T[0],*(_fill(c,fillers) for c in T[1:])]


def binary_templates(corpus,kinds,max_q=12,max_r=6,max_programs=200):
    """Anti-unification-lite: replace one proper subterm r of a recurring subtree q by a hole. A template that recurs
    with >= 2 different fillers is a candidate new binary operator T(input, hole1). Templates that are a single
    operator applied to holes/input (i.e. an existing base operator) are skipped."""
    found={}
    progs=sorted(corpus.values(),key=lambda v:(size(v[1]),dump(v[1])))[:max_programs]
    for root,e in progs:
        rk=kinds[root];local=set()
        for _,q in _paths(e):
            if q==IDENT or not 3<=size(q)<=max_q or redundant(q) or not _contains_input(q):continue
            for path,r in _paths(q):
                if not path or r==IDENT or size(r)>max_r:continue
                T=_replace(q,path,['hole1'])
                if not _contains_input(T):continue
                if sum(1 for _,x in _paths(T) if x!=IDENT and x[0] not in HOLES)<2:continue
                key=dump(T)
                if (key,dump(r)) in local:continue
                local.add((key,dump(r)))
                try:hk=infer(r,rk,{});outk=infer(T,rk,{},0,(hk,))
                except ValueError:continue
                v=found.setdefault((root,key),{'T':T,'root':root,'hk':hk,'outk':outk,'occ':0,'fillers':{}})
                v['occ']+=1;v['fillers'].setdefault(dump(r),r)
    return [v for v in found.values() if v['occ']>=2 and len(v['fillers'])>=2]


def random_template(r,rk,attempts=200):
    """A random well-typed binary template: optional unary wrap of op2(A(input), B(hole1)), A and B random unary chains."""
    pairs=[(op,ins) for op,(ins,_,_) in sorted(OPS.items()) if len(ins)==2]
    unary=[(op,ins[0]) for op,(ins,_,_) in sorted(OPS.items()) if len(ins)==1]
    def chain(start,leaf,steps):
        q=leaf;cur=start
        for _ in range(steps):
            opts=[op for op,i in unary if i in ('*',cur)]
            if not opts:break
            q=[r.choice(opts),q];cur=OPS[q[0]][1]
        return q,cur
    for _ in range(attempts):
        op,ins=r.choice(pairs);hk=r.choice(_KINDS)
        A,ak=chain(rk,IDENT,r.randrange(0,3));B,bk=chain(hk,['hole1'],r.randrange(0,3))
        if ins[0] not in ('*',ak) or ins[1] not in ('*',bk):continue
        T=[op,A,B]
        if r.random()<.5:
            opts=[u for u,i in unary if i in ('*',OPS[op][1])]
            if opts:T=[r.choice(opts),T]
        try:outk=infer(T,rk,{},0,(hk,));size(T)
        except ValueError:continue
        if redundant(T):continue
        return {'T':T,'hk':hk,'outk':outk,'occ':0,'fillers':{}}
    return None


def binary_sleep(s,n,corpus,cond,ckey,distinctions,known):
    """Invent one two-parameter abstraction. Selector (state key 'binary_select'): affordance = most new distinctions
    opened when its hole is filled by the identity, any base unary operator or an observed filler (then compression);
    compression = largest (occurrences - 1) * (size - 2); random = a random well-typed template (expressivity control)."""
    lib=s['lib'];sel=s.get('binary_select','affordance');kinds={r0:w['kind'] for r0,w in s['worlds'].items() if w['depth']==0}
    roots=sorted({root for root,_ in corpus.values()})
    if not roots:return None
    if sel=='random':
        r=random.Random(int(digest([s['seed'],'binary',n])[:16],16));root=r.choice(roots)
        c=random_template(r,kinds[root])
        if c is None:return None
        c['root']=root;score=(0,0)
    else:
        cands=[c for c in binary_templates(corpus,kinds) if dump(c['T']) not in known]
        best=None
        for c in cands:
            root=c['root'];data=cond[root];rk=kinds[root];hk=c['hk']
            utility=(c['occ']-1)*(size(c['T'])-2)
            if sel=='compression':score=(utility,0)
            else:
                fillers=[IDENT] if hk==rk else []
                fillers+=[[op,IDENT] for op,(ins,outk,_) in sorted(OPS.items()) if len(ins)==1 and ins[0] in ('*',rk) and outk==hk]
                fillers+=list(c['fillers'].values())[:5]
                known_parts=distinctions.get(root,set());opened=set()
                for f in fillers:
                    q=_fill(c['T'],[f])
                    try:infer(q,rk,{})
                    except ValueError:continue
                    part=partition_of(q,data,ckey[root])
                    if len(set(part))>1 and part not in known_parts:opened.add(part)
                score=(len(opened),utility)
            key=(score,dump(c['T']))
            if best is None or key>best[0]:best=(key,c)
        if best is None or (sel=='affordance' and best[0][0][0]<1):return None
        score,c=best[0][0],best[1]
    T=c['T'];root=c['root'];rk=kinds[root]
    pid='p_'+digest([[rk,c['hk']],T])[:24]
    if pid in lib or len({dump(v['program']) for v in lib.values()} & {dump(T)}):return None
    lib[pid]={'program':T,'input_kind':rk,'input_kinds':[rk,c['hk']],'output_kind':c['outk'],'dependencies':[],'world':root,'born':n,
              'abstraction':{'holes':1,'select':sel,'score':list(score),'occurrences':c['occ'],'fillers':len(c['fillers']),
                             'adjacent_possible':score[0] if sel=='affordance' else 0,'compression':(c['occ']-1)*(size(T)-2)}}
    return {'trial':n,'abstraction':pid,'program':T,'root':root,'holes':1,'select':sel,'score':list(score)}


class Cosmos:
    """Single-writer persistent archive. Private probes are stored separately from evolutionary state."""
    def __init__(self,path):
        if not Path(path).is_file():raise ValueError('initialize first')
        self.db=sqlite3.connect(path,timeout=30);self.db.execute('PRAGMA journal_mode=WAL')
    @classmethod
    def init(cls,path,cases=None,seed=None):
        p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists():raise ValueError('database exists')
        roots=cases if cases is not None else initial_cases();s=new_state(seed if seed is not None else secrets.randbits(63),roots)
        db=sqlite3.connect(p);db.executescript('CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT);CREATE TABLE probes (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT);CREATE TABLE reports (id TEXT PRIMARY KEY, payload TEXT);');db.execute('INSERT INTO state VALUES(1,?)',(dump(s),));db.execute('INSERT INTO probes VALUES(1,?)',(dump({k:{'probe':v['probe']} for k,v in roots.items()}),));db.commit();db.close();return cls(p)
    def state(self):return json.loads(self.db.execute('SELECT payload FROM state').fetchone()[0])
    def probes(self):return json.loads(self.db.execute('SELECT payload FROM probes').fetchone()[0])
    def save(self,s):self.db.execute('UPDATE state SET payload=? WHERE id=1',(dump(s),))
    def step(self,mode='adaptive'):
        if mode not in MODES:raise ValueError('mode')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE');s=self.state()
            if s.get('mode',mode)!=mode:raise ValueError('mode fixed for campaign')
            s['mode']=mode;t=step(s,mode=mode);self.save(s);return t
    def submit(self,proposal):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE');s=self.state()
            if not isinstance(proposal,dict) or set(proposal)!={'world','program'}:raise ValueError('proposal schema')
            if not isinstance(proposal['world'],str) or proposal['world'] not in s['worlds']:raise ValueError('unknown proposal world')
            if len(s['proposals'])>=256:raise ValueError('proposal queue full')
            w=s['worlds'][proposal['world']];execute(proposal['program'],w['train'][0],s['lib']);s['proposals'].append(proposal);self.save(s)
    def report(self,key,value):
        with self.db:self.db.execute('INSERT OR IGNORE INTO reports VALUES(?,?)',(key,dump(value)))
        return json.loads(self.db.execute('SELECT payload FROM reports WHERE id=?',(key,)).fetchone()[0])
    def close(self):self.db.close()

def status(s):
    return {'trials':s['trial'],'primitives':len(s['lib']),'nested_primitives':sum(bool(v['dependencies']) for v in s['lib'].values()),'worlds':len(s['worlds']),'derived_worlds':sum(w['depth']>0 for w in s['worlds'].values()),'law_worlds':sum(bool(w.get('law')) for w in s['worlds'].values()),'world_kinds':sorted({w['kind'] for w in s['worlds'].values()}),'strategies':len(s['strategies']),'valid_trials':sum(t['ok'] for t in s['trials']),'relational_candidates':sum(bool(t.get('invariants') and t.get('changes') and t.get('novel')) for t in s['trials'])}

def dependency_closure(lib,removed):
    gone=set(removed)
    while True:
        extra={p for p,v in lib.items() if set(v['dependencies'])&gone}-gone
        if not extra:return gone
        gone|=extra

def ablate(s,pid):
    """Remove a primitive, transitive dependents and worlds/trials that require them.
    Re-discovery is permitted: this estimates value of initial availability, not impossibility.
    Reset strategy/world credit on BOTH branches to avoid inherited rewards as a confound.
    """
    s=copy.deepcopy(s);gone=dependency_closure(s['lib'],[pid])
    # The world recipe may inline the very discovery that was promoted. Remove its
    # originating world and all descendants, not only explicit macro references.
    removed_worlds=set()
    while True:
        extra={w for w,v in s['worlds'].items() if any(refs(p)&gone for p in v['recipe']) or (v.get('law') and refs(v['law'])&gone) or v['parent'] in removed_worlds}
        extra|={t['world_created'] for t in s['trials'] if t.get('world_created') and t.get('promoted') in gone}
        next_worlds=removed_worlds|extra
        next_gone=dependency_closure(s['lib'],gone|{p for p,v in s['lib'].items() if v['world'] in next_worlds and not v.get('transferred')})
        if next_worlds==removed_worlds and next_gone==gone:break
        removed_worlds,gone=next_worlds,next_gone
    s['lib']={k:v for k,v in s['lib'].items() if k not in gone}
    s['worlds']={k:v for k,v in s['worlds'].items() if k not in removed_worlds}
    s['trials']=[t for t in s['trials'] if t['world'] not in removed_worlds and not refs(t['program'])&gone and t.get('promoted') not in gone and t.get('world_created') not in removed_worlds]
    s['proposals']=[]
    return s,{'primitives':sorted(gone),'worlds':sorted(removed_worlds)}

def clean_credit(s):
    s['proposals']=[];s['causal_credit']={}
    for w in s['worlds'].values():w.update(uses=0,reward=0.0,work=0)
    for t in s['strategies']:t.update(uses=0,reward=0.0)
    return s

def replay_program(world,p,x,lib):
    for q in world['recipe']:x=execute(q,x,lib)
    return execute(p,x,lib)

def frontier_signatures(s,probes,start=0):
    """Compare independently observed semantics rooted in the original input worlds.
    Deduplicate across derived worlds and count only behavior that varies with input.
    Secondary descriptors are separate from exact output semantics.
    """
    semantics=set();effects=set();valid=0;bad=0;lib=s['lib']
    for t in s['trials']:
        if t['trial']<=start or not t['ok'] or t['world'] not in s['worlds']:continue
        w=s['worlds'][t['world']];inputs=probes[w['root']]['probe']
        try:
            out=[replay_program(w,t['program'],x,lib) for x in inputs]
            if len({dump(x) for x in out})<2 or out==inputs:continue
            valid+=1;semantics.add(digest([w['root'],out]));effects.add(digest([w['root'],[observe(x) for x in out]]))
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):bad+=1
    return semantics,effects,valid,bad

def task_witnesses(s,panel,start=0):
    reached={}
    for t in s['trials']:
        if t['trial']<=start or not t.get('ok') or t['world'] not in s['worlds']:continue
        w=s['worlds'][t['world']]
        for task in panel:
            if task['id'] in reached or task['root']!=w['root']:continue
            try:
                if all(dump(replay_program(w,t['program'],e['input'],s['lib']))==dump(e['output']) for e in task['cases']):
                    reached[task['id']]={'trial':t['trial'],'root':w['root'],'world':t['world'],'recipe':w['recipe'],'program':t['program'],'cases':len(task['cases'])}
            except (ValueError,TypeError,KeyError,OverflowError,RecursionError):pass
    return reached

def reach_tasks(s,panel,start=0):return set(task_witnesses(s,panel,start))

def causal(c,pid,steps=40,replicates=5,panel=None):
    if not 1<=steps<=500 or not 1<=replicates<=20:raise ValueError('causal budget')
    s=c.state();panel=panel or []
    if not isinstance(panel,list) or len(panel)>30 or len({t['id'] for t in panel})!=len(panel):raise ValueError('task panel')
    seen={digest(x) for w in s['worlds'].values() for x in w['train']}|set(s.get('exposure_hashes',[]))
    seen|={digest(x) for v in c.probes().values() for x in v['probe']}
    for task in panel:
        if task['root'] not in s['worlds'] or s['worlds'][task['root']]['depth']!=0 or not 2<=len(task['cases'])<=64:raise ValueError('task cases')
        if len({digest(e['input']) for e in task['cases']})!=len(task['cases']):raise ValueError('duplicate task inputs')
        for e in task['cases']:
            bounded(e['input']);bounded(e['output'])
            if kind(e['input'])!=s['worlds'][task['root']]['kind']:raise ValueError('task input type')
            if digest(e['input']) in seen:raise ValueError('task overlaps exploration data')
    if s.get('mode','adaptive') not in LEARNING_MODES:raise ValueError('adaptive/economy/grounded checkpoint required')
    if pid not in s['lib']:raise ValueError('unknown primitive')
    key=digest(['causal-v5',digest(s),digest(c.probes()),pid,steps,replicates,panel]);cached=c.db.execute('SELECT payload FROM reports WHERE id=?',(key,)).fetchone()
    if cached:return json.loads(cached[0])
    original=clean_credit(copy.deepcopy(s));control,gone=ablate(original,pid);control=clean_credit(control);probes=c.probes();start=s['trial'];base_sem,base_eff,_,_=frontier_signatures(original,probes);base_tasks=reach_tasks(original,panel)
    results=[]
    for i in range(replicates):
        arms=[]
        for branch in (original,control):
            b=copy.deepcopy(branch);t0=time.monotonic()
            for j in range(steps):step(b,seed=int(digest([s['seed'],'causal',i,j])[:16],16),mode=s.get('mode','adaptive'))
            elapsed=time.monotonic()-t0
            sem,eff,valid,bad=frontier_signatures(b,probes,start);arms.append((sem-base_sem,eff-base_eff,valid,bad,elapsed,pid in b['lib'],{k:v for k,v in task_witnesses(b,panel,start).items() if k not in base_tasks}))
        a,b=arms
        results.append({'replicate':i,'with':len(a[0]),'without':len(b[0]),'delta':len(a[0])-len(b[0]),'only_with':len(a[0]-b[0]),'only_without':len(b[0]-a[0]),'effect_delta':len(a[1])-len(b[1]),'with_seconds':a[4],'without_seconds':b[4],'with_probe_failures':a[3],'without_probe_failures':b[3],'rediscovered_in_control':b[5],'new_tasks_with':sorted(a[6]),'new_tasks_without':sorted(b[6]),'only_with_tasks':sorted(set(a[6])-set(b[6])),'only_without_tasks':sorted(set(b[6])-set(a[6])),'witnesses_only_with':{k:v for k,v in a[6].items() if k not in b[6]},'witnesses_only_without':{k:v for k,v in b[6].items() if k not in a[6]}})
    return c.report(key,{'checkpoint':digest(s),'primitive':pid,'ablation':gone,'trials_per_arm':steps,'replicates':results,'mean_delta':mean(x['delta'] for x in results),'mean_effect_delta':mean(x['effect_delta'] for x in results),'panel_size':len(panel),'already_reachable_tasks':sorted(base_tasks),'mean_new_task_delta':mean(len(x['new_tasks_with'])-len(x['new_tasks_without']) for x in results),'positive_pairs':sum(x['delta']>0 for x in results),'estimand':'marginal availability of primitive and its dependent archive at this checkpoint, matched trial counts and RNG seeds; not permanent impossibility','warning':'Probe novelty is not economic value; matched trials are not matched CPU time. Branches may rediscover removed code. Diagnostic only; scores do not feed exploration.'})

def causal_credit(c,pid,steps=40,replicates=5):
    # Explicitly uses diagnostic probes as development data. Product holdouts are separate.
    result=causal(c,pid,steps,replicates)
    with c.db:
        c.db.execute('BEGIN IMMEDIATE');s=c.state()
        if digest(s)!=result['checkpoint']:raise ValueError('checkpoint changed during causal evaluation')
        score=max(-.9,min(2,result['mean_delta']/max(1,steps)*4))
        s.setdefault('causal_credit',{})[pid]=score
        s['events'].append({'causal_credit':pid,'score':score,'checkpoint':result['checkpoint'],'probe_role':'development; no longer independent of search'});c.save(s)
    return {'credit':score,'causal':result,'warning':'Diagnostic probes now inform search. Do not treat subsequent probe results as independent validation.'}

def find_resources(c,limit=60):
    s=c.state();lib=s['lib'];probes=c.probes();byroot=collections.defaultdict(list);report=[]
    for t in s['trials']:
        if not t.get('novel'):continue
        w=s['worlds'][t['world']]
        if len(byroot[w['root']])>=limit:continue
        root=s['worlds'][w['root']];out=[replay_program(w,t['program'],x,lib) for x in root['train']];byroot[w['root']].append((t,w,out))
    # Equal measured primary property across training, different secondary property.
    for root,rows in sorted(byroot.items()):
        for invariant in ('kind','size','json_bytes','distinct'):
            buckets=collections.defaultdict(list)
            for t,w,out in rows:buckets[dump([observe(x)[invariant] for x in out])].append((t,w,out))
            candidates=[]
            for group in buckets.values():
                if len(group)<2:continue
                for target in ('size','json_bytes','distinct'):
                    if target==invariant:continue
                    lo=min(group,key=lambda v:mean(observe(x)[target] for x in v[2]));hi=max(group,key=lambda v:mean(observe(x)[target] for x in v[2]));gain=mean(observe(x)[target]-observe(y)[target] for x,y in zip(hi[2],lo[2]))
                    if gain>0:candidates.append((gain,lo,hi,target))
            if not candidates:continue
            gain,lo,hi,target=max(candidates,key=lambda x:x[0]);item={'root':root,'invariant':invariant,'target':target,'lower_trial':lo[0]['trial'],'upper_trial':hi[0]['trial'],'training_gain':gain,'verified':False}
            try:
                a,b=[[replay_program(w,t['program'],x,lib) for x in probes[root]['probe']] for t,w,_ in (lo,hi)];eq=all(observe(x)[invariant]==observe(y)[invariant] for x,y in zip(a,b));delta=mean(observe(y)[target]-observe(x)[target] for x,y in zip(a,b));item.update(probe_invariant=eq,probe_gain=delta,verified=eq and delta>0)
            except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as e:item['error']=str(e)
            report.append(item)
    return c.report(digest(['resources-v5',digest(s),digest(probes),limit]),{'candidates':report,'passed':sum(x['verified'] for x in report),'warning':'Measured equivalence only; equal size/kind is not proof of equal usefulness, safety, energy or cost.'})

def transplant(c,source):
    """Test candidate programs from a different universe against compatible target inputs."""
    source_probes=source.probes();source=source.state();accepted=[];rejected=[]
    with c.db:
        c.db.execute('BEGIN IMMEDIATE');s=c.state();lib=s['lib']
        for pid,v in dependency_order(source['lib']):
            if pid in lib:continue
            worlds=[w for w in s['worlds'].values() if w['kind']==v['input_kind']]
            if not worlds or not refs(v['program'])<=set(lib):rejected.append(pid);continue
            valid=False
            for w in worlds:
                try:
                    out=[execute(v['program'],x,lib) for x in w['train']]
                    valid=len({dump(x) for x in out})>1 and out!=w['train'] and all(kind(x)==v['output_kind'] for x in out)
                    if valid:break
                except (ValueError,TypeError,KeyError,OverflowError,RecursionError):pass
            if valid:lib[pid]={**v,'dependencies':sorted(refs(v['program'])),'born':0,'transferred':True};accepted.append(pid)
            else:rejected.append(pid)
        if accepted:
            exposure={digest(x) for w in source['worlds'].values() for x in w['train']}
            exposure|={digest(x) for v in source_probes.values() for x in v['probe']}
            s['exposure_hashes']=sorted(set(s.get('exposure_hashes',[]))|set(source.get('exposure_hashes',[]))|exposure)
        s['events'].append({'transfer':accepted,'rejected':rejected});c.save(s)
    return {'accepted':accepted,'rejected':rejected,'warning':'Calibration admission, not proof of useful cross-domain generalization.'}

def compose_world(w,p):
    # Build a single root-to-output program with input substitution.
    def subst(q,prev):return prev if q==IDENT else [q[0],*(subst(v,prev) for v in q[1:])]
    out=IDENT
    for q in w['recipe']+[p]:
        size(q);out=subst(q,out);size(out)
    return out

def source_card(card,base):
    """Verify quote against a bounded local source snapshot; never execute source text."""
    from urllib.parse import urlsplit
    from .market import extract
    url=urlsplit(card['url']);q=card['quote'];p=(base/card['snapshot']).resolve()
    if url.scheme not in ('http','https') or not url.hostname or url.username or url.password:raise ValueError('source URL')
    if not p.is_relative_to(base) or p.stat().st_size>250000 or not isinstance(q,str) or not 8<=len(q)<=1000:raise ValueError('source bounds')
    raw=p.read_bytes()
    if q not in extract(raw,card.get('content_type','text/plain')):raise ValueError('quote missing')
    return {'url':card['url'],'quote':q,'sha256':hashlib.sha256(raw).hexdigest(),'status':'operator snapshot; origin and demand unverified'}

def score_program(p,examples,lib):
    correct=0
    for e in examples:
        try:correct+=dump(execute(p,e['input'],lib))==dump(e['output'])
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):pass
    return correct


def dependency_order(lib):
    """Topological order also works after transferred primitives all have born=0."""
    pending=dict(lib);done=set()
    while pending:
        ready=sorted(k for k,v in pending.items() if refs(v['program'])<=done)
        if not ready:raise ValueError('cyclic or missing primitive dependency')
        for k in ready:
            v=pending.pop(k);done.add(k);yield k,v


def market_match(c,manifest,outdir):
    """Reserve every holdout input across the whole preregistered batch, before scoring.

    Sharing inputs between tasks in one batch is allowed. Renaming a task, changing
    a subset, or evolving the archive cannot make consumed inputs independent again.
    This ledger is local to this database, not an adversarial security boundary.
    """
    path=Path(manifest).resolve();m=json.loads(path.read_text(encoding='utf-8'))
    s=c.state();demands=m.get('demands')
    if not isinstance(demands,list) or not 1<=len(demands)<=30:raise ValueError('demand budget')
    names=set();holdouts=set();training=set()
    observed={digest(x) for w in s['worlds'].values() for x in w['train']}
    observed|={digest(x) for v in c.probes().values() for x in v['probe']}
    observed|=set(s.get('exposure_hashes',[]))
    for d in demands:
        name=d['id'];root=d['root']
        reserved={'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(10)],*[f'LPT{i}' for i in range(10)]}
        if not isinstance(name,str) or not name or len(name)>80 or not name.isascii() or not all(x.isalnum() or x in '-_' for x in name) or name.upper() in reserved or name.casefold() in names:raise ValueError('unique portable demand id required')
        names.add(name.casefold())
        if root not in s['worlds'] or s['worlds'][root]['depth']!=0:raise ValueError('unknown demand root')
        if not isinstance(d.get('buyer'),str):raise ValueError('buyer hypothesis required')
        splits=[]
        for split in ('train','test'):
            examples=d[split]
            if not isinstance(examples,list) or not 2<=len(examples)<=64:raise ValueError('demand examples')
            for e in examples:
                bounded(e['input']);bounded(e['output'])
                if kind(e['input'])!=s['worlds'][root]['kind']:raise ValueError('demand input type')
            keys={digest(e['input']) for e in examples}
            if len(keys)!=len(examples):raise ValueError('duplicate demand inputs')
            splits.append(keys)
        training|=splits[0];holdouts|=splits[1]
        for card in d.get('evidence',[]):source_card(card,path.parent)
        if 'baseline' in d:infer(d['baseline'],s['worlds'][root]['kind'],{});size(d['baseline'])
    if holdouts&(observed|training):raise ValueError('product holdout overlaps observed/training data')
    batch=digest(['market-v5',digest(s),m])
    with c.db:
        c.db.execute('BEGIN IMMEDIATE')
        if digest(c.state())!=digest(s):raise ValueError('checkpoint changed')
        c.db.execute('CREATE TABLE IF NOT EXISTS holdout_usage (input_hash TEXT PRIMARY KEY, batch TEXT NOT NULL)')
        for (payload,) in c.db.execute('SELECT payload FROM reports'):
            old=json.loads(payload)
            if 'test_hash' in old and old.get('format')!='market-v5':raise ValueError('legacy holdout use cannot be reconstructed; use a new campaign with fresh holdouts')
        used=dict(c.db.execute('SELECT input_hash,batch FROM holdout_usage'))
        if training&used.keys() or any(k in used and used[k]!=batch for k in holdouts):raise ValueError('product holdout already used; supply genuinely new test inputs')
        c.db.executemany('INSERT OR IGNORE INTO holdout_usage VALUES (?,?)',[(k,batch) for k in sorted(holdouts)])
    # All selections are deterministic from the pinned state and complete manifest.
    # Holdout reservations survive output/packaging failure; no repeated peeking.
    return _market_match(c,path,outdir,m,s)

def _market_match(c,manifest,outdir,m,s):
    """Demand cards are executable examples, not just keywords. Search existing discoveries only.
    The training cases select candidates; the independent product examples are read only after selection.
    No contact, deployment, or financial actions. Source provenance does not prove demand.
    """
    path=Path(manifest).resolve();lib=s['lib'];base=path.parent;out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
    if not isinstance(m['demands'],list) or not 1<=len(m['demands'])<=30:raise ValueError('demand budget')
    results=[]
    for d in m['demands']:
        train=d['train'];test=d['test'];name=d['id'];root=d['root']
        if not isinstance(name,str) or not name or len(name)>80 or not all(a.isalnum() or a in '-_' for a in name):raise ValueError('demand id')
        if not 2<=len(train)<=64 or not 2<=len(test)<=64:raise ValueError('demand examples')
        for e in train+test:bounded(e['input']);bounded(e['output'])
        if {digest(e['input']) for e in train}&{digest(e['input']) for e in test}:raise ValueError('product split overlap')
        # Enforce demand test disjoint from exploration inputs and diagnostic probes.
        observed={digest(x) for w in s['worlds'].values() for x in w['train']}
        observed|={digest(x) for v in c.probes().values() for x in v['probe']}
        if observed&{digest(e['input']) for e in test}:raise ValueError('product test overlaps discovery data')
        evid=[source_card(card,base) for card in d.get('evidence',[])]
        candidates={}
        for t in s['trials']:
            w=s['worlds'][t['world']]
            if not t.get('novel') or w['root']!=root:continue
            try:
                p=compose_world(w,t['program']);infer(p,kind(train[0]['input']),lib)
                if size(p)<=MAX_NODES:candidates[digest(p)]=p
            except (ValueError,TypeError,RecursionError):continue
        # Fair comparison with identity and all compatible one-step base operators.
        k=kind(train[0]['input']);baseline=[IDENT]+[[op,IDENT] for op,(ins,_,_) in OPS.items() if len(ins)==1 and ins[0] in ('*',k)]
        if 'baseline' in d:baseline.append(d['baseline'])
        best_base=max(baseline,key=lambda p:(score_program(p,train,{}),-size(p),dump(p)))
        chosen=max(candidates.values(),key=lambda p:(score_program(p,train,lib),-size(p),dump(p)),default=None)
        report={'id':name,'buyer_hypothesis':d['buyer'],'candidate_count':len(candidates),'source_evidence':evid,'commercial_status':'UNVALIDATED','baseline_scope':'best training-selected identity/one-step base or operator-supplied baseline; not exhaustive competition','pilot':'Request buyer-authorized cases and compare existing workflow cost, reliability and willingness to pay. Human approval required.'}
        if chosen is None:report['status']='no candidate';results.append(report);continue
        train_score=score_program(chosen,train,lib);frozen={'format':'market-v5','checkpoint':digest(s),'program':chosen,'baseline':best_base,'train_score':train_score,'test_hash':digest(test)}
        # Pin the selection before testing. Repeat reports are immutable for this checkpoint/card.
        key=digest(['market-freeze-v5',digest(m),name,root,sorted(digest(e['input']) for e in test)]);prior=c.report(key,frozen)
        if prior!=frozen:raise ValueError('product holdout already used with a different selection; supply genuinely new test inputs')
        a=score_program(chosen,test,lib);b=score_program(best_base,test,{})
        report.update(train_correct=train_score,train_total=len(train),test_correct=a,test_total=len(test),baseline_test_correct=b,technical_gate=train_score==len(train) and a==len(test),better_than_baseline=a>b,program=chosen,technical_status='finite technical test passed; not commercial validation' if train_score==len(train) and a==len(test) else 'failed technical gate; research demonstration only')
        # Export a generic runnable artifact, not a bespoke codec template. Package only transitive library dependencies.
        deps=set(refs(chosen));front=list(deps)
        while front:
            for dep in lib[front.pop()]['dependencies']:
                if dep not in deps:deps.add(dep);front.append(dep)
        pdir=out/name;pdir.mkdir(exist_ok=True);recipe={'program':chosen,'library':{p:lib[p] for p in sorted(deps)},'input_kind':k}
        (pdir/'recipe.json').write_text(json.dumps(recipe,indent=2));(pdir/'certificate.json').write_text(json.dumps(report,indent=2));(pdir/'cosmos.py').write_bytes(Path(__file__).read_bytes())
        (pdir/'product.py').write_text("import json,sys\nfrom pathlib import Path\nfrom cosmos import execute\nr=json.loads(Path(__file__).with_name('recipe.json').read_text())\nprint(json.dumps(execute(r['program'],json.load(sys.stdin),r['library']),ensure_ascii=False))\n")
        report['prototype']=str(pdir);results.append(report)
    result={'products':results,'warning':'Product correctness on finite examples is not a business, competitive moat, or verified willingness to pay.'};(out/'portfolio.json').write_text(json.dumps(result,indent=2));return result

def operator_words(p,lib,visited=None):
    visited=set() if visited is None else visited;out=set()
    if p==IDENT:return out
    op=p[0]
    if op in lib and op not in visited:
        visited.add(op);out|=operator_words(lib[op]['program'],lib,visited)
    elif op in OPS:out.add(op)
    for child in p[1:]:out|=operator_words(child,lib,visited)
    return out

def investigation_plan(s,limit=8):
    """Derive read-only investigations from discovered executable capabilities, not a fixed industry map."""
    if not 1<=limit<=30:raise ValueError('query budget')
    seen=set();plan=[];lib=s['lib']
    # Prefer structurally meaningful combinations and retain variety across type transitions.
    candidates=sorted(lib.items(),key=lambda x:(-len(operator_words(x[1]['program'],lib)),x[1]['born'],x[0]))
    for pid,v in candidates:
        terms=sorted(operator_words(v['program'],lib));key=(tuple(terms),v['input_kind'],v['output_kind'])
        if not terms or key in seen:continue
        seen.add(key)
        terms=terms[:3];query=' '.join(terms)+' is:issue is:open'
        plan.append({'primitive':pid,'input_kind':v['input_kind'],'output_kind':v['output_kind'],'operators':terms,'query':query,'status':'unverified search hypothesis'})
        if len(plan)>=limit:break
    return plan

def investigate(c,manifest=None,allow_network=False,limit=8):
    """Separate commercial observation from search. Evidence text is inert, not executable.
    Live public GitHub search is explicitly opt-in. A matching issue is a lead, not demand.
    """
    import re,urllib.parse,urllib.error
    from .market import fetch
    s=c.state();plan=investigation_plan(s,limit);sources=[];errors=[]
    if manifest:
        m=Path(manifest).resolve();rows=json.loads(m.read_text())['sources']
        if not isinstance(rows,list) or len(rows)>30:raise ValueError('source budget')
        for card in rows:
            try:sources.append(source_card(card,m.parent))
            except (ValueError,OSError,KeyError,TypeError) as e:errors.append(str(e))
    if allow_network:
        for q in plan[:5]:
            url='https://api.github.com/search/issues?'+urllib.parse.urlencode({'q':q['query'],'per_page':5})
            try:
                raw,_=fetch(url,{'api.github.com'});items=json.loads(raw)['items']
                for item in items[:5]:
                    title=item.get('title','');href=item.get('html_url','');u=urllib.parse.urlsplit(href)
                    if not title or u.scheme!='https' or u.hostname!='github.com' or len(title)>1000:continue
                    sources.append({'url':href,'quote':title,'sha256':hashlib.sha256(raw).hexdigest(),'status':'public API result; demand unverified','primitive_hint':q['primitive']})
            except (ValueError,OSError,KeyError,TypeError,urllib.error.URLError) as e:errors.append(str(e))
    matches=[]
    for q in plan:
        words=set(q['operators'])
        for source in sources:
            overlap=words&set(re.findall(r'[a-z]+',source['quote'].lower()))
            if overlap or source.get('primitive_hint')==q['primitive']:
                matches.append({'primitive':q['primitive'],'query':q['query'],'source':source,'term_overlap':sorted(overlap),'status':'unverified lead','next_step':'Obtain buyer-authorized input/output examples and a current alternative; validate with market command. No outreach or payment authorized.'})
    result={'plan':plan,'leads':matches,'sources':sources,'errors':errors,'network_requested':allow_network,'warning':'Lexical matches and public issue titles are not verified willingness to pay. No model or source may choose the independent product holdout.'}
    return c.report(digest(['investigate',digest(s),result]),result)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='cosmos.sqlite');sp=p.add_subparsers(dest='cmd',required=True)
    a=sp.add_parser('init');a.add_argument('--seed',type=int);a.add_argument('--cases')
    a=sp.add_parser('run');a.add_argument('--steps',type=int,default=100);a.add_argument('--seconds',type=float,default=60);a.add_argument('--mode',choices=list(MODES),default='adaptive');a.add_argument('--causal-every',type=int,default=0);a.add_argument('--causal-steps',type=int,default=20);a.add_argument('--causal-replicates',type=int,default=3)
    sp.add_parser('status');a=sp.add_parser('export');a.add_argument('out');a=sp.add_parser('causal');a.add_argument('primitive');a.add_argument('--steps',type=int,default=40);a.add_argument('--replicates',type=int,default=5);a.add_argument('--panel');a.add_argument('--apply-credit',action='store_true')
    sp.add_parser('resources');a=sp.add_parser('submit');a.add_argument('proposal');a=sp.add_parser('transfer');a.add_argument('source');a=sp.add_parser('market');a.add_argument('manifest');a.add_argument('outdir');a=sp.add_parser('investigate');a.add_argument('--manifest');a.add_argument('--allow-network',action='store_true');a.add_argument('--limit',type=int,default=8)
    a=p.parse_args(argv)
    if a.cmd=='init':c=Cosmos.init(a.db,json.loads(Path(a.cases).read_text()) if a.cases else None,a.seed);result=status(c.state());c.close()
    else:
        c=Cosmos(a.db)
        try:
            if a.cmd=='run':
                if a.steps<1 or not math.isfinite(a.seconds) or a.seconds<=0 or a.causal_every<0 or (a.causal_every and a.mode not in LEARNING_MODES):raise ValueError('budget/mode')
                if a.causal_every and (not 1<=a.causal_steps<=500 or not 1<=a.causal_replicates<=20):raise ValueError('causal budget')
                start=time.monotonic();done=0;events=[]
                try:
                    for i in range(a.steps):
                        if time.monotonic()-start>=a.seconds:break
                        c.step(a.mode);done+=1
                        if a.causal_every and c.state()['trial']%a.causal_every==0 and time.monotonic()-start<a.seconds:
                            s=c.state();untested=[pid for pid in sorted(s['lib']) if pid not in s.get('causal_credit',{})]
                            if untested:
                                pid=max(untested,key=lambda p:(len(dependency_closure(s['lib'],[p])),p));r=causal_credit(c,pid,a.causal_steps,a.causal_replicates);events.append({'primitive':pid,'credit':r['credit']})
                except KeyboardInterrupt:pass
                result={'executed':done,'status':status(c.state()),'causal_events':events,'note':'Time limit checked between trials/causal blocks, not a hard deadline.'}
            elif a.cmd=='status':result=status(c.state())
            elif a.cmd=='export':Path(a.out).write_text(json.dumps(c.state(),indent=2));result={'exported':a.out}
            elif a.cmd=='submit':c.submit(json.loads(Path(a.proposal).read_text()));result={'queued':True}
            elif a.cmd=='causal':
                if a.apply_credit and a.panel:raise ValueError('functional panel is diagnostic only')
                result=causal_credit(c,a.primitive,a.steps,a.replicates) if a.apply_credit else causal(c,a.primitive,a.steps,a.replicates,json.loads(Path(a.panel).read_text()) if a.panel else None)
            elif a.cmd=='resources':result=find_resources(c)
            elif a.cmd=='market':result=market_match(c,a.manifest,a.outdir)
            elif a.cmd=='investigate':result=investigate(c,a.manifest,a.allow_network,a.limit)
            elif a.cmd=='transfer':
                b=Cosmos(a.source)
                try:result=transplant(c,b)
                finally:b.close()
        finally:c.close()
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__':main()
