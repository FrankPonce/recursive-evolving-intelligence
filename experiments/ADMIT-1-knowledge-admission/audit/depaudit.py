"""ADMIT-1 dependency audit: replay the frozen pool per arm (as job_frozen does) and measure what each arm can actually use."""
import json, sys
sys.path.insert(0, 'D:/Repos/REI'); sys.path.insert(0, 'D:/Repos/REI/experiments/ADMIT-1-knowledge-admission')
from multiprocessing import Pool


def audit(arm):
    import run as RUN
    from rei.solver import Rei, language, calls, ab_ctx
    from exnihilo import semantic_memory as SM
    from exnihilo.cosmos import execute, dump
    ret, act, _ = RUN.FROZEN[arm]
    pool = json.load(open('D:/Repos/REI/experiments/ADMIT-1-knowledge-admission/results/pool.json'))['pool']
    items = [it for it in pool if not it.get('boundary')]
    rei = Rei(retention=ret, activation=act); rei.probation = False
    with language():
        rei._load_memory(); base = {k for k, _ in SM.memories(rei.g)}
        for it in pool:
            if it.get('boundary'): rei.consolidate()
            else: rei.learn({'cases': it['cases']}, it['program'], it['via'], it['source'])
        mem = {k: p for k, p in SM.memories(rei.g) if k not in base}
        names = set(rei.names())
        refd = [it for it in items if any(c.startswith('d_l') for c in calls(it['program']))]
        missing = sorted({c for it in refd for c in calls(it['program']) if c.startswith('d_l') and c not in names})
        # retrieval-time executability: run each acquired memory on its own visible inputs, as search would see it
        #   (a) with every library entry installed (execution-available), (b) with only what this arm offers to search
        offered = rei.closure(set(rei.active())) if rei.archived or ret.startswith('admit') else set(names)
        def runs(p, cases, only):
            with ab_ctx(), rei._named(only):
                try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
                except Exception: return False
        byprog = {dump(it['program']): it for it in items}
        ok_all = sum(runs(p, byprog[dump(p)]['cases'], None) for p in mem.values() if dump(p) in byprog)
        ok_off = sum(runs(p, byprog[dump(p)]['cases'], offered) for p in mem.values() if dump(p) in byprog)
    return {'arm': arm, 'pool items': len(items), 'items referencing named ops': len(refd),
            'memories imported (of pool)': len(mem) if ret != 'episodic' else 0,
            'missing named dependencies': len(missing), 'library names': len(names), 'offered names': len(offered),
            'memories executable with all names': ok_all, 'memories executable with offered names': ok_off}


if __name__ == '__main__':
    import run as RUN
    with Pool(4, maxtasksperchild=1) as p:
        for r in p.imap_unordered(audit, list(RUN.FROZEN)): print(json.dumps(r), flush=True)
