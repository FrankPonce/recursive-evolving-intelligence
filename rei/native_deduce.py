"""NATIVE-3 port 2: deduce's execution-heavy loops in native calls (rei.deduce, switch rei.deduce.NATIVE).

  run(p, xs)                     structural steps: one metered execute per input, None at the first error
  label scan                     the kept/dropped predicate loop of candidates_for (filter cores)
  filter scan                    the filter-map predicate loop of candidates_for

Each is rei_native.Kernel code that reproduces the Python loop exactly: the same order, the same early exits, deduce's
own error classes (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError), the
`is True` test, and every work charge: each execute as work mode's execute charges it (rei.native_fitscan's rules), and
before each predicate the clock read of rei.deduce's time shim ('structural', checked) with its deadline test.
`context()` returns None when exactness is not certain; rei.deduce then runs its Python loops (counted in FALLBACKS).
"""
from __future__ import annotations

import collections

from rei import engine  # noqa: F401
from rei import native_exec as nx
from rei import work

FALLBACKS = collections.Counter()
CALLS = collections.Counter()


class _Ctx:
    def __init__(self, K, marg, native, clock):
        self.K, self.marg, self.native, self.clock = K, marg, native, clock

    def _deadline(self, deadline):
        # virtual clock: the deadline itself (virtual seconds); real clock: the remaining real seconds, measured by the
        # real clock (rei.deduce's shim would charge a clock read)
        return deadline if self.clock == 2 else deadline - work._time.perf_counter()

    def run(self, p, xs):
        outs, stop = self.K.deduce_run(p, xs, self.marg, self.native)
        CALLS['run'] += 1
        if stop is not None:
            raise work.WorkExhausted(stop)
        return outs

    def label_scan(self, preds, items, deadline):
        idx, stop = self.K.deduce_label_scan(preds, items, 0, self._deadline(deadline), self.clock, self.marg, self.native)
        CALLS['label scan'] += 1
        if stop is not None and stop != 'deadline':
            raise work.WorkExhausted(stop)
        return idx, stop

    def filter_scan(self, preds, mids, out_lens, start, deadline):
        idx, ks, stop = self.K.deduce_filter_scan(preds, mids, out_lens, start, self._deadline(deadline), self.clock, self.marg, self.native)
        CALLS['filter scan'] += 1
        if stop is not None and stop != 'deadline':
            raise work.WorkExhausted(stop)
        return idx, ks, stop


def context():
    """A native context for rei.deduce's current execute binding and clock, or None (then: the Python loops)."""
    from rei import deduce, native_fitscan as NFS
    path, reason = NFS._path_for(deduce.execute)
    st = deduce.time
    if reason is None:
        if isinstance(st, work._TimeShim):
            if st._k != 'structural' or st._b or st._m is not work.active():
                reason = 'unknown clock shim'
            clock = 2 if st._v else 1
        else:
            clock = 0
    K = nx.kernel() if reason is None else None
    if reason is None and K is None:
        reason = 'no kernel for these operators'
    if reason is not None:
        FALLBACKS[reason] += 1
        return None
    marg, native = path
    return _Ctx(K, marg, native, clock)
