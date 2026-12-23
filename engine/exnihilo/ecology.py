"""Bounded artifact ecology: invent executable sequence transformations and new habitats.
The trusted kernel preserves the multiset. No imports, file/network access or eval in genomes.
"""
import collections, hashlib, json, random, secrets, sqlite3, time, zlib
from pathlib import Path
from . import dsl
from .engine import dump, digest

OPS=('reverse','rotate','swap','weave','compare')
FIELDS=('runs','variation','compressed','displacement','inversions')

def sample(seed,n):
    r=random.Random(seed)
    return [tuple(r.randrange(2+i%7) for _ in range(r.randrange(12,33))) for i in range(n)]

def measure(a,b):
    return {'runs':1+sum(x!=y for x,y in zip(b,b[1:])), 'variation':sum(abs(x-y) for x,y in zip(b,b[1:])), 'compressed':len(zlib.compress(bytes(b))), 'displacement':sum(x!=y for x,y in zip(a,b)), 'inversions':sum(x>y for i,x in enumerate(b) for y in b[i+1:])}

def apply(program,seq,macros):
    if not isinstance(program,list) or not 1<=len(program)<=12: raise ValueError('invalid program length')
    a=list(seq); budget=128; external_budget=2
    def run(code,depth=0):
        nonlocal a,budget,external_budget
        if depth>12: raise ValueError('macro depth')
        for instr in code:
            budget-=1
            if budget<0: raise ValueError('instruction fuel exhausted')
            if not isinstance(instr,list) or not instr or not isinstance(instr[0],str): raise ValueError('invalid instruction')
            op=instr[0]; n=len(a)
            if op in macros:
                if len(instr)!=1: raise ValueError('macro takes no arguments')
                if 'wasm' in macros[op]:
                    external_budget-=1
                    if external_budget<0: raise ValueError('external call budget exhausted')
                    from .wasm import transform
                    a=list(transform(macros[op]['wasm'],tuple(a)))
                else: run(macros[op]['code'],depth+1)
                continue
            if op not in OPS or len(instr)!=3 or any(type(v)!=int or not 0<=v<=31 for v in instr[1:]): raise ValueError('invalid instruction')
            x,y=instr[1:]; i=x*(n-1)//31; j=y*(n-1)//31; lo,hi=sorted((i,j)); hi+=1
            if op=='reverse': a[lo:hi]=reversed(a[lo:hi])
            elif op=='rotate': a=a[i:]+a[:i]
            elif op=='swap': a[i],a[j]=a[j],a[i]
            elif op=='weave': a=a[::2]+a[1::2] if x%2==0 else a[1::2]+a[::2]
            elif op=='compare':
                # A local comparator, not a built-in global sorting algorithm.
                if (a[lo]>a[hi-1]) != bool(y%2): a[lo],a[hi-1]=a[hi-1],a[lo]
    run(program)
    if collections.Counter(a)!=collections.Counter(seq): raise AssertionError('integrity invariant failed')
    return tuple(a)

def valid_sequences(data):
    if not isinstance(data,list) or not 2<=len(data)<=128: raise ValueError('need 2..128 sequences')
    if any(not isinstance(s,list) or not 2<=len(s)<=64 or any(type(x)!=int or not 0<=x<=255 for x in s) for s in data): raise ValueError('sequences must contain 2..64 byte values')
    return [tuple(s) for s in data]

def initialize(path,seed=None,data=None):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists(): raise ValueError('state exists')
    seed=secrets.randbits(63) if seed is None else seed
    anchor=sample(seed,12) if data is None else valid_sequences(data)
    db=sqlite3.connect(p)
    db.executescript('''CREATE TABLE config(payload TEXT); CREATE TABLE trials(id INTEGER PRIMARY KEY,payload TEXT NOT NULL); CREATE TABLE archive(sig TEXT PRIMARY KEY,id INTEGER NOT NULL); CREATE TABLE macros(name TEXT PRIMARY KEY,payload TEXT NOT NULL); CREATE TABLE habitats(hash TEXT PRIMARY KEY,payload TEXT NOT NULL); CREATE TABLE niches(key TEXT PRIMARY KEY,id INTEGER NOT NULL,score REAL NOT NULL); CREATE TABLE credit(name TEXT PRIMARY KEY,uses INTEGER NOT NULL,novel_descendants INTEGER NOT NULL); CREATE TABLE certificates(id INTEGER PRIMARY KEY CHECK(id=1),payload TEXT NOT NULL);''')
    db.execute('INSERT INTO config VALUES (?)',(dump({'seed':seed,'anchor':anchor,'synthetic':data is None}),))
    for i,a in enumerate(anchor): db.execute('INSERT OR IGNORE INTO habitats VALUES (?,?)',(digest(a),dump({'data':a,'parent':None,'born':0,'anchor':i})))
    db.commit(); db.close()

