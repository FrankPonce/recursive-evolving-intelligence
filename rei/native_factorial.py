"""Native REI-best search (NATIVE-2): exact native counterparts of the engine's REI-best enumerators.

    construction.FactorialEnumerator    macfac-v1 / conceptgraph-v1 (memories as macros, operator costs) and their plain search
    construction.CompleteEnumerator     semantic memory with complete=True
    typed.TypedEnumerator               decompose-v1 / decompose-v2 forward share (row pools, fine-kind pruning, traces)
    complete.CompleteTypedEnumerator    decompose-v1c

Each class here WRAPS a real instance of the Python class: construction (and its work charges), set_macros, run(0.0),
arm and every attribute written before the search starts happen on the Python instance, exactly. At the first slice
the search moves to rei_native.Search, built from that instance's state, if every precondition of exactness holds
(PULSAR child outputs on, no kernel meter, novelty pruning, known higher-order operators, strict-v1 or none, operator
costs and macro costs >= 1, a work meter this module mirrors exactly, ...). Otherwise the Python instance does the whole
search (recorded in FALLBACKS). Engine files are not modified.

Work mode (rei/work.py, accounting v7): the native search loads the meter's counters, makes every charge of the
reference's _try / pulsar.evaluate wrappers at the same point with the same allowance check (defer == 0 inside a slice),
writes the counters back before every Python call (Python operators such as learned abstractions, fit checks) and at the
end; an exhausted allowance raises WorkExhausted with the same counter state.

Selection: `installed()` (a context) routes REI-best's peers through these classes; rei.solver.REIBEST_NATIVE switches
it on for Rei._solve. Import this module at process start (it imports rei.native_exec, whose clean-state capture of the
validated operators must happen before any language() context).
"""
from __future__ import annotations

import collections
import collections.abc
import contextlib
import os

from rei import engine  # noqa: F401
from rei import native_enum  # noqa: F401  (puts rei_native on sys.path)
from rei import native_exec as nx
from rei import work
from exnihilo import complete, construction, cosmos, folds, guidance, numeric, positional, pulsar, schedule, search, strict, substrates, traces, typed
from exnihilo.cosmos import IDENT
import rei_native

SUPPORTED_ACCOUNTING = ('v7', 'v8')   # v8 = v7 + element charges inside the evaluators (rei/limits.py)
# the engine's classes, captured at import: inside a REI-best peer the module attributes (typed.TypedEnumerator, ...)
# are patched to the native classes, so type tests must never read them at call time
PY_CONTEXTUAL, PY_FACTORIAL, PY_COMPLETE = guidance.ContextualEnumerator, construction.FactorialEnumerator, construction.CompleteEnumerator
PY_TRACING, PY_TYPED, PY_COMPLETE_TYPED = traces.TracingEnumerator, typed.TypedEnumerator, complete.CompleteTypedEnumerator
PY_RESUMABLE = schedule.ResumableEnumerator
FALLBACKS = collections.Counter()          # reason -> count (searches that ran on the Python path)
# NATIVE-3 / MEM-NATIVE-1: lazy chunked level views instead of materializing every level (exact; default off so the
# frozen 'native2' backend keeps its code path; the 'native3' backend turns it on)
LAZY_LEVELS = False
# MEM-NATIVE-1: compact search state (cached values interned once in a native value store, behaviour keys as canonical
# value-id tuples, u16 visits). Exact; default off for the same reason
COMPACT = False
# NATIVE-3 port 3: concept_graph.reach natively for the conceptgraph-v1 peer (rei.native_reach; exact). Default off
NATIVE_REACH = False
# NATIVE-3 port 5: concept_graph.search's chain checks natively (rei.native_kgsearch; exact). Requires NATIVE_REACH (it
# scans the native reach result); a switch of its own so NATIVE_REACH alone means what it meant at the C2-DEV freeze point
NATIVE_KGSEARCH = False
NATIVE_SEARCHES = collections.Counter()    # variant -> count
# PARALLEL-C: the native Search evaluates candidates in batches on PARALLEL_THREADS threads, committing them serially in
# generation order. Exact (same programs, trials and charges as without batching). PARALLEL_BATCH: 0 = off;
# 'auto' = adaptive (below; the default); 1 = always, in batches of AUTO_BATCH; n > 1 = always, in batches of n. Batching is never used
# with fewer than 2 threads. The environment (REI_PARALLEL_BATCH, REI_PARALLEL_THREADS, REI_PARALLEL_MIN_ELEMENTS) sets
# the defaults, so pool workers inherit them.
# Adaptive (PARALLEL-ADAPTIVE): a search is batched when its inputs average at least PARALLEL_MIN_ELEMENTS elements
# (scalars, list items, characters; the distinct inputs the search evaluates on). A static, deterministic test decided once
# per search: a candidate's evaluation cost grows with the values it touches, which grow with the inputs, while the serial
# commit's fixed part does not, so the batch speedup crosses 1.0 at a fixed input size (between 6 and 14 elements per
# input on the PARALLEL-C throughput sweep; 16 leaves margin on the short side).
def _batch_setting(v):
    v = str(v).strip().lower()
    return 'auto' if v == 'auto' else int(v or 0)


