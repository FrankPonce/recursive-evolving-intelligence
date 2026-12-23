import math
import argparse, json, sys, time
from pathlib import Path
from .engine import Engine, init

def emit(x,path=None):
    s=json.dumps(x,indent=2,allow_nan=False)
    if path: Path(path).write_text(s+'\n')
    else: print(s,flush=True)

def main(argv=None):
    p=argparse.ArgumentParser(description='EX NIHILO persistent discovery runtime'); p.add_argument('--db',default='exnihilo.sqlite'); sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('init'); a.add_argument('--world',choices=['scheduling','table'],default='scheduling'); a.add_argument('--world-file'); a.add_argument('--seed',type=int); a.add_argument('--cases',type=int,default=12); a.add_argument('--fixed-language',action='store_true'); a.add_argument('--random-only',action='store_true')
    a=sub.add_parser('run'); a.add_argument('--steps',type=int,default=100); a.add_argument('--seconds',type=float); a.add_argument('--log-every',type=int,default=25)
    sub.add_parser('status'); a=sub.add_parser('context'); a.add_argument('--out'); a=sub.add_parser('library-export'); a.add_argument('--out'); a=sub.add_parser('library-import'); a.add_argument('file')
    a=sub.add_parser('submit'); a.add_argument('file',help='JSON proposal or - for stdin')
    a=sub.add_parser('freeze'); a.add_argument('demands'); a.add_argument('--out')
    a=sub.add_parser('validate'); a.add_argument('--out')
    a=sub.add_parser('apply'); a.add_argument('case_file'); a.add_argument('--trial',type=int,required=True)
    a=sub.add_parser('ecology-init'); a.add_argument('--seed',type=int); a.add_argument('--data',help='JSON list of byte sequences (optional)')
    a=sub.add_parser('ecology-run'); a.add_argument('--steps',type=int,default=100); a.add_argument('--seconds',type=float)
    sub.add_parser('ecology-status'); a=sub.add_parser('ecology-export'); a.add_argument('--out'); a=sub.add_parser('ecology-mine'); a.add_argument('--out'); a=sub.add_parser('ecology-import-wasm'); a.add_argument('module')
    a=sub.add_parser('campaign'); a.add_argument('manifest'); a.add_argument('--steps',type=int,default=100); a.add_argument('--seconds',type=float)
    a=sub.add_parser('dossier'); a.add_argument('validation'); a.add_argument('evidence'); a.add_argument('--out',required=True)
    args=p.parse_args(argv)
    if args.command=='campaign':
        from .campaign import run
        emit(run(args.manifest,args.steps,args.seconds)); return
    if args.command=='dossier':
        from .commerce import dossier
        emit(dossier(args.validation,args.evidence,args.out)); return
    if args.command.startswith('ecology-'):
        from .ecology import Ecology,initialize
        if args.command=='ecology-init':
            initialize(args.db,args.seed,json.loads(Path(args.data).read_text()) if args.data else None); emit({'initialized':True}); return
        x=Ecology(args.db)
        try:
            if args.command=='ecology-run':
                if args.steps<1 or (args.seconds is not None and (not math.isfinite(args.seconds) or args.seconds<=0)): raise ValueError('positive budgets required')
                start=time.monotonic()
                try:
                    for i in range(args.steps):
                        if args.seconds is not None and time.monotonic()-start>=args.seconds: break
                        x.step()
                except KeyboardInterrupt: pass
                emit(x.status())
            elif args.command=='ecology-status': emit(x.status())
            elif args.command=='ecology-mine': emit(x.mine(),args.out)
            elif args.command=='ecology-import-wasm': emit(x.import_wasm(Path(args.module).read_bytes()))
            else: emit(x.export(),args.out)
        finally: x.close()
        return
    if args.command=='init': emit(init(args.db,args.world,args.world_file,args.seed,args.cases,not args.fixed_language, args.random_only)); return
    e=Engine(args.db)
    try:
        if args.command=='run':
            if args.steps<1 or args.log_every<1 or (args.seconds is not None and (not math.isfinite(args.seconds) or args.seconds<=0)): raise ValueError('positive run budgets required')
            start=time.monotonic()
            try:
                for i in range(args.steps):
                    if args.seconds is not None and time.monotonic()-start>=args.seconds: break
                    x=e.step()
                    if (i+1)%args.log_every==0: emit(x)
            except KeyboardInterrupt: print('Interrupted; committed trials are saved.',file=sys.stderr)
            emit(e.status())
        elif args.command=='status': emit(e.status())
        elif args.command=='context': emit(e.context(),args.out)
        elif args.command=='library-export': emit(e.library.bundle(),args.out)
        elif args.command=='library-import': emit(e.transplant(json.loads(Path(args.file).read_text())))
        elif args.command=='submit':
            proposal=json.load(sys.stdin) if args.file=='-' else json.loads(Path(args.file).read_text()); emit({'queued_id':e.submit(proposal)})
        elif args.command=='freeze': emit(e.freeze(json.loads(Path(args.demands).read_text())),args.out)
        elif args.command=='validate': emit(e.validate(),args.out)
        elif args.command=='apply':
            # Product primitive: apply archived scorer to new, independently assessed alternatives.
            from .worlds import Case
            t=e.db.execute('SELECT policy,probe FROM trials WHERE id=?',(args.trial,)).fetchone()
            if t is None: raise ValueError('unknown trial')
            c=json.loads(Path(args.case_file).read_text()); feasible=[a for a in c['alternatives'] if a.get('feasible') is True]; ids=[a['id'] for a in feasible]
            if len(set(ids))!=len(ids) or c['baseline'] not in ids: raise ValueError('invalid baseline/alternatives')
            if any(set(a['observations'])!=set(e.fields) for a in feasible): raise ValueError('field mismatch')
            case=Case(c['id'],ids,[a['observations'] for a in feasible],ids.index(c['baseline'])).prepare(); out=e.evaluate(json.loads(t['policy']),json.loads(t['probe']),[case]); i=out['signature'][0]
            emit({'trial':args.trial,'selected':ids[i],'baseline':c['baseline'],'observations':case.rows[i],'baseline_observations':case.rows[case.baseline],'effects':out['effects'],'warning':'Input feasibility and observations are supplied by caller; no external action performed.'})
    finally: e.close()

if __name__=='__main__':
    try: main()
    except (ValueError,KeyError,TypeError,OSError) as exc: print(f'error: {exc}',file=sys.stderr); sys.exit(2)
