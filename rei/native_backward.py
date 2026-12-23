"""NATIVE-3 port 4: the backward search's one-sided witness scans natively (rei_native.WitnessScanner).

exnihilo.backward (pinned) is unchanged; enable() patches three of its attributes while the native backend is on:
  runtime            also records each witness's DSL programs (w['dsl']), from which the native scanner evaluates
                     the witness with compile_program's semantics
  Backward._scan     the fused scan (pool entries outer, witnesses inner)
  Selective._scan    the length-indexed / witness-first scans of guarded passes (index=True / 'order')
Per pair the scanner does what _try_entry does up to the table lookup (tick with work mode's witness_ops charge and the
budget / deadline test, the witness applications, the apply-error count, the lookup's tick and the lookup itself); a
hit returns here and _try_entry's remainder (stats, kind checks, rebuild) runs in Python, exactly as in the reference;
if it fails the scan resumes at the next pair. Recursion, passes, memo, image guard and index construction stay in
Python. Exactness conditions (else the original scan runs; counted in FALLBACKS): no strict mode, no kernel meter, a
native kernel for the current operator tables, backward's clock a known shim or the real clock, accounting v7.
"""
from __future__ import annotations

import collections
import time as _time

from rei import native_enum  # noqa: F401  (puts rei_native on sys.path)
from rei import native_exec as nx
from rei import work
from exnihilo import backward, cosmos, strict
from exnihilo.cosmos import dump
import rei_native

FALLBACKS = collections.Counter()
CALLS = collections.Counter()
_ORIG = {'runtime': backward.runtime, 'B_scan': backward.Backward._scan, 'S_scan': backward.Selective._scan}
_ORIG_TICK = work.pristine()['tick']                 # the true original even if first imported inside a work-mode solve


def runtime(cid, implementation):
    w = _ORIG['runtime'](cid, implementation)
    w['dsl'] = [p for p in implementation['programs']]
    return w


def _ctx():
    if strict._ACTIVE or cosmos._meter.get() is not None:
        return None, 'strict mode or kernel meter'
    K = nx.kernel()
    if K is None:
        return None, 'no kernel for these operators'
    m = work.active()
    if m is None:
        if _ORIG_TICK is not None and backward.Backward.tick is not _ORIG_TICK:
            return None, 'tick patched without a meter'
        return (K, None, False, 0), None
    from rei import native_factorial as NF
    ms, reason = NF._meter_state()
    if reason is not None:
        return None, reason
    st = backward.time
    if isinstance(st, work._TimeShim):
        if st._k is not None or st._b or st._m is not m:
            return None, 'unknown clock shim'
        clock = 2 if st._v else 0
    else:
        clock = 0
    return (K, ms[1], backward.Backward.tick is not _ORIG_TICK, clock), None


def _scanner(B, pool):
    cache = B.__dict__.setdefault('_nscan', {})
    hit = cache.get(id(pool))
    if hit is None or hit[0] is not pool:
        hit = cache[id(pool)] = (pool, rei_native.WitnessScanner([A for A, _ in pool], list(B.tab.keys())))
    return hit[1]


def _finish(B, w, entry, Bv, Y):
    """_try_entry after a successful lookup (the reference's code)."""
    A, qa = entry
    qb = B.tab.get(dump(Bv))
    if qb is None:
        return None
    B._stat(w, 'applied'); j = w['arg']
    args = [Bv, A] if j == 0 else [A, Bv]
    if not (B.kinds_ok(w, 0, args[0]) and B.kinds_ok(w, 1, args[1])): B.reject(w, 'arg-kind'); return None
    if not backward.rebuilds(w['op'], args, Y): B.reject(w, 'no-rebuild'); return None
    B._stat(w, 'accepted')
    return ([w['op'], qb, qa] if j == 0 else [w['op'], qa, qb]), [w['id']]


def _loop(B, ctx, pool, ws, Y, entries):
    K, marg, work_on, clock = ctx
    sc = _scanner(B, pool)
    progs = [w['dsl'][0] for w in ws]
    py_ex = lambda wi, e, i: backward.ex(ws[wi]['program'], [Y[i], pool[e][0][i]])
    pos = 0
    while True:
        dl = B.deadline if clock == 2 else B.deadline - _time.perf_counter()
        status, ops, napp, nerr, pos, hit = sc.scan(K, progs, list(Y), entries, pos, B.ops, B.ops_budget, dl, clock, work_on, py_ex, marg)
        CALLS['scan'] += 1
        B.ops = ops; B.applications += napp
        if nerr: B.rejected['apply-error'] = B.rejected.get('apply-error', 0) + nerr
        if status == 'budget': raise backward.Budget()
        if status not in (None, 'hit'): raise work.WorkExhausted(status)
        if hit is None: return None
        e, wi, Bv = hit
        r = _finish(B, ws[wi], pool[e], Bv, Y)
        if r is not None: return r
        pos += 1


def _usable(ws):
    return all('dsl' in w and w['dsl'] for w in ws)


def B_scan(self, pk, pool, ws, Y):
    ctx, reason = _ctx()
    if reason is None and not _usable(ws): reason = 'witness without DSL programs'
    if reason is not None:
        FALLBACKS[reason] += 1
        return _ORIG['B_scan'](self, pk, pool, ws, Y)
    return _loop(self, ctx, pool, ws, Y, None)


def S_scan(self, pk, pool, ws, Y):
    if not (self.use_index and self.guard_on and pk == 'list'):
        return backward.Backward._scan(self, pk, pool, ws, Y)            # the fused scan (patched above)
    ctx, reason = _ctx()
    if reason is None and not _usable(ws): reason = 'witness without DSL programs'
    if reason is not None:
        FALLBACKS[reason] += 1
        return _ORIG['S_scan'](self, pk, pool, ws, Y)
    if self.use_index == 'order':
        for w in ws:
            r = _loop(self, ctx, pool, [w], Y, None)
            if r is not None: return r
        return None
    if getattr(self, '_nlidx', None) is None:                              # the reference's index, as pool positions
        self._nlidx = {}
        for i, (A, qa) in enumerate(pool):
            try: self._nlidx.setdefault(tuple(len(a) for a in A), []).append(i)
            except TypeError: pass
    for w in ws:
        rel = backward.length_relation(w['op'], w['ins'], w['out'], w['arg'])
        if rel is None or len(rel) != 1:
            cand = None
        else:
            cand = []
            for c in sorted(rel): cand += self._nlidx.get(tuple(len(y) + c for y in Y), [])
            self.index_skipped += len(pool) - len(cand)
        r = _loop(self, ctx, pool, [w], Y, cand)
        if r is not None: return r
    return None


def enable():
    backward.runtime = runtime
    backward.Backward._scan = B_scan
    backward.Selective._scan = S_scan


def disable():
    backward.runtime = _ORIG['runtime']
    backward.Backward._scan = _ORIG['B_scan']
    backward.Selective._scan = _ORIG['S_scan']
