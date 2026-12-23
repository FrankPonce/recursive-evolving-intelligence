"""REI-to-Python compiler (EXT-3, 2026-12-20). Translation only: algorithm discovery stays entirely inside REI.

`compile_program(program, profile, library)` turns a program term that REI found (the inert JSON tree executed by the
pinned kernel, `exnihilo.cosmos.execute`) into the source of a standalone Python module that defines one function,
`rei_program(x)`. The module imports only the standard library (json, math, collections). It does not import REI, the
engine or rei_native, and it embeds no search, so it can be run in the same isolated harness as language-model code.

Semantics preserved: the full observable behavior of `cosmos.execute(program, x, {})` in the operator context the
program was found in, for EVERY JSON input x, not only integer lists:
  * the same return value (identical `json.dumps` and identical `repr`, so int vs float vs bool and record key order
    all match);
  * an exception wherever the kernel raises, of the same class with the same message (bounded-value checks on the input
    and on every intermediate result, the size/depth limits, the type check `infer` performs for the actual input kind,
    the 256-node fuel per execution including fuel spent inside higher-order bodies, the output-kind check, every
    operator's own refusals, and the strict-v1 wrapper's TypeRejected / ResourceRejected);
  * the kernel's evaluation order (pre-order fuel ticks, arguments left to right, data arguments of a higher-order
    operator before its body runs), so the FIRST error raised is the same one.
Not preserved (by design): the work meter (`cosmos._meter`, accounting only) and strict-v1's diagnostic counters.

How it works. The kernel's checks that depend only on the program (size, depth, the type inference for each of the six
JSON input kinds) are evaluated here, at compile time, into two small tables; the dynamic part becomes straight-line
Python: one statement per node, a fuel tick per node visit, a nested function per higher-order body (closures share
the fuel counter), and one compiled function per named library entry, each with its own prologue and fresh fuel,
exactly as the kernel runs an entry (a nested `execute` call, rei/solver.py `Rei._named`). Operator implementations
are emitted from RUNTIME, a transcription of the kernel's operator tables; only the blocks a program needs are emitted.

Profiles: the operator context a program runs in (reasoning.fits / solver._ok_own decide it from the finding component):
  own      REI's own components (deduce, bidir): language v2 + REI's extras + A3 + h_map/h_filter, no strict mode
  reibest  REI-best peers (macfac-v1, conceptgraph-v1, decompose-*): the same plus folds, numeric (d_div, d_floor,
           e_fold2*), typed row operators (e_map, e_mapn, e_filter), all wrapped by strict-v1
`profile_for(via)` maps a solve result's 'via' to its profile. `check_tables()` verifies that the signature tables here
equal the live kernel tables in both contexts (a structural test; the differential test checks behavior:
experiments/EXT-3/to_python_diff.py, tests/test_to_python.py).
"""
from __future__ import annotations

import re

MAX_NODES, MAX_DEPTH, FUEL, EVAL_DEPTH = 48, 9, 256, 24
KINDS = ('number', 'text', 'list', 'record', 'bool', 'null')

# ---- signatures (transcribed; check_tables() compares them with the live kernel) ---------------------------------------
_BASE = {
    'reverse': (('list',), 'list'), 'unique': (('list',), 'list'), 'sort': (('list',), 'list'),
    'histogram': (('list',), 'record'), 'adjacent': (('list',), 'list'), 'graph': (('list',), 'record'),
    'columns': (('list',), 'record'), 'flatten': (('list',), 'list'), 'length': (('*',), 'number'),
    'sum': (('list',), 'number'), 'delta': (('list',), 'list'), 'keys': (('record',), 'list'),
    'values': (('record',), 'list'), 'rows': (('record',), 'list'), 'items': (('record',), 'list'),
    'words': (('text',), 'list'), 'lines': (('text',), 'list'), 'chars': (('text',), 'list'),
    'lower': (('text',), 'text'), 'render': (('*',), 'text'), 'abs': (('number',), 'number'),
    'add': (('number', 'number'), 'number'), 'subtract': (('number', 'number'), 'number'),
    'concat': (('list', 'list'), 'list'), 'intersect': (('list', 'list'), 'list'), 'pair': (('*', '*'), 'list'),
    'zip': (('list', 'list'), 'list'), 'equal': (('*', '*'), 'bool'),
}
_A3 = {
    'd_head': (('list',), 'number'), 'd_last': (('list',), 'number'), 'd_tail': (('list',), 'list'),
    'd_init': (('list',), 'list'), 'd_single': (('number',), 'list'), 'd_take': (('list', 'number'), 'list'),
    'd_drop': (('list', 'number'), 'list'), 'd_nth': (('list', 'number'), 'number'),
    'd_cons': (('number', 'list'), 'list'), 'd_snoc': (('list', 'number'), 'list'),
    **{f'd_k{i}': (('*',), 'number') for i in range(10)},
    'd_mul': (('number', 'number'), 'number'), 'd_mod': (('number', 'number'), 'number'),
    'd_max': (('list',), 'number'), 'd_min': (('list',), 'number'), 'd_product': (('list',), 'number'),
    'd_gt': (('number', 'number'), 'bool'), 'd_even': (('number',), 'bool'),
    'd_ifn': (('bool', 'number', 'number'), 'number'), 'd_ifl': (('bool', 'list', 'list'), 'list'),
}
_LANG = {'d_nsort': (('list',), 'list'), 'd_every2': (('list',), 'list'), 'd_scan': (('list',), 'list'),
         'd_fdiv': (('number', 'number'), 'number')}
_NUMERIC = {'d_div': (('number', 'number'), 'number'), 'd_floor': (('number',), 'number')}
# higher-order: (function input kind, function output kind, other argument kinds, output kind)
_HIGHER_LANG = {'e_mapi': ('list', 'number', ('list',), 'list'), 'e_mapw': ('list', 'number', ('list',), 'list'),
                'e_filteri': ('list', 'bool', ('list',), 'list'), 'e_filterw': ('list', 'bool', ('list',), 'list'),
                'e_scan2': ('list', 'list', ('list',), 'list'), 'e_scan2h': ('list', 'list', ('list',), 'list'),
                'e_fix': ('list', 'list', ('list',), 'list'),
                'h_map': ('number', 'number', ('list',), 'list'), 'h_filter': ('number', 'bool', ('list',), 'list')}
_HIGHER_RB = {'e_fold0': ('list', 'number', ('list',), 'number'), 'e_reduce': ('list', 'number', ('list',), 'number'),
              'e_scan0': ('list', 'number', ('list',), 'list'),
              'e_fold2': ('list', 'list', ('list',), 'list'), 'e_fold2h': ('list', 'list', ('list',), 'list'),
              'e_map': ('list', 'list', ('list',), 'list'), 'e_mapn': ('list', 'number', ('list',), 'list'),
              'e_filter': ('list', 'bool', ('list',), 'list')}

