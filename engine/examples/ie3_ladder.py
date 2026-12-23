"""REACH-1B core: the self-built ladder (docs/INVENTION_ENGINE.md sections 16.2, 16.4 and 18). Deterministic counts.

The organism never sees generation 1 or 2. It gets a BATCH of hard targets (generation-3 environments) and a total
budget B of step applications per environment, spent in three rounds of B/3. After rounds 1 and 2 it keeps M of the
encodings it constructed as stepping stones; their moves (encoder and decoder) join its constructor. Nothing tells
it which encodings are true or useful: a stone is chosen from the organism's own data by one criterion.

Criteria (arms). A candidate stone is an encoding of two or more steps; evidence is summed over the environments of
the batch in which the same encoding was constructed in that round.
    DL        compression progress: how many bits shorter it makes the data (each integer costs 2 + bit length),
              measured under the better of two fixed coders, plain and delta, so that a stone gets no credit for
              delta coding (shaped on development worlds: the first run kept "true stone, then diff")
    AP        adjacent possible: how many distinct encodings were constructed one move beyond it
    DV        developmental value: for a shortlist (best by DL and by AP), a short construction with the stone as a
              move; the stone is kept for how much further the data can then be compressed than without it.
              The lookahead is charged: it takes LOOK of the round's budget, so the DV arm constructs less.
    RANDOM    M encodings drawn from what was constructed (seeded)
    COMPRESS  generic library learning: the most frequent contiguous sub-sequences of the constructed encodings, by
              (uses - 1) * (length - 1), the rule of exnihilo.knowledge.compress re-implemented for step sequences
    UNREL     the stones the DL arm kept in ANOTHER world's batch, same budget and round
    NONE      no stones: one construction with the whole budget B
    ORACLE    ceiling, not a competitor: the true theme encodings as moves from the start
    +PRE      selective access, minimal form: a move's first step is checked on the values (1 step) before the whole
              move is charged

Endpoints, per environment and budget: the reference encoding constructed within B (reference recovery, a
diagnostic); the organism's OWN CHOICE, the shortest description among everything it constructed, equal to the
reference or not; the number of distinct encodings constructed. Every miss is attributed (oracle diagnostic).

  python examples/ie3_ladder.py OUT --first 30 --worlds 8 [--budgets 3000,6000,12000,24000] [--workers 12]
"""
import argparse
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
import eh2a1_build as B  # noqa: E402
import ie3_reach as R  # noqa: E402

M, LOOK, SHORT = 3, 0.25, 3
STONE_ARMS = ('DL', 'AP', 'DV', 'RANDOM', 'COMPRESS')
key = lambda spec: json.dumps(spec, sort_keys=True)


def batch_env(W, e):
    zs = W['latents']; xs = [B.encode(e['coding'], z) for z in zs]; th = W['themes']; parts = e.get('parts')
    stages = [xs] + ([[B.encode(sum((th[i] for i in parts[:k]), []), z) for z in zs] for k in range(len(parts) - 1, 0, -1)] if parts else []) + [zs]
    return {'name': e['name'], 'world': W['world'], 'xs': xs, 'zs': zs, 'stages': [s[:R.N_ACQ] for s in stages]}


def useful(env, spec):
    """Oracle diagnostic: does this encoding take one true decoding stage of the environment to a later one?"""
    st = env['stages']
    for i in range(len(st) - 1):
        v = R._apply(st[i], spec)
        if v is not None and any(v == st[j] for j in range(i + 1, len(st))): return True
    return False


def measure(env, lib, cap, pre):
    """One construction; every candidate with its cost, the bits it saves and its number of children."""
    xs = env['xs']; cands, rep = R.construct(xs[:R.N_ACQ], xs[R.N_ACQ:], lib, cap, keep=True, measure=True, precheck=pre)
    raw = R.bits_generic(xs[:R.N_ACQ]); ks = {key(c['spec']) for c in cands}; kids = {}
    for c in cands:
        s = c['spec']; c['gain'] = raw - c['dlg']                       # bits saved under the fixed generic coder
        for k in range(len(s) - 1, 0, -1):
            p = key(s[:k])
            if p in ks: kids[p] = kids.get(p, 0) + 1; break
    for c in cands: c['kids'] = kids.get(key(c['spec']), 0)
    return cands, rep


