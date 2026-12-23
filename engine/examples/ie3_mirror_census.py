"""MIRROR-0 stage A: census of the ladder's rejected candidates, and hindsight retention as a ceiling (development).

Design and decision rule: docs/INVENTION_ENGINE.md section 21, fixed before this file was written.

The frozen ladder engine (ie3_ladder: measure, select, diverse, is_reference) is used unchanged. This runner repeats
the loop of ie3_ladder.unit so that it can see the candidate pool at each selection. Its DL lineage must reproduce
unit's kept stones and reached targets exactly; main() checks that in every world and marks the run void otherwise.

  DL    the frozen rule
  HIND  hindsight retention (uses hidden references; diagnostic ceiling over candidates that were generated)

Usage: python examples/ie3_mirror_census.py OUT --first 30 --worlds 8 [--first2 40] [--workers 16]
"""
import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2a1_build as B  # noqa: E402
import ie3_ladder as L  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT = 12000
key = L.key


def seed(w): return 7919 * w + 31 * BT + sum(map(ord, 'DL'))


def frozen(a):
    """The ladder's own DL lineage, from its own code."""
    w, batch = a; pulsar.profile(pulsar.dev_default()); u = L.unit((batch, 'DL', BT, seed(w), None))
    return w, {'kept': [[s['spec'] for s in rd] for rd in u['kept']], 'reached': sorted(r['env'] for r in u['rows'] if r['reached'])}


