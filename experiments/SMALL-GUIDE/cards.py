"""Operator cards: facts mined by running an operator (docs/research/small-guide.md, candidate 1). Reference definition.

  card = mine(fn, kinds, out, name)     run fn on seeded random typed arguments; keep, per argument slot, the relations
                                        that were NEVER violated and that unrelated pairs often violate
  masks = pool_masks(values, target)    per relation, a bitset over the pool: "holds, or is undefined, on every example"
  ids = survivors(card, slot, masks)    AND of the masks the card requires
  key = partner(card, a, target)        for two-argument operators: what the second argument must be, per example

A relation is a function (argument, result) -> True / False / None (None = not defined for these kinds: never excludes).
In a search the target plays the result. The facts are NECESSARY conditions observed on the inputs tried, not proofs:
0 violations in n runs bounds the violation rate at about 3 / n (95 %). So a card may DEFER a candidate, never delete it,
and a mined filter is reported apart from an exact one. Pure Python, deterministic, imports nothing from REI.
"""
import hashlib
import random
from collections import Counter

VERSION = 'cards-v1'
RUNS, ATTEMPTS = 2000, 12000
MIN_DEFINED = 200          # a fact needs this many runs in which it was defined
MIN_SELECTIVE = 0.05       # and must fail for at least this share of unrelated (argument, result) pairs
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)


def kind(v):
    return ('bool' if type(v) is bool else 'number' if type(v) in (int, float) else 'list' if isinstance(v, list) else 'other')


def _flat(v):
    """A list of numbers: the relations below are defined on these only (nested lists: undefined, never excluded)."""
    return all(type(e) in (int, float) for e in v)


def _subseq(s, t):
    it = iter(t)
    return all(any(e == f for f in it) for e in s)


def _block(s, t):
    return any(t[i:i + len(s)] == s for i in range(len(t) - len(s) + 1))


def _multi(s, t):
    return not (Counter(s) - Counter(t))


def _function(a, y):
    m = {}
    return all(m.setdefault(p, q) == q for p, q in zip(a, y))


