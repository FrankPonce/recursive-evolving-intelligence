"""WITNESS-2 in deduce: a witness-driven replacement for deduce's core step (`candidates_for`), installed scoped.
Default OFF: rei/deduce.py is not modified; `installed()` swaps deduce.candidates_for for the version below and restores
it on exit. Design: docs/research/witness-2.md.

What changes against deduce's own core step (each a registered witness in rei/witness.py):
  map          w_map: EXACT rows -> find_body (as before); IMPOSSIBLE (lengths, or one element mapped to two outputs)
               skips the body search soundly.
  filter       w_filter replaces the GREEDY `subseq_labels` with the alignment graph plus the value tie (a predicate on
               the element labels every occurrence of a value alike): forced labels, exhaustive enumeration of free
               values, verification on full outputs. IMPOSSIBLE skips the predicate scan soundly. Predicates are
               generated from the consistent labelings (thresholds from kept vs dropped) and every candidate is verified
               by executing the filter on the full visible inputs.
  index filter NEW: w_filteri over rows [i, x]; index predicates (deduce's predicate family read on the index), verified
               on full outputs.
  filter-map   deduce's own scan, unchanged (its guard is the composition's necessary condition).
  slicing      NEW: w_take / w_drop give the exact constant k (any k, where deduce's structural steps stop at 6 / 3).
  concat       NEW (COMPOSE reuse): w_concat_right conditioned on each structural step's value A gives the exact
               suffix spec; a structural step producing it closes concat(A, B).
Charging: every kernel execution goes through rei.deduce.execute (patched by work mode); witness bookkeeping charges
`visits_logical` per element it reads. Statistics of witness outcomes are recorded in STATS (recorded only).
"""
from __future__ import annotations

import contextlib
import time

from rei import witness as WI

STATS = {}
X = ['input']


def _note(name, r):
    k = f'{name}:{r.outcome}'
    STATS[k] = STATS.get(k, 0) + 1


def _charge_reads(n):
    from rei import work
    m = work._ACTIVE[-1] if work._ACTIVE else None
    if m is not None and n:
        m.charge('visits_logical', n)


def _filter_fits(D, p, mids, outs, indexed=False):
    try:
        for m, o in zip(mids, outs):
            if indexed:
                got = [x for i, x in enumerate(m) if D.execute(p, [i, x], {}) is True]
            else:
                got = [x for x in m if D.execute(p, x, {}) is True]
            if got != o:
                return False
        return True
    except D.ERR:
        return False


