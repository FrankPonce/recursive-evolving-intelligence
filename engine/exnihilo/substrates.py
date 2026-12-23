"""Incremental substrate candidates (EXPLORATORY; installed as trusted d_ domain operators, never in base cosmos.OPS).

Each level adds generic primitives a designer might supply (a human-designed architecture change, to be kept distinct
from what the engine learns). Constants are unary operators that ignore their argument (the DSL has no literals). Element operators are typed for
lists of numbers (the curriculum's domain).
  A1 structure : head, last, tail, init, singleton, take, drop, nth, cons, snoc
  A2 + numbers : constants 0..9, multiply, modulo, max, min, product
  A3 + logic   : greater, even, if on numbers / lists (eager: the DSL is pure, so evaluating both branches is safe)
"""
from exnihilo.cosmos import dump

def _n(v): return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 10 ** 9 else None


def _take(x, n): n = _n(n); return x[:max(0, n)] if n is not None else x
def _drop(x, n): n = _n(n); return x[max(0, n):] if n is not None else x
def _nth(x, n):
    n = _n(n)
    if not x or n is None: raise ValueError('nth')
    return x[n % len(x)]
def _num_list(x):
    if not all(_n(v) is not None for v in x): raise ValueError('numeric list required')
    return x


A1 = {
    'd_head': (('list',), 'number', lambda x: x[0] if x else (_ for _ in ()).throw(ValueError('empty'))),
    'd_last': (('list',), 'number', lambda x: x[-1] if x else (_ for _ in ()).throw(ValueError('empty'))),
    'd_tail': (('list',), 'list', lambda x: x[1:]),
    'd_init': (('list',), 'list', lambda x: x[:-1]),
    'd_single': (('number',), 'list', lambda v: [v]),
    'd_take': (('list', 'number'), 'list', _take),
    'd_drop': (('list', 'number'), 'list', _drop),
    'd_nth': (('list', 'number'), 'number', _nth),
    'd_cons': (('number', 'list'), 'list', lambda v, x: [v] + x),
    'd_snoc': (('list', 'number'), 'list', lambda x, v: x + [v]),
}
A2 = {**A1, **{f'd_k{i}': (('*',), 'number', (lambda i: lambda _: i)(i)) for i in range(10)},
      'd_mul': (('number', 'number'), 'number', lambda a, b: a * b),
      'd_mod': (('number', 'number'), 'number', lambda a, b: a % b if b else (_ for _ in ()).throw(ValueError('mod 0'))),
      'd_max': (('list',), 'number', lambda x: max(_num_list(x)) if x else (_ for _ in ()).throw(ValueError('empty'))),
      'd_min': (('list',), 'number', lambda x: min(_num_list(x)) if x else (_ for _ in ()).throw(ValueError('empty'))),
      'd_product': (('list',), 'number', lambda x: __import__('math').prod(_num_list(x)))}
A3 = {**A2,
      'd_gt': (('number', 'number'), 'bool', lambda a, b: a > b),
      'd_even': (('number',), 'bool', lambda a: a % 2 == 0),
      'd_ifn': (('bool', 'number', 'number'), 'number', lambda c, a, b: a if c else b),
      'd_ifl': (('bool', 'list', 'list'), 'list', lambda c, a, b: a if c else b)}
LEVELS = {'base': {}, 'A1': A1, 'A2': A2, 'A3': A3}


# ---- Higher-order level (HO): computations as arguments (first slot = function body over one element) ----
import contextlib
from exnihilo import cosmos as _cosmos

HIGHER_OPS = {
    'h_map': ('number', 'number', ('list',), 'list', lambda f, x: [f(e) for e in x]),
    'h_filter': ('number', 'bool', ('list',), 'list', lambda f, x: [e for e in x if f(e) is True]),
}


@contextlib.contextmanager
def higher_installed(ops):
    added = []
    for name, spec in (ops or {}).items():
        if name in _cosmos.HIGHER or name in _cosmos.OPS: raise ValueError('name taken')
        _cosmos.HIGHER[name] = spec; added.append(name)
    try: yield
    finally:
        for name in added: _cosmos.HIGHER.pop(name, None)


LEVELS.update({'A1+HO': A1, 'A3+HO': A3})
HO_LEVELS = {'A1+HO', 'A3+HO'}