LL = {  # argument list a, result list y
    'len_eq': lambda a, y: len(y) == len(a), 'len_le': lambda a, y: len(y) <= len(a), 'len_ge': lambda a, y: len(y) >= len(a),
    'len_minus_1': lambda a, y: len(y) == max(0, len(a) - 1), 'len_plus_1': lambda a, y: len(y) == len(a) + 1,
    'len_half': lambda a, y: len(y) == (len(a) + 1) // 2,
    'y_set_in_a': lambda a, y: set(y) <= set(a), 'a_set_in_y': lambda a, y: set(a) <= set(y),
    'y_multi_in_a': lambda a, y: _multi(y, a), 'a_multi_in_y': lambda a, y: _multi(a, y),
    'y_subseq_a': lambda a, y: _subseq(y, a), 'a_subseq_y': lambda a, y: _subseq(a, y),
    'y_block_a': lambda a, y: _block(y, a), 'a_block_y': lambda a, y: _block(a, y),
    'y_prefix_a': lambda a, y: a[:len(y)] == y, 'a_prefix_y': lambda a, y: y[:len(a)] == a,
    'y_suffix_a': lambda a, y: len(y) <= len(a) and a[len(a) - len(y):] == y,
    'a_suffix_y': lambda a, y: len(a) <= len(y) and y[len(y) - len(a):] == a,
    'max_le': lambda a, y: max(y) <= max(a) if a and y else None, 'min_ge': lambda a, y: min(y) >= min(a) if a and y else None,
    'pointwise_ge': lambda a, y: all(q >= p for p, q in zip(a, y)) if len(a) == len(y) else None,
    'pointwise_le': lambda a, y: all(q <= p for p, q in zip(a, y)) if len(a) == len(y) else None,
    'elementwise': lambda a, y: _function(a, y) if len(a) == len(y) else None,
    'same_head': lambda a, y: a[0] == y[0] if a and y else None, 'same_last': lambda a, y: a[-1] == y[-1] if a and y else None,
}
LN = {  # argument list a, result number y
    'y_in_a': lambda a, y: y in a, 'y_le_max': lambda a, y: y <= max(a) if a else None,
    'y_ge_min': lambda a, y: y >= min(a) if a else None, 'y_is_len': lambda a, y: y == len(a), 'y_le_len': lambda a, y: y <= len(a),
}
NL = {  # argument number a, result list y
    'a_in_y': lambda a, y: a in y, 'a_is_head': lambda a, y: bool(y) and y[0] == a, 'a_is_last': lambda a, y: bool(y) and y[-1] == a,
    'len_is_a': lambda a, y: len(y) == a, 'len_le_a': lambda a, y: len(y) <= max(0, a),
}
NN = {  # argument number a, result number y
    'num_ge': lambda a, y: y >= a, 'num_le': lambda a, y: y <= a, 'num_eq': lambda a, y: y == a,
    'a_divides_y': lambda a, y: (y == 0 if a == 0 else y % a == 0), 'abs_le': lambda a, y: abs(y) <= abs(a), 'abs_ge': lambda a, y: abs(y) >= abs(a),
}
TABLE = {('list', 'list'): LL, ('list', 'number'): LN, ('number', 'list'): NL, ('number', 'number'): NN}
IMAGE = {  # about the result alone: if the target violates one, the operator cannot be the last step
    'sorted': lambda y: all(p <= q for p, q in zip(y, y[1:])), 'distinct': lambda y: len(set(y)) == len(y),
    'nonempty': lambda y: len(y) > 0, 'nonnegative': lambda y: all(e >= 0 for e in y),
}
RELATIONS = tuple(sorted(f'{k[0][0]}{k[1][0]}:{r}' for k, t in TABLE.items() for r in t))


def holds(rel, a, y):
    """One relation on one (argument, result) pair: True, False or None (undefined)."""
    pair, name = rel.split(':')
    ks = {'l': 'list', 'n': 'number'}
    if (kind(a), kind(y)) != (ks[pair[0]], ks[pair[1]]) or any(isinstance(v, list) and not _flat(v) for v in (a, y)):
        return None
    return TABLE[ks[pair[0]], ks[pair[1]]][name](a, y)


# ---- joint facts: what the second argument must be, given the first and the result ------------------------------------------
# name: (value of b that is compared, the value required given a and y; None = no constraint, False = impossible)
def _rest(a, y):
    return len(y) - len(a) if len(y) >= len(a) else False


JOINT = {
    'len_sum': (len, _rest),
    'len_min': (len, lambda a, y: len(y) if len(y) < len(a) else None if len(y) == len(a) else False),
    'len_take': (lambda b: max(0, b), lambda a, y: len(y) if len(y) < len(a) else None if len(y) == len(a) else False),
    'len_drop': (lambda b: max(0, b), lambda a, y: len(a) - len(y) if 0 < len(y) <= len(a) else None if not y else False),
}


def _joint_ok(name, a, b, y):
    of, need = JOINT[name]
    if not isinstance(a, list) or not isinstance(y, list) or isinstance(b, list) != (of is len):
        return None
    n = need(a, y)
    return None if n is None else False if n is False else of(b) == n


# ---- mining ---------------------------------------------------------------------------------------------------------------
def _number(r):
    return r.choice((r.randint(-9, 20), r.randint(0, 9), r.randint(0, 99), r.randint(-50, 50), 0, 1))


def _list(r):
    lo, hi = r.choice(((-9, 20), (0, 9), (0, 3), (0, 99), (-50, 50)))
    v = [r.randint(lo, hi) for _ in range(r.choice((0, 1, 2, 3, 4, 5, 6, 7, 8)))]
    return sorted(v) if r.random() < .15 else v


