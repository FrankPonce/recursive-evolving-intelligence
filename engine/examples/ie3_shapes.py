"""REACH-1A, reach part (docs/INVENTION_ENGINE.md sections 16.1 and 16.4): do moves with refitted parameters (shapes)
add reach over exact stored moves on environments that were NOT built for reuse? Deterministic counts; development.

Environments: the 24 of IE-2's test phase with a constructible true encoding. 20 are independent draws of the
procedural generator (families A and B, depth 4); 4 are the human-authored EH2 environments (bits, runs, perm, grid).
Nothing links them by design. Libraries come from recorded data, results/ie2-2026-12-04/mechanisms.json:
    genuine     the 7 representations IE-2's organism adopted by its probe rule (phase 2)
    unmet       7 true codings of generated environments it never met (IE-2's unrelated control)
    random      7 random candidates of matched depth (IE-2's random control)

Arms (one construction per environment and arm, cost recorded; reach at budget b is cost <= b):
    NONE          no library (also run to BIG)
    EXACT         genuine adoptions as exact moves (REACH-0's mechanism)
    SHAPE         genuine adoptions as shape moves: parameters refitted where the move is used
    SHAPE-UNMET   shapes of the unmet codings
    SHAPE-RAND    shapes of the random candidates
    SHAPE-HAND    shapes of the human-authored encodings (for a human-authored target: of the other three)
    EXACT<-s, SHAPE<-s   human-authored targets only: the single encoding of another human-authored environment s as
                  the whole library (the chain bits -> grid is one cell of this table)

Endpoint here: REFERENCE RECOVERY, the true encoding constructed (a diagnostic: the reference is never available to
the constructor). Functional utility (adoption by the probe rule, unseen tasks) is the next step, for every arm.
Raw values: 100 seeded draws per environment (40 used for construction, 60 to tell candidates apart).

  python examples/ie3_shapes.py results/ie2-2026-12-04 OUT [--workers 12]
"""
import argparse
import hashlib
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
import eh2_envs as V  # noqa: E402
import eh2a1_build as B  # noqa: E402
import ie_envs as IEV  # noqa: E402
import ie3_reach as R  # noqa: E402

HUMAN = ('bits', 'runs', 'perm', 'grid')                 # R.HAND holds their encodings in this order
N = R.N_ACQ + R.N_EXTRA
READ_AT = 4000                                            # the budget of the reading fixed in 16.1


def _seed(name): return int(hashlib.md5(('reach1a:' + name).encode()).hexdigest()[:12], 16)


def generated(spec):
    """Raw values and latents of a recorded generated environment: seeded latent draws inside the coding's domain."""
    r = random.Random(_seed(spec['name'])); lat = IEV._latent(spec['kind'], spec['n']); C = spec['coding']; xs = []; zs = []
    for _ in range(20000):
        if len(xs) == N: break
        z = lat(r)
        if not B.in_domain(C, z): continue
        x = B.encode(C, z)
        if IEV._bounded(x): xs.append(x); zs.append(z)
    ok = len(xs) == N and all(dump(B.encode(R.inverse(C), x)) == dump(z) for x, z in zip(xs, zs))
    return {'name': spec['name'], 'xs': xs, 'zs': zs, 'reference': R.inverse(C), 'reference_ok': ok, 'depth': len(C)}


def human(name):
    raw, E, _, _ = V.ENVS[name]; r = random.Random(_seed(name)); xs = [raw(r) for _ in range(N)]; zs = [E(x) for x in xs]
    ref = R.HAND[HUMAN.index(name)]
    try: ok = all(dump(B.encode(ref, x)) == dump(z) for x, z in zip(xs, zs))
    except V.Undecodable: ok = False
    return {'name': name, 'xs': xs, 'zs': zs, 'reference': ref, 'reference_ok': ok, 'depth': len(ref)}


