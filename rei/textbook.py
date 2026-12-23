"""The textbook: ordinary list functions REI was TAUGHT (experiments/TEXTBOOK-1 to -3 and TEXTBOOK-DEFAULT), offered to a solve as
operators. The author saw no task material; which functions a task gets is read from its visible cases alone (pick).

placement  'first'  the up to 6 functions that look closest to the task are operators and library entries for the whole solve; the
                    picker's work is charged to the solve (TEXTBOOK-1's arm PICK6: the same solves)
           'last'   REI's ordinary stages first; if they find nothing by 80 % of the allowance, the picker and one turn of COMPOSE-1
                    with the functions, NEURO-C2 with the rest (TEXTBOOK-3's arm LAST with its acceptance check corrected)
           ''       off
Which one runs: rei/defaults.py textbook_place (TEXTBOOK_DEFAULT per mode; REI_TEXTBOOK=0 | first | last; never under the legacy switch).

The volumes are the files of rei/knowledge/MANIFEST.json that have a `volume` number: a file and its hash, no code here. `picker`: how many of
its functions, from the first, the picker looks at; `steps`: the cost of single functions (without it a cautious one). Of a volume, the functions
whose types REI can hold are used (entries): a list of integers, or an integer, and at most one more integer. A function of ONE integer works on
each element of the list, as each_<name>; if it returns a list, the lists are joined. A function on other kinds (text, true/false, tuples, grids,
several arguments) is held in its own form, for tasks of those kinds: rei/textbook_kinds.py. A function on one or two integers is held both ways.

A function is the operator d_tb_<name> (list) or (list, number); d_tb_<name>_k<k> has the k the picker chose built in. They are in the
kernel's table only while something needs them: a solve that was offered them, the check of an answer that came from such a solve, and
wherever library entries or kept solutions that call them are installed (Rei._named). A program that leaves a solve calls d_tb_*
operators, never the solve's temporary library entries, so it can be kept, translated and compiled (rei/to_python.py).

The picker's work grows with the length of the lists, so it has a limit: SHARE of the allowance, and never more than is left. A picker that
reaches it stops before the work that would exceed it, and the solve gets the best of the functions it had looked at. In real time the clock stops it as well.

Charge, on top of the evaluator's own: one visit per 8 steps, rounded up (steps); a call above MAX_STEPS is refused.
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import importlib.util
import json
import os
import time as _time                                        # the machine's clock; rei/work.py does not replace it here
import math
from pathlib import Path

from rei import defaults as _defaults, kinds, textbook_kinds

SHELF = Path(__file__).resolve().parent / 'knowledge'
VOLUMES = sorted(((v['volume'], n, v) for n, v in json.loads((SHELF / 'MANIFEST.json').read_text(encoding='utf-8'))['files'].items() if 'volume' in v), key=lambda v: v[0])
VERSION = '+'.join(v['version'] for _, _, v in VOLUMES)
PLACES = ('first', 'last')
PREFIX = 'd_tb_'
OFFERED = 6
SHORTLIST = int(os.environ.get('REI_TEXTBOOK_SHORTLIST') or 50)                                             # functions the probe pass sends on to the picker
N_PROBES = 12                                              # fixed probe inputs per argument kind, run once per function and process
LAST_PICKER = 0.6                                          # placement 'last' with the probe pass: the most of the reserve the picker may use; the search needs the rest
OVERRUN = 5e-5                                             # placement 'last': COMPOSE-1 looks at its clock too rarely on long lists; seconds kept back per visible value
COMPARED = [0]                                             # functions of the task's kind the last picker run chose from
REACHED = [()]                                             # positions of the functions the last picker run finished
SECOND = [int(os.environ.get('REI_TEXTBOOK_SECOND') or _defaults.TEXTBOOK_SECOND)]  # places for second pieces chosen on the first pieces' outputs (0: off)
ADDED = [int(os.environ.get('REI_TEXTBOOK_ADDED') or _defaults.TEXTBOOK_ADDED)]  # probe pass: places beside the usual OFFERED for functions only the probe finds (0: the probe replaces the usual ones)
ADDED_FROM = 10                                             # so many of them, the closest, go to the picker
SECOND_FROM = 3                                            # the best first pieces whose outputs the second search reads
SECOND_ROOM = 1.0                                          # the second search may use at most this many times the first search's visits
SHARE = 0.2                                                # placement 'last': the reserve; both: the most of an allowance the picker may use
STEPS_PER_VISIT = 8
MAX_STEPS = 100_000
MAX_NUMBER = 10 ** 12
KS = range(10)
MAX_CASES = 8
QUADRATIC = {'count_pairs_summing_to', 'count_inversions', 'sort_by_frequency', 'group_equal', 'next_greater', 'earlier_occurrences',
             'suffix_sums', 'new_records', 'values_occurring_once', 'most_common', 'remove_smallest', 'dense_ranks', 'alternate_low_high',
             'shared_by_halves', 'longest_increasing_block', 'running_products', 'product', 'number_from_digits'}
# volume 1: a call's steps by function name (source text: rei/to_python.py puts the same expression into compiled programs)
STEPS = {**{n: 'n * n + 1' for n in QUADRATIC},
         **{n: 'n + sum(math.isqrt(abs(x)) for x in xs)' for n in ('divisor_counts', 'keep_primes')},
         'window_sums': 'n * max(1, min(k, n)) + 1', 'repeat_each': 'n * (1 + max(0, k)) + 1', 'extend_by_last_two': 'n + max(0, k) ** 2 + 1'}
_BOOK, _SPECS, _CALLS, _SHELF = [], {}, {}, []                          # once per process: caches elsewhere know operators by name and function
_ACTIVE = [None]                                           # the First of the running solve
GIVEN = [None]                                             # in a worker of rei/portfolio_pool.py: what the parent's picker chose
LAST = None                                                # the last solve's record; None: nothing was offered to it


def each(fn, flat):
    """a function of one integer (and k) as a function of a list: every element's value, or their lists joined"""
    if flat: return lambda xs, *k: [y for x in xs for y in fn(x, *k)]
    return lambda xs, *k: [fn(x, *k) for x in xs]


