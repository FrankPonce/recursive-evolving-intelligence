"""Exact translation of REI-best-only operators into base-stage operators (STORE-1; Astra: translation first).

REI-best's peers install operators the base stages (deduce, bidir, store, recall, consolidation) do not have
(CAPABILITY-0), so programs built with them cannot be stored or reused. translate(p) rewrites, where an exact
equivalent exists, and returns None otherwise:
  e_scan0(b, L)   -> e_scan2(pair(b[in := [s0, x]], 0), L)
  e_fold0(b, L)   -> d_last(d_cons(0, e_scan2(pair(b[in := [s0, x]], 0), L)))
  e_reduce(b, L)  -> d_last(e_scan2h(pair(b[in := [s0, x]], s1), L))
  e_mapn / e_filter(b, L), L = zip(..) or adjacent(..)  -> e_mapi / e_filteri(b[in := d_tail(flatten(in))], L)
with [s0, x] = d_cons(d_head(in), d_single(d_last(in))). Not translatable: e_map, e_fold2, e_fold2h, d_div, d_floor.
Equivalence is checked on exceptional inputs (empty, singleton, negatives) in tests/test_store1.py. Caveat: REI-best
runs strict-v1; a translated program can return a value where the strict original aborts on a resource check (outside
both programs' successful outputs).
"""
from __future__ import annotations

STAGE_ONLY = ('d_div', 'd_floor', 'e_filter', 'e_fold0', 'e_fold2', 'e_fold2h', 'e_map', 'e_mapn', 'e_reduce', 'e_scan0')
IN = ['input']


def _pair_input():
    return ['d_cons', ['d_head', IN], ['d_single', ['d_last', IN]]]


def translate(p):
    """Exact rewrite of the scan / fold family into base-stage operators; None where no exact equivalent exists."""
    from exnihilo.cosmos import substitute
    if not (isinstance(p, list) and p and isinstance(p[0], str)):
        return p
    op = p[0]
    if op in ('e_scan0', 'e_fold0', 'e_reduce'):
        body, lst = p[1], translate(p[2])
        if lst is None:
            return None
        b2 = substitute(body, _pair_input())
        if op == 'e_scan0':
            return ['e_scan2', ['pair', b2, ['d_k0', IN]], lst]
        if op == 'e_fold0':
            return ['d_last', ['d_cons', ['d_k0', IN], ['e_scan2', ['pair', b2, ['d_k0', IN]], lst]]]
        return ['d_last', ['e_scan2h', ['pair', b2, ['d_nth', IN, ['d_k1', IN]]], lst]]
    if op in ('e_mapn', 'e_filter'):
        # row operators over a list of PAIRS (const-compose's rewrite, a0c6084): the body's row [a, b] is recovered from
        # e_mapi / e_filteri's [i, [a, b]] as d_tail(flatten(input)). Only where the list's elements are pairs by
        # construction (zip, adjacent); elsewhere the original raises on non-row elements and the rewrite would not.
        body, lst = p[1], p[2]
        if not (isinstance(lst, list) and lst and lst[0] in ('zip', 'adjacent')):
            return None
        lst2 = translate(lst)
        if lst2 is None:
            return None
        b2 = substitute(body, ['d_tail', ['flatten', IN]])
        return ['e_mapi' if op == 'e_mapn' else 'e_filteri', b2, lst2]
    if op in STAGE_ONLY:
        return None
    out = [op]
    for c in p[1:]:
        t = translate(c) if isinstance(c, list) else c
        if t is None:
            return None
        out.append(t)
    return out