# LANG-STR layer (rei/lang_str.py; installed per task by type, so it joins both profiles; a program that does not call
# it compiles byte-identically). Per-task names are parsed: selectors d_a<i><k> and literals d_kt<hex of UTF-8>.
_STR = {
    # generic sequence primitives (rei/seqops.py GENERIC)
    'd_runs': (('list',), 'list'), 'd_member': (('list', '*'), 'bool'), 'd_count': (('list', '*'), 'number'),
    'd_remove': (('list', '*'), 'list'), 'd_split': (('list', 'list'), 'list'), 'd_join': (('list', 'list'), 'list'),
    'd_rhead': (('list',), 'list'), 'd_rlast': (('list',), 'list'),
    # string primitives on code points (rei/seqops.py STRING)
    'd_cdigit': (('number',), 'bool'), 'd_calpha': (('number',), 'bool'), 'd_cupper': (('number',), 'bool'),
    'd_clower': (('number',), 'bool'), 'd_cspace': (('number',), 'bool'), 'd_cup': (('number',), 'number'),
    'd_clow': (('number',), 'number'), 'd_cswap': (('number',), 'number'), 'd_words': (('list',), 'list'),
    'd_parse': (('list',), 'number'), 'd_fmt': (('number',), 'list'), 'd_ksp': (('*',), 'list'),
}
# typed row operators: installed by LANG-STR for string tasks in REI's own components too (REI-best has them already)
_HIGHER_STR = {k: _HIGHER_RB[k] for k in ('e_map', 'e_mapn', 'e_filter')}
# CS-1 (rei/scanz.py): e_zscan, installed by CS-1's arms; joins every profile like the LANG-STR layer
_HIGHER_EXT = {'e_zscan': ('list', 'number', ('number', 'list'), 'list'),
               # CURRICULUM-2 (rei/taught.py): only in the bodies of learned procedures
               'e_each': ('list', 'list', ('*', 'list'), 'list'), 'e_loop': ('list', 'list', ('list', '*'), 'list')}
_SEL_KINDS = {'n': 'number', 'l': 'list', 'b': 'bool'}
_SEL_RE = re.compile(r'd_a(\d+)([nlb])$')
_LIT_RE = re.compile(r'd_kt([0-9a-f]+)$')

_TYPED = {k: _HIGHER_RB[k] for k in ('e_map', 'e_mapn', 'e_filter')}
PROFILES = {
    'own': {'ops': {**_BASE, **_A3, **_LANG, **_STR}, 'higher': {**_HIGHER_LANG, **_HIGHER_STR, **_HIGHER_EXT}, 'strict': False},
    # COMPOSE-1/1b route (rei/compose1.py fits: REI's own context + REI-best's typed row operators, no strict mode)
    'own+typed': {'ops': {**_BASE, **_A3, **_LANG, **_STR}, 'higher': {**_HIGHER_LANG, **_TYPED, **_HIGHER_STR, **_HIGHER_EXT}, 'strict': False},
    # CONST-1 route (rei/const1.py fits: REI's own context + zero-arity literal operators c_<n> / c_n<n>)
    'own+lit': {'ops': {**_BASE, **_A3, **_LANG, **_STR}, 'higher': {**_HIGHER_LANG, **_HIGHER_STR, **_HIGHER_EXT}, 'strict': False, 'literals': True},
    'reibest': {'ops': {**_BASE, **_A3, **_LANG, **_NUMERIC, **_STR}, 'higher': {**_HIGHER_LANG, **_HIGHER_RB, **_HIGHER_STR, **_HIGHER_EXT},
                'strict': True},
}
OWN_VIA = ('deduce', 'bidir', 'argcompose', 'taught')
REIBEST_VIA = ('macfac-v1', 'conceptgraph-v1', 'decompose-v1', 'decompose-v1c', 'decompose-v2', 'decompose-v2-nd',
               'scheduled-best-v1')


def profile_for(via):
    if isinstance(via, str) and via.startswith('multihyp:'):   # MULTIHYP returns the chosen hypothesis's own route
        return profile_for(via[len('multihyp:'):])
    if via in OWN_VIA:
        return 'own'
    if via in ('compose1', 'textbook'):        # 'textbook': COMPOSE-1's stage with textbook functions (rei/textbook.py)
        return 'own+typed'
    if via == 'const1':
        return 'own+lit'
    if via in REIBEST_VIA:
        return 'reibest'
    raise NotImplementedError(f'no compilation profile for a program found by {via!r}')


