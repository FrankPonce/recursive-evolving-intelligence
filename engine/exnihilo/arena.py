"""Property-based innovation challenges, frozen selections, independent worker evaluation.

Archive difference is not scientific originality. Baseline-relative utility, correctness,
robustness and novelty evidence remain separate. This module performs no outreach.
"""
from __future__ import annotations
import copy
import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from . import laboratory as lab
from .cosmos import digest, dump


def case_key(case):
    # Seeds do not make the same modeled context independent again.
    return digest([case['initial'],case['errors']])


def validate_case(case):
    if not isinstance(case,dict) or set(case)!={'initial','errors','seed'}:raise ValueError('arena case schema')
    if type(case['initial']) not in (int,float) or not math.isfinite(case['initial']) or abs(case['initial'])>16:raise ValueError('initial state')
    if type(case['errors']) is not int or not 0<=case['errors']<=2 or type(case['seed']) is not int:raise ValueError('case bounds')


def validate_challenge(card):
    if not isinstance(card,dict) or not isinstance(card.get('id'),str) or not card['id'] or len(card['id'])>60 or not all(c.isascii() and (c.isalnum() or c in '-_') for c in card['id']):raise ValueError('challenge id')
    if card['id'].upper() in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(10)],*[f'LPT{i}' for i in range(10)]}:raise ValueError('reserved id')
    public=card.get('public')
    if not isinstance(public,dict) or set(public)!={'max_slots','max_work','min_symbols','min_errors'}:raise ValueError('public challenge contract')
    for key,lo,hi in [('max_slots',1,32),('max_work',1,256),('min_symbols',2,128),('min_errors',0,1)]:
        if type(public[key]) is not int or not lo<=public[key]<=hi:raise ValueError('public bounds')
    for split in ('train','test'):
        rows=card.get(split)
        if not isinstance(rows,list) or not 2<=len(rows)<=16:raise ValueError('arena cases')
        for case in rows:validate_case(case)
        if len({case_key(x) for x in rows})!=len(rows):raise ValueError('duplicate arena cases')
    if {case_key(x) for x in card['train']}&{case_key(x) for x in card['test']}:raise ValueError('arena split overlap')
    baseline=card.get('baseline')
    if not isinstance(baseline,dict) or set(baseline)!={'world','observer','errors'}:raise ValueError('explicit executable baseline required')
    lab.validate_world(baseline['world'])
    if type(baseline['errors']) is not int or baseline['errors'] not in (0,1):raise ValueError('baseline errors')
    return card


def eligible(cap,public):
    return cap.get('kind')=='codebook' and cap['primary']['slots']<=public['max_slots'] and cap['primary']['work']<=public['max_work'] and cap['symbols']>=public['min_symbols'] and cap['correctable_errors']>=public['min_errors']


def score(cap):return cap['bits_per_use']/max(1,cap['primary']['work'])


def noise(action,errors,rng):
    # Substitutions hit the raw trace before the candidate's observer runs.
    if errors>len(action):raise ValueError('more errors than trace slots')
    return [(i,rng.choice(lab.TRACE_NOISE)) for i in sorted(rng.sample(range(len(action)),errors))]


def assess(cap,cases):
    correct=0;total=0;failures=[]
    for case_index,case in enumerate(cases):
        for symbol in range(cap['symbols']):
            total+=1
            try:
                action=lab.encode(cap,symbol)
                observation=lab.observe_action(cap['world'],action,cap['observer'],cap['library'],case['initial'],noise(action,case['errors'],random.Random(case['seed']+symbol)))
                if lab.decode(cap,observation)==symbol:correct+=1
            except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:
                if len(failures)<12:failures.append({'case':case_index,'symbol':symbol,'error':str(exc)})
    return {'correct':correct,'total':total,'accuracy':correct/total if total else 0,'failures':failures}


def baseline_for(card):
    spec=card['baseline'];result=lab.discover(spec['world'],spec['observer'],{})
    matches=[c for c in result['capabilities'] if c['correctable_errors']==spec['errors']]
    if not matches:raise ValueError('baseline has no executable capability at requested robustness')
    baseline=matches[0];baseline['kind']='codebook';return baseline


def judge_frozen(bundle,holdout):
    for case in holdout:validate_case(case)
    chosen=bundle['candidate'];base=bundle['baseline'];public=bundle['public']
    candidate=assess(chosen,holdout) if chosen else None;baseline=assess(base,holdout)
    passed=bool(chosen and eligible(chosen,public) and candidate['accuracy']==1 and bundle['training_accuracy']==1)
    baseline_feasible=eligible(base,public) and baseline['accuracy']==1
    superiority=bool(passed and (not baseline_feasible or score(chosen)>score(base)+1e-12))
    return {'id':bundle['id'],'candidate':candidate,'baseline':baseline,'technical_gate':passed,
            'baseline_feasible':baseline_feasible,'better_than_baseline':superiority,
            'utility':score(chosen) if chosen else None,'baseline_utility':score(base),
            'utility_unit':'modeled bits per primary work unit',
            'distinct_from_baseline':bool(chosen and chosen['behavior_signature']!=base['behavior_signature']),
            'recombination_depth':chosen['world'].get('depth',0) if chosen else 0,
            'scientific_novelty':'UNREVIEWED','commercial_status':'UNVALIDATED',
            'status':'finite contract passed' if passed else 'failed or no candidate; research demonstration only',
            'limits':'sampled perturbations in a finite model; a different artifact is not proof of originality or an innovation competition win'}


