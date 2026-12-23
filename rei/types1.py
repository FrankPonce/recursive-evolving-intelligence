"""TYPES-1: the front door for more kinds of data (experiments/TYPES-1/DESIGN.md). On by default (build phase); off: REI_TYPES=0, or types1.SWITCH[0] = False.
REI_LEGACY_DEFAULTS=1 always wins. Decimals alone off: REI_TYPES_DECIMALS=0, or DECIMALS[0] = False.

Rei.solve and Rei.learn call `enter(task)` first. A task made only of integers and flat integer lists, with nothing declared, returns None: the
SAME task object goes on, nothing is installed, no work is charged. So integer-list tasks cannot change. Anything else that is new here (text,
tuples, lists of true/false, positions with both numbers and true/false, or several arguments declared with task['arity']) is encoded at types
chosen from the VISIBLE cases (rei/seqtypes.py), solved by the ordinary solver inside LANG-STR's per-task layer, and checked in the caller's kinds.

  raw value                          type          inside REI
  true/false argument or result      Bool          the kernel's true/false
  position with numbers AND t/f      Int           numbers, true = 1 (Python's own equality)
  list of true/false                 Seq[Flag]     list of 1/0; the operator d_b2n (true/false -> 1/0) exists if the OUTPUT has flags
  text                               Str           list of character codes (LANG-STR)
  tuple, or list of one kind         Seq[T]        list
  tuple of different kinds           Tup / Pack    list with fixed positions; selectors d_a<i><k> when it is the whole input
  several arguments (arity n >= 2)   Pack[..]      list of the arguments, with selectors
  position with a decimal            Dec           numbers; results compared with a tolerance (rei/decimals.py), returned as decimals

Not taken (enter returns None, the solve is today's): decimals without their switch, dictionaries, sets, None, lists of mixed kinds, and nested integer lists or
unmarked argument lists such as [[1, 2], 3] unless `arity` or `types` declares them; outputs whose sequences are now tuples, now lists.
Declared types: task['types'] = {'scheme': 'seqtypes-v0', 'in', 'out', 'raw': True} says that the values are RAW and gives their types.
Without 'raw' the values are already encoded, as before TYPES-1, and the task is left alone.
Rule for unseen values: `ok(cases)` encodes them at the same types. A value that does not fit makes ok False. The container of an output
sequence (tuple or list) must be the one of the visible cases, at every level; the container of an input is free.
"""
from __future__ import annotations

import contextlib
import os

from rei import decimals as DEC, seqtypes as ST

SWITCH = [os.environ.get('REI_TYPES', '') != '0']
DECIMALS = [os.environ.get('REI_TYPES_DECIMALS', '') != '0']
STATS = {'entered': 0, 'refused': 0}


class NotTaken(ValueError):
    """The front door does not take this task: it is solved as without TYPES-1."""


def enabled():
    from rei import defaults
    return SWITCH[0] and not defaults.LEGACY


# ---- kinds from the visible values -------------------------------------------------------------------------------------
def _new_kind(v):
    """a kind that only the front door handles, anywhere in v"""
    if type(v) in (str, tuple) or DECIMALS[0] and type(v) is float: return True
    return isinstance(v, list) and any(type(e) is bool or _new_kind(e) for e in v)


def _seq(v): return isinstance(v, (list, tuple))


def shape(vals, inner=False, pack=False):
    """the type of one position from all its visible values; `inner`: an element of a sequence, where true/false becomes Flag"""
    ks = {type(v) for v in vals}
    if ks == {bool}: return ST.Flag if inner else ST.Bool
    if ks <= {bool, int}: return ST.Int
    if DECIMALS[0] and float in ks and ks <= {int, float}:
        if not all(map(DEC.number, vals)): raise NotTaken('infinite, not a number, or beyond 1e12')
        return ST.Dec
    if ks == {str}: return ST.Str
    if not ks or not ks <= {list, tuple}: raise NotTaken('kind')
    items = [e for v in vals for e in v]
    if not items: return ST.Seq(ST.Int)
    try: return ST.Seq(shape(items, inner=True))
    except NotTaken:
        n = {len(v) for v in vals}
        if len(n) != 1: raise
        return ST.Tup(tuple(shape([v[i] for v in vals]) for i in range(n.pop())), pack=pack)