# ---- runtime: transcription of the kernel's operators, in blocks ("# @block name: deps") ------------------------------
RUNTIME = r'''
# @block core:
import collections
import json
import math

MAX_ITEMS = 256
MAX_VALUE_BYTES = 65536
MAX_TEXT = 8192
MAX_KEY = 8192


def _dump(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _kind(x):
    if type(x) is bool: return 'bool'
    if type(x) in (float, int): return 'number'
    if isinstance(x, str): return 'text'
    if isinstance(x, list): return 'list'
    if isinstance(x, dict): return 'record'
    if x is None: return 'null'
    raise ValueError('unsupported value')


def _bounded(x, depth=0):
    if depth > 8: raise ValueError('value depth')
    k = _kind(x)
    if k == 'number' and (abs(x) > 1e12 or not math.isfinite(x)): raise ValueError('numeric bound')
    if k == 'text' and len(x) > MAX_TEXT: raise ValueError('string bound')
    if k in ('record', 'list'):
        if len(x) > MAX_ITEMS: raise ValueError('collection bound')
        if k == 'record' and any(not isinstance(key, str) or len(key) > MAX_KEY for key in x): raise ValueError('record key')
        for v in (x.values() if k == 'record' else x): _bounded(v, depth + 1)
    if depth == 0 and len(_dump(x).encode()) > MAX_VALUE_BYTES: raise ValueError('value bytes')
    return x


def _tick(F):
    F[0] -= 1
    if F[0] < 0: raise ValueError('expanded fuel')


def _tl(v): return len(v) if type(v) in (list, dict, str) else 0


def _echarge(F, args, out):
    # accounting v8 (seq-8192): a first-order operator call also uses floor(elements touched / 64) fuel
    F[0] -= (sum(_tl(a) for a in args) + _tl(out)) >> 6
    if F[0] < 0: raise ValueError('expanded fuel')


def _pre_concat(a, b):
    if type(a) is list and type(b) is list and len(a) + len(b) > MAX_ITEMS: raise ValueError('collection bound')


def _pre_flatten(x):
    if type(x) is list and sum(len(a) if isinstance(a, list) else 1 for a in x) > MAX_ITEMS: raise ValueError('collection bound')
# @block _nums: core
def _nums(x):
    if not all(_kind(v) == 'number' for v in x): raise ValueError('numeric list required')
    return x
# @block _unique: core
def _unique(x): return list({_dump(v): v for v in x}.values())
# @block reverse:
def _reverse(x): return x[::-1]
# @block unique: _unique
def _unique_op(x): return _unique(x)
# @block sort: core
def _sort(x): return sorted(x, key=_dump)
# @block histogram: core
def _histogram(x): return dict(collections.Counter(_dump(v) for v in x))
# @block adjacent:
def _adjacent(x): return [[a, b] for a, b in zip(x, x[1:])]
# @block graph: core
def _graph(x):
    if not all(isinstance(v, list) and len(v) == 2 for v in x): raise ValueError('edge list required')
    g = {}
    for a, b in x:
        a, b = _dump(a), _dump(b); g.setdefault(a, []).append(b); g.setdefault(b, [])
    return {k: sorted(set(v)) for k, v in g.items()}
# @block columns:
def _columns(x):
    if not all(isinstance(v, dict) for v in x): raise ValueError('record list required')
    keys = sorted({k for v in x for k in v}); return {k: [v.get(k) for v in x] for k in keys}
# @block rows:
def _rows(x):
    if not all(isinstance(v, list) for v in x.values()): raise ValueError('column record required')
    sizes = {len(v) for v in x.values()}
    if len(sizes) > 1: raise ValueError('ragged columns')
    return [{k: v[i] for k, v in x.items()} for i in range(next(iter(sizes), 0))]
# @block flatten:
def _flatten(x): return [b for a in x for b in (a if isinstance(a, list) else [a])]
# @block length:
def _length(x): return len(x) if isinstance(x, (list, dict, str)) else 1
# @block sum: _nums
def _sum(x): return sum(_nums(x))
# @block delta: _nums
def _delta(x): return [b - a for a, b in zip(_nums(x), x[1:])]
# @block keys:
def _keys(x): return sorted(x)
# @block values:
def _values(x): return [x[k] for k in sorted(x)]
# @block items:
def _items(x): return [[k, x[k]] for k in sorted(x)]
# @block words:
def _words(x): return x.split()
# @block lines:
def _lines(x): return x.splitlines()
# @block chars:
def _chars(x): return list(x)
# @block lower:
def _lower(x): return str.lower(x)
# @block render: core
def _render(x): return _dump(x)
# @block abs:
def _abs(x): return abs(x)
# @block add:
def _add(a, b): return a + b
# @block subtract:
def _subtract(a, b): return a - b
# @block concat:
def _concat(a, b): return a + b
# @block intersect: _unique
def _intersect(a, b):
    right = {_dump(v) for v in b}; return _unique([v for v in a if _dump(v) in right])
# @block pair:
def _pair(a, b): return [a, b]
# @block zip:
def _zip(a, b): return [list(t) for t in zip(a, b)]
# @block equal: core
def _equal(a, b): return _dump(a) == _dump(b)
# @block _n:
def _n(v): return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 10 ** 9 else None
# @block _num_list: _n
def _num_list(x):
    if not all(_n(v) is not None for v in x): raise ValueError('numeric list required')
    return x
# @block d_head:
def _d_head(x):
    if x: return x[0]
    raise ValueError('empty')
# @block d_last:
def _d_last(x):
    if x: return x[-1]
    raise ValueError('empty')
# @block d_tail:
def _d_tail(x): return x[1:]
# @block d_init:
def _d_init(x): return x[:-1]
# @block d_single:
def _d_single(v): return [v]
# @block d_take: _n
def _d_take(x, n): n = _n(n); return x[:max(0, n)] if n is not None else x
# @block d_drop: _n
def _d_drop(x, n): n = _n(n); return x[max(0, n):] if n is not None else x
# @block d_nth: _n
def _d_nth(x, n):
    n = _n(n)
    if not x or n is None: raise ValueError('nth')
    return x[n % len(x)]
# @block d_cons:
def _d_cons(v, x): return [v] + x
# @block d_snoc:
def _d_snoc(x, v): return x + [v]
# @block d_k0:
def _d_k0(_): return 0
# @block d_k1:
def _d_k1(_): return 1
# @block d_k2:
def _d_k2(_): return 2
# @block d_k3:
def _d_k3(_): return 3
# @block d_k4:
def _d_k4(_): return 4
# @block d_k5:
def _d_k5(_): return 5
# @block d_k6:
def _d_k6(_): return 6
# @block d_k7:
def _d_k7(_): return 7
# @block d_k8:
def _d_k8(_): return 8
# @block d_k9:
def _d_k9(_): return 9
# @block d_mul:
def _d_mul(a, b): return a * b
# @block d_mod:
def _d_mod(a, b):
    if b: return a % b
    raise ValueError('mod 0')
# @block d_max: _num_list
def _d_max(x):
    if x: return max(_num_list(x))
    raise ValueError('empty')
# @block d_min: _num_list
def _d_min(x):
    if x: return min(_num_list(x))
    raise ValueError('empty')
# @block d_product: core _num_list
def _d_product(x): return math.prod(_num_list(x))
# @block d_gt:
def _d_gt(a, b): return a > b
# @block d_even:
def _d_even(a): return a % 2 == 0
# @block d_ifn:
def _d_ifn(c, a, b): return a if c else b
# @block d_ifl:
def _d_ifl(c, a, b): return a if c else b
# @block _pnum:
def _pnum(v):
    if type(v) not in (int, float) or abs(v) > 1e12: raise ValueError('bounded number required')
    return v
# @block _pbool:
def _pbool(v):
    if type(v) is not bool: raise ValueError('predicate must return a bool')
    return v
# @block _win:
def _win(x, i): return [x[i - 1] if i > 0 else x[i], x[i], x[i + 1] if i + 1 < len(x) else x[i]]
# @block _ppair: _pnum
def _ppair(v):
    if not (isinstance(v, list) and len(v) == 2): raise ValueError('scan2 step must return two numbers')
    return [_pnum(v[0]), _pnum(v[1])]
# @block e_mapi: _pnum
def _e_mapi(f, x): return [_pnum(f([i, e])) for i, e in enumerate(x)]
# @block e_mapw: _pnum _win
def _e_mapw(f, x): return [_pnum(f(_win(x, i))) for i in range(len(x))]
# @block e_filteri: _pbool
def _e_filteri(f, x): return [e for i, e in enumerate(x) if _pbool(f([i, e]))]
# @block e_filterw: _pbool _win
def _e_filterw(f, x): return [x[i] for i in range(len(x)) if _pbool(f(_win(x, i)))]
# @block e_scan2: _ppair
def _e_scan2(f, x):
    s, out = [0, 0], []
    for e in x: s = _ppair(f([s[0], s[1], e])); out.append(s[0])
    return out
# @block e_scan2h: _ppair _pnum
def _e_scan2h(f, x):
    if not x: raise ValueError('scan2h of an empty list')
    s = [_pnum(x[0]), _pnum(x[0])]; out = [s[0]]
    for e in x[1:]: s = _ppair(f([s[0], s[1], e])); out.append(s[0])
    return out
# @block e_fix:
def _e_fix(f, x):
    cur = x
    for _ in range(16):
        nxt = f(cur)
        if not isinstance(nxt, list): raise ValueError('fix body must return a list')
        if nxt == cur: return cur
        cur = nxt
    raise ValueError('fixed point not reached within 16 steps')
# @block d_nsort:
def _d_nsort(x):
    if not all(type(v) in (int, float) for v in x): raise ValueError('numeric sort needs numbers')
    return sorted(x)
# @block d_every2:
def _d_every2(x): return list(x[::2])
# @block _snums:
def _snums(x):
    if not all(type(v) in (int, float) for v in x): raise ValueError('numbers required')
    return x
# @block d_scan: _snums
def _d_scan(x):
    if not x: return []
    _snums(x)
    if all(type(v) is int for v in x):   # O(n), exact for ints; floats: the original prefix sums (compensated float sum)
        out, acc = [], 0
        for v in x:
            acc += v; out.append(acc)
        return out
    return [sum(x[:i + 1]) for i in range(len(x))]
# @block d_fdiv:
def _d_fdiv(a, b):
    if not b: raise ValueError('div 0')
    return a // b
# @block h_map:
def _h_map(f, x): return [f(e) for e in x]
# @block h_filter:
def _h_filter(f, x): return [e for e in x if f(e) is True]
# @block _fnum:
def _fnum(v):
    if type(v) not in (int, float) or abs(v) > 1e12: raise ValueError('fold step must return a bounded number')
    return v
# @block e_fold0: _fnum
def _e_fold0(f, x):
    acc = 0
    for e in x: acc = _fnum(f([acc, e]))
    return acc
# @block e_reduce: _fnum
def _e_reduce(f, x):
    if not x: raise ValueError('reduce of an empty list')
    acc = x[0]
    for e in x[1:]: acc = _fnum(f([acc, e]))
    return acc
# @block e_scan0: _fnum
def _e_scan0(f, x):
    acc, out = 0, []
    for e in x: acc = _fnum(f([acc, e])); out.append(acc)
    return out
# @block _nnum:
def _nnum(v):
    if type(v) not in (int, float) or abs(v) > 1e12: raise ValueError('bounded number required')
    return v
# @block d_div: _nnum
def _d_div(a, b):
    _nnum(a); _nnum(b)
    if b == 0: raise ValueError('division by zero')
    if type(a) is int and type(b) is int and a % b == 0: return a // b
    return _nnum(round(a / b, 12))
# @block d_floor: core _nnum
def _d_floor(a):
    _nnum(a)
    return int(math.floor(a))
# @block _nstate: _nnum
def _nstate(v):
    if not (isinstance(v, list) and len(v) == 2): raise ValueError('fold2 step must return two numbers')
    return [_nnum(v[0]), _nnum(v[1])]
# @block e_fold2: _nstate
def _e_fold2(f, x):
    s = [0, 0]
    for e in x: s = _nstate(f([s[0], s[1], e]))
    return s
# @block e_fold2h: _nstate _nnum
def _e_fold2h(f, x):
    if not x: raise ValueError('fold2h of an empty list')
    s = [_nnum(x[0]), _nnum(x[0])]
    for e in x[1:]: s = _nstate(f([s[0], s[1], e]))
    return s
# @block _need_row:
def _need_row(e):
    if not isinstance(e, list): raise ValueError('row element required')
    return e
# @block e_map: _need_row
def _e_map(f, x): return [f(_need_row(e)) for e in x]
# @block e_mapn: _need_row
def _e_mapn(f, x):
    out = []
    for e in x:
        v = f(_need_row(e))
        if type(v) not in (int, float): raise ValueError('row body must return a number')
        out.append(v)
    return out
# @block e_filter: _need_row
def _e_filter(f, x): return [e for e in x if f(_need_row(e)) is True]
# @block _sq:
def _sq_seq(x):
    if not isinstance(x, list): raise ValueError('sequence required')
    return x


def _sq_rows(x):
    if not isinstance(x, list) or not all(isinstance(r, list) for r in x): raise ValueError('rows required')
    return x


def _sq_code(c):
    if type(c) is not int or not 0 <= c <= 0x10FFFF: raise ValueError('char code required')
    return c


def _sq_codes(s):
    if not isinstance(s, list): raise ValueError('char codes required')
    for c in s: _sq_code(c)
    return s


def _sq_same(a, b):
    return type(a) is type(b) and a == b if (type(a) is bool or type(b) is bool) else a == b


def _sq_case(c, f):
    u = f(chr(_sq_code(c)))
    return ord(u) if len(u) == 1 else c
# @block d_runs: _sq
def _d_runs(xs):
    out = []
    for e in _sq_seq(xs):
        if out and _sq_same(out[-1][-1], e): out[-1].append(e)
        else: out.append([e])
    return out
# @block d_member: _sq
def _d_member(xs, v): return any(_sq_same(e, v) for e in _sq_seq(xs))
# @block d_count: _sq
def _d_count(xs, v): return sum(1 for e in _sq_seq(xs) if _sq_same(e, v))
# @block d_remove: _sq
def _d_remove(xs, v): return [e for e in _sq_seq(xs) if not _sq_same(e, v)]
# @block d_split: _sq
def _d_split(xs, sep):
    _sq_seq(xs); _sq_seq(sep)
    if not sep: raise ValueError('empty separator')
    out, cur, i, k = [], [], 0, len(sep)
    while i < len(xs):
        if all(_sq_same(xs[i + j], sep[j]) for j in range(k)) if i + k <= len(xs) else False:
            out.append(cur); cur = []; i += k
        else:
            cur.append(xs[i]); i += 1
    out.append(cur)
    return out
# @block d_join: _sq core
def _d_join(rows, sep):
    _sq_rows(rows); _sq_seq(sep)
    if sum(len(r) for r in rows) + len(sep) * max(0, len(rows) - 1) > MAX_ITEMS: raise ValueError('collection bound')
    out = []
    for i, r in enumerate(rows):
        if i: out.extend(sep)
        out.extend(r)
    return out
# @block d_rhead:
def _d_rhead(x):
    if not isinstance(x, list) or not x or not isinstance(x[0], list): raise ValueError('row required')
    return x[0]
# @block d_rlast:
def _d_rlast(x):
    if not isinstance(x, list) or not x or not isinstance(x[-1], list): raise ValueError('row required')
    return x[-1]
# @block d_cdigit: _sq
def _d_cdigit(c): return chr(_sq_code(c)).isdigit()
# @block d_calpha: _sq
def _d_calpha(c): return chr(_sq_code(c)).isalpha()
# @block d_cupper: _sq
def _d_cupper(c): return chr(_sq_code(c)).isupper()
# @block d_clower: _sq
def _d_clower(c): return chr(_sq_code(c)).islower()
# @block d_cspace: _sq
def _d_cspace(c): return chr(_sq_code(c)).isspace()
# @block d_cup: _sq
def _d_cup(c): return _sq_case(c, str.upper)
# @block d_clow: _sq
def _d_clow(c): return _sq_case(c, str.lower)
# @block d_cswap: _sq
def _d_cswap(c): return _sq_case(c, str.swapcase)
# @block d_words: _sq
def _d_words(s): return [[ord(ch) for ch in w] for w in ''.join(chr(c) for c in _sq_codes(s)).split()]
# @block d_parse: _sq
def _d_parse(s):
    if len(_sq_codes(s)) > 40: raise ValueError('int parse')
    try:
        return int(''.join(chr(c) for c in s))
    except ValueError:
        raise ValueError('int parse') from None
# @block d_fmt:
def _d_fmt(n):
    if type(n) not in (int, float): raise ValueError('number required')
    return [ord(ch) for ch in str(n)]
# @block d_ksp:
def _d_ksp(_): return [32]
# @block e_zscan:
def _e_zscan(f, init, pairs):
    if not isinstance(pairs, list) or not all(isinstance(p, list) and len(p) == 2 for p in pairs):
        raise ValueError('zscan needs a sequence of pairs')
    def _n(v):
        if type(v) not in (int, float) or abs(v) > 1e12: raise ValueError('zscan state must be a bounded number')
        return v
    s = _n(init); out = [s]
    for x, y in pairs:
        s = _n(f([s, x, y])); out.append(s)
    return out
# @block e_each:
def _e_each(f, ctx, xs):
    out = []
    for i, x in enumerate(xs):
        r = f([ctx, x, i])
        if not isinstance(r, list): raise ValueError('each: the body gives a list of items')
        out += r
        if len(out) > MAX_ITEMS: raise ValueError('collection bound')
    return out
# @block e_loop:
def _e_loop(f, start, ctx):
    if len(start) != 2 or type(start[0]) is not int or not isinstance(start[1], list): raise ValueError('loop: start is [turns, state]')
    n, s = start
    for i in range(n):
        r = f([s, ctx, i])
        if not isinstance(r, list) or len(r) != 2 or type(r[0]) is not bool or not isinstance(r[1], list):
            raise ValueError('loop: the body gives [go, state]')
        if not r[0]: break
        s = r[1]
    return s
# @block strict: core
class TypeRejected(ValueError):
    pass


class ResourceRejected(ValueError):
    pass


def _s_num(x): return type(x) in (int, float)


def _s_need_num(x):
    if not _s_num(x): raise TypeRejected('number required')
    return x


def _s_too_big(): raise ResourceRejected('bound')


def _s_len_check(n):
    if n > MAX_ITEMS: _s_too_big()


def _s_product_check(x):
    for v in x: _s_need_num(v)
    if any(v == 0 for v in x) or not all(type(v) is int for v in x): return
    acc = 1
    for v in x:
        acc *= v
        if abs(acc) > 1e12: _s_too_big()


def _s_pre(name, args):
    if name in ('concat',): _s_len_check(len(args[0]) + len(args[1]))
    elif name == 'flatten': _s_len_check(sum(len(a) if isinstance(a, list) else 1 for a in args[0]))
    elif name in ('d_cons', 'd_snoc'): _s_len_check(len(args[1] if name == 'd_cons' else args[0]) + 1)
    elif name in ('d_mul',):
        a, b = args
        if a != 0 and b != 0 and math.log10(abs(a)) + math.log10(abs(b)) > 12: _s_too_big()
    elif name in ('add', 'subtract'):
        if abs(args[0]) + abs(args[1]) > 2 * 1e12: _s_too_big()


def _strict(name, ins, out, fn):
    def run(*args):
        for a, k in zip(args, ins):
            if k == 'number': _s_need_num(a)
        _s_pre(name, args)
        if name == 'd_product': _s_product_check(args[0])
        r = fn(*args)
        if out == 'number' and not _s_num(r): raise TypeRejected('declared number')
        return r
    return run


def _strict_higher(fin, fout, fn):
    def run(apply, *rest):
        def checked(e):
            r = apply(e)
            if fout == 'number' and not _s_num(r): raise TypeRejected('body must return a number')
            if fout == 'bool' and type(r) is not bool: raise TypeRejected('body must return a bool')
            return r
        if fin == 'number':
            for e in rest[0]: _s_need_num(e)
        return fn(checked, *rest)
    return run
'''


