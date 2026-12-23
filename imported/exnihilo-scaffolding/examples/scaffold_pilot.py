"""Structural scaffolding, DEVELOPMENT pilot (branch explore/scaffolding; dev panels; not a confirmation).

Why did random abstractions (sham memory) help nearly as much as remembered ones? Seven arms, each library matched to the
causal arm's (kind, size) profile for the same test seed (same count, branching factor and program length):
none, random, inert, diverse, distance, experience, causal (see exnihilo/scaffold.py for definitions).
Experience: 3 lineages x 12 episodes of memory.POLICY (as in lifelong_pilot). Test: original synthetic roots, 20 paired
seeds, 3,000 trials. Recorded per run: first-solving trial of every dev deep task (deep_panels + confirm panel) and
named task, cumulative seconds and work every 100 trials (for equal-time / equal-work analysis), library preparation
seconds (charged to the arm), and scaffold.diagnostics.

  python examples/scaffold_pilot.py run OUTDIR [--workers 18] [--seeds 20] [--episodes 12] [--trials 1500] [--test-trials 3000]
"""
import copy
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import memory as M, scaffold as S  # noqa: E402
from exnihilo.cosmos import new_state, initial_cases, step, task_witnesses  # noqa: E402
from exnihilo.evaluation import panels, deep_panels  # noqa: E402
from confirm_panel import tasks as confirm_tasks  # noqa: E402
from lifelong_pilot import build  # noqa: E402

ARMS = ('none', 'random', 'inert', 'diverse', 'distance', 'experience', 'causal')
CONTRASTS = [('inert', 'none', 'altered sampling/branching alone'), ('random', 'inert', 'new reachable functions (shortcuts)'),
             ('distance', 'random', 'deliberate accessibility'), ('diverse', 'random', 'structural diversity'),
             ('experience', 'random', 'acquired knowledge'), ('causal', 'experience', 'causal valuation'),
             ('causal', 'none', 'full memory effect'), ('random', 'none', 'random scaffolding effect')]


def strip(ts): return [{k: v for k, v in t.items() if k != 'reference'} for t in ts]


def test_job(job):
    arm, seed, trials, store = job
    s = new_state(seed, initial_cases()); s['mode'] = 'portfolio'; kinds = {w['kind'] for w in s['worlds'].values()}
    chosen = M.select(store, kinds, 'test', random.Random(seed), M.POLICY); prof = S.profile(store, chosen)
    rng = random.Random(f'{seed}-{arm}'); t0 = time.perf_counter(); imported = []
    if arm == 'causal': imported = S.install(s, [store['entries'][p]['program'] for p, _ in chosen], [k for k, _ in prof], arm)
    elif arm == 'experience': imported = S.install(s, *S.experience_library(rng, prof, store), arm)
    elif arm != 'none': imported = S.install(s, *S.BUILDERS[arm](rng, prof, s), arm)
    prep = time.perf_counter() - t0
    deep = strip(deep_panels()) + strip(confirm_tasks()); named = panels(); clock = []; t1 = time.perf_counter(); work = 0
    for n in range(1, trials + 1):
        work += step(s, mode='portfolio')['work']['units']
        if n % 100 == 0: clock.append([n, time.perf_counter() - t1, work])
    first = {k: v['trial'] for k, v in task_witnesses(s, deep).items()}
    named_first = {k: v['trial'] for k, v in task_witnesses(s, named).items()}
    return {'arm': arm, 'seed': seed, 'imported': len(imported), 'profile': prof, 'prep_seconds': prep, 'clock': clock,
            'deep_first': first, 'named_first': named_first, 'diagnostics': S.diagnostics(s, imported),
            'library': [s['lib'][p]['program'] for p in imported]}


def solved_by(row, key, budget, axis):
    """Tasks solved within a budget on axis 'trials', 'seconds' (incl. preparation) or 'work'."""
    if axis == 'trials': limit = budget
    else:
        col = 1 if axis == 'seconds' else 2; extra = row['prep_seconds'] if axis == 'seconds' else 0
        limit = max([n for n, sec, w in row['clock'] if (sec + extra if col == 1 else w) <= budget], default=0)
    return sum(t <= limit for t in row[key].values())


