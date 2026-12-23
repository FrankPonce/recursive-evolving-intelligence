"""Invention Engine: PROCEDURAL development environments (docs/INVENTION_ENGINE.md). Development material only.

An environment is generated from a seed, never hand-picked:
  latent family   a small space of integer lists that the base DSL handles well (three seeded families)
  hidden coding   a seeded random composition C of the A1 structural primitives (examples/eh2a1_build.py), applied to
                  latent values: raw x = encode(C, z). The environment's true E is C's decoder, its D is C's encoder.
  tasks           f = D o g o E for latent programs g from the engine's own enumerator (examples/eh2_pool.py)

The selector never sees C, the latent family, or `reachable_depth` (the depth of the shallowest constructed candidate
that equals the true E on raw draws; None = not constructible from the raw side, a natural "nothing to find" case).
Known limitation: environments and candidates come from the same primitive grammar, so success here says nothing
about independently authored environments.
"""
import random

from exnihilo.cosmos import dump
import eh2_envs as V
import eh2a1_build as B

DEPTHS = (1, 2, 2, 3, 3)          # seeded draw of the hidden coding's depth


def _latent(kind, n):
    if kind == 'ints': return lambda r: [r.randrange(8) for _ in range(r.randint(3, 8))]
    if kind == 'bits': return lambda r: [r.randrange(2) for _ in range(n)]
    if kind == 'low': return lambda r: [r.randrange(4) for _ in range(r.randint(4, 10))]
    if kind == 'incr': return lambda r: sorted(r.sample(range(16), r.randint(3, 8)))
    raise ValueError(kind)


KINDS = ('ints', 'bits', 'low', 'incr')


def _bounded(x): return V._ints(x) and 1 <= len(x) <= 60 and all(abs(a) <= 10 ** 6 for a in x)


def make(seed, k, tries=40, keep=None, tag='', depths=DEPTHS, max_depth=3):
    """Environment number k of a seed -> dict (plain data), or None if no coding qualifies in `tries` attempts.
    keep: optional predicate on a coding (IE-2 primitive families); tag: name suffix; depths, max_depth: coding depths
    to draw from. Defaults reproduce IE-0/IE-1."""
    r = random.Random(seed * 100003 + k); kind = r.choice(KINDS); n = r.randint(8, 12); lat = _latent(kind, n)
    z0 = [lat(r) for _ in range(60)]; z1 = [lat(r) for _ in range(60)]
    cands, _ = B.construct(z0, z1, max_depth=max_depth)
    for _ in range(tries):
        d = r.choice(depths); pool = [c for c in cands if c['depth'] == d and (keep is None or keep(c['spec']))]
        if not pool: continue
        C = r.choice(pool)['spec']
        try: xs = [B.encode(C, z) for z in z0 + z1]
        except V.Undecodable: continue
        if not all(_bounded(x) for x in xs) or len({dump(x) for x in xs}) < 40: continue
        if sum(dump(x) != dump(z) for x, z in zip(xs, z0 + z1)) < 100: continue          # the raw form must differ from the latent
        return {'name': f's{seed}_{k}{tag}', 'kind': kind, 'n': n, 'coding': C, 'coding_text': B.text(C), 'coding_depth': d}
    return None


def install(env):
    """Register a generated environment in eh2_envs.ENVS as (raw generator, E, D, canonical-latent predicate)."""
    C = env['coding']; lat = _latent(env['kind'], env['n'])

    def raw(rng):
        for _ in range(200):
            z = lat(rng)
            if B.in_domain(C, z):
                x = B.encode(C, z)
                if _bounded(x): return x
        raise RuntimeError('no raw value')

    def canon(z):
        try: return B.decode(C, B.encode(C, z)) == z and _bounded(B.encode(C, z))
        except V.Undecodable: return False
    V.ENVS[env['name']] = (raw, lambda x: B.decode(C, x), lambda z: B.encode(C, z), canon)
    return env['name']


def reachable(env, cands, draws):
    """Depth and cid of the shallowest constructed candidate equal to the true E on raw draws (label; never shown)."""
    E = V.ENVS[env][1]; want = [dump(E(x)) for x in draws]
    for c in cands:
        try:
            if all(dump(B.encode(c['spec'], x)) == w for x, w in zip(draws, want)): return {'depth': c['depth'], 'cid': c.get('cid')}
        except V.Undecodable: continue
    return None
