"""Equal trial budget, frozen demand tests; not equal compute or external proof."""
import argparse,json,time,statistics
from pathlib import Path
from exnihilo.engine import Engine,init
from exnihilo.dsl import paths,at

def run(root,steps=150,seeds=(11,42,73),cases=6):
    root=Path(root); root.mkdir(parents=True,exist_ok=True); out=[]
    demands=json.loads((Path(__file__).parent/'demands.json').read_text())
    for seed in seeds:
        for name,learn,random_only in [('adaptive',True,False),('fixed',False,False),('random',False,True)]:
            p=root/f'{name}-{seed}.sqlite'; init(p,seed=seed,n=cases,learn=learn,random_only=random_only); e=Engine(p); t=time.monotonic()
            for i in range(steps): e.step()
            elapsed=time.monotonic()-t; s=e.status(); lib=e.library.items; nuses=0; rebinding=0
            for row in e.db.execute('SELECT policy,probe FROM trials'):
                calls=[]
                for expr in map(json.loads,row):
                    for pos in paths(expr):
                        node=at(expr,pos)
                        if isinstance(node,list) and node[0] in lib: calls.append(node)
                nuses+=bool(calls); rebinding+=any(x[1:]!=lib[x[0]]['binding'] for x in calls)
            distinct=e.db.execute('SELECT count(DISTINCT signature) FROM trials').fetchone()[0]
            e.freeze(demands); val=e.validate(); passed=sum(r['technical_gate'] for r in val['results']); e.close()
            item={'seed':seed,'mode':name,'trials':steps,'seconds':round(elapsed,3),'distinct_behaviors':distinct,'archive':s['archive_trials'],'primitives':s['primitives'],'nested_primitives':sum(bool(v['dependencies']) for v in lib.values()),'trials_using_primitives':nuses,'trials_rebinding_primitives':rebinding,'holdout_gates_passed':passed,'holdout':val}; out.append(item); print(seed,name,distinct,s['primitives'],nuses,passed,flush=True)
    summary={name:{k:statistics.mean(r[k] for r in out if r['mode']==name) for k in ('seconds','distinct_behaviors','archive','primitives','nested_primitives','trials_using_primitives','trials_rebinding_primitives','holdout_gates_passed')} for name in ('adaptive','fixed','random')}
    report={'protocol':'equal trial counts, not equal runtime; three synthetic seeds; known demand cards; no external market proof','runs':out,'summary':summary}; (root/'ablation.json').write_text(json.dumps(report,indent=2)); return report
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',default='results/ablation'); p.add_argument('--steps',type=int,default=150); a=p.parse_args(); run(a.out,a.steps)
