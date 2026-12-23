"""Preregistered confirmation: does the delayed-credit bandit help reach depth?

Primary outcome (fixed before any run): sealed-panel deep tasks solved at 10,000 trials,
portfolio-dc minus portfolio, paired by seed over seeds 10000-10049.
Decision rule: CONFIRMED if the 95% bootstrap lower bound is > 0; NOT CONFIRMED otherwise.
Secondary (reported, not decisive): the same at 3,000 trials; named tasks; the earlier
development panels. Every job and seed is reported.

  python examples/confirm_dc.py freeze OUTDIR [--trials T --seeds N]   # once, before jobs
  python examples/confirm_dc.py job OUTDIR INDEX                       # one per Slurm task
  python examples/confirm_dc.py analyze OUTDIR                         # after all jobs
  python examples/confirm_dc.py run OUTDIR [--workers N]               # local, all at once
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
if sys.version_info < (3, 10): raise SystemExit('Python >= 3.10 required')
from exnihilo.cosmos import new_state, initial_cases, step, task_witnesses
from exnihilo.evaluation import panels, deep_panels
from sealed_panel_dc import tasks as sealed_tasks
from confirm_panel import tasks as confirm_tasks

CONFIGS = {'portfolio-dc': ('portfolio', {'delayed_credit': True}), 'portfolio': ('portfolio', {})}


def strip(ts): return [{k: v for k, v in t.items() if k != 'reference'} for t in ts]
def sha(obj): return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def protocol(trials=10000, seeds=50):
    return {'schema': 'exnihilo-confirm-dc-v1', 'configs': CONFIGS, 'seeds': list(range(10000, 10000 + seeds)),
            'trials': trials, 'checkpoints': [c for c in (3000, 10000) if c <= trials] or [trials],
            'sealed_panel_sha256': sha(sealed_tasks()), 'sealed_panel': sealed_tasks(),
            'engine_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / 'exnihilo').glob('*.py'))},
            'primary': 'sealed deep tasks at final trials, portfolio-dc minus portfolio, paired by seed',
            'decision_rule': 'CONFIRMED iff 95% bootstrap lower bound > 0 (4000 resamples, seed 0)',
            'limits': 'Sealed panel written by the engine author; synthetic tasks; no invention claim.'}


def jobs(p): return [(c, s) for c in p['configs'] for s in p['seeds']]


def load(out): return json.loads((Path(out) / 'protocol.json').read_text(encoding='utf-8'))


def verify(out):
    p = load(out); now = protocol(p['trials'], len(p['seeds']))
    for k in ('sealed_panel_sha256', 'engine_sha256', 'seeds', 'trials', 'configs'):
        if json.dumps(p[k], sort_keys=True) != json.dumps(now[k], sort_keys=True):
            raise SystemExit(f'REFUSING: {k} differs from the frozen protocol')
    return p


def run_job(p, index):
    name, seed = jobs(p)[index]; mode, opts = p['configs'][name]
    sealed = strip(sealed_tasks()); dev = strip(confirm_tasks()) + strip(deep_panels()); named = panels()
    s = new_state(seed, initial_cases()); s['mode'] = mode; s.update(json.loads(json.dumps(opts)))
    rows = []; t0 = time.perf_counter()
    for n in range(1, p['trials'] + 1):
        step(s, mode=mode)
        if n in p['checkpoints']:
            w = task_witnesses(s, sealed)
            rows.append({'config': name, 'seed': seed, 'trials': n, 'seconds': time.perf_counter() - t0,
                         'sealed_deep': len(w), 'sealed_witnesses': {k: v['program'] for k, v in w.items()},
                         'dev_deep': len(task_witnesses(s, dev)), 'named': len(task_witnesses(s, named))})
    return rows


def boot(v):
    rng = random.Random(0); b = sorted(mean(rng.choices(v, k=len(v))) for _ in range(4000))
    return {'mean': mean(v), 'ci95': [b[99], b[3899]], 'n': len(v)}


def analyze(out):
    out = Path(out); p = load(out)
    rows = [r for f in sorted(out.glob('rows-*.json')) for r in json.loads(f.read_text(encoding='utf-8'))]
    final = p['checkpoints'][-1]; res = {'rows': len(rows), 'expected_rows': len(jobs(p)) * len(p['checkpoints']), 'means': {}, 'paired': {}}
    for c in p['checkpoints']:
        for name in p['configs']:
            rs = [r for r in rows if r['config'] == name and r['trials'] == c]
            if rs: res['means'][f'{name}@{c}'] = {k: mean(r[k] for r in rs) for k in ('sealed_deep', 'dev_deep', 'named', 'seconds')}
        for metric in ('sealed_deep', 'dev_deep', 'named'):
            v = []
            for seed in p['seeds']:
                a = [r[metric] for r in rows if r['config'] == 'portfolio-dc' and r['seed'] == seed and r['trials'] == c]
                b = [r[metric] for r in rows if r['config'] == 'portfolio' and r['seed'] == seed and r['trials'] == c]
                if a and b: v.append(a[0] - b[0])
            if v: res['paired'][f'dc-minus-plain/{metric}@{c}'] = boot(v)
    primary = res['paired'].get(f'dc-minus-plain/sealed_deep@{final}')
    complete = res['rows'] == res['expected_rows']
    res['verdict'] = ('INCOMPLETE' if not complete or not primary else
                      'CONFIRMED' if primary['ci95'][0] > 0 else 'NOT CONFIRMED')
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res


def main(argv):
    cmd, out = argv[0], Path(argv[1]); opt = lambda k, d: int(argv[argv.index(k) + 1]) if k in argv else d
    if cmd == 'freeze':
        out.mkdir(parents=True, exist_ok=False)
        (out / 'protocol.json').write_text(json.dumps(protocol(opt('--trials', 10000), opt('--seeds', 50)), indent=1), encoding='utf-8')
        p = load(out); print(f"frozen: {len(jobs(p))} jobs, panel {p['sealed_panel_sha256'][:16]}")
    elif cmd == 'job':
        p = verify(out); i = int(argv[2])
        (out / f'rows-{i:04d}.json').write_text(json.dumps(run_job(p, i)), encoding='utf-8')
    elif cmd == 'analyze':
        r = analyze(out); print(json.dumps({k: v for k, v in r.items() if k != 'means'}, indent=1))
    elif cmd == 'run':
        p = verify(out); n = len(jobs(p))
        with Pool(opt('--workers', 18)) as pool:
            for i, rows in pool.imap_unordered(_job, [(str(out), i) for i in range(n)]):
                (out / f'rows-{i:04d}.json').write_text(json.dumps(rows), encoding='utf-8')
        r = analyze(out); print(json.dumps({k: v for k, v in r.items() if k != 'means'}, indent=1))


def _job(arg):
    out, i = arg; return i, run_job(load(out), i)


if __name__ == '__main__':
    main(sys.argv[1:])
