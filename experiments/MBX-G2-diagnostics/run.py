"""MBX-G2 diagnostics (DEVELOPMENT; synthetic world v2 only; no REI solver, no sealed or spent material).

Astra's Gate 2 review: representation interference (encoders M0-M3), prior and learning-rate screen, support modes,
baselines, RAW vs ADV, null distributions (randomized reward, zero-mean reward, within-block permutation), rule
reversal, context-dependent rules, noise, and generalization to unseen structure.

    py -3.12 -I run.py OUT_DIR [--workers 5] [--only GROUP[,GROUP]] [--smoke]

Every job is deterministic: task, reward, exploration and projection seeds derive from the job's seed index; the
evaluation sets come from fixed seeds shared by every arm. Writes OUT_DIR/jobs.jsonl (one record per job).
Local runs: at most 5 workers (methodology §8); wall-time figures are indicative only.
"""
import json
import os
import sys
import time
from fractions import Fraction
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EVAL_SEED = 9001
N_TRAIN = 300
F = lambda *a: list(a)  # noqa: E731
ETAS = [(1, 100), (1, 20), (1, 10), (1, 5)]
ALPHAS = [(0, 1), (1, 2), (1, 1), (2, 1), (4, 1)]
ENCODERS = ['M0', 'M1', 'M2', 'M3']


def jobs(smoke=False):
    out = []
    seeds3, seeds5 = range(3), range(5)

    def add(group, cfg, world=None, seeds=seeds3, n=N_TRAIN, evals=('main', 'unseen')):
        for s in seeds:
            out.append({'group': group, 'cfg': cfg, 'world': world or {}, 'seed': s, 'n': n, 'evals': list(evals)})
    for enc in ENCODERS:                                             # A: encoder x eta x alpha
        for eta in ETAS:
            for al in ALPHAS:
                add('A', {'encoder': enc, 'eta': eta, 'alpha': al})
    for enc in ('M0', 'M2'):                                         # B: support and prior modes
        for sm in ('mean', 'specific'):
            for pm in ('gate', 'support'):
                add('B', {'encoder': enc, 'support_mode': sm, 'prior_mode': pm})
    for sc in ('act', 'random', 'frequency', 'knn', 'linucb', 'dense'):   # C: baselines (defaults)
        add('C', {'scorer': sc})
    add('C', {'scorer': 'dense', 'target': 'adv'})
    for enc in ('M0', 'M2'):                                         # D: RAW vs ADV
        for tg in ('raw', 'adv'):
            add('D', {'encoder': enc, 'target': tg, 'eta': (1, 10), 'alpha': (1, 1)})
    for enc in ENCODERS:                                             # E: nulls and matched real runs (5 seeds)
        add('E', {'encoder': enc}, seeds=seeds5)
        for null in ('random', 'zero_mean', 'permute'):
            add('E', {'encoder': enc}, {'null': null}, seeds=seeds5)
    for cfg in ({'encoder': 'M0'}, {'encoder': 'M2'}, {'scorer': 'knn'}, {'scorer': 'dense'}):   # F: rule changes
        add('F', cfg, {'rule': 'reversal', 'switch': 150}, evals=('main', 'reversed'))
        add('F', cfg, {'rule': 'context'}, evals=('context',))
    for enc in ('M0', 'M2'):                                         # G: noisy feedback
        add('G', {'encoder': enc}, {'noise': (1, 10)})
    if smoke:
        out = [j for j in out if j['seed'] == 0][::25]
        for j in out:
            j['n'] = 20
    return out


def _frac(v):
    if isinstance(v, Fraction):
        return round(float(v), 4)
    if isinstance(v, dict):
        return {k: _frac(x) for k, x in v.items()}
    return v


def run_job(job):
    from rei.mbx import MBXConfig, MBXController
    from rei.mbx import synthetic2 as W
    from rei.mbx.rng import derive_seed
    s = job['seed']
    cfg = dict(job['cfg'])
    for k in ('eta', 'alpha'):
        if k in cfg:
            cfg[k] = tuple(cfg[k])
    cfg.update(exploration_seed=derive_seed('explore', s), projection_seed=derive_seed('projection', s))
    c = MBXController(MBXConfig(**cfg))
    wk = dict(job['world'])
    if 'noise' in wk:
        wk['noise'] = Fraction(*wk['noise'])
    w = W.World(task_seed=derive_seed('task', s), reward_seed=derive_seed('reward', s), **wk)
    evals = {'main': lambda: W.eval_set(EVAL_SEED, 96),
             'unseen': lambda: W.eval_set(EVAL_SEED + 1, 48, packaged=True),
             'reversed': lambda: W.eval_set(EVAL_SEED + 2, 96, rule='reversal', t_index=1),
             'context': lambda: W.eval_set(EVAL_SEED + 3, 96, rule='context')}
    sets = {k: evals[k]() for k in job['evals']}
    rec = {**job, 'curve': {}, 'final': {}}
    t0 = time.perf_counter()
    units = []
    half = job['n'] // 3
    for stage, n in (('n%d' % half, half), ('n%d' % job['n'], job['n'] - half)):
        tt = time.perf_counter()
        before = c.state.step
        W.train(c, w, n)
        rec.setdefault('train_s_per_decision', []).append((time.perf_counter() - tt) / max(n, 1))
        first = job['evals'][0]
        rec['curve'][stage] = _frac(W.evaluate(c, sets[first]))
        rec['curve'][stage]['events'] = c.state.step
        rec['curve'][stage]['updates'] = c.state.scorer.get('updates')
    for k, ts in sets.items():
        if k == job['evals'][0]:
            rec['final'][k] = rec['curve']['n%d' % job['n']]            # already evaluated at the last stage
            continue
        tt = time.perf_counter()
        rec['final'][k] = _frac(W.evaluate(c, ts))
        rec['final'][k]['eval_s_per_decision'] = (time.perf_counter() - tt) / len(ts)
    d = c.choose_activation(*sets[job['evals'][0]][0][:2], mode='exam')
    rec['decision_work'] = dict(d.decision_work)
    rec['decision_path'] = d.path
    if c.config.scorer == 'mbx':
        rec['overlap'] = _frac(W.code_overlap(c, sets[job['evals'][0]][:24]))
    rec['state_bytes'] = len(c.state.canonical())
    rec['wall_s'] = time.perf_counter() - t0
    rec['state_hash'] = c.state_hash()
    return rec


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 5
    js = jobs('--smoke' in sys.argv)
    if '--only' in sys.argv:
        keep = set(sys.argv[sys.argv.index('--only') + 1].split(','))
        js = [j for j in js if j['group'] in keep]
    path = out / 'jobs.jsonl'
    done = set()
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            r = json.loads(line)
            done.add(json.dumps([r['group'], r['cfg'], r['world'], r['seed'], r['n']], sort_keys=True))
    todo = [j for j in js if json.dumps([j['group'], j['cfg'], j['world'], j['seed'], j['n']], sort_keys=True) not in done]
    print(f'{len(js)} jobs, {len(todo)} to run, {workers} workers', flush=True)
    t0 = time.time()
    with get_context('spawn').Pool(workers) as pool, path.open('a', encoding='utf-8') as f:
        for i, r in enumerate(pool.imap_unordered(run_job, todo), 1):
            f.write(json.dumps(r, sort_keys=True) + '\n'); f.flush()
            if i % 10 == 0 or i == len(todo):
                print(f'{i}/{len(todo)} done, {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    os.environ.setdefault('PYTHONHASHSEED', '0')
    main()
