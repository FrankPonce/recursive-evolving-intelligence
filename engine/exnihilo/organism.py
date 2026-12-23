"""Integrated executable discovery ecology with an append-only experiment journal.

Discovery is purpose-free. External challenge evaluation never updates search rewards.
The fixed interpreter and execution policy are outside mutable architecture genomes.
"""
from __future__ import annotations
import argparse
import copy
import json
import math
import random
import sqlite3
import time
from pathlib import Path
from statistics import mean
from . import laboratory as lab
from .cosmos import (Cosmos, IDENT, digest, dump, execute, infer, size, wrap,
                     step as cosmos_step, status as cosmos_status)

DEFAULT_POLICY={'observer_mutation':0.65,'proposal_depth':2,'selection':'curiosity',
                'stages':['measure','compose','mutate_world']}
TABLES=('organism_meta','lab_worlds','capability_records','experiment_journal',
        'invented_objectives','resource_records','architecture_trials')


def phenotype(world):return digest([lab.actions(world),world['law']])


def choose(rng,worlds,stats,policy,reserve=False):
    keys=sorted(worlds)
    if reserve or policy['selection']=='uniform':return rng.choice(keys)
    weights=[]
    for key in keys:
        stat=stats.get(key,{'uses':0,'discoveries':0,'cost':0})
        exploitation=stat['discoveries']/(1+stat['cost']/100)
        weights.append(0.1+exploitation+1/math.sqrt(1+stat['uses']))
    return rng.choices(keys,weights=weights)[0]


def observer_candidate(rng,bank,library,policy,reserve=False):
    if reserve:return IDENT
    program=copy.deepcopy(rng.choice(bank))
    if rng.random()<policy['observer_mutation']:
        for _ in range(rng.randint(1,policy['proposal_depth'])):
            program=wrap(rng,program,'list',library,bank+[IDENT,program])
    return program


def validate_policy(policy):
    if set(policy)!=set(DEFAULT_POLICY):raise ValueError('architecture fields')
    if type(policy['observer_mutation']) not in (int,float) or not 0.1<=policy['observer_mutation']<=0.9:raise ValueError('mutation probability')
    if type(policy['proposal_depth']) is not int or not 1<=policy['proposal_depth']<=3:raise ValueError('proposal depth')
    if policy['selection'] not in ('uniform','curiosity'):raise ValueError('selector')
    if sorted(policy['stages'])!=sorted(DEFAULT_POLICY['stages']):raise ValueError('architecture stage permutation')
    return policy


def preview_policy(policy,worlds,library,seed,steps=5):
    """Isolated development rollout. No production state or product tests are read/written."""
    validate_policy(policy);rng=random.Random(seed);worlds=copy.deepcopy(worlds)
    bank=[IDENT];stats={};caps={};seen=set();work=0
    for i in range(steps):
        for stage in policy['stages']:
            if stage=='measure':
                wid=choose(rng,worlds,stats,policy,i%5==0)
                p=observer_candidate(rng,bank,library,policy,i%5==0)
                try:result=lab.discover(worlds[wid],p,library,seed+i)
                except (ValueError,TypeError,KeyError,OverflowError,RecursionError):continue
                work+=2*result['tested_actions'];added=0
                for cap in result['capabilities']:
                    if cap['behavior_signature'] not in seen:seen.add(cap['behavior_signature']);added+=1
                    caps[cap['id']]=cap
                stat=stats.setdefault(wid,{'uses':0,'discoveries':0,'cost':0});stat['uses']+=1;stat['discoveries']+=added;stat['cost']+=2*result['tested_actions']
                if result['capabilities'] and p not in bank and len(bank)<24:bank.append(p)
            elif stage=='compose' and len(caps)>1 and len(worlds)<12:
                try:
                    a,b=rng.sample(list(caps.values()),2);w=lab.compose_world(a,b);worlds.setdefault(lab.world_id(w),w)
                except ValueError:pass
            elif stage=='mutate_world' and len(worlds)<12:
                w=lab.mutate_world(rng.choice(list(worlds.values())),rng);worlds.setdefault(lab.world_id(w),w)
    return {'discoveries':len(seen),'work':work,'score':len(seen)/max(1,work)}


