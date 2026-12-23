"""Native forward enumerator for Rei._bidir: a drop-in for exnihilo.search.Enumerator (one world, no macros).

Reproduces Enumerator.run exactly: a clock read (through exnihilo.search's `time`, so work mode's virtual clock and its
batch-boundary allowance check apply) before every batch of 64 candidates, a level completes when its generator is
exhausted inside a batch, and a resumed run (start=k) re-traverses level k. Candidates are generated and evaluated by
rei_native.Enumerator (PULSAR M1 semantics; search-level differential tests in native/harness). Under work mode the
batch's work is charged exactly as the Python path charges it: generated, executed and logical visits; nested executes
of learned abstractions (Python fallbacks) charge their visits through the metered execute and, as in Python's
enumerator, not as 'executions'. Exposes `trials`, `worlds`, `_m1` and `_vc` for the bidir scan and backward search.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from time import perf_counter as _clock          # the real clock (work mode replaces modules' `time`)

from rei import engine  # noqa: F401
from exnihilo import cosmos, pulsar, search
from exnihilo.cosmos import kind

_NATIVE = Path(__file__).resolve().parents[1] / 'native' / 'rei_native' / 'target' / 'pyimport'
if str(_NATIVE) not in sys.path:
    sys.path.insert(0, str(_NATIVE))
import rei_native  # noqa: E402
from rei import native_text  # noqa: E402
if getattr(sys.modules.get('rei.backend'), 'APPLIED', [None])[0] != 'python':   # the Python reference stays Python
    native_text.install(rei_native)
    from rei import native_meter, native_run
    native_meter.install(rei_native)
    native_run.install(rei_native)

BATCH = 64


class NativeEnumerator:
    def __init__(self, cases, macros=()):
        if macros or len(cases) != 1:
            raise ValueError('NativeEnumerator: one world and no macros only')
        (r, v), = cases.items()
        self._r = r
        self.worlds = {r: {'root': r, 'recipe': [], 'kind': kind(v['train'][0]), 'depth': 0, 'train': v['train']}}
        self._m1 = True
        self._ne = None
        self._trials = []
        self.pools = None
        self.enough = None        # rei/stage_pools.py, under real time only: enough(self) ends the run
        from rei import work
        m = work.active()
        if m is not None:
            # Enumerator.__init__ seeds its seen-set with cosmos.outputs(IDENT, train): one metered execute per input,
            # one node visit each unless the input fails the bound check (which raises before evaluation)
            for x in v['train']:
                m.charge('executions')
                try:
                    cosmos.bounded(x); m.charge('visits_logical', 1)
                except ValueError:
                    pass

    def _ensure(self):
        if self._ne is None:
            if cosmos.HIGHER:
                key = search.pool_key()
                if key not in search._POOLS:           # as Enumerator.run (count-built under the accelerated profile)
                    search._POOLS[key] = search.make_pools_count(pulsar.POOL['cap'])
                self.pools = search._POOLS[key]
            else:
                self.pools = {}
            self._ne = rei_native.Enumerator(cosmos.OPS, cosmos.HIGHER, self.worlds[self._r]['train'], self.pools,
                                             python_only=python_only())

    @staticmethod
    def eligible():
        """True if every higher-order operator in force is one the native enumerator implements: the validated original
        of the search context or (by identity) a typed row operator e_map / e_mapn / e_filter (LANG-STR installs them)."""
        from rei import native_exec as nx
        if not nx.ready:
            return False
        from exnihilo import typed
        for n, v in cosmos.HIGHER.items():
            if nx.BASE_HIGHER.get(n) is not v[4] and not (n in typed.SPECS and typed.SPECS[n][4] is v[4]):
                return False
        return True

    def run(self, seconds, max_level=12, start=1):
        from rei import work
        self._ensure()
        m = work.active()
        if m is not None:
            m.defer += 1
        stopped = False
        try:
            done = start - 1
            t0 = search.time.perf_counter()
            for lvl in range(start, max_level + 1):
                self._ne.begin_level(lvl); complete = True
                while True:
                    if search.time.perf_counter() - t0 >= seconds or (self.enough is not None and self.enough(self)):
                        complete = False; break
                    if m is not None:
                        # accounting v7: per-candidate charges and the candidate-boundary allowance check, natively
                        # (rei/work.py's _try wrapper inside Enumerator.run); the mirror writes the counters back
                        exhausted, stop = self._ne.batch_metered(BATCH, _meter_arg(m))
                        if stop is not None:
                            stopped = True
                            raise work.WorkExhausted(stop)
                    else:
                        exhausted = self._ne.batch(BATCH)
                    if exhausted:
                        break
                if not complete:
                    break
                done = lvl
            return done
        finally:
            if work.MEM_RECORDS and work._MEM_NOTE[0] is not None:
                r, nodes, b = self._ne.mem_brief()
                work.mem_note('bidir', id(self), r, nodes, b)
            if m is not None:
                m.defer -= 1
                if not m.defer and not stopped:
                    m.check()

    @property
    def n(self):
        return 0 if self._ne is None else self._ne.n

    @property
    def trials(self):
        if self._ne is not None and len(self._trials) < len(self._ne.trial_flags()):
            self._trials.extend({'program': p, 'world': self._r} for p in self._ne.trials_since(len(self._trials)))
        return self._trials

    def backward_table(self, r):
        """exnihilo.backward.build_table(self) built natively from the cache (same dict order and contents)."""
        if r != self._r or self._ne is None:
            return None
        items, nums, lists = self._ne.backward_table()
        return dict(items), nums, lists

    @property
    def _vc(self):
        ents = {}
        for i, (q, vals, visits) in enumerate(self._ne.cached_entries() if self._ne is not None else []):
            ents[i] = (q, [pulsar.ERRV if v is None else v for v in vals], visits)
        return {self._r: ents}


def _meter_arg(m):
    """The meter mirror argument for a batch inside Enumerator.run (defer > 0: no per-charge checks; v7 candidate check)."""
    from rei import work
    if work.ACCOUNTING_VERSION not in ('v7', 'v8'):              # v8 = v7 + element charges in the evaluators
        raise RuntimeError(f'NativeEnumerator implements accounting v7/v8, not {work.ACCOUNTING_VERSION}')
    ur = m.units_rate
    return (m.c, [ur[k] for k in work.COUNTERS], work.SCALE, m.limit, False, m.limit is not None)


def python_only():
    """Operators that must run their own Python functions: anything not identical to the validated original captured by
    rei.native_exec (learned entries, strict wrappers, other peers' operators). The native enumerator maps operators to
    native implementations by name, so this list is what keeps it exact under any operator table."""
    from rei import native_exec as nx
    from exnihilo import strict
    if not nx.ready:
        return list(cosmos.OPS)
    on = bool(strict._ACTIVE)
    out = []
    for n, v in cosmos.OPS.items():
        sw, u = nx._unwrap(v[2])                     # under strict-v1: a strict wrapper of the validated original
        if sw != on or nx.BASE_OPS.get(n) is not u:
            out.append(n)
    return out


def _strict_on():
    from exnihilo import strict
    if strict._ACTIVE and strict._ACTIVE[-1] != 'strict-v1':
        raise RuntimeError('native enumeration supports strict-v1 only')
    return bool(strict._ACTIVE)


def make_pools_count_native(cap, max_ops=3):
    """search.make_pools_count, natively: the same capped enumeration over the element domain 0..99 (no higher-order
    operators), the same kept programs per (fin, fout). Under strict-v1, would-be rejections run the Python strict wrappers."""
    pools = {}
    for name, (fin, fout, args, out, _) in sorted(cosmos.HIGHER.items()):
        if (fin, fout) in pools:
            continue
        if fin != 'number':
            pools[(fin, fout)] = []; continue
        ne = rei_native.Enumerator(cosmos.OPS, {}, list(range(100)), {}, python_only=python_only(), strict=_strict_on())
        items = ne.run_capped(cap, max_ops)
        pools[(fin, fout)] = [(q, lvl) for q, lvl, k in items if lvl >= 1 and (fout == '*' or k == fout)]
    return pools


# PY-TO-RUST stage 1: who builds typed.row_pools' pools under work mode. 'native' (default): this function; 'python': the engine's
# builder; 'check': both, compared, the engine's result used, one line per build in REI_ROW_POOLS_LOG. Read at import.
ROW_POOLS = os.environ.get('REI_ROW_POOLS', '') or 'native'
if ROW_POOLS not in ('native', 'python', 'check'):
    raise ValueError(f'REI_ROW_POOLS={ROW_POOLS!r}: native, python or check')
ROW_POOLS_LOG = os.environ.get('REI_ROW_POOLS_LOG', '')


def row_pools_native(engine, cap=None, max_ops=3):
    """typed.row_pools with the same process-level cache and key; a missing entry is built by the capped native enumeration over
    typed.sample_rows(), no higher-order operators: the same kept programs, levels and order. `engine`: the engine's own function."""
    from exnihilo import pulsar, strict, typed
    cap = cap or max(pulsar.POOL['cap'], 1500); key = (cap, tuple(sorted(cosmos.OPS))); cache = typed._ROW_POOLS
    if ROW_POOLS == 'python' or key in cache:
        return engine(cap, max_ops)
    was = [(d, dict(d)) for d in (strict.COUNTS, strict.DETAIL)] if ROW_POOLS == 'check' else ()
    t = _clock(); ne = rei_native.Enumerator(cosmos.OPS, {}, typed.sample_rows(), {}, python_only=python_only(), strict=_strict_on())
    items = ne.run_capped(cap, max_ops)
    pools = {('list', f): [(q, lvl) for q, lvl, k in items if lvl >= 1 and k == f] for f in ('list', 'number', 'bool')}
    t = _clock() - t
    if ROW_POOLS == 'check':
        for d, old in was: d.clear(); d.update(old)
        t2 = _clock(); ref = engine(cap, max_ops); t2 = _clock() - t2; same = cosmos.dump(list(pools.items())) == cosmos.dump(list(ref.items()))
        if ROW_POOLS_LOG:
            with open(ROW_POOLS_LOG, 'a', encoding='utf-8') as f:
                f.write(f'{"same" if same else "DIFFERENT"} {cosmos.digest([cap, max_ops, list(key[1])])[:16]} operators={len(key[1])} python={t2:.4f} native={t:.4f}\n')
        return ref
    cache[key] = pools; typed.ROW_POOL_COST[key] = t
    return pools
