"""Pool M4 v1 result.json files across seeds (development). Paired per-seed differences vs the external arm.

  python examples/m4_pool.py OUT.json DIR [DIR ...]      (each DIR contains result.json)
"""
import json
import random
import sys
from pathlib import Path

ARMS = ('external', 'replay', 'random', 'frontier', 'targeted')


def boot(diffs, n=10000, seed=0):
    rng = random.Random(seed); k = len(diffs)
    ms = sorted(sum(rng.choice(diffs) for _ in range(k)) / k for _ in range(n))
    return round(ms[int(.025 * n)], 2), round(ms[int(.975 * n)], 2)


def main(argv):
    out = Path(argv[0]); res = [json.loads((Path(d) / 'result.json').read_text(encoding='utf-8')) for d in argv[1:]]
    seeds = [r['seed'] for r in res]; tab = {}
    for key in ['rel:empty', 'unr:empty'] + [f'{f}:{a}:{m}' for f in ('rel', 'unr') for a in ARMS for m in ('learned', 'portfolio')]:
        tab[key] = [r['summary'].get(key) for r in res]
    retain = {a: [r['summary'].get(f'retain:{a}') for r in res] for a in ARMS}
    unlocked = {a: [r['history'][-1][a]['ext_solved'] for r in res] for a in ARMS}
    r0 = [r['history'][0]['shared_ext_solved'] for r in res]
    extra = {a: [f"{r['history'][-1][a]['extra_solved']}/{r['history'][-1][a]['extra_made']}" for r in res] for a in ARMS}
    paired = {}
    for f in ('rel', 'unr'):
        for m in ('learned', 'portfolio'):
            for a in ARMS[1:]:
                d = [x - y for x, y in zip(tab[f'{f}:{a}:{m}'], tab[f'{f}:external:{m}'])]
                paired[f'{f}:{m}:{a}-external'] = {'per_seed': d, 'sum': sum(d), 'mean': round(sum(d) / len(d), 2), 'ci95': boot(d),
                                                   'wins': sum(x > 0 for x in d), 'losses': sum(x < 0 for x in d)}
    o = {'status': 'development (M4 v1 pooled)', 'seeds': seeds, 'heldout_per_family_per_seed': 40, 'totals': {k: sum(v) for k, v in tab.items()},
         'per_seed': tab, 'r0_ext_solved': r0, 'final_ext_solved': unlocked, 'extra_solved_made': extra, 'retention': retain, 'paired_vs_external': paired}
    out.write_text(json.dumps(o, indent=1), encoding='utf-8'); print(json.dumps({k: o[k] for k in ('seeds', 'totals', 'r0_ext_solved', 'final_ext_solved', 'retention')}, indent=0))
    for k, v in paired.items(): print(k, v['per_seed'], 'mean', v['mean'], v['ci95'], f"{v['wins']}W/{v['losses']}L")


if __name__ == '__main__':
    main(sys.argv[1:])
