"""TYPES-1 step 3: decimals (experiments/TYPES-1/DECIMALS-RULE.md). Reached only from the front door (rei/types1.py), for a task whose visible
cases hold a decimal, with REI_TYPES=1 and REI_TYPES_DECIMALS=1.

`same(result, expected, type)` is the only comparison that accepts a program: the visible check, the hidden check and a runner's score all
use it. Decimal positions: |result - expected| <= ABS + REL * |expected|, both finite and up to 1e12, whole or decimal alike. Every other
position: the exact text, as for integer tasks.

`key(value)` is the text used to LOOK UP a value during search: decimals to 9 places, or to 10 significant digits from 1 up; 4.0 like 4. It
replaces `dump` in the search modules of KEYED, inside `active(...)` only. cosmos.dump itself is never touched: operators such as unique, sort
and histogram call it, so programs compute exactly as Python does, and the pools a process keeps are built with exact text."""
from __future__ import annotations

import contextlib
import importlib
import os

from rei import seqtypes as ST

ABS, REL, BOUND = 1e-6, 1e-7, 1e12
NATIVE = [True]              # False: a decimal task runs on the Python reference path throughout (tests compare the two)
# modules that look values up by text; not concept_graph (its graph is kept for the whole process) and not search (its pools are)
KEYED = ('exnihilo.backward', 'exnihilo.reasoning', 'exnihilo.decompose', 'exnihilo.decompose2', 'rei.compose1', 'rei.const1', 'rei.neuro_c2',
         'rei.transfer0', 'rei.abstract1', 'rei.deduce', 'rei.multihyp')


def number(v): return type(v) in (int, float) and abs(v) <= BOUND          # false for true/false, infinity and not-a-number


def close(a, b): return number(a) and number(b) and abs(a - b) <= ABS + REL * abs(b)


def has_dec(t):
    if isinstance(t, ST.Seq): return has_dec(t.elem)
    return any(map(has_dec, t.items)) if isinstance(t, ST.Tup) else t == ST.Dec


def has_float(v): return any(map(has_float, v)) if isinstance(v, (list, tuple)) else type(v) is float


def same(a, b, t):
    """is the kernel value a right where b (encoded) is expected, at type t?"""
    if t == ST.Dec: return close(a, b)
    if not has_dec(t):
        from exnihilo.cosmos import dump_python
        try: return dump_python(a) == dump_python(b)
        except (ValueError, TypeError, RecursionError): return False
    if not isinstance(a, list) or not isinstance(b, list) or len(a) != len(b): return False
    ts = t.items if isinstance(t, ST.Tup) else [t.elem] * len(b)
    return len(ts) == len(b) and all(map(same, a, b, ts))


def native_type(t):
    """the output type for Rust (native/rei_native/src/run.rs read_type)"""
    if t == ST.Dec: return 'D'
    if not has_dec(t): return 'E'
    return ['S', native_type(t.elem)] if isinstance(t, ST.Seq) else ['T', *map(native_type, t.items)]


def _rust():
    """rei_native while it runs programs and knows decimals, else None"""
    from rei import native_run
    return native_run.RN if NATIVE[0] and hasattr(native_run.RN, 'key_text') else None


def rounded(v):
    """v with its decimals as the key shows them"""
    if type(v) is float:
        r = float('%.9e' % v if abs(v) >= 1 else '%.9f' % v)
        return int(r) if r == r and abs(r) < 1e15 and r == int(r) else r
    if type(v) in (list, tuple): return [rounded(e) for e in v]
    if type(v) is dict: return {k: rounded(e) for k, e in v.items()}
    return v


def key(v):
    from exnihilo.cosmos import dump
    rn = _rust(); s = None if rn is None else rn.key_text(v)
    return dump(rounded(v)) if s is None else s


def _plain(v):
    """exnihilo.backward._plain, also for decimals: a copy of the values instead of reading them back from the rounded key"""
    num = lambda x: type(x) in (int, float)  # noqa: E731
    return all(map(num, v)) or all(type(x) is list and all(map(num, x)) for x in v)


@contextlib.contextmanager
def _native_search():
    """Rust runs programs, enumerates and fits; what looks up a goal by exact text runs in Python: REI-best's native searches, the fit scan of
    the enumerator's trials (native_run does it with the tolerance), and backward search with its table"""
    import sys
    from rei import native_enum, solver
    saved = []

    def put(obj, attr, val):
        if obj is not None and hasattr(obj, attr): saved.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, val)
    put(solver, 'REIBEST_NATIVE', False); put(solver, 'NATIVE_FITSCAN', False); put(native_enum.NativeEnumerator, 'backward_table', lambda self, r: None)
    for k in ('LAZY_LEVELS', 'COMPACT', 'NATIVE_REACH', 'NATIVE_KGSEARCH'): put(sys.modules.get('rei.native_factorial'), k, False)
    nb, bw = sys.modules.get('rei.native_backward'), sys.modules.get('exnihilo.backward')
    on = bool(nb and bw and getattr(nb, 'B_scan', None) is not None and bw.Backward._scan is nb.B_scan)
    if on: nb.disable()
    try: yield
    finally:
        if on: nb.enable()
        for obj, attr, val in reversed(saved): setattr(obj, attr, val)


@contextlib.contextmanager
def active(to):
    """one solve, or one check, of a decimal task with output type `to`"""
    from rei import lang_str, native_run, portfolio, work
    saved = []

    def put(obj, attr, val): saved.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, val)
    def check(a, b): return same(a, b, to)
    rn = _rust(); check.ty = None if rn is None else native_type(to)
    from exnihilo import backward, reasoning
    real_context = reasoning._context

    def fits(peer, g, program, cases):
        if program is None: return False
        with real_context(peer, g):
            try: return all(check(reasoning.execute(program, c['input'], {}), c['output']) for c in cases)
            except reasoning.ERR: return False
    try:
        for name in KEYED: put(importlib.import_module(name), 'dump', key)
        put(backward, '_plain', _plain); put(reasoning, 'fits', fits); put(native_run, 'SAME', [check])
        put(work, 'MEMO_CONCEPTS', False)                                  # results kept for the process, found with other keys
        if not hasattr(os, 'fork') and portfolio.PORTFOLIO != '0': put(portfolio, 'PORTFOLIO', 'seq')   # a spawned worker would not have this context
        with _native_search() if rn is not None and lang_str.native_layer() else lang_str.python_backend(force=True): yield
    finally:
        for obj, attr, val in reversed(saved): setattr(obj, attr, val)
