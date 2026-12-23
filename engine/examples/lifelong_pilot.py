"""Lifelong memory, DEVELOPMENT pilot (not a confirmation; panels used here are spent/dev data).

Question: does experience on OTHER domains, carried as memory, help on an unseen domain at equal test budget, and is
that help bigger than its acquisition cost? Does it survive sham memory, memory without safeguards, carrying everything,
and a shifted (possibly misleading) test domain?

Phase 1 (experience): lineages build a memory store over EPISODES runs on procedurally generated domains from three
unrelated families (series = number lists, text, tables = record lists), rotating families. Policies:
  full    memory.POLICY (research regime: isolated control lineage, counterfactual + coalition credit, dormancy, caps)
  unsafe  memory.UNSAFE (popularity, no dormancy/caps/control/credit, blind arm sees memory)
  raw     memory.RAW (most recent abstractions, no consolidation machinery)
Snapshots of each store after 0, 3 and EPISODES episodes.

Phase 2 (test): fresh runs on the original synthetic roots (text/list/records) the lineages never saw, TEST_TRIALS
trials, test seeds paired across arms. Arms: none; full@3; full@E; full@E with selector random; sham@E (random programs
of the same count/size/kind as full@E's import); all@E (carry every active entry, up to 48, no selection); unsafe@E;
raw@E. Memory is frozen during tests. Measures at checkpoints: dev deep tasks (evaluation.deep_panels + confirm_panel),
named tasks, native distinctions, work units, wall seconds; plus the experience cost per lineage.
Negative transfer: the same arms on evaluation.suites()['shifted-synthetic'] (native distinctions only).

  python examples/lifelong_pilot.py run OUTDIR [--workers N] [--episodes E] [--trials T] [--test-trials T2] [--seeds K]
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
from exnihilo import memory as M  # noqa: E402
from exnihilo.cosmos import new_state, initial_cases, step, task_witnesses, digest, dump  # noqa: E402
from exnihilo.evaluation import panels, deep_panels, suites  # noqa: E402
from confirm_panel import tasks as confirm_tasks  # noqa: E402

POLICIES = {'full': M.POLICY, 'unsafe': M.UNSAFE, 'raw': M.RAW}
CHECKPOINTS = (300, 1000, 3000)
VOCABS = [['quartz', 'Mica', 'basalt', 'Shale', 'gneiss', 'Slate', 'opal'], ['otter', 'Lynx', 'badger', 'Stoat', 'vole', 'Mink'],
          ['tenor', 'Alto', 'bass', 'Treble', 'clef', 'Rest', 'chord'], ['sloop', 'Ketch', 'yawl', 'Dory', 'skiff', 'Punt']]


def strip(ts): return [{k: v for k, v in t.items() if k != 'reference'} for t in ts]


def forbidden():
    """Inputs the test side uses: experience domains must never contain them."""
    out = set()
    for cases in suites().values():
        for v in cases.values(): out |= {digest(x) for x in v['train'] + v['probe']}
    for t in panels() + deep_panels() + confirm_tasks(): out |= {digest(e['input']) for e in t['cases']}
    return out


def make_domain(i, seed):
    """Episode i: one root from family i % 3 with a distribution drawn by (seed, i)."""
    fam = ('series', 'text', 'tables')[i % 3]; r = random.Random(f'{seed}-{i}'); bad = forbidden(); xs = []
    while len(xs) < 24:
        if fam == 'series':
            n = r.randint(3, 9); lo = r.choice([100, 200, 300, 400]); regime = r.choice(['walk', 'repeat', 'spiky'])
            if regime == 'walk': x = [lo]; [x.append(x[-1] + r.randint(-3, 3)) for _ in range(n - 1)]
            elif regime == 'repeat': base = [r.randint(lo, lo + 9) for _ in range(r.randint(1, 3))]; x = (base * n)[:n]
            else: x = [r.choice([lo, lo + 50]) for _ in range(n)]
        elif fam == 'text':
            v = VOCABS[(i // 3 + seed) % len(VOCABS)]; x = ' '.join(r.choice(v) if r.random() < .7 else r.choice(v).upper() for _ in range(r.randint(2, 7)))
        else:
            keys = r.sample(['k', 'm', 'n', 'q', 'u'], 2)
            x = [{keys[0]: 700 + r.randint(0, 6), keys[1]: r.randint(0, 2)} for _ in range(r.randint(1, 4))]
            if r.random() < .4: x.append({'t': 'w' * r.randint(1, 3)})
        if digest(x) not in bad and dump(x) not in {dump(y) for y in xs}: xs.append(x)
    return f'{fam}-{(i // 3 + seed) % 4}', {fam: {'train': xs[:12], 'probe': xs[12:]}}


def build(job):
    name, lineage, episodes, trials = job; pol = POLICIES[name]; st = M.new_store(); snaps = {0: copy.deepcopy(st)}; reps = []
    t0 = time.perf_counter()
    for i in range(episodes):
        domain, cases = make_domain(i, lineage)
        _, rep = M.episode(st, cases, 10_000 * lineage + i, trials, domain, pol)
        reps.append({k: rep[k] for k in ('gen', 'domain', 'imported', 'memory', 'control', 'verdict', 'budget', 'cost', 'store', 'events', 'coalitions')})
        if i + 1 in (3, episodes): snaps[i + 1] = copy.deepcopy(st)
    return {'policy': name, 'lineage': lineage, 'episodes': reps, 'seconds': time.perf_counter() - t0,
            'cost': {k: sum(r['cost'][k] for r in reps) for k in ('work', 'main_work', 'control_work', 'cf_work', 'seconds')},
            'snapshots': snaps}


def test_job(job):
    arm, store, pol, seed, trials, suite = job
    cases = suites()[suite]; s = new_state(seed, cases); s['mode'] = 'portfolio'; store = copy.deepcopy(store)
    kinds = {w['kind'] for w in s['worlds'].values()}; imported = []
    if store is not None:
        sham = None
        if arm.startswith('sham'): sham = seed + 777
        chosen = M.select(store, kinds, 'test', random.Random(seed), pol)
        imported = M.warm_start(s, store, chosen, pol, sham)
    confirm = strip(confirm_tasks()); deep = strip(deep_panels()); named = panels(); rows = []; t0 = time.perf_counter()
    for n in range(1, trials + 1):
        step(s, mode='portfolio')
        if n in CHECKPOINTS or n == trials:
            m = M.measure(s); row = {'arm': arm, 'seed': seed, 'suite': suite, 'trials': n, 'imported': len(imported),
                                     'seconds': time.perf_counter() - t0, 'work': m['work'], 'distinctions': m['distinctions']}
            if suite == 'original-synthetic':
                row.update(deep=len(task_witnesses(s, deep)) + len(task_witnesses(s, confirm)), named=len(task_witnesses(s, named)))
            rows.append(row)
    return rows


def boot(values):
    rng = random.Random(0); b = sorted(mean(rng.choices(values, k=len(values))) for _ in range(4000))
    return {'mean': mean(values), 'ci95': [b[99], b[3899]], 'n': len(values), 'positive': sum(v > 0 for v in values), 'negative': sum(v < 0 for v in values)}


def main(argv):
    cmd, out = argv[0], Path(argv[1]); opt = lambda k, d: int(argv[argv.index(k) + 1]) if k in argv else d
    if cmd != 'run': raise SystemExit(__doc__)
    workers, E, T, TT, K, L = opt('--workers', 18), opt('--episodes', 12), opt('--trials', 1500), opt('--test-trials', 3000), opt('--seeds', 12), opt('--lineages', 3)
    out.mkdir(parents=True, exist_ok=False); t0 = time.perf_counter()
    (out / 'protocol.json').write_text(json.dumps({'status': 'development pilot', 'episodes': E, 'trials': T, 'test_trials': TT, 'test_seeds': K,
                                                    'lineages': L, 'policies': {k: v for k, v in POLICIES.items()}}, indent=1), encoding='utf-8')
    with Pool(workers) as pool:
        built = pool.map(build, [(name, lin, E, T) for name in POLICIES for lin in range(L)])
        print(f'experience built {time.perf_counter() - t0:.0f}s', flush=True)
        snap = {(b['policy'], b['lineage'], k): v for b in built for k, v in b['snapshots'].items()}
        all_pol = M.policy(M.RAW, budget=48)
        arms = {'none': lambda l: (None, None),
                'full@3': lambda l: (snap[('full', l, 3)], M.POLICY), f'full@{E}': lambda l: (snap[('full', l, E)], M.POLICY),
                f'random@{E}': lambda l: (snap[('full', l, E)], M.policy(selector='random')),
                f'sham@{E}': lambda l: (snap[('full', l, E)], M.POLICY), f'all@{E}': lambda l: (snap[('full', l, E)], all_pol),
                f'unsafe@{E}': lambda l: (snap[('unsafe', l, E)], M.UNSAFE), f'raw@{E}': lambda l: (snap[('raw', l, E)], M.RAW)}
        jobs = [(arm, *f(seed % L), 9000 + seed, TT, suite) for suite in ('original-synthetic', 'shifted-synthetic')
                for arm, f in arms.items() for seed in range(K)]
        rows = [r for rs in pool.map(test_job, jobs) for r in rs]
    for b in built: b.pop('snapshots')
    (out / 'experience.json').write_text(json.dumps(built, indent=1), encoding='utf-8')
    (out / 'rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    res = {'seconds': time.perf_counter() - t0, 'experience_cost': {}, 'means': {}, 'paired_vs_none': {}}
    for name in POLICIES:
        bs = [b for b in built if b['policy'] == name]
        res['experience_cost'][name] = {k: mean(b['cost'][k] for b in bs) for k in bs[0]['cost']}
        res['experience_cost'][name]['final_store'] = [b['episodes'][-1]['store'] for b in bs]
        res['experience_cost'][name]['verdicts'] = [[r['verdict'] for r in b['episodes']] for b in bs]
    for suite in ('original-synthetic', 'shifted-synthetic'):
        metrics = ('deep', 'named', 'distinctions', 'work', 'seconds') if suite == 'original-synthetic' else ('distinctions', 'work', 'seconds')
        for c in sorted({r['trials'] for r in rows}):
            for arm in arms:
                rs = [r for r in rows if r['arm'] == arm and r['trials'] == c and r['suite'] == suite]
                if rs: res['means'][f'{suite}/{arm}@{c}'] = {k: mean(r[k] for r in rs) for k in metrics + ('imported',)}
                if arm == 'none': continue
                for k in metrics[:3] if suite == 'original-synthetic' else metrics[:1]:
                    vals = []
                    for seed in range(K):
                        a = [r[k] for r in rows if r['arm'] == arm and r['seed'] == 9000 + seed and r['trials'] == c and r['suite'] == suite]
                        b = [r[k] for r in rows if r['arm'] == 'none' and r['seed'] == 9000 + seed and r['trials'] == c and r['suite'] == suite]
                        if a and b: vals.append(a[0] - b[0])
                    if vals: res['paired_vs_none'][f'{suite}/{arm}-minus-none/{k}@{c}'] = boot(vals)
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'experience_cost'}, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'final_store'} for k, v in res['experience_cost'].items()}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
