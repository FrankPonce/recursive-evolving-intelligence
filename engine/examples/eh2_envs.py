"""EH2 environments: raw forms with a latent representation that is NOT a short program of the base DSL
(design: docs/EVENT_HORIZON.md "EH2"). Each environment has Python E (raw -> latent) and D (latent -> raw) with the
preservation contract D(E(x)) == x, checked on every train and hidden case.

Tasks are f = D o g o E with g a random well-typed base-DSL program of 2-5 nodes over the LATENT inputs (sampled, not
hand-picked), kept only if g's outputs are canonical latents (E(D(z)) == z), so the oracle arm's target E(y) is exactly
reachable by the reference g. Development data only.
"""
import random
from fractions import Fraction

from exnihilo.cosmos import execute, dump, infer, size, redundant
from exnihilo.memory import sham_program
from seed_eval import ERR


class Undecodable(ValueError):
    pass


def _ints(v):
    # Same truth value as `isinstance(v, list) and all(isinstance(a, int) and not isinstance(a, bool) ...)` for every
    # value these environments produce (plain lists and ints); about twice as fast (INVENTION_ENGINE 27.1; tested in
    # tests/test_domain_checks.py). Differs only for subclasses of list or int, which nothing here creates.
    return type(v) is list and all(type(a) is int for a in v)


# ------------------------------------------------------------------------------------------------ sets <-> bit vectors
U = 12


def bits_raw(rng):
    return sorted(rng.sample(range(U), rng.randint(1, 8)))


def bits_E(x): return [1 if i in x else 0 for i in range(U)]


def bits_D(z):
    if not _ints(z) or len(z) > 40: raise Undecodable
    return [i for i, b in enumerate(z) if b != 0]


def bits_canon(z): return _ints(z) and len(z) == U and set(z) <= {0, 1}


# ------------------------------------------------------------------------------------------------------- run-length
def runs_raw(rng):
    out, prev = [], None
    for _ in range(rng.randint(2, 5)):
        v = rng.choice([a for a in range(10) if a != prev]); out += [v] * rng.randint(1, 4); prev = v
    return out


def runs_E(x):
    z = []
    for v in x:
        if z and z[-1][0] == v: z[-1][1] += 1
        else: z.append([v, 1])
    return z


def runs_D(z):
    if not isinstance(z, list) or not all(isinstance(p, list) and len(p) == 2 and _ints(p) for p in z): raise Undecodable
    if any(c < 0 or c > 20 for _, c in z) or sum(c for _, c in z) > 80: raise Undecodable
    return [v for v, c in z for _ in range(c)]


def runs_canon(z):
    try: return runs_E(runs_D(z)) == z and all(c >= 1 for _, c in z)
    except Undecodable: return False


# ---------------------------------------------------------------------------------- polynomial values <-> coefficients
NP = 7  # values p(0..6) determine coefficients of degree <= 6


def poly_raw(rng):
    while True:
        c = [rng.randint(-3, 3) for _ in range(rng.randint(2, 4))]
        if c[-1] != 0: return poly_D(c)


def poly_E(x):
    """Monomial coefficients of the interpolating polynomial through (i, x[i]), trailing zeros trimmed."""
    n = len(x); coef = [Fraction(0)] * n
    for i in range(n):  # Lagrange basis, expanded
        basis = [Fraction(1)]; den = Fraction(1)
        for j in range(n):
            if j == i: continue
            basis = [Fraction(0)] + basis
            for k in range(len(basis) - 1): basis[k] -= j * basis[k + 1]
            den *= (i - j)
        for k in range(n): coef[k] += x[i] * basis[k] / den
    if any(c.denominator != 1 for c in coef): raise Undecodable
    out = [int(c) for c in coef]
    while len(out) > 1 and out[-1] == 0: out.pop()
    return out


def poly_D(z):
    if not _ints(z) or not 1 <= len(z) <= NP or any(abs(c) > 10 ** 4 for c in z): raise Undecodable
    return [sum(c * i ** k for k, c in enumerate(z)) for i in range(NP)]


def poly_canon(z):
    try: return poly_E(poly_D(z)) == z
    except Undecodable: return False


# ------------------------------------------------------------------------------------- permutations <-> inverse table
def perm_raw(rng):
    n = rng.randint(4, 8); p = list(range(n)); rng.shuffle(p); return p


def _inv(z):
    if not _ints(z) or sorted(z) != list(range(len(z))): raise Undecodable
    out = [0] * len(z)
    for i, v in enumerate(z): out[v] = i
    return out


