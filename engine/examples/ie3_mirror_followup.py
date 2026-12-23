"""MIRROR-0 follow-up diagnostics to the failed gate (design: docs/INVENTION_ENGINE.md section 22.8, fixed first).

Ten arms, leave one world out, full pools at both selections, frozen engine: reproduction of the gate, an audit arm
that must reproduce shortest-first, complete oracle labels against sampled ones and against pessimistic pseudo-labels,
a quadratic ridge and a depth-3 regression tree, and an external collective diagnostic (distinct true themes covered
by the kept stones). No new label is bought: own labels come from the stage B directory, oracle stage counts from the
census (every first-round candidate that performs a stage is stored there; the rest of a pool has count zero).

Usage: python examples/ie3_mirror_followup.py OUT --calib CALIB_DIR --census CENSUS_DIR --first 30 --first2 40 --worlds 8 [--workers 16]
"""
import argparse
import bisect
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2a1_build as B  # noqa: E402
import ie3_ladder as L  # noqa: E402
import ie3_mirror_calib as C  # noqa: E402
import ie3_mirror_gate as G  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT, LABEL_B, RIDGE, DEPTH, LEAF = 12000, '1000', 1.0, 3, 20
ARMS = {'LIN-OWN': ('lin', 'own'), 'LIN-ORACLE': ('lin', 'oracle'), 'LIN-SHORT': ('lin', 'short'), 'LIN-ORACLE-FULL': ('lin', 'oracle_full'),
        'LIN-ORACLE-PESS': ('lin', 'oracle_pess'), 'LIN-OWN-PESS': ('lin', 'own_pess'), 'QUAD-OWN': ('quad', 'own'), 'QUAD-ORACLE-FULL': ('quad', 'oracle_full'),
        'TREE-OWN': ('tree', 'own'), 'TREE-ORACLE-FULL': ('tree', 'oracle_full')}
key = L.key


def quad(x): return list(x) + [x[i] * x[j] for i in range(len(x)) for j in range(i, len(x))]


def gram(rows, expand):
    """rows: (x, y, weight). Returns the weighted normal equations with an intercept column."""
    d = len(expand(rows[0][0])) + 1; A = [[0.0] * d for _ in range(d)]; b = [0.0] * d
    for x, y, wt in rows:
        p = [1.0] + expand(x)
        for i in range(d):
            wi = wt * p[i]; b[i] += wi * y; Ai = A[i]
            for j in range(i, d): Ai[j] += wi * p[j]
    for i in range(d):
        for j in range(i): A[i][j] = A[j][i]
    return A, b


def solve(A, b, lam=RIDGE):
    d = len(b); A = [r[:] for r in A]; b = b[:]
    for i in range(1, d): A[i][i] += lam
    for i in range(d):
        p = max(range(i, d), key=lambda r: abs(A[r][i])); A[i], A[p] = A[p], A[i]; b[i], b[p] = b[p], b[i]
        for r in range(i + 1, d):
            f = A[r][i] / A[i][i]; b[r] -= f * b[i]
            for c in range(i, d): A[r][c] -= f * A[i][c]
    w = [0.0] * d
    for i in range(d - 1, -1, -1): w[i] = (b[i] - sum(A[i][c] * w[c] for c in range(i + 1, d))) / A[i][i]
    return w


def fit_tree(rows, depth=DEPTH, leaf=LEAF):
    n = len(rows); s = sum(y for _, y, _ in rows); mean = s / max(1, n)
    if depth == 0 or n < 2 * leaf: return ['leaf', mean]
    best = None
    for f in range(len(rows[0][0])):
        o = sorted(range(n), key=lambda i: rows[i][0][f]); sl = 0.0
        for k in range(n - 1):
            sl += rows[o[k]][1]; nl = k + 1
            if nl < leaf or n - nl < leaf or rows[o[k]][0][f] == rows[o[k + 1]][0][f]: continue
            g = sl * sl / nl + (s - sl) ** 2 / (n - nl)
            if best is None or g > best[0]: best = (g, f, (rows[o[k]][0][f] + rows[o[k + 1]][0][f]) / 2)
    if best is None or best[0] <= s * s / n + 1e-12: return ['leaf', mean]
    _, f, thr = best
    return ['split', f, thr, fit_tree([r for r in rows if r[0][f] <= thr], depth - 1, leaf), fit_tree([r for r in rows if r[0][f] > thr], depth - 1, leaf)]


def tree_score(t, x):
    while t[0] == 'split': t = t[3] if x[t[1]] <= t[2] else t[4]
    return t[1]


def score(sc, x):
    if sc['kind'] == 'tree': return tree_score(sc['t'], x)
    p = quad(x) if sc['kind'] == 'quad' else x
    return sc['w'][0] + sum(a * v for a, v in zip(p, sc['w'][1:]))


def contains(s, t): return any(s[i:i + len(t)] == t for i in range(len(s) - len(t) + 1))


def covered(stones, themes): return sum(any(contains(s, t) or contains(s, R.inverse(t)) for s in stones) for t in themes)


def pool1(a):
    w, base, order = C.first_pool(a); return w, order