def is_reference(env, spec):
    v = R._apply(env['xs'], spec)
    return v is not None and all(dump(a) == dump(b) for a, b in zip(v, env['zs']))


def diverse(order, m, lib):
    """Greedy top m; a stone is skipped if it or its inverse is already a move, if it is a move the organism already has
    with at most one step before or after it (shaped on development worlds: the second round kept "known stone, then
    diff"), or if it is a prefix or extension of a stone kept in this round."""
    have = {key(x) for x in lib}; out = []
    for s in order:
        if len(out) == m: break
        if key(s) in have or key(R.inverse(s)) in have: continue
        if any(len(s) - len(x) == 1 and (s[:len(x)] == x or s[1:] == x) for x in lib): continue
        if any(s[:len(o)] == o or o[:len(s)] == s for o in out): continue
        out.append(s)
    return out


def select(arm, per_env, lib, envs, cap, pre, rng, charge):
    pool = {}
    for name, cands in per_env.items():
        for c in cands:
            if len(c['spec']) < 2: continue
            p = pool.setdefault(key(c['spec']), {'spec': c['spec'], 'dl': 0, 'ap': 0, 'n': 0})
            p['dl'] += max(0, c['gain']); p['ap'] += c['kids']; p['n'] += 1
    by = lambda f: [p['spec'] for p in sorted(pool.values(), key=lambda p: (-p[f], len(p['spec']), key(p['spec'])))]
    if arm == 'DL': return diverse(by('dl'), M, lib)
    if arm == 'AP': return diverse(by('ap'), M, lib)
    if arm == 'RANDOM':
        ks = sorted(pool); rng.shuffle(ks); return diverse([pool[k]['spec'] for k in ks], M, lib)
    if arm == 'COMPRESS':
        cnt = {}
        for cands in per_env.values():
            for c in cands:
                s = c['spec']
                for g in {key(s[i:i + n]) for n in (2, 3) for i in range(len(s) - n + 1)}: cnt[g] = cnt.get(g, 0) + 1
        order = [json.loads(g) for g, n in sorted(cnt.items(), key=lambda x: (-(x[1] - 1) * (len(json.loads(x[0])) - 1), x[0]))]
        return diverse(order, M, lib)
    if arm == 'DV':
        short = diverse(by('dl'), SHORT, lib); short += [s for s in diverse(by('ap'), SHORT, lib) if key(s) not in {key(x) for x in short}]
        beta = max(20, int(LOOK * cap / (len(short) + 1))); best = lambda cs: max([c['gain'] for c in cs] + [0])
        base = {}; score = {key(s): 0 for s in short}
        for e in envs:
            cs, rep = measure(e, lib, beta, pre); base[e['name']] = best(cs); charge[e['name']] += rep['used']
            for s in short:
                cs, rep = measure(e, lib + R.macros([s]), beta, pre); charge[e['name']] += rep['used']
                score[key(s)] += max(0, best(cs) - base[e['name']])
        order = sorted(short, key=lambda s: (-score[key(s)], -pool[key(s)]['dl'], key(s)))
        return diverse(order, M, lib)
    raise ValueError(arm)


