"""GRAVITY-0: what is one stone worth? (docs/INVENTION_ENGINE.md section 20; design fixed before this file existed.)

For each world: the stones the frozen ladder's DL arm keeps at 12,000 steps; for every sub-library of them and every
target, one construction of CAP steps. From that exact table: a reference value (targets reached; uses the hidden
reference, diagnostic) and an own value (best description-length gain; what the organism can see), each at several
budgets; per stone Shapley, add-one and leave-one-out values and pairwise interactions; per library possession,
accessibility loss and retention gap; the cost of the instrument; a sampled estimate against the exact one.
Deterministic counts. The ladder engine is used unchanged.

  python examples/ie3_gravity.py OUT --first 40 --worlds 8 [--cap 12000] [--workers 16]
  python examples/ie3_gravity.py OUT --analyse            recompute the readings from OUT/table.jsonl
"""
import argparse
import itertools
import json
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ie3_ladder as L  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT = 12000                                   # the ladder budget whose DL stones are valued
BUDGETS = (1000, 2000, 4000, 8000, 12000)
PRIMARY, SECOND = 4000, 12000


def lineage(a):
    w, batch = a; pulsar.profile(pulsar.dev_default())
    u = L.unit((batch, 'DL', BT, 7919 * w + 31 * BT + sum(map(ord, 'DL')), None))
    return w, [{'text': s['text'], 'spec': s['spec'], 'useful_for': s['useful_for'], 'round': r + 1} for r, rd in enumerate(u['kept']) for s in rd], u['rows']


def oracle(a):
    """The reference library (the world's true theme inverses) in one construction: cost per target."""
    env, themes, cap = a; pulsar.profile(pulsar.dev_default())
    cands, rep = L.measure(env, R.macros(themes), cap, False); target = R.bits(env['zs'][:R.N_ACQ])
    ref = next((c for c in cands if c['dl'] == target and L.is_reference(env, c['spec'])), None)
    return env['world'], env['name'], ref['cost'] if ref else None


def cell(a):
    env, specs, mask, cap = a; pulsar.profile(pulsar.dev_default()); t = time.process_time()
    lib = R.macros([s for i, s in enumerate(specs) if mask >> i & 1])
    cands, rep = L.measure(env, lib, cap, False); target = R.bits(env['zs'][:R.N_ACQ])
    ref = next((c for c in cands if c['dl'] == target and L.is_reference(env, c['spec'])), None)
    gain = {str(b): max([c['gain'] for c in cands if c['cost'] <= b] + [0]) for b in BUDGETS}
    return {'world': env['world'], 'env': env['name'], 'mask': mask, 'ref_cost': ref['cost'] if ref else None, 'gain': gain, 'used': rep['used'],
            'cpu': round(time.process_time() - t, 3)}


def shapley(n, v):
    """Exact Shapley values of n players for v: dict mask -> value."""
    phi = [0.0] * n; f = math.factorial
    for i in range(n):
        for mask in range(1 << n):
            if mask >> i & 1: continue
            s = bin(mask).count('1'); phi[i] += f(s) * f(n - s - 1) / f(n) * (v[mask | 1 << i] - v[mask])
    return phi


def auc(pos, neg):
    if not pos or not neg: return None
    return round(sum((p > q) + 0.5 * (p == q) for p in pos for q in neg) / (len(pos) * len(neg)), 4)


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i]); r = [0.0] * len(xs); i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]: j += 1
        for k in range(i, j + 1): r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(a, b):
    n = len(a)
    if n < 3: return None
    ma, mb = sum(a) / n, sum(b) / n; sa = sum((x - ma) ** 2 for x in a); sb = sum((y - mb) ** 2 for y in b)
    return None if sa == 0 or sb == 0 else round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sa * sb), 4)


