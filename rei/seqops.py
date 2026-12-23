"""Primitives of REI's shared type system (rei/seqtypes.py; interface v0, 2026-12-20). Kernel implementations.

Two groups, both installed as trusted `d_` domain operators by `installed()` (scoped; nothing is installed otherwise):
  generic over any EQ element type (ints, chars, tokens, states alike; runtime values are kernel numbers / lists):
    d_runs(xs)          maximal runs of equal neighbours            [1,1,2,1] -> [[1,1],[2],[1]]
    d_member(xs, v)     v in xs                                     (Bool)
    d_count(xs, v)      xs.count(v)                                 (Int)
    d_remove(xs, v)     [e for e in xs if e != v]
    d_split(xs, sep)    split at every occurrence of the non-empty sub-sequence sep (str.split(sep) on code lists)
    d_join(rows, sep)   sep.join(rows) on sequences (rows: a list of lists)
    d_rhead / d_rlast   first / last row of a list of rows (a row, unlike d_head, which is declared a number)
  string-specific (elements are Unicode code points; Python str semantics on chr(c)):
    d_cdigit d_calpha d_cupper d_clower d_cspace    chr(c).isdigit() ... (Bool)
    d_cup d_clow d_cswap                            ord(chr(c).upper()) ...; a mapping that would change the length
                                                    (e.g. 'ß'.upper() == 'SS') leaves the character unchanged
    d_words(s)          str.split() (whitespace runs) as rows of codes
    d_parse(s)          int(the string), at most 40 characters
    d_fmt(n)            str(n) as codes (int or float, not bool)
    d_ksp(_)            the one-character string ' ' as codes: [32]
Element equality is the kernel's (Python ==, with type: True != 1 is enforced by refusing bools inside sequences
where a number is required). Every error is a ValueError with a fixed message (transcribed in rei/to_python.py).
"""
from __future__ import annotations

import contextlib

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402


def _seq(x):
    if not isinstance(x, list): raise ValueError('sequence required')
    return x


def _rows(x):
    if not isinstance(x, list) or not all(isinstance(r, list) for r in x): raise ValueError('rows required')
    return x


def _code(c):
    if type(c) is not int or not 0 <= c <= 0x10FFFF: raise ValueError('char code required')
    return c


def _codes(s):
    if not isinstance(s, list): raise ValueError('char codes required')
    for c in s: _code(c)
    return s


def _same(a, b):
    return type(a) is type(b) and a == b if (type(a) is bool or type(b) is bool) else a == b


def _runs(xs):
    out = []
    for e in _seq(xs):
        if out and _same(out[-1][-1], e): out[-1].append(e)
        else: out.append([e])
    return out


def _member(xs, v): return any(_same(e, v) for e in _seq(xs))
def _count(xs, v): return sum(1 for e in _seq(xs) if _same(e, v))
def _remove(xs, v): return [e for e in _seq(xs) if not _same(e, v)]


def _split(xs, sep):
    _seq(xs); _seq(sep)
    if not sep: raise ValueError('empty separator')
    out, cur, i, k = [], [], 0, len(sep)
    while i < len(xs):
        if all(_same(xs[i + j], sep[j]) for j in range(k)) if i + k <= len(xs) else False:
            out.append(cur); cur = []; i += k
        else:
            cur.append(xs[i]); i += 1
    out.append(cur)
    return out


def _join(rows, sep):
    _rows(rows); _seq(sep)
    if sum(len(r) for r in rows) + len(sep) * max(0, len(rows) - 1) > cosmos.MAX_ITEMS: raise ValueError('collection bound')
    out = []
    for i, r in enumerate(rows):
        if i: out.extend(sep)
        out.extend(r)
    return out


def _rhead(x):
    if not isinstance(x, list) or not x or not isinstance(x[0], list): raise ValueError('row required')
    return x[0]


def _rlast(x):
    if not isinstance(x, list) or not x or not isinstance(x[-1], list): raise ValueError('row required')
    return x[-1]


def _cdigit(c): return chr(_code(c)).isdigit()
def _calpha(c): return chr(_code(c)).isalpha()
def _cupper(c): return chr(_code(c)).isupper()
def _clower(c): return chr(_code(c)).islower()
def _cspace(c): return chr(_code(c)).isspace()


def _case(c, f):
    u = f(chr(_code(c)))
    return ord(u) if len(u) == 1 else c


def _cup(c): return _case(c, str.upper)
def _clow(c): return _case(c, str.lower)
def _cswap(c): return _case(c, str.swapcase)


def _words(s): return [[ord(ch) for ch in w] for w in ''.join(chr(c) for c in _codes(s)).split()]


def _parse(s):
    if len(_codes(s)) > 40: raise ValueError('int parse')
    try:
        return int(''.join(chr(c) for c in s))
    except ValueError:
        raise ValueError('int parse') from None


def _fmt(n):
    if type(n) not in (int, float): raise ValueError('number required')
    return [ord(ch) for ch in str(n)]


def _ksp(_): return [32]


N, L, B, ANY = 'number', 'list', 'bool', '*'
GENERIC = {
    'd_runs': ((L,), L, _runs), 'd_member': ((L, ANY), B, _member), 'd_count': ((L, ANY), N, _count),
    'd_remove': ((L, ANY), L, _remove), 'd_split': ((L, L), L, _split), 'd_join': ((L, L), L, _join),
    'd_rhead': ((L,), L, _rhead), 'd_rlast': ((L,), L, _rlast),
}
STRING = {
    'd_cdigit': ((N,), B, _cdigit), 'd_calpha': ((N,), B, _calpha), 'd_cupper': ((N,), B, _cupper),
    'd_clower': ((N,), B, _clower), 'd_cspace': ((N,), B, _cspace),
    'd_cup': ((N,), N, _cup), 'd_clow': ((N,), N, _clow), 'd_cswap': ((N,), N, _cswap),
    'd_words': ((L,), L, _words), 'd_parse': ((L,), N, _parse), 'd_fmt': ((N,), L, _fmt), 'd_ksp': ((ANY,), L, _ksp),
}
ALL = {**GENERIC, **STRING}


@contextlib.contextmanager
def installed(groups=('generic', 'string')):
    ops = {**(GENERIC if 'generic' in groups else {}), **(STRING if 'string' in groups else {})}
    added = []
    try:
        for name, spec in ops.items():
            if name in cosmos.OPS or name in cosmos.HIGHER: raise ValueError(f'name taken: {name}')
            cosmos.OPS[name] = spec; added.append(name)
        yield
    finally:
        for n in added: cosmos.OPS.pop(n, None)
