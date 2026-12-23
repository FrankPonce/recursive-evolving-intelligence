"""Integrated V3 CLI. Bounded automatic cycles; restart using persistent database."""
import math
import argparse,json,sys,time,subprocess,shutil,os
from pathlib import Path
from .frontier import Frontier,init,MAX_BYTES,sha
from . import market
from .product import encode,decode

def emit(v,out=None):
    s=json.dumps(v,indent=2,allow_nan=False)+'\n'
    if out:Path(out).write_text(s)
    else:print(s,end='',flush=True)
def read_split(folder):
    p=Path(folder).resolve();rows=[]
    for f in sorted(p.iterdir()):
        if not f.is_file() or f.is_symlink():continue
        with f.open('rb') as h:b=h.read(MAX_BYTES+1)
        if 1<=len(b)<=MAX_BYTES:rows.append(b)
    return rows

def build(e,folder):
    c=e.freeze();report=market.opportunities(e,c);p=Path(folder);p.mkdir(parents=True,exist_ok=True)
    choices=[x for x in c['reports'] if x['metric']=='zlib' and x['direction']==-1 and x.get('roundtrip')]
    chosen=max(choices,key=lambda x:(x['compression_product_gate'],x['holdout_mean_gain']),default=None)
    if chosen:
        from .product import flatten
        flat=flatten(chosen['code'],e.library());(p/'recipe.json').write_text(json.dumps(flat,indent=2)+'\n')
        # Package an executable prototype; no network, no accounts or customer activity.
        for name in ('frontier.py','product.py','engine.py','dsl.py','library.py','worlds.py','__init__.py'):
            q=p/'exnihilo';q.mkdir(exist_ok=True);shutil.copyfile(Path(__file__).parent/name,q/name)
        (p/'codec.py').write_text('''import argparse,json\nfrom pathlib import Path\nfrom exnihilo.product import encode,decode\np=argparse.ArgumentParser();p.add_argument('mode',choices=['encode','decode']);p.add_argument('input');p.add_argument('output');a=p.parse_args();b=Path(a.input).read_bytes();out=encode(b,json.loads(Path(__file__).with_name('recipe.json').read_text()),{}) if a.mode=='encode' else decode(b);Path(a.output).write_bytes(out)\n''')
    report['prototype']={'created':bool(chosen),'trial':chosen['trial'] if chosen else None,'technical_gate':bool(chosen and chosen['compression_product_gate']),'status':'research demo only' if not chosen or not chosen['compression_product_gate'] else 'passed bounded size/roundtrip test; not a validated business'}
    emit(report,p/'business.json');emit(c,p/'certificate.json');return report

