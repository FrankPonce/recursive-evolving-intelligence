"""Language extension v1: rationals and two-number fold state (docs/INVENTION_ENGINE.md section 63). Default off.

  d_div    number, number -> number   true division; division by zero refused; exact results stay integers, others are
                                      rounded to 12 decimals (JSON-stable, deterministic)
  d_floor  number -> number
  e_fold2  [op, step, list]           state starts [0, 0]; step([s0, s1, element]) -> [a, b]; result: final state
                                      (a flat input, because the kernel types every list element as a number)
  e_fold2h [op, step, list]           state starts [x0, x0] (first element), folds the rest; empty list refused
Steps run through the kernel's evaluator, so they are charged to the enclosing evaluation's fuel; every state component
is bounded (|v| <= 1e12). Pairs already exist (pair, zip, typed.e_map / e_mapn over pairs).
"""
import contextlib

from . import cosmos

BOUND = 1e12


def _num(v):
    if type(v) not in (int, float) or abs(v) > BOUND: raise ValueError('bounded number required')
    return v


def _div(a, b):
    _num(a); _num(b)
    if b == 0: raise ValueError('division by zero')
    if type(a) is int and type(b) is int and a % b == 0: return a // b
    return _num(round(a / b, 12))


def _floor(a):
    _num(a)
    import math
    return int(math.floor(a))


def _state(v):
    if not (isinstance(v, list) and len(v) == 2): raise ValueError('fold2 step must return two numbers')
    return [_num(v[0]), _num(v[1])]


def _fold2(f, x):
    s = [0, 0]
    for e in x: s = _state(f([s[0], s[1], e]))
    return s


def _fold2h(f, x):
    if not x: raise ValueError('fold2h of an empty list')
    s = [_num(x[0]), _num(x[0])]
    for e in x[1:]: s = _state(f([s[0], s[1], e]))
    return s


OPS = {'d_div': (('number', 'number'), 'number', _div), 'd_floor': (('number',), 'number', _floor)}
HIGHER = {'e_fold2': ('list', 'list', ('list',), 'list', _fold2), 'e_fold2h': ('list', 'list', ('list',), 'list', _fold2h)}


@contextlib.contextmanager
def installed():
    added_o, added_h = [], []
    for name, spec in OPS.items():
        if name in cosmos.OPS or name in cosmos.HIGHER: raise ValueError('name taken')
        cosmos.OPS[name] = spec; added_o.append(name)
    for name, spec in HIGHER.items():
        if name in cosmos.OPS or name in cosmos.HIGHER: raise ValueError('name taken')
        cosmos.HIGHER[name] = spec; added_h.append(name)
    try: yield
    finally:
        for n in added_o: cosmos.OPS.pop(n, None)
        for n in added_h: cosmos.HIGHER.pop(n, None)