def choose_types(task):
    """(input type, output type) of a raw task, or NotTaken / None when there is nothing for the front door to do"""
    cases = task['cases']; rec = task.get('types'); n = task.get('arity')
    if task.get('packing') or not cases: return None
    if rec:
        return ST.task_types(task) if rec.get('raw') else None
    ins = [c['input'] for c in cases]; outs = [c['output'] for c in cases]
    if n is not None and (type(n) is not int or n < 1): raise ValueError('arity')
    if n is not None and n > 1:
        if not all(_seq(x) and len(x) == n for x in ins): raise ValueError('arity: every input must hold that many arguments')
        return ST.Tup(tuple(shape([x[i] for x in ins]) for i in range(n)), pack=True), shape(outs)
    if not any(map(_new_kind, ins + outs)) and not any(type(x) is bool for x in ins) and {type(y) for y in outs} != {bool, int}: return None
    return shape(ins, pack=True), shape(outs)


# ---- values ----------------------------------------------------------------------------------------------------------------
def _fit(v, t):
    """v with true/false and 1/0 exchanged where Python calls them equal and t asks for the other one"""
    if t == ST.Int and type(v) is bool: return int(v)
    if t in (ST.Bool, ST.Flag) and type(v) is int and v in (0, 1): return bool(v)
    if isinstance(t, ST.Seq) and _seq(v): return [_fit(e, t.elem) for e in v]
    if isinstance(t, ST.Tup) and _seq(v) and len(v) == len(t.items): return [_fit(e, i) for e, i in zip(v, t.items)]
    return v


def encode(v, t): return ST.encode(_fit(v, t), t)


def container(vals, t):
    """which sequences of an output position are tuples: nested (is_tuple, inner), None for a scalar or where no value was seen.
    NotTaken if the visible outputs disagree."""
    if not isinstance(t, (ST.Seq, ST.Tup)) or t == ST.Str or not vals: return None
    k = {type(v) is tuple for v in vals}
    if len(k) != 1: raise NotTaken('outputs are both tuples and lists')
    if isinstance(t, ST.Tup): return k.pop(), [container([v[i] for v in vals], e) for i, e in enumerate(t.items)]
    return k.pop(), container([e for v in vals for e in v], t.elem)


def _contained(v, t, c):
    if c is None or not _seq(v): return True
    if (type(v) is tuple) != c[0]: return False
    if isinstance(t, ST.Tup): return len(v) == len(t.items) and all(map(_contained, v, t.items, c[1]))
    return all(_contained(e, t.elem, c[1]) for e in v)


def _wrap(v, t, c):
    if c is None or not isinstance(v, list): return v
    if isinstance(t, ST.Tup): v = [_wrap(e, i, k) for e, i, k in zip(v, t.items, c[1])]
    else: v = [_wrap(e, t.elem, c[1]) for e in v]
    return tuple(v) if c[0] else v