def agent(e,command):
    """Explicitly trusted local command. No shell, external command not sandboxed.
    Only selected experiment summaries are sent; no raw snapshots, holdout or credentials.
    """
    if not isinstance(command,list) or not command or any(not isinstance(x,str) for x in command):raise ValueError('agent command must be JSON string array')
    rows=[json.loads(x[0]) for x in e.db.execute('SELECT payload FROM trials ORDER BY id DESC LIMIT 8')];lib=e.library();payload={'protocol':'propose JSON code/lens/strategy; untrusted proposal','recent':rows,'primitives':list(lib)[-50:],'operators':['reverse','delta','xorprev','stride','xor','add','bitrev','map'],'strategy_keys':list(__import__('exnihilo.frontier',fromlist=['DEFAULT']).DEFAULT)}
    # This is a trusted program run on the operator's machine. Environment inheritance intentionally omitted.
    r=subprocess.run(command,input=json.dumps(payload),text=True,capture_output=True,timeout=30,check=True,env={'PATH':os.environ.get('PATH',''),'LANG':'C.UTF-8'})
    if len(r.stdout)>65536:raise ValueError('agent output exceeds budget')
    return e.submit(json.loads(r.stdout))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='frontier.sqlite');sp=p.add_subparsers(dest='command',required=True)
    a=sp.add_parser('init');a.add_argument('--seed',type=int);a.add_argument('--train-dir');a.add_argument('--holdout-dir')
    a=sp.add_parser('run');a.add_argument('--steps',type=int,default=100);a.add_argument('--seconds',type=float,default=60);a.add_argument('--mode',choices=['adaptive','fixed','random'],default='adaptive');a.add_argument('--agent-command');a.add_argument('--agent-every',type=int,default=25);a.add_argument('--allow-trusted-agent',action='store_true');a.add_argument('--compile-dir');a.add_argument('--explore-manifest');a.add_argument('--allow-network',action='store_true');a.add_argument('--auto-explore',action='store_true');a.add_argument('--build-dir')
    for c in ('status','export','freeze'):a=sp.add_parser(c);a.add_argument('--out')
    a=sp.add_parser('submit');a.add_argument('proposal')
    a=sp.add_parser('explore');a.add_argument('manifest');a.add_argument('--allow-network',action='store_true')
    a=sp.add_parser('auto-explore');a.add_argument('--allow-network',action='store_true');a.add_argument('--max-queries',type=int,default=3)
    a=sp.add_parser('build');a.add_argument('folder')
    a=sp.add_parser('compile');a.add_argument('folder')
    a=sp.add_parser('market');a.add_argument('--out')
    a=sp.add_parser('transfer');a.add_argument('source_db')
    a=sp.add_parser('admit-wasm');a.add_argument('module');a.add_argument('--approve-native',action='store_true')
    a=sp.add_parser('campaign');a.add_argument('manifest');a.add_argument('--steps',type=int,default=100);a.add_argument('--seconds',type=float,default=60)
    args=p.parse_args(argv)
    if args.command=='campaign':
        from .meta_campaign import run
        emit(run(args.manifest,args.steps,args.seconds));return
    if args.command=='init':
        init(args.db,args.seed,read_split(args.train_dir) if args.train_dir else None,read_split(args.holdout_dir) if args.holdout_dir else None);emit({'initialized':True});return
    e=Frontier(args.db)
    try:
        if args.command=='run':
            if args.steps<1 or (not math.isfinite(args.seconds) or args.seconds<=0) or args.agent_every<1:raise ValueError('positive budgets required')
            if args.agent_command and not args.allow_trusted_agent:raise ValueError('explicit trusted agent approval required')
            start=time.monotonic();done=0;events=[]
            try:
                for _ in range(args.steps):
                    if time.monotonic()-start>=args.seconds:break
                    if args.agent_command and e.status()['trials']%args.agent_every==0:
                        try:events.append({'agent_proposal':agent(e,json.loads(args.agent_command))})
                        except (ValueError,OSError,subprocess.SubprocessError) as exc:events.append({'agent_error':str(exc)})
                    if time.monotonic()-start>=args.seconds:break
                    e.step(args.mode);done+=1
            except KeyboardInterrupt:events.append({'interrupted':True})
            # End-of-campaign stages explicitly opted in. Network/compile/build have separate bounded operations, not part of evolution time budget.
            if args.compile_dir:
                from .native import promote
                try:events.append({'compile':promote(e,args.compile_dir)})
                except ValueError as exc:events.append({'compile_error':str(exc)})
            if args.explore_manifest:events.append({'explore':market.explore(e,args.explore_manifest,args.allow_network)})
            if args.auto_explore:events.append({'auto_explore':market.auto_explore(e,args.allow_network)})
            if args.build_dir:events.append({'build':build(e,args.build_dir)})
            emit({'executed':done,'status':e.status(),'events':events})
        elif args.command=='status':emit(e.status(),args.out)
        elif args.command=='export':emit(e.export(),args.out)
        elif args.command=='freeze':emit(e.freeze(),args.out)
        elif args.command=='submit':emit({'queued':e.submit(json.loads(Path(args.proposal).read_text()))})
        elif args.command=='explore':emit(market.explore(e,args.manifest,args.allow_network))
        elif args.command=='auto-explore':emit(market.auto_explore(e,args.allow_network,args.max_queries))
        elif args.command=='build':emit(build(e,args.folder))
        elif args.command=='admit-wasm':
            if not args.approve_native:raise ValueError('explicit native-code approval required; use an isolated machine')
            from .native import admit_table
            p=Path(args.module)
            if p.stat().st_size>65536:raise ValueError('module too large')
            emit(admit_table(e,p.read_bytes()))
        elif args.command=='transfer':
            source=Frontier(args.source_db)
            try:emit(e.transplant(source))
            finally:source.close()
        elif args.command=='market':emit(market.opportunities(e,e.freeze()),args.out)
        elif args.command=='compile':
            from .native import promote
            emit(promote(e,args.folder))
    finally:e.close()
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,TypeError) as e:print('error:',e,file=sys.stderr);sys.exit(2)
