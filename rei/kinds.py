"""TYPES-1: taught Python functions on text, true/false, pairs, tuples and decimals, as operators of a front-door task (rei/types1.py).

A taught function declares its arguments and its result as Python annotations, for example ('list[tuple[str, int]]', 'str') -> 'int'. Inside REI
text is a list of character codes and a tuple is a list, so three things are needed, and nothing else:
  operator(fn, ins, out)      the kernel operator: takes the kernel's values, calls fn on Python's own, gives the kernel's back
  arguments(task, ins)        the programs that supply its arguments in this (encoded) task: the whole input, or selectors d_a<i><k>
  take, give                  the two conversions; plain code without imports, so a compiled program can carry them (inspect.getsource)
Annotations: int, bool, str, float, list[A], tuple[A, ...], tuple[A, B, ..]. Not: Optional, unions, dict, set, functions.
"""
import ast
import itertools

from rei import seqtypes as ST

KINDS = {'int': 'number', 'float': 'number', 'bool': 'bool'}


def parse(a):
    """'list[tuple[str, int]]' -> ('list', ('tuple', ('str',), ('int',))); 'tuple[int, ...]' -> ('tuple*', ('int',)). ValueError if not supported"""
    def one(n):
        if isinstance(n, ast.Name) and n.id in ('int', 'bool', 'str', 'float'): return (n.id,)
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id.lower() in ('list', 'tuple'):
            e = n.slice.elts if isinstance(n.slice, ast.Tuple) else [n.slice]
            if n.value.id.lower() == 'list' and len(e) == 1: return ('list', one(e[0]))
            if n.value.id.lower() == 'tuple':
                if len(e) == 2 and isinstance(e[1], ast.Constant) and e[1].value is ...: return ('tuple*', one(e[0]))
                return ('tuple', *map(one, e))
        raise ValueError(f'annotation not supported: {a}')
    return one(ast.parse(a, mode='eval').body)


def take(v, a):
    """a kernel value as the Python value of annotation a; ValueError if it is not one"""
    k = a[0]
    if k == 'int' and type(v) is int or k == 'float' and type(v) in (int, float): return v
    if k == 'bool' and (type(v) is bool or type(v) is int and v in (0, 1)): return bool(v)
    if type(v) is list:
        if k == 'str' and all(type(c) is int and 0 <= c <= 0x10FFFF for c in v): return ''.join(map(chr, v))
        if k == 'list': return [take(e, a[1]) for e in v]
        if k == 'tuple*': return tuple(take(e, a[1]) for e in v)
        if k == 'tuple' and len(v) == len(a) - 1: return tuple(take(e, i) for e, i in zip(v, a[1:]))
    raise ValueError('argument kind')


def give(v, a, inner=False):
    """a Python value of annotation a as the kernel holds it (true/false inside a sequence is 1/0); ValueError if it is not one or is too large"""
    k = a[0]
    if k == 'bool' and type(v) is bool: return int(v) if inner else v
    if (k == 'int' and type(v) is int or k == 'float' and type(v) in (int, float)) and abs(v) <= 10 ** 12: return v
    if k == 'str' and type(v) is str: return [ord(c) for c in v]
    if k == 'list' and type(v) is list or k == 'tuple*' and type(v) is tuple: return [give(e, a[1], True) for e in v]
    if k == 'tuple' and type(v) is tuple and len(v) == len(a) - 1:
        flat = all(i[0] in ('int', 'bool') for i in a[1:])             # one kind of number throughout: the front door reads it as a sequence
        return [give(e, i, flat) for e, i in zip(v, a[1:])]
    raise ValueError('result kind')


def kernel_kind(a): return KINDS.get(a[0], 'list')


def operator(fn, ins, out, charge=None):
    """(argument kinds, result kind, call) for cosmos.OPS. Any failure of fn is a ValueError. charge(values): called before fn with the kernel values"""
    ins = tuple(map(parse, ins)); out = parse(out)

    def call(*vs):
        xs = [take(v, a) for v, a in zip(vs, ins)]
        if charge is not None: charge(vs)
        try: y = fn(*xs)
        except Exception as e: raise ValueError(f'taught function: {type(e).__name__}') from None  # noqa: BLE001
        return give(y, out)
    return tuple(map(kernel_kind, ins)), kernel_kind(out), call


def fits(a, t):
    """may a position of type t (rei/seqtypes.py) hold values of annotation a?"""
    k = a[0]
    if k == 'int': return t == ST.Int
    if k == 'float': return t in (ST.Int, ST.Dec)
    if k == 'bool': return t in (ST.Bool, ST.Flag)
    if k == 'str': return t == ST.Str
    if t == ST.Str: return False
    if isinstance(t, ST.Seq): return all(fits(i, t.elem) or i == ('bool',) and t.elem == ST.Int and k == 'tuple' for i in a[1:])
    if not isinstance(t, ST.Tup): return False
    return len(t.items) == len(a) - 1 and all(map(fits, a[1:], t.items)) if k == 'tuple' else all(fits(a[1], i) for i in t.items)


def arguments(task, ins):
    """[(program, ..)]: every way to supply the arguments `ins` from an encoded task that carries its types, one program per argument, each part
    of the input at most once. [] if the task has no types or a part is missing. A function applied to the ELEMENTS of a list needs no entry
    here: the search does that by itself (e_map, h_map)."""
    tt = ST.task_types(task)
    if tt is None: return []
    from rei import lang_str
    t = tt[0]; short = {'number': 'n', 'list': 'l', 'bool': 'b'}
    have = [([lang_str.sel_name(i, short[ST.kernel_kind(p)]), ['input']], p) for i, p in enumerate(t.items)] if isinstance(t, ST.Tup) and t.pack else []
    have.append((['input'], t))
    ways = itertools.product(*[[(i, p) for i, (p, u) in enumerate(have) if fits(a, u)] for a in map(parse, ins)])
    return [tuple(p for _, p in w) for w in ways if len({i for i, _ in w}) == len(w)]


def result_fits(task, out):
    """does the function's result have the kind of the task's answers?"""
    tt = ST.task_types(task)
    return tt is not None and fits(parse(out), tt[1])
