"""Prospective set value (design: docs/INVENTION_ENGINE.md section 22.22, fixed first). Development and JUDGING.

PROS-GREEDY values a set of stones by applying every sequence of one to three of them (with the stones already kept)
to each target's encoded examples and summing the best generic-coder gain per target. Lookahead applications are
charged: rounds 1 and 2 construct with three quarters of their budget and the lookahead may spend the remaining
quarter. Comparison arms run from their own code (ie3_mirror_calib, ie3_mirror_set). Frozen engine throughout.

Usage: python examples/ie3_mirror_pros.py OUT --set dev|judge [--workers 90]
"""
import argparse
import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ie3_ladder as L  # noqa: E402
import ie3_mirror_calib as C  # noqa: E402
import ie3_mirror_followup as F  # noqa: E402
import ie3_mirror_set as S  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT, LOOK, SHORT_N, DEPTH = 12000, 0.25, 16, 3              # SHORT_N 8 -> 16: amendment to 22.22 before the run
key = L.key


def pros_choose(per_env, batch, kept_flat, cap, allowance):
    short = C.ordered(C.pool_of(per_env), 'SHORTEST', None); SL = [p['spec'] for p in short[:SHORT_N]]
    data = {e['name']: e['xs'][:R.N_ACQ] for e in batch}; raw = {n: R.bits_generic(v) for n, v in data.items()}
    memo = {}; used = [0]

    def best_with(stones, must):
        """Best gain per target over sequences of 1..DEPTH stones from `stones` that use stone index `must`."""
        out = {}
        for n in data:
            b = 0
            for d in range(1, DEPTH + 1):
                for seq in itertools.product(range(len(stones)), repeat=d):
                    if must not in seq: continue
                    b = max(b, gain(n, tuple(key(stones[i]) for i in seq)))
            out[n] = b
        return out

    base = {n: 0 for n in data}; chosen = []; pool_specs = {}
    for s in kept_flat + SL: pool_specs[key(s)] = s

    def gain(n, seq):
        k = (n, seq)
        if k not in memo:
            v = data[n]; used[0] += 1
            for kk in seq:
                v = R._apply(v, pool_specs[kk])
                if v is None: break
            memo[k] = raw[n] - R.bits_generic(v) if v is not None else 0
        return memo[k]
    for _ in range(cap):
        best_i, best_v, best_t = None, None, None
        for i, s in enumerate(SL):
            if i in chosen: continue
            if used[0] >= allowance: break
            stones = kept_flat + [SL[j] for j in chosen] + [s]
            per = best_with(stones, len(stones) - 1); tot = {n: max(base[n], per[n]) for n in data}; v = sum(tot.values())
            if best_v is None or v > best_v: best_i, best_v, best_t = i, v, tot
        if best_i is None: break
        chosen.append(best_i); base = best_t
    return [SL[i] for i in chosen] + [p['spec'] for p in short], used[0]


def pros_lineage(a):
    w, batch, themes, cap = a; pulsar.profile(pulsar.dev_default()); old = L.M; L.M = cap
    try:
        b = BT // 3; lib = []; spent = {e['name']: 0 for e in batch}; ref = {e['name']: None for e in batch}; kept = []; apps = 0
        for r in (1, 2, 3):
            capr = int(b * (1 - LOOK)) if r < 3 else b; per_env = {}
            for e in batch:
                n = e['name']; cands, rep = L.measure(e, lib, capr, False); per_env[n] = cands; target = R.bits(e['zs'][:R.N_ACQ])
                for c in cands:
                    if ref[n] is None and c['dl'] == target and L.is_reference(e, c['spec']): ref[n] = spent[n] + c['cost']
                spent[n] += rep['used']
            if r == 3: break
            order, used = pros_choose(per_env, batch, [x for rd in kept for x in rd], cap, int(LOOK * b * len(batch))); apps += used
            for n in spent: spent[n] += used / len(batch)
            stones = L.diverse(order, cap, lib); kept.append(stones); have = {key(x) for x in lib}; lib = lib + [x for x in R.macros(stones) if key(x) not in have]
        return w, f'PROS-GREEDY' + ('' if cap == 3 else f'@{cap}'), {'reached': sorted(n for n in ref if ref[n] is not None), 'kept': kept, 'apps': apps,
                                                                   'themes_covered': F.covered([s for rd in kept for s in rd], themes), 'steps': round(sum(spent.values()))}
    finally:
        L.M = old


