"""RS2 (Cosmos, DEVELOPMENT) — counterfactual developmental-affordance valuation of retained capabilities.

Question (Astra, 2026-12-01): does selecting inventions for what they ENABLE causally improve subsequent invention,
after charging the cost of estimating what they enable?

Protocol, per generated RS1 v2 world (worlds are the statistical unit):
  1. Checkpoint. One phase-1 exploration (observable-affordance Go-Explore, S1 steps) produces a candidate pool of
     compound actions (macros): windows that crossed into a new affordance cell ("historically novel") and matched
     random windows of equal length from the same history (not novel). Every arm starts from this identical pool.
  2. Retention. Each arm keeps K macros by its policy:
       none        keep nothing (plain observable exploration downstream)
       random      K uniformly at random
       novelty     historical novelty: crossing windows first, most recent first
       utility     immediate usefulness: fraction of probe executions that craft a tool        (probe steps charged)
       reuse       frequency of the window in the organism's own action history                  (free: history)
       afford      observable affordance expansion: mean change in #executable actions on probes  (probe steps charged)
       cf-item     counterfactual, randomized subsets: per-macro mean downstream tool discovery of short forked
                   rollouts containing it minus those not containing it                           (rollout steps charged)
       cf-group    counterfactual, best whole subset among the same forked rollouts (complementarity)  (charged)
     The cf-* arms are also run UNCHARGED (cf-item-free, cf-group-free) to separate the value of the information from
     its cost. The forked rollouts score only OBSERVABLE discoveries (tools acquired), never the hidden targets.
  3. Downstream. A fresh exploration from the start state with the retained macros, for B steps minus whatever the
     arm's valuation consumed. Endpoint: hidden target tools reached (pp of reachable targets), averaged over reps.

Limits: macros are world-specific, so "downstream" is continued development in the same world, not cross-world
transfer; valuation steps are environment steps (wall-clock is reported too).

  python examples/rs2_counterfactual.py run OUT.json [--worlds 12] [--reps 4] [--variants ...] [--workers 1]
         [--s1 3000] [--budget 8000] [--k 4] [--subsets 8] [--rollout 500] [--probes 12]
         [--deep 1]       counterfactual rollouts fork from the 8 most developed archived states instead of the start
         [--amortize A]   one valuation is reused for A downstream runs: each run is charged 1/A of its cost
"""
import json
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rs1_v2 as R  # noqa: E402

POLICIES = ('none', 'random', 'novelty', 'utility', 'reuse', 'afford', 'cf-item', 'cf-group', 'cf-item-free', 'cf-group-free')


def explore(w, steps, seed, macros=(), collect=False, init=None):
    """Observable-cell Go-Explore. Returns tools first acquired (step), the pool of candidate windows if collect,
    the action history and the archived states."""
    rng = random.Random(seed); s0 = R.start(w); got = {}; n = 0; hist = []; pool = []
    arch = {tuple(R.actions(w, x)): [x, 0] for x in (init or [s0])}; macros = [list(m) for m in macros]
    while n < steps:
        keys = list(arch); c = rng.choices(keys, [1 / math.sqrt(arch[k][1] + 1) for k in keys])[0]
        arch[c][1] += 1; s = arch[c][0]; path = []; sig0 = c
        for _ in range(R.EXPLORE):
            if n >= steps: break
            seq = rng.choice(macros) if macros and rng.random() < 0.25 else [rng.choice(R.actions(w, s))]
            for a in seq:
                a = tuple(a)
                if n >= steps or a not in R.actions(w, s): break
                s = R.step(w, s, a); n += 1; path.append(a); hist.append(a)
                for t in s[1]: got.setdefault(t, n)
                k = tuple(R.actions(w, s))
                if k not in arch:
                    arch[k] = [s, 0]
                    if collect and k != sig0:
                        L = min(8, len(path))
                        if L >= 2:
                            pool.append({'macro': path[-L:], 'cross': True, 't': n})
                            i = rng.randrange(len(hist) - L + 1); pool.append({'macro': hist[i:i + L], 'cross': False, 't': n})
    return got, pool, hist, [v[0] for v in arch.values()]