def _arg(r, k, before):
    if k == 'list':
        lists = [b for b in before if isinstance(b, list)]
        if lists and r.random() < .3:                    # related arguments, so that chance facts get violated
            b = lists[0]; return r.choice((b[1:], b[::-1], list(b), sorted(b), [e + 1 for e in b]))
        return _list(r)
    if k == 'bool':
        return r.random() < .5
    return _number(r)


def mine(fn, kinds, out, name, runs=RUNS, attempts=ATTEMPTS):
    """The card of fn: arguments of the given kinds ('list', 'number', 'bool') to a result of kind `out`. An operator with
    another kind gets an empty card, that is, no filter."""
    card = {'version': VERSION, 'name': name, 'kinds': list(kinds), 'out': out, 'runs': 0, 'slots': [[] for _ in kinds], 'joint': [],
            'image': [], 'counts': [{} for _ in kinds]}
    if out not in ('list', 'number') or any(k not in ('list', 'number', 'bool') for k in kinds):
        return card
    r = random.Random(int(hashlib.sha256(f'{VERSION}:{name}'.encode()).hexdigest()[:16], 16))
    rows = []
    for _ in range(attempts):
        if len(rows) == runs:
            break
        args = []
        for k in kinds:
            args.append(_arg(r, k, args))
        try:
            y = fn(*[list(a) if isinstance(a, list) else a for a in args])
        except ERR:
            continue
        if kind(y) == out:
            rows.append((args, y))
    card['runs'] = len(rows)
    other = [rows[(i * 7 + 3) % len(rows)][1] for i in range(len(rows))] if rows else []      # results of unrelated runs
    for s in range(len(kinds)):
        for rel in RELATIONS:
            got = [holds(rel, a[s], y) for a, y in rows]
            d = sum(g is not None for g in got); t = sum(g is True for g in got)
            if d:
                card['counts'][s][rel] = [t, d]
            if d < MIN_DEFINED or t < d:
                continue
            un = [u for u in (holds(rel, a[s], y) for (a, _), y in zip(rows, other)) if u is not None]
            if un and sum(u is False for u in un) >= MIN_SELECTIVE * len(un):
                card['slots'][s].append(rel)
    if len(kinds) == 2:
        for j in JOINT:
            got = [g for g in (_joint_ok(j, a[0], a[1], y) for a, y in rows) if g is not None]
            if len(got) >= MIN_DEFINED and all(got):
                card['joint'].append(j)
    if out == 'list':
        flat = [y for _, y in rows if _flat(y)]
        card['image'] = [i for i, f in IMAGE.items() if len(flat) >= MIN_DEFINED and len(flat) == len(rows) and all(map(f, flat))]
    return card


# ---- use in a search ----------------------------------------------------------------------------------------------------------
def pool_masks(values, target):
    """values: per pool entry, its outputs on the examples; target: the wanted outputs. {relation: int bitset over the pool}."""
    masks = {}
    for rel in RELATIONS:
        m = 0
        for i, v in enumerate(values):
            if all(holds(rel, a, y) is not False for a, y in zip(v, target)):
                m |= 1 << i
        masks[rel] = m
    return masks


def possible(card, target):
    """False if the target violates a fact about the operator's results: then it is not the last step."""
    return all(IMAGE[i](y) for i in card['image'] for y in target if isinstance(y, list) and _flat(y))


def survivors(card, slot, masks, n):
    m = (1 << n) - 1
    for rel in card['slots'][slot]:
        m &= masks[rel]
    return m


def partner(card, a, target):
    """Per joint fact: the required length (or number) of the second argument on each example; None = free on that example.
    Returns None if the first argument is impossible. The caller looks the keys up in an index over the pool."""
    keys = {}
    for j in card['joint']:
        need = [JOINT[j][1](x, y) if isinstance(x, list) and isinstance(y, list) else None for x, y in zip(a, target)]
        if any(k is False for k in need):
            return None
        keys[j] = tuple(need)
    return keys
