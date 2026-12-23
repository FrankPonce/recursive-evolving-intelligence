"""Shared split for guide experiments (SMALL-GUIDE bake-off, GUIDE-2). Pure functions, no search, no material read.
Protocol: docs/research/small-guide/BAKEOFF-PROTOCOL.md. Change nothing here after a freeze: import it.

  family(program)        sha256 of [root operator, sorted root operators of its children]; constants and inputs are
                         folded, taught entries count as one kind, so a family is a program skeleton, not a program
  part(program, world)   'train' | 'val' | 'test' | 'new_ops' | None (None: discard, family and world disagree)
  HELD_OUT_BASE          base operators that never occur in a training or validation target
  held_out_entries(names) the taught entries held out in the same way (16, by hash)
"""
import hashlib
import json

SALT = 'small-guide-split-v1'
# The 4 eligible operators with the smallest sha256(SALT + ':op:' + name). Eligible: computes something from a list or
# two numbers. Not eligible: constants, accessors every program needs, conversions, higher-order operators.
ELIGIBLE = ('abs', 'adjacent', 'concat', 'd_drop', 'd_every2', 'd_fdiv', 'd_init', 'd_max', 'd_min', 'd_mod', 'd_mul',
            'd_nsort', 'd_nth', 'd_product', 'd_scan', 'd_snoc', 'd_tail', 'd_take', 'delta', 'intersect', 'reverse',
            'sort', 'subtract', 'sum', 'unique', 'zip')


def _h(*parts):
    return int(hashlib.sha256(json.dumps([SALT, *parts], sort_keys=True).encode()).hexdigest()[:12], 16)


def _op_h(name):
    return hashlib.sha256(f'{SALT}:op:{name}'.encode()).hexdigest()


HELD_OUT_BASE = tuple(sorted(sorted(ELIGIBLE, key=_op_h)[:4]))


def held_out_entries(names, k=16):
    return tuple(sorted(sorted(names, key=_op_h)[:k]))


def constant(p):
    """A number built only from digit constants (REI writes 30 as 3 * 5 * 2): one constant, whatever operators spell it."""
    if p[0].startswith('d_k') and len(p[0]) == 4 or p[0].startswith('c_'):
        return True
    return p[0] in ('add', 'subtract', 'd_mul') and all(constant(c) for c in p[1:])


def _kind(p):
    op = p[0]
    return 'K' if constant(p) else 'x' if op == 'input' else 'L' if op.startswith('d_l') and len(op) == 11 else op


def ops(p):
    """Operators that compute something in p (constant expressions excluded)."""
    if constant(p):
        return set()
    return {p[0]}.union(*(ops(c) for c in p[1:] if isinstance(c, list)))


def family(p):
    kids = [_kind(c) for c in p[1:] if isinstance(c, list) and c]
    return hashlib.sha256(json.dumps([_kind(p), sorted(kids)]).encode()).hexdigest()[:12]


def part(p, world, entries=()):
    """Family AND world must fall in the same part, so parts share neither a family nor an input set (about 38 % of the
    pairs are kept; targets are plentiful). new_ops: any target using a held-out operator, on test worlds only."""
    w = _h('world', world) % 10
    wp = 'train' if w < 5 else 'val' if w < 7 else 'test'
    if ops(p) & (set(HELD_OUT_BASE) | set(entries)):
        return 'new_ops' if wp == 'test' else None
    f = _h('family', family(p)) % 10
    fp = 'train' if f < 5 else 'val' if f < 7 else 'test'
    return wp if wp == fp else None
