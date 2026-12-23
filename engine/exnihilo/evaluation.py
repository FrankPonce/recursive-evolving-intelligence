"""Predeclared finite tasks, matched-budget comparisons and controlled ablations.

Only training rewards reach the search. Panels are evaluated after a run; repeating
this benchmark makes it development evidence. Wall time includes proposal generation
and persistence in benchmark(), and excludes setup and post-run evaluation.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import math
import platform
import random
import sys
import time
from pathlib import Path
from statistics import mean
from .cosmos import (partition, redundant, replay_program, compose_world, dump,
                     Cosmos, initial_cases, step, status, clean_credit, ablate,
                     frontier_signatures, reach_tasks, task_witnesses, digest, bounded)

MODES = ('adaptive', 'economy', 'grounded', 'portfolio', 'fixed', 'random', 'random6')


def validate_budget(steps, seconds):
    if type(steps) is not int or not 1 <= steps <= 100000:
        raise ValueError('steps must be 1..100000')
    if seconds is not None and (type(seconds) not in (int, float) or not math.isfinite(seconds) or not 0 < seconds <= 3600):
        raise ValueError('seconds must be finite and in (0, 3600]')


def panels():
    """Independent Python oracles; no calls to the interpreter under evaluation."""
    texts = ['tangerine plum tangerine', 'FOUR words live here', 'aa bb cc aa bb', 'a compact sentence now', 'Repeat Repeat once', 'violet indigo violet blue']
    lists = [[11, 13, 11, 19], [21, 30, 24, 21], [14, 14, 14, 17], [31, 20, 27, 31], [6, 16, 26, 36], [15, 5, 25, 15]]
    records = [[{'a': 100+i, 'b': i%3}, {'a': 110+i, 'b': (i+1)%3}] for i in range(6)]
    tasks = [
        ('distinct-characters', 'text', texts, lambda x: len(set(x))),
        ('word-count', 'text', texts, lambda x: len(x.split())),
        ('unique-words', 'text', texts, lambda x: list(dict.fromkeys(x.split()))),
        ('adjacent', 'list', lists, lambda x: [list(t) for t in zip(x, x[1:])]),
        ('sum-unique', 'list', lists, lambda x: sum(dict.fromkeys(x))),
        ('net-change', 'list', lists, lambda x: x[-1]-x[0]),
        ('columns', 'records', records, lambda x: {k:[row.get(k) for row in x] for k in sorted({k for row in x for k in row})}),
    ]
    return [{'id': name, 'root': root, 'cases': [{'input': x, 'output': oracle(x)} for x in xs]} for name,root,xs,oracle in tasks]


def _dsort(xs):
    return sorted(xs,key=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')))


def deep_panels():
    """Tasks whose shortest known DSL program needs 4-5 operators.

    Oracles are plain Python. DSL `sort` orders by JSON text, so the oracle does too.
    Reference programs exist only to prove reachability in tests; search never sees them.
    """
    texts=['Plum plum Kiwi kiwi fig','Some SOME words','Alpha beta ALPHA Gamma beta delta','Tiny tiny TINY','Red Blue green BLUE red Pink Teal','Echo echo Delta foxtrot']
    lists=[[17,3,11,3,29],[40,8,24,16,8,56],[5,50,35],[12,90,45,12,33,71,2],[61,7,34],[9,27,18,63,36,45]]
    records=[[{'a':200+3*j,'b':(i*j)%3} for j in range(i)]+[{'c':'x'*i}] for i in range(1,7)]
    def gaps(x):
        y=_dsort(x);return [b-a for a,b in zip(y,y[1:])]
    def cells(x):
        keys=sorted({k for r in x for k in r})
        return len(dict.fromkeys(json.dumps(r.get(k)) for k in keys for r in x))
    tasks=[
        ('distinct-lower-words','text',texts,lambda x:len(dict.fromkeys(x.lower().split())),['length',['unique',['words',['lower',['input']]]]]),
        ('sorted-distinct-lower-words','text',texts,lambda x:_dsort(dict.fromkeys(x.lower().split())),['sort',['unique',['words',['lower',['input']]]]]),
        ('distinct-lower-chars','text',texts,lambda x:len(dict.fromkeys(x.lower())),['length',['unique',['chars',['lower',['input']]]]]),
        ('descending-distinct-lower-chars','text',texts,lambda x:_dsort(dict.fromkeys(x.lower()))[::-1],['reverse',['sort',['unique',['chars',['lower',['input']]]]]]),
        ('distinct-sorted-gaps','list',lists,lambda x:len(dict.fromkeys(gaps(x))),['length',['unique',['delta',['sort',['input']]]]]),
        ('sum-distinct-sorted-gaps','list',lists,lambda x:sum(dict.fromkeys(gaps(x))),['sum',['unique',['delta',['sort',['input']]]]]),
        ('distinct-cell-values','records',records,cells,['length',['unique',['flatten',['values',['columns',['input']]]]]]),
    ]
    return [{'id':name,'root':root,'cases':[{'input':v,'output':oracle(v)} for v in xs],'reference':ref} for name,root,xs,oracle,ref in tasks]


def suites():
    base = initial_cases()
    # A second distribution with different text vocabulary, list lengths and records.
    shifted = {
        'text': {'train': [f'item{i} ITEM{i} item{i} group{i%2}' for i in range(6)],
                 'probe': [f'node{i} NODE{i} node{i} group{i%3}' for i in range(20,26)]},
        'list': {'train': [[i, i+3, i, i-2, i+7] for i in range(40,46)],
                 'probe': [[i, i-4, i+1, i, i+8] for i in range(60,66)]},
        'records': {'train': [[{'a': i+j, 'b': j%2, 'c': str(i)} for j in range(3)] for i in range(40,46)],
                    'probe': [[{'a': i+j, 'b': j%3, 'c': str(i)} for j in range(4)] for i in range(60,66)]},
    }
    return {'original-synthetic': base, 'shifted-synthetic': shifted}


def distinctions(s,probes):
    """Encoding-invariant diversity: distinct input partitions per root on probe inputs.

    Re-encodings (render, self-pairing) induce the same partition as their source, so
    they add nothing. Evaluation only; probes never reach search. Ceiling is the number
    of partitions of the probe set (Bell(6)=203 per root here).
    """
    found=set()
    for t in s['trials']:
        if not t.get('ok') or t['world'] not in s['worlds']:continue
        w=s['worlds'][t['world']]
        try:
            if redundant(compose_world(w,t['program'])):continue
            out=[replay_program(w,t['program'],x,s['lib']) for x in probes[w['root']]['probe']]
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):continue
        part=partition(out)
        if len(set(part))>1:found.add((w['root'],part))
    return len(found)


def summary(rows):
    return {mode: {key: mean(r[key] for r in rows if r['mode']==mode)
                   for key in ('trials','seconds','semantics','distinctions','effects','tasks','deep_tasks','work_units','probe_failures')}
            for mode in MODES}


def paired_interval(values):
    if not values:return None
    rng=random.Random(0)
    boot=sorted(mean(rng.choices(values,k=len(values))) for _ in range(2000))
    return {'mean':mean(values),'n':len(values),'bootstrap_95_percentile':[boot[49],boot[1949]],
            'note':'descriptive paired seed bootstrap; small samples and multiple metrics, not confirmatory evidence'}


def source_fingerprint():
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(__file__).parent.glob('*.py'))}


def benchmark(outdir, seeds=(11,42,73,101,137), steps=100, seconds=1.0):
    validate_budget(steps,seconds)
    if seconds is None:raise ValueError('benchmark time budget required')
    if not seeds or len(set(seeds))!=len(seeds) or len(seeds)>30 or any(type(s) is not int for s in seeds):raise ValueError('unique integer seeds required')
    out=Path(outdir);out.mkdir(parents=True,exist_ok=False)
    panel=panels();deep=[{k:v for k,v in t.items() if k!='reference'} for t in deep_panels()];all_suites=suites();rows=[]
    protocol={'schema':'exnihilo-benchmark-v1','seeds':list(seeds),'steps':steps,'seconds':seconds,
              'modes':list(MODES),'cases':all_suites,'panel':panel,'deep_panel':deep,'python':sys.version,'platform':platform.platform(),
              'source_sha256':source_fingerprint(),
              'limits':'Synthetic finite tasks; no novelty or commercial claim. Timed budgets checked between trials; last trial may overrun. Work units exclude proposal and SQLite costs; wall time includes both. Evaluation is outside search budgets.'}
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8')
    # Protocol and labels are frozen on disk before any search starts.
    for suite,cases in all_suites.items():
        for budget in ('trials','time'):
            for seed in seeds:
                order=list(MODES);random.Random(seed).shuffle(order)
                for mode in order:
                    c=Cosmos.init(out/f'{suite}-{budget}-{seed}-{mode}.sqlite',cases,seed)
                    start=time.perf_counter();done=0;cap=steps if budget=='trials' else 100000
                    try:
                        while done<cap:
                            if budget=='time' and time.perf_counter()-start>=seconds:break
                            c.step(mode);done+=1
                        elapsed=time.perf_counter()-start;s=c.state()
                        sem,eff,valid,bad=frontier_signatures(s,c.probes())
                        witnesses=task_witnesses(s,panel);deep_witnesses=task_witnesses(s,deep)
                        row={'suite':suite,'budget':budget,'seed':seed,'mode':mode,'seconds':elapsed,
                             'semantics':len(sem),'distinctions':distinctions(s,c.probes()),'effects':len(eff),'tasks':len(witnesses),'deep_tasks':len(deep_witnesses),'deep_witnesses':deep_witnesses,
                             'witnesses':witnesses,'probe_failures':bad,'work_units':sum(t['work']['units'] for t in s['trials']),
                             'trial_cap_reached':budget=='time' and done==cap,**status(s)}
                        rows.append(row)
                        (out/'runs.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
                    finally:c.close()
    groups={}
    for suite in all_suites:
        for budget in ('trials','time'):
            group=[r for r in rows if r['suite']==suite and r['budget']==budget]
            pairs={}
            for focal,comparator in (('economy','adaptive'),('economy','random'),('grounded','random'),('grounded','random6'),('grounded','economy'),('portfolio','random'),('portfolio','grounded')):
                for metric in ('semantics','distinctions','tasks','deep_tasks'):
                    values=[next(r[metric] for r in group if r['seed']==seed and r['mode']==focal)-
                            next(r[metric] for r in group if r['seed']==seed and r['mode']==comparator) for seed in seeds]
                    pairs[f'{focal}-minus-{comparator}-{metric}']=paired_interval(values)
            groups[f'{suite}/{budget}']={'means':summary(group),'paired_differences':pairs}
    result={'protocol_sha256':hashlib.sha256((out/'protocol.json').read_bytes()).hexdigest(),
            'groups':groups,'runs':len(rows),'conclusion':'Inspect all modes, tasks and budgets. Do not infer open-ended invention from diversity counts.'}
    (out/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


def controlled_causal(c,pid,steps=30,replicates=3,seconds=None):
    """Archive ablation, structurally matched placebo, and exact sham control.

    Placebo matches removed primitive/world counts as closely as available. This
    remains an archive-level intervention, not isolated primitive semantics.
    """
    validate_budget(steps,seconds)
    if type(replicates) is not int or not 1<=replicates<=20:raise ValueError('replicate budget')
    s=c.state();mode=s.get('mode','adaptive')
    if mode not in ('adaptive','economy','grounded','portfolio') or pid not in s['lib']:raise ValueError('adaptive/economy primitive required')
    probes=c.probes();original=clean_credit(copy.deepcopy(s));control,gone=ablate(original,pid)
    target=(len(gone['primitives']),len(gone['worlds']));choices=[]
    # Matching uses structure only, never rollout outcomes.
    for other in sorted(s['lib']):
        if other==pid:continue
        branch,removed=ablate(original,other)
        distance=abs(len(removed['primitives'])-target[0])+abs(len(removed['worlds'])-target[1])
        choices.append((distance,other,branch,removed))
    placebo=min(choices,key=lambda x:(x[0],x[1])) if choices else None
    branches={'with':original,'without':clean_credit(control),'sham':copy.deepcopy(original)}
    if placebo:branches['placebo']=clean_credit(placebo[2])
    base_sem,_,_,_=frontier_signatures(original,probes);panel=panels() if set(s['worlds'])>=set(initial_cases()) else []
    # Built-in diagnostic panel must be disjoint; skip it for incompatible user roots.
    seen={digest(x) for w in s['worlds'].values() for x in w['train']}
    panel=[t for t in panel if not any(digest(e['input']) in seen for e in t['cases'])]
    base_tasks=reach_tasks(original,panel);results=[]
    for rep in range(replicates):
        records={};order=list(branches);random.Random(rep).shuffle(order)
        for name in order:
            branch=copy.deepcopy(branches[name]);start=time.perf_counter();done=0
            cap=steps if seconds is None else 100000
            while done<cap and (seconds is None or time.perf_counter()-start<seconds):
                step(branch,seed=int(digest([s['seed'],'controlled',rep,done])[:16],16),mode=mode);done+=1
            elapsed=time.perf_counter()-start
            sem,_,_,bad=frontier_signatures(branch,probes,s['trial'])
            tasks=reach_tasks(branch,panel,s['trial'])-base_tasks
            records[name]={'new_semantics':len(sem-base_sem),'new_tasks':sorted(tasks),'steps':done,
                           'seconds':elapsed,'probe_failures':bad,'state_hash':digest(branch),
                           'work_units':sum(t['work']['units'] for t in branch['trials'] if t['trial']>s['trial'])}
        results.append({'replicate':rep,'arms':records,'with_minus_without':records['with']['new_semantics']-records['without']['new_semantics'],
                        'with_minus_sham':records['with']['new_semantics']-records['sham']['new_semantics'],
                        'sham_state_equal':records['with']['state_hash']==records['sham']['state_hash']})
    return {'checkpoint':digest(s),'probes':digest(probes),'primitive':pid,'ablation':gone,
            'placebo':{'primitive':placebo[1],'structural_distance':placebo[0],'ablation':placebo[3]} if placebo else None,
            'budget':{'steps':steps if seconds is None else None,'seconds':seconds},'replicates':results,
            'paired_delta':paired_interval([r['with_minus_without'] for r in results]),
            'limitations':'Archive-level intervention, not proof of unique or permanently inaccessible capability. Placebo may overlap target ancestry. Timed shams may differ due to scheduling; trial-matched shams must match exactly. No credit applied.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='command',required=True)
    a=sp.add_parser('benchmark');a.add_argument('outdir');a.add_argument('--steps',type=int,default=100);a.add_argument('--seconds',type=float,default=1);a.add_argument('--seeds',type=int,nargs='+',default=[11,42,73,101,137])
    a=sp.add_parser('causal');a.add_argument('--db',required=True);a.add_argument('--primitive',required=True);a.add_argument('--steps',type=int,default=30);a.add_argument('--replicates',type=int,default=3);a.add_argument('--seconds',type=float);a.add_argument('--out',required=True)
    a=p.parse_args(argv)
    if a.command=='benchmark':result=benchmark(a.outdir,a.seeds,a.steps,a.seconds)
    else:
        c=Cosmos(a.db)
        try:result=controlled_causal(c,a.primitive,a.steps,a.replicates,a.seconds)
        finally:c.close()
        with Path(a.out).open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
