"""REI's single entry point: one solver, one language, one learning loop (capability audit, action 1).

Before this module every runner assembled its own REI: AB-1/AB-2 used an AB-built enumerator on their own operator set,
and Ex Nihilo's canonical REI-best (lineage checkpoint 14, `reasoning.solve` with the BESTD plan) was never used by
them, while the engine's defaults leave PULSAR on its legacy profile and language v2 off (CAPABILITY-MATRIX.md 4).
`Rei` switches the validated capabilities on together:

  organism   Genesis forked from REI's canonical lineage HEAD (checkpoint 14: 15 active, certified PROP-1A witnesses)
  speed      PULSAR 'accelerated' profile (set per process)
  language   language v2 (exnihilo.positional: windows, positions, running state, numeric sort d_nsort) plus REI's
             extras: d_every2 (xs[::2]), d_scan (running sum), d_fdiv (floor division, ValueError on 0). The numeric
             and fold layers (true division d_div, d_floor, e_fold2) are installed by the peers that use them.
  memory     REI-best's semantic memory: the G3 experience corpus and the taught lessons (cs_v0, math_v1) preloaded;
             every solution REI finds is remembered in-stream (macfac-v1 / conceptgraph-v1 recall and compose them)
  library    a recursive abstraction library (AB-1/AB-2 rule): subtrees of REI's own solutions, scored count x
             (size - 1), K new entries per consolidation. Default since DEV-3: entries are NAMED operators (d_l<hash>,
             one node per call; later entries call earlier ones by name). abstraction='inline' (DEV-1/DEV-2) pastes
             bodies instead (steps for deduction, macros for the enumerator)
  search     plan (first fitting program wins; unused time passes on):
               deduce   rei/deduce.py, structural chain -> map/filter core, library entries as steps      DEDUCE share
               bidir    PULSAR enumerator with library macros, Genesis's backward search with REI's active witnesses
                        (sel1gi), then forward resumes                                                     BIDIR share
               REI-best macfac-v1 25 %, conceptgraph-v1 15 %, decompose-v1 60 % of the rest (BESTD, checkpoint 14)

Usage (one Rei per process; Windows multiprocessing needs a __main__ guard in the calling script):

    from rei.solver import Rei
    rei = Rei()                                # loads memories BEFORE installing language v2 (required order)
    with rei.language():
        r = rei.solve(task, 10.0)              # {'program', 'via', 'ok': callable(cases) -> bool}
        if r['program'] is not None: rei.learn(task, r['program'], r['via'], 'task-id')
        rei.consolidate()                      # grow the library from everything solved so far

Configuration flags (`memory`, `library`, `components`) exist for ablations; the defaults are REI's configuration.

Persistence. By default a Rei is an experimental FORK of a fixed checkpoint (reproducible experiments; nothing is
kept). `Rei(persistent=True)` is REI herself: she is loaded from HEAD of her living lineage (`lineage/rei/`, started
by `rei.life.start`), and `rei.commit(event, details)` writes her whole state (semantic memories, experiences, library,
solutions, credit) as the next write-once checkpoint. `rei.observe(...)` records an episode (visible cases only).
"""
from __future__ import annotations

import contextlib
import hashlib
import os
import time

from rei import engine as _engine  # noqa: F401  (engine/ and engine/examples on sys.path)
from exnihilo import cosmos, positional, pulsar, reasoning, semantic_memory as SM  # noqa: E402
from exnihilo.cosmos import IDENT, dump, execute, infer, redundant, size  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
from rei import native_run  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from exnihilo import search  # noqa: E402

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)


def _fdiv(a, b):
    if not b:
        raise ValueError('div 0')
    return a // b


def _nums(x):
    if not all(type(v) in (int, float) for v in x):
        raise ValueError('numbers required')
    return x


def _scan(x):
    """Running sums: exactly [sum(_nums(x)[:i + 1]) for i in range(len(x))] (the original definition, O(n^2): 13 s per
    8,192-element list), in O(n) when every element is an int (exact integer arithmetic, same additions in the same
    order); with floats the original prefix sums (CPython's float sum is compensated, so a running total would differ)."""
    if not x:
        return []
    _nums(x)
    if all(type(v) is int for v in x):
        out, acc = [], 0
        for v in x:
            acc += v; out.append(acc)
        return out
    return [sum(x[:i + 1]) for i in range(len(x))]


EXTRAS = {'d_every2': (('list',), 'list', lambda x: list(x[::2])),
          'd_scan': (('list',), 'list', _scan),
          'd_fdiv': (('number', 'number'), 'number', _fdiv)}

BESTD = (('macfac-v1', 0.25), ('conceptgraph-v1', 0.15), ('decompose-v1', 0.60))
# DEV-4: the same plan and shares with decompose-v2 (70.2) in decompose-v1's place; '+fix' = the REI-side completeness
# fix of its conditional search (rei/decompose2_patch.py); 'nd' = without COGITO v0 deliberation
REIBEST = {'BESTD': (BESTD, False),
           'BESTD2': ((('macfac-v1', 0.25), ('conceptgraph-v1', 0.15), ('decompose-v2', 0.60)), False),
           'BESTD2+fix': ((('macfac-v1', 0.25), ('conceptgraph-v1', 0.15), ('decompose-v2', 0.60)), True),
           'BESTD2nd+fix': ((('macfac-v1', 0.25), ('conceptgraph-v1', 0.15), ('decompose-v2-nd', 0.60)), True)}
DEDUCE, BIDIR, FORWARD = 0.2, 0.3, 0.2         # deduce share; bidir share; forward share inside bidir before backward
K = 12                                         # library entries added per consolidation (AB-1/AB-2)
COMPONENTS = ('deduce', 'bidir', 'reibest')
LIVING = _engine.REPO / 'lineage' / 'rei'      # REI's living lineage (rei.life.start); engine/lineage/rei stays read-only
SOLVER_VERSION = 'rei-solver-v1'
ABSTRACTIONS = ('inline', 'named')             # how library entries are used (DEV-3): pasted bodies, or named operators
TOPK, FORGET_AFTER, RECENT = 24, 3, 1          # relevance (LIFE-2): entries offered per task; rounds unused before an entry
                                               # is archived; rounds within which an entry counts as recent
