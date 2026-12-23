"""Fair bounded scheduler for existing independent state files; progress is the committed trial count.
No external processes, network calls, or unattended scheduling.
"""
import math
import json,time
from pathlib import Path
from .engine import Engine
from .ecology import Ecology

def run(manifest,steps,seconds=None):
    if steps<1 or (seconds is not None and (not math.isfinite(seconds) or seconds<=0)): raise ValueError('positive campaign budget required')
    manifest=Path(manifest).resolve(); config=json.loads(manifest.read_text()); worlds=config.get('worlds')
    if not isinstance(worlds,list) or not 1<=len(worlds)<=32: raise ValueError('need 1..32 worlds')
    handles=[]; paths=set(); start=time.monotonic(); executed=0
    try:
        for w in worlds:
            path=(manifest.parent/w['db']).resolve(); weight=w.get('weight',1)
            if path in paths or w['mode'] not in ('score','ecology') or type(weight)!=int or not 1<=weight<=100: raise ValueError('invalid campaign world')
            paths.add(path); obj=(Engine if w['mode']=='score' else Ecology)(path); handles.append((w,obj,weight))
        def progress():
            out=[]
            for i,(w,obj,weight) in enumerate(handles):
                s=obj.status(); sealed=s.get('sealed',False) or (w['mode']=='ecology' and obj.db.execute('SELECT 1 FROM certificates').fetchone() is not None)
                out.append((i,s,weight,sealed))
            return out
        for _ in range(steps):
            if seconds is not None and time.monotonic()-start>=seconds: break
            active=[x for x in progress() if not x[3]]
            if not active: break
            i=min(active,key=lambda x:(x[1]['trials']/x[2],x[0]))[0]
            handles[i][1].step(); executed+=1
        return {'executed':executed,'worlds':[{'db':w['db'],'mode':w['mode'],'weight':weight,'status':obj.status()} for w,obj,weight in handles]}
    finally:
        for _,obj,_ in handles: obj.close()
