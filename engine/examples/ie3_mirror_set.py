"""MIRROR-0, from stones to sets (design: docs/INVENTION_ENGINE.md section 22.12, fixed first). Development worlds.

A  coverage intervention (external diagnostic; hidden themes): libraries of three stones holding 3, 2, 1 or 0 true
   themes with matched fillers, one construction of 6,000 steps per target.
B  set-level selection read from compositions already in the pool (no extra construction): SET-GREEDY, SET-BEST,
   DIVERSE-SHORT, each run as a full ladder lineage with the frozen engine.

Both are taught baseline techniques. The frozen ladder engine is used unchanged (measure, diverse, is_reference).

Usage: python examples/ie3_mirror_set.py OUT --first 30 --first2 40 --worlds 8 [--workers 16]
"""
import argparse
import itertools
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2a1_build as B  # noqa: E402
import ie3_ladder as L  # noqa: E402
import ie3_mirror_calib as C  # noqa: E402
import ie3_mirror_followup as F  # noqa: E402
import ie3_reach as R  # noqa: E402
from exnihilo import pulsar  # noqa: E402

BT, CAP_A, SHORT_N, BEST_N = 12000, 6000, 30, 20
ARMS = ('SET-GREEDY', 'SET-BEST', 'DIVERSE-SHORT')
key = L.key


def set_entries(cands, piece, lens):
    """For one target: {frozenset of short-list indices: best gain} over candidates that are concatenations of pieces.
    piece: key of a program -> short-list index, or -1 for a stone already kept."""
    out = {}
    for c in cands:
        g = c['gain']; s = c['spec']
        if g <= 0: continue
        ways = {0: {frozenset()}}
        for pos in range(len(s)):
            if pos not in ways: continue
            for ln in lens:
                if pos + ln > len(s): continue
                i = piece.get(key(s[pos:pos + ln]))
                if i is None: continue
                for fs in ways[pos]:
                    nf = fs if i < 0 else fs | {i}
                    if len(nf) <= L.M: ways.setdefault(pos + ln, set()).add(nf)
        for fs in ways.get(len(s), ()):
            if g > out.get(fs, 0): out[fs] = g
    return out


def lineage(a):
    w, batch, arm, themes = a; pulsar.profile(pulsar.dev_default()); b = BT // 3
    lib = []; spent = {e['name']: 0 for e in batch}; ref = {e['name']: None for e in batch}; kept = []; evals = 0; cpu = 0.0; chosen_v = []
    for r in (1, 2, 3):
        per_env = {}
        for e in batch:
            n = e['name']; cands, rep = L.measure(e, lib, b, False); per_env[n] = cands; target = R.bits(e['zs'][:R.N_ACQ])
            for c in cands:
                if ref[n] is None and c['dl'] == target and L.is_reference(e, c['spec']): ref[n] = spent[n] + c['cost']
            spent[n] += rep['used']
        if r == 3: break
        t0 = time.process_time(); short = C.ordered(C.pool_of(per_env), 'SHORTEST', None); SL = [p['spec'] for p in short[:SHORT_N]]
        if arm == 'DIVERSE-SHORT':
            sig = {}
            for n, cands in per_env.items():
                for c in cands:
                    if c['gain'] > 0: sig.setdefault(key(c['spec']), set()).add(n)
            seen = set(); first = []
            for p in short:
                s = frozenset(sig.get(key(p['spec']), ()))
                if s in seen: continue
                seen.add(s); first.append(p['spec'])
            order = first
        else:
            piece = {key(s): i for i, s in enumerate(SL)}
            for st in [x for rd in kept for x in rd]: piece.setdefault(key(st), -1)
            lens = sorted({len(json.loads(k)) for k in piece}); ent = [set_entries(cands, piece, lens) for cands in per_env.values()]
            def V(S):
                return sum(max([g for fs, g in e.items() if fs <= S] + [0]) for e in ent)
            if arm == 'SET-GREEDY':
                S = frozenset()
                for _ in range(L.M):
                    best = max((i for i in range(len(SL)) if i not in S), key=lambda i: (V(S | {i}), -i), default=None); evals += len(SL) - len(S)
                    if best is None: break
                    S = S | {best}
                pick = sorted(S)
            else:
                combos = list(itertools.combinations(range(min(BEST_N, len(SL))), L.M)); evals += len(combos)
                pick = list(max(combos, key=lambda cb: (V(frozenset(cb)), [-i for i in cb]))) if combos else []
            chosen_v.append(V(frozenset(pick))); order = [SL[i] for i in pick] + [p['spec'] for p in short]
        cpu += time.process_time() - t0
        stones = L.diverse(order, L.M, lib); kept.append(stones); have = {key(x) for x in lib}; lib = lib + [x for x in R.macros(stones) if key(x) not in have]
    return w, arm, {'reached': sorted(n for n in ref if ref[n] is not None), 'kept': kept, 'kept_text': [[B.text(s) for s in rd] for rd in kept],
                    'themes_covered': [F.covered(kept[0], themes), F.covered(kept[0] + kept[1], themes)], 'set_evaluations': evals, 'selection_cpu_s': round(cpu, 2),
                    'chosen_set_value': chosen_v, 'steps': sum(spent.values())}