POLICIES = ('fixed', 'libshare', 'adaptive')   # time allocation across components (DEV-2)
FLOOR, PRIOR = 0.1, 5.0                        # adaptive: minimum share per component; prior strength in pseudo-solves


def language():
    """REI's language for the whole process: language v2 plus REI's extras (A3 and h_map/h_filter are added per call)."""
    st = contextlib.ExitStack()
    st.enter_context(positional.installed()); st.enter_context(installed(EXTRAS))
    return st


def ab_ctx():
    """The substrate REI's own components (deduce, bidir, library) run in: A3 + h_map/h_filter on top of language()."""
    st = contextlib.ExitStack()
    st.enter_context(installed(A3)); st.enter_context(higher_installed(HIGHER_OPS))
    return st


# The forward enumerator of the bidir stage: None = search.Enumerator (Python reference). rei.native_enum.NativeEnumerator
# is an exact native counterpart (one world, no macros; tested by native/harness); set this to select it.
BIDIR_ENUMERATOR = None
# REI-best's enumerators (macfac-v1 / conceptgraph-v1: construction.FactorialEnumerator; decompose: typed.TypedEnumerator):
# False = the engine's Python classes (reference); True = rei.native_factorial's exact native counterparts (NATIVE-2;
# tested by native/harness/factorial_equiv.py and experiments/NATIVE-2-factorial).
REIBEST_NATIVE = False
# STORE-GAP (2026-12-20): a recorded-only diagnostic hook, called as hook(candidate, recurrence, exception) when a library
# candidate fails the type filter in candidate_counts (until now silent). None (default): behaviour and charges unchanged.
LIBRARY_REJECT_HOOK = None


# NATIVE-3: the bidir stage's fit scans (first trial that fits the visible cases) in one native call per scan
# (rei.native_fitscan; exact, same charges). Default off: frozen backends keep the Python scan.
NATIVE_FITSCAN = False
# LANG-STR (rei/lang_str.py, docs/research/lang-str-design.md): strings and typed argument selectors, installed per task
# by type (text in the visible cases; a packing record). Default off.
LANG_STR = False
# CURRICULUM-2b (rei/relevant.py): learned procedures as one capped stage before REI-best. None (default): no such stage.
PROCEDURES = None


# Library entries calling solve-only operators (2026-12-23, sm0's finding): an entry kept during a solve whose stages had
# installed an operator (rei/scanz.py, rei/sm_plan.py, ...) failed with 'unknown operator' in every later solve. ON by
# default: such operators are installed for the duration of that entry's own execution only (the search's table is
# unchanged). Identical whenever no library entry calls an operator missing from the live tables.
# Off (exact replays): REI_LIB_RESTORE=0.
LIB_RESTORE = [os.environ.get('REI_LIB_RESTORE', '') != '0']


LIB_RESTORE_LOG = os.environ.get('REI_LIB_RESTORE_LOG', '')   # a directory: one line per install with such entries


def _log_restore(special):
    try:
        with open(os.path.join(LIB_RESTORE_LOG, f'lib_restore_{os.getpid()}.jsonl'), 'a', encoding='utf-8') as f:
            f.write('{"special_entries": %d}\n' % special)
    except OSError:
        pass


def _solve_only_needs(body):
    """{name: (table, spec)} for operators the body calls that the live tables lack and rei.taught knows as solve-only."""
    from rei import taught
    out = {}

    def walk(q):
        if not isinstance(q, list) or not q or not isinstance(q[0], str): return
        n = q[0]
        if n != 'input' and n not in cosmos.OPS and n not in cosmos.HIGHER and not n.startswith(('d_l', 'd_t')):
            f = taught.solve_only_spec(n)
            if f is not None: out[n] = f
        for c in q[1:]: walk(c)
    walk(body)
    return out


def _with_ops(need, fn):
    """run fn with the needed operators installed, then remove those it added"""
    added = []
    try:
        for n, (where, spec) in need.items():
            table = cosmos.HIGHER if where == 'higher' else cosmos.OPS
            if n not in table: table[n] = spec; added.append((table, n))
        return fn()
    finally:
        for table, n in added: table.pop(n, None)


def _bidir_enumerator(macros):
    """BIDIR's forward enumerator class: the native one when selected, eligible, without macros and without SEEDED-1 seeds
    (rei/seeds.py; the native enumerator has no seeding API), else exnihilo's Python Enumerator, its exact reference."""
    from rei import seeds as _seeds
    if BIDIR_ENUMERATOR is not None and not macros and not _seeds.active() and getattr(BIDIR_ENUMERATOR, 'eligible', lambda: True)():
        return BIDIR_ENUMERATOR
    return search.Enumerator


def _first_fit(trials, cases):
    if NATIVE_FITSCAN:
        from rei import native_fitscan
        p = native_fitscan.first_fit(trials, cases)
        if p is not NotImplemented:
            return p
    return next((t['program'] for t in trials if _fits(t['program'], cases)), None)


def _reibest_ctx():
    if not REIBEST_NATIVE:
        return contextlib.nullcontext()
    from rei import native_factorial
    return native_factorial.installed()


def warm_process(seconds=1.0):
    """Fill this process's engine caches before any timed work (2026-12-19). The engine keeps process-wide,
    content-addressed caches outside REI's state:
      - macfac feature vectors for every memory (`macfac._CACHE`, about 0.5 s to build for the preloaded corpus);
      - enumerator value pools;
      - lru caches.
    A new process builds them inside its first tasks' wall-clock budgets, so cold processes solve less (CTX-1:
    1 vs 3-4 of 29 at 1 s). Warming changes no result a warm process would find; it only stops budget being spent on
    cache construction. A throwaway REI solves two fixed synthetic tasks, inside exam(), that no stage can solve, so
    every stage runs. Call before entering language()."""
    xs = [[3, 1, 2, 9], [5, 4, 9, 1, 0], [7, 7, 0], [2, 8, 6, 6, 1]]
    tasks = [{'cases': [{'input': x, 'output': [hash((tuple(x), k, i)) % 97 for i in range(len(x) + k)]} for x in xs]}
             for k in (1, 2)]
    rei = Rei()
    rei.lifelong_one = False                  # warm with the path warming was written for, also when the lifelong default is
    with language(), rei.exam():              # ONE REI's loop (rei/lifelong_one.py; GATE2 diagnosis: macfac cache left empty)
        for t in tasks:
            rei.solve(t, seconds)


