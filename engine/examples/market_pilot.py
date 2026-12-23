"""Gen 26 pilot: does importer-valued capability exchange help two engines reach depth?

Engine A explores the original synthetic worlds, engine B the shifted ones (same root
kinds, different data). 'market': every 500 trials each imports up to 2 abstractions
from the other that open new distinctions on its own conditions. 'isolated': same
pair, no exchange. Deep tasks (both deep panels) evaluated per engine at the end.
Usage: python examples/market_pilot.py OUTDIR [SEEDS] [TRIALS]
"""
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import new_state, step, task_witnesses
from exnihilo.evaluation import suites, deep_panels, panels
from exnihilo.market_exchange import exchange
from confirm_panel import tasks as confirm_tasks


def strip(ts): return [{k: v for k, v in t.items() if k != 'reference'} for t in ts]


def run(arg):
    seed, trials, market = arg[:3]; retire = arg[3] if len(arg) > 3 else False; su = suites(); deep = strip(confirm_tasks()) + strip(deep_panels())
    a = new_state(seed, su['original-synthetic']); b = new_state(seed + 1, su['shifted-synthetic'])
    for s in (a, b):
        s['mode'] = 'portfolio'
        if retire: s['retire'] = True
    trades = 0
    for n in range(1, trials + 1):
        step(a, mode='portfolio'); step(b, mode='portfolio')
        if market and n % 500 == 0:
            trades += len(exchange(a, b, n, name_out='B')) + len(exchange(b, a, n, name_out='A'))
    da, db = task_witnesses(a, deep), task_witnesses(b, deep)
    return {'seed': seed, 'market': market, 'trades': trades, 'deep_A': len(da), 'deep_B': len(db),
            'deep_union': len(set(da) | set(db)), 'named_A': len(task_witnesses(a, panels())),
            'imports_A': a.get('market', {}).get('imports', []), 'imports_B': b.get('market', {}).get('imports', [])}


def boot(v):
    rng = random.Random(0); bs = sorted(mean(rng.choices(v, k=len(v))) for _ in range(4000))
    return {'mean': mean(v), 'ci95': [bs[99], bs[3899]]}


def main(out, seeds=20, trials=6000, retire=False):
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    jobs = [(s, trials, m, retire) for s in range(8000, 8000 + seeds) for m in (True, False)]
    with Pool(18) as pool: rows = pool.map(run, jobs)
    res = {'seeds': seeds, 'trials': trials, 'means': {}, 'paired': {}}
    for m in (True, False):
        rs = [r for r in rows if r['market'] == m]
        res['means']['market' if m else 'isolated'] = {k: mean(r[k] for r in rs) for k in ('trades', 'deep_A', 'deep_B', 'deep_union', 'named_A')}
    for k in ('deep_A', 'deep_B', 'deep_union'):
        v = [next(r[k] for r in rows if r['seed'] == s and r['market']) - next(r[k] for r in rows if r['seed'] == s and not r['market']) for s in range(8000, 8000 + seeds)]
        res['paired'][f'market-minus-isolated/{k}'] = boot(v)
    (out / 'rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], int(a[1]) if len(a) > 1 else 20, int(a[2]) if len(a) > 2 else 6000, '--retire' in a)