def unit(a):
    """One lineage: a batch, an arm, a total budget. Returns rows per environment and the stones kept."""
    batch, arm, Btot, seed, given = a
    pre = arm.endswith('+PRE'); crit = arm[:-4] if pre else arm; rng = random.Random(seed); b = Btot // 3
    lib = R.macros(given) if crit == 'ORACLE' else []; spent = {e['name']: 0 for e in batch}; seen = {e['name']: {} for e in batch}
    ref = {e['name']: None for e in batch}; kept = []; pooled = set()
    for r in (1, 2, 3):
        cap = int(b * (1 - LOOK)) if (crit == 'DV' and r < 3) else b; per_env = {}
        for e in batch:
            n = e['name']; cands, rep = measure(e, lib, cap, pre); per_env[n] = cands; target = R.bits(e['zs'][:R.N_ACQ])
            for c in cands:
                k = key(c['spec'])
                if k not in seen[n]: seen[n][k] = (c['gain'], len(c['spec']), c['spec'])
                if ref[n] is None and c['dl'] == target and is_reference(e, c['spec']): ref[n] = {'round': r, 'cost': spent[n] + c['cost'], 'moves': c['depth'], 'steps': len(c['spec'])}
            spent[n] += rep['used']
        if r == 3: break
        charge = {e['name']: 0 for e in batch}
        if crit in STONE_ARMS: stones = select(crit, per_env, lib, batch, b, pre, rng, charge)
        elif crit == 'UNREL': stones = list(given[r - 1]) if r - 1 < len(given) else []
        else: stones = []
        for n in spent: spent[n] += charge[n]
        if crit in STONE_ARMS: pooled |= {key(c['spec']) for cs in per_env.values() for c in cs if 2 <= len(c['spec']) <= 4}
        kept.append([{'text': B.text(s), 'spec': s, 'useful_for': [e['name'] for e in batch if useful(e, s)]} for s in stones])
        have = {key(x) for x in lib}; lib = lib + [x for x in R.macros(stones) if key(x) not in have]
    rows = []
    for e in batch:
        n = e['name']; best = max(seen[n].values(), key=lambda v: (v[0], -v[1], key(v[2])), default=None)
        chosen = best[2] if best and best[0] > 0 else []; own = bool(chosen) and is_reference(e, chosen)
        any_kept = any(n in s['useful_for'] for rd in kept for s in rd)
        if ref[n] and own: why = 'reached and chosen'
        elif ref[n]: why = 'reached, not chosen'
        elif crit not in STONE_ARMS and crit != 'UNREL': why = 'not reached'
        elif any_kept: why = 'not reached: a useful stone was kept'
        elif any(useful(e, json.loads(k)) for k in pooled): why = 'not reached: a useful stone was constructed, not kept'
        else: why = 'not reached: no useful stone constructed'
        rows.append({'env': n, 'world': e['world'], 'arm': arm, 'budget': Btot, 'reference': ref[n], 'reached': ref[n] is not None, 'chosen_is_reference': own,
                     'chosen': B.text(chosen) if chosen else '', 'chosen_gain': best[0] if best else 0, 'distinct': len(seen[n]), 'spent': spent[n],
                     'library_moves': len(lib), 'why': why})
    return {'arm': arm, 'budget': Btot, 'batch': a[0][0]['world'] if len({e['world'] for e in batch}) == 1 else 'mixed', 'rows': rows, 'kept': kept}