def lineage(a):
    w, batch, arm, sc, themes = a; pulsar.profile(pulsar.dev_default()); b = BT // 3
    lib = []; spent = {e['name']: 0 for e in batch}; ref = {e['name']: None for e in batch}; kept = []; stage = []
    for r in (1, 2, 3):
        per_env = {}
        for e in batch:
            n = e['name']; cands, rep = L.measure(e, lib, b, False); per_env[n] = cands; target = R.bits(e['zs'][:R.N_ACQ])
            for c in cands:
                if ref[n] is None and c['dl'] == target and L.is_reference(e, c['spec']): ref[n] = spent[n] + c['cost']
            spent[n] += rep['used']
        if r == 3: break
        order = C.ordered(C.pool_of(per_env), 'DL0', None); X = G.featurise(order); s = [score(sc, x) for x in X]
        stones = L.diverse([order[i]['spec'] for i in sorted(range(len(order)), key=lambda i: (-s[i], i))], L.M, lib)
        kept.append(stones); stage.append([sum(L.useful(e, st) for e in batch) for st in stones])     # external diagnostics, after the choice
        have = {key(x) for x in lib}; lib = lib + [x for x in R.macros(stones) if key(x) not in have]
    T = len(batch)
    return w, arm, {'reached': sorted(n for n in ref if ref[n] is not None), 'kept': kept, 'kept_text': [[B.text(s) for s in rd] for rd in kept],
                    'stage_stones': [sum(c * 2 >= T for c in rd) for rd in stage], 'themes_covered': [covered(kept[0], themes), covered(kept[0] + kept[1], themes)],
                    'steps': sum(spent.values())}


