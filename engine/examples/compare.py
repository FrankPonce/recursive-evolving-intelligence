"""Generic paired comparison of engine configurations (development evidence).

Configs are (mode, state options). Measures deep tasks on both deep panels and named
tasks at checkpoints; paired bootstrap by seed against the first config.
Usage: python examples/compare.py OUTDIR CONFIG_A CONFIG_B [--seeds N --start S --trials T]
Slurm:  python examples/compare.py OUTDIR A B ... --job $SLURM_ARRAY_TASK_ID   (one job per call)
        python examples/compare.py OUTDIR A B ... --analyze                    (after all jobs)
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
from exnihilo.cosmos import new_state, initial_cases, step, task_witnesses
from exnihilo.evaluation import panels, deep_panels
from confirm_panel import tasks as confirm_tasks

CONFIGS = {
    'portfolio': ('portfolio', {}),
    'portfolio-dc': ('portfolio', {'delayed_credit': True}),
    'portfolio-retire': ('portfolio', {'retire': True}),
    'portfolio-dc-retire': ('portfolio', {'delayed_credit': True, 'retire': True}),
    'portfolio-no-learned': ('portfolio', {'arms': {a: {'uses': 0, 'reward': 0.0, 'work': 0} for a in ('blind', 'grounded')}}),
    'random6': ('random6', {}), 'random': ('random', {}),
}


def strip(ts): return [{k: v for k, v in t.items() if k != 'reference'} for t in ts]


def run(arg):
    name, seed, trials, checkpoints = arg; mode, opts = CONFIGS[name]
    deep = strip(confirm_tasks()) + strip(deep_panels()); named = panels()
    s = new_state(seed, initial_cases()); s['mode'] = mode; s.update(json.loads(json.dumps(opts)))
    rows = []; t0 = time.perf_counter()
    for n in range(1, trials + 1):
        step(s, mode=mode)
        if n in checkpoints:
            rows.append({'config': name, 'seed': seed, 'trials': n, 'seconds': time.perf_counter() - t0,
                         'deep': len(task_witnesses(s, deep)), 'named': len(task_witnesses(s, named))})
    return rows


def boot(v):
    rng = random.Random(0); b = sorted(mean(rng.choices(v, k=len(v))) for _ in range(4000))
    return {'mean': mean(v), 'ci95': [b[99], b[3899]]}


def main(argv):
    out = Path(argv[0]); names = [a for a in argv[1:] if not a.startswith('--') and a in CONFIGS]
    opt = lambda k, d: int(argv[argv.index(k) + 1]) if k in argv else d
    seeds = list(range(opt('--start', 7000), opt('--start', 7000) + opt('--seeds', 20))); trials = opt('--trials', 10000)
    checkpoints = tuple(c for c in (1000, 3000, 10000, 30000) if c <= trials)
    jobs = [(n, s, trials, checkpoints) for n in names for s in seeds]
    if '--job' in argv:
        out.mkdir(parents=True, exist_ok=True); i = opt('--job', 0)
        (out / f'rows-{i:04d}.json').write_text(json.dumps(run(jobs[i])), encoding='utf-8'); return
    if '--analyze' in argv:
        rows = [r for f in sorted(out.glob('rows-*.json')) for r in json.loads(f.read_text(encoding='utf-8'))]
    else:
        out.mkdir(parents=True, exist_ok=False)
        with Pool(opt('--workers', 18)) as pool: rows = [r for rs in pool.map(run, jobs) for r in rs]
    res = {'configs': names, 'seeds': seeds, 'trials': trials, 'means': {}, 'paired': {}}
    for c in checkpoints:
        for n in names:
            rs = [r for r in rows if r['config'] == n and r['trials'] == c]
            res['means'][f'{n}@{c}'] = {k: mean(r[k] for r in rs) for k in ('deep', 'named', 'seconds')}
        for n in names[1:]:
            for k in ('deep', 'named'):
                v = [next(r[k] for r in rows if r['config'] == names[0] and r['seed'] == s and r['trials'] == c) -
                     next(r[k] for r in rows if r['config'] == n and r['seed'] == s and r['trials'] == c) for s in seeds]
                res['paired'][f'{names[0]}-minus-{n}/{k}@{c}'] = boot(v)
    (out / 'rows.json').write_text(json.dumps(rows), encoding='utf-8')
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
