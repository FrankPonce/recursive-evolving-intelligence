"""Evidence-backed dossier builder. Local evidence only; not a market or revenue verifier."""
import hashlib,json
from pathlib import Path
from urllib.parse import urlparse

def dossier(validation, evidence_manifest, out):
    report=json.loads(Path(validation).read_text()); manifest=Path(evidence_manifest).resolve(); data=json.loads(manifest.read_text())
    if report.get('commercial_status')!='UNVALIDATED' or not isinstance(report.get('results'),list): raise ValueError('expected frozen validation report')
    cards=data.get('evidence'); assumptions=data.get('assumptions',{})
    if not isinstance(cards,list) or len(cards)>1000: raise ValueError('invalid evidence list')
    root=manifest.parent; verified=[]
    for c in cards:
        required=('demand_id','url','snapshot','quote','observed_at','kind')
        if any(not isinstance(c.get(k),str) or not c[k].strip() for k in required): raise ValueError('evidence fields missing')
        if urlparse(c['url']).scheme not in ('http','https') or not urlparse(c['url']).netloc: raise ValueError('source URL must be http(s)')
        if c['kind'] not in ('procurement','job_posting','issue','price','customer_statement','other'): raise ValueError('unknown evidence kind')
        p=(root/c['snapshot']).resolve()
        if not p.is_relative_to(root) or not p.is_file() or p.stat().st_size>5_000_000: raise ValueError('snapshot must be a local file under manifest folder, max 5 MB')
        raw=p.read_bytes(); matched=c['quote'] in raw.decode('utf-8')
        verified.append({**c,'snapshot_sha256':hashlib.sha256(raw).hexdigest(),'quote_present':matched,'source_authenticity':'unverified; local snapshot supplied by operator'})
    candidates=[]
    for r in report['results']:
        d=r['demand']; refs=[x for x in verified if x['demand_id']==d['id'] and x['quote_present']]
        a=assumptions.get(d['id'],{}); fields=('monthly_price','monthly_variable_cost','monthly_fixed_cost')
        if a and (set(a)!=set(fields) or any(type(a[k]) not in (int,float) or not 0<=a[k]<=1e9 for k in fields)): raise ValueError('invalid scenario assumptions')
        scenario=None
        if a:
            import math
            margin=a['monthly_price']-a['monthly_variable_cost']; scenario={**a,'contribution_per_customer':margin,'break_even_customers':math.ceil(a['monthly_fixed_cost']/margin) if margin>0 else None,'warning':'assumptions, not observed prices or costs'}
        candidates.append({'demand':d,'trial_id':r.get('trial_id'),'technical_gate':r['technical_gate'],'synthetic_test':report.get('synthetic'), 'evidence':refs,'pricing_scenario':scenario,'next_test':{'action':'Human-approved buyer interview or paid pilot; compare against current process and measure side effects','success_condition':'Document a real buyer commitment, actual delivery cost, and payment; do not infer from snapshot'},'stage':'technical hypothesis with source excerpt' if r['technical_gate'] and refs else 'insufficient evidence','commercial_status':'UNVALIDATED'})
    result={'validation_sha256':hashlib.sha256(Path(validation).read_bytes()).hexdigest(),'candidates':candidates,'warning':'No website accessed, no evidence authenticity checked, no outreach or spending performed.'}; Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n'); return result
