"""EH2-A0 infrastructure: selecting a representation from a SUPPLIED library (design: docs/EVENT_HORIZON.md "EH2-A",
committed at 3f16a88; amendments of 2026-12-03 in the same file). Selection, not invention.

  Rep            a candidate E/D pair with a public declared domain and provenance
  library        the A0 library; candidates get opaque ids (c00, c01, ...) so a selector cannot read names
  validate       independent and adversarial round trips; rejects information loss, collisions and wrong domains
  dispatcher     compatibility-only baseline (declared domain and specificity; no task-performance feedback)
  decide         the selection rule on a utility table (pure and deterministic)
  deploy         30 % protected raw search, then encode -> solve -> decode with the given representation(s)

The selector never receives environment identity, latent reference programs or the family labels of candidates.
"""
import math
import random
import time

from exnihilo import witnesses as W
from exnihilo.cosmos import dump, execute
from exnihilo.genesis import Genesis
from seed_eval import ERR
import eh2_envs as V
from eh2_oracle import conv_E, conv_D, rand_coder

ADOPT_MARGIN = 2      # design: adopt only if the top candidate beats raw by >= 2 acquisition tasks
RAW_FRACTION = 0.3    # design: protected raw share of the deployment budget
PROBE = (0.5, 2.0)    # design: successive halving budgets (seconds per task)
KEEP = 0.2            # design: share of candidates promoted to the second probe


class Rep:
    def __init__(self, name, E, D, domain, domain_text, family, provenance='supplied', ancestry=None):
        self.name, self.E, self.D, self.domain, self.domain_text = name, E, D, domain, domain_text
        self.family, self.provenance, self.ancestry, self.cid = family, provenance, ancestry, None

    def public(self):
        """What a selector may see: no name, no family."""
        return {'cid': self.cid, 'domain': self.domain_text, 'provenance': self.provenance, 'ancestry': self.ancestry}


# ------------------------------------------------------------------------------------------- declared (public) domains
def dom_any(x): return isinstance(x, list)
def dom_ints(x): return V._ints(x)
def dom_ints1(x): return V._ints(x) and len(x) >= 1
def dom_bits(x): return V._ints(x) and x == sorted(set(x)) and all(0 <= v < V.U for v in x)
def dom_perm(x): return V._ints(x) and sorted(x) == list(range(len(x)))
def dom_grid(x): return V._ints(x) and len(x) == V.G * V.G and set(x) <= {0, 1}
def dom_runs(x):
    """Explicit: integer lists of length <= 80 whose runs are <= 20 long (no call to E or D)."""
    if not V._ints(x) or len(x) > 80: return False
    run = 0
    for i, v in enumerate(x):
        run = run + 1 if i and x[i - 1] == v else 1
        if run > 20: return False
    return True