def job(a):
    w, batch, themes, arm, cap = a; pulsar.profile(pulsar.dev_default())
    if arm == 'PROS-GREEDY': return pros_lineage((w, batch, themes, cap))
    old = L.M; L.M = cap
    try:
        name = arm if cap == 3 else f'{arm}@{cap}'
        if arm == 'SHORTEST': _, _, u = C.lineage((w, batch, arm))
        else: _, _, u = S.lineage((w, batch, arm, themes))
        return w, name, {'reached': u['reached'], 'kept': u['kept'], 'themes_covered': F.covered([s for rd in u['kept'] for s in rd], themes)}
    finally:
        L.M = old


def gen(a):
    w, batch, themes = a; pulsar.profile(pulsar.dev_default()); _, order = F.pool1((w, batch)); ks = {key(p['spec']) for p in order}
    return w, sum(key(t) in ks or key(R.inverse(t)) in ks for t in themes)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--set', choices=('dev', 'judge', 'smoke'), required=True)
    ap.add_argument('--workers', type=int, default=16); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / f'summary-{a.set}.json').exists(): sys.exit('refusing to overwrite')
    pulsar.profile(pulsar.dev_default())
    firsts = {'dev': [(30, 8), (40, 8)], 'judge': [(700, 64)], 'smoke': [(33, 1)]}[a.set]
    with Pool(a.workers) as pool:
        Ws = []
        for f, k in firsts: Ws += [W for W in pool.map(R.world, range(f, f + 3 * k)) if W is not None][:k]
        if a.set == 'judge' and any(W['world'] < 700 for W in Ws): sys.exit('judging worlds start at 700')
        bt = {W['world']: ([L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'], W['themes']) for W in Ws}
        arms = [('PROS-GREEDY', 3), ('PROS-GREEDY', 4), ('SET-GREEDY', 3), ('SET-GREEDY', 4), ('SHORTEST', 3)]
        res = pool.map(job, [(w, b, th, arm, cap) for w, (b, th) in bt.items() for arm, cap in arms], chunksize=1)
        g = dict(pool.map(gen, [(w, b, th) for w, (b, th) in bt.items()], chunksize=1))
    names = []; [names.append(n) for _, n, _ in res if n not in names]
    per = {str(w): {'targets': len(b), 'themes_generated': g[w]} for w, (b, th) in bt.items()}
    for w, n, u in res: per[str(w)][n] = {'reach': len(u['reached']), 'themes_covered': u['themes_covered'], **({'apps': u['apps']} if 'apps' in u else {})}
    T = sum(p['targets'] for p in per.values()); tot = {n: sum(p[n]['reach'] for p in per.values()) for n in names}
    vs = lambda x, y: {'above': sum(p[x]['reach'] > p[y]['reach'] for p in per.values()), 'below': sum(p[x]['reach'] < p[y]['reach'] for p in per.values())}
    ok = lambda x, y, frac: tot[x] - tot[y] >= T * frac and vs(x, y)['above'] > vs(x, y)['below']
    fail = {'theme_never_generated': 0, 'generated_not_kept': 0, 'kept_not_reached': 0}
    for p in per.values():
        m = p['targets'] - p['PROS-GREEDY']['reach']
        if m: fail['theme_never_generated' if p['themes_generated'] < 3 else 'generated_not_kept' if p['PROS-GREEDY']['themes_covered'] < 3 else 'kept_not_reached'] += m
    summ = {'status': f'prospective set value, {a.set}; deterministic counts', 'worlds': list(per), 'targets': T, 'reached': tot,
            'PROS_vs_SET': vs('PROS-GREEDY', 'SET-GREEDY'), 'PROS_vs_SHORTEST': vs('PROS-GREEDY', 'SHORTEST'), 'PROS4_vs_SET4': vs('PROS-GREEDY@4', 'SET-GREEDY@4'),
            'Q1': ok('PROS-GREEDY', 'SET-GREEDY', 1 / 20) if a.set == 'judge' else None, 'Q2': ok('PROS-GREEDY', 'SHORTEST', 1 / 10) if a.set == 'judge' else None,
            'themes_covered': {n: sum(p[n]['themes_covered'] for p in per.values()) for n in names}, 'themes_generated': sum(p['themes_generated'] for p in per.values()),
            'PROS_failures': fail, 'apps_charged': {n: sum(p[n].get('apps', 0) for p in per.values()) for n in names if n.startswith('PROS')},
            'per_world': per, 'stamp': pulsar.stamp(firsts[0][0], BT)}
    (out / f'summary-{a.set}.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('per_world', 'stamp')}))


if __name__ == '__main__':
    main()
