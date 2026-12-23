"""MIRROR-0 repaired learner: pairwise top-of-order ranking (design: docs/INVENTION_ENGINE.md section 22.10, fixed first).

Four arms, leave one world out, full pools at both selections, frozen engine: RANK-SHORT (audit: must reproduce
shortest-first), RANK-ORACLE-FULL (external diagnostic), RANK-OWN and RANK-OWN-PESS (the organism's own 1,000-step
labels). The linear score and the eight measurements are those of the gate; only the training objective changes.
No new label is bought. Lineages run through ie3_mirror_followup.lineage unchanged.

Usage: python examples/ie3_mirror_rank.py OUT --calib CALIB_DIR --census CENSUS_DIR --first 30 --first2 40 --worlds 8 [--workers 16]
"""
import argparse
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ie3_ladder as L  # noqa: E402
import ie3_mirror_followup as F  # noqa: E402
import ie3_mirror_gate as G  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT, LABEL_B, HEAD, HEAD_OWN, NEXT, RAND, PASSES, LR = 12000, '1000', 10, 5, 40, 200, 30, 0.1
MINE_ROUNDS, MINE = 3, 40                                             # hard-negative mining (22.10, amendment before the run)
MINED = ('RANK-SHORT', 'RANK-ORACLE-FULL', 'RANK-OWN-PESS')
ARMS = ('RANK-SHORT', 'RANK-ORACLE-FULL', 'RANK-OWN', 'RANK-OWN-PESS')
key = L.key


def pairs(X, head, rest):
    """(better, worse) measurement pairs: the head keeps its order and outscores everything in rest."""
    out = [(X[head[i]], X[head[j]]) for i in range(len(head)) for j in range(i + 1, len(head))]
    return out + [(X[h], X[r]) for h in head for r in rest]


def train(ps):
    """Averaged perceptron with a margin of 1 on score differences; deterministic."""
    d = len(ps[0][0]); w = [0.0] * d; acc = [0.0] * d; n = 0; ps = list(ps)
    for ep in range(PASSES):
        random.Random(ep).shuffle(ps)
        for a, b in ps:
            df = [x - y for x, y in zip(a, b)]
            if sum(wi * di for wi, di in zip(w, df)) < 1.0: w = [wi + LR * di for wi, di in zip(w, df)]
            acc = [ai + wi for ai, wi in zip(acc, w)]; n += 1
    return [0.0] + [ai / max(1, n) for ai in acc]


