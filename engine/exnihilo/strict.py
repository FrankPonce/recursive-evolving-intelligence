"""A strict, versioned operator set (docs/INVENTION_ENGINE.md section 37, on explore/invention-engine). Default off.

`installed('strict-v1')` is a context entered AFTER the substrate's operators are installed (cosmos.OPS, HIGHER). It
wraps their run functions, keeping names and declared kinds, so programs are unchanged as data and both the reference
evaluator and PULSAR's fast path (which read cosmos.OPS at call time) use the checked versions:
  * arguments declared 'number' must be numbers (not bools); results declared 'number' must be numbers;
  * products, sums and multiplications are refused BEFORE computing when their magnitude would pass the kernel's
    numeric bound; list results are refused before allocation when their length would pass the kernel's item bound;
  * higher-order bodies must return their declared kinds.
Violations raise TypeRejected or ResourceRejected (both ValueError subclasses, so they behave as undefined outputs, as
today). COUNTS records how many of each occurred in this process. Every value refused here is either ill-typed or
would have been refused by the kernel's own bounds after allocation, so well-typed programs keep their semantics.
The pinned modules (cosmos.py, substrates.py) are not modified.
"""
import contextlib
import math

from . import cosmos

VERSIONS = ('strict-v1',)
COUNTS = {'type_rejected': 0, 'resource_rejected': 0}
DETAIL = {}          # (operator, where, expected, actual) -> count; filled only when DETAIL_ON (diagnostics)
DETAIL_ON = [False]


def _note(*key):
    if DETAIL_ON[0]: DETAIL[key] = DETAIL.get(key, 0) + 1
BOUND = 1e12


class TypeRejected(ValueError):
    pass


class ResourceRejected(ValueError):
    pass


def _num(x): return type(x) in (int, float)


def _need_num(x):
    if not _num(x): COUNTS['type_rejected'] += 1; raise TypeRejected('number required')
    return x


def _too_big(): COUNTS['resource_rejected'] += 1; raise ResourceRejected('bound')


def _len_check(n):
    if n > cosmos.MAX_ITEMS: _too_big()


def _product_check(x):
    """Early refusal only where it is sound (a filter, never a replacement: the original operator still computes the
    result). With a zero anywhere the product is 0, and non-integer factors can shrink it, so the bound is checked early
    only when every factor is a non-zero integer (then magnitudes never decrease)."""
    for v in x: _need_num(v)
    if any(v == 0 for v in x) or not all(type(v) is int for v in x): return
    acc = 1
    for v in x:
        acc *= v
        if abs(acc) > BOUND: _too_big()


# Pre-checks for operators that can allocate large values (keyed by name; applied before the original runs).
def _pre(name, args):
    if name in ('concat',): _len_check(len(args[0]) + len(args[1]))
    elif name == 'flatten': _len_check(sum(len(a) if isinstance(a, list) else 1 for a in args[0]))
    elif name in ('d_cons', 'd_snoc'): _len_check(len(args[1] if name == 'd_cons' else args[0]) + 1)
    elif name in ('d_mul',):
        a, b = args
        if a != 0 and b != 0 and math.log10(abs(a)) + math.log10(abs(b)) > 12: _too_big()
    elif name in ('add', 'subtract'):
        if abs(args[0]) + abs(args[1]) > 2 * BOUND: _too_big()


def _wrap(name, spec):
    ins, out, fn = spec

    def run(*args):
        for i, (a, k) in enumerate(zip(args, ins)):
            if k == 'number' and not _num(a): _note(name, f'arg{i}', 'number', cosmos.kind(a) if not isinstance(a, dict) else 'record')
            if k == 'number': _need_num(a)
        try: _pre(name, args)
        except ResourceRejected: _note(name, 'resource', '-', '-'); raise
        if name == 'd_product':
            try: _product_check(args[0])
            except (TypeRejected, ResourceRejected) as ex: _note(name, 'product', '-', type(ex).__name__); raise
        r = fn(*args)
        if out == 'number' and not _num(r):
            _note(name, 'result', 'number', cosmos.kind(r) if not isinstance(r, dict) else 'record'); COUNTS['type_rejected'] += 1; raise TypeRejected('declared number')
        return r
    return (ins, out, run)


def _wrap_higher(spec):
    fin, fout, args, out, fn = spec

    def run(apply, *rest):
        def checked(e):
            r = apply(e)
            if fout == 'number' and not _num(r): COUNTS['type_rejected'] += 1; raise TypeRejected('body must return a number')
            if fout == 'bool' and type(r) is not bool: COUNTS['type_rejected'] += 1; raise TypeRejected('body must return a bool')
            return r
        if fin == 'number':
            for e in rest[0]: _need_num(e)
        return fn(checked, *rest)
    return (fin, fout, args, out, run)


_ACTIVE = []


@contextlib.contextmanager
def installed(version='strict-v1'):
    """Re-entrant (an inner use of an active strict context is a no-op, so operators are never wrapped twice). Not
    thread-safe: the operator table is per process, and runners use processes. An enumerator's caches must not span a
    change of mode: enter the context before creating the enumerator and leave it after (traces.search does)."""
    if version not in VERSIONS: raise ValueError(f'unknown version {version}')
    if _ACTIVE:
        if _ACTIVE[-1] != version: raise ValueError('a different strict version is active')
        yield; return
    _ACTIVE.append(version)
    saved_ops = dict(cosmos.OPS); saved_h = dict(cosmos.HIGHER)
    for name, spec in list(cosmos.OPS.items()): cosmos.OPS[name] = _wrap(name, spec)
    for name, spec in list(cosmos.HIGHER.items()): cosmos.HIGHER[name] = _wrap_higher(spec)
    # the wrappers' own pre-allocation checks (_pre: concat, flatten, d_cons, d_snoc) refuse over-limit results and count
    # them (COUNTS['resource_rejected']); the evaluators' generic pre-checks (cosmos.PRECHECK, seq-8192) stand aside, as
    # rei_native's strict path does (a failing strict check calls the Python wrapper)
    saved_pre = cosmos.PRECHECK; cosmos.PRECHECK = {}
    try: yield
    finally:
        cosmos.OPS.clear(); cosmos.OPS.update(saved_ops); cosmos.HIGHER.clear(); cosmos.HIGHER.update(saved_h); _ACTIVE.pop()
        cosmos.PRECHECK = saved_pre