def entries(functions, v):
    """the functions of a volume that REI can hold, in its order, in one form: name, fn, param (it takes k), returns ('list' | 'int'), base (the
    function's own name), args, ret (its annotations; () for each_<name>), kinds (its operator is one of rei/textbook_kinds.py), each (None | 'one' | 'joined'), steps (source text of n, xs, k), picker (the picker looks at it)"""
    out = []
    for i, e in enumerate(functions):
        args = e.get('args') or ['list[int]'] + ['int'] * bool(e['param']); returns = {'list': 'list[int]'}.get(e['returns'], e['returns'])
        own = {'base': e['name'], 'volume': v['volume'], 'picker': i < v['picker'], 'args': tuple(args), 'ret': returns}
        flat = args[0] in ('list[int]', 'int') and args[1:] in ([], ['int']) and returns in ('list[int]', 'int')
        if textbook_kinds.held(args, returns):
            own.update(parsed=tuple(map(kinds.parse, args)), gives=kinds.parse(returns))
            if not flat or args[0] == 'int':
                cost = v.get('steps', {}).get(e['name']) or 'n + sum(x * x for x in xs)' + (' + n * k * k' if len(args) == 2 else '') + ' + 1'
                out.append({**own, 'name': e['name'], 'fn': e['fn'], 'param': len(args) > 1 and args[-1] == 'int', 'returns': returns, 'each': None, 'kinds': True, 'steps': cost,
                            'count': eval(f'lambda n, xs, k: {cost}', {'math': math})})  # noqa: S307  (shipped text)
        if not flat: continue
        k = len(args) == 2; one = None if args[0] == 'list[int]' else 'joined' if returns == 'list[int]' else 'one'
        cost = STEPS.get(e['name'], 'n + 1') if v['volume'] == 1 else v.get('steps', {}).get(e['name']) or \
            ('n * n' if one is None else 'n + sum(x * x for x in xs)') + ('' if not k else ' + n * abs(k)' if one is None else ' + n * k * k') + ' + 1'
        out.append({**own, 'name': ('each_' if one else '') + e['name'], 'fn': each(e['fn'], one == 'joined') if one else e['fn'], 'param': k,
                    'returns': 'list' if one or returns == 'list[int]' else 'int', 'each': one, 'kinds': False, 'steps': cost,
                    'count': eval(f'lambda n, xs, k: {cost}', {'math': math})})  # noqa: S307  (shipped text)
    for e in out:
        if e['each']: e['args'] = ()                        # its own form stands for it on tasks of other kinds
    return out