def _fits(p, cases):
    try:
        return native_run.fits(execute, p, cases)
    except ERR:
        return False


def within_limits(p):
    """The kernel's size/depth limits (cosmos.MAX_NODES / MAX_DEPTH). A remembered program beyond them makes REI-best's
    retrieval (macfac) raise on every later task, so it is never put into semantic memory (DEV-3 erratum)."""
    try:
        size(p); return True
    except ValueError:
        return False


def lib_name(entry):
    """A library entry's operator name: content-addressed, so the same abstraction always has the same name."""
    return 'd_l' + hashlib.sha256(dump(entry).encode()).hexdigest()[:8]


def calls(q):
    """Operator names used anywhere in a program."""
    out = {q[0]} if isinstance(q, list) and q and isinstance(q[0], str) else set()
    for c in (q[1:] if isinstance(q, list) else []):
        if isinstance(c, list):
            out |= calls(c)
    return out


def memorable(p):
    """Safe to put into semantic memory: the program AND every variant macfac-v1 encodes (semantic_memory.variants: the
    program with one unary operator before or after it, so one level deeper) stay within the kernel's limits. A memory
    whose variant exceeds them makes macfac.activate raise on every later task (DEV erratum; engine code unchanged)."""
    if not within_limits(p):
        return False
    try:
        return all(within_limits(q) for q, _ in SM.variants(p))
    except ERR:
        return False


def subtrees(q):
    yield q
    for c in q[1:]:
        if isinstance(c, list):
            yield from subtrees(c)