def dedupe(pool, cap):
    seen = {}; out = []
    for p in reversed(pool):  # keep the most recent instance
        key = tuple(map(tuple, p['macro']))
        if key not in seen: seen[key] = 1; out.append(p)
    cross = [p for p in out if p['cross']][:cap // 2]; rand = [p for p in out if not p['cross']][:cap - len(cross)]
    return cross + rand


def occurrences(hist, m):
    L = len(m); return sum(1 for i in range(len(hist) - L + 1) if hist[i:i + L] == m)


def probe(w, m, states, rng, n):
    """Execute macro m from n sampled archived states. Returns (crafted fraction, mean affordance change, steps used)."""
    craft = 0; gain = 0.0; used = 0; ok = 0
    for s in rng.sample(states, min(n, len(states))):
        a0 = len(R.actions(w, s)); t0 = len(s[1])
        for a in m:
            a = tuple(a)
            if a not in R.actions(w, s): break
            s = R.step(w, s, a); used += 1
        ok += 1; craft += len(s[1]) > t0; gain += len(R.actions(w, s)) - a0
    return craft / max(ok, 1), gain / max(ok, 1), used


def retain(w, policy, pool, hist, states, k, seed, subsets, rollout, probes, deep=False, amortize=1):
    """Return (retained macros, environment steps charged)."""
    rng = random.Random(seed); idx = list(range(len(pool))); ms = [p['macro'] for p in pool]
    if policy == 'none' or not pool: return [], 0
    if policy == 'random': return [ms[i] for i in rng.sample(idx, min(k, len(idx)))], 0
    if policy == 'novelty': return [ms[i] for i in sorted(idx, key=lambda i: (not pool[i]['cross'], -pool[i]['t']))[:k]], 0
    if policy == 'reuse': return [ms[i] for i in sorted(idx, key=lambda i: (-occurrences(hist, ms[i]), rng.random()))[:k]], 0
    if policy in ('utility', 'afford'):
        sc = {}; cost = 0
        for i in idx:
            cr, ga, u = probe(w, ms[i], states, rng, probes); cost += u; sc[i] = cr if policy == 'utility' else ga
        return [ms[i] for i in sorted(idx, key=lambda i: (-sc[i], rng.random()))[:k]], cost
    # counterfactual: forked short rollouts from the start state with random K-subsets of the pool
    runs = []; init = sorted(states, key=lambda x: -len(x[1]))[:8] if deep else None  # deep: fork from the most developed archived states
    for j in range(subsets):
        sub = rng.sample(idx, min(k, len(idx)))
        got, _, _, _ = explore(w, rollout, seed * 1000 + j, [ms[i] for i in sub], init=init)
        runs.append((sub, len(got)))  # tools first acquired in the rollout (from deep states: tools held there count too)
    cost = 0 if policy.endswith('-free') else (subsets * rollout) // amortize  # one valuation reused for `amortize` downstream runs
    if policy.startswith('cf-group'): return [ms[i] for i in max(runs, key=lambda r: r[1])[0]], cost
    mean = sum(r[1] for r in runs) / len(runs); val = {}
    for i in idx:
        inn = [r[1] for r in runs if i in r[0]]
        val[i] = (sum(inn) / len(inn) - mean) if inn else -1e9  # never sampled: lowest priority
    return [ms[i] for i in sorted(idx, key=lambda i: (-val[i], rng.random()))[:k]], cost


def job(a):
    v, wi, rep, o = a
    w = R.make_world(1000 + wi, v); _, tg = R.enabling_value(w); tg = set(tg)
    _, pool, hist, states = explore(w, o['s1'], seed=wi * 7919, collect=True)  # identical checkpoint for every arm/rep
    pool = dedupe(pool, 32); rows = []
    for pol in POLICIES:
        t0 = time.perf_counter()
        keep, cost = retain(w, pol, pool, hist, states, o['k'], wi * 100 + rep, o['subsets'], o['rollout'], o['probes'], bool(o['deep']), o['amortize'])
        got, _, _, _ = explore(w, max(0, o['budget'] - cost), seed=wi * 100 + rep + 50_000, macros=keep)
        rows.append({'variant': v, 'world': wi, 'rep': rep, 'policy': pol, 'charged_steps': cost, 'pool': len(pool),
                     'targets_total': len(tg), 'targets': sum(t in got for t in tg), 'tools': len(got),
                     'seconds': round(time.perf_counter() - t0, 3)})
    return rows


PAIRS = [(p, 'random') for p in POLICIES if p != 'random'] + [('cf-item', 'afford'), ('cf-group', 'afford'), ('cf-item', 'none'),
                                                               ('cf-item-free', 'afford'), ('cf-group-free', 'afford'), ('afford', 'none')]


def main(argv):
    out = Path(argv[2]); opt = lambda key, d: argv[argv.index(key) + 1] if key in argv else d
    NW = int(opt('--worlds', 12)); reps = int(opt('--reps', 4)); W = int(opt('--workers', 1))
    variants = opt('--variants', 'distract,decoy,entangled,complementary').split(',')
    o = {k: int(opt('--' + k, d)) for k, d in (('s1', 3000), ('budget', 8000), ('k', 4), ('subsets', 8), ('rollout', 500), ('probes', 12), ('deep', 0), ('amortize', 1))}
    jobs = [(v, wi, r, o) for v in variants for wi in range(NW) for r in range(reps)]
    t0 = time.perf_counter()
    if W > 1:
        with Pool(W) as p: rows = [x for rs in p.map(job, jobs, chunksize=1) for x in rs]
    else: rows = [x for j in jobs for x in job(j)]
    summ = {}; pairs = {}
    for v in variants:
        pw = {}
        for pol in POLICIES:
            Rw = [x for x in rows if x['variant'] == v and x['policy'] == pol]
            pw[pol] = [100 * sum(x['targets'] / max(x['targets_total'], 1) for x in Rw if x['world'] == wi) / reps for wi in range(NW)]
            summ[f'{v}:{pol}'] = {'targets_pp': round(sum(pw[pol]) / NW, 1), 'tools': round(sum(x['tools'] for x in Rw) / len(Rw), 2),
                                  'charged_steps': round(sum(x['charged_steps'] for x in Rw) / len(Rw)),
                                  'seconds': round(sum(x['seconds'] for x in Rw) / len(Rw), 2)}
        for a, b in PAIRS:
            d = [x - y for x, y in zip(pw[a], pw[b])]
            pairs[f'{v}:{a}-{b}'] = {'mean_pp': round(sum(d) / NW, 1), 'ci95': R.boot(d), 'worlds_better': sum(x > 0 for x in d), 'worlds_worse': sum(x < 0 for x in d)}
    res = {'status': 'development (RS2 pilot)', 'options': o, 'worlds': NW, 'reps': reps, 'wall': round(time.perf_counter() - t0, 1),
           'summary': summ, 'paired': pairs, 'rows': rows}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, x in summ.items(): print(k, x)
    for k, x in pairs.items(): print(k, x)


if __name__ == '__main__':
    main(sys.argv)