class Ecology:
    def __init__(self,path):
        if not Path(path).is_file(): raise ValueError('initialize ecology first')
        self.db=sqlite3.connect(path,timeout=30); self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL'); self.config=json.loads(self.db.execute('SELECT payload FROM config').fetchone()[0]); self.anchor=[tuple(x) for x in self.config['anchor']]
        # Independent generated calibration data; real-input generalization remains unvalidated.
        self.calibration=sample(int(digest([self.config['seed'],'ecology-calibration'])[:15],16),8)
    def close(self): self.db.close()
    def macros(self): return {r['name']:json.loads(r['payload']) for r in self.db.execute('SELECT * FROM macros ORDER BY name')}
    def step(self):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute('SELECT 1 FROM certificates').fetchone(): raise ValueError('ecology sealed by mine; start a new run')
            n=self.db.execute('SELECT COALESCE(MAX(id),0)+1 FROM trials').fetchone()[0]; r=random.Random(int(digest([self.config['seed'],n,'ecology'])[:16],16)); macros=self.macros()
            # Keep all historical signatures; sample a bounded active bank plus effect/lens specialists.
            bank=[json.loads(x[0]) for x in self.db.execute('SELECT t.payload FROM trials t WHERE t.id IN (SELECT id FROM archive ORDER BY id DESC LIMIT 256) OR t.id IN (SELECT id FROM niches) ORDER BY t.id')]
            specialists=[json.loads(x[0]) for x in self.db.execute('SELECT DISTINCT t.payload FROM niches n JOIN trials t ON t.id=n.id ORDER BY t.id')]
            parent=r.choice(specialists if specialists and r.random()<.4 else bank) if bank and r.random()<.78 else None; other=r.choice(bank) if bank else None
            credits={x['name']:(x['uses'],x['novel_descendants']) for x in self.db.execute('SELECT * FROM credit')}
            def instruction():
                if credits and r.random()<.25:
                    names=sorted(credits); op=r.choices(names,weights=[(1+credits[k][1])/(2+credits[k][0]) for k in names],k=1)[0]
                else: op=r.choice([*OPS,*macros])
                return [op] if op in macros else [op,*[r.choice([0,31,r.randrange(32)]) if r.random()<.3 else r.randrange(32) for _ in range(2)]]
            code=[instruction() for _ in range(r.randrange(1,5))] if not parent else list(parent['code'])
            if parent:
                k=r.randrange(len(code)); mode=r.randrange(4)
                if mode==0: code[k]=instruction()
                elif mode==1: code.insert(k,instruction())
                elif mode==2 and len(code)>1: code.pop(k)
                elif other: code=code[:k]+other['code'][r.randrange(len(other['code'])):]
            # A former observation lens may now intervene directly (role exaptation).
            exapted=bool(other and other.get('lens') and r.random()<.12)
            if exapted: code=other['lens']
            code=code[:12] or [instruction()]
            try: outputs=[apply(code,a,macros) for a in self.anchor+self.calibration]
            except ValueError:
                exapted=False; code=[[r.choice(OPS),r.randrange(32),r.randrange(32)]]; outputs=[apply(code,a,macros) for a in self.anchor+self.calibration]
            train_out=outputs[:len(self.anchor)]; cal_out=outputs[len(self.anchor):]
            sig=digest(train_out); novel=self.db.execute('SELECT 1 FROM archive WHERE sig=?',(sig,)).fetchone() is None
            # Observer is a scalar expression over actual measured deltas, independently mutated.
            q,_=dsl.mutate(r,FIELDS,parent['observer'] if parent else None,other['observer'] if other else None)
            effects=[{k:v-measure(a,a)[k] for k,v in measure(a,b).items()} for a,b in zip(self.anchor,train_out)]
            # An evolved view transforms the raw artifact before taking a reading, independently of the intervention.
            lens=list(other['code']) if other and r.random()<.6 else [instruction()]
            lens_metric=r.choice(FIELDS)
            try:
                before=[apply(lens,a,macros) for a in self.anchor]; after=[apply(lens,b,macros) for b in train_out]
            except ValueError:
                lens=[['rotate',0,0]]; before=self.anchor; after=train_out
            lens_delta=[measure(a,b)[lens_metric]-measure(a,a)[lens_metric] for a,b in zip(before,after)]
            observed=[dsl.calc(q,{k:v/(1+abs(v)) for k,v in e.items()}) for e in effects]
            # Emergent habitats are actual output artifacts, not hypothetical new parameters.
            count=self.db.execute('SELECT count(*) FROM habitats').fetchone()[0]; h=self.db.execute('SELECT * FROM habitats ORDER BY hash LIMIT 1 OFFSET ?',(r.randrange(count),)).fetchone(); old=tuple(json.loads(h['payload'])['data']); 
            try: new=apply(code,old,macros)
            except ValueError: new=old
            nh=digest(new)
            spawned=False
            if new!=old:
                spawned=bool(self.db.execute('INSERT OR IGNORE INTO habitats VALUES (?,?)',(nh,dump({'data':new,'parent':h['hash'],'born':n}))).rowcount)
            entry={'id':n,'code':code,'observer':q,'parents':sorted(set(x['id'] for x in (parent,other) if x)),'signature':sig,'new_anchor_behavior':novel,'effects':{k:sum(e[k] for e in effects)/len(effects) for k in FIELDS},'observer_values':observed,'lens':lens,'lens_metric':lens_metric,'lens_delta':lens_delta,'lens_to_action':exapted,'habitat_in':h['hash'],'habitat_out':nh,'spawned':spawned,'macro_calls':sorted({x[0] for x in code if x[0] in macros})}
            self.db.execute('INSERT INTO trials VALUES (?,?)',(n,dump(entry)))
            if novel: self.db.execute('INSERT INTO archive VALUES (?,?)',(sig,n))
            if novel:
                # Preserve competing effects in both directions and distinct measurable lens effects.
                candidates=[('effect:'+k+('+' if v>0 else '-'),abs(v)) for k,v in entry['effects'].items() if v]
                fingerprint=digest([1 if v>0 else -1 if v<0 else 0 for v in lens_delta])
                if any(lens_delta): candidates.append(('lens:'+lens_metric+':'+fingerprint,sum(abs(v) for v in lens_delta)/len(lens_delta)))
                for key,score in candidates:
                    self.db.execute('INSERT INTO niches VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET id=excluded.id,score=excluded.score WHERE excluded.score>niches.score',(key,n,score))
                self.db.execute("DELETE FROM niches WHERE key IN (SELECT key FROM niches WHERE key LIKE 'lens:%' ORDER BY score DESC,id DESC LIMIT -1 OFFSET 96)")
            # Retrospective downstream credit (association, not causal proof). Transitive dependencies count once.
            used=set(entry['macro_calls']); frontier=list(used)
            while frontier:
                for dep in macros[frontier.pop()]['dependencies']:
                    if dep not in used: used.add(dep); frontier.append(dep)
            for name in sorted(used):
                self.db.execute('INSERT INTO credit VALUES (?,?,?) ON CONFLICT(name) DO UPDATE SET uses=uses+1,novel_descendants=novel_descendants+excluded.novel_descendants',(name,1,int(novel)))
            # Promote multi-step behavior only if it changes calibration inputs and differs from known macros.
            if novel and len(code)>1 and sum(a!=b for a,b in zip(self.calibration,cal_out))>=2:
                key='a_'+digest(code)[:20]; fp=digest(cal_out)
                if key not in macros and all(v['calibration_signature']!=fp for v in macros.values()):
                    # Reject behavior already expressible by one seed instruction on calibration data.
                    simple=False
                    for instr in code:
                        try:
                            if digest([apply([instr],a,macros) for a in self.calibration])==fp: simple=True; break
                        except ValueError: pass
                    if not simple:
                        # Check promotion under the exact same interpreter and fuel limits.
                        record={'code':code,'born':n,'calibration_signature':fp,'dependencies':entry['macro_calls']}
                        try:
                            promoted={**macros,key:record}
                            if all(apply([[key]],a,promoted)==b for a,b in zip(self.calibration,cal_out)):
                                self.db.execute('INSERT INTO macros VALUES (?,?)',(key,dump(record)))
                        except ValueError: pass
            return entry
    def status(self):
        cnt=lambda t:self.db.execute('SELECT count(*) FROM '+t).fetchone()[0]
        trials=[json.loads(x[0]) for x in self.db.execute('SELECT payload FROM trials')]; macros=self.macros()
        return {'synthetic_anchors':self.config['synthetic'],'trials':cnt('trials'),'distinct_anchor_behaviors':cnt('archive'),'habitats':cnt('habitats'),'derived_habitats':self.db.execute('SELECT count(*) FROM habitats WHERE json_extract(payload,\'$.born\')>0').fetchone()[0],'action_macros':len(macros),'nested_action_macros':sum(bool(v['dependencies']) for v in macros.values()),'external_wasm_actions':sum('wasm' in v for v in macros.values()),'trials_using_macros':sum(bool(t['macro_calls']) for t in trials),'lens_to_action_trials':sum(t['lens_to_action'] for t in trials),'credited_macros':cnt('credit'),'niches':cnt('niches')}
    def export(self):
        return {'status':self.status(),'macros':self.macros(),'credit':[dict(r) for r in self.db.execute('SELECT * FROM credit ORDER BY name')],'trials':[json.loads(r[0]) for r in self.db.execute('SELECT payload FROM trials ORDER BY id')],'habitats':[{'id':r['hash'],**json.loads(r['payload'])} for r in self.db.execute('SELECT * FROM habitats ORDER BY hash')]}

    def import_wasm(self,raw):
        """Explicit admission of a new executable operation. No automatic external execution."""
        from .wasm import encode_module,run_module
        encoded=encode_module(raw); key='w_'+hashlib.sha256(raw).hexdigest()[:20]
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute('SELECT 1 FROM certificates').fetchone(): raise ValueError('ecology sealed')
            macros=self.macros()
            if key in macros: return {'name':key,'status':'already registered'}
            inputs=self.anchor+self.calibration; out=run_module(encoded,inputs)
            if out!=run_module(encoded,inputs): raise ValueError('module output not reproducible')
            calibration=out[len(self.anchor):]; sig=digest(calibration)
            if sum(a!=b for a,b in zip(self.calibration,calibration))<2: raise ValueError('module produces insufficient varied effects')
            if any(v['calibration_signature']==sig for v in macros.values()): raise ValueError('duplicate observed behavior')
            born=self.db.execute('SELECT COALESCE(MAX(id),0) FROM trials').fetchone()[0]
            self.db.execute('INSERT INTO macros VALUES (?,?)',(key,dump({'wasm':encoded,'sha256':hashlib.sha256(raw).hexdigest(),'born':born,'calibration_signature':sig,'dependencies':[],'origin':'explicit_external_wasm'})))
            return {'name':key,'status':'registered','tested_inputs':len(inputs),'warning':'Empirical verification only, not a proof of safety or novelty.'}
    def mine(self):
        """Find pairs of programs with the same measured resource use and different effects.
        Select on anchors, freeze and test on new generated data. One-shot per state.
        This is a finite empirical contract, not proof of universal equivalence.
        """
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            existing=self.db.execute('SELECT payload FROM certificates').fetchone()
            if existing: return json.loads(existing[0])
            macros=self.macros(); rows=[json.loads(x[0]) for x in self.db.execute('SELECT t.payload FROM trials t JOIN archive a ON a.id=t.id ORDER BY t.id LIMIT 512')]
            if len(rows)<2: raise ValueError('need two archived behaviors')
            observed={t['id']:[measure(a,apply(t['code'],a,macros)) for a in self.anchor] for t in rows}
            best={}
            for invariant in ('runs','variation','compressed','displacement','inversions'):
                buckets=collections.defaultdict(list)
                for t in rows: buckets[tuple(m[invariant] for m in observed[t['id']])].append(t)
                for group in buckets.values():
                    for target in FIELDS:
                        if target==invariant or len(group)<2: continue
                        key=lambda t:sum(m[target] for m in observed[t['id']])/len(self.anchor)
                        a=min(group,key=key); b=max(group,key=key); gain=key(b)-key(a)
                        if gain>0 and ((invariant,target) not in best or gain>best[(invariant,target)]['train_gain']):
                            best[invariant,target]={'invariant':invariant,'target':target,'low':a['id'],'high':b['id'],'train_gain':gain,'low_code':a['code'],'high_code':b['code']}
            # Holdout is never fed into evolution or macro promotion. The selected pair is not revised.
            holdout=sample(int(digest([self.config['seed'],'resource-final'])[:15],16),16); result=[]
            for c in best.values():
                try:
                    low=[measure(a,apply(c['low_code'],a,macros)) for a in holdout]; high=[measure(a,apply(c['high_code'],a,macros)) for a in holdout]
                except ValueError:
                    result.append({**c,'holdout_equal_cases':0,'holdout_cases':len(holdout),'holdout_mean_gain':None,'verified_on_generated_holdout':False,'failure':'program rejected on holdout'}); continue
                equal=sum(a[c['invariant']]==b[c['invariant']] for a,b in zip(low,high)); gain=sum(b[c['target']]-a[c['target']] for a,b in zip(low,high))/len(holdout)
                result.append({**c,'holdout_equal_cases':equal,'holdout_cases':len(holdout),'holdout_mean_gain':gain,'verified_on_generated_holdout':equal==len(holdout) and gain>0})
            payload={'trials_at_freeze':self.status()['trials'],'selected_pairs':len(result),'passed':sum(c['verified_on_generated_holdout'] for c in result),'certificates':result,'warning':'Synthetic holdout; no universal guarantee, commercial valuation or independent demand evidence. At most first 512 archived behaviors.'}
            self.db.execute('INSERT INTO certificates VALUES (1,?)',(dump(payload),)); return payload
