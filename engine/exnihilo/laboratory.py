"""Finite intervention laboratory: purpose-free controllable effects and derived worlds.

Scheduling and permutation adapters are illustrative models, not claims of new physics.
Every capability is a finite executable witness with an explicit primary invariant.
"""
from __future__ import annotations
import copy
import itertools
import math
import random
from .cosmos import IDENT, bounded, digest, dump, execute, refs, size, infer

MAX_ACTIONS=128
MAX_TRACE=32
MAX_WORLDS=40
MAX_CAPABILITIES=160


def validate_world(world):
    if not isinstance(world,dict) or world.get('family') not in ('schedule','permutation','table'):
        raise ValueError('world family')
    law=world.get('law',{})
    if not {'gain','memory','delay'}<=set(law) or not set(law)<={'gain','memory','delay','transform'}:raise ValueError('law fields')
    if 'transform' in law:
        # Cross-engine physics: a discovered base-operator list->list program acting on
        # the observable trace. It never touches the primary invariant (the action).
        t=law['transform']
        if size(t)>12 or refs(t):raise ValueError('physics transform must be a small base-operator program')
        if infer(t,'list',{})!='list':raise ValueError('physics transform must map list to list')
    if type(law['gain']) is not int or not 1<=law['gain']<=4:raise ValueError('gain')
    if type(law['memory']) not in (int,float) or law['memory'] not in (0,0.5,1):raise ValueError('memory')
    if type(law['delay']) is not int or not 0<=law['delay']<=2:raise ValueError('delay')
    if type(world.get('depth',0)) is not int or not 0<=world.get('depth',0)<=3:raise ValueError('world depth')
    if world['family']=='schedule':
        if type(world.get('n')) is not int or not 3<=world['n']<=8 or type(world.get('k')) is not int or not 1<=world['k']<world['n']:raise ValueError('schedule bounds')
    elif world['family']=='permutation':
        if type(world.get('n')) is not int or not 3<=world['n']<=5:raise ValueError('permutation bounds')
    else:
        actions=world.get('actions')
        if not isinstance(actions,list) or not 2<=len(actions)<=MAX_ACTIONS:raise ValueError('table actions')
        for a in actions:validate_action(a)
        if len({len(a) for a in actions})!=1 or len({dump(sorted(a)) for a in actions})!=1:raise ValueError('primary invariant differs between table actions')
        if len({dump(a) for a in actions})!=len(actions):raise ValueError('duplicate actions')
    return world


def validate_action(action):
    if not isinstance(action,list) or not 1<=len(action)<=MAX_TRACE or any(type(v) is not int or not 0<=v<=8 for v in action):raise ValueError('action bounds')


def actions(world):
    validate_world(world)
    if world['family']=='schedule':
        n,k=world['n'],world['k'];result=[]
        for indexes in itertools.combinations(range(n),k):
            selected=set(indexes);result.append([int(i in selected) for i in range(n)])
    elif world['family']=='permutation':result=[list(p) for p in itertools.permutations(range(world['n']))]
    else:result=copy.deepcopy(world['actions'])
    return result[:MAX_ACTIONS]


def primary(action):
    # Exact conservation of the action multiset, not a claim of real-world cost equality.
    return {'multiset':sorted(action),'slots':len(action),'work':sum(action)}


TRACE_NOISE=(-1,99)


def canon(value):
    """Numerically equal observations must compare equal (0.0 == 0)."""
    if isinstance(value,list):return [canon(v) for v in value]
    if isinstance(value,dict):return {k:canon(v) for k,v in value.items()}
    if type(value) is float and value.is_integer() and abs(value)<2**53:return int(value)
    return value


def simulate(world,action,initial=0):
    validate_world(world);validate_action(action)
    if type(initial) not in (int,float) or not math.isfinite(initial) or abs(initial)>16:raise ValueError('initial state')
    if action not in actions(world):raise ValueError('action outside world contract')
    law=world['law'];state=initial;trace=[]
    delayed=[0]*law['delay']+action
    for value in delayed[:len(action)]:
        state=law['memory']*state+law['gain']*value;trace.append(canon(state))
    if 'transform' in law:
        out=execute(law['transform'],trace,{})
        if not isinstance(out,list) or len(out)!=len(trace) or any(type(v) not in (int,float) for v in out):raise ValueError('physics transform changed trace shape')
        trace=canon(out)
    bounded(trace)
    return {'trace':trace,'primary':primary(action),'peak':max(trace),'variation':sum(abs(b-a) for a,b in zip(trace,trace[1:])),'terminal':trace[-1]}


