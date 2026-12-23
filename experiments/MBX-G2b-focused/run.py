"""MBX-G2b focused comparison (DEVELOPMENT; synthetic world v2; Astra's third Gate 2 review, items 1-5).

Seven arms with matched exploration (epsilon 0.2) and feedback: M0-RAW, M3-RAW, M3-ADV, M3-CTR (contrastive, dev-only),
dense-CTR, kNN, LinUCB. Bounded and equal tuning: every arm gets 4 configurations x 2 tuning seeds, and its best is
chosen by mean greedy regret on a separate tuning evaluation set (ties: less controller work). The chosen
configuration is then evaluated on 5 fresh seeds (real feedback: online stationary, matched-delay, reversal, context)
and 3 seeds per action-independent null (constant positive, constant negative, online randomized, block permutation).

    py -3.12 -I run.py OUT_DIR tune [--workers 5]
    py -3.12 -I run.py OUT_DIR eval [--workers 5]        (reads OUT_DIR/tune.jsonl, writes OUT_DIR/chosen.json)

Earlier results (experiments/MBX-G2-diagnostics) are preserved; nothing here overwrites them.
"""
import json
import statistics as S
import sys
import time
from fractions import Fraction
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

N_TRAIN = 300
TUNE_SEEDS = (100, 101)
EVAL_SEEDS, NULL_SEEDS = range(5), range(3)
TUNE_EVAL_SEED, EVAL_SEED = 8001, 9001
ALPHAS = ((1, 1), (4, 1))
ARMS = {
    'M0-RAW': ({'encoder': 'M0'}, 'eta', ((1, 20), (1, 5))),
    'M3-RAW': ({'encoder': 'M3'}, 'eta', ((1, 20), (1, 5))),
    'M3-ADV': ({'encoder': 'M3', 'target': 'adv'}, 'eta', ((1, 20), (1, 5))),
    'M3-CTR': ({'encoder': 'M3', 'rule': 'contrastive'}, 'eta', ((1, 20), (1, 5))),
    'dense-CTR': ({'scorer': 'dense', 'rule': 'contrastive'}, 'eta', ((1, 20), (1, 5))),
    'kNN': ({'scorer': 'knn'}, 'knn_k', (1, 5)),
    'LinUCB': ({'scorer': 'linucb'}, 'linucb_alpha', ((1, 10), (1, 1))),
}
REAL = ('stationary', 'delayed', 'reversal', 'context')
NULLS = ('const_pos', 'const_neg', 'random', 'permute')


def tune_jobs():
    out = []
    for arm, (base, knob, vals) in ARMS.items():
        for al in ALPHAS:
            for v in vals:
                for s in TUNE_SEEDS:
                    out.append({'phase': 'tune', 'arm': arm, 'cfg': {**base, 'alpha': al, knob: v}, 'scenario': 'stationary', 'seed': s})
    return out


def eval_jobs(chosen):
    out = []
    for arm, cfg in chosen.items():
        for sc in REAL:
            for s in EVAL_SEEDS:
                out.append({'phase': 'eval', 'arm': arm, 'cfg': cfg, 'scenario': sc, 'seed': s})
        for sc in NULLS:
            for s in NULL_SEEDS:
                out.append({'phase': 'eval', 'arm': arm, 'cfg': cfg, 'scenario': sc, 'seed': s})
    return out


def _f(v):
    if isinstance(v, Fraction):
        return round(float(v), 4)
    if isinstance(v, dict):
        return {str(k): _f(x) for k, x in v.items()}
    return v


