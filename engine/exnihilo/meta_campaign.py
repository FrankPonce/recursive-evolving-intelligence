"""Multi-world resource allocation; each world owns independently committed trials.
Selection is UCB over observed recent novelty, not a fixed weighted round-robin.
No external effects. Stop/resume from committed world histories.
"""
import math
import json,math,time
from pathlib import Path
from .frontier import Frontier

def run(manifest,steps,seconds):
    if steps<1 or (not math.isfinite(seconds) or seconds<=0):raise ValueError('positive budgets')
    p=Path(manifest).resolve();spec=json.loads(p.read_text());entries=spec['worlds'];handles=[];seen=set();start=time.monotonic();done=0
    if not 1<=len(entries)<=32:raise ValueError('world count')
    try:
        for entry in entries:
            path=(p.parent/entry['db']).resolve()
            if path in seen:raise ValueError('duplicate database')
            seen.add(path);handles.append((entry,Frontier(path)))
        for _ in range(steps):
            if time.monotonic()-start>=seconds:break
            eligible=[];total=sum(e.status()['trials'] for _,e in handles)
            for i,(entry,e) in enumerate(handles):
                if e.sealed():continue
                trials=e.status()['trials'];rows=[json.loads(r[0]) for r in e.db.execute('SELECT payload FROM trials ORDER BY id DESC LIMIT 25')];novel=sum(bool(t.get('novel')) for t in rows);score=novel/(1+len(rows))+math.sqrt(2*math.log(total+2)/(trials+1));eligible.append((score,-i,e))
            if not eligible:break
            _,_,e=max(eligible,key=lambda v:v[:2]);e.step();done+=1
        return {'executed':done,'worlds':[{'db':entry['db'],'status':e.status()} for entry,e in handles],'allocation':'UCB based on committed novelty; not yet evolved allocation code'}
    finally:
        for _,e in handles:e.close()