def package(capability,report,folder):
    p=Path(folder);p.mkdir(parents=True,exist_ok=False);q=p/'exnihilo';q.mkdir()
    for name in ('__init__.py','cosmos.py','dsl.py','laboratory.py','capability_io.py'):
        shutil.copyfile(Path(__file__).parent/name,q/name)
    (p/'capability.json').write_text(json.dumps(capability,indent=2),encoding='utf-8')
    (p/'certificate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (p/'product.py').write_text("import json,sys\nfrom pathlib import Path\nfrom exnihilo.capability_io import invoke\nc=json.loads(Path(__file__).with_name('capability.json').read_text(encoding='utf-8'))\nprint(json.dumps(invoke(c,json.load(sys.stdin)),allow_nan=False))\n",encoding='utf-8')
    dossier={'stage':'technical evidence ready for human novelty/customer review' if report['technical_gate'] else 'research only',
             'candidate':capability['id'],'evidence':report,
             'competition_pitch':{'demonstration':'Encode a chosen symbol through an action preserving the declared primary invariant, then decode its measured side effect.',
                                  'claimed_advantage':'Only the measured baseline comparison in the certificate; no unverified uniqueness claim.',
                                  'missing_evidence':['independent prior-art assessment','real user or judge feedback','real deployment cost and reliability']},
             'entrepreneurship':{'customer':'hypothesis required','pricing':'not established','pilot':'operator-authorized real workflow with an existing alternative',
                                 'revenue':None,'outreach_sent':False,'deployed':False}}
    (p/'dossier.json').write_text(json.dumps(dossier,indent=2),encoding='utf-8')
    return str(p)


def evaluate(organism,manifest,outdir):
    path=Path(manifest).resolve()
    if path.stat().st_size>1000000:raise ValueError('challenge manifest size')
    cards=json.loads(path.read_text(encoding='utf-8')).get('challenges')
    if not isinstance(cards,list) or not 1<=len(cards)<=12:raise ValueError('challenge count')
    for card in cards:validate_challenge(card)
    if len({c['id'].casefold() for c in cards})!=len(cards):raise ValueError('duplicate challenge id')
    out=Path(outdir)
    if out.exists():raise ValueError('fresh result directory required')
    state=organism.export();checkpoint=digest(state);caps=state['capability_records'];selection=[]
    # Candidate selection uses public contract and training cases only.
    for card in cards:
        pool=[c for c in caps.values() if eligible(c,card['public'])]
        ranked=[]
        for cap in pool:
            training=assess(cap,card['train']);ranked.append((training['accuracy'],score(cap),-len(dump(cap)),cap['id'],cap))
        chosen=max(ranked,key=lambda row:row[:4]) if ranked else None
        selection.append({'id':card['id'],'public':card['public'],'candidate':chosen[-1] if chosen else None,
                          'training_accuracy':chosen[0] if chosen else 0,'baseline':baseline_for(card)})
    fingerprint=digest([checkpoint,cards,selection]);tests={case_key(case) for card in cards for case in card['test']};training={case_key(case) for card in cards for case in card['train']}
    if any(case['initial']==0 and case['errors']==0 for card in cards for case in card['test']):raise ValueError('holdout repeats discovery context')
    if tests&training:raise ValueError('cross-challenge train/test overlap')
    with organism.db:
        organism.db.execute('BEGIN IMMEDIATE')
        if digest(organism.export())!=checkpoint:raise ValueError('checkpoint changed during selection')
        organism.db.execute('CREATE TABLE IF NOT EXISTS arena_usage (id TEXT PRIMARY KEY,batch TEXT NOT NULL)')
        used=dict(organism.db.execute('SELECT id,batch FROM arena_usage'))
        if training&used.keys() or any(k in used and used[k]!=fingerprint for k in tests):raise ValueError('arena holdout already consumed; use genuinely fresh cases')
        organism.db.executemany('INSERT OR IGNORE INTO arena_usage VALUES (?,?)',[(k,fingerprint) for k in sorted(tests)])
        organism.c.db.execute('INSERT OR IGNORE INTO reports VALUES (?,?)',('arena-freeze-'+fingerprint,dump({'checkpoint':checkpoint,'selection':selection,'manifest_hash':digest(cards)})))
    out.mkdir(parents=True);(out/'frozen.json').write_text(json.dumps({'checkpoint':checkpoint,'batch':fingerprint,'selection':selection},indent=2),encoding='utf-8')
    reports=[]
    for bundle,card in zip(selection,cards):
        # A separate interpreter receives only immutable candidates and evaluation cases.
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);(tmp/'bundle.json').write_text(dump(bundle),encoding='utf-8');(tmp/'holdout.json').write_text(dump(card['test']),encoding='utf-8')
            process=subprocess.run([sys.executable,'-I',str(Path(__file__).with_name('arena_worker.py')),str(tmp/'bundle.json'),str(tmp/'holdout.json')],capture_output=True,text=True,timeout=30,check=True)
            report=json.loads(process.stdout)
        if bundle['candidate']:report['prototype']=package(bundle['candidate'],report,out/card['id'])
        reports.append(report)
    result={'checkpoint':checkpoint,'batch':fingerprint,'challenges':reports,'research_claim':'finite independently executed challenge evidence; not demonstrated real-world invention'}
    (out/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    organism.c.report('arena-result-'+fingerprint,result)
    return result
