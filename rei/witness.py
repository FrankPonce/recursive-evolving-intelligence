"""WITNESS-2: reusable witness-function registrations for REI's deduction (FlashMeta-style; Polozov and Gulwani,
OOPSLA 2015, section 5.2). Design: docs/research/witness-2.md. Default OFF: nothing here runs unless a caller uses it
(rei/witness_deduce.py installs it into deduce, scoped).

A witness function of an operator F for its parameter N_j deduces a NECESSARY specification on N_j from a
specification on F(N_1, ..., N_k) (Definition 10); it is PRECISE when the deduced specification is also sufficient
(Definition 11); a CONDITIONAL witness assumes some other parameters already have fixed values (Definition 12; here
almost always the list argument L, whose value on each visible input is known from deduce's structural chain).

Every witness here returns a Result with one of five outcomes:
  EXACT        one precise sub-specification (necessary and sufficient)
  CONSTRAINED  a finite list of precise alternatives (a disjunctive specification); exhaustive within its bound
  AMBIGUOUS    only a NECESSARY condition (imprecise, or the alternatives exceed the bound): candidates built from it
               must be verified on the full outputs
  IMPOSSIBLE   a SOUND proof that no program with F at the root (and the conditioned values) satisfies the specification.
               ONLY this outcome may prune a branch, and only witnesses whose reasoning is exhaustive return it
  UNSUPPORTED  the witness cannot reason about this specification or these values; no conclusion, never prunes

Specifications are per visible case (the "{sigma_i -> pi_i}" form): `outs` are the required outputs, `vals` the known
values of the conditioned argument on the same inputs.

Type-generic: witnesses use only list structure and element EQUALITY (values compared through the kernel's canonical
serialization), never arithmetic, so integers, characters, tokens and events share them. The one place element
identity is computed is `key()`; LANG-STR's rei/seqtypes.py can replace it without touching any witness.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

from exnihilo.cosmos import dump

EXACT, CONSTRAINED, AMBIGUOUS, IMPOSSIBLE, UNSUPPORTED = 'EXACT', 'CONSTRAINED', 'AMBIGUOUS', 'IMPOSSIBLE', 'UNSUPPORTED'
MAX_ALTERNATIVES = 64          # CONSTRAINED: at most this many precise alternatives, else AMBIGUOUS
MAX_FREE = 12                  # filter: free label variables enumerated exhaustively (2^12 = 4096 assignments, verified)


def key(v):
    """Element identity for ties and equality (the single adapter point for shared sequence types)."""
    return dump(v)


@dataclass
class Result:
    outcome: str
    spec: object = None                 # EXACT: the sub-specification; CONSTRAINED: list of alternatives
    necessary: object = None            # AMBIGUOUS: what is known to hold (e.g. forced labels)
    reason: str = ''
    stats: dict = field(default_factory=dict)

    @property
    def prunes(self):
        return self.outcome == IMPOSSIBLE


def _lists(xs):
    return all(isinstance(x, list) for x in xs)


# ---- the alignment graph for subsequence specifications -----------------------------------------------------------------
def alignment(x, y):
    """Bounded DP alignment graph of y as a subsequence of x.
      D[i][j]: the first i elements of x can produce the first j of y:  D[i][j] = D[i-1][j] or (x_i = y_j and D[i-1][j-1])
      B[i][j]: the elements of x from i on can produce y from j on (the same recurrence backwards)
    Per position i of x: 'keep' if every alignment keeps it, 'drop' if every alignment drops it, 'both' otherwise.
    Returns (labels, n_alignments_capped) or (None, 0) if y is not a subsequence of x (a sound impossibility)."""
    n, m = len(x), len(y)
    kx, ky = [key(v) for v in x], [key(v) for v in y]
    D = [[False] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        D[i][0] = True
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i][j] = D[i - 1][j] or (kx[i - 1] == ky[j - 1] and D[i - 1][j - 1])
    if not D[n][m]:
        return None, 0
    B = [[False] * (m + 1) for _ in range(n + 2)]
    for i in range(n + 1):
        B[i][m] = True
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            B[i][j] = B[i + 1][j] or (kx[i] == ky[j] and B[i + 1][j + 1])
    labels = []
    for i in range(n):                                    # position i (0-based) of x
        can_keep = any(kx[i] == ky[j] and D[i][j] and B[i + 1][j + 1] for j in range(m))
        can_drop = any(D[i][j] and B[i + 1][j] for j in range(m + 1))
        labels.append('both' if can_keep and can_drop else ('keep' if can_keep else 'drop'))
    # number of alignments (capped), for statistics
    cnt = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        cnt[i][0] = 1
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cnt[i][j] = min(10 ** 6, cnt[i - 1][j] + (cnt[i - 1][j - 1] if kx[i - 1] == ky[j - 1] else 0))
    return labels, cnt[n][m]


# ---- witnesses ---------------------------------------------------------------------------------------------------------
def w_map(vals, outs):
    """h_map(f, L) | L = vals: omega_f = the rows (element -> output element). f sees only the element, so differing
    lengths, or one element mapped to two outputs, is a sound impossibility. EXACT rows otherwise."""
    if not _lists(vals) or not _lists(outs):
        return Result(UNSUPPORTED, reason='lists required')
    rows = {}
    for v, o in zip(vals, outs):
        if len(v) != len(o):
            return Result(IMPOSSIBLE, reason='length differs')
        for a, b in zip(v, o):
            k = key(a)
            if k in rows and key(rows[k][1]) != key(b):
                return Result(IMPOSSIBLE, reason='one element, two outputs')
            rows[k] = (a, b)
    return Result(EXACT, spec=list(rows.values()))


def w_filter(vals, outs):
    """h_filter(p, L) | L = vals: omega_p. p sees only the element, so every occurrence of a value gets the SAME label
    (the joint dependency). The alignment graph gives forced keep / drop per position; forced labels propagate to all
    positions with that value; a value forced both ways is a sound impossibility; the remaining free values are
    enumerated exhaustively (up to MAX_FREE) and every assignment is VERIFIED on the full outputs.
    EXACT: one consistent assignment; CONSTRAINED: several (each a precise labeling); IMPOSSIBLE: none (exhaustive);
    AMBIGUOUS: too many free values (only the forced labels are returned, as a necessary condition)."""
    if not _lists(vals) or not _lists(outs):
        return Result(UNSUPPORTED, reason='lists required')
    forced, n_align = {}, 1
    for v, o in zip(vals, outs):
        labels, na = alignment(v, o)
        if labels is None:
            return Result(IMPOSSIBLE, reason='output is not a subsequence of the input')
        n_align = min(10 ** 9, n_align * max(1, na))
        for a, lab in zip(v, labels):
            if lab == 'both':
                continue
            k = key(a); want = lab == 'keep'
            if forced.setdefault(k, want) != want:
                return Result(IMPOSSIBLE, reason='one value forced to keep and to drop')
    values = {}
    for v in vals:
        for a in v:
            values.setdefault(key(a), a)
    free = [k for k in values if k not in forced]
    stats = {'alignments': n_align, 'values': len(values), 'forced': len(forced), 'free': len(free)}
    if len(free) > MAX_FREE:
        return Result(AMBIGUOUS, necessary=dict(forced), reason='too many free values', stats=stats)
    good = []
    for bits in itertools.product((True, False), repeat=len(free)):
        lab = dict(forced); lab.update(zip(free, bits))
        if all([key(a) for a in v if lab[key(a)]] == [key(b) for b in o] for v, o in zip(vals, outs)):   # full outputs
            good.append(lab)
            if len(good) > MAX_ALTERNATIVES:
                return Result(AMBIGUOUS, necessary=dict(forced), reason='too many consistent labelings', stats=stats)
    if not good:
        return Result(IMPOSSIBLE, reason='no value labeling reproduces the outputs (exhaustive)', stats=stats)
    spec = [[(values[k], lab[k]) for k in values] for lab in good]
    return Result(EXACT, spec=spec[0], stats=stats) if len(good) == 1 else Result(CONSTRAINED, spec=spec, stats=stats)


def w_filteri(vals, outs):
    """e_filteri(p, L) | L = vals: omega_p over rows [i, x]. Rows are distinct per position, so the only joint
    dependency is the alignment itself: positions forced by every alignment become exact rows; 'both' positions stay
    open. EXACT if the alignment is unique; AMBIGUOUS otherwise (forced rows as a necessary condition, candidates
    verified on full outputs); IMPOSSIBLE if an output is not a subsequence."""
    if not _lists(vals) or not _lists(outs):
        return Result(UNSUPPORTED, reason='lists required')
    rows, open_ = [], 0
    for v, o in zip(vals, outs):
        labels, _ = alignment(v, o)
        if labels is None:
            return Result(IMPOSSIBLE, reason='output is not a subsequence of the input')
        for i, (a, lab) in enumerate(zip(v, labels)):
            if lab == 'both':
                open_ += 1
            else:
                rows.append(([i, a], lab == 'keep'))
    seen = {}
    for r, k in rows:
        if seen.setdefault(key(r), k) != k:
            return Result(IMPOSSIBLE, reason='one (index, element) row forced both ways')
    return (Result(EXACT, spec=rows) if not open_ else
            Result(AMBIGUOUS, necessary=rows, reason=f'{open_} positions open', stats={'open': open_}))


def w_window(vals, outs):
    """e_mapw(f, L) | L = vals: rows ([left, x, right] with the edge padding of e_mapw) -> output element. EXACT, or
    IMPOSSIBLE on a length difference or one window mapped to two outputs."""
    if not _lists(vals) or not _lists(outs):
        return Result(UNSUPPORTED, reason='lists required')
    rows = {}
    for v, o in zip(vals, outs):
        if len(v) != len(o):
            return Result(IMPOSSIBLE, reason='length differs')
        for i, b in enumerate(o):
            w = [v[i - 1] if i > 0 else v[i], v[i], v[i + 1] if i + 1 < len(v) else v[i]]
            k = key(w)
            if k in rows and key(rows[k][1]) != key(b):
                return Result(IMPOSSIBLE, reason='one window, two outputs')
            rows[k] = (w, b)
    return Result(EXACT, spec=list(rows.values()))


def w_concat_left(outs):
    """concat(A, B): omega_A = the disjunction of prefixes of each output (precise; CONSTRAINED). Never impossible."""
    if not _lists(outs):
        return Result(UNSUPPORTED, reason='lists required')
    return Result(CONSTRAINED, spec=[[o[:k] for k in range(len(o) + 1)] for o in outs])


def w_concat_right(outs, a_vals):
    """concat(A, B) | A = a_vals: omega_B = the remaining suffix (EXACT), or IMPOSSIBLE if a value of A is not a
    prefix of its output (FlashMeta's conditional witness for Concat)."""
    if not _lists(outs) or not _lists(a_vals):
        return Result(UNSUPPORTED, reason='lists required')
    spec = []
    for o, a in zip(outs, a_vals):
        if len(a) > len(o) or [key(v) for v in o[:len(a)]] != [key(v) for v in a]:
            return Result(IMPOSSIBLE, reason='A is not a prefix of the output')
        spec.append(o[len(a):])
    return Result(EXACT, spec=spec)


def w_zip(outs, j):
    """zip(A, B): omega_j = the j-th components (EXACT, FlashMeta's Pair witness lifted to lists), IMPOSSIBLE if an
    output is not a list of pairs. (zip truncates to the shorter list, so each argument may be LONGER than its spec:
    the spec is a prefix constraint, stated in `reason`.)"""
    if not _lists(outs) or not all(isinstance(p, list) and len(p) == 2 for o in outs for p in o):
        return Result(IMPOSSIBLE if _lists(outs) else UNSUPPORTED, reason='list of pairs required')
    return Result(EXACT, spec=[[p[j] for p in o] for o in outs], reason='prefix: the argument may be longer')


def w_pairwise(a_vals, b_vals, outs):
    """Pairwise combination e_mapi/e_mapn(f, zip(A, B)) | A, B known: rows (a_i, b_i) -> y_i over the zipped prefix.
    EXACT, or IMPOSSIBLE on a length mismatch with the zip or one pair mapped to two outputs."""
    if not (_lists(a_vals) and _lists(b_vals) and _lists(outs)):
        return Result(UNSUPPORTED, reason='lists required')
    rows = {}
    for a, b, o in zip(a_vals, b_vals, outs):
        if len(o) != min(len(a), len(b)):
            return Result(IMPOSSIBLE, reason='output length differs from the zip')
        for x, y, z in zip(a, b, o):
            k = key([x, y])
            if k in rows and key(rows[k][1]) != key(z):
                return Result(IMPOSSIBLE, reason='one pair, two outputs')
            rows[k] = ([x, y], z)
    return Result(EXACT, spec=list(rows.values()))


def w_adjacent(vals, outs):
    """Combination over adjacent pairs, f applied to [x_i, x_{i+1}] (e.g. e_mapi over adjacent(L)): rows -> y_i; output
    length must be len - 1. EXACT or IMPOSSIBLE."""
    return w_pairwise([v[:-1] for v in vals], [v[1:] for v in vals], outs) if _lists(vals) else Result(UNSUPPORTED)


def w_scan_state(vals, outs, init=0):
    """Scan with observable intermediate states, e_scan2(pair(body, c), L) with the second register UNUSED (the state
    is the output): rows (s = previous output, or init; x) -> output. EXACT, or IMPOSSIBLE on a length difference or one
    (state, element) mapped to two next states. For a general e_scan2 (a hidden second register), a non-functional row
    set is NOT a proof: use w_scan_hidden."""
    if not _lists(vals) or not _lists(outs):
        return Result(UNSUPPORTED, reason='lists required')
    rows = {}
    for v, o in zip(vals, outs):
        if len(v) != len(o):
            return Result(IMPOSSIBLE, reason='length differs')
        s = init
        for x, y in zip(v, o):
            k = key([s, x])
            if k in rows and key(rows[k][1]) != key(y):
                return Result(IMPOSSIBLE, reason='one (state, element), two next states')
            rows[k] = ([s, x], y); s = y
    return Result(EXACT, spec=list(rows.values()))


def w_scan_hidden(vals, outs):
    """General e_scan2 (a hidden register): only the length is a sound constraint; everything else is AMBIGUOUS."""
    if not _lists(vals) or not _lists(outs):
        return Result(UNSUPPORTED, reason='lists required')
    if any(len(v) != len(o) for v, o in zip(vals, outs)):
        return Result(IMPOSSIBLE, reason='length differs')
    return Result(AMBIGUOUS, necessary='same length', reason='hidden register: rows need not be functional')


def w_take(vals, outs):
    """d_take(L, k) | L = vals: k is a CONSTANT. Each output must be a prefix of its input; k = len(o) where o is
    shorter, any k >= len(v) where o == v. The intersection over cases: EXACT (one k), CONSTRAINED (a range, given as
    its smallest member and 'or larger'), IMPOSSIBLE (empty, or not a prefix)."""
    return _slice(vals, outs, prefix=True)


def w_drop(vals, outs):
    """d_drop(L, k) | L = vals: each output must be a suffix; k = len(v) - len(o)."""
    return _slice(vals, outs, prefix=False)


def _slice(vals, outs, prefix):
    if not _lists(vals) or not _lists(outs):
        return Result(UNSUPPORTED, reason='lists required')
    ks = None                                         # the set of admissible constant k, as (exact set) or (min, open)
    lo = 0
    exact = None
    for v, o in zip(vals, outs):
        kv, ko = [key(a) for a in v], [key(a) for a in o]
        part = kv[:len(ko)] if prefix else kv[len(kv) - len(ko):] if len(ko) <= len(kv) else None
        if part is None or part != ko:
            return Result(IMPOSSIBLE, reason='not a prefix' if prefix else 'not a suffix')
        if prefix:
            if len(o) < len(v):
                k = len(o)
                if exact is not None and exact != k:
                    return Result(IMPOSSIBLE, reason='no single constant k')
                exact = k
            else:
                lo = max(lo, len(v))                  # o == v: any k >= len(v)
        else:
            k = len(v) - len(o)
            if len(o) > 0:
                if exact is not None and exact != k:
                    return Result(IMPOSSIBLE, reason='no single constant k')
                exact = k
            else:
                lo = max(lo, len(v))                  # o == []: any k >= len(v)
    if exact is not None:
        return Result(EXACT, spec=exact) if exact >= lo else Result(IMPOSSIBLE, reason='no single constant k')
    return Result(CONSTRAINED, spec=[lo], reason='any k >= this')


def w_fixed(fn, vals, outs):
    """A parameterless structural step (tail, init, reverse, every-other, ...) | L = vals: EXACT if fn reproduces every
    output, else IMPOSSIBLE (the step is a function; nothing to choose)."""
    try:
        ok = all([key(a) for a in fn(v)] == [key(a) for a in o] for v, o in zip(vals, outs))
    except (TypeError, ValueError, IndexError):
        return Result(UNSUPPORTED, reason='step not applicable')
    return Result(EXACT, spec=True) if ok else Result(IMPOSSIBLE, reason='the step does not reproduce the outputs')


# ---- the registry ------------------------------------------------------------------------------------------------------
REGISTRY = {
    ('h_map', 'f'): w_map,
    ('h_filter', 'p'): w_filter,
    ('e_filteri', 'p'): w_filteri,
    ('e_mapw', 'f'): w_window,
    ('concat', 'A'): w_concat_left,
    ('concat', 'B|A'): w_concat_right,
    ('zip', 'A'): lambda outs: w_zip(outs, 0),
    ('zip', 'B'): lambda outs: w_zip(outs, 1),
    ('pairwise', 'f|A,B'): w_pairwise,
    ('adjacent-combine', 'f'): w_adjacent,
    ('e_scan2/state', 'body'): w_scan_state,
    ('e_scan2', 'body'): w_scan_hidden,
    ('d_take', 'k'): w_take,
    ('d_drop', 'k'): w_drop,
    ('d_tail', '-'): lambda vals, outs: w_fixed(lambda v: v[1:], vals, outs),
    ('d_init', '-'): lambda vals, outs: w_fixed(lambda v: v[:-1], vals, outs),
    ('reverse', '-'): lambda vals, outs: w_fixed(lambda v: v[::-1], vals, outs),
    ('d_every2', '-'): lambda vals, outs: w_fixed(lambda v: v[::2], vals, outs),
}


def witness(op, param, *args):
    """Look up and apply a registered witness; UNSUPPORTED if none is registered (never prunes)."""
    fn = REGISTRY.get((op, param))
    return fn(*args) if fn is not None else Result(UNSUPPORTED, reason='no witness registered')
