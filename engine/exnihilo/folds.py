"""Bounded structural recursion: folds over lists (docs/INVENTION_ENGINE.md section 45). Default off.

The pinned enumerator builds higher-order calls as [op, body, list] (one data argument), so the start value is fixed by
variant. The step body receives the pair [accumulator, element] and must return a number; its evaluation is charged to
the enclosing program's fuel (it runs through the kernel's own evaluator). Terminating by construction: one step per
element of a list the kernel already bounds.
  e_fold0   start 0; result: the final accumulator
  e_reduce  start = first element; the same step over the rest (an empty list is refused)
  e_scan0   start 0; result: the list of accumulators after each element
Step bodies come from the row body pools of exnihilo/typed.py (programs over a list input; here the two-element pair).
"""
import contextlib

from . import cosmos


def _num(v):
    if type(v) not in (int, float) or abs(v) > 1e12: raise ValueError('fold step must return a bounded number')
    return v


def _fold0(f, x):
    acc = 0
    for e in x: acc = _num(f([acc, e]))
    return acc


def _reduce(f, x):
    if not x: raise ValueError('reduce of an empty list')
    acc = x[0]
    for e in x[1:]: acc = _num(f([acc, e]))
    return acc


def _scan0(f, x):
    acc, out = 0, []
    for e in x: acc = _num(f([acc, e])); out.append(acc)
    return out


SPECS = {'e_fold0': ('list', 'number', ('list',), 'number', _fold0),
         'e_reduce': ('list', 'number', ('list',), 'number', _reduce),
         'e_scan0': ('list', 'number', ('list',), 'list', _scan0)}


@contextlib.contextmanager
def installed():
    added = []
    for name, spec in SPECS.items():
        if name in cosmos.HIGHER or name in cosmos.OPS: raise ValueError('name taken')
        cosmos.HIGHER[name] = spec; added.append(name)
    try: yield
    finally:
        for name in added: cosmos.HIGHER.pop(name, None)
