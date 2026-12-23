"""V3: a persistent, typed byte-artifact discovery ecology.
Trusted kernel owns resource limits, holdout, external effects and contracts.
Genomes are data, never Python eval. Finite, extensible, not literally boundless.
"""
import functools, collections, hashlib, json, math, random, secrets, sqlite3, time, zlib, bz2, lzma
from pathlib import Path
from .engine import dump, digest
from . import dsl

MAX_BYTES=4096
MAX_FUEL=48
OPS=('reverse','delta','xorprev','stride','xor','add','bitrev','map')
METRICS=('zlib','runs','variation','entropy','distinct','zeros','length')
STRATEGY_FIELDS=('reward','age','novel','size','reuse')
DEFAULT_SELECTOR=['add','reward',['mul',0.1,'age']]
DEFAULT={'fresh':3,'edit':4,'cross':2,'reuse':2,'lens':1,'habitat':2,'explore':2,'credit':2,'map':1}

def sha(b): return hashlib.sha256(b).hexdigest()
def data(b):
    if not isinstance(b,bytes) or not 1<=len(b)<=MAX_BYTES: raise ValueError('artifact size')
    return b

def expression(e,x,depth=0):
    if depth>5: raise ValueError('map depth')
    if e=='x': return x
    if type(e)==int and 0<=e<=255:return e
    if not isinstance(e,list) or len(e)!=3 or e[0] not in ('add','xor','mul','and','or','shl','shr'):raise ValueError('map expression')
    a,b=(expression(t,x,depth+1) for t in e[1:]); op=e[0]
    return {'add':lambda:a+b,'xor':lambda:a^b,'mul':lambda:a*b,'and':lambda:a&b,'or':lambda:a|b,'shl':lambda:a<<(b%8),'shr':lambda:a>>(b%8)}[op]()&255

def map_table(e):
    return _map_table(dump(e))
@functools.lru_cache(maxsize=4096)
def _map_table(text):
    e=json.loads(text);t=bytes(expression(e,x) for x in range(256))
    if len(set(t))!=256:raise ValueError('not a bijection')
    return t

def inverse(t):return bytes(sorted(range(256),key=lambda i:t[i]))
def random_expr(r,depth=3):
    if depth<1 or r.random()<.30:return r.choice(['x',r.randrange(256)])
    return [r.choice(['add','xor','mul','and','or','shl','shr']),random_expr(r,depth-1),random_expr(r,depth-1)]

def transform(b,code,library,undo=False):
    data(b); fuel=MAX_FUEL
    def run(b,code,undo,depth=0):
        nonlocal fuel
        if depth>12 or not isinstance(code,list) or not 1<=len(code)<=12:raise ValueError('program shape')
        for ins in (reversed(code) if undo else code):
            fuel-=1
            if fuel<0:raise ValueError('fuel')
            if not isinstance(ins,list) or not ins or not isinstance(ins[0],str):raise ValueError('instruction')
            op=ins[0]
            if op in library:
                if len(ins)!=1:raise ValueError('macro arity')
                b=run(b,library[op]['code'],undo,depth+1);continue
            if op not in (*OPS,'table') or len(ins)!=(2 if op in ('stride','xor','add','map','table') else 1):raise ValueError('operator')
            if op=='reverse':b=b[::-1]
            elif op=='bitrev':b=b.translate(BITREV)
            elif op in ('map','table'):
                if op=='table':
                    if not isinstance(ins[1],str) or len(ins[1])!=512:raise ValueError('table encoding')
                    table=bytes.fromhex(ins[1]);
                    if len(set(table))!=256:raise ValueError('table not bijective')
                else:table=map_table(ins[1])
                b=b.translate(inverse(table) if undo else table)
            elif op in ('xor','add','stride'):
                k=ins[1]
                if type(k)!=int or not 1<=k<=255:raise ValueError('parameter')
                if op=='xor':b=bytes(x^k for x in b)
                elif op=='add':b=bytes((x+(-k if undo else k))%256 for x in b)
                else:
                    k=min(k,len(b)); order=[i for j in range(k) for i in range(j,len(b),k)]
                    if undo:
                        out=bytearray(len(b))
                        for i,j in enumerate(order):out[j]=b[i]
                        b=bytes(out)
                    else:b=bytes(b[i] for i in order)
            else:
                out=bytearray(b)
                if undo:
                    for i in range(1,len(b)):out[i]=(out[i-1]+b[i])%256 if op=='delta' else out[i-1]^b[i]
                else:
                    for i in range(1,len(b)):out[i]=(b[i]-b[i-1])%256 if op=='delta' else b[i]^b[i-1]
                b=bytes(out)
        return b
    return run(b,code,undo)
