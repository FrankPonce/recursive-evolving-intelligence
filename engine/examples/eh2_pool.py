"""EH2-A task source (pre-run amendment, 2026-12-03): an ENUMERATED behaviour pool instead of rejection sampling.

Why: the rejection sampler in eh2_envs.generate found 7 bits tasks in 600k samples (and 16-17 for perm and grid); the
registered round needs 12 + 24 per environment. Nothing is hand-picked here:

  pool(env)        every latent program the engine's own enumerator reaches in COMPLETE levels 1..4 (count-built
                   element-function pool, accelerated profile; observational equivalence on 12 fixed probe inputs),
                   kept if list-valued, canonical on the probe (E(D(z)) == z) and non-trivial there (>= 3 distinct raw
                   outputs, raw output != input on >= 6 of 12). One program per raw behaviour (lowest level first).
  partition        each behaviour belongs to DEV or REGISTERED by sha256 of its probe signature (1/4 DEV), so smoke
                   tests can never touch a behaviour the registered round may draw.
  draw(...)        seeded, stratified over levels (round robin), without replacement; fails closed on a shortfall.

The enumeration is by completed level, never by a time budget (run() must report the level complete, or we stop).
"""
import hashlib
import random

from exnihilo import pulsar, search
from exnihilo import witnesses as W
from exnihilo.cosmos import dump, execute
from seed_eval import ERR
import eh2_envs as V

PROBE_SEED, MAX_LEVEL, DEV_SHARE = 555, 4, 4


def probe_inputs(env): return V.inputs(env, random.Random(PROBE_SEED), 12)


def raw_behaviour(env, g, xs):
    """Raw outputs D(g(E(x))) if g executes and stays canonical on every x, else None."""
    _, E, D, canon = V.ENVS[env]
    try: zs = [execute(g, E(x), {}) for x in xs]
    except ERR: return None
    if not all(canon(z) for z in zs): return None
    try: return [D(z) for z in zs]
    except ERR: return None


def nontrivial(xs, ys, need):
    return len({dump(y) for y in ys}) >= 3 and sum(dump(x) != dump(y) for x, y in zip(xs, ys)) >= need


def part(sig): return 'dev' if int(hashlib.sha256(sig.encode()).hexdigest(), 16) % DEV_SHARE == 0 else 'registered'


def pool(env, max_level=MAX_LEVEL):
    """([{program, level, sig, part}], counts). Deterministic for a given engine and substrate."""
    _, E, _, _ = V.ENVS[env]; xs = probe_inputs(env); zs = [E(x) for x in xs]; old = pulsar.profile(); pulsar.profile('accelerated')
    try:
        with W.substrate():
            e = search.Enumerator({'t': {'train': zs, 'probe': zs}})
            done = e.run(10 ** 9, max_level=max_level)
            if done != max_level: raise RuntimeError(f'{env}: enumeration stopped at level {done} of {max_level}')
            out, seen = [], set(); c = {'enumerated': 0, 'list_valued': 0, 'canonical': 0, 'nontrivial': 0}
            for lvl in range(1, max_level + 1):
                for q, k in e.levels['t'].get(lvl, []):
                    c['enumerated'] += 1
                    if k != 'list': continue
                    c['list_valued'] += 1; ys = raw_behaviour(env, q, xs)
                    if ys is None: continue
                    c['canonical'] += 1
                    if not nontrivial(xs, ys, 6): continue
                    c['nontrivial'] += 1; sig = dump(ys)
                    if sig in seen: continue
                    seen.add(sig); out.append({'program': q, 'level': lvl, 'sig': sig, 'part': part(sig)})
    finally: pulsar.profile(old)
    c['distinct_behaviours'] = len(out)
    for p in ('dev', 'registered'):
        c[p] = {str(l): sum(1 for o in out if o['part'] == p and o['level'] == l) for l in range(1, max_level + 1)}
    return out, c


def draw(env, entries, n, seed, tag, exclude=()):
    """n tasks from `entries` (seeded; round robin over levels; no replacement), skipping signatures in `exclude`.
    A program is rejected if 5 input draws never give a canonical, non-trivial task. Fails closed if fewer than n."""
    rng = random.Random(seed); by = {}; rep = {'requested': n, 'available': 0, 'excluded': 0, 'rejected_on_inputs': 0}
    for o in entries:
        if o['sig'] in exclude: rep['excluded'] += 1; continue
        by.setdefault(o['level'], []).append(o); rep['available'] += 1
    for l in by: rng.shuffle(by[l])
    tasks, levels = [], sorted(by)
    with W.substrate():
        while len(tasks) < n and any(by[l] for l in levels):
            for l in levels:
                if len(tasks) == n or not by[l]: continue
                o = by[l].pop(); made = None
                for _ in range(5):
                    xs = V.inputs(env, rng, 16); ys = raw_behaviour(env, o['program'], xs)
                    if ys is not None and nontrivial(xs, ys, 8): made = (xs, ys); break
                if made is None: rep['rejected_on_inputs'] += 1; continue
                cs = [{'input': x, 'output': y} for x, y in zip(*made)]
                tasks.append({'id': f'{env}:{tag}{len(tasks)}', 'env': env, 'latent_reference': o['program'], 'level': l, 'sig': o['sig'],
                              'cases': cs[:8], 'hidden': cs[8:]})
    rep['made'] = len(tasks); rep['by_level'] = {str(l): sum(1 for t in tasks if t['level'] == l) for l in levels}
    if len(tasks) < n: raise RuntimeError(f'{env}/{tag}: only {len(tasks)} of {n} tasks; refusing to continue ({rep})')
    return tasks, rep
