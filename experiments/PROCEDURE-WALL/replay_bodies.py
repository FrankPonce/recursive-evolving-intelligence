"""Replays recorded procedure bodies: where one call's time goes, and the native rate on a comparable program (DIAGNOSIS.md).

    python replay_bodies.py TREE PROFILE_OUT.json learned-TAUGHT.json"""
import sys,json,time,collections
T=sys.argv[1]; sys.path.insert(0,T); sys.path.insert(0,T+'/native/rei_native/target/pyimport')
from rei import engine,backend; backend.apply('native3')
from rei import solver,taught,work as W,native_exec as nx
from exnihilo import cosmos,typed
import rei_native
pc=time.perf_counter
s=json.load(open(sys.argv[3]))
rei=solver.Rei(); names=s['names']; byl={i:n for i,n in names.items()}
rec=[tuple(x) for x in json.load(open(sys.argv[2]))['rec']][:4000]
with solver.language(),solver.ab_ctx():
    taught.load_state(rei,s['procedures']); P={i:s['procedures'][n] for i,n in names.items() if n in s['procedures']}
    m=W.Meter()
    with W.work_mode(m):
        m.limit=None
        def go(f):
            t=pc()
            for n,x in rec:
                try: f(P[n],x)
                except taught.ERR: pass
            return pc()-t
        go(lambda r,x: taught.run(r['program'],x,r['helpers']))
        c0=dict(m.c); full=go(lambda r,x: taught.run(r['program'],x,r['helpers'])); c1=dict(m.c)
        ex=c1['executions']-c0['executions']; v=c1['visits_logical']-c0['visits_logical']
        def voc(r,x):
            with taught.vocabulary(): pass
        tv=go(voc)/len(rec)
        with taught.vocabulary():
            t=pc(); [nx.kernel() for _ in range(3000)]; tk=(pc()-t)/3000; isnone=nx.kernel() is None
        def stat(r,x):
            lib={n:{'program':h['program'],'input_kind':h.get('in','list'),'output_kind':h['kind']} for n,h in r['helpers'].items()}
            with taught.vocabulary(): cosmos.bounded(x); cosmos.size(r['program']); cosmos.infer(r['program'],cosmos.kind(x),lib)
        ts=go(stat)-tv*len(rec)
        print('bodies',len(rec),'execute calls',ex,'(%.1f per body)'%(ex/len(rec)),'visits',v,'exec_native',c1['exec_native']-c0['exec_native'],'kernel is None:',isnone)
        print('full %.2f s = %.0f us per body, %.2f us per visit'%(full,1e6*full/len(rec),1e6*full/v))
        print('table swap %.2f s, kernel lookup %.2f s (%.1f us each), static checks %.2f s (outer body only)'%(tv*ex,tk*ex,tk*1e6,ts))
        # exact in-memory repeat share: a dict keyed by (name, dump(x))
        t=pc(); d={(n,cosmos.dump(x)) for n,x in rec}; print('distinct in reservoir',len(d),'key time us',1e6*(pc()-t)/len(rec))
    # native rate on comparable programs: element loops of the same body operators, without selectors
    K=nx.kernel(); print('kernel',K is not None)
    X=[3,1,4,1,5,9,2,6]; I=['input']
    body=['d_ifn',['d_gt',I,['d_k1',I]],['add',I,['d_nth',['d_single',I],['d_k0',I]]],['subtract',I,['d_k2',I]]]
    q=['d_max',['d_nsort',['h_map',body,['concat',I,I]]]]
    for lab,p in(('identity',I),('loop body',q)):
        ex1=getattr(K,'execute_one'); t=pc()
        for _ in range(20000): st,vv,nn=ex1(p,X,None)
        dt=(pc()-t)/20000; print(lab,st,'visits',nn,'native us per call %.2f'%(1e6*dt),'ns per visit %.0f'%(1e9*dt/nn))
        t=pc(); f=W.counting_execute(lambda n:None,cosmos.execute)
        for _ in range(1500): f(p,X,{})
        dt=(pc()-t)/1500; print('   python us per call %.2f, ns per visit %.0f'%(1e6*dt,1e9*dt/nn))