def pearson(a, b):
    n = len(a); ma = sum(a) / n; mb = sum(b) / n; va = sum((x - ma) ** 2 for x in a); vb = sum((y - mb) ** 2 for y in b)
    return None if va == 0 or vb == 0 else round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb) ** 0.5, 4)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--calib', required=True); ap.add_argument('--census', required=True)
    ap.add_argument('--first', type=int, required=True); ap.add_argument('--first2', type=int); ap.add_argument('--worlds', type=int, default=8)
    ap.add_argument('--workers', type=int, default=16); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile(pulsar.dev_default()); cal = Path(a.calib); cen = json.loads((Path(a.census) / 'lineages.json').read_text())
    labels = json.loads((cal / 'labels.json').read_text()); csum = json.loads((cal / 'summary.json').read_text()); cworlds = json.loads((cal / 'worlds.json').read_text())
    use = {}
    for kk, u in cen.items():
        if kk.endswith(':DL'):
            for c in u['census'][0]['candidates']: use[(int(kk.split(':')[0]), key(c['spec']))] = c['use']
    with Pool(a.workers) as pool:
        Ws = []
        for f in [a.first] + ([a.first2] if a.first2 is not None else []):
            Ws += [W for W in pool.map(R.world, range(f, f + 3 * a.worlds)) if W is not None][:a.worlds]
        batches = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}; themes = {W['world']: W['themes'] for W in Ws}
        pools = dict(pool.map(pool1, [(w, batches[w]) for w in batches], chunksize=1))
        data = {}; audit = {}
        for w in batches:
            order = pools[w]; X = G.featurise(order); rows = labels[str(w)]; T = len(batches[w]); N = len(order)
            for r in rows:
                if order[r['rank']]['dl'] != r['dl'] or order[r['rank']]['len'] != r['len']: sys.exit(f'pool of world {w} does not match the stage B labels')
            dr = [r for r in rows if r['drawn']]; vals = sorted(r['label'][LABEL_B] for r in dr)
            pc = lambda v: (bisect.bisect_left(vals, v) + bisect.bisect_right(vals, v)) / (2 * len(vals))
            u = [use.get((w, key(p['spec'])), 0) / T for p in order]; lab = {r['rank'] for r in rows}; drs = {r['rank'] for r in dr}
            so = sorted(range(N), key=lambda i: (order[i]['len'], -order[i]['dl'], key(order[i]['spec']))); pos = {i: k for k, i in enumerate(so)}
            own = [(X[r['rank']], pc(r['label'][LABEL_B]), 1.0) for r in dr]; orc = [(X[r['rank']], r['use'] / T, 1.0) for r in rows]
            data[w] = {'own': own, 'oracle': orc, 'short': [(X[i], 1 - pos[i] / N, 1.0) for i in range(N)], 'oracle_full': [(X[i], u[i], 1.0) for i in range(N)],
                       'oracle_pess': orc + [(X[i], 0.0, len(lab) / (N - len(lab))) for i in range(N) if i not in lab],
                       'own_pess': own + [(X[i], 0.0, len(drs) / (N - len(drs))) for i in range(N) if i not in drs]}
            mean = lambda idx: [round(sum(X[i][f] for i in idx) / max(1, len(idx)), 3) for f in range(len(G.FEATS))]
            audit[str(w)] = {'pool': N, 'stage_candidates_in_pool': sum(x * 2 >= 1 for x in u), 'labelled': len(lab), 'drawn': len(drs),
                             'mean_measurements_drawn_sample': mean(sorted(drs)), 'mean_measurements_pool': mean(range(N))}
        grams = {(w, kind, ex): gram(data[w][kind], quad if ex == 'quad' else list) for w in batches for ex, kind in set(ARMS.values()) if ex != 'tree'}
        add = lambda Ms: ([[sum(M[0][i][j] for M in Ms) for j in range(len(Ms[0][1]))] for i in range(len(Ms[0][1]))], [sum(M[1][i] for M in Ms) for i in range(len(Ms[0][1]))])
        jobs = []; fits = {}
        for w in batches:
            others = [v for v in batches if v != w] or [w]                    # a single world (smoke test only) is fitted on itself
            for arm, (ex, kind) in ARMS.items():
                if ex == 'tree': sc = {'kind': 'tree', 't': fit_tree([r for v in others for r in data[v][kind]])}
                else: A, b = add([grams[(v, kind, ex)] for v in others]); sc = {'kind': ex, 'w': solve(A, b)}
                jobs.append((w, batches[w], arm, sc, themes[w])); fits[f'{w}:{arm}'] = sc
            print('fitted world', w, flush=True)
        res = pool.map(lineage, jobs, chunksize=1)
    R_ = {(w, arm): u for w, arm, u in res}; b1 = csum['B1_by_world']; per = {}; pts = []
    for w in batches:
        T = len(batches[w]); p = per[str(w)] = {'targets': T}
        rec = {'DL0': cworlds['b1'][str(w)]['DL0'], 'SHORTEST': cworlds['b1'][str(w)]['SHORTEST'], 'HIND': cen[f'{w}:HIND']}
        for arm, u in rec.items():
            k = u['kept']; p[arm] = {'reach': len(u['reached']), 'themes_covered': [covered(k[0], themes[w]), covered(k[0] + k[1], themes[w])]}
        for arm in ARMS:
            u = R_[w, arm]; p[arm] = {'reach': len(u['reached']), 'themes_covered': u['themes_covered'], 'stage_stones': u['stage_stones'], 'kept': u['kept_text']}
        for arm in list(rec) + list(ARMS): pts.append((arm, p[arm]['reach'] / T, p[arm]['themes_covered'][1], sum(p[arm].get('stage_stones', [0, 0])), 'stage_stones' in p[arm]))
    names = ['DL0', 'SHORTEST', 'HIND'] + list(ARMS); tot = {arm: sum(p[arm]['reach'] for p in per.values()) for arm in names}
    vs = lambda arm: {'above': sum(p[arm]['reach'] > p['SHORTEST']['reach'] for p in per.values()), 'below': sum(p[arm]['reach'] < p['SHORTEST']['reach'] for p in per.values())}
    T = sum(p['targets'] for p in per.values()); full = len(per) == 16 and T == 114; ok = lambda arm, need: tot[arm] >= need and vs(arm)['above'] > vs(arm)['below']
    lp = [x for x in pts if x[4]]
    summ = {'status': 'MIRROR-0 follow-up diagnostics: deterministic counts; development', 'worlds': list(per), 'targets': T, 'reached': tot,
            'vs_SHORTEST_by_world': {arm: vs(arm) for arm in names if arm != 'SHORTEST'},
            'themes_covered_after_round1_of': 3 * len(per), 'themes_covered_after_round1': {arm: sum(p[arm]['themes_covered'][0] for p in per.values()) for arm in names},
            'themes_covered_after_round2': {arm: sum(p[arm]['themes_covered'][1] for p in per.values()) for arm in names},
            'stage_stones_round1_of': 3 * len(per), 'stage_stones_round1': {arm: sum(p[arm]['stage_stones'][0] for p in per.values()) for arm in ARMS},
            'gate_reproduced': (tot['LIN-OWN'] == 42 and tot['LIN-ORACLE'] == 8) if full else None,
            'S_pipeline_sound': (tot['LIN-SHORT'] >= 57) if full else None,
            'F_coverage': {arm: ok(arm, 73) for arm in ('LIN-ORACLE-FULL', 'QUAD-ORACLE-FULL', 'TREE-ORACLE-FULL')} if full else None,
            'P_own_pess_passes_C1_own': (tot['LIN-OWN-PESS'] >= 63 and vs('LIN-OWN-PESS')['above'] >= vs('LIN-OWN-PESS')['below']) if full else None,
            'K_pearson_reach_vs_themes_covered_all_arm_worlds': pearson([x[1] for x in pts], [x[2] for x in pts]),
            'K_pearson_reach_vs_themes_covered_learned_arms': pearson([x[1] for x in lp], [x[2] for x in lp]),
            'K_pearson_reach_vs_stage_stones_learned_arms': pearson([x[1] for x in lp], [x[3] for x in lp]),
            'features': ['intercept'] + list(G.FEATS), 'audit': audit, 'per_world': per, 'stamp': pulsar.stamp(a.first, BT)}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'fits.json').write_text(json.dumps(fits))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('per_world', 'stamp', 'audit')}))
    for w, p in per.items(): print(w, p['targets'], {arm: (p[arm]['reach'], p[arm]['themes_covered'][1]) for arm in names})


if __name__ == '__main__':
    main()