BITREV=bytes(int(f'{x:08b}'[::-1],2) for x in range(256))

def measure(b):
    c=collections.Counter(b);n=len(b)
    return dict(zlib=len(zlib.compress(b,9)),runs=1+sum(a!=c for a,c in zip(b,b[1:])),variation=sum(abs(a-c) for a,c in zip(b,b[1:])),entropy=round(-sum(v/n*math.log2(v/n) for v in c.values()),6),distinct=len(c),zeros=c[0],length=n)

def corpus(seed,n=12):
    r=random.Random(seed); out=[]
    for i in range(n):
        size=r.randrange(256,640);mode=i%4
        if mode==0:b=bytes((j*r.randrange(1,2)+i)%256 for j in range(size))
        elif mode==1:b=bytes((j//8+i+r.randrange(3))%256 for j in range(size))
        elif mode==2:b=bytes(r.randrange(256) for _ in range(size))
        else:b=bytes((j%13 if j%11 else r.randrange(256)) for j in range(size))
        out.append(b)
    return out

def init(path,seed=None,train=None,holdout=None):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():raise ValueError('database exists')
    seed=secrets.randbits(63) if seed is None else seed
    if (train is None)!=(holdout is None):raise ValueError('provide both splits')
    synthetic=train is None
    train=corpus(seed) if synthetic else [data(x) for x in train]
    holdout=corpus(seed+100003) if synthetic else [data(x) for x in holdout]
    if not 3<=len(train)<=128 or not 3<=len(holdout)<=128 or {sha(x) for x in train}&{sha(x) for x in holdout}:raise ValueError('invalid or overlapping splits')
    db=sqlite3.connect(p)
    db.executescript('''CREATE TABLE config(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE artifacts(id TEXT PRIMARY KEY,blob BLOB,origin TEXT,parent TEXT,born INT);CREATE TABLE trials(id INTEGER PRIMARY KEY,payload TEXT);CREATE TABLE primitives(id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE strategies(id TEXT PRIMARY KEY,payload TEXT,uses INT DEFAULT 0,reward REAL DEFAULT 0);CREATE TABLE behaviors(sig TEXT PRIMARY KEY,trial INT);CREATE TABLE effects(key TEXT PRIMARY KEY,trial INT,score REAL);CREATE TABLE credit(id TEXT PRIMARY KEY,uses INT DEFAULT 0,reward REAL DEFAULT 0);CREATE TABLE proposals(id INTEGER PRIMARY KEY,payload TEXT,state TEXT DEFAULT 'queued');CREATE TABLE certificates(id INTEGER PRIMARY KEY CHECK(id=1),payload TEXT);CREATE TABLE sources(id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE objectives(id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE events(id INTEGER PRIMARY KEY,payload TEXT);''')
    db.execute('INSERT INTO config VALUES (?,?)',('config',dump({'seed':seed,'synthetic':synthetic,'train':[b.hex() for b in train],'holdout':[b.hex() for b in holdout]})))
    for b in train:db.execute('INSERT OR IGNORE INTO artifacts VALUES (?,?,?,?,?)',(sha(b),b,'anchor',None,0))
    db.execute('INSERT INTO strategies(id,payload) VALUES (?,?)',('s_base',dump({'weights':DEFAULT,'selector':DEFAULT_SELECTOR,'parent':None,'born':0})))
    db.commit();db.close()

class Frontier:
    def __init__(self,path):
        if not Path(path).is_file():raise ValueError('initialize first')
        self.db=sqlite3.connect(path,timeout=30);self.db.row_factory=sqlite3.Row;self.db.execute('PRAGMA journal_mode=WAL')
        self.cfg=json.loads(self.db.execute('SELECT v FROM config WHERE k="config"').fetchone()[0]);self.train=[bytes.fromhex(x) for x in self.cfg['train']]
        self.baseline=[measure(b) for b in self.train]
    def close(self):self.db.close()
    def library(self):return {r['id']:json.loads(r['payload']) for r in self.db.execute('SELECT * FROM primitives ORDER BY id')}
    def event(self,p):self.db.execute('INSERT INTO events(payload) VALUES (?)',(dump(p),))
    def sealed(self):return bool(self.db.execute('SELECT 1 FROM certificates').fetchone())
    def submit(self,p):
        if not isinstance(p,dict) or not set(p)<= {'code','lens','strategy'} or not p:raise ValueError('proposal schema')
        lib=self.library()
        for k in ('code','lens'):
            if k in p:transform(self.train[0],p[k],lib)
        if 'strategy' in p:
            w=p['strategy']
            if not isinstance(w,dict) or set(w)!=set(DEFAULT) or any(type(v)!=int or not 1<=v<=12 for v in w.values()):raise ValueError('strategy weights')
        with self.db:
            if self.sealed():raise ValueError('sealed')
            return self.db.execute('INSERT INTO proposals(payload) VALUES (?)',(dump(p),)).lastrowid
    def step(self,mode='adaptive'):
        if mode not in ('adaptive','fixed','random'):raise ValueError('mode')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.sealed():raise ValueError('sealed; start new campaign')
            configured=self.db.execute("SELECT v FROM config WHERE k='mode'").fetchone()
            if configured and configured[0]!=mode:raise ValueError('cannot change experimental mode mid-run')
            self.db.execute("INSERT OR IGNORE INTO config VALUES ('mode',?)",(mode,))
            n=self.db.execute('SELECT COALESCE(MAX(id),0)+1 FROM trials').fetchone()[0];r=random.Random(int(digest([self.cfg['seed'],n,'frontier'])[:16],16));lib=self.library()
            strategies=list(self.db.execute('SELECT * FROM strategies ORDER BY id')); total=sum(x['uses'] for x in strategies)
            s=max(strategies,key=lambda x:(x['reward']/(1+x['uses'])+math.sqrt(2*math.log(total+2)/(x['uses']+1)),x['id'])) if mode=='adaptive' else strategies[0]
            policy=json.loads(s['payload']);w=policy['weights'] if mode=='adaptive' else DEFAULT;selector=policy.get('selector',DEFAULT_SELECTOR) if mode=='adaptive' else DEFAULT_SELECTOR
            bank=[json.loads(x[0]) for x in self.db.execute('SELECT payload FROM trials WHERE id IN (SELECT trial FROM behaviors ORDER BY trial DESC LIMIT 200) OR id IN (SELECT trial FROM effects) ORDER BY id')]
            credit={x['id']:(x['uses'],x['reward']) for x in self.db.execute('SELECT * FROM credit')}
            active=lib if mode=='adaptive' else {}
            def instruction():
                if active and r.random()<w['reuse']/(w['reuse']+6):
                    names=sorted(active);return [r.choices(names,weights=[1+w['credit']*credit.get(k,(0,0))[1]/(1+credit.get(k,(0,0))[0]) for k in names])[0]]
                op=r.choice(OPS if mode=='adaptive' else OPS[:-1]);
                if op=='map':
                    for _ in range(w['map']):
                        e=random_expr(r)
                        try:map_table(e);return ['map',e]
                        except ValueError:pass
                    return ['map',['xor',['mul','x',r.randrange(1,256,2)],r.randrange(256)]]
                return [op,r.randrange(1,17) if op=='stride' else r.randrange(1,256)] if op in ('stride','xor','add') else [op]
            parent=(r.choice(bank) if r.random()<w['explore']/(w['explore']+3) else max(r.sample(bank,min(len(bank),4)),key=lambda t:dsl.calc(selector,{'reward':t.get('reward',0),'age':(n-t['id'])/n,'novel':float(t.get('novel',False)),'size':len(t['code'])/8,'reuse':len(t.get('uses',[]))/8}))) if bank else None;other=r.choice(bank) if bank else None
            operation='fresh' if mode=='random' or not parent else r.choices(['fresh','edit','cross','lens'],weights=[w[k] for k in ('fresh','edit','cross','lens')])[0]
            code=[instruction() for _ in range(r.randrange(1,5))]
            if operation=='edit':
                code=list(parent['code']);j=r.randrange(len(code));v=r.randrange(3)
                if v==0:code[j]=instruction()
                elif v==1:code.insert(j,instruction())
                elif len(code)>1:code.pop(j)
            elif operation=='cross':code=parent['code'][:r.randrange(len(parent['code'])+1)]+other['code'][r.randrange(len(other['code'])):]
            elif operation=='lens':code=parent['lens']
            lens=[instruction()] if not other or r.random()<.5 else other['code'][:3]
            code=code[:8] or [instruction()]
            queued=self.db.execute("SELECT * FROM proposals WHERE state='queued' ORDER BY id LIMIT 1").fetchone() if mode=='adaptive' else None
            if queued:
                p=json.loads(queued['payload']);code=p.get('code',code);lens=p.get('lens',lens)
                if 'strategy' in p:
                    sw=p['strategy'];sid='s_'+digest(sw)[:20];self.db.execute('INSERT OR IGNORE INTO strategies(id,payload) VALUES (?,?)',(sid,dump({'weights':sw,'selector':selector,'parent':s['id'],'born':n})))
                self.db.execute("UPDATE proposals SET state='consumed' WHERE id=?",(queued['id'],))
            try:
                outputs=[transform(b,code,active) for b in self.train];lensout=[transform(b,lens,active) for b in outputs];lensbase=[transform(b,lens,active) for b in self.train]
                if any(transform(o,code,active,True)!=b for b,o in zip(self.train,outputs)):raise ValueError('roundtrip')
            except ValueError as exc:
                self.db.execute('INSERT INTO trials VALUES (?,?)',(n,dump({'id':n,'code':code,'lens':lens,'error':str(exc),'strategy':s['id']})));self.db.execute('UPDATE strategies SET uses=uses+1 WHERE id=?',(s['id'],));return {'id':n,'error':str(exc)}
            sig=digest([sha(b) for b in outputs]);novel=bool(self.db.execute('INSERT OR IGNORE INTO behaviors VALUES (?,?)',(sig,n)).rowcount)
            ms=[measure(b) for b in outputs];effects={k:sum(m[k]-base[k] for m,base in zip(ms,self.baseline))/len(ms) for k in METRICS}
            lens_effects={k:sum(measure(b)[k]-m[k] for b,m in zip(lensout,[measure(x) for x in lensbase]))/len(ms) for k in METRICS}
            wins=0
            for role,metrics in [('action',effects),('observer',lens_effects)]:
                for k,v in metrics.items():
                    if not v:continue
                    key=role+':'+k+('+' if v>0 else '-')
                    wins+=self.db.execute('INSERT INTO effects VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET trial=excluded.trial,score=excluded.score WHERE excluded.score>effects.score',(key,n,abs(v))).rowcount
            # Discover new measurable objectives as functions of raw observations.
            if mode=='adaptive' and novel:
                k=max(METRICS,key=lambda k:abs(lens_effects[k])/(1+abs(effects[k])))
                if lens_effects[k]:
                    oid='o_'+digest([lens,k])[:20];self.db.execute('INSERT OR IGNORE INTO objectives VALUES (?,?)',(oid,dump({'lens':lens,'metric':k,'born':n,'trial':n,'train_delta':lens_effects[k]})))
            # World-generating adapter is itself an executable genome; its output becomes new input.
            hrows=list(self.db.execute('SELECT * FROM artifacts ORDER BY id'));h=r.choice(hrows if r.random()<w['habitat']/(w['habitat']+2) else [x for x in hrows if x['origin']=='anchor']);spawn=0
            adapter=code if r.random()<.5 else lens
            try:
                hb=transform(h['blob'],adapter,active)
                spawn=self.db.execute('INSERT OR IGNORE INTO artifacts VALUES (?,?,?,?,?)',(sha(hb),hb,'derived',h['id'],n)).rowcount
            except ValueError:pass
            # Admit novel composed capabilities without requiring a commercial use. No holdout feedback.
            promoted=None
            if mode=='adaptive' and novel and (len(code)>1 or code[0][0]=='map') and any(a!=b for a,b in zip(outputs,self.train)):
                pid='p_'+digest(code)[:20]
                if pid not in lib and all(x['sig']!=sig for x in lib.values()):
                    deps=sorted({i[0] for i in code if i[0] in lib});record={'code':code,'sig':sig,'dependencies':deps,'born':n,'contract':'empirical length-preserving reversible transformation'}
                    try:
                        if all(transform(b,[[pid]],{**lib,pid:record})==o for b,o in zip(self.train,outputs)):
                            self.db.execute('INSERT INTO primitives VALUES (?,?)',(pid,dump(record)));promoted=pid
                    except ValueError:pass
            used={i[0] for i in code+lens if i[0] in lib};front=list(used)
            while front:
                for d in lib[front.pop()]['dependencies']:
                    if d not in used:used.add(d);front.append(d)
            reward=float(novel)+.1*min(wins,5)+.2*spawn
            for pid in sorted(used):
                self.db.execute('INSERT INTO credit VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET uses=uses+1,reward=reward+excluded.reward',(pid,1,reward))
                # Delayed credit goes to the strategy responsible for the ancestor's discovery.
                born=lib[pid]['born'];row=self.db.execute('SELECT payload FROM trials WHERE id=?',(born,)).fetchone()
                if row:self.db.execute('UPDATE strategies SET reward=reward+? WHERE id=?',(.05*reward,json.loads(row[0])['strategy']))
            self.db.execute('UPDATE strategies SET uses=uses+1,reward=reward+? WHERE id=?',(reward,s['id']))
            if mode=='adaptive' and n%12==0:
                child=dict(w);k=r.choice(sorted(child));child[k]=max(1,min(12,child[k]+r.choice([-2,-1,1,2])));other_selector=json.loads(r.choice(strategies)['payload']).get('selector',DEFAULT_SELECTOR);new_selector,_=dsl.mutate(r,STRATEGY_FIELDS,selector,other_selector);sid='s_'+digest([child,new_selector])[:20]
                self.db.execute('INSERT OR IGNORE INTO strategies(id,payload) VALUES (?,?)',(sid,dump({'weights':child,'selector':new_selector,'parent':s['id'],'born':n})))
            entry={'id':n,'code':code,'lens':lens,'adapter':adapter,'world_parent':h['id'],'world_created':bool(spawn),'signature':sig,'novel':novel,'effects':effects,'lens_effects':lens_effects,'strategy':s['id'],'operation':operation,'parents':[x['id'] for x in (parent,other) if x],'uses':sorted(used),'promoted':promoted,'reward':reward}
            self.db.execute('INSERT INTO trials VALUES (?,?)',(n,dump(entry)));return entry
    def transplant(self,source):
        """Rebind a source library to this world's input contract; check actual target behavior."""
        incoming=source.library();accepted=[];rejected=[]
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.sealed():raise ValueError('sealed')
            lib=self.library()
            for k,v in sorted(incoming.items(),key=lambda x:(x[1]['born'],x[0])):
                if k in lib:continue
                if any(d not in lib for d in v['dependencies']):rejected.append({'id':k,'reason':'missing dependency'});continue
                try:
                    out=[transform(b,v['code'],lib) for b in self.train];sig=digest([sha(b) for b in out])
                    if sig in {x['sig'] for x in lib.values()} or all(a==b for a,b in zip(out,self.train)):raise ValueError('duplicate or identity')
                    if any(transform(o,v['code'],lib,True)!=b for b,o in zip(self.train,out)):raise ValueError('roundtrip')
                    rec={**v,'sig':sig,'origin_born':v['born'],'born':0,'transferred':True};lib[k]=rec;self.db.execute('INSERT INTO primitives VALUES (?,?)',(k,dump(rec)));accepted.append(k)
                except ValueError as exc:rejected.append({'id':k,'reason':str(exc)})
            self.event({'type':'transplant','accepted':accepted,'rejected':rejected})
        return {'accepted':accepted,'rejected':rejected,'warning':'Target calibration only, not independent usefulness.'}
    def status(self):
        cnt=lambda t:self.db.execute('SELECT count(*) FROM '+t).fetchone()[0]
        return {'synthetic':self.cfg['synthetic'],'sealed':self.sealed(),'trials':cnt('trials'),'behaviors':cnt('behaviors'),'primitives':cnt('primitives'),'nested_primitives':sum(bool(x['dependencies']) for x in self.library().values()),'habitats':cnt('artifacts'),'strategies':cnt('strategies'),'effect_niches':cnt('effects'),'sources':cnt('sources'),'objectives':cnt('objectives'),'failures':self.db.execute("SELECT count(*) FROM trials WHERE json_type(payload,'$.error') IS NOT NULL").fetchone()[0]}
    def export(self):return {'status':self.status(),'primitives':self.library(),'strategies':[{'id':x['id'],**json.loads(x['payload']),'uses':x['uses'],'reward':x['reward']} for x in self.db.execute('SELECT * FROM strategies ORDER BY id')],'trials':[json.loads(x[0]) for x in self.db.execute('SELECT payload FROM trials ORDER BY id')],'objectives':[{'id':x['id'],**json.loads(x['payload'])} for x in self.db.execute('SELECT * FROM objectives ORDER BY id')],'sources':[json.loads(x[0]) for x in self.db.execute('SELECT payload FROM sources ORDER BY id')]}
    def freeze(self):
        """One-shot external gate. Persist selected experiments before reading holdout. Never feeds evolution."""
        with self.db:
            self.db.execute('BEGIN IMMEDIATE');existing=self.db.execute('SELECT payload FROM certificates').fetchone()
            if existing:return json.loads(existing[0])
            lib=self.library();rows=[json.loads(x[0]) for x in self.db.execute('SELECT payload FROM trials WHERE id IN (SELECT trial FROM effects WHERE key LIKE "action:%") ORDER BY id')]
            if not rows:raise ValueError('no experiments')
            # Select direction specialists, plus potential compression business; all choices training-only.
            selected=[]
            for k in METRICS:
                if k=='length':continue
                for sign in (-1,1):
                    x=max(rows,key=lambda t:sign*t['effects'][k]);v=sign*x['effects'][k]
                    if v>0:selected.append({'metric':k,'direction':sign,'trial':x['id'],'code':x['code'],'training_gain':v})
            holdout=[bytes.fromhex(x) for x in self.cfg['holdout']];reports=[]
            for c in selected:
                try:
                    outputs=[transform(b,c['code'],lib) for b in holdout];roundtrip=all(transform(o,c['code'],lib,True)==b for b,o in zip(holdout,outputs));gain=[c['direction']*(measure(o)[c['metric']]-measure(b)[c['metric']]) for b,o in zip(holdout,outputs)]
                    # Product codec overhead included, compare to zlib/bzip2/lzma; metadata is shipped with each encoded object.
                    from .product import encode,decode
                    blobs=[encode(b,c['code'],lib) for b in holdout];roundtrip=roundtrip and all(decode(blob)==b for blob,b in zip(blobs,holdout));encoded=sum(map(len,blobs));base=sum(min(len(zlib.compress(b,9)),len(bz2.compress(b)),len(lzma.compress(b))) for b in holdout)
                    reports.append({**c,'roundtrip':roundtrip,'holdout_mean_gain':sum(gain)/len(gain),'positive_cases':sum(v>0 for v in gain),'cases':len(gain),'verified':roundtrip and sum(gain)>0 and sum(v>=0 for v in gain)==len(gain),'codec_bytes':encoded,'best_standard_codec_bytes':base,'compression_product_gate':roundtrip and encoded<base})
                except ValueError as exc:reports.append({**c,'verified':False,'compression_product_gate':False,'error':str(exc)})
            # Resource: find independently measured invariants and different secondary effects.
            pool=[json.loads(x[0]) for x in self.db.execute('SELECT payload FROM trials WHERE id IN (SELECT trial FROM behaviors ORDER BY trial LIMIT 100) ORDER BY id')]
            measured={t['id']:[measure(transform(b,t['code'],lib)) for b in self.train] for t in pool}
            pairs=[]
            for k in METRICS:
                groups=collections.defaultdict(list)
                for t in pool:groups[tuple(m[k] for m in measured[t['id']])].append(t)
                best=None
                for g in groups.values():
                    if len(g)<2:continue
                    for target in METRICS:
                        if target in (k,'length'):continue
                        lo=min(g,key=lambda t:t['effects'][target]);hi=max(g,key=lambda t:t['effects'][target]);gain=hi['effects'][target]-lo['effects'][target]
                        if gain>0 and (best is None or gain/(1+abs(hi['effects'][target])+abs(lo['effects'][target]))>best[0]):best=(gain/(1+abs(hi['effects'][target])+abs(lo['effects'][target])),lo,hi,target,gain)
                if best:
                    _,lo,hi,target,gain=best;a=[measure(transform(b,lo['code'],lib)) for b in holdout];b=[measure(transform(x,hi['code'],lib)) for x in holdout];eq=sum(x[k]==y[k] for x,y in zip(a,b));delta=sum(y[target]-x[target] for x,y in zip(a,b))/len(a)
                    pairs.append({'invariant':k,'target':target,'low':lo['id'],'high':hi['id'],'training_gain':gain,'holdout_equal':eq,'cases':len(a),'holdout_gain':delta,'verified':eq==len(a) and delta>0,'trivial_length_invariant':k=='length'})
            objective_reports=[]
            for row in self.db.execute('SELECT payload FROM objectives ORDER BY id LIMIT 20'):
                obj=json.loads(row[0]);trial=json.loads(self.db.execute('SELECT payload FROM trials WHERE id=?',(obj['trial'],)).fetchone()[0]);k=obj['metric'];lens=obj['lens']
                try:
                    values=[measure(transform(transform(x,trial['code'],lib),lens,lib))[k]-measure(transform(x,lens,lib))[k] for x in holdout];mean=sum(values)/len(values);objective_reports.append({**obj,'holdout_mean_delta':mean,'verified':mean*obj['train_delta']>0})
                except ValueError:objective_reports.append({**obj,'verified':False})
            out={'resources':pairs,'objectives':objective_reports,'synthetic':self.cfg['synthetic'],'selected':len(selected),'passed':sum(x['verified'] for x in reports),'product_gates':sum(x['compression_product_gate'] for x in reports),'reports':reports,'warning':'Finite holdout only. Standard codec size baseline excludes metadata overhead for standards; no speed or commercial demand validated.'}
            self.db.execute('INSERT INTO certificates VALUES (1,?)',(dump(out),));return out