def job(a):
    T, arm, library, shapes, cap = a
    target = R._h('|'.join(dump(z) for z in T['zs']))
    _, rep = R.construct(T['xs'][:R.N_ACQ], T['xs'][R.N_ACQ:], library, cap, target=target, keep=False, shapes=shapes)
    t = rep['target']
    return {'env': T['name'], 'arm': arm, 'cap': cap, 'exact_moves': len(library), 'shape_moves': len(shapes), 'found': t is not None,
            'cost': t and t['cost'], 'moves': t and t['moves'], 'spec': t and B.text(t['spec']), 'steps': t and len(t['spec']),
            'used': rep['used'], 'distinct': rep['distinct'], 'oversize': rep['oversize'], 'shape_attempts': rep['shape_attempts']}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('ie2'); ap.add_argument('out'); ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--only', default=None, help='comma-separated environment names (smoke tests only)')
    ap.add_argument('--top', type=int, default=R.TOP); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite ' + str(out / 'summary.json'))
    pulsar.profile(pulsar.dev_default()); d = Path(a.ie2)
    E = json.loads((d / 'environments.json').read_text()); M = json.loads((d / 'mechanisms.json').read_text())['views']
    specs = {s['name']: s for s in (E['specs'] if isinstance(E['specs'], list) else E['specs'].values())}; G = E['groups']
    groups = {'family A': G['test_A'], 'family B': G['test_B'], 'depth 4': G['test_D'], 'human-authored': list(HUMAN)}
    names = [n for g in groups.values() for n in g]
    if a.only: names = [n for n in names if n in a.only.split(',')]
    T = {n: (human(n) if n in HUMAN else generated(specs[n])) for n in names}
    top = a.top; big = 4 * top; ladder = tuple(b for b in R.LADDER if b <= top)
    arms = {'NONE': ([], []), 'EXACT': (R.macros(M['genuine']), []), 'SHAPE': ([], R.shape_moves(M['genuine'])),
            'SHAPE-UNMET': ([], R.shape_moves(M['unrelated'])), 'SHAPE-RAND': ([], R.shape_moves(M['random']))}
    jobs = [(T[n], 'NONE', [], [], big) for n in names]
    for n in names:
        for arm, (lib, sh) in arms.items():
            if arm != 'NONE': jobs.append((T[n], arm, lib, sh, top))
        others = [R.HAND[i] for i, h in enumerate(HUMAN) if h != n]
        jobs.append((T[n], 'SHAPE-HAND', [], R.shape_moves(others), top))
        if n in HUMAN:
            for s in HUMAN:
                if s == n: continue
                one = [R.HAND[HUMAN.index(s)]]
                jobs.append((T[n], f'EXACT<-{s}', R.macros(one), [], top)); jobs.append((T[n], f'SHAPE<-{s}', [], R.shape_moves(one), top))
    with Pool(a.workers) as pool: rows = pool.map(job, sorted(jobs, key=lambda j: -j[4]), chunksize=1)
    by = {(r['env'], r['arm']): r for r in rows}; main_arms = list(arms) + ['SHAPE-HAND']
    hit = lambda n, arm, b: bool(by[n, arm]['found'] and by[n, arm]['cost'] <= b)
    summ = {'reach': {}, 'by_group': {}, 'cost': {}}
    for arm in main_arms:
        summ['reach'][arm] = {'of': len(names), **{str(b): sum(hit(n, arm, b) for n in names) for b in ladder},
                              'moves_in_library': by[names[0], arm]['exact_moves'] + by[names[0], arm]['shape_moves']}
        summ['by_group'][arm] = {g: {str(b): sum(hit(n, arm, b) for n in ns if n in T) for b in (1000, READ_AT, top) if b <= top} for g, ns in groups.items()}
    summ['reach']['NONE'][str(big)] = sum(hit(n, 'NONE', big) for n in names)
    for n in names:
        summ['cost'][n] = {'reference_depth': T[n]['depth'], **{arm: by[n, arm]['cost'] for arm in main_arms},
                           'moves': {arm: by[n, arm]['moves'] for arm in main_arms if by[n, arm]['found']}}
    at = lambda arm: {n for n in names if hit(n, arm, READ_AT)}
    gained, lost = sorted(at('SHAPE') - at('EXACT')), sorted(at('EXACT') - at('SHAPE'))
    cheaper = lambda arm: sorted(n for n in names if by[n, arm]['found'] and (not by[n, 'NONE']['found'] or by[n, arm]['cost'] < by[n, 'NONE']['cost']))
    summ['readings'] = {
        'budget': READ_AT,
        '1_shapes_over_exact': {'gained': gained, 'lost': lost, 'rule': 'at least 3 gained and at most 2 lost', 'supported': len(gained) >= 3 and len(lost) <= 2},
        '2_random_shapes_near_none': {'SHAPE-RAND': len(at('SHAPE-RAND')), 'NONE': len(at('NONE')), 'rule': 'within 1',
                                      'holds': abs(len(at('SHAPE-RAND')) - len(at('NONE'))) <= 1},
        'shapes_over_none': {'gained': sorted(at('SHAPE') - at('NONE')), 'lost': sorted(at('NONE') - at('SHAPE'))},
        'exact_over_none': {'gained': sorted(at('EXACT') - at('NONE')), 'lost': sorted(at('NONE') - at('EXACT'))},
        'reached_more_cheaply_than_none': {arm: cheaper(arm) for arm in main_arms if arm != 'NONE'}}
    summ['human_chains'] = {n: {'NONE': {k: by[n, 'NONE'][k] for k in ('found', 'cost', 'moves')},
                                **{arm: {k: by[n, arm][k] for k in ('found', 'cost', 'moves', 'spec')} for (m, arm) in by if m == n and '<-' in arm}}
                            for n in names if n in HUMAN}
    (out / 'rows.json').write_text(json.dumps(rows, indent=1))
    (out / 'summary.json').write_text(json.dumps({
        'status': 'REACH-1A reach (reference recovery); deterministic counts on recorded development environments; development only',
        'ie2': str(a.ie2), 'environments': len(names), 'groups': {g: [n for n in ns if n in T] for g, ns in groups.items()}, 'ladder': list(ladder), 'top': top, 'big': big,
        'reference_constructible_by_primitives': {n: T[n]['reference_ok'] for n in names},
        'libraries': {k: [B.text(s) for s in v] for k, v in M.items()}, 'summary': summ, 'stamp': pulsar.stamp(4242, top)}, indent=1))
    for arm in main_arms: print(f'{arm:<12}', json.dumps(summ['reach'][arm]))
    print(json.dumps(summ['readings'], indent=1)); print(json.dumps(summ['human_chains'], indent=1))


if __name__ == '__main__':
    main()
