"""H18-lite DEVELOPMENT pilot: do multi-parameter (two-hole) abstractions help on tasks where substructures interact?

Arms (portfolio unless noted; the strict redundancy adversary is ON in every arm so they share the same rules):
  unary            incumbent: one-hole sleep abstractions only
  bin-affordance   + two-hole abstractions chosen by new distinctions opened (our selection principle)
  bin-compression  + two-hole abstractions chosen by compression utility (conventional, Stitch-like)
  bin-random       + random well-typed two-hole templates (controls for added expressivity)
  hand             unary + hand-supplied generic binary primitives (diagnostic upper reference for representation)
  random6          blind search (strong control)
Panels: examples/interaction_panel.py (DEV, 10 tasks) and the earlier dev deep panels (regression). 20 seeds, 3,000 trials.
Recorded: first-solving trial per task, cumulative seconds/work every 100 trials (equal-time/work analysis), library
composition and how often trials apply a two-hole abstraction.

  python examples/multihole_pilot.py run OUTDIR [--seeds 20] [--trials 3000] [--workers 18]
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
from exnihilo.cosmos import new_state, initial_cases, step, task_witnesses, refs, join, nums  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.evaluation import deep_panels  # noqa: E402
from confirm_panel import tasks as confirm_tasks  # noqa: E402
from interaction_panel import tasks as interaction_tasks  # noqa: E402

ARMS = {'unary': {}, 'bin-affordance': {'max_holes': 2, 'binary_select': 'affordance'},
        'bin-compression': {'max_holes': 2, 'binary_select': 'compression'},
        'bin-random': {'max_holes': 2, 'binary_select': 'random'}, 'hand': {}, 'random6': {}}


def _size(x): return len(x) if isinstance(x, (list, dict, str)) else 1


HAND = {  # generic relational primitives a designer might add (not task-specific programs)
    'd_size_gap': (('*', '*'), 'number', lambda a, b: _size(a) - _size(b)),
    'd_sum_gap': (('list', 'list'), 'number', lambda a, b: sum(nums(a)) - sum(nums(b))),
    'd_shared': (('list', 'list'), 'number', lambda a, b: len(join(a, b))),
}


def strip(ts): return [{k: v for k, v in t.items() if k != 'reference'} for t in ts]


def job(a):
    arm, seed, trials = a; mode = 'random6' if arm == 'random6' else 'portfolio'
    with installed(HAND if arm == 'hand' else {}):
        s = new_state(seed, initial_cases()); s['mode'] = mode; s['strict_redundant'] = True; s.update(ARMS[arm])
        inter = strip(interaction_tasks()); deep = strip(deep_panels()) + strip(confirm_tasks()); clock = []; work = 0; t0 = time.perf_counter()
        for n in range(1, trials + 1):
            work += step(s, mode=mode)['work']['units']
            if n % 100 == 0: clock.append([n, time.perf_counter() - t0, work])
        bins = {k for k, v in s['lib'].items() if v.get('input_kinds')}
        return {'arm': arm, 'seed': seed, 'clock': clock,
                'inter_first': {k: v['trial'] for k, v in task_witnesses(s, inter).items()},
                'deep_first': {k: v['trial'] for k, v in task_witnesses(s, deep).items()},
                'library': len(s['lib']), 'binary': len(bins),
                'binary_use': sum(1 for t in s['trials'] if t.get('ok') and refs(t['program']) & bins) / max(1, len(s['trials'])),
                'binary_programs': [s['lib'][k]['program'] for k in sorted(bins)][:12],
                'witness_uses_binary': sorted(k for k, v in task_witnesses(s, inter).items() if refs(v['program']) & bins)}


def solved_by(row, key, budget, axis):
    if axis == 'trials': limit = budget
    else:
        col = 1 if axis == 'seconds' else 2
        limit = max([r[0] for r in row['clock'] if r[col] <= budget], default=0)
    return sum(t <= limit for t in row[key].values())


def boot(v):
    rng = random.Random(0); b = sorted(mean(rng.choices(v, k=len(v))) for _ in range(4000))
    return {'mean': round(mean(v), 3), 'ci95': [round(b[99], 3), round(b[3899], 3)], 'pos': sum(x > 0 for x in v), 'neg': sum(x < 0 for x in v)}


def main(argv):
    cmd, out = argv[0], Path(argv[1]); opt = lambda k, d: int(argv[argv.index(k) + 1]) if k in argv else d
    K, T, W = opt('--seeds', 20), opt('--trials', 3000), opt('--workers', 18)
    out.mkdir(parents=True, exist_ok=False); seeds = [9900 + i for i in range(K)]
    (out / 'protocol.json').write_text(json.dumps({'status': 'development pilot (explore/multihole)', 'arms': ARMS, 'seeds': seeds,
                                                    'trials': T, 'hand_primitives': sorted(HAND)}, indent=1), encoding='utf-8')
    t0 = time.perf_counter()
    with Pool(W) as pool: rows = pool.map(job, [(a, sd, T) for sd in seeds for a in ARMS])
    (out / 'rows.json').write_text(json.dumps(rows), encoding='utf-8')
    get = lambda a, sd: next(r for r in rows if r['arm'] == a and r['seed'] == sd)
    res = {'means': {}, 'vs_unary': {}, 'seconds': time.perf_counter() - t0}
    for a in ARMS:
        rs = [r for r in rows if r['arm'] == a]
        res['means'][a] = {'inter@1000': mean(solved_by(r, 'inter_first', 1000, 'trials') for r in rs),
                           f'inter@{T}': mean(len(r['inter_first']) for r in rs), f'deep@{T}': mean(len(r['deep_first']) for r in rs),
                           'library': mean(r['library'] for r in rs), 'binary': mean(r['binary'] for r in rs),
                           'binary_use': mean(r['binary_use'] for r in rs), 'seconds': mean(r['clock'][-1][1] for r in rs),
                           'work': mean(r['clock'][-1][2] for r in rs),
                           'solved_with_binary': mean(len(r['witness_uses_binary']) for r in rs)}
        if a == 'unary': continue
        for key in ('inter_first', 'deep_first'):
            for axis in ('trials', 'seconds', 'work'):
                vals = []
                for sd in seeds:
                    u = get('unary', sd); budget = T if axis == 'trials' else u['clock'][-1][1] if axis == 'seconds' else u['clock'][-1][2]
                    vals.append(solved_by(get(a, sd), key, budget, axis) - solved_by(u, key, budget, axis))
                res['vs_unary'][f'{a}/{key[:-6]}/equal_{axis}'] = boot(vals)
    per_task = {}
    for a in ARMS:
        for r in rows:
            if r['arm'] == a:
                for k in r['inter_first']: per_task.setdefault(a, {}).setdefault(k, 0); per_task[a][k] += 1
    res['per_task_solved_runs'] = per_task
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