def _parse_blocks(src):
    blocks, order, cur = {}, [], None
    for line in src.splitlines():
        m = re.match(r'# @block (\S+):(.*)$', line)
        if m:
            cur = m.group(1); blocks[cur] = {'deps': m.group(2).split(), 'lines': []}; order.append(cur)
        elif cur is not None:
            blocks[cur]['lines'].append(line)
    return blocks, order


BLOCKS, BLOCK_ORDER = _parse_blocks(RUNTIME)
LIT_RE = re.compile(r'c_(n?)(0|[1-9][0-9]*)$')


def lit_value(op):
    """rei/const1.py's literal naming: c_<n> for n >= 0, c_n<n> for -n."""
    m = LIT_RE.match(op) if isinstance(op, str) else None
    return None if m is None else (-int(m.group(2)) if m.group(1) else int(m.group(2)))


# the function each operator name is bound to in RUNTIME
IMPL = {n: ('_unique_op' if n == 'unique' else f'_{n}') for n in
        set(_BASE) | set(_A3) | set(_LANG) | set(_NUMERIC) | set(_HIGHER_LANG) | set(_HIGHER_RB) | set(_STR) | set(_HIGHER_STR) | set(_HIGHER_EXT)}
LAYER_STR = frozenset(_STR) | frozenset(_HIGHER_STR) | frozenset(_HIGHER_EXT)