def fit_job(a):
    """One leave-one-world-out fit, with hard-negative mining for the arms that have it."""
    w, arm, tr = a; hr = {v: [list(h), list(r)] for v, (X, h, r) in tr.items()}
    fit = lambda: train([p for v in tr for p in pairs(tr[v][0], hr[v][0], hr[v][1])])
    wt = fit()
    for _ in range(MINE_ROUNDS if arm in MINED else 0):
        for v in tr:
            Xv = tr[v][0]; sc = [sum(x * y for x, y in zip(row, wt[1:])) for row in Xv]; seen = set(hr[v][0]) | set(hr[v][1])
            hr[v][1] += [i for i in sorted(range(len(Xv)), key=lambda i: (-sc[i], i)) if i not in seen][:MINE]
        wt = fit()
    return w, arm, wt


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--calib', required=True); ap.add_argument('--census', required=True)
    ap.add_argument('--first', type=int, required=True); ap.add_argument('--first2', type=int); ap.add_argument('--worlds', type=int, default=8)
    ap.add_argument('--workers', type=int, default=16); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile(pulsar.dev_default()); cal = Path(a.calib); cen = json.loads((Path(a.census) / 'lineages.json').read_text())
    labels = json.loads((cal / 'labels.json').read_text()); cworlds = json.loads((cal / 'worlds.json').read_text()); use = {}
    for kk, u in cen.items():
        if kk.endswith(':DL'):
            for c in u['census'][0]['candidates']: use[(int(kk.split(':')[0]), key(c['spec']))] = c['use']
    with Pool(a.workers) as pool:
        Ws = []
        for f in [a.first] + ([a.first2] if a.first2 is not None else []):
            Ws += [W for W in pool.map(R.world, range(f, f + 3 * a.worlds)) if W is not None][:a.worlds]
        batches = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}; themes = {W['world']: W['themes'] for W in Ws}
        pools = dict(pool.map(F.pool1, [(w, batches[w]) for w in batches], chunksize=1)); data = {}
        for w in batches:
            order = pools[w]; X = G.featurise(order); N = len(order); rows = labels[str(w)]
            for r in rows:
                if order[r['rank']]['dl'] != r['dl'] or order[r['rank']]['len'] != r['len']: sys.exit(f'pool of world {w} does not match the stage B labels')
            u = [use.get((w, key(p['spec'])), 0) for p in order]

            def split(seq, head_n, seed, ok=lambda i: True):
                head = [i for i in seq[:head_n] if ok(i)]; tail = seq[len(head):]; nxt = tail[:NEXT]; far = tail[NEXT:]
                return head, nxt + random.Random(seed).sample(far, min(RAND, len(far)))
            so = sorted(range(N), key=lambda i: (order[i]['len'], -order[i]['dl'], key(order[i]['spec'])))
            oo = sorted(range(N), key=lambda i: (-u[i], i)); dr = sorted([r for r in rows if r['drawn']], key=lambda r: (-r['label'][LABEL_B], r['rank']))
            di = [r['rank'] for r in dr]; ds = set(di); und = [i for i in range(N) if i not in ds]
            hs, rs = split(so, HEAD, 2000 + w); ho, ro = split(oo, HEAD, 2100 + w, lambda i: u[i] > 0)
            data[w] = {'X': X, 'RANK-SHORT': [hs, rs], 'RANK-ORACLE-FULL': [ho, ro], 'RANK-OWN': [di[:HEAD_OWN], di[HEAD_OWN:]],
                       'RANK-OWN-PESS': [di[:HEAD_OWN], di[HEAD_OWN:] + random.Random(3000 + w).sample(und, min(RAND, len(und)))]}
        jobs = []; fits = {}; jobs_fit = []
        for w in batches:
            others = [v for v in batches if v != w] or [w]                    # a single world (smoke test only) is fitted on itself
            for arm in ARMS:
                jobs_fit.append((w, arm, {v: (data[v]['X'], data[v][arm][0], data[v][arm][1]) for v in others}))
        for w, arm, wt in pool.imap_unordered(fit_job, jobs_fit, chunksize=1):
            sc = {'kind': 'lin', 'w': wt}; jobs.append((w, batches[w], arm, sc, themes[w])); fits[f'{w}:{arm}'] = sc
        print('fitted', len(fits), flush=True)
        res = pool.map(F.lineage, sorted(jobs, key=lambda j: (j[0], j[2])), chunksize=1)
    R_ = {(w, arm): u for w, arm, u in res}; per = {}
    for w in batches:
        T = len(batches[w]); sh = cworlds['b1'][str(w)]['SHORTEST']; dl0 = cworlds['b1'][str(w)]['DL0']; ks = [{key(s) for s in rd} for rd in sh['kept']]
        p = per[str(w)] = {'targets': T, 'SHORTEST': len(sh['reached']), 'DL0': len(dl0['reached']), 'SHORTEST_themes': [F.covered(sh['kept'][0], themes[w]), F.covered(sh['kept'][0] + sh['kept'][1], themes[w])]}
        for arm in ARMS:
            u = R_[w, arm]; p[arm] = {'reach': len(u['reached']), 'themes_covered': u['themes_covered'], 'stage_stones': u['stage_stones'], 'kept': u['kept_text'],
                                      'overlap_with_SHORTEST': [len({key(s) for s in u['kept'][r]} & ks[r]) for r in (0, 1)]}
    tot = {arm: sum(p[arm]['reach'] for p in per.values()) for arm in ARMS}; tot['SHORTEST'] = sum(p['SHORTEST'] for p in per.values()); tot['DL0'] = sum(p['DL0'] for p in per.values())
    vs = lambda arm: {'above': sum(p[arm]['reach'] > p['SHORTEST'] for p in per.values()), 'below': sum(p[arm]['reach'] < p['SHORTEST'] for p in per.values())}
    T = sum(p['targets'] for p in per.values()); full = len(per) == 16 and T == 114; ov = sum(p['RANK-SHORT']['overlap_with_SHORTEST'][0] for p in per.values())
    S2 = (tot['RANK-SHORT'] >= 57 and ov >= 40) if full else None
    summ = {'status': 'MIRROR-0 repaired learner: deterministic counts; development', 'worlds': list(per), 'targets': T, 'reached': tot,
            'vs_SHORTEST_by_world': {arm: vs(arm) for arm in ARMS},
            'RANK-SHORT_round1_overlap_with_SHORTEST': ov, 'RANK-SHORT_round1_overlap_of': 3 * len(per),
            'RANK-SHORT_round1_identical_worlds': sum(p['RANK-SHORT']['overlap_with_SHORTEST'][0] == 3 for p in per.values()),
            'RANK-SHORT_round2_overlap_with_SHORTEST': sum(p['RANK-SHORT']['overlap_with_SHORTEST'][1] for p in per.values()),
            'S2_learner_sound': S2,
            'F2': (tot['RANK-ORACLE-FULL'] >= 73 and vs('RANK-ORACLE-FULL')['above'] > vs('RANK-ORACLE-FULL')['below']) if full else None,
            'C1_own': {arm: (tot[arm] >= 63 and vs(arm)['above'] >= vs(arm)['below']) for arm in ('RANK-OWN', 'RANK-OWN-PESS')} if full else None,
            'themes_covered_after_round2_of': 3 * len(per), 'themes_covered_after_round2': {**{arm: sum(p[arm]['themes_covered'][1] for p in per.values()) for arm in ARMS},
                                                                                         'SHORTEST': sum(p['SHORTEST_themes'][1] for p in per.values())},
            'stage_stones_round1': {arm: sum(p[arm]['stage_stones'][0] for p in per.values()) for arm in ARMS},
            'features': ['intercept'] + list(G.FEATS), 'weights_example_world': {arm: [round(x, 3) for x in fits[f'{list(batches)[0]}:{arm}']['w']] for arm in ARMS},
            'per_world': per, 'stamp': pulsar.stamp(a.first, BT)}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'fits.json').write_text(json.dumps(fits))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('per_world', 'stamp')}))
    for w, p in per.items(): print(w, p['targets'], 'SHORTEST', p['SHORTEST'], {arm: (p[arm]['reach'], p[arm]['themes_covered'][1], p[arm]['overlap_with_SHORTEST'][0]) for arm in ARMS})


if __name__ == '__main__':
    main()
