"""NATIVE-3 port 1: the bidir stage's fit scan in one native call.

    rei.solver._bidir:  next((t['program'] for t in e.trials[n:] if _fits(t['program'], task['cases'])), None)

`first_fit(trials, cases)` returns the same program with the same side effects: rei_native.Kernel.fits_scan evaluates
the trials in order with the kernel's exact cosmos.execute semantics, stops at the first program whose dump equals every
visible output, catches exactly _fits's error classes, and charges every execute as work mode's execute charges it
('executions' with the allowance check; then exec_native and the node visits on its native-kernel path, or exec_python
first on its Python counting path). Learned library entries the kernel calls through Python charge their own nested
executes, with the counters written back around each call. An exhausted allowance raises WorkExhausted with the same
counters.

Used only when exactness is certain; otherwise the caller runs the Python scan (counted in FALLBACKS):
  - solver's `execute` is cosmos's own (no meter) or work mode's execute, with no kernel meter and no strict mode (the
    kernel in strict mode may abort a call to the Python path, which only the Python scan reproduces);
  - rei.native_exec has a kernel for the current operator tables (it decides which operators run natively and which
    call their Python functions);
  - accounting v6 (the charges mirrored here).
Selected by rei.solver.NATIVE_FITSCAN (default off).
"""
from __future__ import annotations

import collections

from rei import engine  # noqa: F401
from rei import native_exec as nx
from rei import work
from exnihilo import cosmos, strict
from exnihilo.cosmos import dump

FALLBACKS = collections.Counter()
SCANS = collections.Counter()
_ORIG_EXECUTE = work.pristine()['execute']          # the true original even if first imported inside a work-mode solve


def _path():
    """(meter argument, native path) for rei.solver's execute binding, or a fallback reason."""
    from rei import solver
    return _path_for(solver.execute)


def _path_for(f, allow_strict=False):
    """(meter argument, native path) for a module's execute binding `f`, or a fallback reason. allow_strict: the caller
    handles strict-v1 (the kernel's strict mode aborts to the module's execute binding, rei_native exec_metered_py)."""
    from rei import native_factorial as NF
    if cosmos._meter.get() is not None:
        return None, 'kernel meter'
    if strict._ACTIVE and not (allow_strict and strict._ACTIVE == ['strict-v1']):
        return None, 'strict mode'
    m = work.active()
    if m is None:
        if _ORIG_EXECUTE is None or f is not _ORIG_EXECUTE:
            return None, 'execute patched without a meter'
        return (None, True), None
    ms, reason = NF._meter_state()
    if reason is not None:
        return None, reason
    if getattr(f, '__qualname__', '') != 'work_mode.<locals>.execute' or not f.__closure__:
        return None, 'unknown execute'
    cells = dict(zip(f.__code__.co_freevars, (c.cell_contents for c in f.__closure__)))
    if cells.get('meter') is not m:
        return None, 'execute of another meter'
    nxm = cells.get('nx')
    native = nxm is not None and nxm.kernel() is not None
    return (ms[1], native), None


def first_fit(trials, cases):
    """The first trial program that fits every case, or None; `trials` are the enumerator's trial records. Returns the
    sentinel NotImplemented when the native scan cannot guarantee exactness (the caller then scans in Python)."""
    if not trials:
        return None
    path, reason = _path()
    K = nx.kernel() if reason is None else None
    if reason is None and K is None:
        reason = 'no kernel for these operators'
    if reason is not None:
        FALLBACKS[reason] += 1
        return NotImplemented
    try:
        outs = [(c['input'], dump(c['output'])) for c in cases]
    except Exception:                                    # _fits would evaluate dump(output) per case: keep Python's path
        FALLBACKS['output not serializable'] += 1
        return NotImplemented
    progs = [t['program'] for t in trials]
    marg, native = path
    idx, exh = K.fits_scan(progs, outs, 0, marg, native)
    SCANS['native'] += 1
    if exh is not None:
        raise work.WorkExhausted(exh)
    return None if idx is None else progs[idx]
