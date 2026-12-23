"""MIRROR-0: the set rule on fresh worlds (design: docs/INVENTION_ENGINE.md section 22.16, frozen first). JUDGING.

Every arm runs from its own committed code: NONE (ie3_ladder.none_unit), rule 0 and SHORTEST (ie3_mirror_calib.lineage),
RANK-SHORT (ie3_mirror_rank learner refitted once on the 16 development worlds), DIVERSE-SHORT and SET-GREEDY
(ie3_mirror_set.lineage), HIND (ie3_mirror_census.lineage, diagnostic). Capacity arms set ie3_ladder.M for one lineage
only, inside the worker, and restore it.

Usage: python examples/ie3_mirror_judge.py OUT --first 50 --worlds 16 --census CENSUS_DIR [--workers 16]
"""
import argparse
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ie3_ladder as L  # noqa: E402
import ie3_mirror_calib as C  # noqa: E402
import ie3_mirror_census as CE  # noqa: E402
import ie3_mirror_followup as F  # noqa: E402
import ie3_mirror_gate as G  # noqa: E402
import ie3_mirror_rank as RK  # noqa: E402
import ie3_mirror_set as S  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT, DEV = 12000, (30, 40)
key = L.key


def job(a):
    """(w, batch, themes, arm, capacity, extra) -> (w, name, reached, kept_specs or None, extra info)."""
    w, batch, themes, arm, cap, extra = a; pulsar.profile(pulsar.dev_default()); old = L.M; L.M = cap
    try:
        name = arm if cap == 3 else f'{arm}@{cap}'
        if arm == 'NONE':
            u = L.none_unit((batch, [BT], w)); return w, name, sorted(r['env'] for r in u['rows'] if r['reached']), None, {}
        if arm in ('DL0', 'SHORTEST'):
            _, _, u = C.lineage((w, batch, arm)); return w, name, u['reached'], u['kept'], {}
        if arm == 'RANK-SHORT':
            _, _, u = F.lineage((w, batch, arm, {'kind': 'lin', 'w': extra}, themes)); return w, name, u['reached'], u['kept'], {}
        if arm in ('SET-GREEDY', 'DIVERSE-SHORT'):
            _, _, u = S.lineage((w, batch, arm, themes)); return w, name, u['reached'], u['kept'], {'selection_cpu_s': u['selection_cpu_s']}
        if arm == 'HIND':
            _, _, u = CE.lineage((w, batch, themes, 'HIND')); return w, name, u['reached'], u['kept'], {}
        raise ValueError(arm)
    finally:
        L.M = old


