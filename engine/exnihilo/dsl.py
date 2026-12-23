"""Bounded expression language. No Python evaluation, imports or I/O."""
import math
import random

ARITY = {'add':2,'sub':2,'mul':2,'div':2,'min':2,'max':2,'abs':1,'neg':1}
MAX_NODES=31
MAX_DEPTH=6

def check(x, fields, depth=1, arity=None):
    arity=ARITY if arity is None else arity
    if depth>MAX_DEPTH: raise ValueError('expression too deep')
    if type(x) in (int,float):
        if abs(x)>16 or not math.isfinite(x): raise ValueError('invalid constant')
        return 1
    if isinstance(x,str):
        if x not in fields: raise ValueError(f'unknown field: {x}')
        return 1
    if not isinstance(x,list) or not x or not isinstance(x[0],str) or x[0] not in arity or len(x)!=arity[x[0]]+1:
        raise ValueError('invalid operator')
    n=1+sum(check(a,fields,depth+1,arity) for a in x[1:])
    if n>MAX_NODES: raise ValueError('expression too large')
    return n

def calc(x,row):
    if isinstance(x,str): return row[x]
    if not isinstance(x,list): return float(x)
    op=x[0]; a=calc(x[1],row); b=calc(x[2],row) if len(x)==3 else 0
    if op=='add': v=a+b
    elif op=='sub': v=a-b
    elif op=='mul': v=a*b
    elif op=='div': v=a/b if abs(b)>1e-8 else 0
    elif op=='min': v=min(a,b)
    elif op=='max': v=max(a,b)
    elif op=='abs': v=abs(a)
    else: v=-a
    return max(-1e6,min(1e6,v))

def paths(x,p=()):
    yield p
    if isinstance(x,list):
        for i in range(1,len(x)): yield from paths(x[i],p+(i,))

def at(x,p):
    for i in p: x=x[i]
    return x

def replace(x,p,v):
    if not p: return v
    out=list(x); out[p[0]]=replace(out[p[0]],p[1:],v); return out

def random_expr(r,fields,depth=3,arity=None):
    arity=ARITY if arity is None else arity
    if depth<=1 or r.random()<.42:
        return r.choice(list(fields)) if r.random()<.85 else r.choice([-2,-1,0,.5,1,2])
    op=r.choice(list(arity)); return [op,*[random_expr(r,fields,depth-1,arity) for _ in range(arity[op])]]

def mutate(r,fields,parent=None,other=None,arity=None):
    arity=ARITY if arity is None else arity
    for _ in range(12):
        mode=r.choice(['random','subtree','wrap','cross','negate']) if parent is not None else 'random'
        if mode=='random': x=random_expr(r,fields,arity=arity)
        elif mode=='negate': x=['neg',parent]
        else:
            p=r.choice(list(paths(parent))); old=at(parent,p)
            if mode=='cross' and other is not None: sub=at(other,r.choice(list(paths(other))))
            elif mode=='wrap':
                op=r.choice(list(arity)); sub=[op,old,*[random_expr(r,fields,2,arity) for _ in range(arity[op]-1)]]
            else: sub=random_expr(r,fields,3,arity)
            x=replace(parent,p,sub)
        try: check(x,fields,arity=arity); return x,mode
        except ValueError: pass
    return random_expr(r,fields,2,arity),'random'