class Door:
    """one task's chosen types and output containers"""

    def __init__(self, task, ti, to):
        self.ti, self.to = ti, to
        self.out = container([c['output'] for c in task['cases']], to)
        self.types = {'scheme': ST.SCHEME, 'in': ST.fmt_type(ti), 'out': ST.fmt_type(to), 'front': True}
        self.dec = DECIMALS[0] and any(DEC.has_float(v) for c in task['cases'] for v in (c['input'], c['output']))
        if self.dec: self.types['decimals'] = True
        self.task = {**{k: v for k, v in task.items() if k not in ('arity', 'hidden')}, 'cases': self.cases(task['cases']), 'types': self.types}
        ys = [c['output'] for c in self.task['cases']]
        if DEC.has_dec(to) and any(a != b and DEC.same(a, b, to) for i, a in enumerate(ys) for b in ys[:i]): raise NotTaken('results too close to tell apart')

    def cases(self, cases):
        """the cases inside REI; ValueError if a value does not fit"""
        out = []
        for c in cases:
            if not _contained(c['output'], self.to, self.out): raise ValueError('container of an output')
            out.append({'input': encode(c['input'], self.ti), 'output': encode(c['output'], self.to)})
        return out

    def value(self, v):
        """a kernel result in the caller's kinds"""
        return _wrap(ST.decode(v, self.to), self.to, self.out)


def enter(task):
    """A Door for a task with new kinds; None: leave the task exactly as it is"""
    if not isinstance(task, dict) or not enabled(): return None
    try:
        t = choose_types(task)
        if t is None: return None
        d = Door(task, *t)
    except (NotTaken, ST.TypeErr):              # (a visible value that does not encode still raises)
        STATS['refused'] += 1; return None
    STATS['entered'] += 1
    return d


# ---- a first step for several arguments and lists of true/false (rei/deduce.py ARGS; exists only during a front-door task) -------
X = ['input']
_V, _A = ['d_head', X], ['d_last', X]                          # on a row [element, argument]


def _forms(flags, dec=False):
    """(row bodies for a map, row bodies for a filter)"""
    from rei import deduce as D
    preds = list(D.RELATIVE_PREDS) + [['equal', ['d_mod', _V, _A], ['d_k0', X]]]
    if flags: return [['d_b2n', p] for p in preds], preds
    return ([['d_quot', _V, _A], ['d_quot', _A, _V]] if dec else []) + list(D.RELATIVE_BODIES) + [['d_product', X], ['d_max', X], ['d_min', X]], preds


def _numbers(vs): return all(isinstance(v, list) and all(type(x) in (int, float) for x in v) for v in vs)


def _map_fits(body, m, a, target):
    from rei import deduce as D
    try: return all(DEC.close(D.execute(body, [v, k], {}), y) for x, k, o in zip(m, a, target) for v, y in zip(x, o))
    except D.ERR: return False


def _row_program(kind, body, L, A, rev):
    """as deduce.relative_program, with an argument in the place of the list's aggregate"""
    from rei import deduce as D
    row = ['d_tail', ['flatten', X]]
    core = ['zip', ['reverse', L] if rev else L, ['d_scan', ['d_cons', A, ['h_map', ['d_k0', X], L]]]]
    if kind == 'filter': core = ['e_mapi', D.substitute(_V, row), ['e_filteri', D.substitute(body, row), core]]
    else: core = ['e_mapi', D.substitute(body, row), core]
    return D.short_constants(core)


CONSTANTS = tuple(range(1, 11)) + (12, 24, 60, 100, 1000)


