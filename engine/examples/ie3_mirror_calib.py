"""MIRROR-0 stage B: calibration on development worlds (design: docs/INVENTION_ENGINE.md section 22.3, fixed first).

B1  lineages under trivial hand rules (SHORTEST, PER-STEP, RANDOM) beside the frozen rule (DL0), same budget.
B2  own add-one value (the organism-computable label) for a sample of first-round candidates, rejected ones
    included; its agreement with the oracle stage label is an external diagnostic only.

The frozen ladder engine (ie3_ladder: measure, diverse, is_reference, unit) is used unchanged. The DL0 lineage must
equal ie3_ladder.unit in every world. Resumable: label cells are appended to OUT/table.jsonl and skipped when present;
deterministic counts, so an interrupted run continues to the same table.

Usage: python examples/ie3_mirror_calib.py OUT --first 30 --first2 40 --worlds 8 --census CENSUS_DIR/lineages.json [--workers 16]
       python examples/ie3_mirror_calib.py OUT --analyse
"""
import argparse
import json
import random
import statistics
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2a1_build as B  # noqa: E402
import ie3_ladder as L  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT, CAP, BUDGETS = 12000, 4000, (1000, 2000, 4000)
ARMS = ('DL0', 'SHORTEST', 'PERSTEP', 'RANDOM')
key = L.key


def seed(w, arm='DL'): return 7919 * w + 31 * BT + sum(map(ord, arm))


def pool_of(per_env):
    """The candidate pool of one selection with the measurements a rule may read (no reference enters)."""
    pool = {}
    for cands in per_env.values():
        for c in cands:
            if len(c['spec']) < 2: continue
            p = pool.setdefault(key(c['spec']), {'spec': c['spec'], 'dl': 0, 'mx': 0, 'ap': 0, 'n': 0, 'cost': c['cost'], 'depth': c['depth']})
            g = max(0, c['gain']); p['dl'] += g; p['mx'] = max(p['mx'], g); p['ap'] += c['kids']; p['n'] += 1; p['cost'] = min(p['cost'], c['cost'])
    return pool


def ordered(pool, arm, rng):
    ps = list(pool.values()); k = lambda p: key(p['spec'])
    if arm == 'DL0': return sorted(ps, key=lambda p: (-p['dl'], len(p['spec']), k(p)))          # as ie3_ladder.select
    if arm == 'SHORTEST': return sorted(ps, key=lambda p: (len(p['spec']), -p['dl'], k(p)))
    if arm == 'PERSTEP': return sorted(ps, key=lambda p: (-p['dl'] / len(p['spec']), len(p['spec']), k(p)))
    if arm == 'RANDOM': ks = sorted(pool); rng.shuffle(ks); return [pool[x] for x in ks]
    raise ValueError(arm)


def frozen(a):
    w, batch = a; pulsar.profile(pulsar.dev_default()); u = L.unit((batch, 'DL', BT, seed(w), None))
    return w, {'kept': [[s['spec'] for s in rd] for rd in u['kept']], 'reached': sorted(r['env'] for r in u['rows'] if r['reached'])}


def lineage(a):
    w, batch, arm = a; pulsar.profile(pulsar.dev_default()); b = BT // 3; rng = random.Random(seed(w, arm))
    lib = []; spent = {e['name']: 0 for e in batch}; ref = {e['name']: None for e in batch}; kept = []
    for r in (1, 2, 3):
        per_env = {}
        for e in batch:
            n = e['name']; cands, rep = L.measure(e, lib, b, False); per_env[n] = cands; target = R.bits(e['zs'][:R.N_ACQ])
            for c in cands:
                if ref[n] is None and c['dl'] == target and L.is_reference(e, c['spec']): ref[n] = spent[n] + c['cost']
            spent[n] += rep['used']
        if r == 3: break
        stones = L.diverse([p['spec'] for p in ordered(pool_of(per_env), arm, rng)], L.M, lib)
        kept.append(stones); have = {key(x) for x in lib}; lib = lib + [x for x in R.macros(stones) if key(x) not in have]
    return w, arm, {'kept': kept, 'kept_text': [[B.text(s) for s in rd] for rd in kept], 'reached': sorted(n for n in ref if ref[n] is not None),
                    'steps': sum(spent.values())}


def gains(cands): return {str(b): max([c['gain'] for c in cands if c['cost'] <= b] + [0]) for b in BUDGETS}


