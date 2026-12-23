"""Immutable, bounded, parameterized learned macros. No generated Python execution."""
import hashlib,json
from . import dsl

def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def ident(x): return 'p_'+hashlib.sha256(canonical(x).encode()).hexdigest()[:20]

def abstract(expr):
    fields=[]
    def walk(x):
        if isinstance(x,str):
            if x not in fields: fields.append(x)
            return '$'+str(fields.index(x))
        if isinstance(x,list): return [x[0],*[walk(a) for a in x[1:]]]
        return x
    return walk(expr),fields

class Library:
    def __init__(self,db,enabled=True): self.db=db; self.enabled=enabled; self.refresh()
    def refresh(self):
        self.items={r['name']:json.loads(r['payload']) for r in self.db.execute('SELECT name,payload FROM primitives ORDER BY born,name')}
        self.arity={**dsl.ARITY,**{k:v['arity'] for k,v in self.items.items()}}
    def expand(self,expr,fields):
        dsl.check(expr,fields,arity=self.arity)
        fuel=4096
        def visit(x,env,depth):
            nonlocal fuel
            fuel-=1
            if fuel<0 or depth>64: raise ValueError('expanded program budget exceeded')
            if isinstance(x,str): return env.get(x,x)
            if not isinstance(x,list): return x
            args=[visit(a,env,depth+1) for a in x[1:]]
            if x[0] in dsl.ARITY: return [x[0],*args]
            return visit(self.items[x[0]]['body'],{'$'+str(i):a for i,a in enumerate(args)},depth+1)
        out=visit(expr,{},0)
        # Expansion duplicates already-expanded arguments, so check the final tree too.
        def size(x,depth=0):
            if depth>40: raise ValueError('expanded depth exceeded')
            n=1+sum(size(a,depth+1) for a in x[1:]) if isinstance(x,list) else 1
            if n>512: raise ValueError('expanded size exceeded')
            return n
        size(out); return out
    def mutate(self,r,fields,parent=None,other=None):
        for _ in range(10):
            x,mode=dsl.mutate(r,fields,parent,other,arity=self.arity)
            try: self.expand(x,fields); return x,mode
            except ValueError: pass
        return r.choice(list(fields)),'fallback'
    def promote(self,expr,fields,cases,trial,role,provenance=None):
        if not self.enabled or not isinstance(expr,list): return None
        body,binding=abstract(expr)
        if not binding or len(binding)>4: return None
        key=ident([body,len(binding)])
        if key in self.items: return None
        expanded=self.expand(expr,fields)
        if sum(1 for _ in dsl.paths(expanded))<4: return None
        # Calibration is not final holdout. Require nontrivial behavior in multiple independent cases.
        def fingerprint(program):
            sig=[]; varying=0
            for c in cases:
                rows=c.normalized; sample=[rows[i] for i in sorted(set([0,len(rows)//4,len(rows)//2,3*len(rows)//4,len(rows)-1]))]
                vals=[dsl.calc(program,row) for row in sample]; lo=min(vals); hi=max(vals)
                if hi-lo>1e-8: varying+=1
                sig.extend(round(4*(v-lo)/(hi-lo)) if hi-lo>1e-8 else 0 for v in vals)
            inverse=[4-x for x in sig]; return min(sig,inverse),varying
        sig,varying=fingerprint(expanded)
        if varying<min(2,len(cases)): return None
        if any(fingerprint(f)[0]==sig for f in fields): return None
        # Prevent archive inflation through equivalent observed effects (conservative, sample-based).
        if any(v['signature']==sig for v in self.items.values()): return None
        payload={'body':body,'arity':len(binding),'binding':binding,'role':role,'source_trial':trial,'signature':sig,'calibration_varying_cases':varying,'dependencies':sorted({dsl.at(body,p)[0] for p in dsl.paths(body) if isinstance(dsl.at(body,p),list) and dsl.at(body,p)[0] in self.items})}
        if provenance is not None: payload['provenance']=provenance
        self.items[key]=payload; self.arity[key]=len(binding)
        try:
            call=[key,*binding]; compiled=self.expand(call,fields)
            if compiled!=expanded: raise ValueError('macro changed semantics')
        except ValueError:
            del self.items[key]; del self.arity[key]; return None
        self.db.execute('INSERT INTO primitives VALUES (?,?,?)',(key,trial,canonical(payload)))
        return key

    def bundle(self):
        return {'format':'exnihilo-library-v2','primitives':[{'name':r['name'],'payload':json.loads(r['payload'])} for r in self.db.execute('SELECT name,payload FROM primitives ORDER BY born,rowid')]}
    def transplant(self,bundle,fields,cases,r):
        """Rebind parameterized programs into a new domain; reject unverified imports."""
        if not self.enabled or not isinstance(bundle,dict) or bundle.get('format')!='exnihilo-library-v2' or not isinstance(bundle.get('primitives'),list) or len(bundle['primitives'])>4096: raise ValueError('invalid library bundle')
        outcomes=[]
        for entry in bundle['primitives']:
            name=entry['name']; src=entry['payload']; body=src['body']; arity=src['arity']
            if type(arity)!=int or not 1<=arity<=4 or name!=ident([body,arity]): raise ValueError('invalid primitive identity')
            if arity>len(fields): outcomes.append({'name':name,'status':'insufficient target fields'}); continue
            try: dsl.check(body,['$'+str(i) for i in range(arity)],arity=self.arity)
            except ValueError: outcomes.append({'name':name,'status':'missing dependency or invalid body'}); continue
            # Bound cost without materializing permutations on large schemas.
            bindings=[tuple(r.sample(list(fields),arity)) for _ in range(24)]
            accepted=False
            for binding in dict.fromkeys(bindings):
                def bind(x):
                    if isinstance(x,str): return binding[int(x[1:])]
                    if isinstance(x,list): return [x[0],*[bind(a) for a in x[1:]]]
                    return x
                expr=bind(body)
                if ident([abstract(expr)[0],arity])!=name: raise ValueError('noncanonical parameters')
                try: result=self.promote(expr,fields,cases,0,'transplant',{'source_name':name,'source_trial':src.get('source_trial'),'source_role':src.get('role')})
                except ValueError: result=None
                if result:
                    accepted=True; outcomes.append({'name':name,'status':'accepted','binding':binding}); break
            if not accepted: outcomes.append({'name':name,'status':'no distinct calibrated effect'})
        return outcomes