class Rei:
    def __init__(self, memory=True, library=True, components=COMPONENTS, profile='accelerated', lineage=None, policy='fixed',
                 persistent=False, abstraction='named', relevance=False, topk=TOPK, reibest='BESTD', retention='all',
                 activation='all', mode=None, ss_extras=None, taught=None):
        self.mode = mode
        # the DEFAULT configuration (every constructor argument at its default): only such a REI takes the lifelong
        # default of rei/defaults.py LIFELONG_ONE; research configurations keep the earlier lifelong path
        self._default_config = (memory, library, tuple(components), profile, lineage, policy, persistent, abstraction, relevance,
                                topk, reibest, retention, activation) == (True, True, tuple(COMPONENTS), 'accelerated', None,
                                                                          'fixed', False, 'named', False, TOPK, 'BESTD', 'all', 'all')
        self.taught = taught                           # P4 TEACH: None = the default (rei/defaults.py: teach_ctx), False = off
        self.ss_extras = ss_extras                     # single-shot extras ('COND', 'MULTIHYP'); None: REI_SS_EXTRAS / none                               # 'lifelong' | 'single-shot' | None (REI_PROFILE / lifelong); rei/defaults.py
        import memory_m1 as M1, teaching_m2 as M2        # engine/examples; built before language v2 is installed
        if positional.OPS.keys() & cosmos.OPS.keys():
            raise RuntimeError('construct Rei before entering rei.language() (memory corpus must be built first)')
        from rei import backend as _backend              # the default backend: native3 when available (rei/backend.py)
        _backend.apply_default()
        if policy not in POLICIES:
            raise ValueError(f'unknown policy {policy}')
        pulsar.profile(profile)
        self.memory, self.use_library, self.components, self.policy = memory, library, tuple(components), policy
        self.library, self.solutions, self.rounds = [], [], []
        self.credit = {'deduce': PRIOR * DEDUCE, 'bidir': PRIOR * BIDIR, 'reibest': PRIOR * (1 - DEDUCE - BIDIR)}
        self.persistent, self._loaded = persistent, False
        self.errors = {}
        if abstraction not in ABSTRACTIONS:
            raise ValueError(f'unknown abstraction mode {abstraction}')
        self.abstraction = abstraction
        self.relevance, self.topk = relevance, topk
        if reibest not in REIBEST:
            raise ValueError(f'unknown REI-best plan {reibest}')
        self.reibest = reibest
        self.uses, self.born, self.last_used, self.archived = {}, {}, {}, []
        from rei.admission import RETENTIONS, ACTIVATIONS
        if retention not in RETENTIONS:
            raise ValueError(f'unknown retention policy {retention}')
        if activation not in ACTIVATIONS:
            raise ValueError(f'unknown activation {activation}')
        self.retention, self.activation = retention, activation
        self.kstate, self.promoted, self.learning = {}, [], True    # knowledge tiers (rei/admission.py)
        self.probation = True          # False: candidates admitted on signals alone (frozen-pool diagnostic only)
        self.pool = []                                  # episodic tier: every solved experience (rei/admission.py)
        self.ctx = None                                 # CTX-1 contexts (rei/context.py); None = REI's default
        if persistent:
            self.lineage = Lineage(str(lineage or LIVING)); self.parent = self.lineage.head_name()
            self.g = self.lineage.load(self.parent)
            st = self.g.state['rei'].get('solver') or {}
            self.library, self.solutions = st.get('library', []), st.get('solutions', [])
            self.rounds, self.credit = st.get('rounds', []), st.get('credit', self.credit)
            self._loaded = bool(st.get('memory_loaded'))
            self.uses, self.born = st.get('uses', {}), st.get('born', {})
            self.last_used, self.archived = st.get('last_used', {}), st.get('archived', [])
            self.pool = st.get('pool', [])
            self.kstate, self.promoted = st.get('kstate', {}), st.get('promoted', [])
            if st.get('ctx'): self.ctx = st['ctx']
            if st.get('meta1_bank') is not None: self._meta1_bank = dict(st['meta1_bank'])   # META1V2 bank across restarts
            if st.get('teach') is not None:              # else TEACH would count its own installed entries as REI's
                self._teach_store, self._teach_own = st['teach']['store'], set(st['teach']['own'])
                self._teach_memories = st['teach']['memories']
        else:
            self.lineage, self.parent = None, None
            self.g = Lineage(str(lineage or _engine.LINEAGE)).fork()
        self._cc, self._les = (M1.corpus_cases(), M2.lessons()) if memory and not self._loaded else ([], [])

    def shares(self):
        """Budget shares of REI's own components (REI-best takes whatever is left).
          fixed     DEDUCE / BIDIR (DEV-1)
          libshare  0.25 / 0.50 (more time for the library-using components; hand-set)
          adaptive  learned from REI's own experience: each component's share grows with the tasks it solved for her
                    (credit starts at the fixed shares x PRIOR pseudo-solves), with a FLOOR per component"""
        if self.policy == 'fixed':
            return {'deduce': DEDUCE, 'bidir': BIDIR}
        if self.policy == 'libshare':
            return {'deduce': 0.25, 'bidir': 0.50}
        tot = sum(self.credit.values())
        return {c: FLOOR + (1 - 3 * FLOOR) * self.credit[c] / tot for c in ('deduce', 'bidir')}

    # ---- persistence -----------------------------------------------------------------------------------------------
    def commit(self, event, details=None):
        """Write REI's whole state as the next checkpoint of her living lineage (write-once; HEAD must not have moved)."""
        if not self.persistent:
            raise RuntimeError('an experimental fork has no lineage to commit to (use Rei(persistent=True))')
        self.g.state['rei']['solver'] = {'version': SOLVER_VERSION, 'library': self.library, 'solutions': self.solutions,
                                         'rounds': self.rounds, 'credit': self.credit, 'memory_loaded': self._loaded,
                                         'uses': self.uses, 'born': self.born, 'last_used': self.last_used, 'archived': self.archived,
                                         'retention': self.retention, 'pool': self.pool, 'kstate': self.kstate,
                                         'promoted': self.promoted, 'ctx': getattr(self, 'ctx', None),
                                         # solve-relevant state kept as private attributes; without it a restarted REI
                                         # solves differently (item 1c, tests/test_phase_accounting.py): META1V2's work
                                         # bank, and which library entries TEACH installed vs REI acquired herself
                                         'meta1_bank': getattr(self, '_meta1_bank', None),
                                         'teach': None if getattr(self, '_teach_store', None) is None else
                                         {'store': self._teach_store, 'own': sorted(self._teach_own),
                                          'memories': bool(getattr(self, '_teach_memories', False))}}
        self.parent = self.lineage.commit(self.g, event, details or {}, parent=self.parent)
        return self.parent

    @contextlib.contextmanager
    def exam(self):
        """Learning off, strictly: a task's result, charged work and allowance depend on the task and on REI's state before
        the exam, not on earlier exam tasks, their order or the worker count (tests/test_exam_independence.py). What a
        solve would otherwise carry to later tasks:
          - the engine's backward-witness statistics (utility counters and solution paths; the paths set the SEL-1
            ordering prior) and LIB-BOUND's use / miss counts and demotions: restored after the block;
          - META1V2's work bank: every exam task starts from an empty bank (no bonus), and REI's own bank, which goes on
            in learning, is put back afterwards;
          - the lazy memory load: done on entry and not charged, instead of charged to whichever task comes first.
        Bookkeeping (CTX stats, error counts) is kept. The witnesses were found on 2026-12-19 by a state-fingerprint test;
        bank, load and LIB-BOUND were added on 2026-12-22 (audit D6): single-shot scoreboards before that depend on
        --workers and the task order. Use ONE exam() PER TASK: tasks inside one block still influence each other."""
        import copy
        from rei import meta1, work
        if not self._loaded and self.memory:
            m = work.active()
            if m is None: self._load_memory()
            else: work._excluded(m, 'memory_load', self._load_memory, (), {})
        w = copy.deepcopy(self.g.state.get('witnesses'))
        lb = copy.deepcopy(self.ctx.get('libbound')) if self.ctx is not None else None
        banks = {k: self.__dict__.pop(k) for k in meta1.BANK_ATTRS if k in self.__dict__}
        try:
            yield self
        finally:
            if w is not None:
                self.g.state['witnesses'] = w
            if self.ctx is not None:
                if lb is None: self.ctx.pop('libbound', None)
                else: self.ctx['libbound'] = lb
            for k in meta1.BANK_ATTRS: self.__dict__.pop(k, None)
            self.__dict__.update(banks)

    def witness_stats(self):
        """REI's acquired search preferences: per-witness utility counters and recorded backward solution paths (these
        set the SEL-1 ordering prior, Genesis.witness_priors). The certified witnesses themselves are not included."""
        import copy
        ws = self.g.state['witnesses']
        return copy.deepcopy({'utility': {c: e['utility'] for c, e in ws['entries'].items()}, 'paths': ws['paths']})

    def load_witness_stats(self, stats):
        """Install acquired witness statistics (from witness_stats()) without touching anything else. The witness set
        must be identical: only statistics move."""
        import copy
        ws = self.g.state['witnesses']
        if set(stats['utility']) != set(ws['entries']):
            raise ValueError('witness sets differ: only statistics may be transferred')
        for c, u in stats['utility'].items():
            ws['entries'][c]['utility'] = copy.deepcopy(u)
        ws['paths'] = copy.deepcopy(stats['paths'])

    def observe(self, source, solved, via=None, seconds=None, task=None):
        """Record one attempt as an episode (development partition; REI never receives hidden-case verdicts). With
        `task`, an unresolved attempt also enters her study queue (rei/study.py) with the VISIBLE cases only."""
        from exnihilo.lineage import Mind
        Mind(self.g).experience('development', source, outcome={'solved_visible': bool(solved), 'via': via, 'seconds': seconds})
        if task is not None and not solved:
            from rei import study
            study.enqueue(self, {'cases': task['cases']}, source, {'mode': 'reasoning', 'seconds': seconds, 'fit': False})

    # ---- memory ----------------------------------------------------------------------------------------------------
    def _mctx(self):
        import memory_m3 as M3
        return M3.ctx(self.g)

    def _load_memory(self):
        if self._loaded or not self.memory:
            return
        with self._mctx():
            for prog, cases in self._cc:
                SM.remember(self.g, prog, cases, 'transferred', 'G3 experience corpus')
            for l in self._les:
                SM.remember(self.g, l['program'], l['examples'], 'taught', f"curriculum {l['id']}")
        self._loaded = True

    # ---- named abstractions (DEV-3) --------------------------------------------------------------------------------
    def names(self):
        return {lib_name(e): e for e in self.library} if self.abstraction == 'named' else {}

    def active(self):
        arch = set(self.archived)
        return {n: e for n, e in self.names().items() if n not in arch}

    def closure(self, chosen):
        """The chosen names plus every entry their bodies call, transitively (needed to execute them)."""
        allx = self.names(); out, todo = set(), list(chosen)
        while todo:
            n = todo.pop()
            if n in out or n not in allx: continue
            out.add(n); todo += list(calls(allx[n]) & set(allx))
        return out

    @staticmethod
    def one_step(outs, ys):
        """How close an entry's outputs are to the targets, in deduce's terms: 3 if equal; 1 if the targets follow by an
        element-wise map (consistent value -> value function), a filter (consistent keep/drop labels) or a reordering
        (same multiset); 0.5 if the targets are a slice (prefix or suffix); else 0."""
        if not all(isinstance(o, list) for o in outs) or not all(isinstance(y, list) for y in ys):
            return 0.0
        if all(dump(o) == dump(y) for o, y in zip(outs, ys)):
            return 3.0
        if all(len(o) == len(y) for o, y in zip(outs, ys)):
            f, ok = {}, True
            for o, y in zip(outs, ys):
                for a, b in zip(o, y):
                    if f.setdefault(dump(a), dump(b)) != dump(b): ok = False
            if ok: return 1.0
        if all(sorted(map(dump, o)) == sorted(map(dump, y)) for o, y in zip(outs, ys)):
            return 1.0
        lab, ok = {}, True
        for o, y in zip(outs, ys):
            j = 0
            for a in o:
                keep = j < len(y) and dump(a) == dump(y[j]); j += keep
                if lab.setdefault(dump(a), keep) != keep: ok = False
            if j < len(y): ok = False
        if ok and any(len(o) > len(y) for o, y in zip(outs, ys)): return 1.0
        if all(o[:len(y)] == y or (len(y) <= len(o) and o[len(o) - len(y):] == y) for o, y in zip(outs, ys)): return 0.5
        return 0.0

    def select(self, task, pool=None):
        """Entries offered to this solve: during a P4 TEACH activation (rei/teach.py) REI's own entries as without
        TEACH plus the gated taught ones; otherwise LIFE-2 relevance (_select_relevance)."""
        if getattr(self, '_teach_gated', None) is not None:
            from rei import teach
            return teach.select_with_teach(self, task, pool, Rei._select_relevance)
        return self._select_relevance(task, pool)

    def _select_relevance(self, task, pool=None):
        """Relevance (LIFE-2): the TOPK active entries most likely to matter for this task. Score = behaviour (how the
        entry's effect on the task's inputs resembles the task's own input -> output change: output similarity and
        macfac's transformation features, plus `one_step`: the targets are one map/filter/reorder/slice away from the
        entry's outputs) + 0.25 if used or created within RECENT rounds + 0.1 log(1 + uses)."""
        import math
        from exnihilo import macfac
        act = self.active() if pool is None else {n: e for n, e in self.names().items() if n in set(pool)}
        if len(act) <= self.topk:
            return set(act)
        xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
        ft = macfac.features(list(zip(xs, ys))); now = len(self.rounds); scored = []
        with ab_ctx(), self._named():
            for n, e in act.items():
                beh = 0.0
                try:
                    outs = native_run.run_all(execute, e, xs)
                    sim = sum(SM.similarity(o, y) for o, y in zip(outs, ys)) / len(ys)
                    beh = 0.5 * sim + 0.5 * macfac.cosine(ft, macfac.features(list(zip(xs, outs)))) + self.one_step(outs, ys)
                except ERR:
                    pass
                last = max(self.born.get(n, now), self.last_used.get(n, -1))
                score = beh + 0.25 * (now - last <= RECENT) + 0.1 * math.log1p(self.uses.get(n, 0))
                scored.append((-score, n))
        return {n for _, n in sorted(scored)[:self.topk]}

    def _named(self, only=None):
        """Install library entries as list -> list operators called by name (one node in a program, however large its
        body). Bodies may call earlier entries by name; they are resolved when executed. `only`: install just these
        names (relevance), else all. No-op in 'inline' mode."""
        st = contextlib.ExitStack(); added = []
        plib = {}
        if getattr(self, 'ctx', None) is not None:              # CTX: bodies resolve dependencies privately
            from rei import context as CX
            plib = CX.private_lib(self)
        tb = set() if only is not None else set(self.__dict__.get('_textbook_ops', ()))      # her kept solutions call these
        restore = LIB_RESTORE[0]; special = 0
        for n, e in self.names().items():
            if only is not None and n not in only:
                continue
            tb.update(_textbook.of_entry(n, e))
            if n not in cosmos.OPS:
                need = _solve_only_needs(e) if restore else {}
                if need:                                       # the body calls a solve-only operator: present for its own
                    cosmos.OPS[n] = (('list',), 'list', lambda x, e=e, need=need: _with_ops(need, lambda: execute(e, x, plib)))
                    special += 1
                else:                                          # execution only, never in the search's table
                    cosmos.OPS[n] = (('list',), 'list', lambda x, e=e: execute(e, x, plib))
                added.append(n)
        if tb: added += _textbook.install(tb)                   # textbook functions the installed entries call
        if special and LIB_RESTORE_LOG:                         # recorded only: installs holding such entries
            _log_restore(special)
        if getattr(self, 'learned_procedures', None):           # CURRICULUM-2: procedures learned from lessons
            from rei import taught
            added += taught.install(self)
        st.callback(lambda: [cosmos.OPS.pop(n, None) for n in added])
        return st

    # ---- search ----------------------------------------------------------------------------------------------------
    def _bidir(self, task, macros, seconds):
        t0 = time.perf_counter(); xs = [c['input'] for c in task['cases']]
        from rei import seeds as _seeds                  # SEEDED-1 (rei/seeds.py): level-0 seeds, off by default
        E = _bidir_enumerator(macros)
        e = E({'t': {'train': xs, 'probe': xs}}, macros); _seeds.apply(e); e.run(0.0)
        done = e.run(FORWARD * seconds)
        p = _first_fit(e.trials, task['cases'])
        if p is None and LANG_STR:                     # LANG-STR: backward step for text goals (no clock read unless active)
            from rei import lang_str
            if lang_str.active() and time.perf_counter() - t0 < seconds:
                now = time.perf_counter()
                try:
                    p = lang_str.text_backward(e, task, now + lang_str.SHARE * (t0 + seconds - now))
                except ERR:
                    p = None
                if p is not None and not _fits(p, task['cases']):
                    p = None
        if p is None and self.g.witness_ids('active') and time.perf_counter() - t0 < seconds:
            try:
                p, _ = self.g._backward_in(task, e, t0 + seconds, None, 'sel1gi')
            except ERR:
                p = None
        if p is None and time.perf_counter() - t0 < seconds:
            n = len(e.trials); e.run(max(0.0, seconds - (time.perf_counter() - t0)), start=done + 1)
            p = _first_fit(e.trials[n:], task['cases'])
        return p

    def solve(self, task, seconds):
        """The first program that fits the visible cases, within `seconds` of wall time. Returns
        {'program', 'via', 'ok'}: ok(cases) checks the program in the context it was found in. The mode's profile
        (rei/defaults.py: single-shot mechanisms, or nothing for lifelong / legacy) is active for exactly this solve."""
        if _types1.SWITCH[0] and not self.__dict__.get('_types_inside'):     # TYPES-1: raw values of new kinds; None = this task as it is
            d = _types1.enter(task)
            if d is not None: return _types1.solve(self, d, seconds)
        if not self.__dict__.get('_one_inside') and _defaults.lifelong_one(self):    # lifelong default = ONE REI's loop
            from rei import lifelong_one
            return lifelong_one.solve(self, task, seconds)
        with _defaults.textbook_ctx(self, task, seconds) as book, _scheduler.solve_scope(seconds, task, self), _defaults.teach_ctx(self, task), _defaults.peer_ctx(self), _defaults.solve_ctx(self, task) as mode:   # scheduler: S0 and the record (no effect); TEACH outside the profile, as measured
            r = self._solve_in_mode(task, book.pay(seconds))
            if isinstance(r, dict): _scheduler.note_source(r.get('via'))
        if mode == 'single-shot' and isinstance(r, dict) and callable(r.get('ok')):
            ok = r['ok']

            def ok_in_profile(cases, _ok=ok):           # e.g. deduce programs with CONST-1 literals exist only in the profile
                from rei import const1
                with _defaults.solve_ctx(self, task), const1.literals_installed(const1.literals_in(r.get('program'))):
                    return _ok(cases)
            r = dict(r, ok=ok_in_profile)
        return book.finish(r)                                # rei/textbook.py: r itself unless the textbook gave the answer

    def _solve_in_mode(self, task, seconds):
        if LANG_STR and not getattr(self, '_lang_str_inside', False):
            from rei import lang_str
            return lang_str.solve(self, task, seconds)
        if getattr(self, 'ctx', None) is not None:
            return self._solve_ctx(task, seconds)
        offer = None
        if self.abstraction == 'named' and self.use_library and (self.retention in ('admit', 'admit+canon') or self.activation != 'all'):
            from rei import admission
            offer = self.closure(admission.activation(self, task))   # admission and activation are separate decisions
        elif self.relevance and self.abstraction == 'named' and self.use_library:
            offer = self.closure(self.select(task))
        elif self.archived and self.abstraction == 'named':
            offer = self.closure(set(self.active()))     # quarantined entries are never offered to search
        with self._named(offer):
            r = self._solve(task, seconds, offer)
        ok = r['ok']

        def ok_named(cases):
            with self._named():
                return ok(cases)
        return dict(r, ok=ok_named)

    def _solve_ctx(self, task, seconds):
        """CTX-1 (rei/context.py): recall a fitting memory first; otherwise search with the context's working vocabulary
        plus bounded temporary activation; dependencies stay private throughout."""
        from rei import context as CX
        from rei.solver import ab_ctx as _ab
        t0 = time.perf_counter(); task = {'cases': task['cases']}
        exact, ranked, rs = CX.recall(self, task)
        offer = CX.working(self); acts = CX.activation_set(self, task, ranked)
        w_exec = set(offer) | {d for n in offer for d in CX.deps_of(self, [n, list(IDENT)])}
        stat = dict(rs, W_search=len(offer) + len(acts), W_exec=len(w_exec) + sum(len(e['deps']) + 1 for e in acts), recalled=exact is not None,
                    vocab=len(offer), activated=[e['id'] for e in acts], session=self.ctx['session'])
        self.ctx['stats'].append(stat)
        if exact is not None:
            p, deps = exact['program'], exact['deps']

            def ok_recall(cases):
                with _ab():
                    try: return all(dump(CX.run(self, p, c['input'], deps)) == dump(c['output']) for c in cases)
                    except ERR: return False
            return {'program': p, 'via': 'recall', 'ok': ok_recall}
        left = max(0.0, seconds - (time.perf_counter() - t0))
        if CX.LIB_BOUND is not None:                 # LIB-BOUND (rei/libbound.py): bounded active vocabulary + incumbent reserve
            from rei import libbound
            return libbound.solve(self, task, left, offer, acts, ranked, stat)
        with self._named(offer), CX.activated(self, acts) as act_names:
            self._last_offer = set(offer) | set(act_names)
            r = self._solve(task, left, self._last_offer)
        ok = r['ok']

        def ok_ctx(cases):
            with self._named(), CX.activated(self, acts):
                return ok(cases)
        return dict(r, ok=ok_ctx)

    def _solve(self, task, seconds, offer=None):
        from rei import deduce as D
        self._load_memory()
        t0 = time.perf_counter(); task = {'cases': task['cases']}
        lib = list(self.library) if self.use_library else []
        if self.abstraction == 'named':              # steps are calls by name; the enumerator sees them as operators
            lib = [[n, list(IDENT)] for n in self.names() if offer is None or n in offer] if self.use_library else []
        if getattr(self, 'ctx', None) is not None:   # CTX: exactly the searchable set (vocabulary + activated memories)
            lib = [[n, list(IDENT)] for n in sorted(offer or [])]
        _scheduler.note_knowledge(self, offer, lib)  # records only (rei/scheduler.py)
        if _portfolio.PORTFOLIO != '0':              # PARALLEL-B (rei/portfolio.py): the stages as a single-task portfolio
            how = _portfolio.executor()
            if how is not None:
                return _portfolio.solve(self, task, seconds, lib, how, offer)
        left = lambda: seconds - (time.perf_counter() - t0)
        if not _scheduler.SPECIALISTS:
            return self._stages(task, seconds, lib, left)
        first = _scheduler.first_baseline()          # specialists after the solve's own baseline only (not MH2's re-runs)
        r = _scheduler.bounded(lambda: self._stages(task, seconds, lib, left))   # the baseline leaves the reserve
        if (r is not None and r.get('program') is not None) or not first:
            return r if r is not None else {'program': None, 'via': None, 'ok': lambda cases: False}
        r = _scheduler.run_post(self, task, lib, offer, left)   # specialists after ordinary reasoning fails
        return r if r is not None else {'program': None, 'via': None, 'ok': lambda cases: False}

    def _stages(self, task, seconds, lib, left):
        """the baseline stages in order (deduce, bidir, REI-best's plan), each with today's cap"""
        from rei import deduce as D
        own = [c for c in self.components if c in ('deduce', 'bidir')]
        shares = self.shares()
        for comp in own:
            share = shares[comp]
            cap = left() if comp == self.components[-1] else min(left(), share * seconds)
            today = cap
            if comp == self.components[-1] and _scheduler.SPECIALISTS:
                cap -= _scheduler.tail_reserve()       # the tail leaves the specialists' explicit reallocation
            _scheduler.note_cap(comp, share, today, cap)
            if cap <= 0:
                break
            with ab_ctx():
                try:
                    macros = [] if self.abstraction == 'named' else [('list', b) for b in lib]
                    p = D.deduce(task, lib, cap) if comp == 'deduce' else self._bidir(task, macros, cap)
                except ERR:
                    p = None
                if p is not None and _fits(p, task['cases']):
                    return {'program': p, 'via': comp, 'ok': self._ok_own(p)}
        if PROCEDURES is not None and getattr(self, 'learned_procedures', None) and {'deduce', 'bidir', 'reibest'} <= set(self.components):
            before = left()                                    # CURRICULUM-2b (rei/relevant.py): learned procedures, once per
            r = PROCEDURES(self, task) if before > 0 else None   # solve; the plan below keeps the schedule it would have had
            if r is not None: return r
            real_left, spent = left, before - left(); left = lambda: real_left() + spent  # noqa: E731
        if 'reibest' in self.components and left() > 0:
            plan, fix = REIBEST[self.reibest]
            try:
                if fix:
                    from rei.decompose2_patch import patched
                    with patched(), _reibest_ctx():
                        r = reasoning.solve(self.g, task, left(), plan=plan)
                else:
                    with _reibest_ctx():
                        r = reasoning.solve(self.g, task, left(), plan=plan)
            except ERR as e:                                   # fail soft: count it, keep the stream alive
                self.errors[type(e).__name__] = self.errors.get(type(e).__name__, 0) + 1
                r = {'program': None}
            if r['program'] is not None:
                peer = r['peer']; g = self.g; p = r['program']
                return {'program': p, 'via': peer, 'ok': lambda cases: reasoning.fits(peer, g, p, cases)}
        return {'program': None, 'via': None, 'ok': lambda cases: False}

    @staticmethod
    def _ok_own(p):
        def ok(cases):
            with ab_ctx():
                return _fits(p, cases)
        return ok

    # ---- learning --------------------------------------------------------------------------------------------------
    def learn(self, task, program, via=None, source='experience'):
        """Remember a solution REI found herself (visible cases only): semantic memory now, library material later."""
        if program is None:
            return
        if _types1.SWITCH[0] and not self.__dict__.get('_types_inside'):
            d = _types1.enter(task)
            if d is not None: return _types1.learn(self, d, program, via=via, source=source)
        if _defaults.lifelong_one(self):                 # lifelong default = ONE REI's loop: the Learner keeps it
            from rei import lifelong_one
            return lifelong_one.learn(self, task, program)
        self.note_textbook(program)
        self.pool.append({'cases': [{'input': c['input'], 'output': c['output']} for c in task['cases']],
                          'program': program, 'via': via, 'source': source})
        if getattr(self, 'ctx', None) is not None:              # CTX: procedural store, not the engine's memory
            from rei import context as CX
            self.solutions.append(program); self.ctx['solutions_of'].setdefault(self.ctx['key'], []).append(program)
            for n in self.closure(calls(program) & set(self.names())):
                self.uses[n] = self.uses.get(n, 0) + 1
            CX.store(self, task, program, via, source)
            return
        if self.retention == 'episodic':
            return                                       # remembered as experience only; nothing reaches the solver
        if self.retention != 'procedural':
            self.solutions.append(program)
        self.credit[via if via in ('deduce', 'bidir') else 'reibest'] += 1
        for n in self.closure(calls(program) & set(self.names())):     # usage: what this solution called, transitively
            self.uses[n] = self.uses.get(n, 0) + 1; self.last_used[n] = len(self.rounds)
        if LANG_STR:
            from rei import lang_str
            if lang_str.uses_layer(program):       # the layer is absent on later integer tasks (design 2.8)
                lang_str.STATS['memory_skipped'] += 1
                return
        if _textbook.operators(program):                 # as above: its operators are absent from later solves
            return
        if self.memory and memorable(program):
            self._load_memory()
            with self._named(), self._mctx():
                SM.remember(self.g, program, task['cases'], 'acquired', source)

    def note_textbook(self, program):
        """a kept solution: the textbook functions it calls stay installed wherever her whole library is (_named)"""
        used = _textbook.operators(program)
        if used: self._textbook_ops = set(self.__dict__.get('_textbook_ops', ())) | used

    def candidates(self, programs):
        return [q for q, _ in self.candidate_counts(programs)]

    def candidate_counts(self, programs):
        """Library candidates with their recurrence (number of distinct solutions containing them), ranked by
        count x (size - 1) as before."""
        counts = {}; names = self.names()
        bare = {dump([n, list(IDENT)]) for n in names}           # a lone call of an existing entry is not new
        with self._named():
            for p in programs:
                for q in {dump(x): x for x in subtrees(p) if x != IDENT and dump(x) not in bare and within_limits(x)
                          and size(x) >= 3 and not redundant(x)}.values():
                    counts.setdefault(dump(q), [q, 0])[1] += 1
        out = []
        with ab_ctx(), self._named():
            for q, c in sorted(counts.values(), key=lambda x: (-x[1] * (size(x[0]) - 1), dump(x[0]))):
                try:
                    if infer(q, 'list', {}) == 'list':
                        out.append((q, c))
                except ERR as e:
                    if LIBRARY_REJECT_HOOK is not None:   # recorded-only diagnostic (STORE-GAP); None: no effect
                        LIBRARY_REJECT_HOOK(q, c, e)
        return out

    def consolidate(self, k=K):
        """Grow the library from everything solved so far (recursive: new entries may contain earlier ones).
        Under retention 'admit' / 'admit+canon' the admission rules of rei/admission.py decide instead."""
        if not self.__dict__.get('_one_cons') and _defaults.lifelong_one(self):     # lifelong default = ONE REI's loop
            from rei import lifelong_one
            return lifelong_one.consolidate(self)
        if not self.use_library or self.retention in ('episodic', 'procedural'):
            return []
        if getattr(self, 'ctx', None) is not None:              # CTX: learn from this context; no probation
            c = self.ctx
            progs = self.solutions if c['vocab'] == 'all' else c['solutions_of'].get(c['key'], [])
            have = {dump(b) for b in self.library}; vocab = c['vocab_of'].setdefault(c['key'], [])
            from rei import context as _CX
            if _CX.CONSOLIDATE_MEM:                              # CONSOLIDATE-MEM: candidates may call stored memories
                mems = _CX.memory_deps(self, progs)              # registered as PRIVATE dependencies (never searchable)
                with _CX.activated(self, mems):
                    top = _CX.bound_memory_candidates(self, self.candidates(progs), k)
            else:
                top = self.candidates(progs)[:k]
            new = [q for q in top if dump(q) not in have]
            self.library += new
            for e in self.library: c['registry'][lib_name(e)] = e
            for q in top:
                if lib_name(q) not in vocab: vocab.append(lib_name(q))
            self.rounds.append({'added': len(new), 'vocab': len(vocab), 'library': len(self.library)})
            return new
        if self.retention in ('admit', 'admit+canon'):
            from rei import admission
            entered = admission.consolidate(self)
            tiers = {t: len(admission.names_in(self, t)) for t in ('probation', 'concept', 'quarantine')}
            self.rounds.append({'entered probation': len(entered), **tiers, 'promoted so far': len(self.promoted)})
            return entered
        have = {dump(b) for b in self.library}
        cands = self.candidates(self.solutions)
        if self.relevance and self.archived:          # revival: an archived entry that recurs in REI's solutions returns
            back = {lib_name(c) for c in cands[:2 * k] if dump(c) in have} & set(self.archived)
            self.archived = [n for n in self.archived if n not in back]
        new = [c for c in cands if dump(c) not in have][:k]
        keys = set(have); earlier = set(self.names())
        built = sum(any(dump(s) in keys for s in list(subtrees(e))[1:]) or bool(calls(e) & earlier) for e in new)
        self.library += new; self.rounds.append({'added': len(new), 'built on earlier': built})
        now = len(self.rounds)
        for e in new:
            self.born.setdefault(lib_name(e), now)
        if self.relevance:                            # forgetting: archive entries unused for FORGET_AFTER rounds
            for n in list(self.active()):
                self.born.setdefault(n, now)
                if self.uses.get(n, 0) == 0 and now - self.born[n] >= FORGET_AFTER:
                    self.archived.append(n)
            self.rounds[-1]['archived total'] = len(self.archived)
        return new