def candidates_for(mids, outs, deadline):
    from rei import deduce as D
    clock = D.time.perf_counter
    _charge_reads(sum(len(m) for m in mids if isinstance(m, list)) + sum(len(o) for o in outs if isinstance(o, list)))
    if all(m == o for m, o in zip(mids, outs)):
        yield X
    # map
    r = WI.w_map(mids, outs); _note('map', r)
    if r.outcome == WI.EXACT and any(m != o for m, o in zip(mids, outs)):
        b = D.find_body([(a, b) for a, b in r.spec], deadline)
        if b is not None:
            yield ['h_map', b, X]
    # slicing (new): exact constant k
    for op, fn in (('d_take', WI.w_take), ('d_drop', WI.w_drop)):
        r = fn(mids, outs); _note(op, r)
        if r.outcome == WI.EXACT:
            yield [op, X, D.K(r.spec)]
        elif r.outcome == WI.CONSTRAINED and op == 'd_take':
            yield [op, X, D.K(r.spec[0])]
    # filter (alignment graph + value tie; replaces the greedy subseq_labels)
    r = WI.w_filter(mids, outs); _note('filter', r)
    if r.outcome in (WI.EXACT, WI.CONSTRAINED, WI.AMBIGUOUS) and any(len(o) < len(m) for m, o in zip(mids, outs)):
        labelings = [r.spec] if r.outcome == WI.EXACT else (r.spec if r.outcome == WI.CONSTRAINED else [])
        tried = set()
        sources = [([a for a, k in lab if k], [a for a, k in lab if not k]) for lab in labelings[:4]]
        if r.outcome == WI.AMBIGUOUS:
            forced = r.necessary or {}
            vals = {WI.key(a): a for m in mids for a in m}
            sources = [([vals[k] for k, v in forced.items() if v], [vals[k] for k, v in forced.items() if not v])]
        found = False
        for kept, dropped in sources:
            nums = all(type(a) is int for a in kept + dropped)
            for p in (D.preds(kept, dropped) if nums and kept and dropped else D.preds()):
                if clock() > deadline:
                    return
                kp = D.dump(p)
                if kp in tried:
                    continue
                tried.add(kp)
                if _filter_fits(D, p, mids, outs):
                    yield ['h_filter', p, X]; found = True; break
            if found:
                break
    # index filter (new)
    r = WI.w_filteri(mids, outs); _note('filteri', r)
    if r.outcome in (WI.EXACT, WI.AMBIGUOUS) and any(len(o) < len(m) for m, o in zip(mids, outs)):
        rows = r.spec if r.outcome == WI.EXACT else (r.necessary or [])
        ki = [row[0] for row, k in rows if k]; di = [row[0] for row, k in rows if not k]
        idx = ['d_head', X]
        for p in (D.preds(ki, di) if ki and di else D.preds()):
            if clock() > deadline:
                return
            q = _on(p, idx)
            if _filter_fits(D, q, mids, outs, indexed=True):
                yield ['e_filteri', q, X]; break
    # filter-map: deduce's own scan (unchanged)
    if any(len(o) < len(m) for m, o in zip(mids, outs)):
        yield from _filter_map(D, mids, outs, deadline)
    # concat (COMPOSE reuse): A, B from deduce's structural steps
    if all(isinstance(o, list) for o in outs) and any(len(o) > 0 for o in outs):
        steps = [X] + [s for s in D.STRUCT([])]
        vals = []
        for s in steps:
            if clock() > deadline:
                return
            v = D.run(s, mids)
            vals.append(v if v is not None and all(isinstance(x, list) for x in v) else None)
        for sa, va in zip(steps, vals):
            if va is None:
                continue
            r = WI.w_concat_right(outs, va); _note('concat', r)
            if r.outcome != WI.EXACT or all(len(a) == 0 for a in va):
                continue
            for sb, vb in zip(steps, vals):
                if vb is not None and vb == r.spec and any(len(b) for b in vb):
                    yield ['concat', sa, sb]; break


def _on(p, term):
    """Read predicate p on `term` instead of the element: replace the element variable, but not the dummy argument of
    digit constants d_kN(input)."""
    if p == X:
        return term
    if isinstance(p, list) and p and isinstance(p[0], str) and p[0].startswith('d_k') and p[0][3:].isdigit():
        return p
    return [p[0], *(_on(c, term) for c in p[1:])] if isinstance(p, list) else p


def _all_pairs_numeric(rows):
    return all(type(a) is int and type(b) is int for a, b in rows)


def _filter_map(D, mids, outs, deadline):
    """deduce's filter-map scan, Python path, unchanged (copied from deduce.candidates_for)."""
    for p in D.preds():
        if D.time.perf_counter() > deadline:
            return
        try:
            ks = [[x for x in m if D.execute(p, x, {}) is True] for m in mids]
        except D.ERR:
            continue
        if all(len(k) == len(o) for k, o in zip(ks, outs)) and any(len(k) < len(m) for k, m in zip(ks, mids)):
            b = D.find_body([(x, y) for k, o in zip(ks, outs) for x, y in zip(k, o)], deadline)
            if b is not None:
                yield ['h_map', b, ['h_filter', p, X]]


@contextlib.contextmanager
def installed():
    from rei import deduce as D
    old = D.candidates_for
    D.candidates_for = candidates_for
    try:
        yield
    finally:
        D.candidates_for = old