# Default 'auto' (2026-12-21: the frozen default-on rule was met on Verda: batch_equiv 0 mismatching, work-10 s rows identical,
# short inputs x0.998, long inputs x2.29 at 4 threads, wall dev83 30 = 30 on both profiles); REI_LEGACY_DEFAULTS=1 keeps 0.
PARALLEL_BATCH = _batch_setting(os.environ.get('REI_PARALLEL_BATCH', '0' if os.environ.get('REI_LEGACY_DEFAULTS', '') == '1' else 'auto'))
PARALLEL_THREADS = int(os.environ.get('REI_PARALLEL_THREADS', '0') or 0)
PARALLEL_MIN_ELEMENTS = float(os.environ.get('REI_PARALLEL_MIN_ELEMENTS', '16') or 16)
AUTO_BATCH = 256
PAR_STATS = [0, 0, 0, 0, 0]     # batches, evaluated ahead, committed, discarded, inputs evaluated at commit (all searches)
PAR_SEARCHES = [0, 0]           # native searches built, of which batched


def elements(v):
    """the size of a value for the adaptive test: scalars 1, text its length (at least 1), containers the sum of their parts
    (a record also counts its keys)"""
    if isinstance(v, (list, tuple)):
        return sum(elements(x) for x in v)
    if isinstance(v, dict):
        return len(v) + sum(elements(x) for x in v.values())
    if isinstance(v, str):
        return max(1, len(v))
    return 1


def batch_size_for(xs):
    """the batch size a search on inputs xs uses (0 = unbatched) under the current settings"""
    mode = PARALLEL_BATCH
    if not mode or parallel_threads() < 2:
        return 0
    if mode == 'auto':
        xs = list(xs)
        return AUTO_BATCH if xs and sum(elements(x) for x in xs) / len(xs) >= PARALLEL_MIN_ELEMENTS else 0
    return AUTO_BATCH if int(mode) == 1 else int(mode)


