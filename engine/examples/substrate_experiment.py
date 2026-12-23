"""Can the engine invent positional concepts from lower-level primitives?

Preregistered (development evidence; ItalyPowerDemand was examined before):
- Split: seed 7 (new held-out halves), engine search seeds 0, 1, 2.
- Arms: {base, lowlevel} operator sets x {portfolio, random6}.
  base     = max, min, mean over a series (previous run).
  lowlevel = base + generic positional primitives: argmax, argmin, first_half,
             second_half, rotate. No hour-specific or season-specific operator.
- Incumbent metrics: peak and trough, binned on training only; resolution adversary on.
- PRIMARY: mean outcome alignment of the engine's own top-5 ranked dimensions
  (ranking never sees the outcome), lowlevel-portfolio minus base-portfolio.
- Secondary: same vs lowlevel-random6; best alignment among robust candidates
  (diagnostic only); share of top-5 that use positional primitives.
Usage: python examples/substrate_experiment.py OUTDIR
"""
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from exnihilo.realdata import load_series, SERIES_BASELINES, SERIES_OPERATORS, evaluate
from exnihilo.domains import installed, explore

DATA = ROOT / 'data/external/italy_power/italy_power_days.csv'
POSITIONAL = {
    'd_argmax': (('list',), 'number', lambda x: max(range(len(x)), key=lambda i: (x[i], -i)) if x and all(type(v) in (int, float) for v in x) else 0),
    'd_argmin': (('list',), 'number', lambda x: min(range(len(x)), key=lambda i: (x[i], i)) if x and all(type(v) in (int, float) for v in x) else 0),
    'd_first_half': (('list',), 'list', lambda x: x[:len(x) // 2]),
    'd_second_half': (('list',), 'list', lambda x: x[len(x) // 2:]),
    'd_rotate': (('list',), 'list', lambda x: x[1:] + x[:1]),
}
ARMS = {('base', 'portfolio'), ('base', 'random6'), ('lowlevel', 'portfolio'), ('lowlevel', 'random6')}


def split(seed=7):
    xs, _, _, ys = load_series(DATA, 'day', 'demand_z10', 'hour', max_entities=1100, outcome='season_class')
    order = list(range(len(xs))); random.Random(seed).shuffle(order)
    xs = [xs[i] for i in order]; ys = [ys[i] for i in order]; n = len(xs)
    train, probe, held, hy = xs[:int(n * .4)], xs[int(n * .4):int(n * .5)], xs[int(n * .5):], ys[int(n * .5):]
    return train, probe, held[::2], held[1::2], (hy[::2], hy[1::2])


def run(arg):
    ops, mode, seed = arg
    train, probe, a, b, ys = split()
    operators = {**SERIES_OPERATORS, **(POSITIONAL if ops == 'lowlevel' else {})}
    base = [p for nm, p in SERIES_BASELINES if nm in ('peak', 'trough')]
    with installed(operators):
        s = explore(train[:64], probe[:64], 3000, seed, mode)
        res = evaluate(s, [('peak', base[0]), ('trough', base[1])], train, a, b, outcomes=ys, top=500)
    dims = res['dimensions']
    positional = lambda d: any(op in json.dumps(d['program']) for op in POSITIONAL)
    top5 = dims[:5]
    al = [d.get('outcome_alignment') for d in dims if d.get('outcome_alignment') is not None]
    return {'ops': ops, 'mode': mode, 'seed': seed, 'candidates': len(dims),
            'top5_alignment': mean(d.get('outcome_alignment') or 0 for d in top5) if top5 else 0,
            'top5_positional_share': mean(positional(d) for d in top5) if top5 else 0,
            'best_alignment_diagnostic': max(al) if al else 0,
            'top5': [{'program': d['program'], 'description': d['description'], 'alignment': d.get('outcome_alignment'),
                      'split': d['replicated_split_rate'], 'stability': d.get('stability')} for d in top5],
            'best5_by_alignment_diagnostic': [{'description': d['description'], 'alignment': d.get('outcome_alignment'), 'split': d['replicated_split_rate']}
                                              for d in sorted(dims, key=lambda d: -(d.get('outcome_alignment') or -9))[:5]],
            'abstractions': [v['program'] for v in s['lib'].values() if 'abstraction' in v]}


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    jobs = [(o, m, s) for o, m in sorted(ARMS) for s in (0, 1, 2)]
    with Pool(12) as pool: rows = pool.map(run, jobs)
    summary = {}
    for o, m in sorted(ARMS):
        rs = [r for r in rows if r['ops'] == o and r['mode'] == m]
        summary[f'{o}/{m}'] = {k: mean(r[k] for r in rs) for k in ('candidates', 'top5_alignment', 'top5_positional_share', 'best_alignment_diagnostic')}
    paired = lambda a, b: [next(r['top5_alignment'] for r in rows if (r['ops'], r['mode'], r['seed']) == (*a, s)) -
                           next(r['top5_alignment'] for r in rows if (r['ops'], r['mode'], r['seed']) == (*b, s)) for s in (0, 1, 2)]
    res = {'summary': summary,
           'primary_lowlevel_minus_base_portfolio': paired(('lowlevel', 'portfolio'), ('base', 'portfolio')),
           'secondary_portfolio_minus_random6_lowlevel': paired(('lowlevel', 'portfolio'), ('lowlevel', 'random6')),
           'runs': rows}
    (out / 'results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'runs'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