def run_job(job):
    from rei.mbx import MBXConfig, MBXController
    from rei.mbx import synthetic2 as W
    from rei.mbx.rng import derive_seed
    s, sc = job['seed'], job['scenario']
    cfg = {k: (tuple(v) if isinstance(v, list) else v) for k, v in job['cfg'].items()}
    cfg.update(exploration_seed=derive_seed('explore', s), projection_seed=derive_seed('projection', s))
    c = MBXController(MBXConfig(**cfg))
    wk = {}
    if sc == 'reversal':
        wk = {'rule': 'reversal', 'switch': 150}
    elif sc == 'context':
        wk = {'rule': 'context'}
    elif sc in NULLS:
        wk = {'null': sc}
    w = W.World(task_seed=derive_seed('task', s), reward_seed=derive_seed('reward', s), **wk)
    t0 = time.perf_counter()
    rec = {**job, 'curve': {}, 'final': {}}
    seed_eval = TUNE_EVAL_SEED if job['phase'] == 'tune' else EVAL_SEED
    main = {'reversal': lambda: W.eval_set(seed_eval + 2, 96, rule='reversal', t_index=1),
            'context': lambda: W.eval_set(seed_eval + 3, 96, rule='context')}.get(sc, lambda: W.eval_set(seed_eval, 96))()
    delay = 50 if sc == 'delayed' else None
    for n in (N_TRAIN // 3, N_TRAIN - N_TRAIN // 3):
        W.train(c, w, n, delay_block=delay)
        if job['phase'] == 'eval' and sc in ('stationary', 'delayed'):
            r = W.evaluate(c, main)
            rec['curve'][str(c.state.step)] = {'noprior': _f(r['noprior_acc']), 'greedy': _f(r['greedy_acc']),
                                               'regret': _f(r['regret'])}
    tt = time.perf_counter()
    rec['final']['main'] = _f(W.evaluate(c, main))
    rec['ms_per_decision'] = 1000 * (time.perf_counter() - tt) / len(main)
    rec['utility_updates'] = c.state.scorer.get('ctr_updates') if cfg.get('rule') == 'contrastive' else c.state.scorer.get('updates')
    if job['phase'] == 'eval' and sc == 'stationary':
        rec['final']['unseen'] = _f(W.evaluate(c, W.eval_set(EVAL_SEED + 1, 48, packaged=True)))
        base = main[:48]
        rec['perturb'] = {}
        for kind in W.PERTURBATIONS:
            pe = [W.perturb(e, kind, s) for e in base]
            rec['perturb'][kind] = {'eval': {k: v for k, v in _f(W.evaluate(c, pe)).items() if k in ('greedy_acc', 'noprior_acc', 'regret', 'regret_noprior')},
                                    'stability': _f(W.stability(c, base, pe))}
    d = c.choose_activation(*main[0][:2], mode='exam')
    rec['decision_work'] = dict(d.decision_work)
    rec['state_bytes'] = len(c.state.canonical())
    rec['wall_s'] = time.perf_counter() - t0
    rec['state_hash'] = c.state_hash()
    return rec


def choose(tune_path):
    rs = [json.loads(l) for l in open(tune_path, encoding='utf-8')]
    by = {}
    for r in rs:
        by.setdefault((r['arm'], json.dumps(r['cfg'], sort_keys=True)), []).append(r)
    chosen, table = {}, []
    for arm in ARMS:
        cands = [(S.mean(x['final']['main']['regret'] for x in v), S.mean(sum(x['decision_work'].values()) for x in v), k)
                 for (a, k), v in by.items() if a == arm]
        cands.sort()
        chosen[arm] = json.loads(cands[0][2])
        table += [{'arm': arm, 'cfg': json.loads(k), 'regret': round(rg, 4), 'work': wk} for rg, wk, k in cands]
    return chosen, table


def pool_run(jobs, path, workers):
    done = set()
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            r = json.loads(line)
            done.add(json.dumps([r['arm'], r['cfg'], r['scenario'], r['seed']], sort_keys=True))
    todo = [j for j in jobs if json.dumps([j['arm'], j['cfg'], j['scenario'], j['seed']], sort_keys=True) not in done]
    print(f'{len(jobs)} jobs, {len(todo)} to run', flush=True)
    t0 = time.time()
    with get_context('spawn').Pool(workers) as pool, path.open('a', encoding='utf-8') as f:
        for i, r in enumerate(pool.imap_unordered(run_job, todo), 1):
            f.write(json.dumps(r, sort_keys=True) + '\n'); f.flush()
            if i % 10 == 0 or i == len(todo):
                print(f'{i}/{len(todo)} done, {time.time() - t0:.0f} s', flush=True)


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    phase = sys.argv[2]
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 5
    if phase == 'tune':
        pool_run(tune_jobs(), out / 'tune.jsonl', workers)
    elif phase == 'eval':
        chosen, table = choose(out / 'tune.jsonl')
        (out / 'chosen.json').write_text(json.dumps({'chosen': chosen, 'tuning': table}, indent=1), encoding='utf-8')
        pool_run(eval_jobs(chosen), out / 'eval.jsonl', workers)


if __name__ == '__main__':
    main()
