"""NATIVE-3: rei.native_kgsearch.search (native reach + native chain checks) vs exnihilo.concept_graph.search.

    python -I kgsearch_equiv.py [--tasks 40] [--seed 0]

Context: conceptgraph-v1's (REI-best's peer context with the preloaded memories and learned entries). Per task: the
graph's search with candidate budgets 0.5-3 s x 12,000 (reasoning's conversion), chains_by 'typed' and 'noqual'; no
meter; work mode with NATIVE_EXEC off / on; an allowance ending inside the chain checks. Compared: program, info, every
meter counter, the exception.
"""
import contextlib, json, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'harness')]
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import limits as _limits; _limits.from_argv(sys.argv)  # noqa: E402  --limits legacy-256|seq-8192
import rei.native_exec
import factorial_equiv as FE
from rei import native_kgsearch as NK, native_reach as NR, work as W
from rei.solver import language
from exnihilo import reasoning, concept_graph as KG
from exnihilo.cosmos import dump


def run(native, g, graph, task, cands, chains_by, meter_mode, nexec, limit):
    W.NATIVE_EXEC = nexec
    m = W.Meter() if meter_mode else None
    out, exc = None, None
    saved = KG.reach
    if native: KG.reach = NR.reach
    try:
        with (W.work_mode(m) if m is not None else contextlib.nullcontext()):
            if m is not None and limit is not None: m.limit = m.units() + limit
            try:
                p, info = (NK.search if native else KG.search)(g, graph, task, cands, chains_by=chains_by)
                out = (dump(p), json.dumps(info, sort_keys=True, default=str))
            except W.WorkExhausted as x:
                exc = ('WorkExhausted', x.args)
            finally:
                if m is not None: m.limit = None
    finally:
        KG.reach = saved; W.NATIVE_EXEC = False
    return {'out': out, 'exc': exc, 'meter': dict(m.c) if m else None}


def main():
    a = sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    ntask, seed = int(opt('--tasks', 40)), int(opt('--seed', 0))
    rng = random.Random(seed)
    tasks = FE.curriculum_tasks() + FE.synthetic_tasks(rng, ntask)
    for n in ('X1', 'X2'):
        tasks += json.load(open(ROOT / 'experiments' / 'NATIVE-2-factorial' / 'material' / f'{n}-io.json'))['tasks']
    rng.shuffle(tasks); tasks = tasks[:ntask]
    rei.native_exec.EXTENDED_HIGHER = True            # REI-best's contexts have a native kernel only with the extension
    R = FE.make_rei(); R._load_memory()
    runs = bad = found = exhausted = 0
    with language(), R._named(), reasoning._context('conceptgraph-v1', R.g):
        graph = KG.Graph(); graph.add_base_ops(); graph.add_memories(R.g)
        for t in tasks:
            task = {'cases': t['cases']}
            for chains_by in ('typed', 'noqual'):
                cands = int(rng.choice([0.5, 1.5, 3.0]) * 12000)
                variants = [(False, False, None)] + [(True, nexec, None) for nexec in (False, True)] + [(True, True, rng.choice([300, 3000, 30000]) * 100000)]
                for meter_mode, nexec, limit in variants:
                    rp = run(False, R.g, graph, task, cands, chains_by, meter_mode, nexec, limit)
                    rn = run(True, R.g, graph, task, cands, chains_by, meter_mode, nexec, limit)
                    runs += 1; found += bool(rp['out'] and rp['out'][0] != 'null'); exhausted += bool(rp['exc'])
                    if rp != rn:
                        bad += 1
                        if bad <= 6:
                            print('MISMATCH', chains_by, meter_mode, nexec, limit, flush=True)
                            for k in rp:
                                if rp[k] != rn[k]: print('   ', k, str(rp[k])[:300], '|', str(rn[k])[:300])
    print(f'TOTAL runs {runs}, mismatching {bad}; found {found}, exhausted {exhausted}; native chain scans {dict(NK.CALLS)}, fallbacks {dict(NK.FALLBACKS)}')


if __name__ == '__main__':
    main()