def _per_task(name):
    """(signature, source lines) of a LANG-STR per-task operator (selector or literal) or a textbook operator, or None."""
    if name == 'd_quot':                                       # TYPES-1 step 3 (rei/lang_str.py QUOT_OP)
        return ((('number', 'number'), 'number'), ['def _d_quot(a, b):', "    if type(a) not in (int, float) or type(b) not in (int, float) or b == 0: raise ValueError('division')",
                                                   '    return a // b if type(a) is type(b) is int and a % b == 0 else a / b'])
    if name == 'd_b2n':                                        # TYPES-1 (rei/lang_str.py FLAG_OP)
        return ((('bool',), 'number'), ['def _d_b2n(v):', "    if type(v) is not bool: raise ValueError('bool required')", '    return 1 if v else 0'])
    m = _SEL_RE.match(name)
    if m:
        i, k = int(m.group(1)), m.group(2)
        return ((('list',), _SEL_KINDS[k]),
                [f'def _{name}(x):', f'    if not isinstance(x, list) or len(x) <= {i}: raise ValueError(\'argument\')',
                 f'    v = x[{i}]', f'    if _kind(v) != {_SEL_KINDS[k]!r}: raise ValueError(\'argument kind\')', '    return v'])
    m = _LIT_RE.match(name)
    if m and len(m.group(1)) % 2 == 0:
        try:
            c = bytes.fromhex(m.group(1)).decode('utf-8')
        except ValueError:
            return None
        if 1 <= len(c) <= 8 and 'd_kt' + c.encode('utf-8').hex() == name:
            return ((('*',), 'list'), [f'def _{name}(_): return {[ord(ch) for ch in c]!r}'])
    if name.startswith('d_tb_'):                    # a textbook function: its own code with the operator's checks
        from rei import textbook
        return textbook.source(name)
    return None


