"""Native reference execution with exact node counts, for work mode (accounting v4, native option).

`execute(p, x, {})` through rei_native.Kernel.execute_one: the same value or the same exception (the original object when
a Python operator raised it) and the node visits the kernel's `_meter` would count. Exactness rules:
  - an operator runs natively only if its function is the IDENTICAL object captured from REI's clean search context
    (language() + ab_ctx()), whose native implementations are validated by native/harness; every other operator
    (learned abstractions installed as closures, strict-wrapped operators, peers' extra operators) runs its own Python
    function inside the native evaluator;
  - a higher-order operator whose run function is not the captured original, a non-empty `lib`, or an active
    cosmos._meter sends the whole call to the exact Python copy (rei.work.counting_execute);
  - the capture happens once, at import, and only from a clean state; otherwise native execution stays off.
"""
from __future__ import annotations

import atexit
import operator
import os

from rei import engine  # noqa: F401
from rei import native_enum  # noqa: F401  (puts rei_native on sys.path)
from exnihilo import cosmos, strict
import rei_native

BASE_OPS = None
BASE_HIGHER = None
# NATIVE-2: the higher-order operators of REI-best's context (folds, numeric, typed row operators) have native
# implementations (validated in rei_native.Search and by native/harness/kernel_ext_equiv.py). With EXTENDED_HIGHER on,
# the kernel also accepts them, by identity with their original run functions (strict-v1 wrappers unwrapped), so reference
# executions in REI-best's contexts run natively. Default off: earlier NATIVE_EXEC runs keep their operator set.
EXTENDED_HIGHER = False


def _extended():
    from exnihilo import folds, numeric, typed
    out = {}
    for d in (folds.SPECS, numeric.HIGHER, typed.SPECS):
        out.update({n: spec[4] for n, spec in d.items()})
    return out


EXT_HIGHER = _extended()
_CACHE = {}


def _capture():
    global BASE_OPS, BASE_HIGHER
    if 'd_nsort' in cosmos.OPS or cosmos.HIGHER:            # not a clean state: never guess what is original
        return
    from rei import bench
    with bench._search_contexts():
        BASE_OPS = {n: v[2] for n, v in cosmos.OPS.items()}
        BASE_HIGHER = {n: v[4] for n, v in cosmos.HIGHER.items()}


_capture()
ready = BASE_OPS is not None
# lang-str's operators (rei/seqops.py) have native implementations (rei_native seqops.rs; Unicode tables generated from
# CPython; native/harness/seqops_equiv.py). They are accepted by identity with seqops' own functions, like the base
# operators, when the tables' Unicode version is this Python's (otherwise they stay Python-only). Read at import.
NATIVE_SEQOPS = True


def _seqops_originals():
    import unicodedata
    from rei import seqops
    if not NATIVE_SEQOPS or getattr(rei_native, 'unicode_version', lambda: None)() != unicodedata.unidata_version:
        return {}
    return {n: v[2] for n, v in seqops.ALL.items()}


if ready:
    BASE_OPS.update({n: f for n, f in _seqops_originals().items() if n not in BASE_OPS})


def _unwrap(f):
    """(is a strict-v1 wrapper, the function it wraps)."""
    from rei.work import _fid, _STRICT_CODES
    _fid(f)                                                    # initializes the strict wrapper codes
    from rei import work
    code = getattr(f, '__code__', None)
    if code in work._STRICT_CODES and f.__closure__:
        cells = dict(zip(code.co_freevars, (c.cell_contents for c in f.__closure__)))
        return True, cells.get('fn')
    return False, f


# NATIVE-LOOKUP: how kernel() finds the cached kernel. 'version': by the tables' own version numbers (cosmos.Table), else by
# identity; 'identity': always by the identities of all operator functions (the lookup before NATIVE-LOOKUP); 'check': 'version',
# and every hit is compared with the tables as they are (a difference: LookupError, and a line in the file REI_KERNEL_LOOKUP_LOG,
# because a caller may swallow the error; each process also writes its counts there at its end). Read at import.
LOOKUP = os.environ.get('REI_KERNEL_LOOKUP', '') or 'version'
if LOOKUP not in ('version', 'identity', 'check'):
    raise ValueError(f'REI_KERNEL_LOOKUP={LOOKUP!r}: version, identity or check')