def book():
    """every function REI can hold, volume after volume"""
    if not _BOOK:
        got = []; _SHELF.clear()
        for number, file, v in VOLUMES:
            path = SHELF / file
            if hashlib.sha256(path.read_bytes()).hexdigest() != v['sha256']: raise ValueError(f'{file} is not the shipped file')
            s = importlib.util.spec_from_file_location(f'rei_textbook_v{number}', path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
            mine = entries(m.FUNCTIONS, v); got += mine; _SHELF.append({'volume': number, 'functions': len(m.FUNCTIONS), 'usable': len({e['base'] for e in mine}), 'skipped': len(m.FUNCTIONS) - len({e['base'] for e in mine}),
                           'integer_lists': sum(not e['kinds'] for e in mine), 'picker': len({e['base'] for e in mine if e['picker']})})
        names = [e['name'] for e in got]
        if len(set(names)) != len(names): raise ValueError(f'two functions of one name: {sorted({n for n in names if names.count(n) > 1})}')
        _BOOK.extend(got)
    return _BOOK


def shelf():
    """per volume: its functions, how many REI can hold, how many are skipped for their types, how many the picker looks at"""
    book(); return list(_SHELF)


def volumes_on():
    """the volumes the picker looks at: REI_TEXTBOOK_VOLUMES ('1', '1-4', '1,3'; to measure them), else rei/defaults.py TEXTBOOK_VOLUMES"""
    from rei import defaults
    out = set()
    for part in (os.environ.get('REI_TEXTBOOK_VOLUMES') or defaults.TEXTBOOK_VOLUMES).replace(',', ' ').split():
        a, _, b = part.partition('-'); out |= set(range(int(a), int(b or a) + 1))
    return out


def probing():
    """the probe pass: every function is compared with the task, whatever its place in its volume. REI_TEXTBOOK_PROBE=1 | 0, else rei/defaults.py"""
    from rei import defaults
    s = os.environ.get('REI_TEXTBOOK_PROBE', ''); return defaults.TEXTBOOK_PROBE if s == '' else s != '0'


def looked_at():
    """[(position, entry)] for the picker: the volumes that are on, of each the first `picker` functions (with the probe pass: all of them).
    In turns, one of each volume, so that a picker that is stopped has seen something of every volume"""
    on, whole, turn, out = volumes_on(), probing(), {}, []
    for i, e in enumerate(book()):
        if e['volume'] in on and (whole or e['picker']): v = e['volume'], e['kinds']; turn[v] = turn.get(v, -1) + 1; out.append((turn[v], i, e))
    return [(i, e) for _, i, e in sorted(out, key=lambda t: t[:2])]


def by_volume(positions):
    out = {}
    for i in positions: out[book()[i]['volume']] = out.get(book()[i]['volume'], 0) + 1
    return {str(v): n for v, n in sorted(out.items())}


# ---- the operators ---------------------------------------------------------------------------------------------------
def steps(e, xs, k): return e['count'](len(xs), xs, k)


def visits(count): return -(-count // STEPS_PER_VISIT)


def apply(e, xs, k, charge):
    """The function's value. ValueError if it is undefined, too large or too long; charge(visits) is called before the work."""
    if type(xs) is not list or any(type(x) is not int for x in xs) or (e['param'] and type(k) is not int):
        charge(1); raise ValueError('textbook: integers only')
    s = steps(e, xs, k)
    if s > MAX_STEPS:
        charge(1); raise ValueError('textbook: too many steps')
    charge(visits(s))
    try:
        y = e['fn'](list(xs), k) if e['param'] else e['fn'](list(xs))
    except Exception as err:  # noqa: BLE001  (any failure of the function is an operator error)
        raise ValueError(f'textbook: {type(err).__name__}') from None
    values = y if e['returns'] == 'list' else [y]
    if type(values) is not list or any(type(v) is not int or abs(v) > MAX_NUMBER for v in values):
        raise ValueError('textbook: result outside the value limits')
    charge(visits(len(values)))
    return y


def _charge_active(v):
    from rei import work
    m = work.active()
    if m is not None: m.charge('visits_logical', v)


def spec(e, k=None):
    """(operator name, operator); k: the function with that k built in."""
    n = PREFIX + e['name'] + ('' if k is None else f'_k{k}')
    if n not in _SPECS and e['kinds']: _SPECS[n] = textbook_kinds.spec(e, k, _charge_active)
    if n not in _SPECS:
        out = 'list' if e['returns'] == 'list' else 'number'
        if e['param'] and k is None: _SPECS[n] = (('list', 'number'), out, lambda x, j, e=e: apply(e, x, j, _charge_active))
        else: _SPECS[n] = (('list',), out, lambda x, e=e, k=k: apply(e, x, k, _charge_active))
    return n, _SPECS[n]


def parse(name):
    """(entry, k or None) of an operator name, or None"""
    if not name.startswith(PREFIX): return None
    where = {e['name']: e for e in book()}; rest = name[len(PREFIX):]
    if rest in where: return where[rest], None
    stem, _, k = rest.rpartition('_k')
    return (where[stem], int(k)) if stem in where and where[stem]['param'] and k in map(str, KS) else None


def known(name):
    """the operator of that name, or None"""
    got = parse(name)
    return None if got is None else spec(*got)[1]


def operators(program):
    """names of the textbook operators a program calls"""
    if not isinstance(program, list) or not program: return set()
    out = {program[0]} if isinstance(program[0], str) and program[0].startswith(PREFIX) else set()
    return out.union(*[operators(c) for c in program[1:]])


def of_entry(name, body):
    """operators() of a library entry, by its content-addressed name"""
    if name not in _CALLS: _CALLS[name] = tuple(sorted(operators(body)))
    return _CALLS[name]


def install(names):
    """put the named operators into the kernel's table; returns those that were not there"""
    from exnihilo import cosmos
    added = []
    for n in sorted(names):
        got = None if n in cosmos.OPS else parse(n)
        if got is not None: cosmos.OPS[n] = spec(*got)[1]; added.append(n)
    return added


@contextlib.contextmanager
def for_memory(name, m):
    """the textbook operators a stored memory of rei/onerei_memory.py calls (itself or in its dependencies), in the table for a block"""
    k = 'memory ' + name
    if k not in _CALLS: _CALLS[k] = tuple(sorted(set().union(*[operators(b) for b in (m['program'], *m['deps'].values())])))
    added = install(_CALLS[k]) if _CALLS[k] else ()
    try: yield
    finally:
        if added:
            from exnihilo import cosmos
            for n in added: cosmos.OPS.pop(n, None)


def own_source(e):
    """source lines a function needs to run alone: its file's imports, then the constants and functions of the file it uses, itself last"""
    file = next(f for n, f, _ in VOLUMES if n == e['volume'])
    if file not in _CALLS:
        text = (SHELF / file).read_text(encoding='utf-8'); tops = ast.parse(text).body
        named = {t.id: n for n in tops if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)} | {n.name: n for n in tops if isinstance(n, ast.FunctionDef)}
        _CALLS[file] = text.splitlines(), [n for n in tops if isinstance(n, (ast.Import, ast.ImportFrom)) and getattr(n, 'module', '') != '__future__'], named
    text, imports, named = _CALLS[file]; order = []

    def visit(name):
        if name in order: return
        for n in ast.walk(named[name]):
            if isinstance(n, ast.Name) and n.id in named and n.id != name and n.id not in order: visit(n.id)
        order.append(name)
    visit(e['base'])
    return [l.rstrip() for n in [*imports, *(named[o] for o in order)] for l in text[n.lineno - 1:n.end_lineno]]      # a def's lineno: without its decorator


def source(name):
    """(signature, source lines of _<name>) for rei/to_python.py, or None: the function's own code with apply's checks"""
    got = parse(name)
    if got is None: return None
    e, k = got; (ins, out, _) = spec(e, k)[1]
    if e['kinds']: return textbook_kinds.source(name, e, k, own_source(e))
    k_ = ', k' if e['param'] else ''; one = f"{e['base']}(x{k_})"
    call = {None: f"{e['base']}(list(xs){k_})", 'one': f'[{one} for x in xs]', 'joined': f'[y for x in xs for y in {one}]'}[e['each']]
    lines = [f'def _{name}({"xs, k" if len(ins) == 2 else "xs"}):', '    import math']
    if k is not None: lines.append(f'    k = {k}')
    lines += ['    if type(xs) is not list or any(type(x) is not int for x in xs)' + (' or type(k) is not int' if e['param'] else '') + ": raise ValueError('argument')",
              '    n = len(xs)', f"    if {e['steps']} > {MAX_STEPS}: raise ValueError('too many steps')"]
    lines += ['    ' + l if l else l for l in own_source(e)]
    lines += ['    try: y = ' + call, "    except Exception as err: raise ValueError('undefined') from None",
              '    v = ' + ('y' if out == 'list' else '[y]'),
              f"    if type(v) is not list or any(type(a) is not int or abs(a) > {MAX_NUMBER} for a in v): raise ValueError('value')", '    return y']
    return (tuple(ins), out), lines


# ---- the picker (as measured: experiments/TEXTBOOK-1/offer.py) ---------------------------------------------------------
BEFORE = (('reverse', lambda x: x[::-1]), ('d_nsort', sorted), ('d_tail', lambda x: x[1:]), ('d_init', lambda x: x[:-1]))
AFTER = BEFORE + (('sum', sum), ('d_max', max), ('d_min', min), ('length', len), ('d_head', lambda x: x[0]), ('d_last', lambda x: x[-1]))
EXACT_AFTER_STEP = 2.5                                      # a function plus one step gives the target; one_step's own scale: equal 3, one map 1


def size(v): return len(v) + 1 if isinstance(v, list) else 1


def _after(outs, ys):
    for _, f in AFTER:
        try:
            if all(f(o) == y for o, y in zip(outs, ys)): return True
        except (ValueError, IndexError, TypeError): pass
    return False


class Stop(Exception):
    """the picker reached its limit"""


class _Enough(Exception):
    """the second search reached its own share; the first search's choice stands"""


# ---- the kind filter: before anything runs, only functions that can take the task's input and give its output's family -------
FAMILY = {'int': 'number', 'float': 'number', 'str': 'text', 'bool': 'truth'}


def integer_form(entries): return [(i, e) for i, e in entries if not e['kinds']]


def signature(e):
    """(argument kinds, result kind) of an entry: volume 1's entries in its own terms (list of integers, optional integer k),
    later volumes by their declared 'args' and 'returns'"""
    if e.get('kinds', 'args' in e): return tuple(e['args']), e['returns']
    return (('list[int]', 'int') if e['param'] else ('list[int]',)), ('list[int]' if e['returns'] == 'list' else 'int')


def value_kind(v):
    if type(v) is bool: return 'bool'
    if type(v) in (int, float, str): return type(v).__name__
    if isinstance(v, tuple): return 'tuple[' + ','.join(value_kind(a) for a in v) + ']'
    if isinstance(v, list):
        ks = {value_kind(a) for a in v}
        return 'list[?]' if not ks else 'list[' + ks.pop() + ']' if len(ks) == 1 else 'list[mixed]'
    return 'other'


def _one(kinds):
    """the one kind of a set of value kinds (an empty list fits any list), or None"""
    ks = set(kinds)
    if len(ks) > 1 and 'list[?]' in ks and all(k.startswith('list[') for k in ks): ks.discard('list[?]')
    return ks.pop() if len(ks) == 1 else None


def family(kind):
    """number, text, truth, pair or None (unknown); a list has its elements' family"""
    if kind is None: return None
    inner = kind[5:-1] if kind.startswith('list[') else kind
    return 'pair' if inner.startswith('tuple[') else FAMILY.get(inner)


_INDEX = {}                                                # one per entry list (by identity of its entries): built once per process


def _key(entries):
    """identity of an entry list: its positions and entry objects (hashing ids, no function runs)"""
    return hash(tuple((i, id(e)) for i, e in entries))


def kind_index(entries):
    """{(first argument kind, result family): [(i, e)] in book order}, plus {(kind, None): every entry for that kind}; built once.
    Entries whose other argument is not a single integer k are left out (the picker chooses no other argument)."""
    key = _key(entries)
    if key not in _INDEX:
        ix = {}
        for i, e in entries:
            args, ret = signature(e)
            if len(args) > 2 or any(a != 'int' for a in args[1:]):
                continue
            ix.setdefault((args[0], family(ret)), []).append((i, e)); ix.setdefault((args[0], None), []).append((i, e))
        _INDEX[key] = ix
    return _INDEX[key]


def kind_filter(cases, entries):
    """the entries whose first argument is the task's input kind, whose other argument (if any) is an integer k (the only one the
    picker chooses), and whose result has the family of the task's outputs (any family when the outputs' family is unknown, as for
    empty lists). Static: no function runs and nothing is charged; a lookup in an index built once per entry list, so the cost per
    task does not grow with the number of functions. On integer-list tasks every volume-1 entry passes."""
    tin = _one(value_kind(c['input']) for c in cases); tout = family(_one(value_kind(c['output']) for c in cases))
    if tin is None: return []
    return list(kind_index(entries).get((tin, tout), []))


# ---- the probe pass: every kind-matching function is compared with the task by cheap properties; the best go to the picker -----
_TABLE = {}                                                # (index key) -> {unit: properties}: built once per entry list and process
WORDS = ('apple', 'bat', 'cat', 'dog', 'egg', 'fig', 'go', 'hi', 'ink', 'jam', 'Kit', 'LOW', 'mix', 'no', 'odd', 'pi')


def _split(k):
    out, depth, cur = [], 0, ''
    for ch in k:
        depth += (ch == '[') - (ch == ']')
        if ch == ',' and depth == 0: out.append(cur); cur = ''
        else: cur += ch
    return out + [cur]


def _gen(kind, rng):
    if kind == 'int': return rng.randint(-9, 30)
    if kind == 'float': return round(rng.uniform(-10, 10), 2)
    if kind == 'bool': return rng.random() < 0.5
    if kind == 'str': return ' '.join(rng.choice(WORDS) for _ in range(rng.randint(0, 4)))
    if kind.startswith('list['): return [_gen(kind[5:-1], rng) for _ in range(rng.randint(1, 7))]
    if kind.startswith('tuple['):
        parts = _split(kind[6:-1])
        if len(parts) == 2 and parts[1] == '...': return tuple(_gen(parts[0], rng) for _ in range(rng.randint(1, 4)))
        return tuple(_gen(q, rng) for q in parts)
    raise ValueError(kind)


def probes(kind):
    import random
    rng = random.Random('textbook-probes-' + kind)
    return [_gen(kind, rng) for _ in range(N_PROBES)]


def _shape(v):
    if type(v) is bool: return 'bool'
    if type(v) in (int, float): return 'num'
    if type(v) is str: return 'str'
    if isinstance(v, tuple): return 'tuple'
    if isinstance(v, list): return 'pairs' if v and isinstance(v[0], tuple) else 'list'
    return 'other'


def _prop(x, y):
    """cheap properties of one (input, output) pair: output shape, length against input length, order kept, values taken from the
    input or new, sortedness, range, simple numeric relations"""
    f = {'y:' + _shape(y): 1.0}; seq = ('list', 'str', 'tuple', 'pairs')
    if type(y) in (int, float) and type(y) is not bool:
        f['y:zero'] = float(y == 0); f['y:neg'] = float(y < 0); f['y:small'] = float(0 <= y <= 9)
        if _shape(x) in seq:
            f['n:len'] = float(y == len(x)); f['n:le_len'] = float(0 <= y <= len(x))
            nums = [v for v in x if type(v) in (int, float) and type(v) is not bool]
            if nums:
                f['n:in_x'] = float(y in nums); f['n:sum'] = float(y == sum(nums)); f['n:max'] = float(y == max(nums))
                f['n:min'] = float(y == min(nums)); f['n:ends'] = float(y in (x[0], x[-1])); f['n:ge_max'] = float(y >= max(nums))
        elif type(x) in (int, float):
            f['n:gt'] = float(y > x); f['n:lt'] = float(y < x); f['n:eq'] = float(y == x)
    if type(y) is bool: f['b:true'] = float(y)
    if _shape(y) in seq and _shape(x) in seq:
        lx, ly = len(x), len(y)
        f['l:eq'] = float(ly == lx); f['l:lt'] = float(ly < lx); f['l:gt'] = float(ly > lx); f['l:0'] = float(ly == 0)
        f['l:minus1'] = float(ly == lx - 1); f['l:double'] = float(lx > 0 and ly == 2 * lx)
        try:
            sx = set(map(repr, x)); sy = set(map(repr, y))
            f['e:subset'] = float(sy <= sx); f['e:new'] = float(bool(sy - sx)); f['e:perm'] = float(sorted(map(repr, x)) == sorted(map(repr, y)))
            it = iter(list(x)); f['o:subseq'] = float(all(v in it for v in list(y))); f['o:prefix'] = float(list(y) == list(x)[:ly])
            f['o:reverse'] = float(list(y) == list(x)[::-1]); f['o:agree'] = sum(a == b for a, b in zip(x, y)) / max(lx, ly, 1)
            f['y:sorted'] = float(ly > 1 and all(a <= b for a, b in zip(y, y[1:])))
            f['y:unique'] = float(len(sy) == ly)
        except Exception: pass  # noqa: BLE001
    return f


def properties(pairs):
    """the averaged _prop of (input, output) pairs, plus whether the output is constant and the share of distinct outputs"""
    acc, n, outs = {}, 0, []
    for x, y in pairs:
        for k, v in _prop(x, y).items(): acc[k] = acc.get(k, 0.0) + v
        n += 1; outs.append(repr(y))
    out = {k: v / n for k, v in acc.items()} if n else {}
    if n: out['y:const'] = float(len(set(outs)) == 1); out['y:distinct'] = len(set(outs)) / n
    return out


def _run(e, x, k):
    a = list(x) if isinstance(x, list) else x
    return e['fn'](a, k) if (e.get('param') or len(signature(e)[0]) == 2) else e['fn'](a)


def probe_table(entries):
    """{position: [(k, properties on the probes of its argument kind, error share)]} for every entry, computed once per entry list and
    process (no task material; uncharged like every process-level cache)"""
    key = _key(entries)
    if key not in _TABLE:
        tab = {}
        for i, e in entries:
            args, _ = signature(e)
            if len(args) > 2 or any(a != 'int' for a in args[1:]): continue
            xs = probes(args[0]); rows = []
            for k in (KS if len(args) == 2 else (None,)):
                pairs, err = [], 0
                for x in xs:
                    try: pairs.append((x, _run(e, x, k)))
                    except Exception: err += 1  # noqa: BLE001
                rows.append((k, properties(pairs), err / len(xs)))
            tab[i] = rows
        _TABLE[key] = tab
    return _TABLE[key]


def shortlist(cases, entries, n=SHORTLIST, table_of=None):
    """(the n kind-matching entries whose probe properties are closest to the task's, in that order; visits for the comparison).
    Every matching entry is compared, whatever its place in the book: L1 distance between the task's properties (visible cases) and
    each k's probe properties, plus the error share; an entry's distance is its best k's."""
    tab = probe_table(table_of if table_of is not None else entries)
    t = properties([(c['input'], c['output']) for c in cases[:MAX_CASES]]); ranked = []; work_ = 0
    for i, e in entries:
        best = None
        for k, p, err in tab.get(i, ()):
            keys = set(t) | set(p); work_ += len(keys)
            d = sum(abs(t.get(q, 0.0) - p.get(q, 0.0)) for q in keys) + 2.0 * err
            if best is None or d < best: best = d
        if best is not None: ranked.append((best, i, e))
    ranked.sort(key=lambda r: (r[0], r[1]))
    return [(i, e) for _, i, e in ranked[:n]], visits(work_)


def usual(entries):
    """the entries the picker compares without the probe pass: the first `picker` functions of the first volume that is on"""
    first = min((e['volume'] for _, e in entries), default=None)
    return [(i, e) for i, e in entries if e['volume'] == first and e['picker']]


def pick(cases, entries, n, room=None, until=None, second=0, base=None, added=0):
    """([(textbook position, k or None)] best first, at most n; visits; whether it was stopped, and these are the best of what it had finished).
    Deterministic: ties go to the earlier function, then the smaller k.
    room: the most visits it may use; it stops before the work that would exceed it. until: the same for the clock (perf_counter), real time only.
    second: places kept for SECOND pieces (0: off). The SECOND_FROM best first pieces that give integer lists are applied to the inputs, and every
    entry is scored on their outputs against the targets; an entry whose output there scores above its first piece alone takes one of the last
    `second` places (best pair first). That search may use at most SECOND_ROOM times the first search's visits (and never more than room); when it
    reaches that, the places found so far stand.
    base: positions with n places of their own; every other entry competes only for `added` places after them (second pieces come first there)."""
    spent = [0]

    def charge(v):
        spent[0] += v
        if room is not None and spent[0] > room or until is not None and _time.perf_counter() > until: raise Stop
    xs = [c['input'] for c in cases[:MAX_CASES]]; ys = [c['output'] for c in cases[:MAX_CASES]]
    ints = lambda v: isinstance(v, list) and all(type(a) is int for a in v)  # noqa: E731
    ranked, same = [], set(); REACHED[0] = done = []

    def used(): return spent[0] if room is None else min(spent[0], room)                          # the charge that crossed the limit came before its work

    def top(): return [(i, k) for _, i, k in sorted(ranked, key=lambda r: r[:2])]

    def seats():
        if base is None: return top()[:n], n
        own = [t for t in top() if t[0] in base][:n]
        return own + [t for t in top() if t[0] not in base], len(own) + added
    try: score = _rank(xs, ys, ints, entries, charge, ranked, same, done)
    except Stop: order, n_ = seats(); return order[:n_], used(), True
    order, n_ = seats()
    if not second or not ranked: return order[:n_], used(), False
    if base is None: order = top()
    return _second(order, n_, second, entries, xs, score, charge, spent, room, until, top()), used(), False


def _rank(xs, ys, ints, entries, charge, ranked, same, done):
    """fills ranked with (-score, position, k); returns the score"""
    from exnihilo import macfac, semantic_memory as SM
    from rei.solver import Rei
    charge(visits(sum(map(size, xs)) + sum(map(size, ys))))
    if not xs or not all(map(ints, xs)) or not (all(map(ints, ys)) or all(type(y) is int for y in ys)):
        return
    ft = macfac.features(list(zip(xs, ys))); seen = {}

    def score(outs):
        """REI's own measure for library entries (Rei._select_relevance: behavior), plus an exact match after one more step"""
        key = repr(outs)
        if key not in seen:
            values = sum(map(size, outs)) + sum(map(size, xs)) + sum(map(size, ys))
            charge(2 * values)
            s = 0.5 * sum(SM.similarity(o, y) for o, y in zip(outs, ys)) / len(ys) + 0.5 * macfac.cosine(ft, macfac.features(list(zip(xs, outs))))
            near = Rei.one_step(outs, ys) if isinstance(ys[0], list) else 3.0 if outs == ys else 0.0
            if near < EXACT_AFTER_STEP and isinstance(outs[0], list):
                charge(visits(len(AFTER) * sum(map(size, outs))))
                if _after(outs, ys): near = EXACT_AFTER_STEP
            seen[key] = s + near
        return seen[key]
    inputs = [(None, xs)]
    for name, f in BEFORE:
        zs = [f(x) for x in xs]; charge(visits(sum(map(size, xs))))
        if zs != xs: inputs.append((name, zs))
    for i, e in entries:
        best = None
        for k in (KS if e['param'] else (None,)):
            key = []
            for name, zs in inputs[:1] if e.get('each') else inputs:                      # element by element: a reordering after it is the same
                try: outs = [apply(e, z, k, charge) for z in zs]
                except ValueError: key.append(None); continue
                key.append(repr(outs))
                if outs == zs or all(o == outs[0] for o in outs) and len(outs) > 1: continue      # does nothing, or ignores the input
                s = score(outs) - (0.25 if name else 0.0)
                if best is None or s > best[0]: best = (s, k, key)
        if best is not None and tuple(best[2]) not in same:                                      # behaves like a function already ranked
            same.add(tuple(best[2])); ranked.append((-best[0], i, best[1]))
        done.append(i)
    return score


def _second(top, n, second, entries, xs, score, charge, spent, room, until, best):
    """pick()'s second search; returns the offer. top: the order of the places; best: the pieces by score"""
    first = top[:max(0, n - second)]
    limit = spent[0] + int(SECOND_ROOM * spent[0])
    book_ = dict(entries)

    def charge2(v):                                         # the second search never stops the picker: it ends at its own share
        if spent[0] + v > limit or room is not None and spent[0] + v > room or until is not None and _time.perf_counter() > until:
            raise _Enough
        charge(v)
    pairs = []
    try:
        for i, k in best[:SECOND_FROM]:
            try: mids = [apply(book_[i], x, k, charge2) for x in xs]
            except ValueError: continue
            if not all(isinstance(m, list) for m in mids): continue
            try: alone = score(mids)
            except Stop: raise _Enough
            for j, e in entries:
                if j == i: continue
                for k2 in (KS if e['param'] else (None,)):
                    try: outs = [apply(e, m, k2, charge2) for m in mids]
                    except ValueError: continue
                    if outs == mids or all(o == outs[0] for o in outs) and len(outs) > 1: continue
                    try: s = score(outs)
                    except Stop: raise _Enough
                    if s > alone: pairs.append((-s, j, k2 if k2 is not None else -1, i))
    except _Enough:
        pass
    offer = list(first); taken = {i for i, _ in offer}
    for _, j, k2, i in sorted(pairs):
        if len(offer) >= n: break
        if j in taken or i not in taken: continue
        offer.append((j, None if k2 == -1 else k2)); taken.add(j)
    for i, k in top[len(first):]:                           # places no second piece took: the next first pieces, as without it
        if len(offer) >= n: break
        if i not in taken: offer.append((i, k)); taken.add(i)
    return offer


def visits_in(seconds):
    """how many visits fit into `seconds` and into what is left of the solve's (or specialist's) allowance"""
    from rei import work
    m = work.active(); one = round(work.RATES['visits_logical'] * work.SCALE); n = round(seconds * work.SCALE) // one
    return max(0, n if m is None or m.limit is None else min(n, (m.limit - m.units()) // m.units_rate['visits_logical']))


def picked(task, seconds):
    """(the picker's choice, its visits, whether it was stopped) with at most `seconds`: of charged work under a work budget, else also of
    the clock"""
    from rei import work
    m = work.active(); room = visits_in(seconds); until = _time.perf_counter() + seconds if m is None or m.limit is None else None
    textbook_kinds.DIRECT[0] = None; other = textbook_kinds.typed(task); pre = 0; every = looked_at()
    if other is not None:
        a = (other, every, OFFERED, room, until)
        return textbook_kinds.pick(*a) if m is None else work._excluded(m, 'textbook.pick', textbook_kinds.pick, a, {})
    every = integer_form(every); looked = kind_filter(task['cases'], every); COMPARED[0] = len(looked)
    base, added = None, 0
    if probing() and ADDED[0]:
        own = usual(looked); base = {i for i, _ in own}; added = ADDED[0]
        near, pre = shortlist(task['cases'], [t for t in looked if t[0] not in base], ADDED_FROM, table_of=every); looked = own + near
    elif probing(): looked, pre = shortlist(task['cases'], looked, table_of=every)
    if pre > room: REACHED[0] = (); return [], room, True
    a = (task['cases'], looked, OFFERED, room - pre, until, SECOND[0], base, added)
    offer, v, stopped = pick(*a) if m is None else work._excluded(m, 'textbook.pick', pick, a, {})
    return offer, v + pre, stopped


def chosen(picks):
    """([(name, operator, body or None)] in textbook order; the picker's visits; what the record says of it) of picked()"""
    offer, v, stopped = picks
    out = []
    for i, k in sorted(offer, key=lambda o: o[0]):          # textbook order, not rank: pools are cached by the set of names
        e = book()[i]
        for name, op in [spec(e)] + ([spec(e, k)] if k is not None else []):
            out.append((name, op, [name, ['input']] if len(op[0]) == 1 and op[1] == 'list' and not e['kinds'] else None))
    return out, v, {'offered': len(offer), 'picker_visits': v, 'names': [book()[i]['name'] + ('' if k is None else f' k={k}') for i, k in offer],
                    'compared': COMPARED[0], 'reached': by_volume(REACHED[0]), 'volumes': by_volume(i for i, _ in offer),
                    'picker_stopped': stopped}


def takes(task):
    """what both the picker and COMPOSE-1 accept: a list of integers in and out in every case; or a task of other kinds"""
    if textbook_kinds.typed(task) is not None: return True
    return bool(task['cases']) and all(type(v) is list and all(type(a) is int for a in v) for c in task['cases'] for v in (c['input'], c['output']))


# ---- one solve -------------------------------------------------------------------------------------------------------
class Off:
    """a solve without the textbook"""
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def pay(self, seconds): return seconds
    def finish(self, r): return r


class First:
    """placement 'first'. Entered outside every other context of Rei.solve; pay() charges the picker inside the profile."""

    def __init__(self, rei, task, seconds): self.rei, self.task, self.seconds = rei, task, seconds

    def __enter__(self):
        global LAST
        from exnihilo.cosmos import dump
        from rei.solver import lib_name
        t0 = _time.perf_counter(); rei = self.rei
        self.picks = GIVEN[0] or picked(self.task, SHARE * self.seconds)
        self.offer, self.visits, record = chosen(self.picks)
        have = {dump(b) for b in rei.library}
        self.bodies = [b for _, _, b in self.offer if b is not None and dump(b) not in have]
        self.entries = {lib_name(b): b[0] for b in self.bodies}
        LAST = {'version': VERSION, 'place': 'first', **record}
        self.archived = rei.archived                        # a function she learned as an entry of her own is offered all the same
        self.library = rei.library
        self.ops = self._put()
        mine = {lib_name(b) for _, _, b in self.offer if b is not None}
        if mine & set(rei.archived): rei.archived = [n for n in rei.archived if n not in mine]
        self.elapsed = _time.perf_counter() - t0
        self.outer = _ACTIVE[0]; _ACTIVE[0] = self
        return self

    @contextlib.contextmanager
    def taken_out(self):
        """her library and archive as they were before this solve, for a block"""
        rei = self.rei; now = rei.library, rei.archived
        rei.library, rei.archived = self.library, self.archived
        try: yield
        finally: rei.library, rei.archived = now

    def _put(self):
        self.rei.library = list(self.rei.library) + self.bodies
        return install(n for n, _, _ in self.offer)

    def _take(self, ops):
        from exnihilo import cosmos
        from exnihilo.cosmos import dump
        for n in ops: cosmos.OPS.pop(n, None)
        keys = {dump(b) for b in self.bodies}
        self.rei.library = [q for q in self.rei.library if dump(q) not in keys]

    def __exit__(self, *a):
        _ACTIVE[0] = self.outer
        self._take(self.ops); self.rei.archived = self.archived
        return False

    def pay(self, seconds):
        from rei import work
        m = work.active()
        if m is None or m.limit is None: return max(0.0, seconds - self.elapsed)      # real time: the picker has already used it
        if not self.visits: return seconds
        m.charge('visits_logical', self.visits)
        return seconds - self.visits * work.RATES['visits_logical']

    def finish(self, r):
        if not isinstance(r, dict) or r.get('program') is None: return r
        ok = r['ok']

        def ok_installed(cases):                            # the program was found with these operators and entries in place
            ops = self._put()
            try: return ok(cases)
            finally: self._take(ops)
        return dict(r, program=rename(r['program'], self.entries), ok=ok_installed)


def before(rei):
    """context: `rei` without what placement 'first' added for the running solve. rei/portfolio_pool.py takes the state its workers
    replay from here: a worker enters the textbook itself, so entries of this solve (or an earlier one) must not be in it"""
    a = _ACTIVE[0]
    return a.taken_out() if a is not None and a.rei is rei else contextlib.nullcontext()


def picks():
    """what the running solve's picker chose, for GIVEN in a worker that replays the solve; None: no placement 'first'"""
    return None if _ACTIVE[0] is None else _ACTIVE[0].picks


def rename(p, names):
    return [names.get(p[0], p[0])] + [rename(c, names) if isinstance(c, list) else c for c in p[1:]] if isinstance(p, list) and p else p


class Last:
    """placement 'last': a specialist of rei/scheduler.py (post), one object per solve. Tasks the picker or COMPOSE-1 cannot take get
    exactly the solve without it. In real time the last stage's cap is lowered by the reserve; under a work budget the scheduler stops
    the ordinary stages at 80 % instead, and until then they are what they are without the textbook."""
    name = 'textbook'

    def __init__(self, rei, task): self.rei, self.task = rei, task; self.ran, self.ops, self.stack = False, [], contextlib.ExitStack()

    def __enter__(self):
        global LAST
        from rei import scheduler
        self.t0 = scheduler.now()
        LAST = {'version': VERSION, 'place': 'last', 'takes': takes(self.task), 'ran': False, 'offered': 0, 'picker_visits': 0}
        if not LAST['takes']: return self
        from exnihilo import reasoning
        from rei import compose1, work
        hook, own_pass = reasoning.TAIL_RESERVE[0], scheduler.first_baseline

        def tail(left=None):
            m = work.active()
            return 0.0 if m is not None and m.limit is not None else hook(left)    # charged work: scheduler.bounded alone keeps the reserve
        self.stack.callback(self.remove)
        reasoning.TAIL_RESERVE[0] = tail; self.stack.callback(reasoning.TAIL_RESERVE.__setitem__, 0, hook)
        # If COMPOSE-1 or CONST-1 answered, MH2's first run of a single component would pass for the solve's own pass: one more charged clock read
        scheduler.first_baseline = lambda: not compose1.SKIP[0] and own_pass(); self.stack.callback(setattr, scheduler, 'first_baseline', own_pass)
        self.stack.enter_context(scheduler.install(self))
        return self

    def __exit__(self, *a): return self.stack.__exit__(*a)

    @property
    def share(self):
        """the reserve belongs to the solve's own pass: none once this ran, and none in MH2's runs of single components"""
        from rei import compose1
        return 0.0 if self.ran or compose1.SKIP[0] else SHARE

    def remove(self):
        from exnihilo import cosmos
        for n in self.ops: cosmos.OPS.pop(n, None)
        self.ops = []

    def propose(self, task, snap, budget, cancel):
        from exnihilo.cosmos import size as nodes
        from rei import compose1, scheduler
        self.ran = True; LAST.update(ran=True, start_s=round(scheduler.now() - self.t0, 6))
        offer, spent, record = chosen(picked(self.task, (LAST_PICKER if probing() else 1.0) * budget.seconds)); LAST.update(record)
        _charge_active(spent)
        keep = OVERRUN * sum(size(v) for c in task['cases'] for v in (c['input'], c['output']))
        seconds = min(compose1.SHARE * snap['S0'], budget.left() - keep)
        if not offer or seconds <= 0: return
        kept = False
        try:
            self.ops = install(n for n, _, _ in offer)
            p = textbook_kinds.DIRECT[0]
            if p is None or not self.fits(p, task['cases']): p = compose1.stage(snap['rei'], {'cases': task['cases']}, seconds, snap['offer'])
            if p is not None:
                fits = self.fits(p, task['cases']); LAST['refused'] = not fits    # COMPOSE-1 checked it already: always False
                kept = fits and not over()
        finally:
            if not kept: self.remove()
        if kept: yield scheduler.Candidate(p, self.name, complexity=nodes(p), work=budget.spent())

    def fits(self, p, cases):
        from rei import compose1
        from rei.solver import ab_ctx
        with ab_ctx(): return compose1.fits(p, cases)        # inside ab_ctx: COMPOSE-1 also uses the A3 operators (d_tail, e_mapi, ...)

    def pay(self, seconds): return seconds

    def finish(self, r):
        used = operators(r.get('program')) if isinstance(r, dict) else ()
        if not used: return r
        ok = r['ok']

        def ok_installed(cases):
            from exnihilo import cosmos
            ops = install(used)
            try: return ok(cases)
            finally: [cosmos.OPS.pop(n, None) for n in ops]
        return dict(r, ok=ok_installed)


def over():
    """True if the specialist's own allowance is used up: the scheduler would refuse the program"""
    from rei import work
    m = work.active()
    return m is not None and m.limit is not None and m.units() > m.limit


def activation(rei, task, place, seconds):
    global LAST
    LAST = None
    return First(rei, task, seconds) if place == 'first' else Last(rei, task) if place == 'last' else Off()


if __name__ == '__main__':
    for row in shelf(): print(' '.join(f'{k} {v}' for k, v in row.items()))
