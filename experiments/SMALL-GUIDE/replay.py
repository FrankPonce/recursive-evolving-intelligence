"""M3 of the shared protocol: work until a target is built, replayed from a recorded search. numpy only; nothing executed.

  rec = record(xs, max_level, cap)       run REI's enumerator unchanged on inputs xs and record EVERY executed candidate:
                                         operator, argument values, result value, level. A value is a behavior (its outputs on
                                         xs), so all constructions of a value are edges to the same node, duplicates included.
  work(rec, target, score, cost)         candidates until ANY construction of the target is reached, plus guide time

The replayed search. All values start unbuilt except the input. A candidate is available once its arguments are built. The
search always takes the available candidate with the smallest key; ties go to today's order. The key is
    level - lam * score        (lam = 0 is exactly today's order; lam is chosen per arm on validation)
or any array of keys (`keys=`), for example path_keys() for costs that add up along a derivation, with restart bonuses.

What is charged, in candidates:
    popped candidates
    + (scored candidates * us_per_choice + built values * us_per_value + fixed_us) / us_per_candidate
A candidate is SCORED when it becomes available, not when it is taken: a guide pays for everything it puts in the queue.
fixed_us is per target: feature set-up and, for in-task learning, the fitting time.
A target the guided search cannot reach inside the record costs the whole record (built = False; report the share).

  right(rec, target)                     mask of the right candidates: every edge on some derivation of the target
  overlap(train, test)                   integrity count, printed with every result
"""
import json
from dataclasses import dataclass

import numpy as np


@dataclass
class Record:
    op: np.ndarray        # [m] operator index into `names`, in today's order
    args: np.ndarray      # [m, 3] value ids; -1 = no argument; <= -2 = element body, -(2 + index into bodies)
    res: np.ndarray       # [m] value id
    level: np.ndarray     # [m] level the enumerator built it at
    vlevel: np.ndarray    # [n] level each value was first kept at (0 = the input)
    names: list           # operator names
    programs: list        # [n] the program REI kept for each value
    keys: list            # [n] the value itself: serialized outputs on the examples
    bodies: list          # element bodies

    @property
    def n(self):
        return len(self.vlevel)


def record(xs, max_level=4, cap=1_000_000):
    """Call inside REI's language contexts. Uses search.Enumerator unchanged through its no-op hook _observe."""
    from exnihilo import cosmos, search

    class Stop(Exception):
        pass

    vid, node, bid = {}, {}, {}
    names, programs, keys, bodies, vlevel, rows = {}, [], [], [], [], []

    class E(search.Enumerator):
        def _observe(self, r, q, lvl, key):
            if len(rows) >= cap:
                raise Stop
            higher = q[0] in cosmos.HIGHER; a = []
            for i, c in enumerate(q[1:]):
                if higher and i == 0:
                    if id(c) not in bid:
                        bid[id(c)] = len(bodies); bodies.append(c)
                    a.append(-(2 + bid[id(c)]))
                else:
                    a.append(node[id(c)])                      # arguments are the pool's own objects
            if key not in vid:
                vid[key] = len(vid); programs.append(q); keys.append(key); vlevel.append(lvl)
                node[id(q)] = vid[key]                         # kept alive by `programs`, so the id stays unique
            rows.append((names.setdefault(q[0], len(names)), *(a + [-1] * (3 - len(a))), vid[key], lvl))

    e = E({'t': {'train': xs, 'probe': xs}}, [])
    ident, key0 = e.levels['t'][0][0][0], next(iter(e.seen['t']))
    vid[key0] = 0; node[id(ident)] = 0; programs.append(ident); keys.append(key0); vlevel.append(0)
    try:
        e.run(1e9, max_level=max_level)
    except Stop:
        pass
    m = np.array(rows, dtype=np.int64).reshape(-1, 6)
    return Record(m[:, 0], m[:, 1:4], m[:, 4], m[:, 5], np.array(vlevel), list(names), programs, keys, bodies)


# ---- the replay -------------------------------------------------------------------------------------------------------------
INF = np.iinfo(np.int64).max


def _rank(key):
    """Distinct integer keys: order by key, ties by today's order."""
    k = np.empty(len(key), np.int64); k[np.argsort(key, kind='stable')] = np.arange(len(key)); return k


def _bottleneck(k, args, res, built):
    """B[v] = the largest key that has to be taken before v is built (-1 if built); K[e] = the same for taking edge e.
    In a best-first search with fixed keys, e is taken in the order of K, because the running maximum of taken keys passes
    K[e] exactly when e is taken."""
    B = np.where(built, -1, INF)
    A = np.maximum(args, -1); none = args < 0
    while True:
        K = np.maximum(k, np.where(none, -1, B[A]).max(axis=1))
        new = B.copy(); np.minimum.at(new, res, K)
        if np.array_equal(new, B):
            return B, K
        B = new


def replay(rec, target, key):
    """(taken, scored, built values, reached) for a best-first search with fixed keys. Exact: see tests (heap search)."""
    if rec.vlevel[target] == 0:
        return 0, 0, 0, True
    k = _rank(np.asarray(key, float)); built = rec.vlevel == 0
    idx = np.arange(len(k)); taken = 0
    while True:
        args, res, kk = rec.args[idx], rec.res[idx], k[idx]
        B, K = _bottleneck(kk, args, res, built)
        b = B[target]
        if b == INF:
            return len(k), len(k), int(rec.n), False
        taken += int((K < b).sum())
        built = built | (B < b)                                # everything below the bottleneck is built
        e = int(np.flatnonzero((K == b) & (kk == b))[0]); taken += 1
        built[res[e]] = True                                   # then the bottleneck edge itself
        if res[e] == target:
            break
        rest = K == b; rest[e] = False; idx = idx[rest]        # only edges it released can still come before the target
    ok = built[np.maximum(rec.args, 0)] | (rec.args < 0)
    return taken, int(ok.all(axis=1).sum()), int(built.sum()), True