def poly_coefficients(x):
    """Monomial coefficients from forward differences (independent of eh2_envs.poly_E), or None if not integral.
    Integral monomial coefficients <=> every k-th forward difference at 0 is divisible by k!."""
    d, newton, f = list(x), [], 1
    for k in range(len(x)):
        if k: f *= k
        if d[0] % f: return None
        newton.append(d[0] // f); d = [b - a for a, b in zip(d, d[1:])]
    coef = [0] * len(x); basis = [1]  # falling factorial x(x-1)...(x-k+1), expanded
    for k, a in enumerate(newton):
        for j, b in enumerate(basis): coef[j] += a * b
        nxt = [0] * (len(basis) + 1)
        for j, b in enumerate(basis): nxt[j + 1] += b; nxt[j] -= k * b
        basis = nxt
    return coef


def dom_poly(x):
    """Explicit: 7 integers with integral monomial coefficients, each within +-10**4 (the decoder's bound)."""
    if not V._ints(x) or len(x) != V.NP: return False
    c = poly_coefficients(x); return c is not None and all(abs(a) <= 10 ** 4 for a in c)


def sortperm_E(x):
    if not V._ints(x): raise V.Undecodable
    idx = sorted(range(len(x)), key=lambda i: (x[i], i)); return [[x[i] for i in idx], idx]


def sortperm_D(z):
    if not (isinstance(z, list) and len(z) == 2 and V._ints(z[0]) and V._ints(z[1]) and len(z[0]) == len(z[1])): raise V.Undecodable
    if sorted(z[1]) != list(range(len(z[1]))): raise V.Undecodable
    out = [0] * len(z[0])
    for v, i in zip(*z): out[i] = v
    return out


def _rev(x):
    if not isinstance(x, list): raise V.Undecodable
    return x[::-1]


ORACLE_DOMAINS = {'bits': (dom_bits, 'sorted distinct integers in 0..11'), 'runs': (dom_runs, 'integer lists of length <= 80 with runs <= 20'),
                  'poly': (dom_poly, '7 integers whose k-th forward differences at 0 are divisible by k!, monomial coefficients within +-10**4'),
                  'perm': (dom_perm, 'permutations of 0..n-1'), 'grid': (dom_grid, '16 binary integers')}


def library(seed=0):
    """The A0 library. Amendment (Astra, 2026-12-03): besides the 5 generic random distractors there are 5 DECOYS, each
    a random scramble declared on exactly the domain of one oracle pair, so compatibility cannot identify the oracle."""
    reps = []
    for env, (dom, text) in ORACLE_DOMAINS.items():
        _, E, D, _ = V.ENVS[env]; reps.append(Rep(f'oracle:{env}', E, D, dom, text, 'oracle'))
    reps.append(Rep('identity', lambda x: x, lambda z: z, dom_any, 'lists', 'identity'))
    reps.append(Rep('conv:delta', conv_E, conv_D, dom_ints1, 'non-empty integer lists', 'conventional'))
    reps.append(Rep('conv:reverse', _rev, _rev, dom_any, 'lists', 'conventional'))
    reps.append(Rep('conv:sortperm', sortperm_E, sortperm_D, dom_ints, 'integer lists', 'conventional'))
    for i in range(5):
        E, D = rand_coder(9001 + i); reps.append(Rep(f'random:{i}', E, D, dom_ints, 'integer lists', 'random'))
    for i, (env, (dom, text)) in enumerate(ORACLE_DOMAINS.items()):
        E, D = rand_coder(7001 + i); reps.append(Rep(f'decoy:{env}', E, D, dom, text, 'decoy'))
    order = list(range(len(reps))); random.Random(seed).shuffle(order)
    for k, i in enumerate(order): reps[i].cid = f'c{k:02d}'
    return sorted(reps, key=lambda r: r.cid)


def labels(lib): return {r.cid: {'name': r.name, 'family': r.family} for r in lib}


# -------------------------------------------------------------------------------------------------------- validation
ADVERSARIAL = [[], [0], [5], [0, 0], [1, 1, 1], [11], [12], [-1], [3, 1, 2], [2, 0, 1], list(range(12)), [0] * 16, [1] * 16,
               [0, 1] * 8, [10 ** 6], [-(10 ** 6), 7], list(range(40)), [7] * 40, [1.5], [[1]], [0, 1, 4, 9, 16, 25, 36],
               [1, 2, 4, 8, 16, 32, 65]]


def round_trip(rep, x):
    """'ok' | 'rejected' (outside the declared domain) | 'error' (declared but E/D fails) | 'loss' (D(E(x)) != x)."""
    if not rep.domain(x): return 'rejected', None
    try: z = rep.E(x); dump(z); x2 = rep.D(z)
    except ERR: return 'error', None
    return ('ok', z) if dump(x2) == dump(x) else ('loss', z)


MIN_OK = 20            # amendment: a candidate needs this many accepted round trips among the draws


def validate(rep, draws, adversarial=ADVERSARIAL, min_ok=MIN_OK):
    """Empirical evidence only (no certified reversibility). A candidate is rejected if any input inside its declared
    domain fails the round trip, errors, or collides with another input; or if nothing drawn is inside the domain."""
    t0 = time.process_time(); c = {'ok': 0, 'rejected': 0, 'error': 0, 'loss': 0}; seen = {}; collisions = 0; dl = []
    for x in draws:
        s, z = round_trip(rep, x); c[s] += 1
        if z is not None:
            k = dump(z)
            if seen.setdefault(k, dump(x)) != dump(x): collisions += 1
            if isinstance(z, list): dl.append(len(z) - len(x))
    adv = {'ok': 0, 'rejected': 0, 'error': 0, 'loss': 0}
    for x in adversarial: adv[round_trip(rep, x)[0]] += 1
    t1 = time.perf_counter(); n = 0
    for x in draws[:50]:
        if round_trip(rep, x)[0] == 'ok': n += 1
    conv = (time.perf_counter() - t1) / max(n, 1)
    reason = None
    if c['ok'] + c['error'] + c['loss'] == 0: reason = 'no drawn input lies in the declared domain'
    elif c['error'] or adv['error']: reason = 'declared domain contains inputs the pair cannot convert'
    elif c['loss'] or adv['loss']: reason = 'information loss: D(E(x)) != x inside the declared domain'
    elif collisions: reason = 'collision: two inputs share an encoding'
    elif c['ok'] < min_ok: reason = f"insufficient in-domain evidence: {c['ok']} accepted round trips of {len(draws)} draws (need {min_ok})"
    return {'valid': reason is None, 'reason': reason, 'draws': len(draws), 'out_of_domain': c['rejected'], 'in_domain': c['ok'] + c['error'] + c['loss'],
            'round_trips_ok': c['ok'], 'errors': c['error'], 'losses': c['loss'], 'collisions': collisions,
            'adversarial': adv, 'length_change_min_max': [min(dl), max(dl)] if dl else None,
            'conversion_seconds_per_case': round(conv, 7), 'validation_cpu_seconds': round(time.process_time() - t0, 4),
            'evidence': 'empirical (sampled and adversarial inputs); not certified'}


def admissible(rep, task):
    """Public compatibility on a task's visible cases: inputs and outputs inside the declared domain and round-tripping."""
    return all(round_trip(rep, v)[0] == 'ok' for c in task['cases'] for v in (c['input'], c['output']))


# -------------------------------------------------------------------------------------------------------- dispatcher
def reference_sample(n=2000, seed=4242):
    r = random.Random(seed); return [[r.randrange(16) for _ in range(r.randint(1, 16))] for _ in range(n)]


def specificity(rep, ref):
    """Share of generic integer lists the declared domain accepts (lower = more specific). Public information only."""
    return sum(1 for x in ref if rep.domain(x)) / len(ref)


def dispatch(lib, tasks, ref=None):
    """Type-and-domain dispatcher (Astra's control): the most specific candidate compatible with every acquisition
    task. Uses declared domains and round trips on visible cases; never runs a reasoning task. Ties -> lowest cid."""
    ref = ref or reference_sample()
    ok = [r for r in lib if all(admissible(r, t) for t in tasks)]
    ranked = sorted(ok, key=lambda r: (specificity(r, ref), r.cid))
    best = ranked[0] if ranked else None
    tied = [r.cid for r in ranked if specificity(r, ref) == specificity(best, ref)] if best else []
    return {'compatible': [r.cid for r in ok], 'chosen': best.cid if best else None, 'tied_at_best_specificity': tied}


# ------------------------------------------------------------------------------------------------- selection (pure)
def strip(task, k):
    """What acquisition may see of a task: visible cases and held-back cases of an ACQUISITION task, an opaque id."""
    return {'id': f't{k:02d}', 'cases': task['cases'], 'hidden': task['hidden']}


def promote(table, raw_solved, keep=KEEP):
    """Candidates promoted to the second probe: the top ceil(keep * n), at least 2 (ties by time, then cid)."""
    r = rank(table, raw_solved); return [cid for cid, _ in r[:max(2, math.ceil(keep * len(r)))]]


def rank(table, raw_solved):
    """Utility = acquisition tasks validly solved on held-back cases minus raw search's; then mean seconds; then
    conversion cost; then cid. Deterministic for a given table."""
    rows = [(cid, len(v['solved']) - len(raw_solved), v.get('mean_seconds', 0.0), v.get('conversion', 0.0)) for cid, v in table.items()]
    rows.sort(key=lambda a: (-a[1], a[2], a[3], a[0]))
    return [(cid, u) for cid, u, _, _ in rows]


def decide(table, raw_solved, margin=ADOPT_MARGIN):
    r = rank(table, raw_solved)
    if not r: return {'adopted': None, 'reason': 'no admissible validated candidate'}
    cid, u = r[0]
    if u < margin: return {'adopted': None, 'utility': u, 'best': cid, 'reason': f'best utility {u} < margin {margin}: keep raw search'}
    return {'adopted': cid, 'utility': u, 'reason': f'utility {u} >= margin {margin} over raw on acquisition tasks'}


# -------------------------------------------------------------------------------------------------------- deployment
LATE_TOLERANCE = 0.01  # an answer later than (1 + this) * budget is counted as no answer


def warm():
    """Build the engine's one-time element-function pool for the CURRENT operator set before a clock starts (the engine
    itself treats it as a substrate cost outside the budget). Cached per process and operator set; returns seconds."""
    from exnihilo import search
    t0 = time.perf_counter()
    with W.substrate(): search.Enumerator({'t': {'train': [[0, 1]], 'probe': [[0, 1]]}}).run(0.0)
    return time.perf_counter() - t0


def reason_raw(org, cases, secs):
    """Raw Genesis search inside `secs`, loading the organism included."""
    t0 = time.perf_counter()
    if secs <= 0: return None
    g = Genesis.load(org); left = secs - (time.perf_counter() - t0)
    if left <= 0: return None
    return g.reason({'cases': cases}, seconds=left, policy='scheduled', plan='P20-50-30', selector='sel1gi')


def raw_fn(p):
    def f(x):
        with W.substrate(): return execute(p, x, {})
    return f


def coded(org, task, rep, secs):
    """Search g on (E(x), E(y)) inside `secs` (conversion included); return the raw-level function D o g o E, or None."""
    t0 = time.perf_counter()
    try: cases = [{'input': rep.E(c['input']), 'output': rep.E(c['output'])} for c in task['cases']]
    except ERR: return None
    gp = reason_raw(org, cases, secs - (time.perf_counter() - t0))
    if gp is None: return None

    def fn(x):
        with W.substrate(): return rep.D(execute(gp, rep.E(x), {}))
    return fn


def deploy(org, task, reps, T, raw_fraction=RAW_FRACTION):
    """The one deployment path of every representation arm, under ONE outer deadline T that covers compatibility
    checks, loading, conversion, search and fallback.
      no usable representation -> raw search with whatever remains of T
      otherwise                -> raw search until raw_fraction * T; then the usable representations IN THE GIVEN ORDER,
                                  each getting an equal share of the time still left (unused time flows forward);
                                  first fit on the visible cases wins and is returned (no later candidate is tried)."""
    t0 = time.perf_counter(); usable = [r for r in reps if admissible(r, task)]
    left = lambda: T - (time.perf_counter() - t0)
    if not usable:
        p = reason_raw(org, task['cases'], left()); return (raw_fn(p) if p is not None else None), 'raw-fallback'
    p = reason_raw(org, task['cases'], raw_fraction * T - (time.perf_counter() - t0))
    if p is not None: return raw_fn(p), 'raw'
    for i, r in enumerate(usable):
        if left() <= 0: break
        fn = coded(org, task, r, left() / (len(usable) - i))
        if fn is not None: return fn, r.cid
    return None, None


def pooled_rank(score):
    """score[cid][env] = share of that environment's acquisition tasks solved under the deployment policy. Pooling
    weight: every environment counts equally. Ties -> lowest cid."""
    rows = [(cid, sum(v.values()) / max(1, len(v))) for cid, v in score.items()]
    return sorted(rows, key=lambda a: (-a[1], a[0]))


def fits(fn, cases):
    try: return all(dump(fn(c['input'])) == dump(c['output']) for c in cases)
    except ERR: return False


# -------------------------------------------------------------------------------------------------- null environment
def null_raw(rng): return [rng.randrange(100) for _ in range(rng.randint(3, 9))]


def install_null():
    """A raw-DSL environment where no alternative representation should help (E = D = identity)."""
    V.ENVS.setdefault('null', (null_raw, lambda x: x, lambda z: z, V._ints))
