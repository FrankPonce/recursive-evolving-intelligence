"""Preregistered confirmation of the substrate result on a fresh dataset (PowerCons).

Frozen before running (protocol.json records hashes; jobs refuse if anything changes):
- Data: PowerCons (UCR/UEA), 360 household days x 144 ten-minute readings, kW x 10.
  Season (warm/cold) is the outcome: never used by search or ranking.
- Incumbent metrics: total energy and peak (what a utility bills on), binned on training.
- Primitives: exactly `POSITIONAL` from examples/substrate_experiment.py (source hash frozen).
- Split seed 0; search seeds 0-4; 3000 trials; arms {base, lowlevel} x {portfolio, random6}.
- PRIMARY: top-5 outcome alignment of the engine's own ranking, lowlevel/portfolio minus
  base/portfolio. CONFIRMED iff positive in >= 4 of 5 seeds AND mean difference > 0.
Usage: python examples/confirm_substrate.py freeze OUTDIR | run OUTDIR
"""
import hashlib
import inspect
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.realdata import load_series, SERIES_BASELINES, SERIES_OPERATORS, evaluate
from exnihilo.domains import installed, explore
import substrate_experiment as sx

DATA = ROOT / 'data/external/powercons/powercons_days.csv'
SEEDS = (0, 1, 2, 3, 4)
ARMS = (('base', 'portfolio'), ('base', 'random6'), ('lowlevel', 'portfolio'), ('lowlevel', 'random6'))


def protocol():
    return {'schema': 'exnihilo-confirm-substrate-v1', 'data_sha256': hashlib.sha256(DATA.read_bytes()).hexdigest(),
            'primitives_source_sha256': hashlib.sha256(inspect.getsource(sx).encode()).hexdigest(),
            'primitives': sorted(sx.POSITIONAL), 'baselines': ['total', 'peak'], 'split_seed': 0, 'search_seeds': list(SEEDS),
            'trials': 3000, 'arms': ARMS,
            'engine_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / 'exnihilo').glob('*.py'))},
            'decision_rule': 'CONFIRMED iff lowlevel/portfolio top-5 alignment > base/portfolio in >=4 of 5 seeds and mean difference > 0'}


def split():
    xs, _, _, ys = load_series(DATA, 'day', 'kw_x10', 'slot', max_len=144, max_entities=400, outcome='season')
    order = list(range(len(xs))); random.Random(0).shuffle(order)
    xs = [xs[i] for i in order]; ys = [ys[i] for i in order]; n = len(xs)
    held, hy = xs[int(n * .5):], ys[int(n * .5):]
    return xs[:int(n * .4)], xs[int(n * .4):int(n * .5)], held[::2], held[1::2], (hy[::2], hy[1::2])


def run(arg):
    ops, mode, seed = arg; train, probe, a, b, ys = split()
    operators = {**SERIES_OPERATORS, **(sx.POSITIONAL if ops == 'lowlevel' else {})}
    base = [(nm, p) for nm, p in SERIES_BASELINES if nm in ('total', 'peak')]
    with installed(operators):
        s = explore(train[:64], probe[:64], 3000, seed, mode)
        res = evaluate(s, base, train, a, b, outcomes=ys, top=500)
    dims = res['dimensions']; top5 = dims[:5]
    pos = lambda d: any(op in json.dumps(d['program']) for op in sx.POSITIONAL)
    al = [d['outcome_alignment'] for d in dims if d.get('outcome_alignment') is not None]
    return {'ops': ops, 'mode': mode, 'seed': seed, 'candidates': len(dims), 'lumped_pairs': res['lumped_pairs'],
            'top5_alignment': mean((d.get('outcome_alignment') or 0) for d in top5) if top5 else 0,
            'top5_positional_share': mean(pos(d) for d in top5) if top5 else 0,
            'best_alignment_diagnostic': max(al) if al else 0,
            'top5': [{'description': d['description'], 'alignment': d.get('outcome_alignment'), 'split': d['replicated_split_rate']} for d in top5]}


def main(argv):
    cmd, out = argv[0], Path(argv[1])
    if cmd == 'freeze':
        out.mkdir(parents=True, exist_ok=False); (out / 'protocol.json').write_text(json.dumps(protocol(), indent=1), encoding='utf-8'); print('frozen'); return
    frozen = json.loads((out / 'protocol.json').read_text(encoding='utf-8')); now = protocol()
    for k in ('data_sha256', 'primitives_source_sha256', 'engine_sha256', 'search_seeds'):
        if json.dumps(frozen[k], sort_keys=True) != json.dumps(now[k], sort_keys=True): raise SystemExit(f'REFUSING: {k} changed since freeze')
    with Pool(18) as pool: rows = pool.map(run, [(o, m, s) for o, m in ARMS for s in SEEDS])
    get = lambda o, m, s: next(r['top5_alignment'] for r in rows if (r['ops'], r['mode'], r['seed']) == (o, m, s))
    primary = [get('lowlevel', 'portfolio', s) - get('base', 'portfolio', s) for s in SEEDS]
    secondary = [get('lowlevel', 'portfolio', s) - get('lowlevel', 'random6', s) for s in SEEDS]
    verdict = 'CONFIRMED' if sum(d > 0 for d in primary) >= 4 and mean(primary) > 0 else 'NOT CONFIRMED'
    summary = {f'{o}/{m}': {k: mean(r[k] for r in rows if r['ops'] == o and r['mode'] == m)
                            for k in ('candidates', 'top5_alignment', 'top5_positional_share', 'best_alignment_diagnostic')} for o, m in ARMS}
    res = {'verdict': verdict, 'primary_per_seed': primary, 'secondary_portfolio_minus_random6': secondary, 'summary': summary, 'runs': rows}
    (out / 'results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'runs'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