def _arithmetic(args, outs, late):
    """A decimal result from one or two operations (+, -, x, /) on the task's quantities: number arguments, a list's sum, length, largest,
    smallest, first and last, and small constants. Pairs are tabulated by their looked-up values (decimals.key); a second operation is undone
    on the expected results, so the table is searched, not extended. Every evaluation runs, and is charged, as a program."""
    from rei import deduce as D
    n = len(outs); vec = lambda f, vs: D.run(f, vs)  # noqa: E731
    terms = []; seen = set()
    for q, v, k in args:
        qs = [q] if k == 'number' else [[f, q] for f in ('sum', 'length', 'd_max', 'd_min', 'd_head', 'd_last')] if k == 'list' and _numbers(v) else []
        for t in qs:
            w = v if t is q else vec([t[0], X], v)
            if w is None or not all(map(DEC.number, w)) or DEC.key(w) in seen: continue
            seen.add(DEC.key(w)); terms.append((t, w))
    consts = [(D.K(c), [c] * n) for c in CONSTANTS]
    goal = DEC.key(outs); table = {}
    for t, w in terms:
        if DEC.key(w) == goal: return t
    for i, (p, a) in enumerate(terms):
        for q, b in terms[i:] + consts:
            if late(): return None
            pair = list(map(list, zip(a, b)))
            for op, x, y in (('add', 0, 1), ('d_mul', 0, 1), ('subtract', 0, 1), ('subtract', 1, 0), ('d_quot', 0, 1), ('d_quot', 1, 0)):
                w = vec([op, *(((_V, _A)[j]) for j in (x, y))], pair)
                if w is None: continue
                e = [op, *((p, q)[j] for j in (x, y))]; k = DEC.key(w)
                if k == goal: return e
                table.setdefault(k, e)
    # y = e + t, t - e, e - t, e * t, e / t, t / e, solved for e
    undo = (('add', 'subtract', 0), ('subtract', 'add', 0), ('subtract', 'subtract', 1), ('d_mul', 'd_quot', 0), ('d_quot', 'd_mul', 0), ('d_quot', 'd_quot', 1))
    for t, v in terms + consts:
        if late(): return None
        pair = list(map(list, zip(outs, v)))
        for op, inverse, first in undo:
            w = vec([inverse, *((_A, _V) if first else (_V, _A))], pair)
            e = None if w is None else table.get(DEC.key(w))
            if e is not None: return [op, t, e] if first else [op, e, t]
    return None


def first_step(task, ti, to, deadline):
    """A program that fits the visible cases, or None. Three forms, each directly derived from the examples:
      a list argument mapped or filtered with a number argument (x + k, x > k, ...); a list of true/false from a list by one test;
      one of two values chosen by a true/false argument or by comparing two number arguments."""
    from rei import deduce as D
    xs = [c['input'] for c in task['cases']]; outs = [c['output'] for c in task['cases']]
    late = lambda: D.time.perf_counter() > deadline  # noqa: E731
    pack = isinstance(ti, ST.Tup) and ti.pack; flags = to == ST.Seq(ST.Flag)
    args = [([f'd_a{i}{dict(number="n", list="l", bool="b")[ST.kernel_kind(t)]}', X], [x[i] for x in xs], ST.kernel_kind(t)) for i, t in enumerate(ti.items)] if pack \
        else [(X, xs, ST.kernel_kind(ti))]
    dec = DEC.has_dec(ti) or DEC.has_dec(to); numeric = _numbers if dec else D._ints
    lists = [(q, v) for q, v, k in args if k == 'list' and numeric(v)]; nums = [(q, v) for q, v, k in args if k == 'number']
    if numeric(outs) and to != ST.Str:
        targets = [(outs, False)] + ([([o[::-1] for o in outs], True)] if any(o != o[::-1] for o in outs) else [])
        maps, filters = _forms(flags, dec)
        for L, m in lists:
            for target, rev in targets:
                if all(len(a) == len(b) for a, b in zip(m, target)): kind, tests = 'map', maps
                elif not flags and all(D.subseq_labels(a, b) is not None for a, b in zip(m, target)): kind, tests = 'filter', filters
                else: continue
                for A, a in nums:
                    for body in tests:
                        if late(): return None
                        if _map_fits(body, m, a, target) if dec and kind == 'map' and not flags else D._relative_fits(kind, body, m, a, target):
                            p = _row_program(kind, body, L, A, rev)
                            if D.fits(p, task['cases']): return p
                if flags and kind == 'map':
                    rows = [(v, y == 1) for a, b in zip(m, target) for v, y in zip(a, b)]
                    for t in D.preds([v for v, y in rows if y], [v for v, y in rows if not y]):
                        if late(): return None
                        for test in (t, ['equal', t, ['d_even', ['d_k1', X]]]):
                            try: good = all((D.execute(test, v, {}) is True) == y for v, y in rows)
                            except D.ERR: continue
                            if good:
                                p = ['h_map', ['d_b2n', test], ['reverse', L] if rev else L]
                                if D.fits(p, task['cases']): return p
    if to == ST.Dec:
        p = _arithmetic(args, outs, late)
        if p is not None and D.fits(p, task['cases']): return p
    if pack and to != ST.Bool:
        k = ST.kernel_kind(to); op = {'number': 'd_ifn', 'list': 'd_ifl'}.get(k)
        terms = [(q, v) for q, v, kk in args if kk == k]
        if k == 'list':
            terms += [([n, q], w) for q, v in lists for n in ('reverse', 'd_nsort') for w in [D.run([n, X], v)] if w is not None]
        conds = [(q, v) for q, v, kk in args if kk == 'bool'] + [(['d_gt', p, q], [a > b for a, b in zip(v, w)]) for p, v in nums for q, w in nums if p != q]
        for C, c in conds if op else ():
            if len(set(c)) < 2: continue
            if late(): return None
            yes, no = ([q for q, v in terms if all(a == o for a, o, b in zip(v, outs, c) if b is w)] for w in (True, False))
            for a in yes[:1]:
                for b in no[:1]:
                    p = [op, C, a, b]
                    if D.fits(p, task['cases']): return p
    return None