def first_pool(a):
    """Round 1 of the ladder for one world: the pool, and the best gain per target with no stones."""
    w, batch = a; pulsar.profile(pulsar.dev_default()); per_env = {}; base = {}
    for e in batch: cands, rep = L.measure(e, [], CAP, False); per_env[e['name']] = cands; base[e['name']] = gains(cands)
    pool = pool_of(per_env); order = ordered(pool, 'DL0', None)
    return w, base, [{'spec': p['spec'], 'rank': i, 'dl': p['dl'], 'mx': p['mx'], 'ap': p['ap'], 'n': p['n'], 'cost': p['cost'], 'depth': p['depth'],
                      'len': len(p['spec'])} for i, p in enumerate(order)]


def cell(a):
    env, spec, k = a; pulsar.profile(pulsar.dev_default())
    cands, rep = L.measure(env, R.macros([spec]), CAP, False); target = R.bits(env['zs'][:R.N_ACQ])
    ref = next((c['cost'] for c in cands if c['dl'] == target and L.is_reference(env, c['spec'])), None)
    return {'world': env['world'], 'env': env['name'], 'k': k, 'gain': gains(cands), 'ref_cost': ref, 'used': rep['used']}


def auc(pos, neg):
    if not pos or not neg: return None
    return round(sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg)), 4)