def world_id(world):return 'lab_'+digest(world)[:24]


def seed_worlds():
    roots=[{'family':'schedule','n':4,'k':2,'law':{'gain':1,'memory':0,'delay':0},'depth':0,'parents':[]},
           {'family':'permutation','n':4,'law':{'gain':1,'memory':0,'delay':0},'depth':0,'parents':[]}]
    return {world_id(w):w for w in roots}


def distance(a,b):
    # Hamming distance gives a declared finite substitution-error contract.
    if isinstance(a,list) and isinstance(b,list) and len(a)==len(b):return sum(dump(x)!=dump(y) for x,y in zip(a,b))
    return int(dump(a)!=dump(b))


def decode(capability,observation):
    bounded(observation)
    distances=[distance(observation,x) for x in capability['observations']]
    best=min(distances);winners=[i for i,v in enumerate(distances) if v==best]
    if len(winners)!=1 or best>capability.get('decode_radius',capability['correctable_errors']):raise ValueError('ambiguous or out-of-contract observation')
    return winners[0]


def encode(capability,symbol):
    if type(symbol) is not int or not 0<=symbol<len(capability['actions']):raise ValueError('symbol outside finite alphabet')
    return copy.deepcopy(capability['actions'][symbol])


def observe_action(world,action,observer,library,initial=0,noise=()):
    """Noise substitutes raw trace slots BEFORE measurement, so an observer that
    merely duplicates its input cannot manufacture error correction."""
    trace=simulate(world,action,initial)['trace']
    for index,value in noise:
        if type(index) is not int or not 0<=index<len(trace):raise ValueError('noise position')
        trace[index]=value
    return canon(execute(observer,trace,library))


def trace_robust(capability,library=None):
    """Exhaustive single-substitution check on the physical trace."""
    library=capability['library'] if library is None else library
    for symbol,action in enumerate(capability['actions']):
        for index in range(len(action)):
            for value in TRACE_NOISE:
                try:
                    if decode(capability,observe_action(capability['world'],action,capability['observer'],library,0,[(index,value)]))!=symbol:return False
                except (ValueError,TypeError,KeyError,OverflowError,RecursionError):return False
    return True


def dependencies(program,library):
    needed=set(refs(program));pending=list(needed)
    while pending:
        pid=pending.pop()
        if pid not in library:raise ValueError('missing observer primitive')
        for dep in refs(library[pid]['program']):
            if dep not in needed:needed.add(dep);pending.append(dep)
    return {pid:copy.deepcopy(library[pid]) for pid in sorted(needed)}


