"""Persistent stochastic search; evaluator and commerce remain outside the DSL."""
import hashlib, json, random, secrets, sqlite3, statistics, time
from pathlib import Path
from .dsl import calc, check, mutate
from .worlds import load_world
from .library import Library

VERSION=2
ARCHIVE_LIMIT=96
PROBE_LIMIT=48

def dump(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x): return hashlib.sha256(dump(x).encode()).hexdigest()
def avg(xs): return statistics.fmean(xs)
def distance(a,b): return avg([x!=y for x,y in zip(a,b)])
def stats(xs): return {'mean':avg(xs),'nonworse':avg([x>=-1e-9 for x in xs]),'worst':min(xs)}

def init(path,world='scheduling',world_file=None,seed=None,n=12,learn=True,random_only=False):
    p=Path(path).resolve(); p.parent.mkdir(parents=True,exist_ok=True)
    if n<1 or n>1000: raise ValueError('cases must be 1..1000')
    config={'version':VERSION,'world':world,'seed':seed if seed is not None else secrets.randbits(63),'n':n,'holdout_seed':secrets.randbits(63),'learn':learn,'random_only':random_only}
    if seed is not None: config['holdout_seed']=int(digest([seed,'holdout'])[:15],16)
    if world=='table':
        if not world_file: raise ValueError('--world-file required')
        data=json.loads(Path(world_file).read_text()); config['world_file']=str(p.with_suffix(p.suffix+'.world.json')); config['world_digest']=digest(data)
        if p.exists() or Path(config['world_file']).exists(): raise ValueError('state or world snapshot already exists')
        Path(config['world_file']).write_text(dump(data))
    if p.exists(): raise ValueError('state already exists')
    w=load_world(config); list(w.cases(config['seed'],n)); list(w.cases(config['holdout_seed'],n,'holdout'))
    db=sqlite3.connect(p)
    db.executescript('''
    CREATE TABLE primitives(name TEXT PRIMARY KEY, born INTEGER NOT NULL, payload TEXT NOT NULL);
    CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
    CREATE TABLE trials(id INTEGER PRIMARY KEY, policy TEXT NOT NULL, probe TEXT NOT NULL, parents TEXT NOT NULL, origin TEXT NOT NULL, signature TEXT NOT NULL, probe_sig TEXT NOT NULL, effects TEXT NOT NULL, probe_gain TEXT NOT NULL, fitness REAL NOT NULL, novelty REAL NOT NULL, created REAL NOT NULL);
    CREATE TABLE archive(niche TEXT PRIMARY KEY, trial_id INTEGER NOT NULL REFERENCES trials(id), score REAL NOT NULL);
    CREATE TABLE probes(sig TEXT PRIMARY KEY, expr TEXT NOT NULL, trial_id INTEGER NOT NULL REFERENCES trials(id));
    CREATE TABLE inbox(id INTEGER PRIMARY KEY, policy TEXT NOT NULL, probe TEXT NOT NULL, used_by INTEGER REFERENCES trials(id));
    CREATE TABLE frozen(id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL, result TEXT);
    ''')
    db.execute('INSERT INTO meta VALUES (?,?)',('config',dump(config))); db.commit(); db.close()
    return config

