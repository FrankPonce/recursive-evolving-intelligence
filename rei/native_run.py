"""NATIVE-CORE 2c: running programs with one call into Rust (native/rei_native/src/run.rs).

    run_all(execute, p, xs)     [execute(p, x, {}) for x in xs]
    fits(execute, p, cases)     all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
    first_fit(execute, programs, cases, seconds)
                                the first program for which fits() is true, an error of ERR counting as no

`execute` is the caller's own binding, as its module holds it. Same values, the same exceptions, charges and place where an
allowance ends. The program is read once per call; nothing is remembered between calls, since a program is a list and can change.
Rust runs only if `execute` is
  - work mode's own, with the plain meter in Rust (rei/native_meter.py) and nothing logging its charges, or
  - the kernel's own, which charges nothing, while the native backend is on;
and rei.native_exec has a kernel for the operator tables. Otherwise, and for any input the kernel gives back, Python runs it.
Work mode's `execute` itself also charges and runs in one call.
REI_RUN, read at import: 'native' (default), 'python', or 'check': under a work meter Rust runs first and is undone, then Python
runs and counts; a difference is one line in the file REI_RUN_LOG, and each process writes its counts there at its end."""
from __future__ import annotations

import atexit
import os
import sys
import time

from rei import engine  # noqa: F401
from rei import work
from exnihilo import cosmos, strict

MODE = os.environ.get('REI_RUN', '') or ('python' if os.environ.get('REI_LEGACY_DEFAULTS', '') == '1' else 'native')      # the switch wins over the legacy one
if MODE not in ('native', 'python', 'check'):
    raise ValueError(f'REI_RUN={MODE!r}: native, python or check')
LOG = os.environ.get('REI_RUN_LOG', '')
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
COUNTS = {'execute': 0, 'run_all': 0, 'fits': 0, 'first_fit': 0, 'different': 0}      # 'check' only
RN = None                                              # rei_native while installed
SAME = [None]                                          # TYPES-1 decimals (rei/decimals.py), only inside such a task: same(value, expected) in place of equal text;
                                                       # its attribute `ty` is the output type for Rust, or None: Python compares


def _log(text):
    if LOG:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(text + '\n')


def install(rn):
    global RN
    RN = rn if MODE != 'python' and hasattr(rn, 'run_all') else None
    if RN is None and MODE != 'python' and not getattr(install, 'warned', False):
        install.warned = True; print('WARNING: programs run one call at a time: rei_native has no run_all, build it again', file=sys.stderr, flush=True)


def uninstall():
    global RN
    RN = None


def _python_all(execute, p, xs): return [execute(p, x, {}) for x in xs]


def _equal(v, want): return cosmos.dump(v) == cosmos.dump(want) if SAME[0] is None else SAME[0](v, want)


def _ty(): return {} if SAME[0] is None else {'ty': SAME[0].ty}


def _python_fits(execute, p, cases, start=0):
    if SAME[0] is not None: return all(SAME[0](execute(p, c['input'], {}), c['output']) for c in cases[start:])
    return all(cosmos.dump(execute(p, c['input'], {})) == cosmos.dump(c['output']) for c in cases[start:])


def _python_first(execute, programs, cases, seconds=None):
    t0 = time.perf_counter()
    for i, p in enumerate(programs):
        if seconds is not None and time.perf_counter() - t0 > seconds: return i, 'time'
        try:
            if _python_fits(execute, p, cases): return i, 'fits'
        except ERR:
            pass
    return len(programs), 'none'


class Runner:
    """The three calls and `execute` for one meter (None: no meter) and one Python function `counted` that runs an input the
    kernel gave back, its 'executions' charge already made."""

    def __init__(self, meter, nx, execute, counted):
        self.meter, self.nx, self.python, self.counted = meter, nx, execute, counted
        self.own = None if meter is None else vars(meter); self.cls = type(meter)

    def kernel(self):
        """the kernel, or None when Python must do the whole call"""
        if RN is None or cosmos._meter.get() is not None or (self.meter is not None and ('charge' in self.own or type(self.meter) is not self.cls)):
            return None
        return self.nx.kernel()

    def back(self, p, x):
        if self.meter is not None: self.meter.c['exec_python'] += 1
        return self.counted(p, x, {})

    def execute(self, K, p, x):
        v = RN.run_execute(K, self.meter, p, x)
        return self.back(p, x) if v is NotImplemented else v

    def run_all(self, K, p, xs):
        out = RN.run_all(K, self.meter, p, xs)
        while len(out) < len(xs):
            out.append(self.back(p, xs[len(out)]))
            if len(out) < len(xs): out += RN.run_all(K, self.meter, p, xs, len(out))
        return out

    def _rest(self, p, cases, i, v):
        c = cases[i]
        if v is NotImplemented: v = self.back(p, c['input'])
        return _equal(v, c['output']) and _python_fits(self.python, p, cases, i + 1)

    def fits(self, K, p, cases):
        r = RN.run_fits(K, self.meter, p, cases, **_ty())
        return r if type(r) is bool else self._rest(p, cases, *r)

    def first_fit(self, K, programs, cases, seconds=None):
        t0 = time.perf_counter(); i = 0
        while True:
            left = None if seconds is None else seconds - (time.perf_counter() - t0)
            i, state, rest = RN.run_first_fit(K, self.meter, programs, cases, i, left, **_ty())
            if state != 'python': return i, state
            try:
                if self._rest(programs[i], cases, *rest): return i, 'fits'
            except ERR:
                pass
            i += 1


