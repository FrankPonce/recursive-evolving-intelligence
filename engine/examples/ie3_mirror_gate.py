"""MIRROR-0 stage C gate: a generic linear retention rule, trained leave-one-world-out, deployed on full pools.

Design and readings: docs/INVENTION_ENGINE.md section 22.6, fixed before this file was written. Development worlds.

  LIN-OWN     ridge on the organism's own 1,000-step add-one value (percentile within the world's drawn sample)
  LIN-ORACLE  the same learner on the oracle stage count (external diagnostic: do the measurements hold the information)

The frozen ladder engine is used unchanged through ie3_mirror_calib (pool_of, ordered) and ie3_ladder (measure,
diverse, is_reference, useful). Labels are read from a finished stage B directory; no new label is bought here.

Usage: python examples/ie3_mirror_gate.py OUT --calib results/ie3-mirror-calib1-2026-12-05 --first 30 --first2 40 --worlds 8 [--workers 16]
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
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT, LABEL_B, RIDGE = 12000, '1000', 1.0
FEATS = ('pct_gain', 'pct_max_gain', 'pct_gain_per_step', 'pct_children', 'pct_targets', 'pct_cost', 'length', 'depth')
key = L.key


def featurise(order):
    """order: the pool under rule 0, each with dl, mx, ap, n, cost, depth and spec or len. Returns one vector per candidate."""
    ln = lambda p: p['len'] if 'len' in p else len(p['spec'])
    cols = {'dl': [p['dl'] for p in order], 'mx': [p['mx'] for p in order], 'ps': [p['dl'] / ln(p) for p in order], 'ap': [p['ap'] for p in order],
            'n': [p['n'] for p in order], 'cost': [p['cost'] for p in order]}
    srt = {k: sorted(v) for k, v in cols.items()}; N = max(1, len(order))
    pct = lambda k, v: (bisect.bisect_left(srt[k], v) + bisect.bisect_right(srt[k], v)) / (2 * N)
    return [[pct('dl', cols['dl'][i]), pct('mx', cols['mx'][i]), pct('ps', cols['ps'][i]), pct('ap', cols['ap'][i]), pct('n', cols['n'][i]),
             pct('cost', cols['cost'][i]), ln(p) / 4.0, p['depth'] / 4.0] for i, p in enumerate(order)]


def ridge(X, y, lam=RIDGE):
    """Least squares with an intercept and an L2 penalty on the other weights; plain Gaussian elimination."""
    Xb = [[1.0] + list(r) for r in X]; d = len(Xb[0])
    A = [[sum(r[i] * r[j] for r in Xb) + (lam if i == j and i > 0 else 0.0) for j in range(d)] for i in range(d)]
    b = [sum(r[i] * t for r, t in zip(Xb, y)) for i in range(d)]
    for i in range(d):
        p = max(range(i, d), key=lambda r: abs(A[r][i])); A[i], A[p] = A[p], A[i]; b[i], b[p] = b[p], b[i]
        for r in range(i + 1, d):
            f = A[r][i] / A[i][i]; b[r] -= f * b[i]
            for c in range(i, d): A[r][c] -= f * A[i][c]
    w = [0.0] * d
    for i in range(d - 1, -1, -1): w[i] = (b[i] - sum(A[i][c] * w[c] for c in range(i + 1, d))) / A[i][i]
    return w


def pool1(a):
    w, base, order = C.first_pool(a); return w, [{k: p[k] for k in ('dl', 'mx', 'ap', 'n', 'cost', 'depth', 'len')} for p in order]


def lineage(a):
    w, batch, arm, wt = a; pulsar.profile(pulsar.dev_default()); b = BT // 3
    lib = []; spent = {e['name']: 0 for e in batch}; ref = {e['name']: None for e in batch}; kept = []; stage = []
    for r in (1, 2, 3):
        per_env = {}
        for e in batch:
            n = e['name']; cands, rep = L.measure(e, lib, b, False); per_env[n] = cands; target = R.bits(e['zs'][:R.N_ACQ])
            for c in cands:
                if ref[n] is None and c['dl'] == target and L.is_reference(e, c['spec']): ref[n] = spent[n] + c['cost']
            spent[n] += rep['used']
        if r == 3: break
        order = C.ordered(C.pool_of(per_env), 'DL0', None); X = featurise(order)
        sc = [wt[0] + sum(x * v for x, v in zip(row, wt[1:])) for row in X]
        stones = L.diverse([order[i]['spec'] for i in sorted(range(len(order)), key=lambda i: (-sc[i], i))], L.M, lib)
        kept.append(stones); stage.append([sum(L.useful(e, s) for e in batch) for s in stones])        # external diagnostic, after the choice
        have = {key(x) for x in lib}; lib = lib + [x for x in R.macros(stones) if key(x) not in have]
    return w, arm, {'reached': sorted(n for n in ref if ref[n] is not None), 'kept_text': [[B.text(s) for s in rd] for rd in kept], 'kept_stage_counts': stage,
                    'steps': sum(spent.values()), 'weights': wt}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--calib', required=True); ap.add_argument('--first', type=int, required=True)
    ap.add_argument('--first2', type=int); ap.add_argument('--worlds', type=int, default=8); ap.add_argument('--workers', type=int, default=16); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile(pulsar.dev_default()); cal = Path(a.calib)
    labels = json.loads((cal / 'labels.json').read_text()); csum = json.loads((cal / 'summary.json').read_text())
    with Pool(a.workers) as pool:
        Ws = []
        for f in [a.first] + ([a.first2] if a.first2 is not None else []):
            Ws += [W for W in pool.map(R.world, range(f, f + 3 * a.worlds)) if W is not None][:a.worlds]
        batches = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}
        pools = dict(pool.map(pool1, [(w, batches[w]) for w in batches], chunksize=1))
        data = {}
        for w in batches:
            X = featurise(pools[w]); rows = labels[str(w)]; T = len(batches[w])
            for r in rows:
                if pools[w][r['rank']]['dl'] != r['dl'] or pools[w][r['rank']]['len'] != r['len']: sys.exit(f'pool of world {w} does not match the stage B labels')
            dr = [r for r in rows if r['drawn']]; vals = sorted(r['label'][LABEL_B] for r in dr)
            pc = lambda v: (bisect.bisect_left(vals, v) + bisect.bisect_right(vals, v)) / (2 * len(vals))
            data[w] = {'own': [(X[r['rank']], pc(r['label'][LABEL_B])) for r in dr], 'oracle': [(X[r['rank']], r['use'] / T) for r in rows]}
        fit = lambda ws, kind: ridge([x for w in ws for x, _ in data[w][kind]], [y for w in ws for _, y in data[w][kind]])
        jobs = []
        for w in batches:
            others = [v for v in batches if v != w] or [w]                    # a single world (smoke test only) is fitted on itself
            jobs += [(w, batches[w], 'LIN-OWN', fit(others, 'own')), (w, batches[w], 'LIN-ORACLE', fit(others, 'oracle'))]
        res = pool.map(lineage, jobs, chunksize=1)
    R_ = {(w, arm): u for w, arm, u in res}; b1 = csum['B1_by_world']; per = {}
    for w in batches:
        per[str(w)] = {'targets': len(batches[w]), 'DL0': b1[str(w)]['DL0'], 'PERSTEP': b1[str(w)]['PERSTEP'], 'SHORTEST': b1[str(w)]['SHORTEST'],
                       **{arm: len(R_[w, arm]['reached']) for arm in ('LIN-OWN', 'LIN-ORACLE')},
                       **{arm + '_round1_stage_stones': sum(c * 2 >= len(batches[w]) for c in R_[w, arm]['kept_stage_counts'][0]) for arm in ('LIN-OWN', 'LIN-ORACLE')},
                       **{arm + '_kept': R_[w, arm]['kept_text'] for arm in ('LIN-OWN', 'LIN-ORACLE')}}
    tot = {arm: sum(p[arm] for p in per.values()) for arm in ('DL0', 'PERSTEP', 'SHORTEST', 'LIN-OWN', 'LIN-ORACLE')}
    vs = lambda arm: {'above': sum(p[arm] > p['SHORTEST'] for p in per.values()), 'below': sum(p[arm] < p['SHORTEST'] for p in per.values())}
    T = sum(p['targets'] for p in per.values()); full = len(per) == 16 and T == 114
    lab_steps = sum(int(LABEL_B) * p['targets'] * sum(1 for r in labels[w] if r['drawn']) for w, p in per.items())
    one = sum(R_[w, 'LIN-OWN']['steps'] for w in batches)
    summ = {'status': 'MIRROR-0 stage C gate: deterministic counts; development', 'worlds': list(per), 'targets': T, 'reached': tot, 'HIND_from_census': 108 if full else None,
            'vs_SHORTEST_by_world': {arm: vs(arm) for arm in ('LIN-OWN', 'LIN-ORACLE', 'DL0')},
            'round1_stage_stones_of': 3 * len(per), 'round1_stage_stones': {arm: sum(p[arm + '_round1_stage_stones'] for p in per.values()) for arm in ('LIN-OWN', 'LIN-ORACLE')},
            'C1_info_holds': (tot['LIN-ORACLE'] >= 73 and vs('LIN-ORACLE')['above'] > vs('LIN-ORACLE')['below']) if full else None,
            'C1_own_holds': (tot['LIN-OWN'] >= 63 and vs('LIN-OWN')['above'] >= vs('LIN-OWN')['below']) if full else None,
            'features': ['intercept'] + list(FEATS), 'weights_all_worlds': {k: [round(x, 4) for x in fit(list(batches), k)] for k in ('own', 'oracle')},
            'label_steps_1000_drawn': lab_steps, 'one_lineage_steps_all_worlds': one, 'label_cost_in_lineages': round(lab_steps / max(1, one), 2),
            'per_world': per, 'stamp': pulsar.stamp(a.first, BT)}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'lineages.json').write_text(json.dumps({f'{w}:{arm}': u for (w, arm), u in R_.items()}))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('per_world', 'stamp')}))
    for w, p in per.items(): print(w, {k: v for k, v in p.items() if not k.endswith('_kept')})


if __name__ == '__main__':
    main()