def cell(a):
    env, specs, tag = a; pulsar.profile(pulsar.dev_default())
    cands, rep = L.measure(env, R.macros(specs), CAP_A, False); target = R.bits(env['zs'][:R.N_ACQ])
    cost = next((c['cost'] for c in cands if c['dl'] == target and L.is_reference(env, c['spec'])), None)
    return env['world'], env['name'], tag, cost, rep['used']


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--first', type=int, required=True); ap.add_argument('--first2', type=int)
    ap.add_argument('--worlds', type=int, default=8); ap.add_argument('--workers', type=int, default=16); ap.add_argument('--calib'); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile(pulsar.dev_default())
    with Pool(a.workers) as pool:
        Ws = []
        for f in [a.first] + ([a.first2] if a.first2 is not None else []):
            Ws += [W for W in pool.map(R.world, range(f, f + 3 * a.worlds)) if W is not None][:a.worlds]
        batches = {W['world']: [L.batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}; themes = {W['world']: W['themes'] for W in Ws}
        pools = dict(pool.map(F.pool1, [(w, batches[w]) for w in batches], chunksize=1))
        libs = {}; jobs = []
        for w in batches:
            th = themes[w]; tk = {key(t) for t in th} | {key(R.inverse(t)) for t in th}; rng = random.Random(5000 + w)
            fill = [p['spec'] for p in pools[w] if p['len'] == 2 and p['dl'] > 0 and key(p['spec']) not in tk]
            ls = [('T3', list(th)), ('E', [])]
            for d in range(len(th)):
                for j in range(2): ls.append((f'T2-drop{d}-{j}', [t for i, t in enumerate(th) if i != d] + rng.sample(fill, 1)))
            for k in range(len(th)):
                for j in range(2): ls.append((f'T1-keep{k}-{j}', [th[k]] + rng.sample(fill, 2)))
            for j in range(2): ls.append((f'T0-{j}', rng.sample(fill, 3)))
            libs[str(w)] = {tag: [B.text(s) for s in sp] for tag, sp in ls}
            jobs += [(e, sp, tag) for tag, sp in ls for e in batches[w]]
        resB = pool.map(lineage, [(w, batches[w], arm, themes[w]) for w in batches for arm in ARMS], chunksize=1)
        print('lineages done', flush=True)
        resA = list(pool.imap_unordered(cell, jobs, chunksize=1))
    # A
    A = {}
    for w, name, tag, cost, used in resA: A.setdefault(str(w), {}).setdefault(tag, []).append(cost is not None)
    grp = lambda tag: tag.split('-')[0]; perA = {}
    for w, d in A.items():
        g = {}
        for tag, v in d.items(): g.setdefault(grp(tag), []).append(sum(v) / len(v))
        perA[w] = {'targets': len(d['T3']), **{k: round(sum(v) / len(v), 4) for k, v in g.items()},
                   'T2_by_dropped_theme': {i: round(sum(sum(d[f'T2-drop{i}-{j}']) for j in range(2)) / (2 * len(d['T3'])), 4) for i in range(3) if f'T2-drop{i}-0' in d}}
    T = sum(p['targets'] for p in perA.values()); pooled = lambda k: round(sum(p[k] * p['targets'] for p in perA.values()) / T, 4)
    KI = {'pooled_share_reached': {k: pooled(k) for k in ('T3', 'T2', 'T1', 'T0', 'E')}, 'T3_minus_T2': round(pooled('T3') - pooled('T2'), 4),
          'worlds_T3_above_T2': sum(p['T3'] > p['T2'] for p in perA.values()), 'steps': sum(u for *_, u in resA)}
    full = len(perA) == 16 and T == 114
    KI['KI_holds'] = (KI['T3_minus_T2'] >= 0.25 and KI['worlds_T3_above_T2'] >= 12) if full else None
    # B
    R_ = {(w, arm): u for w, arm, u in resB}; b1 = json.loads((Path(a.calib) / 'summary.json').read_text())['B1_by_world'] if a.calib else {}
    perB = {}
    for w in batches:
        perB[str(w)] = {'targets': len(batches[w]), 'SHORTEST': b1.get(str(w), {}).get('SHORTEST'), 'DL0': b1.get(str(w), {}).get('DL0'),
                        **{arm: {'reach': len(R_[w, arm]['reached']), 'themes_covered': R_[w, arm]['themes_covered'], 'kept': R_[w, arm]['kept_text'],
                                 'set_evaluations': R_[w, arm]['set_evaluations'], 'selection_cpu_s': R_[w, arm]['selection_cpu_s']} for arm in ARMS}}
    tot = {arm: sum(p[arm]['reach'] for p in perB.values()) for arm in ARMS}
    vs = lambda arm: {'above': sum(p[arm]['reach'] > p['SHORTEST'] for p in perB.values()), 'below': sum(p[arm]['reach'] < p['SHORTEST'] for p in perB.values())} if a.calib else None
    best = max(('SET-GREEDY', 'SET-BEST'), key=lambda x: tot[x])
    SB = {'reached': tot, 'vs_SHORTEST_by_world': {arm: vs(arm) for arm in ARMS}, 'better_set_arm': best,
          'themes_covered_after_round2': {arm: sum(p[arm]['themes_covered'][1] for p in perB.values()) for arm in ARMS},
          'set_evaluations': {arm: sum(p[arm]['set_evaluations'] for p in perB.values()) for arm in ARMS},
          'selection_cpu_s': {arm: round(sum(p[arm]['selection_cpu_s'] for p in perB.values()), 1) for arm in ARMS},
          'SB1_holds': (tot[best] >= 73 and vs(best)['above'] > vs(best)['below']) if (full and a.calib) else None}
    summ = {'status': 'MIRROR-0 from stones to sets: deterministic counts; development', 'worlds': list(perB), 'targets': T, 'A_coverage_intervention': KI,
            'B_set_selection': SB, 'A_per_world': perA, 'A_libraries': libs, 'B_per_world': perB, 'stamp': pulsar.stamp(a.first, BT)}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps({'A': KI, 'B': SB}))
    for w in perB: print(w, perA[w], {arm: (perB[w][arm]['reach'], perB[w][arm]['themes_covered'][1]) for arm in ARMS}, 'SHORTEST', perB[w]['SHORTEST'])


if __name__ == '__main__':
    main()