def analyse(out):
    meta = json.loads((out / 'worlds.json').read_text()); tab = {}
    for ln in (out / 'table.jsonl').read_text().splitlines():
        if ln.strip(): c = json.loads(ln); tab[(c['env'], c['k'])] = c
    per = {}; steps = sum(c['used'] for c in tab.values()); missing = 0
    for w, m in meta['b2'].items():
        envs = list(m['base']); T = len(envs); rows = []
        for s in m['sample']:
            k = key(s['spec'])
            if any((n, k) not in tab for n in envs): missing += 1; continue
            lab = {str(b): sum(tab[(n, k)]['gain'][str(b)] - m['base'][n][str(b)] for n in envs) for b in BUDGETS}
            rows.append({**{x: s[x] for x in ('rank', 'dl', 'mx', 'ap', 'n', 'cost', 'depth', 'len', 'use', 'drawn')}, 'text': B.text(s['spec']), 'label': lab,
                         'stage': s['use'] * 2 >= T, 'reaches': sum(tab[(n, k)]['ref_cost'] is not None for n in envs)})
        pos = [r for r in rows if r['stage']]; neg = [r for r in rows if r['drawn'] and not r['stage']]; drawn = [r for r in rows if r['drawn']]
        A = {str(b): auc([r['label'][str(b)] for r in pos], [r['label'][str(b)] for r in neg]) for b in BUDGETS}
        top = lambda f: sum(r['stage'] for r in sorted(drawn, key=f)[:3])
        per[w] = {'targets': T, 'sampled': len(rows), 'stage_candidates': len(pos), 'stage_candidates_in_drawn_sample': sum(r['stage'] for r in drawn),
                  'auc_label': A, 'auc_rule0': auc([r['dl'] for r in pos], [r['dl'] for r in neg]),
                  'auc_shortness': auc([-r['len'] for r in pos], [-r['len'] for r in neg]),
                  'label_positive_share_drawn': round(sum(r['label'][str(CAP)] > 0 for r in drawn) / max(1, len(drawn)), 3),
                  'stage_in_top3_by_label_of_drawn': top(lambda r: (-r['label'][str(CAP)], r['rank'])), 'stage_in_top3_by_rule0_of_drawn': top(lambda r: r['rank']),
                  'rows': rows}
    a4 = [p['auc_label'][str(CAP)] for p in per.values()]; ok = [x for x in a4 if x is not None]
    med = round(statistics.median(ok), 4) if ok else None; n60 = sum(x >= 0.60 for x in ok)
    lin = meta['b1']; arms = {arm: sum(len(lin[w][arm]['reached']) for w in lin) for arm in ARMS}; T = sum(m['targets'] for m in meta['b2'].values())
    one = sum(lin[w]['DL0']['steps'] for w in lin)
    summ = {'status': 'MIRROR-0 stage B calibration: deterministic counts; development', 'worlds': list(meta['b2']), 'targets': T, 'void_worlds': meta['void'],
            'B1_reached': arms, 'B1_by_world': {w: {arm: len(lin[w][arm]['reached']) for arm in ARMS} for w in lin},
            'B1_trivial_rule_at_80pct_of_HIND': max(arms['SHORTEST'], arms['PERSTEP']) >= 86 if T == 114 else None,
            'B2_median_world_auc_4000': med, 'B2_worlds_auc_at_least_0.60': n60, 'B2_worlds_defined': len(ok), 'B2_label_usable': bool(ok) and med >= 0.75 and n60 >= 12,
            'B2_median_auc': {str(b): (lambda xs: round(statistics.median(xs), 4) if xs else None)([p['auc_label'][str(b)] for p in per.values() if p['auc_label'][str(b)] is not None]) for b in BUDGETS},
            'B2_median_auc_rule0': (lambda xs: round(statistics.median(xs), 4) if xs else None)([p['auc_rule0'] for p in per.values() if p['auc_rule0'] is not None]),
            'B2_median_auc_shortness': (lambda xs: round(statistics.median(xs), 4) if xs else None)([p['auc_shortness'] for p in per.values() if p['auc_shortness'] is not None]),
            'cells': len(tab), 'cells_missing_candidates': missing, 'label_steps': steps, 'one_dl_lineage_steps_all_worlds': one,
            'label_cost_in_lineages': round(steps / max(1, one), 2), 'per_world': {w: {k: v for k, v in p.items() if k != 'rows'} for w, p in per.items()},
            'stamp': json.loads((out / 'stamp.json').read_text())}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'labels.json').write_text(json.dumps({w: p['rows'] for w, p in per.items()}))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('per_world', 'stamp', 'B1_by_world')}))
    for w in per: print(w, summ['B1_by_world'][w], {k: v for k, v in summ['per_world'][w].items() if k != 'targets'})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--first', type=int); ap.add_argument('--first2', type=int)
    ap.add_argument('--worlds', type=int, default=8); ap.add_argument('--workers', type=int, default=16); ap.add_argument('--census', action='append', default=[])
    ap.add_argument('--top', type=int, default=40); ap.add_argument('--rand', type=int, default=40); ap.add_argument('--diag', type=int, default=20)
    ap.add_argument('--analyse', action='store_true'); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.analyse: return analyse(out)
    pulsar.profile(pulsar.dev_default()); use = {}
    for f in a.census:                                                   # oracle stage counts from the census: external diagnostic only
        for kk, u in json.loads(Path(f).read_text()).items():
            if kk.endswith(':DL'):
                for c in u['census'][0]['candidates']: use[(int(kk.split(':')[0]), key(c['spec']))] = c['use']
    with Pool(a.workers) as pool:
        Ws = []
        for f in [a.first] + ([a.first2] if a.first2 is not None else []):
            Ws += [W for W in pool.map(R.world, range(f, f + 3 * a.worlds)) if W is not None][:a.worlds]
        batches = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}
        if (out / 'worlds.json').exists(): meta = json.loads((out / 'worlds.json').read_text())
        else:
            fz = dict(pool.map(frozen, [(w, batches[w]) for w in batches], chunksize=1)); lin = {}
            for w, arm, u in pool.map(lineage, [(w, batches[w], arm) for w in batches for arm in ARMS], chunksize=1): lin.setdefault(str(w), {})[arm] = u
            void = [w for w in batches if lin[str(w)]['DL0']['kept'] != fz[w]['kept'] or lin[str(w)]['DL0']['reached'] != fz[w]['reached']]
            b2 = {}
            for w, base, order in pool.map(first_pool, [(w, batches[w]) for w in batches], chunksize=1):
                rng = random.Random(1000 + w); rest = order[a.top:]; drawn = order[:a.top] + rng.sample(rest, min(a.rand, len(rest))); have = {key(p['spec']) for p in drawn}
                extra = sorted([p for p in order if key(p['spec']) not in have and use.get((w, key(p['spec'])), 0) > 0],
                               key=lambda p: (-use[(w, key(p['spec']))], p['rank']))[:a.diag]
                b2[str(w)] = {'targets': len(batches[w]), 'pool': len(order), 'base': base,
                              'sample': [{**p, 'use': use.get((w, key(p['spec'])), 0), 'drawn': i < len(drawn)} for i, p in enumerate(drawn + extra)]}
            meta = {'b1': lin, 'void': void, 'b2': b2}
            (out / 'worlds.json').write_text(json.dumps(meta)); (out / 'stamp.json').write_text(json.dumps(pulsar.stamp(a.first, BT)))
        done = set()
        if (out / 'table.jsonl').exists():
            for ln in (out / 'table.jsonl').read_text().splitlines():
                if ln.strip(): c = json.loads(ln); done.add((c['env'], c['k']))
        jobs = [(e, s['spec'], key(s['spec'])) for w in batches for s in meta['b2'][str(w)]['sample'] for e in batches[w] if (e['name'], key(s['spec'])) not in done]
        print('cells to run', len(jobs), 'done', len(done), flush=True)
        with open(out / 'table.jsonl', 'a') as f:
            for i, c in enumerate(pool.imap_unordered(cell, jobs, chunksize=1)):
                f.write(json.dumps(c) + '\n')
                if i % 200 == 0: f.flush(); print('cells', i, 'of', len(jobs), flush=True)
    analyse(out)


if __name__ == '__main__':
    main()