class CompileError(ValueError):
    pass


# ---- compile-time replicas of the kernel's program checks (cosmos.size / cosmos.infer) --------------------------------
def _size(p):
    count = 0; stack = [(p, 0)]
    while stack:
        node, depth = stack.pop(); count += 1
        if count > MAX_NODES or depth > MAX_DEPTH: raise ValueError('program size/depth')
        if not isinstance(node, list) or not node or not isinstance(node[0], str): raise ValueError('program shape')
        if len(node) > 4: raise ValueError('program arity')
        stack.extend((child, depth + 1) for child in node[1:])
    return count


def _infer(p, k, ops, higher, depth=0):
    if depth == 0: _size(p)
    if depth > MAX_DEPTH or not isinstance(p, list) or not p or not isinstance(p[0], str):
        raise ValueError('program shape/depth')
    op = p[0]
    if op == 'input':
        if len(p) != 1: raise ValueError('input arity')
        return k
    if op in higher:
        fin, fout, args, out = higher[op]
        if len(p) != len(args) + 2: raise ValueError('operator arity')
        if _infer(p[1], fin, ops, higher, depth + 1) not in (fout, '*') and fout != '*': raise ValueError('function type')
        for x, expected in zip(p[2:], args):
            if expected not in ('*', _infer(x, k, ops, higher, depth + 1)): raise ValueError('type mismatch')
        return out
    if op in ops: args, out = ops[op]
    else: raise ValueError('unknown operator')
    if len(p) != len(args) + 1: raise ValueError('operator arity')
    for x, expected in zip(p[1:], args):
        actual = _infer(x, k, ops, higher, depth + 1)
        if expected not in ('*', actual): raise ValueError('type mismatch')
    return out


def _static(p, ops, higher):
    """Per input kind: ('ok', output kind) or ('err', message) -- what execute's size check and infer decide."""
    out = {}
    for k in KINDS:
        try:
            _size(p)
            out[k] = ('ok', _infer(p, k, ops, higher))
        except ValueError as e:
            out[k] = ('err', str(e))
        except RecursionError:
            raise CompileError('program too deep to analyze')
    return out


def _calls(q):
    out = {q[0]} if isinstance(q, list) and q and isinstance(q[0], str) else set()
    for c in (q[1:] if isinstance(q, list) else []):
        if isinstance(c, list):
            out |= _calls(c)
    return out


def _ident(name):
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name):
        raise CompileError(f'operator name {name!r} is not a Python identifier')
    return name


# ---- code generation --------------------------------------------------------------------------------------------------
class _Gen:
    def __init__(self, ops, higher, strict, lib_names, limits=None, private=None, prefix=''):
        self.private, self.prefix = private or {}, prefix    # a learned procedure's helpers (inlined: they share its fuel)
        self.ops, self.higher, self.strict, self.lib = ops, higher, strict, lib_names
        self.limits = limits or LEGACY_LIMITS
        self.used_ops, self.used_higher, self.n = set(), set(), 0

    def fresh(self, prefix='v'):
        self.n += 1; return f'{prefix}{self.n}'

    def node(self, t, depth, inp, out, ind):
        """Append statements evaluating t (bound element/input variable `inp`); return the variable holding its value."""
        out.append(f'{ind}_tick(F)  # {t[0] if isinstance(t, list) and t else t!r}')
        if depth > EVAL_DEPTH:
            out.append(f"{ind}raise ValueError('expanded fuel')"); return 'None'
        if t == ['input']:
            return inp
        op = t[0]
        if op in self.private:                               # as cosmos.execute evaluates an entry of its lib
            a = self.node(t[1], depth + 1, inp, out, ind)
            return self.node(self.private[op], depth + 1, a, out, ind)
        if op in self.higher:
            self.used_higher.add(op)
            args = [self.node(a, depth + 1, inp, out, ind) for a in t[2:]]
            fn = self.fresh('body'); el = self.fresh('e')
            out.append(f'{ind}def {fn}({el}):')
            r = self.node(t[1], depth + 1, el, out, ind + '    ')
            out.append(f'{ind}    return {r}')
            v = self.fresh()
            out.append(f"{ind}{v} = _bounded({self.prefix}HO_{_ident(op)}({', '.join([fn] + args)}))")
            return v
        args = [self.node(a, depth + 1, inp, out, ind) for a in t[1:]]
        self.used_ops.add(op)
        if self.limits['precheck'] and not self.strict and op in ('concat', 'flatten') and op not in self.lib:
            out.append(f"{ind}_pre_{op}({', '.join(args)})")   # cosmos.PRECHECK (off under strict-v1: its own checks)
        v = self.fresh()
        out.append(f"{ind}{v} = _bounded({self.prefix}OP_{_ident(op)}({', '.join(args)}))")
        if self.limits['elem_charge']:
            out.append(f"{ind}_echarge(F, [{', '.join(args)}], {v})")
        return v

    def function(self, name, p, title):
        """One kernel `execute(p, x, {})` call as a Python function."""
        st = _static(p, self.ops, self.higher)
        errs = {k: v[1] for k, v in st.items() if v[0] == 'err'}
        expect = {k: v[1] for k, v in st.items() if v[0] == 'ok'}
        lines = [f'def {name}(x):', f'    """{title}"""', '    _bounded(x)', '    k = _kind(x)']
        if not expect:                                  # fails for every input kind (size or type): only the message
            lines.append(f'    raise ValueError({next(iter(errs.values()))!r})' if len(set(errs.values())) == 1
                         else f'    raise ValueError({errs!r}[k])')
            return lines
        if errs and len(expect) == 1 and len(set(errs.values())) == 1:
            lines.append(f'    if k != {next(iter(expect))!r}: raise ValueError({next(iter(errs.values()))!r})')
        elif errs:
            lines.append(f'    if k in {errs!r}: raise ValueError({errs!r}[k])')
        lines.append(f"    F = [{self.limits['fuel']}]")
        body = []
        r = self.node(p, 0, 'x', body, '    ')
        lines += body
        want = repr(next(iter(expect.values()))) if len(set(expect.values())) == 1 else f'{expect!r}[k]'
        lines.append(f"    if _kind({r}) != {want}: raise ValueError('output type')")
        lines.append(f'    return {r}')
        return lines


LEGACY_LIMITS = {'items': 256, 'value_bytes': 65536, 'text': 8192, 'key': 8192, 'fuel': FUEL, 'precheck': False, 'elem_charge': False}


def active_limits():
    """The kernel's limits in force (rei/limits.py profile: cosmos's module values), as compile_program uses them."""
    try:
        from exnihilo import cosmos
    except ImportError:
        return dict(LEGACY_LIMITS)
    from rei import limits                # the profile's switch (cosmos.PRECHECK itself is cleared inside strict-v1)
    return {'items': cosmos.MAX_ITEMS, 'value_bytes': cosmos.MAX_VALUE_BYTES, 'text': cosmos.MAX_TEXT, 'key': cosmos.MAX_KEY,
            'fuel': cosmos.FUEL, 'precheck': bool(limits.PROFILES[limits.active()]['precheck']),
            'elem_charge': bool(cosmos.ELEM_CHARGE)}


