"""Lower substrate v2: the two causes of the v1 failure fixed, same question, fresh seeds.

v1 (results/lower-substrate-2026-11-30, NOT confirmed) diagnosed two causes:
  1. the self-pairing adversary forbade length(pair(x, x)), the only way to build a constant, so halving was impossible;
  2. a two-input operator always received the current program in its FIRST slot, so index_of(x, max(x)) was structurally
     unreachable for blind search and lucky for EX NIHILO.
v2 enables cosmos.SELF_RELATE (state key 'self_relate') for ALL arms: the current program may fill any slot, and a
self-pair directly under `length` is allowed (constant). Same primitives (lower_substrate.SUBLEVEL), PowerCons split.
Invention definition (both arms): a target concept is INVENTED if it is (a) a whole program the run evaluated, or (b) a
named reusable abstraction in the run's library (sleep compression). Diagnostic only: (c) it appears as a component inside
some evaluated program (both arms).
Preregistered (protocol.json; seeds 5-9, 6,000 trials):
  V1 (primary): sublevel/portfolio invents >= 1 target in >= 3 of 5 seeds AND more (seed-summed) than sublevel/random6.
  V2: sublevel/portfolio top-5 outcome alignment > base/portfolio in >= 4 of 5 seeds and mean > 0.
Usage: python examples/lower_substrate_v2.py freeze OUTDIR | run OUTDIR
"""
import hashlib
import json
import sys
from multiprocessing import Pool
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.realdata import SERIES_BASELINES, evaluate  # noqa: E402
from exnihilo.domains import installed, explore, programs  # noqa: E402
from exnihilo.cosmos import execute, dump, SELF_RELATE  # noqa: E402
import lower_substrate as L  # noqa: E402

SEEDS = (5, 6, 7, 8, 9)
TRIALS = 6000
ARMS = (('sublevel', 'portfolio'), ('sublevel', 'random6'), ('base', 'portfolio'), ('lowlevel', 'portfolio'))


def protocol():
    files = [Path(__file__), ROOT / 'examples/lower_substrate.py']
    return {'schema': 'exnihilo-lower-substrate-v2', 'data_sha256': hashlib.sha256(L.cs.DATA.read_bytes()).hexdigest(),
            'scripts_sha256': {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}, 'seeds': list(SEEDS),
            'trials': TRIALS, 'arms': ARMS, 'self_relate': True,
            'engine_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / 'exnihilo').glob('*.py'))}}


def subtrees(p):
    yield p
    for c in p[1:]:
        if isinstance(c, list): yield from subtrees(c)


def inventions(s, train):
    want = {name: [dump(f(x)) for x in train] for name, f in L.TARGETS.items()}
    whole, abstraction, component = {}, {}, {}

    def match(e, into):
        try: out = [dump(execute(e, x, s['lib'])) for x in train]
        except Exception: return
        for name, w in want.items():
            if name not in into and out == w: into[name] = e
    token = SELF_RELATE.set(True)
    try:
        for _, e in programs(s): match(e, whole)
        for v in s['lib'].values():
            if 'abstraction' in v: match(v['program'], abstraction)
        seen = set()
        for t in s['trials']:
            if not t.get('ok') or t['world'] not in s['worlds'] or s['worlds'][t['world']]['depth'] != 0: continue
            for q in subtrees(t['program']):
                k = dump(q)
                if k not in seen and 'input' in k and len(k) < 400: seen.add(k); match(q, component)
    finally: SELF_RELATE.reset(token)
    return whole, abstraction, component


def run(arg):
    ops, mode, seed = arg; train, probe, a, b, ys = L.cs.split()
    base = [(nm, p) for nm, p in SERIES_BASELINES if nm in ('total', 'peak')]
    with installed(L.operators(ops)):
        s = explore(train[:64], probe[:64], TRIALS, seed, mode, self_relate=True)
        res = evaluate(s, base, train, a, b, outcomes=ys, top=500)
        whole, abstraction, component = inventions(s, train[:64])
    invented = sorted(set(whole) | set(abstraction)); top5 = res['dimensions'][:5]
    return {'ops': ops, 'mode': mode, 'seed': seed, 'n_invented': len(invented), 'invented': invented,
            'whole': {k: v for k, v in whole.items()}, 'abstraction': {k: v for k, v in abstraction.items()},
            'component_only': sorted(set(component) - set(invented)),
            'top5_alignment': mean((d.get('outcome_alignment') or 0) for d in top5) if top5 else 0,
            'top5': [{'description': d['description'], 'alignment': d.get('outcome_alignment')} for d in top5]}


def main(argv):
    cmd, out = argv[0], Path(argv[1])
    if cmd == 'freeze':
        out.mkdir(parents=True, exist_ok=False); (out / 'protocol.json').write_text(json.dumps(protocol(), indent=1), encoding='utf-8'); print('frozen'); return
    frozen = json.loads((out / 'protocol.json').read_text(encoding='utf-8')); now = protocol()
    for k in ('data_sha256', 'scripts_sha256', 'engine_sha256', 'seeds', 'trials'):
        if json.dumps(frozen[k], sort_keys=True) != json.dumps(now[k], sort_keys=True): raise SystemExit(f'REFUSING: {k} changed since freeze')
    if (out / 'results.json').exists(): raise SystemExit('REFUSING: already ran')
    with Pool(18) as pool: rows = pool.map(run, [(o, m, s) for o, m in ARMS for s in SEEDS])
    get = lambda o, m, s, k: next(r[k] for r in rows if (r['ops'], r['mode'], r['seed']) == (o, m, s))
    inv_p = [get('sublevel', 'portfolio', s, 'n_invented') for s in SEEDS]; inv_r = [get('sublevel', 'random6', s, 'n_invented') for s in SEEDS]
    v1 = sum(n >= 1 for n in inv_p) >= 3 and sum(inv_p) > sum(inv_r)
    d = [get('sublevel', 'portfolio', s, 'top5_alignment') - get('base', 'portfolio', s, 'top5_alignment') for s in SEEDS]
    v2 = sum(x > 0 for x in d) >= 4 and mean(d) > 0
    res = {'V1_invention': 'CONFIRMED' if v1 else 'NOT CONFIRMED', 'invented_portfolio': inv_p, 'invented_random6': inv_r,
           'V2_usefulness': 'CONFIRMED' if v2 else 'NOT CONFIRMED', 'V2_per_seed': d,
           'summary': {f'{o}/{m}': {'mean_invented': mean(get(o, m, s, 'n_invented') for s in SEEDS),
                                    'concepts': sorted({c for s in SEEDS for c in get(o, m, s, 'invented')}),
                                    'component_only': sorted({c for s in SEEDS for c in get(o, m, s, 'component_only')}),
                                    'top5_alignment': mean(get(o, m, s, 'top5_alignment') for s in SEEDS)} for o, m in ARMS},
           'runs': rows}
    (out / 'results.json').write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'runs'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