def boot(values):
    rng = random.Random(0); b = sorted(mean(rng.choices(values, k=len(values))) for _ in range(4000))
    return {'mean': round(mean(values), 3), 'ci95': [round(b[99], 3), round(b[3899], 3)], 'n': len(values),
            'pos': sum(v > 0 for v in values), 'neg': sum(v < 0 for v in values)}


def analyze(rows, seeds, trials):
    get = lambda arm, seed: next(r for r in rows if r['arm'] == arm and r['seed'] == seed)
    res = {'means': {}, 'contrasts': {}, 'diagnostics': {}}
    for arm in ARMS:
        rs = [r for r in rows if r['arm'] == arm]
        res['means'][arm] = {f'deep@{c}': mean(solved_by(r, 'deep_first', c, 'trials') for r in rs) for c in (300, 1000, trials)}
        res['means'][arm]['named'] = mean(len(r['named_first']) for r in rs)
        res['diagnostics'][arm] = {k: mean(r['diagnostics'][k] for r in rs) for k in ('library', 'mean_size', 'trials_using_library', 'work_per_trial', 'semantic_diversity', 'accessibility_gain')}
        res['diagnostics'][arm]['prep_seconds'] = mean(r['prep_seconds'] for r in rs)
        res['diagnostics'][arm]['seconds'] = mean(r['clock'][-1][1] for r in rs)
    for a, b, meaning in CONTRASTS:
        out = {'meaning': meaning}
        for axis in ('trials', 'seconds', 'work'):
            vals = []
            for sd in seeds:
                ra, rb, rn = get(a, sd), get(b, sd), get('none', sd)
                budget = trials if axis == 'trials' else rn['clock'][-1][1] if axis == 'seconds' else rn['clock'][-1][2]
                vals.append(solved_by(ra, 'deep_first', budget, axis) - solved_by(rb, 'deep_first', budget, axis))
            out[f'deep_equal_{axis}'] = boot(vals)
        res['contrasts'][f'{a}-minus-{b}'] = out
    # Endogenous topology, descriptive: does a library's accessibility gain go with deep tasks across all runs?
    xs = [r['diagnostics']['accessibility_gain'] for r in rows]; ys = [len(r['deep_first']) for r in rows]
    mx, my = mean(xs), mean(ys); sx = sum((x - mx) ** 2 for x in xs) ** .5; sy = sum((y - my) ** 2 for y in ys) ** .5
    res['accessibility_vs_deep_r'] = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy) if sx and sy else None
    us = [r['diagnostics']['trials_using_library'] for r in rows]; mu = mean(us); su = sum((u - mu) ** 2 for u in us) ** .5
    res['library_use_vs_deep_r'] = sum((u - mu) * (y - my) for u, y in zip(us, ys)) / (su * sy) if su and sy else None
    return res


def main(argv):
    cmd, out = argv[0], Path(argv[1]); opt = lambda k, d: int(argv[argv.index(k) + 1]) if k in argv else d
    if cmd != 'run': raise SystemExit(__doc__)
    W, K, E, T, TT, L = opt('--workers', 18), opt('--seeds', 20), opt('--episodes', 12), opt('--trials', 1500), opt('--test-trials', 3000), 3
    out.mkdir(parents=True, exist_ok=False); t0 = time.perf_counter()
    (out / 'protocol.json').write_text(json.dumps({'status': 'development pilot (exploratory branch)', 'arms': ARMS, 'seeds': K,
                                                    'episodes': E, 'trials': T, 'test_trials': TT, 'lineages': L}, indent=1), encoding='utf-8')
    with Pool(W) as pool:
        built = pool.map(build, [('full', lin, E, T) for lin in range(L)])
        stores = {b['lineage']: b['snapshots'][E] for b in built}
        for lin, st in stores.items(): M.save(st, out / f'store-{lin}.json')
        print(f'experience built {time.perf_counter() - t0:.0f}s', flush=True)
        seeds = [9500 + i for i in range(K)]
        rows = pool.map(test_job, [(arm, sd, TT, stores[i % L]) for i, sd in enumerate(seeds) for arm in ARMS])
    (out / 'rows.json').write_text(json.dumps(rows), encoding='utf-8')
    res = analyze(rows, seeds, TT); res['seconds'] = time.perf_counter() - t0
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
