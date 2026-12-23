"""Library-augmented enumeration pilot (DEVELOPMENT) on an independently authored task family (Codex design for D7).

Arms at equal wall-clock (each runs to the budget; learning inside the budget): enum-none, enum-compression,
enum-adjacent, enum-sham, enum-memory (remembered abstractions; experience cost reported separately) and the EX NIHILO
portfolio for reference. Isolated timing: few workers (default 8 of 20 cores), randomised job order, fingerprints saved.
Outcomes: tasks solved on VISIBLE cases (a discovered program matches them) and how many of those witnesses also pass the
HIDDEN cases (generalisation). Witness programs are saved.

  python examples/libenum_pilot.py run FAMILY.json OUTDIR --memory-store STORE.json [--budgets 60,180] [--workers 8]
"""
import hashlib
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import memory as M  # noqa: E402
from exnihilo.cosmos import new_state, initial_cases, step, task_witnesses, execute, dump, replay_program  # noqa: E402
from libenum import run_arm  # noqa: E402

ARMS = {'enum-none': 3, 'enum-compression': 3, 'enum-adjacent': 3, 'enum-sham': 5, 'enum-memory': 3, 'portfolio': 5}
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)


def memory_macros(store_path, seed):
    st = M.load(store_path); kinds = {'text', 'list'}
    chosen = M.select(st, kinds, 'test', random.Random(seed), M.POLICY)
    return [(st['entries'][p]['input_kind'], st['entries'][p]['program']) for p, _ in chosen]


def job(a):
    arm, rep, budget, family, store = a; t0 = time.perf_counter(); info = {}
    visible = [{'id': t['id'], 'root': t['root'], 'cases': t['cases']} for t in family]
    if arm == 'portfolio':
        s = new_state(7000 + rep, initial_cases()); s['mode'] = 'portfolio'
        while time.perf_counter() - t0 < budget: step(s, mode='portfolio')
    else:
        kind_ = arm.split('-', 1)[1]
        s, info = run_arm(kind_, initial_cases(), budget, seed=rep,
                          memory_macros=memory_macros(store, 7000 + rep) if kind_ == 'memory' else None)
    seconds = time.perf_counter() - t0
    w = task_witnesses(s, visible); hidden = {}
    for tid, v in w.items():
        task = next(t for t in family if t['id'] == tid); world = s['worlds'][v['world']]
        try: hidden[tid] = all(dump(replay_program(world, v['program'], c['input'], s['lib'])) == dump(c['output']) for c in task['hidden'])
        except ERR: hidden[tid] = False
    return {'arm': arm, 'rep': rep, 'budget': budget, 'seconds': seconds, 'visible': len(w), 'hidden': sum(hidden.values()),
            'witnesses': {k: v['program'] for k, v in w.items()}, 'generalizes': hidden,
            'levels_done': info.get('levels_done'), 'phase1_levels': info.get('phase1_levels'),
            'macros': [m[1] for m in info.get('macros', [])], 'proposals': s['trial']}


def main(argv):
    cmd, fam, out = argv[0], Path(argv[1]), Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    budgets = [int(x) for x in opt('--budgets', '60,180').split(',')]; W = int(opt('--workers', 4)); store = opt('--memory-store', None)
    family = json.loads(fam.read_text(encoding='utf-8')); out.mkdir(parents=True, exist_ok=False)
    jobs = [(arm, rep, b, family, store) for b in budgets for arm, n in ARMS.items() for rep in range(n)]
    random.Random(20261201).shuffle(jobs)
    (out / 'protocol.json').write_text(json.dumps({'status': 'development pilot', 'family_sha256': hashlib.sha256(fam.read_bytes()).hexdigest(),
        'arms': ARMS, 'budgets': budgets, 'workers': W, 'order': 'shuffled seed 20261201',
        'engine_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / 'exnihilo').glob('*.py'))},
        'scripts_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT / 'examples' / 'libenum.py', Path(__file__))}}, indent=1), encoding='utf-8')
    with Pool(W) as pool: rows = pool.map(job, jobs, chunksize=1)
    (out / 'rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    res = {}
    if store:
        st = M.load(store); res['memory_acquisition'] = {'seconds': sum(e['cost']['seconds'] for e in st['episodes']), 'work': sum(e['cost']['work'] for e in st['episodes']), 'episodes': len(st['episodes']), 'note': 'NOT charged inside the budget: enum-memory comparisons must add this (amortised over uses).'}
    for b in budgets:
        for arm in ARMS:
            rs = [r for r in rows if r['arm'] == arm and r['budget'] == b]
            res[f'{arm}@{b}s'] = {'visible': mean(r['visible'] for r in rs), 'hidden': mean(r['hidden'] for r in rs),
                                  'per_rep_visible': [r['visible'] for r in rs], 'levels': [r['levels_done'] for r in rs],
                                  'proposals': mean(r['proposals'] for r in rs)}
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