def none_unit(a):
    """No stones: one construction to the largest budget; reach and own choice at every budget are read from costs."""
    batch, budgets, label = a; rows = []
    for e in batch:
        cands, rep = measure(e, [], max(budgets), False); target = R.bits(e['zs'][:R.N_ACQ])
        ref = next((c for c in cands if c['dl'] == target and is_reference(e, c['spec'])), None)
        for Bt in budgets:
            sub = [c for c in cands if c['cost'] <= Bt]; best = max(sub, key=lambda c: (c['gain'], -len(c['spec']), key(c['spec'])), default=None)
            chosen = best['spec'] if best and best['gain'] > 0 else []; hit = ref is not None and ref['cost'] <= Bt
            rows.append({'env': e['name'], 'world': e['world'], 'arm': 'NONE', 'budget': Bt, 'reached': hit, 'reference': hit and {'cost': ref['cost'], 'moves': ref['depth']},
                         'chosen_is_reference': bool(chosen) and is_reference(e, chosen), 'chosen': B.text(chosen) if chosen else '', 'distinct': len(sub),
                         'spent': min(Bt, rep['used']), 'library_moves': 0, 'why': 'reached' if hit else 'not reached'})
    return {'arm': 'NONE', 'batch': label, 'rows': rows, 'kept': []}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--first', type=int, required=True); ap.add_argument('--worlds', type=int, default=8)
    ap.add_argument('--budgets', default='3000,6000,12000,24000'); ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--arms', default='DL,AP,DV,RANDOM,COMPRESS,ORACLE,DL+PRE'); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile(pulsar.dev_default()); budgets = [int(x) for x in a.budgets.split(',')]; arms = a.arms.split(',')
    with Pool(a.workers) as pool:
        Ws = [W for W in pool.map(R.world, range(a.first, a.first + 3 * a.worlds)) if W is not None][:a.worlds]
        batches = {W['world']: [batch_env(W, e) for e in W['envs'] if e['grp'] == 'g3'] for W in Ws}
        mixed = [batches[W['world']][0] for W in Ws]                      # one generation-3 environment per world: nothing shared
        themes = {W['world']: W['themes'] for W in Ws}; seed = lambda w, arm, Bt: 7919 * (w if isinstance(w, int) else 0) + 31 * Bt + sum(map(ord, arm))
        jobs = [(batches[w], arm, Bt, seed(w, arm, Bt), themes[w] if arm == 'ORACLE' else None) for w in batches for arm in arms for Bt in budgets]
        jobs += [(mixed, arm, Bt, seed('m', arm, Bt), None) for arm in ('DL', 'AP', 'RANDOM') if arm in arms for Bt in budgets]
        res = pool.map(unit, sorted(jobs, key=lambda j: -j[2]), chunksize=1)
        res += pool.map(none_unit, [(batches[w], budgets, w) for w in batches] + [(mixed, budgets, 'mixed')], chunksize=1)
        ws = list(batches); dl = {(u['batch'], u['budget']): u['kept'] for u in res if u['arm'] == 'DL' and u['batch'] != 'mixed'}
        un = [(batches[w], 'UNREL', Bt, 0, [[s['spec'] for s in rd] for rd in dl[ws[(i + 1) % len(ws)], Bt]]) for i, w in enumerate(ws) for Bt in budgets] if 'DL' in arms and len(ws) > 1 else []
        res += pool.map(unit, un, chunksize=1)
    rows = []; kept = []
    for u in res:
        for r in u['rows']: r['batch'] = 'mixed' if u.get('batch') == 'mixed' else 'world'; rows.append(r)
        if u['kept']: kept.append({'arm': u['arm'], 'budget': u['budget'], 'batch': u.get('batch'), 'rounds': [[{'text': s['text'], 'useful_for': len(s['useful_for'])} for s in rd] for rd in u['kept']]})
    summ = {}
    for bt in ('world', 'mixed'):
        rs = [r for r in rows if r['batch'] == bt]; S = summ[bt] = {'reach': {}, 'own_choice': {}, 'ladder_reach': {}, 'ladder_reach_by_world': {}, 'distinct': {}, 'why': {}}
        for arm in sorted({r['arm'] for r in rs}):
            ra = [r for r in rs if r['arm'] == arm]; n = len({r['env'] for r in ra})
            S['reach'][arm] = {'of': n, **{str(Bt): sum(r['reached'] for r in ra if r['budget'] == Bt) for Bt in budgets}}
            S['own_choice'][arm] = {str(Bt): sum(r['chosen_is_reference'] for r in ra if r['budget'] == Bt) for Bt in budgets}
            S['ladder_reach'][arm] = round(sum(r['reached'] for r in ra) / max(1, len(ra)), 4)
            S['ladder_reach_by_world'][arm] = {str(w): round(sum(r['reached'] for r in ra if r['world'] == w) / max(1, sum(1 for r in ra if r['world'] == w)), 4) for w in sorted({r['world'] for r in ra})}
            S['distinct'][arm] = {str(Bt): round(sum(r['distinct'] for r in ra if r['budget'] == Bt) / max(1, n)) for Bt in budgets}
            S['why'][arm] = {}
            for r in ra: S['why'][arm][r['why']] = S['why'][arm].get(r['why'], 0) + 1
    (out / 'rows.json').write_text(json.dumps(rows, indent=1)); (out / 'stones.json').write_text(json.dumps(kept, indent=1))
    (out / 'summary.json').write_text(json.dumps({'status': 'REACH-1B core: deterministic counts; development only', 'worlds': [W['world'] for W in Ws], 'budgets': budgets,
                                                   'stones_per_round': M, 'lookahead_share': LOOK, 'themes': {str(W['world']): W['theme_text'] for W in Ws},
                                                   'summary': summ, 'stamp': pulsar.stamp(a.first, max(budgets))}, indent=1))
    for bt, S in summ.items():
        print('==', bt)
        for arm in S['reach']: print(f'  {arm:<9}', 'reach', S['reach'][arm], '| own choice', S['own_choice'][arm], '| ladder', S['ladder_reach'][arm])


if __name__ == '__main__':
    main()
