"""TEXTBOOK-1 (experiments/TEXTBOOK-1/PLAN.md): 100 ordinary list functions, written by an author who saw no task material,
offered to REI as opaque operators. Taught knowledge, development evidence. OFF unless REI_TEXTBOOK is set.

REI_TEXTBOOK, read by experiments/EXT-3/bench_mode.py for every task:
  ALL50     the first 50 functions, no picker
  PICK6     at most REI_TEXTBOOK_N (6) of the first 50, chosen per task from the visible cases (pick)
  PLACEBO   the same picker over the second 50
  CEILING   the functions REI_TEXTBOOK_FILE lists for the task ({task id: [names]}, made by the custodian); no names in the rows

Installed as ORACLE-2's concepts were (oracle2.injected): an operator plus a library entry that calls it. Function(list) ->
operator (list); function(list, k) -> operator (list, number). Where a k was chosen, function-with-that-k is an operator
(list) of its own. Library entries are list -> list, so functions that return a number are operators only.

Charge, on top of the evaluator's own (one visit + elements / 64): one visit per 8 steps, rounded up. steps() is the values
read, or the function's own loop count where that is larger; the values returned are added. A call above MAX_STEPS is refused.
The picker runs before the solve; its units are charged at the start of the solve and its time comes off the allowance.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import json
import os
from math import isqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHA256 = 'd3d19578f4eb4ea808f5fa75f405c58c84b254a81c4e9d59670735cd92dbf3ee'
VERSION = 'textbook-v1'
ARMS = ('ALL50', 'PICK6', 'PLACEBO', 'CEILING')
STEPS_PER_VISIT = 8
MAX_STEPS = 100_000
MAX_NUMBER = 10 ** 12
KS = range(10)
MAX_CASES = 8
QUADRATIC = {'count_pairs_summing_to', 'count_inversions', 'sort_by_frequency', 'group_equal', 'next_greater', 'earlier_occurrences',
             'suffix_sums', 'new_records', 'values_occurring_once', 'most_common', 'remove_smallest', 'dense_ranks', 'alternate_low_high',
             'shared_by_halves', 'longest_increasing_block', 'running_products', 'product', 'number_from_digits'}
ROOTS = {'divisor_counts', 'keep_primes'}
_BOOK, _SPECS = [], {}                                     # once per process: caches elsewhere know operators by name and function


def book():
    if not _BOOK:
        f = HERE / 'textbook.py'
        if hashlib.sha256(f.read_bytes()).hexdigest() != SHA256:
            raise ValueError('textbook.py is not the frozen file')
        s = importlib.util.spec_from_file_location('rei_textbook1', f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
        _BOOK.extend(m.FUNCTIONS)
    return _BOOK


def steps(name, xs, k):
    n = len(xs)
    if name in QUADRATIC: return n * n + 1
    if name in ROOTS: return n + sum(isqrt(abs(x)) for x in xs)
    if name == 'window_sums': return n * max(1, min(k, n)) + 1
    if name == 'repeat_each': return n * (1 + max(0, k)) + 1
    if name == 'extend_by_last_two': return n + max(0, k) ** 2 + 1
    return n + 1


def visits(count): return -(-count // STEPS_PER_VISIT)


def apply(e, xs, k, charge):
    """The function's value. ValueError if it is undefined, too large or too long; charge(visits) is called before the work."""
    if type(xs) is not list or any(type(x) is not int for x in xs) or (e['param'] and type(k) is not int):
        charge(1); raise ValueError('textbook: integers only')
    s = steps(e['name'], xs, k)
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
    n = 'd_tb_' + e['name'] + ('' if k is None else f'_k{k}')
    if n not in _SPECS:
        out = 'list' if e['returns'] == 'list' else 'number'
        if e['param'] and k is None: _SPECS[n] = (('list', 'number'), out, lambda x, j, e=e: apply(e, x, j, _charge_active))
        else: _SPECS[n] = (('list',), out, lambda x, e=e, k=k: apply(e, x, k, _charge_active))
    return n, _SPECS[n]


# ---- the picker ------------------------------------------------------------------------------------------------------
BEFORE = (('reverse', lambda x: x[::-1]), ('d_nsort', sorted), ('d_tail', lambda x: x[1:]), ('d_init', lambda x: x[:-1]))
AFTER = BEFORE + (('sum', sum), ('d_max', max), ('d_min', min), ('length', len), ('d_head', lambda x: x[0]), ('d_last', lambda x: x[-1]))
EXACT_AFTER_STEP = 2.5                                      # a function plus one step gives the target; one_step's own scale: equal 3, one map 1


def size(v): return len(v) + 1 if isinstance(v, list) else 1