perm_E = _inv
perm_D = _inv


def perm_canon(z):
    try: _inv(z); return True
    except Undecodable: return False


# ---------------------------------------------------------------------------------- flattened grids <-> coordinates
G = 4


def grid_raw(rng):
    k = rng.randint(2, 7); cells = set(rng.sample(range(G * G), k)); return [1 if i in cells else 0 for i in range(G * G)]


def grid_E(x): return [[i // G, i % G] for i, b in enumerate(x) if b]


def grid_D(z):
    if not isinstance(z, list) or not all(isinstance(p, list) and len(p) == 2 and _ints(p) and 0 <= p[0] < G and 0 <= p[1] < G for p in z):
        raise Undecodable
    s = {r * G + c for r, c in z}; return [1 if i in s else 0 for i in range(G * G)]


def grid_canon(z):
    try: return grid_E(grid_D(z)) == z
    except Undecodable: return False


ENVS = {
    'bits': (bits_raw, bits_E, bits_D, bits_canon),
    'runs': (runs_raw, runs_E, runs_D, runs_canon),
    'poly': (poly_raw, poly_E, poly_D, poly_canon),
    'perm': (perm_raw, perm_E, perm_D, perm_canon),
    'grid': (grid_raw, grid_E, grid_D, grid_canon),
}


def inputs(env, rng, n):
    raw = ENVS[env][0]; out, seen = [], set()
    for _ in range(50 * n):
        x = raw(rng)
        if dump(x) not in seen: seen.add(dump(x)); out.append(x)
        if len(out) == n: break
    return out


def latent_outputs(env, g, xs):
    _, E, D, canon = ENVS[env]
    try:
        zs = [execute(g, E(x), {}) for x in xs]
    except ERR + (Undecodable,): return None
    if not all(canon(z) for z in zs): return None
    return zs


def sample_latent(rng, sizes=(2, 3, 4, 5)):
    """A random well-typed list->list program: a base-operator program (sham_program), and with probability 1/2 an
    h_map / h_filter whose element function is itself a random number program, composed before or after it."""
    g = sham_program(rng, 'list', rng.choice(sizes), attempts=20)
    if g is None or rng.random() < 0.5: return g
    from exnihilo.cosmos import substitute, IDENT
    if rng.random() < 0.6: hof = ['h_map', sham_program(rng, 'number', rng.choice([2, 3]), attempts=20), IDENT]
    else: hof = ['h_filter', ['d_even', sham_program(rng, 'number', rng.choice([1, 2]), attempts=20)], IDENT]
    if None in hof or hof[1] == ['d_even', None]: return g
    small = sham_program(rng, 'list', rng.choice([1, 2]), attempts=20) if rng.random() < 0.7 else IDENT
    small = small or IDENT
    return substitute(hof, small) if rng.random() < 0.5 else substitute(small, hof)


def generate(env, n_tasks, seed, sizes=(2, 3, 4, 5), attempts=200000):
    """n_tasks tasks with distinct behaviour; raw outputs differ from inputs on >= half the cases and take >= 3 values."""
    _, E, D, _ = ENVS[env]; rng = random.Random(seed); tasks, sigs = [], set(); tried = 0
    probe = inputs(env, random.Random(seed + 1), 12)
    while len(tasks) < n_tasks and tried < attempts:
        tried += 1
        g = sample_latent(rng, sizes)
        if g is None or redundant(g) or size(g) > 7: continue
        try:
            if infer(g, 'list', {}) != 'list': continue
        except ERR: continue
        xs = inputs(env, rng, 16); zs = latent_outputs(env, g, xs)
        if zs is None: continue
        ys = [D(z) for z in zs]
        if len({dump(y) for y in ys}) < 3 or sum(dump(y) != dump(x) for x, y in zip(xs, ys)) < 8: continue
        pz = latent_outputs(env, g, probe)  # behavioural identity on a fixed probe set
        if pz is None: continue
        sig = dump([D(z) for z in pz])
        if sig in sigs: continue
        sigs.add(sig)
        cases = [{'input': x, 'output': y} for x, y in zip(xs, ys)]
        for c in cases: assert D(E(c['input'])) == c['input'] and D(E(c['output'])) == c['output']  # preservation
        tasks.append({'id': f'{env}{len(tasks)}', 'env': env, 'latent_reference': g, 'g_size': size(g),
                      'cases': cases[:8], 'hidden': cases[8:]})
    return tasks, tried