def discover(world,observer,library,seed=0):
    """Intervene, repeat in shuffled order, reject unstable measurements, archive negatives.

    Greedy codebooks are witnesses, never a claim of maximum channel capacity.
    No market purpose or challenge score participates in admission.
    """
    validate_world(world);size(observer);space=actions(world);measured=[];failures=[]
    for index,action in enumerate(space):
        try:measured.append((action,observe_action(world,action,observer,library)))
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:failures.append({'action':index,'error':str(exc)})
    shuffled=list(measured);random.Random(seed).shuffle(shuffled)
    for action,observation in shuffled:
        if dump(observe_action(world,action,observer,library))!=dump(observation):raise ValueError('unreproducible effect')
    unique={}
    for action,observation in measured:unique.setdefault(dump(observation),(action,observation))
    rows=list(unique.values());capabilities=[]
    # Distinguishability and robustness are independent resource dimensions.
    for error_budget in (0,1):
        chosen=[]
        for row in rows:
            if all(distance(row[1],other[1])>=2*error_budget+1 for other in chosen):chosen.append(row)
        if len(chosen)<2:continue
        minimum=min(distance(a[1],b[1]) for a,b in itertools.combinations(chosen,2))
        body={'world':copy.deepcopy(world),'observer':copy.deepcopy(observer),'library':dependencies(observer,library),
              'actions':[a for a,o in chosen],'observations':[o for a,o in chosen],
              'primary':primary(chosen[0][0]),'correctable_errors':error_budget,'decode_radius':(minimum-1)//2,'noise_model':'single raw-trace substitution, values '+str(list(TRACE_NOISE)),
              'minimum_distance':minimum,'symbols':len(chosen),'bits_per_use':math.log2(len(chosen)),
              'initial_state_contract':0,'parents':sorted(set(world.get('parents',[]))|refs(observer)),
              'status':'modeled_controllable_effect','purpose':None,
              'limits':'finite modeled witness; no physical, economic or global novelty claim'}
        body['id']='cap_'+digest([world,observer,body['actions'],error_budget])[:24]
        body['behavior_signature']=digest([world,body['observations'],error_budget])
        for i,action in enumerate(body['actions']):
            assert decode(body,observe_action(world,action,observer,library))==i
        if error_budget and not trace_robust(body,library):
            failures.append({'error_budget':error_budget,'error':'observation-space distance did not survive raw-trace noise'});continue
        capabilities.append(body)
    return {'capabilities':capabilities,'tested_actions':len(space),'valid_actions':len(measured),'distinct_effects':len(rows),
            'failures':failures,'outcome':'controllable' if capabilities else 'no_distinguishable_control',
            'observer':observer,'world':world_id(world),'development_only':True}


def mutate_world(world,rng):
    child=copy.deepcopy(world);family=child['family']
    if family=='schedule' and rng.random()<0.5:
        child['n']=max(3,min(8,child['n']+rng.choice([-1,1])))
        child['k']=max(1,min(child['n']-1,child['k']+rng.choice([-1,0,1])))
    elif family=='permutation' and rng.random()<0.5:child['n']=max(3,min(5,child['n']+rng.choice([-1,1])))
    else:
        key=rng.choice(['gain','memory','delay']);child['law'][key]=rng.choice({'gain':[1,2,3,4],'memory':[0,0.5,1],'delay':[0,1,2]}[key])
    validate_world(child);return child


def compose_world(first,second,mode='concatenate'):
    if mode not in ('concatenate','interleave'):raise ValueError('composition mode')
    depth=1+max(first['world'].get('depth',0),second['world'].get('depth',0))
    if depth>3:raise ValueError('derived world depth')
    combined=[]
    for a,b in itertools.product(first['actions'],second['actions']):
        if mode=='interleave':
            if len(a)!=len(b):raise ValueError('interleave lengths')
            action=[x for pair in zip(a,b) for x in pair]
        else:action=a+b
        if len(action)>MAX_TRACE:raise ValueError('composite trace bound')
        combined.append(action)
        if len(combined)>=64:break
    combined=list({dump(a):a for a in combined}.values())
    world={'family':'table','actions':combined,'law':{'gain':1,'memory':0,'delay':0},
           'depth':depth,'parents':sorted({first['id'],second['id']}),'composition':mode}
    validate_world(world);return world


def derived_world(capability):
    depth=capability['world'].get('depth',0)+1
    if depth>3:raise ValueError('derived world depth')
    world={'family':'table','actions':copy.deepcopy(capability['actions']),
           'law':copy.deepcopy(capability['world']['law']),'depth':depth,'parents':[capability['id']]}
    validate_world(world);return world


def relational_resources(capabilities):
    groups={};result=[]
    for cap in capabilities:groups.setdefault(dump(cap['primary']),[]).append(cap)
    for group in groups.values():
        if len(group)<2:continue
        for a,b in itertools.combinations(group,2):
            if a['symbols']==b['symbols'] and a['correctable_errors']==b['correctable_errors']:continue
            result.append({'id':'resource_'+digest(sorted([a['id'],b['id']]))[:24],
                           'capabilities':[a['id'],b['id']],'invariant':a['primary'],
                           'exchange_units':{'distinguishable_symbols':[a['symbols'],b['symbols']],
                                             'correctable_substitutions':[a['correctable_errors'],b['correctable_errors']]},
                           'status':'modeled tradeoff; no price or market value established'})
            if len(result)>=128:return result
    return result
