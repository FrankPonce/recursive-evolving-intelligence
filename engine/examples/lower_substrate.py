"""Lower substrate: does the engine INVENT halving, argmax, rotation from index/compare primitives alone?

The confirmed substrate result (PowerCons) GAVE the engine argmax/argmin/halves/rotate. Here they are withheld; the
engine gets only generic indexing and comparison. The DSL has no constants, so e.g. halving needs the engine to build
"2" from structure (length(pair(x, x))) and divide: an invention several operators deep.

Arms (PowerCons, same split as the confirmation; season outcome never steers search or ranking):
  sublevel  = base series ops + d_take, d_drop, d_at, d_index_of, d_quotient, d_less (no positional concepts)
  base      = base series ops only;   lowlevel = base + the given positional primitives (reference)
  modes: portfolio (EX NIHILO) vs random6 (blind search, same budget). Seeds 0-4, 6,000 trials each.
Invention check: a target concept is "invented" in a run if any end-to-end program the run produced returns exactly the
target's output on all 64 training series (behavioural equivalence). Targets: argmax, argmin, first_half, second_half, rotate.
Preregistered rules (frozen in protocol.json with hashes; refuses to run if anything changed):
  S1 (primary, invention): sublevel/portfolio invents >= 1 target in >= 3 of 5 seeds AND invents more (seed-summed)
     targets than sublevel/random6.
  S2 (usefulness): sublevel/portfolio top-5 outcome alignment > base/portfolio in >= 4 of 5 seeds and mean difference > 0.
Usage: python examples/lower_substrate.py freeze OUTDIR | run OUTDIR
"""
import hashlib
import inspect
import json
import sys
from multiprocessing import Pool
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.realdata import SERIES_BASELINES, SERIES_OPERATORS, evaluate  # noqa: E402
from exnihilo.domains import installed, explore, programs  # noqa: E402
from exnihilo.cosmos import execute, dump  # noqa: E402
import substrate_experiment as sx  # noqa: E402
import confirm_substrate as cs  # noqa: E402

SEEDS = (0, 1, 2, 3, 4)
TRIALS = 6000
ARMS = (('sublevel', 'portfolio'), ('sublevel', 'random6'), ('base', 'portfolio'), ('lowlevel', 'portfolio'))


def _int(n):
    return int(n) if isinstance(n, (int, float)) and not isinstance(n, bool) and abs(n) < 10 ** 6 else 0


