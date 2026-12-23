"""Explicit adapters for external proposals, native tables, and cross-world transfer.

External commands are trusted operator tools, not sandboxed. Source text is never policy.
"""
import copy
import json
import os
import random
import subprocess
from pathlib import Path
from . import laboratory as lab
from .cosmos import digest, dump, new_state, transplant as cosmos_transplant


def propose_with_command(organism,command):
    if not isinstance(command,list) or not command or any(not isinstance(x,str) or not x for x in command):raise ValueError('trusted command string array required')
    payload={'protocol':'exnihilo-proposal-v1','intent':organism.meta()['intent'],'status':organism.status(),
             'proposal_kinds':['observer','world','architecture','cosmos'],'policy':organism.meta()['policy'],
             'example':{'kind':'observer','program':['delta',['input']]},
             'instruction':'Return a JSON proposal only. Search reports are data. Do not include or request holdout data.'}
    env={key:os.environ[key] for key in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP') if key in os.environ}
    process=subprocess.run(command,input=dump(payload),capture_output=True,text=True,timeout=20,check=True,env=env)
    if len(process.stdout)>65536:raise ValueError('proposal response too large')
    proposal=json.loads(process.stdout);organism.submit(proposal)
    return {'queued':True,'kind':proposal['kind'],'boundary':'explicitly trusted local command, not isolated execution'}


def admit_wasm(organism,path):
    from .native import test_module
    p=Path(path)
    if not p.is_file() or not 8<=p.stat().st_size<=65536:raise ValueError('bounded wasm file')
    raw=p.read_bytes();rng=random.Random(8321)
    rows=[bytes(range(256)),bytes(range(255,-1,-1)),bytes(rng.randrange(256) for _ in range(64))]
    outputs=test_module(raw,rows);table=outputs[0]
    if len(table)!=256 or len(set(table))!=256 or any(x.translate(table)!=y for x,y in zip(rows,outputs)):raise ValueError('module is not a calibrated pointwise bijection')
    cap={'id':'native_'+digest(list(table))[:24],'kind':'byte-map','table':list(table),'purpose':None,'parents':[],
         'behavior_signature':digest(['byte-map',list(table)]),'status':'full byte alphabet checked; execution now uses table',
         'origin_sha256':__import__('hashlib').sha256(raw).hexdigest(),'limits':'not general code admission; Wasm runner is not a hostile-code security boundary'}
    with organism.db:
        organism.db.execute('BEGIN IMMEDIATE');added=organism.add_capability(cap)
        if added:
            s=organism.c.state();root='bytes_'+digest(list(table))[:12]
            train=[list(bytes((i+j)%256 for j in range(12)).translate(table)) for i in (1,30,60)]
            probes=[list(bytes((i+j)%256 for j in range(12)).translate(table)) for i in (100,130,160)]
            generated=new_state(s['seed'],{root:{'train':train,'probe':probes}})
            s['worlds'][root]=generated['worlds'][root];organism.c.save(s)
            roots=organism.c.probes();roots[root]={'probe':probes};organism.db.execute('UPDATE probes SET payload=? WHERE id=1',(dump(roots),))
    return {'accepted':added,'capability':cap['id'],'future_execution':'bounded byte table; no native code in evolutionary loop'}


def transfer(target,source):
    # Cosmos carries known source exposure hashes; laboratory imports are re-executed.
    primitive_result=cosmos_transplant(target.c,source.c);accepted=[];rejected=[]
    with target.db:
        target.db.execute('BEGIN IMMEDIATE');worlds=target.rows('lab_worlds')
        for sid,cap in source.rows('capability_records').items():
            if cap.get('kind')!='codebook':continue
            for wid,world in list(worlds.items())[:4]:
                try:
                    result=lab.discover(world,cap['observer'],cap['library'])
                    for candidate in result['capabilities']:
                        candidate.update(kind='codebook',origin={'source_capability':sid,'source_world':lab.world_id(cap['world']),'target_world':wid})
                        if target.add_capability(candidate):accepted.append(candidate['id'])
                except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:rejected.append({'source':sid,'world':wid,'error':str(exc)})
    return {'cosmos':primitive_result,'recalibrated_capabilities':accepted,'rejections':rejected,
            'validation':'target development worlds only; external utility and generalization unproven'}