class Engine:
    def __init__(self,path):
        self.path=Path(path).resolve()
        if not self.path.is_file(): raise ValueError('state not found; run init')
        self.db=sqlite3.connect(self.path,timeout=30); self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON'); self.db.execute('PRAGMA journal_mode=WAL')
        self.config=json.loads(self.db.execute("SELECT value FROM meta WHERE key='config'").fetchone()[0]); c=self.config
        if c['version']!=VERSION: raise ValueError('incompatible state version')
        if c['world']=='table':
            c['world_file']=str(self.path.with_suffix(self.path.suffix+'.world.json'))
            if digest(json.loads(Path(c['world_file']).read_text()))!=c['world_digest']:
                self.db.close(); raise ValueError('world snapshot changed')
        self.world=load_world(c); self.fields=self.world.fields
        self.train=list(self.world.cases(c['seed'],c['n'])); self.cache={}; self.probe_cache={}; self.library=Library(self.db,c['learn']); self.calibration=list(self.world.cases(int(digest([c['seed'],'calibration'])[:15],16),min(4,c['n']))) if c['world']=='scheduling' else self.train
    def close(self): self.db.close()
    def evaluate(self,policy,probe,cases,cache=False):
        policy=self.library.expand(policy,self.fields); probe=self.library.expand(probe,self.fields)
        pk=dump(policy); qk=dump(probe)
        if cache and pk in self.cache: chosen=self.cache[pk]
        else:
            # Score normalized feasible alternatives; fixed deterministic tie-break favors baseline.
            chosen=[min(range(len(c.rows)),key=lambda i:(calc(policy,c.normalized[i]),i!=c.baseline,i)) for c in cases]
            if cache:
                if len(self.cache)>=512: self.cache.clear()
                self.cache[pk]=chosen
        if cache and qk in self.probe_cache: values=self.probe_cache[qk]
        else:
            values=[]
            for c in cases:
                raw=[calc(probe,row) for row in c.normalized]; lo=min(raw); hi=max(raw)
                values.append([(v-lo)/(hi-lo) if hi-lo>1e-9 else 0. for v in raw])
            if cache:
                if len(self.probe_cache)>=128: self.probe_cache.clear()
                self.probe_cache[qk]=values
        delta=[v[i]-v[c.baseline] for c,v,i in zip(cases,values,chosen)]
        # Behavioral probe fingerprint, not source text. Quantized on a fixed sample of alternatives.
        psig=[round(v[j]*4) for v in values for j in sorted(set([0,len(v)//4,len(v)//2,3*len(v)//4,len(v)-1]))]
        # Opposite polarity is equivalent for discovery; canonicalize polarity for niche assignment.
        inverse=[4-x for x in psig]; flipped=inverse<psig; psig=min(psig,inverse)
        effects={k:stats([c.rows[i][k]-c.rows[c.baseline][k] for c,i in zip(cases,chosen)]) for k in self.fields}
        norm_effects={k:stats([c.normalized[i][k]-c.normalized[c.baseline][k] for c,i in zip(cases,chosen)]) for k in self.fields}
        probe_stats=stats(delta); direction=1 if probe_stats['mean']>=0 else -1
        fitness=abs(probe_stats['mean'])*.8+.2*avg([direction*x>=-1e-9 for x in delta])-.2
        return {'signature':chosen,'probe_sig':psig,'probe_gain':probe_stats,'direction':direction*(-1 if flipped else 1),'effects':effects,'normalized_effects':norm_effects,'fitness':fitness}
    def _archived(self):
        return self.db.execute('SELECT DISTINCT t.* FROM trials t JOIN archive a ON a.trial_id=t.id ORDER BY t.id').fetchall()
    def step(self):
        # One writer, one atomic trial; crash before commit leaves RNG and inbox unchanged.
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute('SELECT 1 FROM frozen').fetchone(): raise ValueError('run sealed; start another run to explore')
            self.library.refresh()
            step=self.db.execute('SELECT COALESCE(MAX(id),0)+1 FROM trials').fetchone()[0]
            r=random.Random(int(digest([self.config['seed'],step])[:16],16))
            archive=self._archived(); parents=[]
            queued=self.db.execute('SELECT * FROM inbox WHERE used_by IS NULL ORDER BY id LIMIT 1').fetchone()
            if queued:
                p=json.loads(queued['policy']); q=json.loads(queued['probe']); origin='external'
            else:
                a=r.choice(archive) if archive and not self.config['random_only'] and r.random()<.8 else None
                b=r.choice(archive) if archive and not self.config['random_only'] and r.random()<.7 else None
                # Independent population of perception programs, with occasional co-adaptation.
                probes=self.db.execute('SELECT * FROM probes ORDER BY trial_id').fetchall()
                qa=r.choice(probes) if probes and not self.config['random_only'] and r.random()<.7 else None
                qb=r.choice(probes) if probes and not self.config['random_only'] else None
                p,pm=self.library.mutate(r,self.fields,json.loads(a['policy']) if a else None,json.loads(b['policy']) if b else None)
                q,qm=self.library.mutate(r,self.fields,json.loads(qa['expr']) if qa else None,json.loads(qb['expr']) if qb else None)
                if not self.config['random_only'] and r.random()<.23: p=q if r.random()<.5 else ['neg',q]; pm='probe-to-policy'
                try: self.library.expand(p,self.fields)
                except ValueError: p=q
                parents=sorted(set([x['id'] for x in (a,b) if x]+[x['trial_id'] for x in (qa,qb) if x])); origin=pm+'/'+qm
            out=self.evaluate(p,q,self.train,True)
            ds=sorted(distance(out['signature'],json.loads(t['signature'])) for t in archive)
            novelty=avg(ds[:5]) if ds else 1.
            self.db.execute('INSERT INTO trials VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',(step,dump(p),dump(q),dump(parents),origin,dump(out['signature']),dump(out['probe_sig']),dump({'raw':out['effects'],'normalized':out['normalized_effects']}),dump(out['probe_gain']),out['fitness'],novelty,time.time()))
            if self.config['learn'] and step%3==0:
                # Promote measured expressions; no market signal or agent judgment is used.
                self.library.promote(q,self.fields,self.calibration,step,'observer')
                if novelty>.15: self.library.promote(p,self.fields,self.calibration,step,'intervention')
            if queued: self.db.execute('UPDATE inbox SET used_by=? WHERE id=?',(step,queued['id']))
            # A probe must vary in at least one case; constant programs are not capabilities.
            sig=digest(out['probe_sig'])
            if len(set(out['probe_sig']))>1 and not self.db.execute('SELECT 1 FROM probes WHERE sig=?',(sig,)).fetchone():
                bank=self.db.execute('SELECT p.sig,t.probe_sig FROM probes p JOIN trials t ON t.id=p.trial_id ORDER BY p.trial_id').fetchall()
                insert=len(bank)<PROBE_LIMIT
                if not insert:
                    signatures=[json.loads(x['probe_sig']) for x in bank]
                    nearest=[min(distance(a,b) for j,b in enumerate(signatures) if i!=j) for i,a in enumerate(signatures)]
                    redundant=min(range(len(nearest)),key=lambda i:nearest[i])
                    if min(distance(out['probe_sig'],a) for a in signatures)>nearest[redundant]:
                        self.db.execute('DELETE FROM probes WHERE sig=?',(bank[redundant]['sig'],)); insert=True
                if insert: self.db.execute('INSERT INTO probes VALUES (?,?,?)',(sig,dump(q),step))
            # Competitive niches plus behavior novelty reservoir. Preserve opposing effects.
            niches=[]
            if abs(out['probe_gain']['mean'])>1e-8:
                niches.append(('probe:'+sig+':'+str(out['direction']),out['fitness']))
            for k,v in out['normalized_effects'].items():
                if abs(v['mean'])>1e-8:
                    niches.append(('raw:'+k+':'+str(1 if v['mean']>0 else -1),abs(v['mean'])))
            if novelty>0 and any(i!=c.baseline for c,i in zip(self.train,out['signature'])):
                niches.append(('behavior:'+digest(out['signature']),novelty))
            for niche,score in niches:
                old=self.db.execute('SELECT score FROM archive WHERE niche=?',(niche,)).fetchone()
                if old is None or score>old['score']+1e-10:
                    self.db.execute('INSERT OR REPLACE INTO archive VALUES (?,?,?)',(niche,step,score))
            # Keep raw niches pinned; cap remaining memory by relative score within each family.
            for prefix,limit in [('probe:',ARCHIVE_LIMIT//2),('behavior:',ARCHIVE_LIMIT//2)]:
                self.db.execute('DELETE FROM archive WHERE niche IN (SELECT niche FROM archive WHERE niche LIKE ? ORDER BY score DESC, trial_id DESC LIMIT -1 OFFSET ?)',(prefix+'%',limit))
        return {'id':step,'origin':origin,'fitness':round(out['fitness'],4),'novelty':round(novelty,4),'archive':len(self._archived())}
    def submit(self,proposal):
        if not isinstance(proposal,dict) or set(proposal)!={'policy','probe'}: raise ValueError('proposal must contain policy and probe only')
        self.library.refresh(); self.library.expand(proposal['policy'],self.fields); self.library.expand(proposal['probe'],self.fields)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute('SELECT 1 FROM frozen').fetchone(): raise ValueError('run sealed')
            return self.db.execute('INSERT INTO inbox(policy,probe) VALUES (?,?)',(dump(proposal['policy']),dump(proposal['probe']))).lastrowid
    def status(self):
        count=lambda t:self.db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0]
        frozen=self.db.execute('SELECT result FROM frozen').fetchone()
        return {'world':self.world.name,'synthetic':self.world.synthetic,'seed':self.config['seed'],'train_cases':len(self.train),'trials':count('trials'),'archive_trials':len(self._archived()),'archive_niches':count('archive'),'probes':count('probes'),'primitives':count('primitives'),'queued':self.db.execute('SELECT COUNT(*) FROM inbox WHERE used_by IS NULL').fetchone()[0],'sealed':frozen is not None,'validated':frozen is not None and frozen[0] is not None}
    def context(self):
        rows=self._archived()
        return {'status':self.status(),'fields':list(self.fields),'learned_primitives':self.library.items,'expression_grammar':'field | number [-16,16] | [operator, arguments...]; base arity: '+dump(self.library.arity)+'; max depth 6, nodes 31; bounded macro expansion; policy minimizes normalized alternative score','proposal_schema':{'policy':['add',self.fields[0],1],'probe':self.fields[0]},'archive':[{'id':t['id'],'policy':json.loads(t['policy']),'probe':json.loads(t['probe']),'effects':json.loads(t['effects']),'novelty':t['novelty'],'parents':json.loads(t['parents'])} for t in rows]}
    def transplant(self,bundle):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.status()['trials'] or self.status()['sealed']: raise ValueError('transplant into a fresh unsealed run')
            self.library.refresh()
            r=random.Random(int(digest([self.config['seed'],'transplant'])[:16],16))
            return self.library.transplant(bundle,self.fields,self.calibration,r)
    def freeze(self,demands):
        if not isinstance(demands,list) or not demands: raise ValueError('nonempty demand list required')
        required={'id','buyer','metric','direction','minimum_gain','evidence','unit_value'}
        ids=set()
        for d in demands:
            if not isinstance(d,dict) or set(d)!=required or d['metric'] not in self.fields or d['direction'] not in ('increase','decrease') or not all(isinstance(d[k],str) and d[k].strip() for k in ('id','buyer','evidence')) or d['id'] in ids or type(d['minimum_gain']) not in (int,float) or not (0<d['minimum_gain']<1e12) or type(d['unit_value']) not in (int,float) or not (0<=d['unit_value']<1e12): raise ValueError('invalid demand card')
            ids.add(d['id'])
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute('SELECT 1 FROM frozen').fetchone(): raise ValueError('already sealed')
            archive=self._archived(); matches=[]
            if not archive: raise ValueError('empty archive')
            for d in demands:
                sign=1 if d['direction']=='increase' else -1
                best=max(archive,key=lambda t:sign*json.loads(t['effects'])['raw'][d['metric']]['mean'])
                gain=sign*json.loads(best['effects'])['raw'][d['metric']]['mean']
                matches.append({'demand':d,'trial_id':best['id'] if gain>=d['minimum_gain'] else None,'train_gain':gain,'policy':json.loads(best['policy']) if gain>=d['minimum_gain'] else None,'probe':json.loads(best['probe']) if gain>=d['minimum_gain'] else None})
            payload={'matches':matches,'trials_at_freeze':self.status()['trials'],'gate':{'nonworse_fraction':.8},'synthetic':self.world.synthetic}
            self.db.execute('INSERT INTO frozen(id,payload) VALUES (1,?)',(dump(payload),))
        return payload
    def validate(self):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            row=self.db.execute('SELECT * FROM frozen').fetchone()
            if row is None: raise ValueError('freeze first')
            if row['result'] is not None: return json.loads(row['result'])
            frozen=json.loads(row['payload']); cases=list(self.world.cases(self.config['holdout_seed'],self.config['n'],'holdout')); results=[]
            for m in frozen['matches']:
                d=m['demand']; sign=1 if d['direction']=='increase' else -1
                if m['trial_id'] is None: results.append({**m,'technical_gate':False,'status':'no training match'}); continue
                out=self.evaluate(m['policy'],m['probe'],cases)
                gains=[sign*(c.rows[i][d['metric']]-c.rows[c.baseline][d['metric']]) for c,i in zip(cases,out['signature'])]; s=stats(gains)
                passed=s['mean']>=d['minimum_gain'] and s['nonworse']>=frozen['gate']['nonworse_fraction']
                results.append({**m,'holdout_gain':s,'technical_gate':passed,'all_raw_effects':out['effects'],'hypothetical_gross_value_per_case':s['mean']*d['unit_value'],'status':'technical hypothesis only; buyer evidence unverified; no customer commitment or revenue'})
            report={'synthetic':self.world.synthetic,'holdout_cases':len(cases),'frozen_digest':digest(frozen),'results':results,'commercial_status':'UNVALIDATED'}
            self.db.execute('UPDATE frozen SET result=? WHERE id=1',(dump(report),))
        return report
