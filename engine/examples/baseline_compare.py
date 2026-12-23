"""Time-budgeted comparison (DEVELOPMENT): EX NIHILO portfolio vs random6 vs typed bottom-up enumeration.

Fixes the censoring flaw found by Codex: each arm runs until a wall-clock BUDGET (not a trial count). Measures with
exnihilo.profiler plus deep tasks solved (dev deep panel + spent confirm panel). Enumeration is deterministic; it is
repeated per seed only to average timing noise.

  python examples/baseline_compare.py run OUTDIR [--budgets 10,30,60] [--seeds 10] [--workers 18]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import new_state, initial_cases, step, task_witnesses  # noqa: E402
from exnihilo.profiler import profile  # noqa: E402
from exnihilo.evaluation import deep_panels  # noqa: E402
from confirm_panel import tasks as confirm_tasks  # noqa: E402
from enumerate_baseline import enumerate_roots  # noqa: E402


def strip(ts): return [{k: v for k, v in t.items() if k != 'reference'} for t in ts]


def job(a):
    arm, seed, budget = a; t0 = time.perf_counter()
    if arm == 'enumerate': s = enumerate_roots(initial_cases(), budget)
    else:
        s = new_state(seed, initial_cases()); s['mode'] = arm
        while time.perf_counter() - t0 < budget: step(s, mode=arm)
    sec = time.perf_counter() - t0
    dev = strip(deep_panels()); conf = strip(confirm_tasks())
    p = profile(s, sec)
    return {'arm': arm, 'seed': seed, 'budget': budget, 'dev_deep': len(task_witnesses(s, dev)),
            'confirm_deep': len(task_witnesses(s, conf)), 'profile': p, 'levels': s.get('levels_done')}


def main(argv):
    cmd, out = argv[0], Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    budgets = [int(x) for x in opt('--budgets', '10,30,60').split(',')]; K = int(opt('--seeds', 10)); W = int(opt('--workers', 18))
    out.mkdir(parents=True, exist_ok=False)
    jobs = [(arm, 8100 + i, b) for b in budgets for arm in ('portfolio', 'random6', 'enumerate') for i in range(K if arm != 'enumerate' else 3)]
    jobs.sort(key=lambda j: -j[2])
    with Pool(W) as pool: rows = pool.map(job, jobs)
    (out / 'rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    res = {}
    for b in budgets:
        for arm in ('portfolio', 'random6', 'enumerate'):
            rs = [r for r in rows if r['arm'] == arm and r['budget'] == b]
            res[f'{arm}@{b}s'] = {'dev_deep': mean(r['dev_deep'] for r in rs), 'confirm_deep': mean(r['confirm_deep'] for r in rs),
                                  **{k: mean(r['profile'][k] for r in rs) for k in ('valid_per_s', 'novel_per_s', 'distinctions', 'relates_derived_share', 'semantic_redundancy')},
                                  'levels': rs[0]['levels']}
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
