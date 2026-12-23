"""REI's execution backend (owner decision 2026-12-20: the measured winner is the default).

  native3  (default when rei_native is importable) the native search, execution and reasoning ports, exactly the switch
           set of Gate 0's native3 (experiments/GATE-0-determinism/gate0.py): native bidir enumerator, native reference
           execution (NATIVE_EXEC), concept memo with one-step replay, native REI-best search with the extended kernel,
           native fit scans, lazy levels, compact search state, native concept-graph reach and chain checks, native
           deduce scans, native backward witness scans. Every port is exactly equivalent to Python (accounting v7;
           native/harness equivalence suites, Gate 0 under v7 with native3).
  python   the Python reference (every stage in Python).

Selection:
  - REI_BACKEND=python | native3 in the environment, or rei.backend.apply(name) before the first Rei(), selects
    explicitly;
  - otherwise the first Rei() applies native3 (Python if rei_native cannot be imported: then one line on stderr per
    process, and the reason in MISSING, which rei/runinfo.py records). It does so only while no
    backend switch has been changed from its pristine default, so a runner that configures switches itself keeps exactly
    its configuration.
Historical runs that relied on the Python defaults reproduce with REI_BACKEND=python.
"""
from __future__ import annotations

import os
import sys

EXPLICIT = [None]                 # the backend applied explicitly (apply() / REI_BACKEND), else None
APPLIED = [None]                  # the backend in force after apply_default(), for records
MISSING = [None]                  # why the default fell back to Python (the import error), for records; None if it did not
_PRISTINE = {}


def _switches():
    """Current values of every backend switch (modules not yet imported count as pristine)."""
    from rei import solver, work
    out = {'solver.BIDIR_ENUMERATOR': solver.BIDIR_ENUMERATOR, 'solver.REIBEST_NATIVE': solver.REIBEST_NATIVE,
           'solver.NATIVE_FITSCAN': solver.NATIVE_FITSCAN, 'work.NATIVE_EXEC': work.NATIVE_EXEC,
           'work.MEMO_CONCEPTS': work.MEMO_CONCEPTS, 'work.MEMO_FAST': getattr(work, 'MEMO_FAST', None)}
    nx = sys.modules.get('rei.native_exec')
    out['native_exec.EXTENDED_HIGHER'] = getattr(nx, 'EXTENDED_HIGHER', False) if nx else False
    nf = sys.modules.get('rei.native_factorial')
    for k in ('LAZY_LEVELS', 'COMPACT', 'NATIVE_REACH', 'NATIVE_KGSEARCH'):
        out[f'native_factorial.{k}'] = getattr(nf, k, False) if nf else False
    dd = sys.modules.get('rei.deduce')
    out['deduce.NATIVE'] = getattr(dd, 'NATIVE', False) if dd else False
    bw = sys.modules.get('exnihilo.backward'); nb = sys.modules.get('rei.native_backward')
    # tolerant of a PARTIALLY initialized rei.native_backward: importing it first imports native_exec -> bench -> solver,
    # whose import-time snapshot_pristine() runs before native_backward has defined B_scan (a module that has not
    # finished importing cannot have patched Backward._scan, so it counts as off, which is its pristine value)
    b_scan = getattr(nb, 'B_scan', None) if nb is not None else None
    out['native_backward'] = bool(bw is not None and b_scan is not None and bw.Backward._scan is b_scan)
    return out


def snapshot_pristine():
    if not _PRISTINE:
        _PRISTINE.update(_switches())


def apply(name):
    """Configure every backend switch for `name` ('python' or 'native3'); marks the choice explicit."""
    assert name in ('python', 'native3'), f'unknown backend {name!r}'
    snapshot_pristine()
    from rei import solver, work
    if name == 'python':
        solver.BIDIR_ENUMERATOR = None; work.NATIVE_EXEC = False; work.MEMO_CONCEPTS = True; work.MEMO_FAST = True
        solver.REIBEST_NATIVE = False; solver.NATIVE_FITSCAN = False
        nx = sys.modules.get('rei.native_exec')
        if nx is not None:
            nx.EXTENDED_HIGHER = False
        nf = sys.modules.get('rei.native_factorial')
        if nf is not None:
            nf.LAZY_LEVELS = nf.COMPACT = nf.NATIVE_REACH = nf.NATIVE_KGSEARCH = False
        dd = sys.modules.get('rei.deduce')
        if dd is not None:
            dd.NATIVE = False
        nb = sys.modules.get('rei.native_backward')
        if nb is not None:
            nb.disable()
        from rei import native_run, native_text
        native_text.uninstall(); native_run.uninstall()
        work.NEW_METER[0] = None
    else:
        import rei.native_exec as nx                   # clean-state capture of the validated originals (before language())
        from rei.native_enum import NativeEnumerator      # raises ImportError without the extension
        from rei import native_factorial as NF, deduce, native_backward
        solver.BIDIR_ENUMERATOR = NativeEnumerator; work.NATIVE_EXEC = True; work.MEMO_CONCEPTS = True; work.MEMO_FAST = True
        solver.REIBEST_NATIVE = True; nx.EXTENDED_HIGHER = True
        solver.NATIVE_FITSCAN = True; NF.LAZY_LEVELS = True; NF.COMPACT = True; NF.NATIVE_REACH = True
        NF.NATIVE_KGSEARCH = True; deduce.NATIVE = True; native_backward.enable()
        from rei import native_meter, native_run, native_text
        from rei.native_enum import rei_native
        native_text.install(rei_native)
        native_meter.install(rei_native)
        native_run.install(rei_native)
    EXPLICIT[0] = name; APPLIED[0] = name


def apply_default():
    """Called by Rei(): apply native3 (or Python without the extension) unless a backend was chosen explicitly or a
    runner has already changed a switch itself."""
    if EXPLICIT[0] is not None:
        return
    env = os.environ.get('REI_BACKEND')
    if env:
        apply(env); return
    snapshot_pristine()
    if _switches() != _PRISTINE:
        APPLIED[0] = 'runner-configured'; return
    try:
        apply('native3')
    except ImportError as e:
        MISSING[0] = f'{type(e).__name__}: {e}'
        print(f'WARNING: REI IS RUNNING WITHOUT ITS NATIVE BACKEND, on the much slower Python reference ({MISSING[0]}). Build it: '
              'bash native/harness/build_win.sh (Windows) or build_linux.sh; REI_BACKEND=python chooses Python silently.',
              file=sys.stderr, flush=True)
        apply('python')
    EXPLICIT[0] = f'default {APPLIED[0]}'               # applied once; a later apply() may still override
