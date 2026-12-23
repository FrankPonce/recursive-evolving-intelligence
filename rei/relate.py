"""RELATE-1: a small, domain-independent library of relational properties computed from visible cases (Astra, P1).

Relations are computed for each visible case (x, y), and a task's RELATIONAL SIGNATURE is the set of relations that
hold in every case. Two uses, kept separate:

  sound pruning      `admissible(signature, xs, outs)`: a candidate whose outputs on the visible inputs violate a relation
                     every target satisfies cannot be the FINAL answer. Sound for whole-solution candidates (an exact
                     recall shortlist); never applied to components, which may legitimately break a relation.
  heuristic ranking  `similarity(sig_a, sig_b)`: Jaccard similarity of two signatures, used for structural retrieval
                     (rank memories by how much the relations of their behaviour on the task's inputs resemble the
                     task's own). A ranking signal only; it never excludes anything.

Relation families: equality; length relations; prefix / suffix; containment (subsequence); membership; permutation;
order (sorted, reversed-sorted); adjacency (length - 1, pairs of neighbours); positional correspondence (same length,
element-wise function of the element); repetition (duplicates, x repeated); symmetry (palindrome, reverse of x);
periodicity; transition consistency (one value-to-value map across all cases).

Sequences are plain Python lists here. `as_sequence` is the adapter point for LANG-STR's shared types (rei/seqtypes.py)
when they land; the relations themselves do not depend on the element type beyond equality and order.
"""
from __future__ import annotations


def as_sequence(v):
    """Adapter point for LANG-STR's shared sequence types (rei/seqtypes.py, pending): plain lists for now."""
    return list(v) if isinstance(v, (list, tuple)) else None


def _subseq(s, t):
    i = 0
    for v in t:
        if i < len(s) and v == s[i]:
            i += 1
    return i == len(s)


def _period(s):
    for p in range(1, len(s) // 2 + 1):
        if all(s[i] == s[i % p] for i in range(len(s))):
            return p
    return None


def _ordered(s, key=None):
    try:
        return all(a <= b for a, b in zip(s, s[1:]))
    except TypeError:
        return False


def case_relations(x, y):
    """Relations that hold for one visible case (names only)."""
    x, y = as_sequence(x), as_sequence(y)
    if x is None or y is None:
        return frozenset()
    r = set()
    if y == x:
        r.add('equal')
    lx, ly = len(x), len(y)
    r.add('len=' if ly == lx else 'len<' if ly < lx else 'len>')
    if ly == lx - 1:
        r.add('len-1 (adjacency)')
    if ly == 1:
        r.add('len 1')
    if ly and x[:ly] == y:
        r.add('prefix')
    if ly and x[lx - ly:] == y:
        r.add('suffix')
    if _subseq(y, x):
        r.add('subsequence')
    try:
        if set(y) <= set(x):
            r.add('membership')
        if sorted(x) == sorted(y):
            r.add('permutation')
    except TypeError:
        pass
    if _ordered(y):
        r.add('output sorted')
    if _ordered(y[::-1]):
        r.add('output sorted desc')
    if y == x[::-1]:
        r.add('reverse of input')
    if y == y[::-1] and ly > 1:
        r.add('palindrome')
    if len(set(map(repr, y))) < ly:
        r.add('output repeats')
    if ly > lx and lx and ly % lx == 0 and y == x * (ly // lx):
        r.add('input repeated')
    p = _period(y)
    if p is not None and ly >= 2 * p:
        r.add('periodic')
    return frozenset(r)


def signature(xs, ys):
    """Relations holding in EVERY case, plus 'positional' and 'transition consistent' (cross-case properties)."""
    per = [case_relations(x, y) for x, y in zip(xs, ys)]
    if not per:
        return frozenset()
    sig = set(frozenset.intersection(*per))
    if all(isinstance(x, list) and isinstance(y, list) and len(x) == len(y) for x, y in zip(xs, ys)):
        m, ok = {}, True
        for x, y in zip(xs, ys):
            for a, b in zip(x, y):
                if m.setdefault(repr(a), repr(b)) != repr(b):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            sig.add('positional / transition consistent')
    return frozenset(sig)


SOUND = ('len=', 'len<', 'len>', 'len-1 (adjacency)', 'len 1', 'membership', 'permutation', 'output sorted',
         'output sorted desc', 'palindrome', 'subsequence', 'prefix', 'suffix', 'equal', 'reverse of input',
         'input repeated', 'output repeats', 'periodic')


def admissible(task_signature, xs, outs):
    """Sound pruning for WHOLE-SOLUTION candidates: False if the candidate's outputs violate a per-case relation that
    every target satisfies (such a candidate cannot reproduce the targets). Cross-case properties are not used here."""
    need = [r for r in task_signature if r in SOUND]
    if not need:
        return True
    for x, o in zip(xs, outs):
        rel = case_relations(x, o)
        if any(r not in rel for r in need):
            return False
    return True


def similarity(a, b):
    """Jaccard similarity of two relational signatures (heuristic ranking only)."""
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)