def path_keys(rec, step, bonus=None):
    """Keys that add up along a derivation: key(e) = step(e) + cost of its arguments; the cost of a value is that of its
    cheapest construction at the level it was first kept, minus bonus[v] (a restart: a promising value counts as cheaper),
    not below 0. `step` must be >= 0, for example -log2 of a probability. Root-LTS's own rule (a minimum over ancestors)
    needs a tree; this is the nearest rule for a shared pool."""
    step = np.asarray(step, float); assert (step >= 0).all()
    c = np.zeros(rec.n); key = np.zeros(len(step)); A = np.maximum(rec.args, 0); none = rec.args < 0
    for lvl in range(1, int(rec.level.max()) + 1):
        e = rec.level == lvl
        key[e] = step[e] + np.where(none[e], 0, c[A[e]]).sum(axis=1)
        v = rec.vlevel == lvl; best = np.full(rec.n, np.inf); np.minimum.at(best, rec.res[e], key[e])
        c[v] = best[v] if bonus is None else np.maximum(0, best[v] - np.asarray(bonus)[v])
    return key


def work(rec, target, score=None, lam=1.0, keys=None, us_per_candidate=None, us_per_choice=0.0, us_per_value=0.0, fixed_us=0.0):
    """M3 for one target. score: [m] higher is better, computed for THIS target; or keys: [m] smaller is better."""
    timed = us_per_choice or us_per_value or fixed_us
    if timed and not us_per_candidate:
        raise ValueError('guide time needs us_per_candidate, the measured time of one native candidate')
    if keys is None:
        keys = rec.level.astype(float) if score is None else rec.level - lam * np.asarray(score, float)
    taken, scored, values, ok = replay(rec, target, keys)
    guide = (scored * us_per_choice + values * us_per_value + fixed_us) / us_per_candidate if timed else 0.0
    return {'work': taken + guide, 'taken': taken, 'guide': guide, 'scored': scored, 'built': ok}


def summary(rows, today, world, boot=2000, seed=0):
    """Geometric mean of today's work / the guide's work (above 1: the guide is faster), with a 95 % interval from a bootstrap
    over worlds, and the share of targets the guide never reached."""
    r = np.log(np.array([t['work'] for t in today]) / np.array([g['work'] for g in rows])); world = np.asarray(world)
    ids = np.unique(world); s = np.array([r[world == w].sum() for w in ids]); n = np.array([(world == w).sum() for w in ids])
    pick = np.random.default_rng(seed).integers(0, len(ids), (boot, len(ids))); b = s[pick].sum(1) / n[pick].sum(1)
    return {'factor': float(np.exp(r.mean())), 'low': float(np.exp(np.quantile(b, .025))), 'high': float(np.exp(np.quantile(b, .975))),
            'targets': len(r), 'worlds': len(ids), 'not_reached': float(np.mean([not g['built'] for g in rows]))}


def growth(rec):
    """g: candidates executed at each completed level divided by those at the level before."""
    n = np.bincount(rec.level)[1:]; return [float(b / a) for a, b in zip(n, n[1:])]


# ---- right answers and integrity ------------------------------------------------------------------------------------------------
def right(rec, target):
    """Every recorded candidate that lies on some derivation of the target built only from earlier-kept values: all
    constructions of the target, then all constructions of the arguments they use. Never a negative example."""
    need = np.zeros(rec.n, bool); need[target] = True; mask = np.zeros(len(rec.res), bool)
    A = np.maximum(rec.args, 0); none = rec.args < 0
    forward = (none | (rec.vlevel[A] < rec.vlevel[rec.res][:, None])).all(axis=1)      # no detour through later values
    for lvl in range(int(rec.vlevel[target]), 0, -1):
        e = forward & need[rec.res] & (rec.vlevel[rec.res] == lvl); mask |= e
        need[A[e][~none[e]]] = True
    return mask


def decision(rec, target, level, drop_ops=()):
    """Labels for one training decision: (rows, y). Rows are the level's candidates. y = 1: it gives a value that is new at this
    level and lies on a derivation of the target. Left out, neither right nor wrong: other candidates whose result is on a
    derivation (they rebuild something the pool already has), and candidates of the operators in `drop_ops` (names; pass the
    held-out operators for `train` and `val`, else their weights are trained through alternative derivations)."""
    m = right(rec, target); need = np.zeros(rec.n, bool); need[rec.res[m]] = True
    at = rec.level == level; y = at & m & (rec.vlevel[rec.res] == level)
    drop = np.isin(rec.op, [i for i, n in enumerate(rec.names) if n in set(drop_ops)])
    rows = np.flatnonzero(at & ~drop & (y | ~need[rec.res]))
    return rows, y[rows].astype(np.int64)


def _skeleton(p, constant):
    if constant(p):
        return 'K'
    return [p[0]] + [_skeleton(c, constant) if isinstance(c, list) else c for c in p[1:]]


def overlap(train, test):
    """Shares of test targets already met in training: the same program, the same program up to constants, the same family
    (split.py). Print all three with every result. All must be 0 on `test` and `val`; otherwise the split is broken and the
    result does not count."""
    import split as S
    d = lambda p: json.dumps(p); k = lambda p: json.dumps(_skeleton(p, S.constant)); n = max(1, len(test))
    a, b, c = {d(p) for p in train}, {k(p) for p in train}, {S.family(p) for p in train}
    return {'test_targets': len(test), 'same_program': sum(d(p) in a for p in test) / n,
            'same_up_to_constants': sum(k(p) in b for p in test) / n, 'same_family': sum(S.family(p) in c for p in test) / n}