def compile_program(program, profile='own', library=None, name='rei_program', literals=None, limits=None, taught=None):
    """Source of a standalone Python module defining `name(x)` == cosmos.execute(program, x, {}) in `profile`.

    limits: the kernel's value/fuel limits and accounting rules to reproduce (rei/limits.py); None = the ones in force
    now (active_limits(): legacy-256 or seq-8192). Under seq-8192 the module refuses over-limit concat/flatten results
    before building them (outside strict-v1, as cosmos.PRECHECK) and charges v8's element visits to its fuel.

    taught: {name: record} of learned procedures (rei.learned_procedures): each becomes a function on the plain (non-strict)
    operators whatever the profile, as rei/taught.py runs them; its helpers are inlined.

    library: {entry name: body program} for named library entries the program (or other entries) calls; only the
    entries reachable from the program are compiled."""
    if profile not in PROFILES:
        raise CompileError(f'unknown profile {profile!r}')
    prof = PROFILES[profile]; library = dict(library or {})
    ops = dict(prof['ops']); higher = prof['higher']
    dyn = {}
    for q in [program] + list(library.values()):
        for n in sorted(_calls(q)):
            pt = _per_task(n) if n not in ops and n not in library else None
            if pt is not None: dyn[n] = pt[1]; ops[n] = pt[0]
    taught = _taught_used(taught or {}, [program] + list(library.values()))
    for n, rec in taught.items(): ops[n] = (_taught_sig(rec))
    for n in library:
        if n in ops or n in higher:
            raise CompileError(f'library entry {n!r} shadows a kernel operator')
        ops[n] = (('list',), 'list')
    lits = {}
    if prof.get('literals') or literals:           # literal operators the program (or its entries) uses
        for q in [program] + list(library.values()):
            for o in _calls(q):
                v = lit_value(o)
                if v is not None and o not in ops:
                    lits[o] = v; ops[o] = ((), 'number')
    # entries reachable from the program, callee before caller
    order, state = [], {}

    def visit(n, stack):
        if state.get(n) == 'done': return
        if state.get(n) == 'open': raise CompileError(f'cyclic library entry {n!r}')
        state[n] = 'open'
        for m in sorted(_calls(library[n]) & set(library)): visit(m, stack + [n])
        state[n] = 'done'; order.append(n)
    for n in sorted(_calls(program) & set(library)): visit(n, [])
    lim = dict(limits) if limits is not None else active_limits()
    g = _Gen(ops, higher, prof['strict'], set(library), lim)
    fns = []
    for n in order:
        fns += g.function(f'_lib_{_ident(n)}', library[n], f'library entry {n}: {_short(library[n])}') + ['', '']
    fns += g.function(name, program, f'REI program ({profile}): {_short(program)}')
    own_ops, own_higher = set(), set()
    if taught:
        full = PROFILES['reibest']
        for n, rec in taught.items():
            hs = {h: r['program'] for h, r in rec['helpers'].items()}
            tops = {**full['ops'], **{m: _taught_sig(q) for m, q in taught.items()},
                    **{h: ((r.get('in', 'list'),), r['kind']) for h, r in rec['helpers'].items()}}
            for q in [rec['program']] + list(hs.values()):
                for c in sorted(_calls(q)):
                    pt = _per_task(c) if c not in tops else None
                    if pt is not None: dyn[c] = pt[1]; tops[c] = pt[0]
            t = _Gen(tops, full['higher'], False, set(taught), lim, hs, 'T')
            fns += ['', ''] + t.function(f'_lib_{_ident(n)}', rec['program'], f'learned procedure {n}')
            own_ops |= t.used_ops; own_higher |= t.used_higher
    # runtime blocks needed
    need, todo = {'core'}, ['core']
    if prof['strict']: todo.append('strict')
    todo += [o for o in g.used_ops | own_ops if o not in library and o not in dyn and o not in lits and o not in taught] + sorted(g.used_higher | own_higher)
    while todo:
        b = todo.pop()
        need.add(b); todo += [d for d in BLOCKS[b]['deps'] if d not in need]
    head = ['"""Generated by rei.to_python from a program REI found. Do not edit: regenerate from the REI term."""']
    consts = {'MAX_ITEMS': lim['items'], 'MAX_VALUE_BYTES': lim['value_bytes'], 'MAX_TEXT': lim['text'], 'MAX_KEY': lim['key']}
    for b in BLOCK_ORDER:
        if b in need:
            lines = BLOCKS[b]['lines']
            if b == 'core':                         # the limits in force (values only; same behavior as before under legacy-256)
                lines = [f'{l.split(" = ")[0]} = {consts[l.split(" = ")[0]]}' if l.split(' = ')[0] in consts and ' = ' in l
                         and l == l.lstrip() else l for l in lines]
            head += lines
    for n in sorted(dyn):
        if n in g.used_ops or n in own_ops: head += dyn[n]
    binds = []
    for o, v in sorted(lits.items()):
        if o in g.used_ops:
            binds.append(f'def _{o}(): return {v}')
    for o in sorted(g.used_ops):
        fn = f'_lib_{o}' if o in library or o in taught else (f'_{o}' if (o in dyn or o in lits) else IMPL[o])
        if prof['strict']:
            ins, outk = ops[o]
            binds.append(f'OP_{o} = _strict({o!r}, {ins!r}, {outk!r}, {fn})')
        else:
            binds.append(f'OP_{o} = {fn}')
    for o in sorted(g.used_higher):
        fin, fout, _, _ = higher[o]
        binds.append(f'HO_{o} = _strict_higher({fin!r}, {fout!r}, {IMPL[o]})' if prof['strict'] else f'HO_{o} = {IMPL[o]}')
    for o in sorted(own_ops): binds.append(f"TOP_{o} = {f'_lib_{o}' if o in taught else f'_{o}' if o in dyn else IMPL[o]}")
    for o in sorted(own_higher): binds.append(f'THO_{o} = {IMPL[o]}')
    # operator bindings are looked up when a function runs, so library functions may precede them
    return '\n'.join(head + ['', ''] + fns + ['', ''] + binds) + '\n'


def _taught_sig(rec):
    from rei import seqtypes as ST
    return ((ST.kernel_kind(ST.parse_type(rec['types']['in'])),), rec['kind'])


def _taught_used(taught, programs):
    """The learned procedures the programs call, transitively."""
    out, todo = {}, [n for q in programs for n in sorted(_calls(q)) if n in taught]
    while todo:
        n = todo.pop()
        if n in out: continue
        out[n] = rec = taught[n]
        todo += [m for q in [rec['program']] + [h['program'] for h in rec['helpers'].values()] for m in sorted(_calls(q)) if m in taught]
    return dict(sorted(out.items()))


def _short(p, n=160):
    import json
    s = json.dumps(p, separators=(',', ':'))
    s = s.replace('"""', "'''").replace('\\', '/')
    return s if len(s) <= n else s[:n - 3] + '...'