def parallel_threads():
    """PARALLEL_THREADS, else the CPUs this process may run on divided among the worker processes sharing them
    (REI_CPU_SHARE, set by the worker pools when workers are not pinned to cores of their own): max(1, C // N), so the
    usual one-core-per-worker setup stays unbatched"""
    if PARALLEL_THREADS:
        return int(PARALLEL_THREADS)
    try:
        c = len(os.sched_getaffinity(0))
    except AttributeError:
        c = os.cpu_count() or 1
    share = max(1, int(os.environ.get('REI_CPU_SHARE', '1') or 1))
    return max(1, c // share)

# the original run functions of every higher-order operator with a native implementation (identity checked)
KNOWN_HIGHER = {}
for _d in (substrates.HIGHER_OPS, positional.HIGHER, folds.SPECS, numeric.HIGHER, typed.SPECS):
    KNOWN_HIGHER.update({n: s[4] for n, s in _d.items()})

# the engine originals work mode patches (work.pristine(): correct even when this module is first imported inside a
# work-mode solve; an import-time capture would then be None and every later native call would fall back)
_ORIG_TRY = work.pristine()['try_']
_ORIG_EVAL = work.pristine()['evaluate']
_ORIG_EXECUTE = work.pristine()['execute']
# operators strict-v1's _pre treats specially (a named entry with one of these names is not transparent under strict)
_STRICT_PRE = ('concat', 'flatten', 'd_cons', 'd_snoc', 'd_mul', 'add', 'subtract', 'd_product')


def _named_path():
    """How named library entries' calls run, or None if they cannot be emulated natively. Their function calls
    rei.solver's `execute`: the kernel's own without a meter; with a meter, work mode's execute, which takes the native
    kernel when rei.native_exec has one for the current tables (status 0/1 native, 2 back to Python) and otherwise its
    Python counting path. Returns (kernel path, kernel strict mode)."""
    from rei import solver
    f = solver.execute
    m = work.active()
    if m is None:
        ok = _ORIG_EXECUTE is not None and f is _ORIG_EXECUTE and cosmos.execute is _ORIG_EXECUTE
        return (False, False) if ok else None
    if getattr(f, '__qualname__', '') != 'work_mode.<locals>.execute' or cosmos.execute is not f or not f.__closure__:
        return None
    cells = dict(zip(f.__code__.co_freevars, (c.cell_contents for c in f.__closure__)))
    if cells.get('meter') is not m:
        return None
    nxm = cells.get('nx')
    if nxm is None or nxm.kernel() is None:
        return (False, False)
    return (True, bool(strict._ACTIVE))


def _named_info(name, ins, out, f):
    """(body, [(lib name, program, input kind, output kind)]) of a learned entry installed by Rei._named, else None."""
    sw, inner = _unwrap(f)
    parts = work._named_parts(inner)
    if parts is None or list(ins) != ['list'] or out != 'list' or (sw and name in _STRICT_PRE):
        return None
    body, plib = parts
    try:
        lib = [(n, v['program'], v['input_kind'], v['output_kind']) for n, v in plib.items()]
    except (KeyError, TypeError, AttributeError):
        return None
    return body, lib


def _unwrap(f):
    return nx._unwrap(f)


def _tables():
    """Operator tables for the native search, or (None, reason)."""
    if strict._ACTIVE and strict._ACTIVE[-1] != 'strict-v1':
        return None, 'strict version'
    nl = set(typed.NUMERIC_LIST_OPS_V2 if typed.S2_VERSION[0] == 'v2' else typed.NUMERIC_LIST_OPS)
    first = []
    npath = _named_path()
    named_ok = npath is not None
    on = bool(strict._ACTIVE)
    for n, spec in cosmos.OPS.items():
        if not (isinstance(spec, tuple) and len(spec) == 3):
            return None, f'operator spec {n}'
        ins, out, f = spec
        sw, u = _unwrap(f)
        native_ok = bool(nx.ready) and nx.BASE_OPS.get(n) is u
        knative = bool(nx.ready) and sw == on and nx.BASE_OPS.get(n) is u        # native_exec's kernel: not python_only
        first.append((n, list(ins), out, f, native_ok, sw, n in nl, _named_info(n, ins, out, f) if named_ok else None, knative))
    higher = []
    for n, spec in cosmos.HIGHER.items():
        fin, fout, args, out, f = spec
        sw, u = _unwrap(f)
        if KNOWN_HIGHER.get(n) is not u or len(args) != 1:
            return None, f'higher-order operator {n}'
        higher.append((n, fin, fout, list(args), out, sw, n in typed.ROW_OPS))
    return (first, higher, npath or (False, False)), None


def _meter_state():
    """(meter, meter argument for the native search, virtual clock) or a fallback reason."""
    m = work.active()
    if m is None:
        if search.Enumerator._try is not _ORIG_TRY and _ORIG_TRY is not None:
            return None, 'patched without a meter'
        return (None, None, False), None
    if work.ACCOUNTING_VERSION not in SUPPORTED_ACCOUNTING:
        return None, f'accounting {work.ACCOUNTING_VERSION}'
    # a Meter subclass is fine (Gate 0 tracks its meters with one) as long as the accounting methods are work.Meter's own
    if not work.own_methods(m):
        return None, 'meter overridden'
    if _ORIG_TRY is not None and (search.Enumerator._try is _ORIG_TRY or pulsar.evaluate is _ORIG_EVAL):
        return None, 'meter without enumerator charges'
    ur = getattr(m, 'units_rate', None)
    if not isinstance(ur, dict) or any(type(ur.get(k)) is not int or ur[k] < 0 for k in work.COUNTERS) or type(work.SCALE) is not int:
        return None, 'units not integers'
    if m.limit is not None and type(m.limit) is not int:
        return None, 'limit not an integer'
    if m.units() > 2 ** 62 or (m.limit or 0) > 2 ** 62:          # i64 across the boundary (about 1.5 years of reference work)
        return None, 'units beyond i64'
    if any(type(m.c.get(k)) is not int for k in work.COUNTERS + ('visits_actual',)):
        return None, 'counters not ints'
    st = schedule.time
    virtual = False
    if isinstance(st, work._TimeShim):
        if st._k is not None or st._b:
            return None, 'charged schedule clock'
        virtual = bool(st._v)
    check = (not m.defer) and m.limit is not None
    cand = bool(m.defer) and m.limit is not None              # v7: inside Enumerator.run, check at every candidate boundary
    return (m, (m.c, [ur[k] for k in work.COUNTERS], work.SCALE, m.limit, check, cand), virtual), None


class _Native:
    PY = None
    VARIANT = None
    _OWN = ('_py', '_ne', '_mode', '_trials', '_spent0')

    def __init__(self, cases, macros=(), max_size=48, no_higher=False, prune='novelty'):
        object.__setattr__(self, '_py', self.PY(cases, macros, max_size=max_size, no_higher=no_higher, prune=prune))
        object.__setattr__(self, '_ne', None)
        object.__setattr__(self, '_mode', 'pending')          # 'pending' -> 'native' | 'python'
        object.__setattr__(self, '_trials', [])

    # ---- delegation (everything before the search starts is the Python instance's) ----
    def __getattr__(self, name):
        if self._mode == 'native' and name in ('generated', 'n', 'done', 'cur', 'found', 'trials', 'levels', 'trace', 'spent'):
            return getattr(type(self), '_n_' + name).fget(self)
        return getattr(self._py, name)

    def __setattr__(self, name, value):
        if name in self._OWN:
            object.__setattr__(self, name, value); return
        if self._mode == 'native':
            if name == 'spent':
                self._py.spent = value; return
            raise RuntimeError(f'native search: {name} cannot change after the search started')
        setattr(self._py, name, value)

    def set_macros(self, macros):
        if self._mode == 'native':
            raise RuntimeError('native search: macros cannot change after the search started')
        self._py.set_macros(macros)

    def arm(self, task):
        if self._mode == 'native':
            raise RuntimeError('native search: re-arming is not supported')
        self._py.arm(task)

    def run(self, seconds, max_level=12, start=1):
        if self._mode == 'native':
            return self._native_run(seconds, max_level, start)
        if seconds != 0.0 and self._mode == 'pending':          # a real run before the first slice: Python throughout
            self._mode = 'python'; FALLBACKS['run before the first slice'] += 1
        return self._py.run(seconds, max_level=max_level, start=start)

    def _gen(self, r, lvl):
        if self._mode == 'native':
            raise RuntimeError('native search: _gen is not available')
        return self._py._gen(r, lvl)

    # ---- the native search ----
    def _config(self):
        """(variant, op_cost, adj, unused, macros, abstractions, prune, s2, tracing) or a fallback reason."""
        e = self._py
        op_cost = dict(e.op_cost or {})
        if any(type(v) is not int or v < 1 for v in op_cost.values()):
            return None, 'operator cost < 1'
        macros = []
        for m in e.macros:
            mk, body, mo, mc = m
            if type(mc) is not int or mc < 1:
                return None, 'macro cost < 1'
            macros.append((mk, body, mc))
        adj, unused, abstractions = [], 0, []
        if isinstance(e, PY_CONTEXTUAL):
            unused = e.unused
            if type(unused) is not int or unused < 0:
                return None, 'unused tier'
            for (op, slot, rt), a in (e.adj or {}).items():
                if type(a) is not int or a < 0 or type(slot) is not int or slot < 0:
                    return None, 'adj value'
                adj.append((op, slot, rt, a))
        if isinstance(e, PY_FACTORIAL):
            for ab in e.abstractions:
                k = ab['arity']; body = ab['body']
                if type(k) is not int or not (construction.holes(body) <= set(range(k))):
                    return None, 'abstraction holes'
                abstractions.append((body, k))
        tracing = isinstance(e, PY_TRACING)
        typed_ = isinstance(e, PY_TYPED)
        # Enumerator.prune is the redundancy mode ('novelty'); typed peers overwrite it with True, which turns typed
        # construction pruning on (truthy) and the redundancy rule off (!= 'novelty'), exactly as in the reference
        prune = bool(e.prune) if typed_ else False
        return (self.VARIANT, op_cost, adj, unused, macros, abstractions, prune, e.prune == 'novelty', typed.S2_VERSION[0], tracing), None

    def _build(self):
        e = self._py
        reason = None
        if not hasattr(e, 'ykey'):
            reason = 'not armed'
        elif len(e.worlds) != 1:
            reason = 'worlds'
        elif not e._m1:
            reason = 'PULSAR child outputs off'
        elif cosmos._meter.get() is not None or cosmos.SELF_RELATE.get():
            reason = 'kernel meter or self-relate'
        elif e.generated or e.found is not None or e.n:
            reason = 'search already started'
        elif e.pools is None and not e.no_higher and cosmos.HIGHER:
            reason = 'pools not built'
        if reason is None:
            (r,) = e.worlds
            if len(e.seen[r]) != 1 or list(e.levels[r]) != [0] or len(e.levels[r][0]) != 1:
                reason = 'levels not fresh'
        tables = cfg = None
        if reason is None:
            tables, reason = _tables()
        if reason is None:
            cfg, reason = self._config()
        if reason is None and isinstance(e, PY_TRACING) and len(e._yd) > 63:
            reason = 'more than 63 distinct inputs'
        if reason is None:
            _, reason = _meter_state()
        if reason is not None:
            FALLBACKS[reason] += 1; self._mode = 'python'; return
        (r,) = e.worlds
        first, higher, npath = tables
        try:
            ne = rei_native.Search(first, higher, e.worlds[r]['train'], next(iter(e.seen[r])), dict(e.pools or {}),
                                   max_size=e.max_size, no_higher=e.no_higher, compact=COMPACT)
            ne.configure(*cfg)
            ne.set_named_mode(*npath)
            pb = batch_size_for(e.worlds[r]['train'])
            if pb:
                ne.set_parallel(pb, parallel_threads())
        except Exception as x:                                  # a construct the native search does not represent
            FALLBACKS[f'build: {type(x).__name__}: {x}'[:120]] += 1; self._mode = 'python'; return
        task = e.task
        fk = e.fk.get(id(IDENT)) if isinstance(e, PY_TYPED) else None
        yd = list(e._yd) if isinstance(e, PY_TRACING) else []
        ys, seen_x = [], set()                                  # the outputs ResumableEnumerator.arm keyed (distinct inputs)
        for c in task['cases']:
            dx = cosmos.dump(c['input'])
            if dx not in seen_x: seen_x.add(dx); ys.append(c['output'])
        ne.arm(e.ykey, yd, fk, lambda p: schedule.fits(p, task['cases']), ys)
        self._ne = ne; self._mode = 'native'; NATIVE_SEARCHES[self.VARIANT] += 1
        PAR_SEARCHES[0] += 1; PAR_SEARCHES[1] += bool(pb)

    def _flush(self):
        ps = self._ne.par_stats(); last = self.__dict__.get('_par_last', (0, 0, 0, 0, 0)); object.__setattr__(self, '_par_last', ps)
        for i in range(5): PAR_STATS[i] += ps[i] - last[i]
        sr, sk = self._ne.take_counts()
        if sr: strict.COUNTS['type_rejected'] = strict.COUNTS.get('type_rejected', 0) + sr
        if sk: typed.COUNTS['skipped_constructions'] = typed.COUNTS.get('skipped_constructions', 0) + sk

    def slice(self, seconds=None, cands=None, max_level=12):
        if self._mode == 'pending':
            self._build()
        if self._mode == 'python':
            return self._py.slice(seconds=seconds, cands=cands, max_level=max_level)
        if self._py.found is not None:
            return self._py.found
        ms, reason = _meter_state()
        if reason is not None:
            raise RuntimeError(f'native search: work mode changed during the search ({reason})')
        m, marg, virtual = ms
        st = schedule.time
        t0 = st.perf_counter()
        exh = None
        try:
            found, exh = self._ne.slice(None if cands is None else int(cands), None if seconds is None else float(seconds),
                                        int(max_level), float(t0) if virtual else 0.0, virtual, marg)
        finally:
            self._flush()
            self._py.spent += st.perf_counter() - t0
            self._py.n = self._ne.n                 # reports reading Enumerator.n (CTX-1b's Counters) see native work
            self._mem_note()
        if exh is not None:
            raise work.WorkExhausted(exh)
        if found is not None:
            self._py.found = found
        return self._py.found

    def _mem_note(self):
        if work.MEM_RECORDS and work._MEM_NOTE[0] is not None:
            r, _, nodes, b = self._ne.mem_brief()
            work.mem_note('reibest', id(self), r, nodes, b)

    def _native_run(self, seconds, max_level, start):
        """search.Enumerator.run (with work mode's run wrapper): per level a fresh generator, a clock read per batch of 64."""
        m = work.active()
        if m is not None:
            m.defer += 1
        stopped = False
        try:
            done = start - 1
            t0 = search.time.perf_counter()
            for lvl in range(start, max_level + 1):
                self._ne.run_begin(lvl); complete_ = True
                while True:
                    if search.time.perf_counter() - t0 >= seconds:
                        complete_ = False; break
                    ms, reason = _meter_state()
                    if reason is not None:
                        raise RuntimeError(f'native search: work mode changed during the search ({reason})')
                    try:
                        exhausted, exh = self._ne.run_batch(64, ms[1])
                    finally:
                        self._flush()
                    if exh is not None:
                        stopped = True
                        raise work.WorkExhausted(exh)
                    if exhausted:
                        break
                if not complete_:
                    break
                done = lvl
            return done
        finally:
            self._mem_note()
            if m is not None:
                m.defer -= 1
                if not m.defer and not stopped:
                    m.check()

    # ---- views of the native state ----
    @property
    def _n_generated(self): return self._ne.generated

    @property
    def _n_n(self): return self._ne.n

    @property
    def _n_done(self): return self._ne.done

    @property
    def _n_cur(self): return self._ne.cur

    @property
    def _n_found(self): return self._py.found

    @property
    def _n_spent(self): return self._py.spent

    @property
    def _n_trials(self):
        t = self._trials
        if len(t) < self._ne.n_trials():
            (r,) = self._py.worlds
            t.extend({'trial': n, 'world': r, 'program': p, 'ok': ok, 'novel': nov, 'signature': pulsar.sha(key), 'work': {'units': 1}}
                     for n, p, ok, nov, key in self._ne.trials(len(t)))
        return t

    @property
    def _n_levels(self):
        if not LAZY_LEVELS:                                     # NATIVE-2 behavior (frozen backend 'native2')
            (r,) = self._py.worlds
            return {r: {lvl: items for lvl, items in enumerate(self._ne.levels()) if items or lvl == 0}}
        # MEM-NATIVE-1 phase 2: a lazy view (each level materializes its entries in chunks, on demand) instead of every
        # level as Python lists; decompose reads at most 400 entries. Same keys, items and order as the Python levels.
        (r,) = self._py.worlds
        return {r: {lvl: _LevelView(self._ne, lvl, n) for lvl, n in enumerate(self._ne.level_sizes()) if n or lvl == 0}}

    @property
    def _n_trace(self):
        if not isinstance(self._py, PY_TRACING):
            raise AttributeError('trace')
        new, undef, hist, masks, disc, cap_at = self._ne.trace()
        base = self._py.trace
        return {'n_cases': base['n_cases'], 'masks': {mk: {'program': p, 'level': lvl, 'order': g} for mk, p, lvl, g in masks},
                'hist': hist, 'new_behaviours': new, 'undefined_outputs': undef, 'cap': base['cap'], 'cap_reached_at': cap_at,
                'discarded_masks': disc}

    def native_stats(self):
        if self._ne is None:
            return {'mode': self._mode}
        return {'mode': self._mode, 'native_calls': self._ne.native_calls, 'fallback_calls': self._ne.fallback_calls, 'named_calls': self._ne.named_calls,
                'visits_total': self._ne.visits_total, 'arena': self._ne.arena_size(), 'objects': self._ne.objects(),
                'levels': self._ne.level_sizes()}


class _LevelView(collections.abc.Sequence):
    """One level of a native search as a read-only sequence of (program, kind), fetched in chunks of 256."""
    CHUNK = 256

    def __init__(self, ne, lvl, n):
        self._ne, self._lvl, self._n, self._got = ne, lvl, n, []

    def __len__(self):
        return self._n

    def _fill(self, upto):
        while len(self._got) < min(upto, self._n):
            self._got.extend(self._ne.level_slice(self._lvl, len(self._got), self.CHUNK))

    def __getitem__(self, i):
        if isinstance(i, slice):
            return [self[j] for j in range(*i.indices(self._n))]
        if i < 0: i += self._n
        if not 0 <= i < self._n: raise IndexError(i)
        self._fill(i + 1)
        return self._got[i]

    def __iter__(self):
        for i in range(self._n):
            self._fill(i + 1)
            yield self._got[i]

    def __eq__(self, other):
        return list(self) == list(other)


class NativeFactorialEnumerator(_Native):
    PY = PY_FACTORIAL
    VARIANT = 'factorial'


class NativeCompleteEnumerator(_Native):
    PY = PY_COMPLETE
    VARIANT = 'complete'


class NativeTypedEnumerator(_Native):
    PY = PY_TYPED
    VARIANT = 'typed'


class NativeCompleteTypedEnumerator(_Native):
    PY = PY_COMPLETE_TYPED
    VARIANT = 'complete_typed'


class NativeContextualEnumerator(_Native):
    PY = PY_CONTEXTUAL
    VARIANT = 'contextual'


class NativeResumableEnumerator(_Native):
    PY = PY_RESUMABLE
    VARIANT = 'resumable'


class NativeTracingEnumerator(_Native):
    PY = PY_TRACING
    VARIANT = 'resumable'


# the module attributes each REI-best peer reads its enumerator class from (at call time)
_FACTORIAL = ((construction, 'FactorialEnumerator', NativeFactorialEnumerator), (construction, 'CompleteEnumerator', NativeCompleteEnumerator))
_TYPED = ((typed, 'TypedEnumerator', NativeTypedEnumerator), (complete, 'CompleteTypedEnumerator', NativeCompleteTypedEnumerator))
PEER_PATCHES = {'macfac-v1': _FACTORIAL, 'conceptgraph-v1': _FACTORIAL, 'semantic-v1': _FACTORIAL,
                'decompose-v1': _TYPED, 'decompose-v1c': _TYPED, 'decompose-v2': _TYPED, 'decompose-v2-nd': _TYPED}


@contextlib.contextmanager
def _patched(items):
    saved = [(mod, name, getattr(mod, name)) for mod, name, _ in items]
    for mod, name, cls in items:
        setattr(mod, name, cls)
    try:
        yield
    finally:
        for mod, name, old in saved:
            setattr(mod, name, old)


@contextlib.contextmanager
def installed():
    """Route REI-best's peers (reasoning.PEERS) through the native classes, each only while that peer runs."""
    from exnihilo import reasoning
    saved = dict(reasoning.PEERS)

    def wrap(peer, fn):
        items = PEER_PATCHES[peer]
        if NATIVE_REACH and peer == 'conceptgraph-v1':
            from exnihilo import concept_graph
            from rei import native_reach
            items = items + ((concept_graph, 'reach', native_reach.reach),)
            if NATIVE_KGSEARCH:
                from rei import native_kgsearch
                items = items + ((concept_graph, 'search', native_kgsearch.search),)

        def run(g, task, seconds):
            with _patched(items):
                return fn(g, task, seconds)
        return run
    for peer in PEER_PATCHES:
        if peer in reasoning.PEERS:
            reasoning.PEERS[peer] = wrap(peer, reasoning.PEERS[peer])
    try:
        yield
    finally:
        reasoning.PEERS.clear(); reasoning.PEERS.update(saved)