def generated(a):
    """Which true themes (or inverses) appear in the first-round pool: for failure attribution only."""
    w, batch, themes = a; pulsar.profile(pulsar.dev_default()); _, order = F.pool1((w, batch)); ks = {key(p['spec']) for p in order}
    return w, [key(t) in ks or key(R.inverse(t)) in ks for t in themes]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--first', type=int, required=True); ap.add_argument('--worlds', type=int, default=16)
    ap.add_argument('--census', required=True); ap.add_argument('--workers', type=int, default=16); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile(pulsar.dev_default())
    with Pool(a.workers) as pool:
        # RANK-SHORT: refit once on the 16 development worlds, exactly as in ie3_mirror_rank (head 10, next 40, 200 seeded others, mining)
        dev = []
        for f in DEV: dev += [W for W in pool.map(R.world, range(f, f + 24)) if W is not None][:8]
        dbatch = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in dev}
        tr = {}
        for v, order in pool.map(F.pool1, [(v, dbatch[v]) for v in dbatch], chunksize=1):
            X = G.featurise(order); N = len(order); so = sorted(range(N), key=lambda i: (order[i]['len'], -order[i]['dl'], key(order[i]['spec'])))
            head = so[:RK.HEAD]; tail = so[RK.HEAD:]; nxt = tail[:RK.NEXT]; far = tail[RK.NEXT:]
            tr[v] = (X, head, nxt + random.Random(2000 + v).sample(far, min(RK.RAND, len(far))))
        _, _, wrank = RK.fit_job((None, 'RANK-SHORT', tr)); print('RANK-SHORT refitted on', sorted(tr), flush=True)
        Ws = [W for W in pool.map(R.world, range(a.first, a.first + 3 * a.worlds)) if W is not None][:a.worlds]
        if any(W['world'] < 50 for W in Ws) and a.first >= 50: sys.exit('world index below 50')
        batches = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}; themes = {W['world']: W['themes'] for W in Ws}
        arms = [('NONE', 3, None), ('DL0', 3, None), ('SHORTEST', 2, None), ('SHORTEST', 3, None), ('SHORTEST', 4, None), ('RANK-SHORT', 3, wrank),
                ('DIVERSE-SHORT', 3, None), ('SET-GREEDY', 2, None), ('SET-GREEDY', 3, None), ('SET-GREEDY', 4, None), ('HIND', 3, None)]
        jobs = [(w, batches[w], themes[w], arm, cap, ex) for w in batches for arm, cap, ex in arms]
        res = pool.map(job, sorted(jobs, key=lambda j: j[3] == 'NONE'), chunksize=1)
        gen = dict(pool.map(generated, [(w, batches[w], themes[w]) for w in batches], chunksize=1))
    names = []; [names.append(n) for _, n, *_ in res if n not in names]
    per = {str(w): {'targets': len(batches[w]), 'themes_generated': sum(gen[w])} for w in batches}; kept = {}
    for w, n, reached, k, ex in res:
        p = per[str(w)]; p[n] = {'reach': len(reached), **ex}
        if k is not None:
            p[n]['themes_covered'] = F.covered([s for rd in k for s in rd], themes[w]); kept[f'{w}:{n}'] = k
    tot = {n: sum(p[n]['reach'] for p in per.values()) for n in names}; T = sum(p['targets'] for p in per.values())
    vs = lambda n, base='SHORTEST': {'above': sum(p[n]['reach'] > p[base]['reach'] for p in per.values()), 'below': sum(p[n]['reach'] < p[base]['reach'] for p in per.values())}
    fail = {'theme_never_generated': 0, 'generated_not_kept': 0, 'kept_not_reached': 0}
    for p in per.values():
        m = p['targets'] - p['SET-GREEDY']['reach']
        if not m: continue
        if p['themes_generated'] < 3: fail['theme_never_generated'] += m
        elif p['SET-GREEDY']['themes_covered'] < 3: fail['generated_not_kept'] += m
        else: fail['kept_not_reached'] += m
    full = len(per) == 16
    summ = {'status': 'MIRROR-0 set rule on fresh worlds: JUDGING; deterministic counts', 'worlds': list(per), 'targets': T, 'reached': tot,
            'vs_SHORTEST_by_world': {n: vs(n) for n in names if n != 'SHORTEST'}, 'SET-GREEDY_vs_DL0_by_world': vs('SET-GREEDY', 'DL0'),
            'J1': (tot['SET-GREEDY'] - tot['SHORTEST'] >= T / 10 and vs('SET-GREEDY')['above'] > vs('SET-GREEDY')['below']) if full else None,
            'J2': (vs('SET-GREEDY')['below'] <= 2) if full else None,
            'themes_covered': {n: sum(p[n].get('themes_covered', 0) for p in per.values()) for n in names if n != 'NONE'}, 'themes_of': 3 * len(per),
            'themes_generated': sum(p['themes_generated'] for p in per.values()), 'SET-GREEDY_failures': fail,
            'RANK-SHORT_weights': [round(x, 3) for x in wrank], 'per_world': per, 'stamp': pulsar.stamp(a.first, BT)}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'kept.json').write_text(json.dumps(kept))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('per_world', 'stamp')}))
    for w, p in per.items(): print(w, p['targets'], 'gen', p['themes_generated'], {n: p[n]['reach'] for n in names})


if __name__ == '__main__':
    main()
