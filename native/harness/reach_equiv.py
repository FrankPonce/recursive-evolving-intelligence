"""NATIVE-3 port 3: rei.native_reach.reach vs exnihilo.concept_graph.reach (identical lists: chains, programs, sizes,
scores, order). Graphs: REI-best's conceptgraph-v1 context with the preloaded memories and learned entries; tasks:
curriculum, synthetic and NATIVE-2 material; guided and unguided; depths 1-3; per_state 1-3.

    python -I reach_equiv.py [--tasks 60] [--seed 0]
"""
import json, random, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'harness')]
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import limits as _limits; _limits.from_argv(sys.argv)  # noqa: E402  --limits legacy-256|seq-8192
import rei.native_exec  # noqa: F401
import factorial_equiv as FE
from rei import native_reach as NR
from rei.solver import language
from exnihilo import reasoning, concept_graph as KG
from exnihilo.cosmos import dump


def main():
    a = sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    ntask, seed = int(opt('--tasks', 60)), int(opt('--seed', 0))
    rng = random.Random(seed)
    tasks = FE.curriculum_tasks() + FE.synthetic_tasks(rng, ntask)
    for n in ('X1', 'X2', 'Y1'):
        tasks += json.load(open(ROOT / 'experiments' / 'NATIVE-2-factorial' / 'material' / f'{n}-io.json'))['tasks']
    rng.shuffle(tasks); tasks = tasks[:ntask]
    rei = FE.make_rei(); rei._load_memory()
    runs = bad = 0; tp = tn = 0.0; items = 0
    with language(), rei._named(), reasoning._context('conceptgraph-v1', rei.g):
        g = KG.Graph(); g.add_base_ops(); g.add_memories(rei.g)
        for t in tasks:
            t = {'cases': t['cases']}
            for kw in ({}, {'guided': False}, {'depth': 2, 'per_state': 1}, {'depth': 1}, {'per_state': 2, 'guided': False}):
                t0 = time.perf_counter(); fp = KG.reach(g, t, **kw); t1 = time.perf_counter(); fn = NR.reach(g, t, **kw); t2 = time.perf_counter()
                tp += t1 - t0; tn += t2 - t1; runs += 1; items += len(fp)
                key = lambda f: [(dump(x['program']), x['chain'], x['size'], x['score']) for x in f]
                if key(fp) != key(fn):
                    bad += 1
                    if bad <= 5:
                        i = next((i for i, (x, y) in enumerate(zip(key(fp), key(fn))) if x != y), min(len(fp), len(fn)))
                        print('MISMATCH', kw, len(fp), len(fn), 'first at', i, key(fp)[i:i + 1], key(fn)[i:i + 1], flush=True)
    print(f'TOTAL runs {runs}, mismatching {bad}; found items {items}; wall Python {tp:.2f} s, native {tn:.2f} s (x{tp / max(tn, 1e-9):.1f})')


if __name__ == '__main__':
    main()
