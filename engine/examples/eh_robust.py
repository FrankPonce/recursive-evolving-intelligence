"""Robust coordinate acquisition (design: docs/INVENTION_ENGINE.md 29.2, fixed first). DEVELOPMENT ONLY.

Exceptions are charged in a full two-part code instead of forcing the span to grow:
  L = L(model) + L(inliers as coordinates) + L(exceptions at raw cost) + log2(|O| + 1) + log2 C(|O|, e).
Model choice uses the canonical echelon basis of each candidate subspace (its rows charged with eh_basis.bits; a vector's
coordinates are its values at the pivot columns). Candidate subspaces: the span of all observations, and for each lower
rank the best of DRAWS seeded draws of that many observations. Then 24.5's basis search runs on the inliers only.
Nothing is discarded: inliers are reconstructed from coordinates, exceptions are stored raw.
"""
import math
import random
import time
from fractions import Fraction

import eh_basis as EB

DRAWS = 200


def _raw_bits(x): return EB.bits([Fraction(v) for v in x])


def _log2_comb(n, k): return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)) / math.log(2)


def code_length(O, red):
    """Two-part code length of the observations O under the subspace with echelon rows `red`. Returns (L, inlier indices)."""
    # The whole value space (rank NP) is the raw code: its echelon basis is the identity and needs no model.
    L = 0.0 if len(red) == EB.NP else sum(EB.bits(row) for _, row in red); inl = []
    for j, x in enumerate(O):
        if EB._reduce(red, x) is None: inl.append(j); L += EB.bits([Fraction(x[c]) for c, _ in red])
        else: L += _raw_bits(x)
    e = len(O) - len(inl)
    return L + math.log2(len(O) + 1) + _log2_comb(len(O), e), inl


def choose_subspace_flat(O, seed=0):
    """First version (superseded before any result, 29.2 amendment 2): the subspace with the shortest code among the full
    span and seeded draws at each lower rank, coordinates charged at the pivot values. Biased against higher ranks."""
    full = EB.echelon(O); best = (*code_length(O, full), len(full)); tried = 1
    for r in range(1, len(full)):
        rng = random.Random(seed * 1009 + r); seen = set()
        for _ in range(DRAWS):
            red = EB.echelon(rng.sample(O, r))
            if len(red) < r: continue
            key = tuple((c, tuple(row)) for c, row in red)
            if key in seen: continue
            seen.add(key); tried += 1; L, inl = code_length(O, red)
            if L < best[0] - 1e-9: best = (L, inl, r)
    L, inl, r = best
    return {'bits': L, 'inliers': inl, 'rank': r, 'full_rank': len(full), 'exceptions': len(O) - len(inl), 'subspaces_scored': tried}


def chain(O, seed=0):
    """Nested subspaces S_1 in S_2 in ...: S_k adds to S_(k-1) the direction (one observation outside it, from at most
    DRAWS seeded candidates) that brings the most observations inside. Returns the echelon rows per level and each
    observation's level (the smallest k with x in S_k; 0 for the zero vector) and the chosen directions."""
    rng = random.Random(seed); level = [0 if not any(x) else None for x in O]; reds = [[]]; dirs = []; tried = 0
    while any(l is None for l in level):
        out = [j for j, l in enumerate(level) if l is None]; cand = out if len(out) <= DRAWS else rng.sample(out, DRAWS); best = None
        for j in cand:
            red = EB.echelon([row for _, row in reds[-1]] + [O[j]]); tried += 1
            n = sum(EB._reduce(red, O[i]) is None for i in out)
            if best is None or n > best[0]: best = (n, red, j)
        reds.append(best[1]); dirs.append(O[best[2]]); k = len(reds) - 1
        for i in out:
            if EB._reduce(best[1], O[i]) is None: level[i] = k
    return reds, level, dirs, tried


def choose_subspace(O, seed=0):
    """Cut the chain where the two-part code is shortest. An observation at level k <= m is coded by its level (entropy
    of the level counts) and its k coordinates in S_k (values at the pivot columns); levels above m are exceptions at raw
    cost plus their identification. The model is the sequence of chosen directions (observations), each charged at its
    raw cost; the decoder rebuilds every level's echelon form from them. m = 0 stores everything raw (no structure). Coordinates at deeper levels do not change when a level is
    added, so a dimension is kept only if the observations that need it are cheaper inside than raw."""
    reds, level, dirs, tried = chain(O, seed); N = len(O); best = None
    raw = [_raw_bits(x) for x in O]; inside = [EB.bits([Fraction(x[c]) for c, _ in reds[level[j]]]) if level[j] else 1.0 for j, x in enumerate(O)]
    for m in range(0, len(reds)):
        kept = [j for j in range(N) if level[j] <= m]; e = N - len(kept)
        rows = sum(_raw_bits(d) for d in dirs[:m])
        counts = {}
        for j in kept: counts[level[j]] = counts.get(level[j], 0) + 1
        lev = sum(-c * math.log2(c / len(kept)) for c in counts.values()) + (m + 1) * math.log2(N + 1) if kept else 0.0
        L = rows + lev + sum(inside[j] for j in kept) + sum(raw[j] for j in range(N) if level[j] > m) + math.log2(N + 1) + _log2_comb(N, e)
        if best is None or L < best[0] - 1e-9: best = (L, kept, m)
    L, kept, m = best
    return {'bits': L, 'inliers': kept, 'rank': len(reds[m]), 'full_rank': len(reds[-1]), 'exceptions': N - len(kept), 'subspaces_scored': tried}


def _encodes(rep, x):
    try: return rep.D(rep.E(x)) == x
    except Exception: return False