def load(source, name='rei_program'):
    """Execute generated source in a fresh namespace and return the function (for tests; harnesses run the source in
    their own isolated process)."""
    ns = {'__name__': 'rei_compiled'}
    exec(compile(source, '<rei_compiled>', 'exec'), ns)
    return ns[name]


def compile_result(rei, result, name='rei_program'):
    """Compile a `Rei.solve` result: the profile from result['via'], the named entries from rei.names()."""
    if result.get('program') is None:
        raise CompileError('no program to compile')
    # CONST-1 literals (c_<n>) can appear in programs from any route while CONST-1 is active (e.g. deduce under its A
    # switch renders constants as literals); they are kernel operators in that context, so compile them in any profile
    lit = any(lit_value(o) is not None for q in [result['program']] + list(rei.names().values()) for o in _calls(q))
    return compile_program(result['program'], profile_for(result['via']), rei.names(), name, literals=lit,
                           taught=getattr(rei, 'learned_procedures', None))


def check_tables():
    """Compare PROFILES with the live kernel operator tables in each context. Returns a list of differences ([] = equal).
    Imports the engine (only this check and the tests do)."""
    from rei import engine  # noqa: F401
    from rei.solver import language, ab_ctx
    from exnihilo import cosmos, reasoning
    from exnihilo.lineage import Lineage
    g = Lineage(str(engine.LINEAGE)).fork()
    diffs = []

    def compare(tag):
        ops = {k: (tuple(v[0]), v[1]) for k, v in cosmos.OPS.items() if k not in LAYER_STR}
        hig = {k: tuple(v[:4]) for k, v in cosmos.HIGHER.items() if k not in LAYER_STR}
        want_ops = {k: v for k, v in PROFILES[tag]['ops'].items() if k not in LAYER_STR}
        want_h = {k: v for k, v in PROFILES[tag]['higher'].items() if k not in LAYER_STR}
        if ops != want_ops:
            diffs.append((tag, 'ops', sorted(set(ops.items()) ^ set(want_ops.items()))))
        if hig != want_h:
            diffs.append((tag, 'higher', sorted(set(hig.items()) ^ set(want_h.items()))))
    with language():
        with ab_ctx():
            compare('own')
            compare('own+lit')                        # literals are per program; the base tables equal 'own'
            from exnihilo import typed
            with typed.installed():
                compare('own+typed')
        for peer in ('macfac-v1', 'conceptgraph-v1', 'decompose-v1'):
            with reasoning._context(peer, g):
                compare('reibest')
    return diffs


def check_tables_str():
    """LANG-STR: the layer's signature tables here equal rei/seqops.py's live specs, and selector / literal parsing agrees
    with rei/lang_str.py. Returns a list of differences ([] = equal)."""
    from rei import lang_str as LS, seqops
    from exnihilo import typed
    diffs = []
    live = {k: (tuple(v[0]), v[1]) for k, v in seqops.ALL.items()}
    if live != _STR: diffs.append(('ops', sorted(set(live.items()) ^ set(_STR.items()))))
    liveh = {k: tuple(v[:4]) for k, v in typed.SPECS.items()}
    if liveh != _HIGHER_STR: diffs.append(('higher', sorted(set(liveh.items()) ^ set(_HIGHER_STR.items()))))
    for n in ('d_a0n', 'd_a1l', 'd_a3b', 'd_a11l', LS.lit_name('_'), LS.lit_name(', '), LS.lit_name('aeiou')):
        spec = LS.selector_spec(n) or LS.literal_spec(n)
        if (tuple(spec[0]), spec[1]) != _per_task(n)[0]: diffs.append(('per-task', n))
    return diffs


def boundary_wrapper(in_type, out_type, inner='rei_program', name='rei_entry'):
    """Source of `name(*args)` taking a benchmark call's raw arguments: encodes them at the declared seqtypes input type
    (a Pack for several arguments), calls the compiled REI program, and decodes its result at the output type, exactly
    as rei.seqtypes.encode / decode do (a value that does not decode raises ValueError, so the test fails)."""
    from rei import seqtypes as ST
    if isinstance(in_type, str): in_type = ST.parse_type(in_type)
    if isinstance(out_type, str): out_type = ST.parse_type(out_type)
    items = list(in_type.items) if isinstance(in_type, ST.Tup) and in_type.pack else [in_type]
    params = ', '.join(f'a{i}' for i in range(len(items)))
    enc = [f'_st_enc(a{i}, {_tdesc(t)!r})' for i, t in enumerate(items)]
    arg = f"[{', '.join(enc)}]" if len(items) > 1 else enc[0]
    return _ST_RT + f'\n\ndef {name}({params}):\n    return _st_dec({inner}({arg}), {_tdesc(out_type)!r})\n'


def _tdesc(t):
    from rei import seqtypes as ST
    if isinstance(t, ST.Prim): return t.name
    if isinstance(t, ST.Seq): return ['Seq', _tdesc(t.elem)]
    if isinstance(t, ST.Tup): return ['Tup'] + [_tdesc(i) for i in t.items]
    raise CompileError('type variable at the boundary')


_ST_RT = r"""
def _st_enc(v, t):
    if t == 'Int':
        if type(v) is not int: raise ValueError('Int expected')
        return v
    if t == 'Char':
        if type(v) is str and len(v) == 1: return ord(v)
        raise ValueError('Char expected (a 1-character str)')
    if t == 'Bool':
        if type(v) is not bool: raise ValueError('Bool expected')
        return v
    if t in ('Tok', 'State', 'Text', 'Rec'): raise ValueError('not supported at the compiled boundary')
    if t[0] == 'Seq':
        if t[1] == 'Char' and type(v) is str: return [ord(c) for c in v]
        if not isinstance(v, (list, tuple)): raise ValueError('sequence expected')
        return [_st_enc(e, t[1]) for e in v]
    if not isinstance(v, (list, tuple)) or len(v) != len(t) - 1: raise ValueError('tuple arity')
    return [_st_enc(e, i) for e, i in zip(v, t[1:])]


def _st_dec(v, t):
    if t == 'Int':
        if type(v) not in (int, float) or type(v) is bool: raise ValueError('Int expected')
        return v
    if t == 'Char':
        if type(v) is not int or not 0 <= v <= 0x10FFFF: raise ValueError('char code expected')
        return chr(v)
    if t == 'Bool':
        if type(v) is not bool: raise ValueError('Bool expected')
        return v
    if t in ('Tok', 'State', 'Text', 'Rec'): raise ValueError('not supported at the compiled boundary')
    if t[0] == 'Seq':
        if not isinstance(v, list): raise ValueError('sequence expected')
        if t[1] == 'Char': return ''.join(_st_dec(e, 'Char') for e in v)
        return [_st_dec(e, t[1]) for e in v]
    if not isinstance(v, list) or len(v) != len(t) - 1: raise ValueError('tuple arity')
    return [_st_dec(e, i) for e, i in zip(v, t[1:])]
"""