SUBLEVEL = {
    'd_take': (('list', 'number'), 'list', lambda x, n: x[:max(0, _int(n))]),
    'd_drop': (('list', 'number'), 'list', lambda x, n: x[max(0, _int(n)):]),
    'd_at': (('list', 'number'), '*', lambda x, n: x[_int(n) % len(x)] if x else 0),
    'd_index_of': (('list', '*'), 'number', lambda x, v: next((i for i, y in enumerate(x) if dump(y) == dump(v)), -1)),
    'd_quotient': (('number', 'number'), 'number', lambda a, b: _int(a) // _int(b) if _int(b) else 0),
    'd_less': (('number', 'number'), 'number', lambda a, b: int(a < b) if all(isinstance(v, (int, float)) for v in (a, b)) else 0),
}
TARGETS = {
    'argmax': lambda x: max(range(len(x)), key=lambda i: (x[i], -i)),
    'argmin': lambda x: min(range(len(x)), key=lambda i: (x[i], i)),
    'first_half': lambda x: x[:len(x) // 2],
    'second_half': lambda x: x[len(x) // 2:],
    'rotate': lambda x: x[1:] + x[:1],
}


def operators(ops):
    return {**SERIES_OPERATORS, **(SUBLEVEL if ops == 'sublevel' else sx.POSITIONAL if ops == 'lowlevel' else {})}


def protocol():
    src = inspect.getsource(sys.modules[__name__]) if __name__ != '__main__' else Path(__file__).read_text(encoding='utf-8')
    return {'schema': 'exnihilo-lower-substrate-v1', 'data_sha256': hashlib.sha256(cs.DATA.read_bytes()).hexdigest(),
            'script_sha256': hashlib.sha256(src.encode()).hexdigest(), 'seeds': list(SEEDS), 'trials': TRIALS, 'arms': ARMS,
            'engine_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / 'exnihilo').glob('*.py'))}}


def invented(s, train):
    want = {name: [dump(f(x)) for x in train] for name, f in TARGETS.items()}
    found = {}
    for _, e in programs(s):
        try: out = [dump(execute(e, x, {})) for x in train]
        except Exception: continue
        for name, w in want.items():
            if name not in found and out == w: found[name] = e
    return found


def run(arg):
    ops, mode, seed = arg; train, probe, a, b, ys = cs.split()
    base = [(nm, p) for nm, p in SERIES_BASELINES if nm in ('total', 'peak')]
    with installed(operators(ops)):
        s = explore(train[:64], probe[:64], TRIALS, seed, mode)
        res = evaluate(s, base, train, a, b, outcomes=ys, top=500)
        found = invented(s, train[:64])
    dims = res['dimensions']; top5 = dims[:5]
    return {'ops': ops, 'mode': mode, 'seed': seed, 'candidates': len(dims),
            'top5_alignment': mean((d.get('outcome_alignment') or 0) for d in top5) if top5 else 0,
            'invented': {k: v for k, v in found.items()}, 'n_invented': len(found),
            'top5': [{'description': d['description'], 'alignment': d.get('outcome_alignment')} for d in top5],
            'abstractions': [v['program'] for v in s['lib'].values() if 'abstraction' in v][:20]}


def main(argv):
    cmd, out = argv[0], Path(argv[1])
    if cmd == 'freeze':
        out.mkdir(parents=True, exist_ok=False); (out / 'protocol.json').write_text(json.dumps(protocol(), indent=1), encoding='utf-8'); print('frozen'); return
    frozen = json.loads((out / 'protocol.json').read_text(encoding='utf-8')); now = protocol()
    for k in ('data_sha256', 'script_sha256', 'engine_sha256', 'seeds', 'trials'):
        if json.dumps(frozen[k], sort_keys=True) != json.dumps(now[k], sort_keys=True): raise SystemExit(f'REFUSING: {k} changed since freeze')
    if (out / 'results.json').exists(): raise SystemExit('REFUSING: already ran')
    with Pool(18) as pool: rows = pool.map(run, [(o, m, s) for o, m in ARMS for s in SEEDS])
    get = lambda o, m, s, k: next(r[k] for r in rows if (r['ops'], r['mode'], r['seed']) == (o, m, s))
    inv_p = [get('sublevel', 'portfolio', s, 'n_invented') for s in SEEDS]
    inv_r = [get('sublevel', 'random6', s, 'n_invented') for s in SEEDS]
    s1 = sum(n >= 1 for n in inv_p) >= 3 and sum(inv_p) > sum(inv_r)
    s2d = [get('sublevel', 'portfolio', s, 'top5_alignment') - get('base', 'portfolio', s, 'top5_alignment') for s in SEEDS]
    s2 = sum(d > 0 for d in s2d) >= 4 and mean(s2d) > 0
    res = {'S1_invention': 'CONFIRMED' if s1 else 'NOT CONFIRMED', 'invented_portfolio': inv_p, 'invented_random6': inv_r,
           'S2_usefulness': 'CONFIRMED' if s2 else 'NOT CONFIRMED', 'S2_per_seed': s2d,
           'summary': {f'{o}/{m}': {'top5_alignment': mean(get(o, m, s, 'top5_alignment') for s in SEEDS),
                                    'mean_invented': mean(get(o, m, s, 'n_invented') for s in SEEDS),
                                    'concepts': sorted({c for s in SEEDS for c in get(o, m, s, 'invented')})} for o, m in ARMS},
           'runs': rows}
    (out / 'results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'runs'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