class Organism:
    def __init__(self,path):
        self.c=Cosmos(path);self.db=self.c.db;self.path=Path(path)
        if not self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='organism_meta'").fetchone():
            self.c.close();raise ValueError('enable the organism schema first')
        if self.meta()['version']!=1:self.c.close();raise ValueError('organism schema version')

    @classmethod
    def init(cls,path,seed=42,cases=None):
        c=Cosmos.init(path,cases,seed)
        try:cls.enable(c)
        finally:c.close()
        return cls(path)

    @staticmethod
    def enable(c):
        with c.db:
            c.db.execute('BEGIN IMMEDIATE')
            for name in TABLES:
                c.db.execute(f'CREATE TABLE IF NOT EXISTS {name} (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            if c.db.execute('SELECT 1 FROM organism_meta').fetchone():return
            meta={'version':1,'cycles':0,'policy':copy.deepcopy(DEFAULT_POLICY),'observer_bank':[IDENT],
                  'world_stats':{},'queue':[],'mode':c.state().get('mode','economy'),'budget':{'max_cycles':10000,'max_db_bytes':134217728},
                  'features':{'composition':True,'world_mutation':True,'perception':True,'objectives':True,'architecture':True},
                  'intent':'purpose-free invention; entrepreneurship and innovation competitions are downstream applications'}
            c.db.execute('INSERT INTO organism_meta VALUES (?,?)',('config',dump(meta)))
            for key,w in lab.seed_worlds().items():c.db.execute('INSERT INTO lab_worlds VALUES (?,?)',(key,dump(w)))

    def close(self):self.c.close()
    def meta(self):return json.loads(self.db.execute('SELECT payload FROM organism_meta WHERE id=?',('config',)).fetchone()[0])
    def rows(self,table):
        if table not in TABLES:raise ValueError('internal table')
        return {r[0]:json.loads(r[1]) for r in self.db.execute(f'SELECT id,payload FROM {table} ORDER BY id')}
    def put(self,table,key,value):
        if table not in TABLES:raise ValueError('internal table')
        self.db.execute(f'INSERT OR REPLACE INTO {table} VALUES (?,?)',(key,dump(value)))

    def submit(self,proposal):
        """All external proposals are data validated by the same contracts as generated ones."""
        if len(dump(proposal).encode())>262144:raise ValueError('proposal byte budget')
        if not isinstance(proposal,dict) or proposal.get('kind') not in ('observer','world','architecture','cosmos'):raise ValueError('proposal kind')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE');m=self.meta();s=self.c.state();p=copy.deepcopy(proposal)
            if len(m['queue'])>=32:raise ValueError('proposal queue bound')
            if p['kind']=='observer':infer(p['program'],'list',s['lib']);size(p['program'])
            elif p['kind']=='world':lab.validate_world(p['world'])
            elif p['kind']=='architecture':validate_policy(p['policy'])
            else:
                if p['world'] not in s['worlds']:raise ValueError('unknown cosmos world')
                execute(p['program'],s['worlds'][p['world']]['train'][0],s['lib'])
            m['queue'].append(p);self.put('organism_meta','config',m)

    def add_world(self,world):
        lab.validate_world(world);existing=self.rows('lab_worlds')
        if len(existing)>=lab.MAX_WORLDS:return None
        signature=phenotype(world)
        if any(phenotype(w)==signature for w in existing.values()):return None
        # A generated world must admit at least two observable interventions.
        values={dump(lab.simulate(world,a)['trace']) for a in lab.actions(world)}
        if len(values)<2:return None
        key=lab.world_id(world)
        if key in getattr(self,'_retired',set()):return None
        self.put('lab_worlds',key,world);return key

    def add_capability(self,capability):
        records=self.rows('capability_records')
        if capability['id'] in records:return False
        if len(records)>=lab.MAX_CAPABILITIES:return False
        if any(c.get('behavior_signature')==capability['behavior_signature'] for c in records.values()):return False
        self.put('capability_records',capability['id'],capability);return True

    def redesign(self,meta,worlds,library,rng,proposal=None):
        candidate=copy.deepcopy(proposal or meta['policy']);old=copy.deepcopy(meta['policy'])
        if proposal is None:
            mutation=rng.randrange(4)
            if mutation==0:candidate['selection']='uniform' if candidate['selection']=='curiosity' else 'curiosity'
            elif mutation==1:candidate['observer_mutation']=rng.choice([0.25,0.5,0.75])
            elif mutation==2:candidate['proposal_depth']=rng.randint(1,3)
            else:rng.shuffle(candidate['stages'])
        validate_policy(candidate);pairs=[]
        # Same development worlds, seeds and per-rollout steps, independent state copies.
        subset=dict(list(sorted(worlds.items()))[:4])
        for i in range(2):
            seed=int(digest(['architecture',meta['cycles'],i])[:12],16)
            a=preview_policy(old,subset,library,seed);b=preview_policy(candidate,subset,library,seed)
            pairs.append({'incumbent':a,'candidate':b,'delta':b['score']-a['score']})
        accepted=candidate!=old and mean(p['delta'] for p in pairs)>0 and all(p['candidate']['discoveries']>=p['incumbent']['discoveries'] for p in pairs)
        record={'cycle':meta['cycles'],'incumbent':old,'candidate':candidate,'pairs':pairs,'accepted':accepted,
                'role':'development-only executable pipeline/configuration evolution; not arbitrary source self-modification'}
        self.put('architecture_trials',digest(record),record)
        if accepted:
            meta.setdefault('policy_history',[]).append(old);meta['policy']=candidate
        return record

    def rollback(self):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE');m=self.meta();history=m.get('policy_history',[])
            if not history:raise ValueError('no accepted architecture to roll back')
            prior=history.pop();validate_policy(prior);old=m['policy'];m['policy']=prior
            self.put('organism_meta','config',m)
            event={'cycle':m['cycles'],'from':old,'to':prior,'reason':'operator rollback'}
            self.c.db.execute('INSERT OR REPLACE INTO reports VALUES (?,?)',('architecture-rollback-'+digest(event),dump(event)))
            return event

    def tick(self):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE');m=self.meta();s=self.c.state()
            if m['cycles']>=m['budget']['max_cycles']:raise ValueError('campaign cycle budget exhausted')
            if self.db.execute('PRAGMA page_count').fetchone()[0]*self.db.execute('PRAGMA page_size').fetchone()[0]>=m['budget']['max_db_bytes']:raise ValueError('database budget exhausted')
            n=m['cycles']+1;rng=random.Random(int(digest([s['seed'],'organism',n])[:16],16));m['cycles']=n
            entry={'cycle':n,'events':[],'development_only':True};proposal=m['queue'].pop(0) if m['queue'] else None
            if m['features'].get('world_retirement'):
                # Saturation relief: evict the most-tried barren world (>=5 uses, no archived
                # capability). Capabilities embed their world by value, so nothing breaks.
                worlds_now=self.rows('lab_worlds')
                if len(worlds_now)>=lab.MAX_WORLDS-2:
                    barren=[(st['uses'],wid) for wid,st in sorted(m['world_stats'].items()) if wid in worlds_now and st['uses']>=5 and st['discoveries']==0]
                    if barren:
                        _,wid=max(barren);self.db.execute('DELETE FROM lab_worlds WHERE id=?',(wid,))
                        m.setdefault('retired_worlds',[]).append({'world':wid,'cycle':n});entry_retired=wid
                    else:entry_retired=None
                else:entry_retired=None
            else:entry_retired=None
            self._retired={r['world'] for r in m.get('retired_worlds',[])}
            if proposal and proposal['kind']=='cosmos':s['proposals'].append({'world':proposal['world'],'program':proposal['program']})
            s['mode']=m['mode'];trial=cosmos_step(s,mode=m['mode']);entry['cosmos_trial']=trial['trial']
            if trial.get('promoted'):
                pid=trial['promoted'];primitive=s['lib'][pid]
                cap={'id':pid,'kind':'cosmos','program':[pid,IDENT],'library':lab.dependencies([pid,IDENT],s['lib']),
                     'input_kind':primitive['input_kind'],'output_kind':primitive['output_kind'],'purpose':None,
                     'behavior_signature':digest(['cosmos',primitive['input_kind'],trial['signature']]),'parents':primitive['dependencies'],
                     'status':'training-calibrated transformation; independent validation pending'}
                if self.add_capability(cap):entry['events'].append({'archived':pid})
            if proposal and proposal['kind']=='observer' and proposal['program'] not in m['observer_bank']:
                if len(m['observer_bank'])<32:m['observer_bank'].append(proposal['program'])
            if proposal and proposal['kind']=='world':entry['events'].append({'proposed_world':self.add_world(proposal['world'])})
            for stage in m['policy']['stages']:
                worlds=self.rows('lab_worlds');caps={k:v for k,v in self.rows('capability_records').items() if v.get('kind')=='codebook'}
                if stage=='measure':
                    reserve=n%5==1;wid=choose(rng,worlds,m['world_stats'],m['policy'],reserve)
                    observer=observer_candidate(rng,m['observer_bank'],s['lib'],m['policy'],reserve) if m['features']['perception'] else IDENT
                    if proposal and proposal['kind']=='observer':observer=proposal['program']
                    experiment=lab.discover(worlds[wid],observer,s['lib'],n);added=[]
                    for cap in experiment.pop('capabilities'):
                        cap['kind']='codebook';cap['born']=n
                        if self.add_capability(cap):added.append(cap['id'])
                    experiment.update(cycle=n,archived=added,exploration_reserve=reserve)
                    self.put('experiment_journal',f'{n:08d}',experiment)
                    stat=m['world_stats'].setdefault(wid,{'uses':0,'discoveries':0,'cost':0});stat['uses']+=1;stat['discoveries']+=len(added);stat['cost']+=2*experiment['tested_actions']
                    if added and observer not in m['observer_bank'] and len(m['observer_bank'])<32:m['observer_bank'].append(observer)
                    entry['events'].append({'experiment':experiment})
                elif stage=='compose' and m['features']['composition'] and caps and n%3==0:
                    pool=list(caps.values());weights=[max(0.1,1+m.get('capability_credit',{}).get(c['id'],0)) for c in pool]
                    first,second=rng.choices(pool,weights=weights,k=2)
                    try:
                        w=lab.compose_world(first,second,rng.choice(['concatenate','interleave']));created=self.add_world(w)
                        entry['events'].append({'composed_world':created,'parents':[first['id'],second['id']]})
                    except ValueError as exc:entry['events'].append({'composition_rejected':str(exc)})
                elif stage=='mutate_world' and m['features']['world_mutation'] and n%4==0:
                    if caps and rng.random()<0.5:
                        try:w=lab.derived_world(rng.choice(list(caps.values())))
                        except ValueError:w=rng.choice(list(worlds.values()))
                    else:w=rng.choice(list(worlds.values()))
                    child=lab.mutate_world(w,rng);entry['events'].append({'mutated_world':self.add_world(child)})
            if entry_retired:entry['events'].append({'retired_world':entry_retired})
            if m['features'].get('physics_import') and n%5==0:
                # Discoveries in Cosmos become physics in the laboratory.
                from .cosmos import compact as _compact
                pool=[]
                for pid,v in sorted(s['lib'].items()):
                    if v['input_kind']=='list' and v['output_kind']=='list':
                        try:prog=_compact([pid,IDENT],s['lib']);size(prog);pool.append((pid,prog))
                        except ValueError:pass
                if pool:
                    pid,prog=rng.choice(pool);base=rng.choice(sorted(self.rows('lab_worlds').items()))[1]
                    child=copy.deepcopy(base);child['law']['transform']=prog;child['depth']=child.get('depth',0)+1
                    child['parents']=sorted(set(child.get('parents',[]))|{pid})
                    try:created=self.add_world(child) if child['depth']<=3 else None
                    except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:created=None;entry['events'].append({'physics_rejected':str(exc)[:80]})
                    entry['events'].append({'physics_import':created,'primitive':pid})
            if m['features']['objectives']:
                caps=[v for v in self.rows('capability_records').values() if v.get('kind')=='codebook']
                objectives=self.rows('invented_objectives')
                for cap in caps:
                    key='goal_'+digest([cap['primary'],cap['symbols'],cap['correctable_errors']])[:24]
                    if key not in objectives and len(objectives)<64:
                        objectives[key]={'invariant':cap['primary'],'target_symbols':cap['symbols']+1,'min_errors':cap['correctable_errors'],
                                         'origin':cap['id'],'status':'open','valuation':'internally generated development question, not external utility'}
                for goal in objectives.values():
                    witnesses=[c['id'] for c in caps if c['primary']==goal['invariant'] and c['symbols']>=goal['target_symbols'] and c['correctable_errors']>=goal['min_errors']]
                    if witnesses:goal.update(status='witnessed',witnesses=sorted(witnesses))
                for key,goal in objectives.items():self.put('invented_objectives',key,goal)
                for resource in lab.relational_resources(caps):self.put('resource_records',resource['id'],resource)
            if (proposal and proposal['kind']=='architecture') or (m['features']['architecture'] and n%20==0):
                entry['events'].append({'architecture':self.redesign(m,self.rows('lab_worlds'),s['lib'],rng,proposal['policy'] if proposal and proposal['kind']=='architecture' else None)})
            self.c.save(s);self.put('organism_meta','config',m)
            # Journal records both failed experiments and successful witnesses; no pruning by commercial utility.
            self.c.db.execute('INSERT INTO reports VALUES (?,?)',('organism-cycle-'+str(n),dump(entry)))
            return entry

    def run(self,cycles=30,seconds=60):
        if type(cycles) is not int or not 1<=cycles<=10000 or type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=3600:raise ValueError('finite run budget')
        start=time.monotonic();done=0
        for _ in range(cycles):
            if time.monotonic()-start>=seconds:break
            self.tick();done+=1
        return {'executed':done,'seconds':time.monotonic()-start,'status':self.status(),
                'deadline':'checked between atomic cycles; use an external process limit for a hard deadline'}

    def status(self):
        caps=self.rows('capability_records');worlds=self.rows('lab_worlds');experiments=self.rows('experiment_journal');goals=self.rows('invented_objectives');designs=self.rows('architecture_trials')
        return {'cycles':self.meta()['cycles'],'cosmos':cosmos_status(self.c.state()),'capabilities':len(caps),
                'purpose_free':sum(c.get('purpose') is None for c in caps.values()),'codebooks':sum(c.get('kind')=='codebook' for c in caps.values()),
                'lab_worlds':len(worlds),'composed_worlds':sum(bool(w.get('composition')) for w in worlds.values()),
                'worlds_with_memory':sum(w['law']['memory']!=0 for w in worlds.values()),
                'worlds_with_imported_physics':sum('transform' in w['law'] for w in worlds.values()),'observers':len(self.meta()['observer_bank']),
                'negative_experiments':sum(e['outcome']!='controllable' for e in experiments.values()),
                'objectives':len(goals),'witnessed_objectives':sum(g['status']=='witnessed' for g in goals.values()),
                'resources':len(self.rows('resource_records')),'architecture_trials':len(designs),'accepted_redesigns':sum(d['accepted'] for d in designs.values()),
                'claims':'modeled finite capabilities; scientific originality and commercial value unvalidated'}

    def export(self):
        return {'format':'exnihilo-organism-v1','status':self.status(),'cosmos':self.c.state(),
                **{name:self.rows(name) for name in TABLES}}

    def causal(self,primitive,steps=8,replicates=3,apply_credit=False):
        if primitive in self.c.state()['lib']:
            if apply_credit:
                from .cosmos import causal_credit
                return causal_credit(self.c,primitive,steps,replicates)
            from .evaluation import controlled_causal
            return controlled_causal(self.c,primitive,steps,replicates)
        from .affordances import study
        return study(self,primitive,steps,replicates,apply_credit)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='organism.sqlite');sp=p.add_subparsers(dest='command',required=True)
    a=sp.add_parser('init');a.add_argument('--seed',type=int,default=42)
    sp.add_parser('enable');a=sp.add_parser('run');a.add_argument('--cycles',type=int,default=30);a.add_argument('--seconds',type=float,default=60)
    sp.add_parser('status');sp.add_parser('rollback');a=sp.add_parser('export');a.add_argument('out');a=sp.add_parser('submit');a.add_argument('proposal')
    a=sp.add_parser('arena');a.add_argument('manifest');a.add_argument('outdir')
    a=sp.add_parser('investigate');a.add_argument('--manifest');a.add_argument('--allow-network',action='store_true')
    a=sp.add_parser('causal');a.add_argument('primitive');a.add_argument('--steps',type=int,default=15);a.add_argument('--replicates',type=int,default=3);a.add_argument('--apply-credit',action='store_true')
    a=sp.add_parser('transfer');a.add_argument('source')
    a=sp.add_parser('agent');a.add_argument('command_json');a.add_argument('--allow-trusted-command',action='store_true')
    a=sp.add_parser('admit-wasm');a.add_argument('module');a.add_argument('--approve-native',action='store_true')
    a=p.parse_args(argv)
    if a.command=='enable':
        c=Cosmos(a.db)
        try:Organism.enable(c)
        finally:c.close()
        print(json.dumps({'enabled':True}));return
    o=Organism.init(a.db,a.seed) if a.command=='init' else Organism(a.db)
    try:
        if a.command in ('init','status'):result=o.status()
        elif a.command=='run':result=o.run(a.cycles,a.seconds)
        elif a.command=='rollback':result=o.rollback()
        elif a.command=='export':
            with Path(a.out).open('x',encoding='utf-8') as f:json.dump(o.export(),f,indent=2)
            result={'exported':a.out}
        elif a.command=='submit':o.submit(json.loads(Path(a.proposal).read_text(encoding='utf-8')));result={'queued':True}
        elif a.command=='arena':
            from .arena import evaluate
            result=evaluate(o,a.manifest,a.outdir)
        elif a.command=='investigate':
            from .cosmos import investigate
            result=investigate(o.c,a.manifest,a.allow_network)
        elif a.command=='causal':result=o.causal(a.primitive,a.steps,a.replicates,a.apply_credit)
        elif a.command=='transfer':
            from .connectors import transfer
            source=Organism(a.source)
            try:result=transfer(o,source)
            finally:source.close()
        elif a.command=='agent':
            if not a.allow_trusted_command:raise ValueError('explicit trusted-command flag required')
            from .connectors import propose_with_command
            result=propose_with_command(o,json.loads(a.command_json))
        elif a.command=='admit-wasm':
            if not a.approve_native:raise ValueError('explicit native-code flag required')
            from .connectors import admit_wasm
            result=admit_wasm(o,a.module)
    finally:o.close()
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