# Defaults (2026-12-20, owner decision): rei/defaults.py installs the measured winners; REI_LEGACY_DEFAULTS=1 restores the
# earlier defaults. Applied at import so every Rei() and every stage reads them. (Independent of rei/backend.py's switches.)
from rei import defaults as _defaults, types1 as _types1  # noqa: E402  (types1: the TYPES-1 front door; off: REI_TYPES=0)
_defaults.apply()
from rei import textbook as _textbook  # noqa: E402
from rei import backend as _backend  # noqa: E402
_backend.snapshot_pristine()        # pristine switch values, before any runner changes them
from rei import portfolio as _portfolio  # noqa: E402,F401  (PARALLEL-B single-task portfolio; off unless REI_PORTFOLIO)
from rei import scheduler as _scheduler  # noqa: E402  (P2+P4 shared reasoning scheduler; no specialist unless REI_SPECIALISTS)
from exnihilo import reasoning as _reasoning  # noqa: E402
_reasoning.TAIL_RESERVE[0] = _scheduler.tail_reserve
from rei import graph_cache as _graph_cache  # noqa: E402,F401  (PEER-METER arm B: rei/defaults.py PEER_SHARE_DEFAULT)
_scheduler.install_from_env()

# LIB-BOUND (rei/libbound.py, lifelong / CTX only): REI_LIB_BOUND=1 (or structural=1) sets rei.context.LIB_BOUND in
# every process that imports the solver (spawned workers inherit it); never under the legacy switch.
if __import__('os').environ.get('REI_LIB_BOUND', '') not in ('', '0') and not _defaults.LEGACY:
    from rei import context as _CXlb, libbound as _LB  # noqa: E402
    _CXlb.LIB_BOUND = _LB.Config(structural='structural=1' in __import__('os').environ['REI_LIB_BOUND'])