def analyse(out):
    meta = json.loads((out / 'worlds.json').read_text()); cells = [json.loads(ln) for ln in (out / 'table.jsonl').read_text().splitlines() if ln.strip()]
    by = {}
    for c in cells: by.setdefault(c['world'], {}).setdefault(c['mask'], []).append(c)
    stones_out = []; libs = {}; cost = {'steps': 0, 'cpu': 0.0, 'cells': len(cells)}
    for c in cells: cost['steps'] += c['used']; cost['cpu'] += c['cpu']
    for ws, m in meta.items():
        w = int(ws); st = m['stones']; n = len(st); full = (1 << n) - 1; T = by[w]; targets = len(T[0])
        vref = {b: {mk: sum(1 for c in cs if c['ref_cost'] is not None and c['ref_cost'] <= b) for mk, cs in T.items()} for b in BUDGETS}
        vown = {b: {mk: sum(c['gain'][str(b)] for c in cs) for mk, cs in T.items()} for b in BUDGETS}
        libs[ws] = {'targets': targets, 'stones': n}
        for b in (PRIMARY, SECOND):
            poss = max(vref[b].values()); orc = sum(1 for v in m['oracle_cost'].values() if v is not None and v <= b)
            best = max((mk for mk in vref[b] if vref[b][mk] == poss), key=lambda mk: -bin(mk).count('1'))
            libs[ws][str(b)] = {'empty': vref[b][0], 'full': vref[b][full], 'possession': poss, 'accessibility_loss': poss - vref[b][full], 'oracle': orc,
                                'retention_gap': orc - poss, 'smallest_best_sublibrary': [st[i]['text'] for i in range(n) if best >> i & 1]}
        rng = random.Random(1000 + w)
        for b in (PRIMARY, SECOND):
            pr = shapley(n, vref[b]); po = shapley(n, vown[b])
            for i, s in enumerate(st):
                e = next((x for x in stones_out if x['world'] == w and x['i'] == i), None)
                if e is None:
                    e = {'world': w, 'i': i, 'text': s['text'], 'round': s['round'], 'true_stage_for': len(s['useful_for']),
                         'extended_by_later_stone': any(t['round'] > s['round'] and (t['spec'][:len(s['spec'])] == s['spec'] or t['spec'][-len(s['spec']):] == s['spec']) for t in st)}
                    stones_out.append(e)
                others = [j for j in range(n) if j != i]; samp = []
                for _ in range(8):
                    mk = sum(1 << j for j in others if rng.random() < 0.5); samp.append(vref[b][mk | 1 << i] - vref[b][mk])
                e[str(b)] = {'shapley_ref': round(pr[i], 4), 'shapley_own': round(po[i], 2), 'add_one_ref': vref[b][1 << i] - vref[b][0], 'leave_one_out_ref': vref[b][full] - vref[b][full & ~(1 << i)],
                             'add_one_own': vown[b][1 << i] - vown[b][0], 'sampled_ref': round(sum(samp) / len(samp), 4)}
        libs[ws]['pair_interactions_ref_12000'] = {f'{i}+{j}': vref[SECOND][1 << i | 1 << j] - vref[SECOND][1 << i] - vref[SECOND][1 << j] + vref[SECOND][0] for i, j in itertools.combinations(range(n), 2)
                                                   if vref[SECOND][1 << i | 1 << j] - vref[SECOND][1 << i] - vref[SECOND][1 << j] + vref[SECOND][0] != 0}
    def read(b):
        k = str(b); true = [e for e in stones_out if e['true_stage_for'] > 0]; none = [e for e in stones_out if e['true_stage_for'] == 0]
        rr, ro = [], []
        for w in {e['world'] for e in stones_out}:
            es = [e for e in stones_out if e['world'] == w]; rr += ranks([e[k]['shapley_ref'] for e in es]); ro += ranks([e[k]['shapley_own'] for e in es])
        pos = [e for e in stones_out if e[k]['shapley_ref'] > 1e-9]
        return {'stones': len(stones_out), 'true_stage_stones': len(true), 'other_stones': len(none),
                'G1_auc_ref_shapley_true_vs_other': auc([e[k]['shapley_ref'] for e in true], [e[k]['shapley_ref'] for e in none]),
                'G1_mean_ref_shapley_other': round(sum(e[k]['shapley_ref'] for e in none) / max(1, len(none)), 4),
                'G1_mean_ref_shapley_true': round(sum(e[k]['shapley_ref'] for e in true) / max(1, len(true)), 4),
                'G2_spearman_own_vs_ref_within_world_ranks': pearson(rr, ro),
                'G2_auc_own_shapley_true_vs_other': auc([e[k]['shapley_own'] for e in true], [e[k]['shapley_own'] for e in none]),
                'G3_positive_ref_shapley': len(pos), 'G3_of_which_add_one_zero': sum(1 for e in pos if e[k]['add_one_ref'] == 0),
                'G3_of_which_leave_one_out_zero': sum(1 for e in pos if e[k]['leave_one_out_ref'] == 0),
                'G4': {f: sum(libs[w][k][f] for w in libs) for f in ('empty', 'full', 'possession', 'accessibility_loss', 'oracle', 'retention_gap')} | {'targets': sum(libs[w]['targets'] for w in libs)},
                'G5_round1_extended': {'extended_mean_ref_shapley': round(sum(e[k]['shapley_ref'] for e in stones_out if e['round'] == 1 and e['extended_by_later_stone']) / max(1, sum(1 for e in stones_out if e['round'] == 1 and e['extended_by_later_stone'])), 4),
                                       'not_extended_mean_ref_shapley': round(sum(e[k]['shapley_ref'] for e in stones_out if e['round'] == 1 and not e['extended_by_later_stone']) / max(1, sum(1 for e in stones_out if e['round'] == 1 and not e['extended_by_later_stone'])), 4),
                                       'n_extended': sum(1 for e in stones_out if e['round'] == 1 and e['extended_by_later_stone']), 'n_round1': sum(1 for e in stones_out if e['round'] == 1)},
                'G6_sampled_vs_exact_pearson': pearson([e[k]['sampled_ref'] for e in stones_out], [e[k]['shapley_ref'] for e in stones_out])}
    lineage_steps = sum(libs[w]['targets'] for w in libs) * BT
    res = {'status': 'GRAVITY-0: deterministic counts; development', 'worlds': [int(w) for w in meta], 'cap': meta[next(iter(meta))]['cap'],
           'readings': {str(PRIMARY): read(PRIMARY), str(SECOND): read(SECOND)},
           'G6_cost': {'cells': cost['cells'], 'steps': cost['steps'], 'cpu_seconds': round(cost['cpu']), 'one_dl_lineage_steps': lineage_steps, 'ratio_to_lineage': round(cost['steps'] / max(1, lineage_steps), 1)},
           'libraries': libs, 'stamp': json.loads((out / 'stamp.json').read_text())}
    (out / 'summary.json').write_text(json.dumps(res, indent=1)); (out / 'stones.json').write_text(json.dumps(stones_out, indent=1))
    print(json.dumps({'readings': res['readings'], 'G6_cost': res['G6_cost']}, indent=1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--first', type=int); ap.add_argument('--worlds', type=int, default=8)
    ap.add_argument('--cap', type=int, default=12000); ap.add_argument('--workers', type=int, default=16); ap.add_argument('--analyse', action='store_true'); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.analyse: return analyse(out)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile(pulsar.dev_default())
    with Pool(a.workers) as pool:
        Ws = [W for W in pool.map(R.world, range(a.first, a.first + 3 * a.worlds)) if W is not None][:a.worlds]
        batches = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}; themes = {W['world']: W['themes'] for W in Ws}
        lin = pool.map(lineage, [(w, batches[w]) for w in batches], chunksize=1)
        orc = {}
        for w, name, c in pool.map(oracle, [(e, themes[w], a.cap) for w in batches for e in batches[w]], chunksize=1): orc.setdefault(w, {})[name] = c
        meta = {str(w): {'stones': st, 'ladder_rows': rows, 'oracle_cost': orc[w], 'themes': next(W['theme_text'] for W in Ws if W['world'] == w), 'cap': a.cap} for w, st, rows in lin}
        (out / 'worlds.json').write_text(json.dumps(meta, indent=1)); (out / 'stamp.json').write_text(json.dumps(pulsar.stamp(a.first, a.cap)))
        done = set()
        if (out / 'table.jsonl').exists():
            for ln in (out / 'table.jsonl').read_text().splitlines():
                if ln.strip(): c = json.loads(ln); done.add((c['env'], c['mask']))
        jobs = [(e, [s['spec'] for s in st], mk, a.cap) for w, st, _ in lin for e in batches[w] for mk in range(1 << len(st)) if (e['name'], mk) not in done]
        jobs.sort(key=lambda j: -bin(j[2]).count('1'))
        with open(out / 'table.jsonl', 'a') as f:
            for i, c in enumerate(pool.imap_unordered(cell, jobs, chunksize=1)):
                f.write(json.dumps(c) + '\n')
                if i % 200 == 0: f.flush(); print('cells', i, 'of', len(jobs), flush=True)
    analyse(out)


if __name__ == '__main__':
    main()
