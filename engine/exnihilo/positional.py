"""Language extension v2: positions, windows, running state, bounded fixed points (docs/INVENTION_ENGINE.md 69.1).
Default off; an installed() context like folds and numeric (the kernel, cosmos.py, is pinned).

Bodies receive FLAT lists of numbers (the kernel types every list element as a number):
  e_mapi    [op, body, list]  body([i, x]) -> number, for each element; i counts from 0
  e_mapw    [op, body, list]  body([left, x, right]) -> number; at the edges the missing neighbour is x itself
  e_filteri [op, body, list]  keep x where body([i, x]) is True
  e_filterw [op, body, list]  keep x where body([left, x, right]) is True (edges padded with x)
  e_scan2   [op, body, list]  state [0, 0]; body([s0, s1, x]) -> [a, b]; output: the list of a after each element
  e_scan2h  [op, body, list]  state [x0, x0]; output starts with x0, then a after each later element; empty refused
  e_fix     [op, body, list]  body: list -> list, applied until the list stops changing, at most 16 times; refused if
                              it has not settled by then
Plus one first-order op:
  d_nsort   [op, list]        numeric ascending sort (the kernel's `sort` compares serialized text, so 10 < 2 there)
Every step runs through the kernel's evaluator (charged to the enclosing fuel); numbers are bounded (|v| <= 1e12).
"""
import contextlib

from . import cosmos

BOUND, FIX_MAX = 1e12, 16


def _num(v):
    if type(v) not in (int, float) or abs(v) > BOUND: raise ValueError('bounded number required')
    return v


def _bool(v):
    if type(v) is not bool: raise ValueError('predicate must return a bool')
    return v


def _win(x, i): return [x[i - 1] if i > 0 else x[i], x[i], x[i + 1] if i + 1 < len(x) else x[i]]


def _mapi(f, x): return [_num(f([i, e])) for i, e in enumerate(x)]
def _mapw(f, x): return [_num(f(_win(x, i))) for i in range(len(x))]
def _filteri(f, x): return [e for i, e in enumerate(x) if _bool(f([i, e]))]
def _filterw(f, x): return [x[i] for i in range(len(x)) if _bool(f(_win(x, i)))]


def _pair(v):
    if not (isinstance(v, list) and len(v) == 2): raise ValueError('scan2 step must return two numbers')
    return [_num(v[0]), _num(v[1])]


def _scan2(f, x):
    s, out = [0, 0], []
    for e in x: s = _pair(f([s[0], s[1], e])); out.append(s[0])
    return out


def _scan2h(f, x):
    if not x: raise ValueError('scan2h of an empty list')
    s = [_num(x[0]), _num(x[0])]; out = [s[0]]
    for e in x[1:]: s = _pair(f([s[0], s[1], e])); out.append(s[0])
    return out


def _fix(f, x):
    cur = x
    for _ in range(FIX_MAX):
        nxt = f(cur)
        if not isinstance(nxt, list): raise ValueError('fix body must return a list')
        if nxt == cur: return cur
        cur = nxt
    raise ValueError('fixed point not reached within 16 steps')


def _nsort(x):
    if not all(type(v) in (int, float) for v in x): raise ValueError('numeric sort needs numbers')
    return sorted(x)


# The kernel's `sort` orders by serialized text (sorted(x, key=dump)), so [10, 2, -3] -> [-3, 10, 2]; cosmos.py is pinned.
OPS = {'d_nsort': (('list',), 'list', _nsort)}

HIGHER = {'e_mapi': ('list', 'number', ('list',), 'list', _mapi), 'e_mapw': ('list', 'number', ('list',), 'list', _mapw),
          'e_filteri': ('list', 'bool', ('list',), 'list', _filteri), 'e_filterw': ('list', 'bool', ('list',), 'list', _filterw),
          'e_scan2': ('list', 'list', ('list',), 'list', _scan2), 'e_scan2h': ('list', 'list', ('list',), 'list', _scan2h),
          'e_fix': ('list', 'list', ('list',), 'list', _fix)}


@contextlib.contextmanager
def installed():
    added = []
    for table, items in ((cosmos.OPS, OPS), (cosmos.HIGHER, HIGHER)):
        for name, spec in items.items():
            if name in cosmos.OPS or name in cosmos.HIGHER: raise ValueError('name taken')
            table[name] = spec; added.append((table, name))
    try: yield
    finally:
        for table, n in added: table.pop(n, None)