def _after(outs, ys):
    for _, f in AFTER:
        try:
            if all(f(o) == y for o, y in zip(outs, ys)): return True
        except (ValueError, IndexError): pass
    return False


def pick(cases, entries, n):
    """([(textbook position, k or None)] best first, at most n; visits). Deterministic: ties go to the earlier function, then the smaller k."""
    from exnihilo import macfac, semantic_memory as SM
    from rei.solver import Rei
    spent = [0]

    def charge(v): spent[0] += v
    xs = [c['input'] for c in cases[:MAX_CASES]]; ys = [c['output'] for c in cases[:MAX_CASES]]
    ints = lambda v: isinstance(v, list) and all(type(a) is int for a in v)  # noqa: E731
    charge(visits(sum(map(size, xs)) + sum(map(size, ys))))
    if not xs or not all(map(ints, xs)) or not (all(map(ints, ys)) or all(type(y) is int for y in ys)):
        return [], spent[0]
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
    ranked, same = [], set()
    for i, e in entries:
        best = None
        for k in (KS if e['param'] else (None,)):
            key = []
            for name, zs in inputs:
                try: outs = [apply(e, z, k, charge) for z in zs]
                except ValueError: key.append(None); continue
                key.append(repr(outs))
                if outs == zs or all(o == outs[0] for o in outs) and len(outs) > 1: continue      # does nothing, or ignores the input
                s = score(outs) - (0.25 if name else 0.0)
                if best is None or s > best[0]: best = (s, k, key)
        if best is not None and tuple(best[2]) not in same:                                      # behaves like a function already ranked
            same.add(tuple(best[2])); ranked.append((-best[0], i, best[1]))
    return [(i, k) for _, i, k in sorted(ranked, key=lambda r: r[:2])[:n]], spent[0]


# ---- per task --------------------------------------------------------------------------------------------------------
def marked(path, task_id):
    names = json.loads(Path(path).read_text(encoding='utf-8')).get(task_id, [])
    where = {e['name']: i for i, e in enumerate(book())}
    if any(n not in where for n in names): raise ValueError('REI_TEXTBOOK_FILE names a function that is not in the textbook')
    return sorted({where[n] for n in names})


def chosen(arm, task, n):
    """([(position, k or None)], visits of the picker)"""
    b = book()
    if arm == 'ALL50': return [(i, None) for i in range(50)], 0
    if arm == 'CEILING':                                    # every marked function; the picker only finds a k for those that take one
        ids = marked(os.environ['REI_TEXTBOOK_FILE'], task['id'])
        ks, v = pick(task['cases'], [(i, b[i]) for i in ids if b[i]['param']], len(ids)); ks = dict(ks)
        return [(i, ks.get(i)) for i in ids], v
    half = range(50) if arm == 'PICK6' else range(50, 100)
    return pick(task['cases'], [(i, b[i]) for i in half], n)


@contextlib.contextmanager
def ctx(rei, task):
    """Installed for the solve and the hidden check after it, then removed. Yields the row's record."""
    arm = os.environ['REI_TEXTBOOK']; n = int(os.environ.get('REI_TEXTBOOK_N') or 6)
    if arm not in ARMS: raise ValueError(f'REI_TEXTBOOK={arm!r}: one of {ARMS}')
    from exnihilo import cosmos
    from exnihilo.cosmos import dump
    from rei import work
    offer, spent = chosen(arm, task, n)
    info = {'version': VERSION, 'arm': arm, 'offered': len(offer), 'picker_visits': spent}
    if arm in ('PICK6', 'PLACEBO'): info['names'] = [book()[i]['name'] + ('' if k is None else f' k={k}') for i, k in offer]
    names, bodies = [], []
    for i, k in sorted(offer, key=lambda o: o[0]):          # textbook order, not rank: pools are cached by the set of names
        e = book()[i]
        for name, op in [spec(e)] + ([spec(e, k)] if k is not None else []):
            if name in cosmos.OPS: raise ValueError(f'operator {name} is already installed')
            cosmos.OPS[name] = op; names.append(name)
            if len(op[0]) == 1 and op[1] == 'list': bodies.append([name, ['input']])
    keys = {dump(q) for q in bodies}
    rei.library = list(rei.library) + bodies
    due = [spent]

    def _solve_in_mode(t, seconds):                         # the picker's work is this solve's work
        v, due[0] = due[0], 0
        if v:
            _charge_active(v); seconds -= v * work.RATES['visits_logical']
        return type(rei)._solve_in_mode(rei, t, seconds)    # looked up now: rei.relevant replaces it during a solve
    rei._solve_in_mode = _solve_in_mode
    try:
        yield info
    finally:
        del rei._solve_in_mode
        for name in names: cosmos.OPS.pop(name, None)
        rei.library = [q for q in rei.library if dump(q) not in keys]