def _outcome(f, *a):
    try: return 'returned', f(*a), None
    except BaseException as e: return 'raised', (type(e), str(e)), e  # noqa: BLE001  (WorkExhausted is one; raised again below)


def _text(r):
    try: return r[0], cosmos.dump_python(r[1]) if r[0] == 'returned' else r[1]
    except ValueError: return r[0], repr(r[1])


class Checked(Runner):
    """Both ways for every call under a meter; Rust's charges are set back."""

    def _both(self, name, native, python):
        def state(): return dict(self.meter.c), dict(strict.COUNTS), dict(strict.DETAIL)
        keep = state(); got = _outcome(native); mine = state()
        for d, old in zip((self.meter.c, strict.COUNTS, strict.DETAIL), keep): d.clear(); d.update(old)
        want = _outcome(python); COUNTS[name] += 1
        if _text(got) != _text(want) or mine != state():
            COUNTS['different'] += 1; _log(f'DIFFERENT {name} native={_text(got)!r:.400} python={_text(want)!r:.400} counters={mine!r:.900} {state()!r:.900}')
        if want[2] is not None: raise want[2]
        return want[1]

    def execute(self, K, p, x): return self._both('execute', lambda: Runner.execute(self, K, p, x), lambda: self.python_one(p, x))
    def run_all(self, K, p, xs): return self._both('run_all', lambda: Runner.run_all(self, K, p, xs), lambda: [self.python_one(p, x) for x in xs])
    def fits(self, K, p, cases): return self._both('fits', lambda: Runner.fits(self, K, p, cases), lambda: _python_fits(lambda p, x, lib: self.python_one(p, x), p, cases))

    def first_fit(self, K, programs, cases, seconds=None):
        if seconds is not None: return Runner.first_fit(self, K, programs, cases, seconds)        # real time: two runs need not stop at the same program
        return self._both('first_fit', lambda: Runner.first_fit(self, K, programs, cases), lambda: _python_first(lambda p, x, lib: self.python_one(p, x), programs, cases))


def runner(meter, nx, execute, counted, python_one):
    """work mode's Runner for its meter, or None: a meter that is not the plain one in Rust stays in Python"""
    if RN is None or nx is None or type(meter) is not work.NEW_METER[0] or not isinstance(meter, RN.MeterCore): return None
    r = (Checked if MODE == 'check' else Runner)(meter, nx, execute, counted); r.python_one = python_one
    return r


def _find(execute, listed):
    """(Runner, kernel) for this binding, or (None, None): Python"""
    if RN is None or type(listed) is not list: return None, None
    r = getattr(execute, 'runner', None)
    if r is None:
        if not work.NATIVE_EXEC or execute is not work.pristine()['execute']: return None, None
        from rei import native_exec as nx
        if not nx.ready: return None, None
        r = Runner(None, nx, execute, execute)
    K = r.kernel()
    return (None, None) if K is None else (r, K)


def run_all(execute, p, xs):
    r, K = _find(execute, xs)
    return _python_all(execute, p, xs) if r is None else r.run_all(K, p, xs)


def fits(execute, p, cases):
    r, K = _find(execute, cases) if SAME[0] is None or SAME[0].ty is not None else (None, None)
    return _python_fits(execute, p, cases) if r is None else r.fits(K, p, cases)


def first_fit(execute, programs, cases, seconds=None):
    """(index, 'fits'), (number of programs, 'none') or, with `seconds` of real time, (first program not tested, 'time')"""
    r, K = _find(execute, cases) if SAME[0] is None or SAME[0].ty is not None else (None, None)
    return _python_first(execute, programs, cases, seconds) if r is None else r.first_fit(K, programs, cases, seconds)


if MODE == 'check':
    atexit.register(lambda: _log('counts ' + ' '.join(f'{k}={v}' for k, v in COUNTS.items())))
