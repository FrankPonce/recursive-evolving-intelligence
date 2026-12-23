"""Capability availability versus accumulated lineage, measured by actual new rollouts."""
import copy
import math
import random
from statistics import mean
from . import laboratory as lab
from .cosmos import digest, dump


def removal(capabilities,worlds,pid):
    gone={pid}
    while True:
        extra={key for key,c in capabilities.items() if set(c.get('parents',[]))&gone}
        if extra<=gone:break
        gone|=extra
    removed_worlds={key for key,w in worlds.items() if set(w.get('parents',[]))&gone}
    return {k:v for k,v in capabilities.items() if k not in gone},{k:v for k,v in worlds.items() if k not in removed_worlds},{'capabilities':sorted(gone),'worlds':sorted(removed_worlds)}


def rollout(worlds,capabilities,policy,library,seed,steps=8):
    from .organism import choose, observer_candidate, phenotype
    worlds=copy.deepcopy(worlds);caps=copy.deepcopy(capabilities);rng=random.Random(seed);bank=[['input']];stats={};work=0
    baseline={c['behavior_signature'] for c in caps.values()};found={};created=[]
    for n in range(steps):
        for stage in policy['stages']:
            if stage=='measure':
                wid=choose(rng,worlds,stats,policy,n%5==0);p=observer_candidate(rng,bank,library,policy,n%5==0)
                result=lab.discover(worlds[wid],p,library,seed+n);work+=2*result['tested_actions']
                for c in result['capabilities']:
                    c['kind']='codebook'
                    if c['behavior_signature'] not in baseline:found[c['behavior_signature']]=c
                    if len(caps)<lab.MAX_CAPABILITIES:caps[c['id']]=c
                if result['capabilities'] and p not in bank and len(bank)<24:bank.append(p)
                st=stats.setdefault(wid,{'uses':0,'discoveries':0,'cost':0});st['uses']+=1;st['discoveries']+=len(result['capabilities']);st['cost']+=2*result['tested_actions']
            else:
                try:
                    if stage=='compose' and len(caps)>1:
                        a,b=rng.sample(list(caps.values()),2);w=lab.compose_world(a,b)
                    elif stage=='mutate_world':w=lab.mutate_world(rng.choice(list(worlds.values())),rng)
                    else:continue
                    if len(worlds)<lab.MAX_WORLDS and all(phenotype(w)!=phenotype(old) for old in worlds.values()):
                        key=lab.world_id(w);worlds[key]=w;created.append(key)
                except ValueError:pass
    return {'new_signatures':sorted(found),'new_worlds':created,'work':work,'capabilities':found}


def study(organism,pid,steps=8,replicates=3,apply_credit=False):
    if type(steps) is not int or not 1<=steps<=40 or type(replicates) is not int or not 1<=replicates<=10:raise ValueError('affordance rollout budget')
    checkpoint=digest(organism.export());meta=organism.meta();worlds=organism.rows('lab_worlds')
    caps={k:v for k,v in organism.rows('capability_records').items() if v.get('kind')=='codebook'}
    if pid not in caps:raise ValueError('codebook capability required')
    available={k:v for k,v in caps.items() if k!=pid};lineage,lineage_worlds,gone=removal(caps,worlds,pid)
    branches={'with':(caps,worlds),'availability_only':(available,worlds),'lineage':(lineage,lineage_worlds),'sham':(caps,worlds)}
    placebo_candidates=[]
    for key in caps:
        if key in gone['capabilities']:continue
        pc,pw,pg=removal(caps,worlds,key)
        if pid in pg['capabilities']:continue
        distance=abs(len(pg['capabilities'])-len(gone['capabilities']))+abs(len(pg['worlds'])-len(gone['worlds']))
        placebo_candidates.append((distance,key,pc,pw,pg))
    placebo=min(placebo_candidates,key=lambda x:(x[0],x[1])) if placebo_candidates else None
    if placebo:branches['placebo']=(placebo[2],placebo[3])
    base={c['behavior_signature'] for c in caps.values()};pairs=[]
    for rep in range(replicates):
        arms={};seed=int(digest([checkpoint,'affordance',rep])[:12],16)
        for name,(branch_caps,branch_worlds) in branches.items():
            result=rollout(branch_worlds,branch_caps,meta['policy'],organism.c.state()['lib'],seed,steps)
            novel=set(result['new_signatures'])-base
            arms[name]={'new_capabilities':len(novel),'new_worlds':len(result['new_worlds']),'work':result['work'],
                        'signatures':sorted(novel),'witnesses':{key:result['capabilities'][key] for key in sorted(novel)}}
        pairs.append({'replicate':rep,'arms':arms,'availability_delta':arms['with']['new_capabilities']-arms['availability_only']['new_capabilities'],
                      'lineage_delta':arms['with']['new_capabilities']-arms['lineage']['new_capabilities'],
                      'sham_equal':arms['with']==arms['sham']})
    result={'checkpoint':checkpoint,'primitive':pid,'removed_lineage':gone,
            'placebo':{'primitive':placebo[1],'distance':placebo[0],'removed':placebo[4]} if placebo else None,
            'pairs':pairs,'mean_availability_delta':mean(p['availability_delta'] for p in pairs),
            'mean_lineage_delta':mean(p['lineage_delta'] for p in pairs),'steps_per_arm':steps,
            'estimands':{'availability':'remove reusable capability but preserve existing compiled descendants/worlds',
                         'lineage':'remove capability and all known dependent capabilities/worlds'},
            'limits':'finite modeled rollout; rediscovery allowed; matched steps not compute; original worlds bounded; no economic or permanent impossibility claim'}
    if apply_credit:
        with organism.db:
            organism.db.execute('BEGIN IMMEDIATE')
            if digest(organism.export())!=checkpoint:raise ValueError('checkpoint changed')
            m=organism.meta();credit=max(-0.9,min(2,result['mean_availability_delta']/steps))
            m.setdefault('capability_credit',{})[pid]=credit;organism.put('organism_meta','config',m)
            result['applied_credit']=credit;result['validation_role']='development feedback; not independent evidence'
    organism.c.report('affordance-'+digest([checkpoint,pid,steps,replicates,apply_credit]),result)
    return result
