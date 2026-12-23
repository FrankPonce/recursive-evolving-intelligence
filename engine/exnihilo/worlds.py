"""Trusted world adapters. Enumerated alternatives, independent feasibility contract."""
from dataclasses import dataclass
from itertools import product
import random, json, math
from pathlib import Path

@dataclass
class Case:
    id: str
    actions: list
    rows: list
    baseline: int
    normalized: list = None
    def prepare(self):
        if not self.rows or not (0<=self.baseline<len(self.rows)) or len(self.actions)!=len(self.rows): raise ValueError('invalid case')
        fields=list(self.rows[0]); self.normalized=[]
        if not fields or any(not isinstance(k,str) for k in fields): raise ValueError('invalid fields')
        if any(set(row)!=set(fields) or any(type(v) not in (int,float) or abs(v)>1e12 or not math.isfinite(v) for v in row.values()) for row in self.rows): raise ValueError('invalid numeric observations')
        spans={k:(min(row[k] for row in self.rows),max(row[k] for row in self.rows)) for k in fields}
        self.normalized=[{k:(row[k]-lo)/(hi-lo) if hi>lo else 0. for k,(lo,hi) in spans.items()} for row in self.rows]
        return self

class Scheduling:
    fields=('peak','changes','occupied','wait','late_peak','square','idle_gap','adjacent','energy')
    name='scheduling'
    synthetic=True
    def cases(self,seed,n,split='train'):
        rng=random.Random(seed)
        for i in range(n):
            jobs=[]
            for _ in range(5):
                r=rng.randrange(5); jobs.append((r,rng.randrange(r+2,min(r+5,9)),rng.randrange(1,5)))
            # Every action completes every job within deadline with identical total energy.
            actions=list(product(*(range(r,d) for r,d,p in jobs)))
            def measure(a):
                loads=[0]*8
                for t,(_,_,p) in zip(a,jobs): loads[t]+=p
                used=[t for t,v in enumerate(loads) if v]
                return dict(peak=max(loads),changes=sum(abs(b-a) for a,b in zip([0]+loads,loads+[0])),occupied=len(used),wait=sum(t-r for t,(r,d,p) in zip(a,jobs)),late_peak=max(loads[4:]),square=sum(v*v for v in loads),idle_gap=used[-1]-used[0]+1-len(used),adjacent=sum(a*b for a,b in zip(loads,loads[1:])),energy=sum(loads))
            rows=[measure(a) for a in actions]
            # Nontrivial fixed baseline: optimize peak, then waiting. Not globally best for all effects.
            base=min(range(len(actions)),key=lambda j:(rows[j]['peak'],rows[j]['wait'],actions[j]))
            yield Case(f'{split}-{i}',actions,rows,base).prepare()

class TableWorld:
    """Import already evaluated feasible alternatives. Caller owns feasibility and data validity."""
    name='table'
    def __init__(self,path):
        self.data=json.loads(Path(path).read_text()); self.synthetic=self.data.get('synthetic',True)
        if type(self.synthetic) is not bool: raise ValueError('synthetic must be boolean')
        self.fields=tuple(self.data['fields'])
        if not self.fields or len(set(self.fields))!=len(self.fields): raise ValueError('invalid fields')
        ids=[]
        for split in ('train','holdout'):
            cases=self.data[split]
            if not cases: raise ValueError('empty split')
            for c in cases:
                ids.append(c['id']); self._case(c)
        if len(set(ids))!=len(ids): raise ValueError('case IDs must be disjoint')
    def _case(self,c):
        feasible=[a for a in c['alternatives'] if a.get('feasible') is True]
        names=[a['id'] for a in feasible]
        if len(set(names))!=len(names) or c['baseline'] not in names: raise ValueError('invalid feasible alternatives/baseline')
        rows=[a['observations'] for a in feasible]
        if any(set(row)!=set(self.fields) for row in rows): raise ValueError('field mismatch')
        return Case(c['id'],names,rows,names.index(c['baseline'])).prepare()
    def cases(self,seed,n,split='train'):
        # Explicit disjoint splits; no seed-based regeneration.
        cases=self.data[split]
        if n>len(cases): raise ValueError(f'{split}: requested {n}, only {len(cases)} available')
        return [self._case(c) for c in cases[:n]]

def load_world(config):
    return Scheduling() if config['world']=='scheduling' else TableWorld(config['world_file'])