def lineage(a):
    w, batch, themes, mode = a; pulsar.profile(pulsar.dev_default()); b = BT // 3
    lib = []; spent = {e['name']: 0 for e in batch}; ref = {e['name']: None for e in batch}; kept = []; census = []
    for r in (1, 2, 3):
        per_env = {}
        for e in batch:
            n = e['name']; cands, rep = L.measure(e, lib, b, False); per_env[n] = cands; target = R.bits(e['zs'][:R.N_ACQ])
            for c in cands:
                if ref[n] is None and c['dl'] == target and L.is_reference(e, c['spec']): ref[n] = spent[n] + c['cost']
            spent[n] += rep['used']
        if r == 3: break
        pool = {}                                                         # as in ie3_ladder.select
        for name, cands in per_env.items():
            for c in cands:
                if len(c['spec']) < 2: continue
                p = pool.setdefault(key(c['spec']), {'spec': c['spec'], 'dl': 0, 'ap': 0, 'n': 0, 'cost': c['cost'], 'depth': c['depth']})
                p['dl'] += max(0, c['gain']); p['ap'] += c['kids']; p['n'] += 1; p['cost'] = min(p['cost'], c['cost'])
        order = sorted(pool.values(), key=lambda p: (-p['dl'], len(p['spec']), key(p['spec'])))
        for i, p in enumerate(order): p['rank'] = i; p['use'] = [e['name'] for e in batch if L.useful(e, p['spec'])]
        dl = L.select('DL', per_env, lib, batch, b, False, None, {})
        hind = L.diverse([p['spec'] for p in sorted(order, key=lambda p: (-len(p['use']), p['rank'])) if p['use']], L.M, lib)
        stones = dl if mode == 'DL' else hind
        th = []
        for t in themes:
            ks = [k for k in (key(t), key(R.inverse(t))) if k in pool]
            th.append({'theme': B.text(t), 'in_pool': bool(ks), 'rank': min((pool[k]['rank'] for k in ks), default=None),
                       'dl': max((pool[k]['dl'] for k in ks), default=None)})
        us = [p for p in order if p['use']]; kk = {key(s) for s in stones}
        census.append({'round': r, 'pool': len(pool), 'pool_positive_gain': sum(1 for p in order if p['dl'] > 0), 'useful': len(us),
                       'useful_ranks': [p['rank'] for p in us][:200], 'useful_top3': sum(1 for p in us if p['rank'] < 3),
                       'useful_top10': sum(1 for p in us if p['rank'] < 10), 'useful_top50': sum(1 for p in us if p['rank'] < 50),
                       'targets_with_a_useful_candidate': len({n for p in us for n in p['use']}), 'themes': th,
                       'kept': [{'text': B.text(s), 'rank': pool[key(s)]['rank'], 'useful_for': len(pool[key(s)]['use'])} for s in stones],
                       'candidates': [{'spec': p['spec'], 'rank': p['rank'], 'dl': p['dl'], 'ap': p['ap'], 'n': p['n'], 'cost': p['cost'], 'depth': p['depth'],
                                       'len': len(p['spec']), 'use': len(p['use']), 'kept': key(p['spec']) in kk}
                                      for p in order if p['rank'] < 300 or p['use']]})
        kept.append(stones); have = {key(x) for x in lib}; lib = lib + [x for x in R.macros(stones) if key(x) not in have]
    return w, mode, {'kept': kept, 'reached': sorted(n for n in ref if ref[n] is not None), 'cost': ref, 'census': census, 'steps': sum(spent.values())}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--first', type=int, required=True); ap.add_argument('--first2', type=int)
    ap.add_argument('--worlds', type=int, default=8); ap.add_argument('--workers', type=int, default=16); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile(pulsar.dev_default())
    with Pool(a.workers) as pool:
        Ws = []
        for f in [a.first] + ([a.first2] if a.first2 is not None else []):
            Ws += [W for W in pool.map(R.world, range(f, f + 3 * a.worlds)) if W is not None][:a.worlds]
        batches = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}; themes = {W['world']: W['themes'] for W in Ws}
        fz = dict(pool.map(frozen, [(w, batches[w]) for w in batches], chunksize=1))
        res = pool.map(lineage, [(w, batches[w], themes[w], m) for w in batches for m in ('DL', 'HIND')], chunksize=1)
    R_ = {(w, m): u for w, m, u in res}; per = {}; void = []
    for w in batches:
        d, h = R_[w, 'DL'], R_[w, 'HIND']
        if d['kept'] != fz[w]['kept'] or d['reached'] != fz[w]['reached']: void.append(w)
        per[str(w)] = {'targets': len(batches[w]), 'themes': next(W['theme_text'] for W in Ws if W['world'] == w), 'DL': len(d['reached']), 'HIND': len(h['reached']),
                       'themes_in_pool': [sum(t['in_pool'] for t in c['themes']) for c in d['census']],
                       'theme_ranks': [[t['rank'] for t in c['themes']] for c in d['census']],
                       'pool': [c['pool'] for c in d['census']], 'useful_in_pool': [c['useful'] for c in d['census']],
                       'useful_top3': [c['useful_top3'] for c in d['census']], 'useful_top50': [c['useful_top50'] for c in d['census']],
                       'targets_with_a_useful_candidate': [c['targets_with_a_useful_candidate'] for c in d['census']],
                       'DL_kept': [[(s['text'], s['useful_for']) for s in c['kept']] for c in d['census']],
                       'HIND_kept': [[(s['text'], s['rank'], s['useful_for']) for s in c['kept']] for c in h['census']]}
    T = sum(p['targets'] for p in per.values()); D = sum(p['DL'] for p in per.values()); H = sum(p['HIND'] for p in per.values())
    up = sum(p['HIND'] > p['DL'] for p in per.values()); down = sum(p['HIND'] < p['DL'] for p in per.values())
    summ = {'status': 'MIRROR-0 stage A census: deterministic counts; development', 'void_worlds': void, 'budget': BT, 'targets': T, 'DL': D, 'HIND': H,
            'HIND_above_DL_worlds': up, 'HIND_below_DL_worlds': down, 'worlds': len(per),
            'A1_holds': (not void) and H - D >= 10 and up >= 10, 'per_world': per, 'stamp': pulsar.stamp(a.first, BT)}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1))
    (out / 'lineages.json').write_text(json.dumps({f'{w}:{m}': u for (w, m), u in R_.items()}))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('per_world', 'stamp')}))
    for w, p in per.items(): print(w, p['targets'], 'DL', p['DL'], 'HIND', p['HIND'], 'themes in pool', p['themes_in_pool'], 'ranks', p['theme_ranks'], 'pool', p['pool'], 'useful', p['useful_in_pool'], 'top3', p['useful_top3'])


if __name__ == '__main__':
    main()