# ---- Rei.solve and Rei.learn -------------------------------------------------------------------------------------------------
def solve(rei, d, seconds):
    from rei import solver
    old = solver.LANG_STR; solver.LANG_STR = True; rei._types_inside = True      # the per-task layer, also outside the single-shot profile
    try:
        with DEC.active(d.to) if d.dec else contextlib.nullcontext(): r = rei.solve(d.task, seconds)
    finally: solver.LANG_STR = old; rei._types_inside = False
    inner = r['ok']

    def ok(cases):
        try: enc = d.cases(cases)
        except (ValueError, TypeError, KeyError): return False
        return inner(enc) if not d.dec else decimal_ok(enc)

    def decimal_ok(enc):                                       # the program's own values against decimals.same, whatever stage found it
        try: return bool(enc) and all(DEC.same(run(rei, r, c['input']), c['output'], d.to) for c in enc)
        except Exception: return False  # noqa: BLE001  (undefined on an input)
    r = dict(r, ok=ok, types=d.types, door=d)
    if d.dec and r.get('program') is not None:
        if not decimal_ok(d.task['cases']): STATS['rechecked_away'] = STATS.get('rechecked_away', 0) + 1; return dict(r, program=None, via=None)
        r['exact'] = all(run(rei, r, c['input']) == c['output'] for c in d.task['cases'])       # recorded: was the tolerance needed?
    return r


def run(rei, r, x):
    """the result's program on an encoded input, as compiled Python (rei/to_python.py), which needs none of the contexts the solve ran in"""
    if '_run' not in r:
        from rei import to_python
        r['_run'] = to_python.load(to_python.compile_result(rei, r))
    return r['_run'](x)


def learn(rei, d, program, **kw):
    """the encoded task is remembered, never the raw one; a program that needs per-task operators is not library material"""
    from rei import lang_str
    if program is None or lang_str.uses_layer(program):
        STATS['not_learned'] = STATS.get('not_learned', 0) + (program is not None); return None
    rei._types_inside = True
    try: return rei.learn(d.task, program, **kw)
    finally: rei._types_inside = False


def answer(rei, r, x):
    """The result of a solved task's program on the raw input x, in the caller's kinds (an exception if undefined)."""
    d = r['door']
    return d.value(run(rei, r, encode(x, d.ti)))


def right(rei, r, case):
    """a runner's score for one raw case: the program's answer against the expected one, by the check that `ok` uses"""
    d = r['door']; c, = d.cases([case]); v = run(rei, r, c['input'])
    return DEC.same(v, c['output'], d.to)