LOG = os.environ.get('REI_KERNEL_LOOKUP_LOG', '')
LOOKUPS = {'hit': 0, 'miss': 0, 'plain': 0}            # counted in 'check' mode only
_LAST = (None, None, None)                             # the latest state, its kernel, and in 'check' mode the tables' contents (replaced whole)


def _contents():
    """Everything the choice of a kernel reads, compared by identity. It holds the functions, so no id can be reused."""
    return (EXTENDED_HIGHER, tuple(strict._ACTIVE), tuple(cosmos.OPS), tuple(cosmos.OPS.values()), tuple(cosmos.HIGHER), tuple(cosmos.HIGHER.values()))


def _same(a, b):
    return a[:3] == b[:3] and a[4] == b[4] and all(len(x) == len(y) and all(map(operator.is_, x, y)) for x, y in ((a[3], b[3]), (a[5], b[5])))


def kernel():
    """A Kernel for the current operator tables (cached), or None when the call must run on the Python path: a higher-
    order operator that is not (a strict wrapper of) its validated original, or a strict version other than strict-v1.
    In a strict-v1 context the kernel runs in strict mode: native only where no strict check fires; everything else
    aborts (status 2) to the exact Python path before any side effect."""
    global _LAST
    if not ready:
        return None
    ops, higher = cosmos.OPS, cosmos.HIGHER
    if LOOKUP == 'identity' or type(ops) is not cosmos.Table or type(higher) is not cosmos.Table:   # a plain dict has no version
        if LOOKUP == 'check': LOOKUPS['plain'] += 1
        return _by_identity()
    state = (ops.version, higher.version, EXTENDED_HIGHER, *strict._ACTIVE)
    last = _LAST
    if state == last[0]:
        if LOOKUP == 'check': _check(last[2])
        return last[1]
    k = _by_identity()
    if LOOKUP == 'check': LOOKUPS['miss'] += 1
    _LAST = state, k, _contents() if LOOKUP == 'check' else None
    return k


def _check(contents):
    LOOKUPS['hit'] += 1
    if not _same(contents, _contents()):
        import traceback
        _log('CHANGED WITHOUT A VERSION ' + ' < '.join(f'{f.name}:{f.lineno}' for f in reversed(traceback.extract_stack(limit=12))))
        raise LookupError('the operator tables changed without a new version')


def _log(text):
    if LOG:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(text + '\n')


if LOOKUP == 'check':
    atexit.register(lambda: _log('counts ' + ' '.join(f'{k}={v}' for k, v in LOOKUPS.items())))


def _by_identity():
    raw = (EXTENDED_HIGHER, len(strict._ACTIVE), tuple(id(v[2]) for v in cosmos.OPS.values()), tuple(id(v[4]) for v in cosmos.HIGHER.values()))
    hit = _RAW.get(raw)
    if hit is not None:
        return hit[0]
    if len(_RAW) > 1024:
        _RAW.clear()
    k = _kernel_slow(strict)
    # the entry keeps the functions alive, so their ids cannot be recycled for other functions while it is cached
    _RAW[raw] = (k, tuple(v[2] for v in cosmos.OPS.values()), tuple(v[4] for v in cosmos.HIGHER.values()))
    return k


_RAW = {}                      # raw function identities -> kernel or None (strict re-wraps miss here only)


def _kernel_slow(strict):
    from rei.work import _fid
    on = bool(strict._ACTIVE)
    if on and strict._ACTIVE[-1] != 'strict-v1':
        return None
    for n, v in cosmos.HIGHER.items():
        sw, u = _unwrap(v[4])
        if sw != on or (BASE_HIGHER.get(n) is not u and not (EXTENDED_HIGHER and EXT_HIGHER.get(n) is u)):
            return None
    key = (EXTENDED_HIGHER, on, tuple((n, _fid(v[2])) for n, v in cosmos.OPS.items()), tuple((n, _fid(v[4])) for n, v in cosmos.HIGHER.items()))
    k = _CACHE.get(key)
    if k is None:
        if len(_CACHE) > 256:
            _CACHE.clear()
        py_only = []
        for n, v in cosmos.OPS.items():
            sw, u = _unwrap(v[2])
            if sw != on or BASE_OPS.get(n) is not u:
                py_only.append(n)
        k = _CACHE[key] = (rei_native.Kernel(cosmos.OPS, cosmos.HIGHER, python_only=py_only, strict=on),
                           dict(cosmos.OPS), dict(cosmos.HIGHER))
    return k[0]
