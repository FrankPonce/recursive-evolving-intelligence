"""Confirmatory deep-task experiment (EXPERIMENTS.md rank 1).

Protocol is frozen to OUTDIR/protocol.json (panel hash + engine source hashes) before
any search. Seeds 5000-5049 were never used during development. Every config and
seed is reported. Search never sees either panel; both are evaluated at checkpoints.

Local, all cores:      python examples/confirm.py run OUTDIR [--workers N]
Slurm array (Roihu):   python examples/confirm.py freeze OUTDIR
                       python examples/confirm.py job OUTDIR $SLURM_ARRAY_TASK_ID
                       python examples/confirm.py analyze OUTDIR
"""
import hashlib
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

CONFIGS = {'portfolio': ('portfolio', None),
           'portfolio-no-learned': ('portfolio', ('blind', 'grounded')),
           'random': ('random', None), 'random6': ('random6', None)}
SEEDS = list(range(5000, 5050))
TRIALS = 10000
CHECKPOINTS = (1000, 3000, 10000)
JOBS = [(c, s) for c in CONFIGS for s in SEEDS]


def strip(ts): return [{k: v for k, v in t.items() if k != 'reference'} for t in ts]


def protocol():
    panel = confirm_tasks()
    return {'schema': 'exnihilo-confirm-v1', 'configs': CONFIGS, 'seeds': SEEDS, 'trials': TRIALS,
            'checkpoints': CHECKPOINTS, 'confirm_panel_sha256': hashlib.sha256(json.dumps(panel, sort_keys=True).encode()).hexdigest(),
            'confirm_panel': panel, 'python': sys.version,
            'engine_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / 'exnihilo').glob('*.py'))},
            'primary_outcome': 'confirm-panel deep tasks solved at 10,000 trials, portfolio minus each control, paired by seed',
            'limits': 'Panel written by the same agent that built the engine (not independent). Synthetic tasks; no invention claim.'}


def run_job(index):
    name, seed = JOBS[index]; mode, arms = CONFIGS[name]
    confirm = strip(confirm_tasks()); dev = strip(deep_panels()); named = panels()
    s = new_state(seed, initial_cases()); s['mode'] = mode
    if arms: s['arms'] = {a: {'uses': 0, 'reward': 0.0, 'work': 0} for a in arms}
    rows = []; t0 = time.perf_counter()
    for n in range(1, TRIALS + 1):
        step(s, mode=mode)
        if n in CHECKPOINTS:
            w = task_witnesses(s, confirm)
            rows.append({'config': name, 'seed': seed, 'trials': n, 'seconds': time.perf_counter() - t0,
                         'confirm_deep': len(w), 'confirm_witnesses': {k: v['program'] for k, v in w.items()},
                         'dev_deep': len(task_witnesses(s, dev)), 'named': len(task_witnesses(s, named)),
                         'library': len(s['lib'])})
    return rows


def freeze(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    (out / 'protocol.json').write_text(json.dumps(protocol(), indent=1), encoding='utf-8')


def check_frozen(out):
    frozen = json.loads((Path(out) / 'protocol.json').read_text(encoding='utf-8'))
    now = protocol()
    for key in ('confirm_panel_sha256', 'engine_sha256', 'seeds', 'trials'):
        if json.dumps(frozen[key], sort_keys=True) != json.dumps(now[key], sort_keys=True):
            raise SystemExit(f'protocol changed since freeze: {key}')


def boot(values):
    rng = random.Random(0); b = sorted(mean(rng.choices(values, k=len(values))) for _ in range(4000))
    return {'mean': mean(values), 'ci95': [b[99], b[3899]], 'n': len(values)}


def analyze(out):
    out = Path(out); rows = []
    for f in sorted(out.glob('rows-*.json')): rows += json.loads(f.read_text(encoding='utf-8'))
    result = {'rows': len(rows), 'expected_rows': len(JOBS) * len(CHECKPOINTS), 'means': {}, 'paired': {}, 'per_task': {}}
    for c in CHECKPOINTS:
        for name in CONFIGS:
            rs = [r for r in rows if r['config'] == name and r['trials'] == c]
            if rs: result['means'][f'{name}@{c}'] = {k: mean(r[k] for r in rs) for k in ('confirm_deep', 'dev_deep', 'named', 'seconds')}
        for control in ('portfolio-no-learned', 'random', 'random6'):
            for metric in ('confirm_deep', 'named'):
                vals = []
                for seed in SEEDS:
                    a = [r[metric] for r in rows if r['config'] == 'portfolio' and r['seed'] == seed and r['trials'] == c]
                    b = [r[metric] for r in rows if r['config'] == control and r['seed'] == seed and r['trials'] == c]
                    if a and b: vals.append(a[0] - b[0])
                if vals: result['paired'][f'portfolio-minus-{control}/{metric}@{c}'] = boot(vals)
    final = [r for r in rows if r['trials'] == TRIALS]
    for name in CONFIGS:
        counts = {}
        for r in final:
            if r['config'] == name:
                for t in r['confirm_witnesses']: counts[t] = counts.get(t, 0) + 1
        result['per_task'][name] = counts
    (out / 'analysis.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    return result


def main(argv):
    cmd, out = argv[0], Path(argv[1])
    if cmd == 'freeze': freeze(out)
    elif cmd == 'job':
        check_frozen(out); i = int(argv[2])
        (out / f'rows-{i:04d}.json').write_text(json.dumps(run_job(i)), encoding='utf-8')
    elif cmd == 'analyze': print(json.dumps(analyze(out), indent=1))
    elif cmd == 'run':
        workers = int(argv[argv.index('--workers') + 1]) if '--workers' in argv else 18
        freeze(out); check_frozen(out); t0 = time.perf_counter()
        # Longest jobs first so the pool drains evenly.
        order = sorted(range(len(JOBS)), key=lambda i: JOBS[i][0] not in ('portfolio', 'portfolio-no-learned'))
        with Pool(workers) as pool:
            for done, (i, rows) in enumerate(pool.imap_unordered(_indexed, order), 1):
                (out / f'rows-{i:04d}.json').write_text(json.dumps(rows), encoding='utf-8')
                if done % 20 == 0: print(f'{done}/{len(JOBS)} jobs, {time.perf_counter() - t0:.0f}s', flush=True)
        print(json.dumps(analyze(out), indent=1))


def _indexed(i): return i, run_job(i)


if __name__ == '__main__':
    main(sys.argv[1:])
