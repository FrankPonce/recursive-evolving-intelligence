"""Reproducible, bounded V4 demonstration. No network/model required.
Actual data: short derived samples from distinct Python standard-library files.
Tasks predeclared before discovery; customer hypotheses are not verified demand.
"""
from pathlib import Path
import sys,sysconfig,json,time,collections,subprocess
from statistics import mean
from exnihilo.cosmos import *

def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def real_inputs():
    p=Path(sysconfig.get_path('stdlib'))
    files=['abc.py','argparse.py','ast.py','base64.py','bisect.py','calendar.py','cmd.py','code.py','codecs.py','contextlib.py','copy.py','csv.py','dataclasses.py','difflib.py','dis.py','enum.py','fnmatch.py','fractions.py','functools.py','glob.py','gzip.py','hashlib.py','heapq.py','inspect.py','ipaddress.py','keyword.py','linecache.py','locale.py','operator.py','pickle.py']
    data=[];provenance=[]
    for name in files:
        f=p/name;raw=f.read_bytes();lines=[x.strip() for x in raw.decode('utf-8','replace').splitlines() if x.strip()][:12];text=' '.join(lines)[:100];lengths=[len(x) for x in lines];records=[{'line':i,'length':len(x),'comment':x.startswith('#')} for i,x in enumerate(lines)];data.append((text,lengths,records));provenance.append({'file':name,'sha256':hashlib.sha256(raw).hexdigest()})
    roots=['text','list','records'];cases={root:{'train':[x[i] for x in data[:7]],'probe':[x[i] for x in data[7:12]]} for i,root in enumerate(roots)}
    return cases,data,provenance

def main(folder):
    out=Path(folder);out.mkdir(parents=True,exist_ok=False)
    cases,data,provenance=real_inputs();write(out/'cases.json',cases);write(out/'provenance.json',{'source':'local Python standard library','version':sys.version,'files':provenance,'splits':{'discovery':list(range(7)),'causal_probes':list(range(7,12)),'market_train':list(range(12,17)),'market_test':list(range(17,23)),'causal_task_panel':list(range(23,30))}})
    # Existing known tasks, declared before evolution. Market matching must rediscover them without seeing task cards.
    tasks=[('character-frequency','text',0,lambda x:dict(collections.Counter(json.dumps(v,ensure_ascii=True,separators=(',',':')) for v in x)),['histogram',['chars',['input']]],'Text processing teams'),('distinct-characters','text',0,lambda x:len(set(x)),['length',['unique',['chars',['input']]]],'Data quality teams'),('word-count','text',0,lambda x:len(x.split()),['length',['words',['input']]],'Document processing teams'),('adjacent-pairs','list',1,lambda x:[list(y) for y in zip(x,x[1:])],['adjacent',['input']],'Event sequence analysts'),('column-extraction','records',2,lambda x:{k:[v[k] for v in x] for k in sorted(x[0])},['columns',['input']],'Data engineering teams')]
    (out/'counter.txt').write_text('A Counter is a dict subclass for counting hashable objects.\n');(out/'pairwise.txt').write_text('Return successive overlapping pairs taken from the input iterable.\n')
    demands=[];panel=[]
    for name,root,i,oracle,baseline,buyer in tasks:
        def examples(seq):return [{'input':x[i],'output':oracle(x[i])} for x in seq]
        e=[]
        if name=='character-frequency':e=[{'url':'https://docs.python.org/3/library/collections.html#collections.Counter','snapshot':'counter.txt','quote':'A Counter is a dict subclass for counting hashable objects.'}]
        if name=='adjacent-pairs':e=[{'url':'https://docs.python.org/3/library/itertools.html#itertools.pairwise','snapshot':'pairwise.txt','quote':'Return successive overlapping pairs taken from the input iterable.'}]
        demands.append({'id':name,'root':root,'buyer':buyer,'train':examples(data[12:17]),'test':examples(data[17:23]),'baseline':baseline,'evidence':e});panel.append({'id':name,'root':root,'cases':examples(data[23:])})
    write(out/'demands.json',{'demands':demands});write(out/'panel.json',panel);write(out/'sources.json',{'sources':[e for d in demands for e in d['evidence']]})
    c=Cosmos.init(out/'real.sqlite',cases,42);t0=time.monotonic()
    for _ in range(150):c.step()
    c.close();c=Cosmos(out/'real.sqlite')
    for _ in range(150):c.step()
    s=c.state();write(out/'real_status.json',status(s)|{'seconds':time.monotonic()-t0,'initial_worlds':3,'resumed':True});write(out/'archive.json',s);write(out/'investigations.json',investigate(c,out/'sources.json',limit=30))
    # Pick a primitive based on training-only structural dependence, not results from counterfactuals.
    pid=max(s['lib'],key=lambda x:(len(dependency_closure(s['lib'],[x])),x));write(out/'causal.json',causal(c,pid,50,5,panel));write(out/'resources.json',find_resources(c));write(out/'portfolio_summary.json',market_match(c,out/'demands.json',out/'products'))
    # Test the package CLI on every generated prototype; technical gate still controls labels.
    checks=[]
    for d in demands:
        p=out/'products'/d['id']/'product.py'
        if p.is_file():
            r=subprocess.run([sys.executable,str(p.resolve())],input=json.dumps(d['test'][0]['input']),text=True,capture_output=True,timeout=10);checks.append({'product':d['id'],'exit_code':r.returncode,'first_test_correct':r.returncode==0 and json.loads(r.stdout)==d['test'][0]['output']})
    write(out/'prototype_checks.json',checks);c.close()
    # Equal trial count, not equal compute. No probes feed these campaigns.
    runs=[]
    for seed in (11,42,73):
        for mode in ('adaptive','fixed','random'):
            b=Cosmos.init(out/f'{mode}-{seed}.sqlite',cases,seed);start=time.monotonic()
            for _ in range(100):b.step(mode)
            s=b.state();sem,eff,_,bad=frontier_signatures(s,b.probes());runs.append({'seed':seed,'mode':mode,'seconds':time.monotonic()-start,'semantics':len(sem),'effects':len(eff),'tasks':len(reach_tasks(s,panel)),'probe_failures':bad,**status(s)});b.close()
    write(out/'benchmark.json',runs)
    # Autonomous causal feedback in a separate synthetic campaign, not an independent holdout benchmark.
    b=Cosmos.init(out/'feedback.sqlite',seed=42);events=[]
    for _ in range(120):
        b.step()
        if b.state()['trial']%40==0:
            s=b.state();pool=[k for k in s['lib'] if k not in s.get('causal_credit',{})];pid=max(pool,key=lambda k:len(dependency_closure(s['lib'],[k])));events.append(causal_credit(b,pid,20,3))
    write(out/'feedback.json',{'status':status(b.state()),'events':events});b.close()
    print(json.dumps({'real':json.loads((out/'real_status.json').read_text()),'causal':{k:v for k,v in json.loads((out/'causal.json').read_text()).items() if k.startswith('mean')},'resources_passed':json.loads((out/'resources.json').read_text())['passed'],'products':[(x['id'],x.get('test_correct'),x.get('technical_gate'),x.get('better_than_baseline')) for x in json.loads((out/'portfolio_summary.json').read_text())['products']],'benchmarks':{mode:{k:mean(r[k] for r in runs if r['mode']==mode) for k in ('semantics','effects','tasks','seconds')} for mode in ('adaptive','fixed','random')}},indent=2))
if __name__=='__main__':main(sys.argv[1])