def acquire(obs, cands, current=None, known_exceptions=(), gate=True, seed=0):
    """Robust acquisition on the distinct observations. Returns (basis vectors or None, record). Never raises for an
    ordinary failure: 'no structure (gate)', 'nothing new (gate)', 'no basis' are outcomes. `known_exceptions`: the
    observations the current version already stores as exceptions."""
    t0 = time.process_time(); O = [list(t) for t in sorted({tuple(v) for v in obs})]; rec = {'observations': len(obs), 'distinct': len(O)}
    done = lambda outcome, vec=None: (vec, {**rec, 'outcome': outcome, 'cpu': round(time.process_time() - t0, 2)})
    if len(O) < 2: return done('too few observations')
    if gate and current is not None:
        known = {tuple(x) for x in known_exceptions}
        if all(_encodes(current, x) or tuple(x) in known for x in O): return done('nothing new (gate)')
    ch = choose_subspace(O, seed); rec.update(rank=ch['rank'], exceptions=ch['exceptions'], model_bits=round(ch['bits'], 1), subspaces_scored=ch['subspaces_scored'])
    if ch['rank'] == 0: return done('no structure')
    if gate and ch['rank'] >= EB.NP: return done('no structure (gate)')
    inl = [O[j] for j in ch['inliers']]; exc = [O[j] for j in range(len(O)) if j not in set(ch['inliers'])]
    red = EB.echelon(inl); inspan = [v for v, _ in cands if EB._reduce(red, v) is None]
    if len(EB.echelon(inspan)) < len(red): return done('no basis')                    # the grammar cannot span this subspace
    sel = EB.select_basis(inl, cands)
    exc_bits = sum(_raw_bits(x) for x in exc) + math.log2(len(O) + 1) + _log2_comb(len(O), len(exc))
    rec.update(basis=sel['basis'], bits=round(sel['bits_total'] + exc_bits, 1), inliers=len(inl))
    return sel['vectors'], {**rec, 'outcome': 'selected', 'cpu': round(time.process_time() - t0, 2), '_inliers': inl, '_exceptions': exc}


# ------------------------------------------------------------------------------------- portfolio (29.4, design first)
def basis_key(texts): return tuple(sorted(texts))


def alternatives(inl, cands, k, exclude=(), beam=300, top=15):
    """Up to k distinct bases of span(inl), none in `exclude` (basis keys): 24.5's best (exchange search) first, then
    the next sets by full description length among the beam's best `top` (the beam of select_basis, rebuilt here)."""
    out = []; exclude = set(exclude)
    best = EB.select_basis(inl, cands)
    if basis_key(best['basis']) not in exclude: out.append((best['basis'], best['vectors'], best['bits_total'])); exclude.add(basis_key(best['basis']))
    red = EB.echelon(inl); r = len(red); inspan = [(v, e) for v, e in cands if EB._reduce(red, v) is None]
    inspan.sort(key=lambda ve: (EB.size(ve[1]), EB.text(ve[1]))); beams = [([], 0.0)]
    for _ in range(r):
        nxt = []
        for S, _ in beams:
            redS = EB.echelon([inspan[i][0] for i in S])
            for j, (v, e) in enumerate(inspan):
                if S and j <= S[-1]: continue
                if EB._reduce(redS, v) is None: continue
                T = S + [j]; nxt.append((T, sum(EB.size(inspan[i][1]) for i in T) * EB.BITS_NODE))
        nxt.sort(key=lambda t: (t[1], t[0])); beams = nxt[:beam]
    scored = []
    for S, pb in beams[:top]:
        B = [inspan[i][0] for i in S]; tot = pb; ok = True
        for x in inl:
            c = EB.coords(B, x)
            if c is None: ok = False; break
            tot += EB.bits(c)
        if ok: scored.append((tot, S))
    for tot, S in sorted(scored):
        if len(out) >= k: break
        texts = [EB.text(inspan[i][1]) for i in S]
        if basis_key(texts) in exclude: continue
        out.append((texts, [inspan[i][0] for i in S], round(tot, 1))); exclude.add(basis_key(texts))
    return out


def acquire_k(obs, cands, k=3, current=None, known_exceptions=(), exclude=(), force=False, seed=0):
    """As acquire() with the gate, but returns up to k distinct bases (none already tried). `force` (the usefulness
    trigger) skips the 'nothing new' check; 'no structure' still applies."""
    t0 = time.process_time(); O = [list(t) for t in sorted({tuple(v) for v in obs})]; rec = {'observations': len(obs), 'distinct': len(O), 'forced': force}
    done = lambda outcome: ([], {**rec, 'outcome': outcome, 'cpu': round(time.process_time() - t0, 2)})
    if len(O) < 2: return done('too few observations')
    if not force and current is not None:
        known = {tuple(x) for x in known_exceptions}
        if all(_encodes(current, x) or tuple(x) in known for x in O): return done('nothing new (gate)')
    ch = choose_subspace(O, seed); rec.update(rank=ch['rank'], exceptions=ch['exceptions'])
    if ch['rank'] == 0 or ch['rank'] >= EB.NP: return done('no structure (gate)')
    inl = [O[j] for j in ch['inliers']]; exc = [O[j] for j in range(len(O)) if j not in set(ch['inliers'])]
    red = EB.echelon(inl); inspan = [v for v, _ in cands if EB._reduce(red, v) is None]
    if len(EB.echelon(inspan)) < len(red): return done('no basis')
    alts = alternatives(inl, cands, k, exclude)
    if not alts: return done('no untried basis')
    return alts, {**rec, 'outcome': 'selected', 'bases': [a[0] for a in alts], 'cpu': round(time.process_time() - t0, 2), '_inliers': inl, '_exceptions': exc}
