"""OBSERVATORY-1 P0: an opt-in event interface that makes REI's actual reasoning inspectable.

    from rei import observe
    with observe.recording('DETAILED', path='trace.jsonl'):      # OFF (default) / SUMMARY / DETAILED / DEEP
        rei.solve(task, 10.0)
    observe.EVENTS                                               # the events of the last recording (also in the file)

Schema `rei-observe-v1` (one JSON object per line):
    schema, episode (one outermost Rei.solve), event (id, unique in the recording), order (logical order in the
    episode), kind (KINDS), parent (enclosing event id: the episode's TASK_RECEIVED or an open STRATEGY_STARTED), deps
    (event ids this event depends on), mechanism (module / stage), source (route, peer, MH2 source), inputs, outputs,
    rule (the decision rule applied, when the event is a decision), work_units (meter units since the episode began,
    when a work meter is active; read, never charged), wall_s (optional real seconds since the episode began),
    provenance (versions: schema, feature / model / registry versions where relevant).
Levels:
    SUMMARY   episode, strategies (start / finish with work), selection, verification, knowledge acquired / reused /
              archived
    DETAILED  + memory retrieval / activation, hypotheses created / rejected / grouped, probe counts, disagreement,
              neural inference scores with named input features
    DEEP      + probe inputs, normalized features and every layer's pre-activations and activations (P2), group
              behaviors (truncated)
Nothing per native candidate is ever logged: enumerators are summarized by counters already kept (generated, levels).
Buffers are bounded (MAX_EVENTS per episode; the rest counted in the episode's EPISODE_TRUNCATED note).

Hard guarantees (tests/test_observe.py):
  * tracing never changes a work-budget decision, charge or acquisition: the recorder only wraps existing functions,
    passes arguments and results through unchanged, never executes a program, never reads the charged clock
    (solver.time) and reads the meter with Meter.units() (pure);
  * hidden evaluation material is never visible: REI's solve receives visible cases only; the recorder records only
    what REI itself computed, and a recording refuses to start if a task carries a key other than 'cases' / 'types' /
    'packing' when it reaches Rei.solve.
Wall overhead is measured separately (experiments/OBSERVATORY/overhead.py).

Failure profiler additions (experiments/FAILURE-PROFILER/PLAN.md): search stages (deduce, bidir, const1, compose1, the
peers) end with search statistics (_search_stats: stop reason, meter counter deltas, levels, new behaviours, size reached,
partial matches from the enumerators' own behaviour keys); TASK_RECEIVED carries a visible-only signature; the library
offer is a MEMORY_RETRIEVED event (the library itself once per distinct digest per recording). All read-only.

Existing records are extended, not duplicated: the scheduler's stage caps (scheduler.note_cap), MH2's candidate /
group / selection functions and record, the verifier's CAPTURE hook, the work meter, and Rei.learn / consolidate.
"""
from __future__ import annotations

import contextlib
import hashlib
import itertools
import json
from pathlib import Path
import time as _time

SCHEMA = 'rei-observe-v1'
LEVELS = {'OFF': 0, 'SUMMARY': 1, 'DETAILED': 2, 'DEEP': 3}
KINDS = ('TASK_RECEIVED', 'MEMORY_RETRIEVED', 'MEMORY_ACTIVATED', 'STRATEGY_STARTED', 'STRATEGY_FINISHED',
         'HYPOTHESIS_CREATED', 'HYPOTHESIS_REJECTED', 'HYPOTHESIS_GROUPED', 'PROBE_GENERATED', 'HYPOTHESES_DISAGREE',
         'NEURAL_INFERENCE', 'CANDIDATE_SELECTED', 'SOLUTION_VERIFIED', 'KNOWLEDGE_ACQUIRED', 'KNOWLEDGE_REUSED',
         'KNOWLEDGE_ARCHIVED', 'PREDICTION_FAILED', 'MODEL_REVISED', 'EPISODE_TRUNCATED')
# minimum level per kind
KIND_LEVEL = {'TASK_RECEIVED': 1, 'STRATEGY_STARTED': 1, 'STRATEGY_FINISHED': 1, 'CANDIDATE_SELECTED': 1,
              'SOLUTION_VERIFIED': 1, 'KNOWLEDGE_ACQUIRED': 1, 'KNOWLEDGE_REUSED': 1, 'KNOWLEDGE_ARCHIVED': 1,
              'PREDICTION_FAILED': 1, 'MODEL_REVISED': 1, 'EPISODE_TRUNCATED': 1,
              'MEMORY_RETRIEVED': 2, 'MEMORY_ACTIVATED': 2, 'HYPOTHESIS_CREATED': 2, 'HYPOTHESIS_REJECTED': 2,
              'HYPOTHESIS_GROUPED': 2, 'PROBE_GENERATED': 2, 'HYPOTHESES_DISAGREE': 2, 'NEURAL_INFERENCE': 2}
MAX_EVENTS = 4000
MAX_STR = 400
MAX_NAMES = 300            # offered library names listed per solve (the rest counted)
MAX_LIBRARY = 2000         # library names listed per distinct library (names are content-addressed, 11 characters)
VISIBLE_KEYS = ('cases', 'types', 'packing')
STEP_PROBE = None           # WHY-MISSED: f(stage, frame) at the end of each search stage; None: nothing runs
EVENTS = []                 # the current / last recording's events
TAG = [None]                # an optional label for the next episode (a harness's task id; never task content)
_ST = {'level': 0, 'episode': None, 'seq': 0, 'order': 0, 'stack': [], 't0': 0.0, 'u0': 0, 'count': 0, 'dropped': 0,
       'fh': None, 'depth': 0, 'ep_n': 0, 'cap': {}, 'enums': [], 'libs': set(), 'lib_bodies': set()}


def _after_fork_in_child():
    """A forked child (rei/portfolio.py's members) inherits the recorder: it must not write into the parent's file
    (its events would bypass the parent's EVENTS and interleave with the parent's writes), so a child stops recording.
    The parent records the portfolio itself as one strategy (members, executor, winner)."""
    _ST['fh'] = None; _ST['level'] = 0; _ST['episode'] = None; _ST['stack'] = []
    EVENTS.clear()


def _before_fork():
    """Flush the trace file before any fork: a child inherits the file object's unflushed buffer and would write the
    parent's pending lines a second time when it flushes or exits (Verda run 1: 247 file lines for 119 events)."""
    if _ST['fh'] is not None:
        _ST['fh'].flush()


try:
    import os as _os
    _os.register_at_fork(before=_before_fork, after_in_child=_after_fork_in_child)
except (ImportError, AttributeError):               # no fork on this platform (Windows): nothing to protect
    pass


def level():
    return _ST['level']


def on(kind='TASK_RECEIVED'):
    return _ST['level'] >= KIND_LEVEL.get(kind, 1) and _ST['episode'] is not None


def _short(v):
    try:
        s = json.dumps(v, separators=(',', ':'), sort_keys=True, default=str)
    except (TypeError, ValueError):
        s = repr(v)
    return s if len(s) <= MAX_STR else s[:MAX_STR] + '...'


def _units():
    from rei import work
    m = work.active()
    return None if m is None else m.units() - _ST['u0']


def emit(kind, mechanism, source=None, inputs=None, outputs=None, rule=None, deps=None, provenance=None, parent=None):
    """Record one event (no-op unless a recording at a sufficient level is open). Returns the event id or None."""
    if not on(kind):
        return None
    if _ST['count'] >= MAX_EVENTS:
        _ST['dropped'] += 1
        return None
    _ST['seq'] += 1; _ST['order'] += 1; _ST['count'] += 1
    ev = {'schema': SCHEMA, 'episode': _ST['episode'], 'event': _ST['seq'], 'order': _ST['order'], 'kind': kind,
          'parent': parent if parent is not None else (_ST['stack'][-1] if _ST['stack'] else None), 'deps': list(deps or []),
          'mechanism': mechanism, 'source': source, 'inputs': inputs or {}, 'outputs': outputs or {}, 'rule': rule,
          'work_units': _units(), 'wall_s': round(_time.perf_counter() - _ST['t0'], 6), 'provenance': provenance or {}}
    EVENTS.append(ev)
    if _ST['fh'] is not None:
        _ST['fh'].write(json.dumps(ev, separators=(',', ':'), default=str) + '\n')
    return ev['event']


@contextlib.contextmanager
def scope(kind_start, kind_end, mechanism, source=None, inputs=None, stats=False, cases=None):
    """A STRATEGY_STARTED / STRATEGY_FINISHED pair; events inside get it as parent. stats=True (search stages) adds the
    search statistics to STRATEGY_FINISHED (_search_stats): why it stopped, how far it got, what it generated."""
    eid = emit(kind_start, mechanism, source, inputs)
    if eid is not None:
        _ST['stack'].append(eid)
    out = {}
    snap = None
    if eid is not None and stats:
        snap = (_counters(), _units(), (inputs or {}).get('seconds'), cases)
        _ST['enums'].append({'objs': [], 'ids': set(), 'skip': set(), 'done': {}, 'depth': None, 'cases': cases})
    ok = False
    try:
        yield out
        ok = True
    finally:
        if eid is not None:
            _ST['stack'].pop()
            if snap is not None:
                fr = _ST['enums'].pop()
                if STEP_PROBE is not None:                 # WHY-MISSED (rei/whymissed.py): reads what the stage kept
                    try:
                        STEP_PROBE(source, fr)
                    except Exception:  # noqa: BLE001
                        out['probe_error'] = True
                try:
                    out.update(_search_stats(snap, fr, out.get('found'), ok))
                except Exception:  # noqa: BLE001  (a recorder failure never changes the run)
                    out['stats_error'] = True
            emit(kind_end, mechanism, source, outputs=out, deps=[eid])


# ---- search statistics (failure profiler): read-only, no execution, never charged ------------------------------------
STAT_COUNTERS = ('generated', 'executed', 'executions', 'visits_logical')
PARTIAL_CAP = 20000        # behaviour keys compared per enumerator for the partial-solution count (the rest unread)


def _counters():
    from rei import work
    m = work.active()
    return None if m is None else {k: m.c.get(k, 0) for k in STAT_COUNTERS}


def _register(fr, e):
    if id(e) not in fr['ids'] and id(e) not in fr['skip'] and type(e).__name__ != '_CappedMini':   # pool builds are not the stage's search
        fr['ids'].add(id(e)); fr['objs'].append(e)


def _enum_wrappers():
    """Registration of the enumerators a search stage runs (installed with the other wrappers, only while recording):
    each wrapper notes the instance in the innermost open stats scope and passes arguments, results and exceptions
    through unchanged. Nothing is written into the enumerator (the native REI-best wrapper forbids it)."""
    from exnihilo import search, schedule
    out = []

    def py_method(real, capture_done):
        def m(self, *a, **k):
            fr = _ST['enums'][-1] if _ST['enums'] else None
            if fr is not None:
                _register(fr, self)
            r = real(self, *a, **k)
            if fr is not None and capture_done and isinstance(r, int):
                fr['done'][id(self)] = max(r, fr['done'].get(id(self), -1))
            return r
        return m

    def native_wrapper_method(real):
        def m(self, *a, **k):
            fr = _ST['enums'][-1] if _ST['enums'] else None
            if fr is not None:
                _register(fr, self); fr['skip'].add(id(self.__dict__['_py']))   # its Python delegate is the same search
            return real(self, *a, **k)
        return m

    out.append((search.Enumerator, 'run', lambda real: py_method(real, True)))
    out.append((schedule.ResumableEnumerator, 'slice', lambda real: py_method(real, False)))
    out.append((search.Enumerator, '_try', _try_wrapper))
    try:
        from rei import native_enum, native_factorial
    except ImportError:                                # native core not built: only Python enumerators exist
        return out
    out.append((native_enum.NativeEnumerator, 'run', lambda real: py_method(real, True)))
    out.append((native_factorial._Native, 'run', native_wrapper_method))
    out.append((native_factorial._Native, 'slice', native_wrapper_method))
    return out


# ---- TRACE-LOOP per-candidate counts (DETAILED; read-only, never charged, never read by the solver) -------------------
COMMUTATIVE = None          # operators whose argument swap gives the same value and error on every accepted kind (tools)


def _commutative():
    global COMMUTATIVE
    if COMMUTATIVE is None:
        try:
            p = Path(__file__).resolve().parents[1] / 'tools' / 'commutative_ops.json'
            COMMUTATIVE = frozenset(json.loads(p.read_text(encoding='utf-8'))['commutative'])
        except Exception:  # noqa: BLE001  (no list: no operator is treated as commutative)
            COMMUTATIVE = frozenset()
    return COMMUTATIVE


def canon(q):
    """Canonical serialization: arguments of a commutative operator in sorted order, recursively. Nothing learned."""
    from exnihilo.cosmos import dump
    if not (isinstance(q, list) and q and isinstance(q[0], str)):
        return dump(q)
    kids = [canon(c) for c in q[1:]]
    if q[0] in _commutative() and len(kids) == 2:
        kids.sort()
    return '[' + json.dumps(q[0]) + ''.join(',' + k for k in kids) + ']'


def _try_wrapper(real):
    """Per executed candidate of a Python enumerator inside a stats scope: was it a repeat of a kept behaviour, and if
    so, could a fixed rule (redundant(), or the canonical form of a program already generated here) have dropped it
    before execution; which library names it called; whether it is the first behaviour equal to the visible outputs.
    Candidates pruned before execution today are never counted (they return before the enumerator's counter moves)."""
    def _try(self, r, q, lvl):
        fr = _ST['enums'][-1] if (_ST['enums'] and _ST['level'] >= 2) else None
        if fr is None or id(self) not in fr['ids']:            # only the stage's own registered search (no pool builds)
            return real(self, r, q, lvl)
        c = fr.get('cand')
        if c is None:
            c = fr['cand'] = {'idx': 0, 'executed': 0, 'repeats': 0, 'prunable': 0, 'tried': set(), 'fit': None,
                              'canon': {}, 'tsig': {}}
        c['idx'] += 1; idx = c['idx']
        try:
            n0 = self.n; s0 = len(self.seen.get(r, ())); t0 = len(self.trials)
        except Exception:  # noqa: BLE001
            return real(self, r, q, lvl)
        out = real(self, r, q, lvl)
        try:
            if self.n > n0:
                c['executed'] += 1
                cs = c['canon'].setdefault(id(self), set()); k = canon(q)
                if len(self.seen.get(r, ())) == s0:
                    c['repeats'] += 1
                    from exnihilo.cosmos import redundant
                    if k in cs or redundant(q):
                        c['prunable'] += 1
                cs.add(k)
                ln = _ST.get('lib_names')
                if ln:
                    from rei.solver import calls
                    c['tried'] |= calls(q) & ln
                if len(self.trials) > t0 and c['fit'] is None and fr.get('cases'):
                    ts = c['tsig'].get(id(self))
                    if ts is None:
                        ts = c['tsig'][id(self)] = _target_sig(self, r, fr['cases'])
                    if ts and self.trials[-1].get('signature') == ts:
                        c['fit'] = idx
        except Exception:  # noqa: BLE001  (a recorder failure never changes the run)
            pass
        return out
    return _try


def _target_sig(e, r, cases):
    """sha256 of the serialized visible outputs on the enumerator's own training inputs ('' if it does not cover them)."""
    import hashlib
    from exnihilo.cosmos import dump
    want = {}
    for c in cases:
        want.setdefault(dump(c['input']), c['output'])
    try:
        ys = [want[dump(x)] for x in e.worlds[r]['train']]
    except Exception:  # noqa: BLE001
        return ''
    return hashlib.sha256(dump(ys).encode()).hexdigest()


def _cand_stats(fr, ok):
    c = fr.get('cand')
    if not c:
        return {}
    st = {'rep_executed': c['executed'], 'rep_repeats': c['repeats'], 'rep_prunable': c['prunable'],
          'lib_tried': len(c['tried']), 'lib_tried_names': sorted(c['tried'])[:MAX_NAMES]}
    if c['fit'] is not None:
        st['fit_kept_at'] = 'crossing' if (not ok and c['fit'] == c['idx']) else 'before'
    return st


def _mask_pair_covers(traces):
    """Do two kept behaviours' fit masks together cover every visible case (a two-way split could fit)? None if no
    traced enumerator."""
    if not traces:
        return None
    for t in traces:
        full = (1 << t['n_cases']) - 1; ms = list((t.get('masks') or {}).keys())
        if full in ms:
            return True
        for i in range(len(ms)):
            for j in range(i + 1, len(ms)):
                if ms[i] | ms[j] == full:
                    return True
    return False


def _enum_state(e, done_seen, want_keys=False):
    """(level completed, level reached, distinct behaviours kept, size of the last kept behaviour, trace or None) of one
    enumerator, from state it already keeps (Python, native bidir, native REI-best wrappers alike)."""
    from exnihilo.cosmos import size
    done = cur = new = last = None
    trace = keys = train = None
    d = e.__dict__
    if type(e).__name__ == 'NativeEnumerator':
        done = done_seen; cur = None if done is None else done + 1
        ne = d.get('_ne')
        if ne is not None:
            new = len(ne.trial_flags())
            if new:
                last = next(iter(ne.trials_since(new - 1)), None)
    elif d.get('_mode') == 'native' and d.get('_ne') is not None:          # rei.native_factorial wrapper, native search
        ne = d['_ne']
        done, cur, new = ne.done, ne.cur, ne.n_trials()
        if new:
            last = next((t[1] for t in ne.trials(new - 1)), None)
            if want_keys:
                keys = [t[4] for t in ne.trials(max(0, new - PARTIAL_CAP))]
        train = _train(d['_py'])
        try:
            trace = e._n_trace
        except AttributeError:
            trace = None
    else:
        py = d.get('_py', e)                                              # Python enumerator (or a wrapper on its Python path)
        pd = py.__dict__
        done = pd.get('done', done_seen); cur = pd.get('cur')
        if cur is None and done is not None:
            cur = done + 1
        tr = pd.get('trials') or []
        new = len(tr)
        last = tr[-1]['program'] if tr else None
        trace = pd.get('trace')
        seen = pd.get('seen')
        if want_keys and isinstance(seen, dict) and len(seen) == 1:
            keys = list(itertools.islice(next(iter(seen.values())), PARTIAL_CAP))
        train = _train(py)
    try:
        last = size(last) if last is not None else None
    except Exception:  # noqa: BLE001
        last = None
    return done, cur, new, last, trace, keys, train


def _train(py):
    w = getattr(py, 'worlds', None)
    if isinstance(w, dict) and len(w) == 1:
        return next(iter(w.values())).get('train')
    return None


def _partial(keys, train, cases):
    """(most visible cases any kept behaviour matched, cases compared, behaviours matching every visible case). Keys are
    the enumerator's own behaviour keys (outputs on its visible training inputs); nothing is executed."""
    from exnihilo.cosmos import dump
    want = {}
    for c in cases:
        want.setdefault(dump(c['input']), dump(c['output']))
    tgt = [want.get(dump(x)) for x in train]
    n = sum(t is not None for t in tgt)
    best = full = 0
    for k in keys:
        try:
            outs = json.loads(k)
        except (TypeError, ValueError):
            continue
        if not isinstance(outs, list) or len(outs) != len(tgt):
            continue
        m = sum(t is not None and dump(o) == t for o, t in zip(outs, tgt))
        best = max(best, m); full += m == n
    return best, n, full


def _search_stats(snap, fr, found, ok):
    c0, u0, secs, cases = snap
    enums = fr['objs']
    c1 = _counters()
    spent = None if u0 is None or _units() is None else _units() - u0
    st = {}
    if c0 is not None and c1 is not None:
        st.update({k: c1[k] - c0[k] for k in STAT_COUNTERS})
    states = [_enum_state(e, fr['done'].get(id(e)), cases is not None) for e in enums]
    if states:
        dn = [s[0] for s in states if s[0] is not None]; cu = [s[1] for s in states if s[1] is not None]
        st['level_done'] = max(dn) if dn else None
        st['level_reached'] = max(cu) if cu else None
        st['new_behaviours'] = sum(s[2] or 0 for s in states)
        sz = [s[3] for s in states if s[3] is not None]
        st['max_size'] = max(sz) if sz else None
        parts = [_partial(s[5], s[6], cases) for s in states if cases is not None and s[5] is not None and s[6]]
        if parts:                                                    # useful partial solutions (failure profiler cause 3)
            st['partial_best'] = max(p[0] for p in parts); st['partial_cases'] = max(p[1] for p in parts)
            st['partial_full'] = sum(p[2] for p in parts)
        traces = [s[4] for s in states if s[4]]
        if cases is not None:
            st['mask_pair_covers'] = _mask_pair_covers(traces)
        if traces:
            hist = [0] * (max(len(t['hist']) for t in traces))
            for t in traces:
                for i, v in enumerate(t['hist']):
                    hist[i] += v
            st['cases'] = max(t['n_cases'] for t in traces)
            st['best_cases_matched'] = max((i for i, v in enumerate(hist) if v), default=0)
            st['matched_hist'] = hist
    st['enumerators'] = len(enums)
    st.update(_cand_stats(fr, ok))
    if fr['depth'] is not None:                                          # deduce: chain depth entered, frontier there
        st['depth_reached'], st['frontier'] = fr['depth']
        st.setdefault('level_reached', fr['depth'][0])
    if not ok:
        st['stop'] = 'exhausted'                                         # the solve's allowance ended inside this stage
    elif found:
        st['stop'] = 'found'
    elif secs and spent is not None:
        from rei import work
        st['stop'] = 'allowance' if spent >= secs * work.SCALE else 'space'   # deadline crossed, or its space ended first
    else:
        st['stop'] = None
    return st


def _deduce_probe(depth, frontier):
    if _ST['enums']:
        _ST['enums'][-1]['depth'] = (depth, frontier)


# ---- episodes ----------------------------------------------------------------------------------------------------------
def _begin_episode(task, seconds):
    bad = [k for k in task if k not in VISIBLE_KEYS]
    if bad:
        raise ValueError(f'observe: a task reached Rei.solve with keys {bad}: only visible material may be recorded')
    from rei import work
    m = work.active()
    _ST['ep_n'] += 1
    import hashlib
    h = hashlib.sha256(_short(task['cases']).encode()).hexdigest()[:10]
    _ST.update(episode=f'ep{_ST["ep_n"]:05d}-{h}', order=0, stack=[], cap={}, t0=_time.perf_counter(),
               u0=m.units() if m is not None else 0, count=0, dropped=0)
    cases = task['cases']
    ins = {'n_cases': len(cases), 'input_kinds': sorted({type(c['input']).__name__ for c in cases}),
           'output_kinds': sorted({type(c['output']).__name__ for c in cases}), 'allowance_s': seconds}
    try:                                            # failure profiler cause 7: a visible-only structure key (no outputs
        from rei import relate                      # of hidden cases exist here; relate is pure Python, never metered)
        sig = sorted(relate.signature([c['input'] for c in cases], [c['output'] for c in cases]))
        ins['relations'] = sig
        ins['signature'] = hashlib.sha256(json.dumps([ins['input_kinds'], ins['output_kinds'], sig]).encode()).hexdigest()[:12]
    except Exception:  # noqa: BLE001
        ins['signature'] = None
    if _ST['level'] >= 3:
        ins['cases'] = _short(cases)
    eid = emit('TASK_RECEIVED', 'rei.solver', inputs=ins, provenance={'schema': SCHEMA, 'tag': TAG[0]})
    _ST['stack'] = [eid] if eid is not None else []
    return eid


def _end_episode(root, r):
    p = r.get('program') if isinstance(r, dict) else None
    sel = emit('CANDIDATE_SELECTED', 'rei.solver', source=r.get('via') if isinstance(r, dict) else None,
               outputs={'program': _short(p) if p is not None else None, 'found': p is not None,
                        'abstained': r.get('abstained') if isinstance(r, dict) else None},
               rule='first visible fit (stage order), possibly replaced by MH2 selection', deps=[root] if root else [])
    if p is not None:
        emit('SOLUTION_VERIFIED', 'rei.solver', source=r.get('via'), outputs={'visible_fit': True},
             rule='every stage returns only programs that fit the visible cases (checked by the stage itself; no '
                  're-execution here)', deps=[sel] if sel else [])
    if _ST['dropped']:
        emit('EPISODE_TRUNCATED', 'rei.observe', outputs={'dropped_events': _ST['dropped']})
    _ST['episode'] = None; _ST['stack'] = []


# ---- wrappers (installed only while recording) -------------------------------------------------------------------------
def _wrappers():
    """[(object, attribute, wrapper factory)] for every observation point."""
    from rei import solver, multihyp as MH, verifier as VF, scheduler as SCH, deduce as D
    from exnihilo import reasoning
    out = []

    def w_solve(real):
        def solve(self, task, seconds, *a, **k):
            if _ST['episode'] is not None:                  # nested solve (MH2 component runs, LANG-STR): same episode
                return real(self, task, seconds, *a, **k)
            root = _begin_episode(task, seconds)
            r = None
            try:
                r = real(self, task, seconds, *a, **k)
                return r
            finally:
                try:
                    _end_episode(root, r if isinstance(r, dict) else {})
                except Exception:  # noqa: BLE001  (a recorder failure never changes the solve)
                    _ST['episode'] = None
        return solve
    out.append((solver.Rei, 'solve', w_solve))

    def w_cap(real):
        def note_cap(stage, share, today, given):
            _ST['cap'][stage] = {'share': share, 'cap_today_s': round(today, 6), 'cap_given_s': round(given, 6),
                                 'cap_rule': 'fixed shares of the allowance; unused time passes on'}
            if given <= 0:                                  # the stage is skipped: say so (no STRATEGY_STARTED follows)
                emit('STRATEGY_FINISHED', 'rei.solver._stages', source=stage, outputs={'skipped': 'no time left'},
                     inputs=_ST['cap'].pop(stage))
            return real(stage, share, today, given)
        return note_cap
    out.append((SCH, 'note_cap', w_cap))

    def w_know(real):
        def note_knowledge(rei, offer, lib):
            if on('MEMORY_RETRIEVED'):                  # failure profiler cause 4: which entries the search could use
                bodies = rei.names() if hasattr(rei, 'names') else {}
                names = sorted(bodies)
                offered = sorted(e[0] for e in lib if isinstance(e, list) and e and isinstance(e[0], str)) \
                    if getattr(rei, 'abstraction', None) == 'named' or getattr(rei, 'ctx', None) is not None else None
                digest = hashlib.sha256(json.dumps([[n, bodies[n]] for n in names], default=str).encode()).hexdigest()[:12]
                outs = {'entries': len(names), 'offered': len(lib), 'library_digest': digest,
                        'offered_names': offered[:MAX_NAMES] if offered is not None else None,
                        'offered_names_truncated': offered is not None and len(offered) > MAX_NAMES}
                _ST['lib_names'] = set(names)           # TRACE-LOOP: names a candidate may call (counted as 'tried')
                if digest not in _ST['libs']:           # each distinct library once per recording: its names, and the
                    _ST['libs'].add(digest)              # bodies of entries not recorded before (lifelong libraries grow)
                    outs['library_names'] = names[:MAX_LIBRARY]
                    outs['library_names_truncated'] = len(names) > MAX_LIBRARY
                    new = {n: bodies[n] for n in names[:MAX_LIBRARY] if n not in _ST['lib_bodies']}
                    _ST['lib_bodies'].update(new)
                    outs['library_new'] = new
                emit('MEMORY_RETRIEVED', 'rei.solver._solve', source='library-offer', outputs=outs,
                     rule='the library steps this solve may use (named: offered by name; raw: every body)')
            return real(rei, offer, lib)
        return note_knowledge
    out.append((SCH, 'note_knowledge', w_know))

    def w_deduce(real):
        def deduce(task, lib, seconds, *a, **k):
            with scope('STRATEGY_STARTED', 'STRATEGY_FINISHED', 'rei.deduce', 'deduce',
                       {'seconds': round(seconds, 6), 'library_steps': len(lib), **_ST['cap'].pop('deduce', {})}, stats=True,
                       cases=task['cases'] if _ST['level'] >= 2 else None) as o:
                p = real(task, lib, seconds, *a, **k)
                o['found'] = p is not None
                if p is not None and _ST['level'] >= 2:
                    o['program'] = _short(p)
                return p
        return deduce
    out.append((D, 'deduce', w_deduce))
    out.append((D, 'PROBE', lambda real: _deduce_probe))   # deduce's depth note; restored to None when the recording ends

    def w_bidir(real):
        def _bidir(self, task, macros, seconds):
            with scope('STRATEGY_STARTED', 'STRATEGY_FINISHED', 'rei.solver._bidir', 'bidir',
                       {'seconds': round(seconds, 6), **_ST['cap'].pop('bidir', {})}, stats=True,
                       cases=task['cases'] if _ST['level'] >= 2 else None) as o:
                p = real(self, task, macros, seconds)
                o['found'] = p is not None
                if p is not None and _ST['level'] >= 2:
                    o['program'] = _short(p)
                return p
        return _bidir
    out.append((solver.Rei, '_bidir', w_bidir))

    def w_peer(real):
        def run(peer, g, task, seconds, measure_memory=False):
            with scope('STRATEGY_STARTED', 'STRATEGY_FINISHED', 'exnihilo.reasoning', peer, {'seconds': round(seconds, 6)},
                       stats=True, cases=task['cases'] if _ST['level'] >= 2 else None) as o:
                a = real(peer, g, task, seconds, measure_memory)
                info = a.get('info') or {}
                o.update(found=a.get('fits_visible'), generated=info.get('generated'), levels_done=info.get('levels_done'),
                         how=info.get('how'))
                if a.get('program') is not None and _ST['level'] >= 2:
                    o['program'] = _short(a['program'])
                if info.get('activated') and on('MEMORY_RETRIEVED'):
                    emit('MEMORY_RETRIEVED', 'exnihilo.' + peer, source=peer,
                         outputs={'activated': _short(info['activated'][:12]), 'n': len(info['activated'])},
                         rule='MAC/FAC retrieval over REI\'s executable memories' if peer == 'macfac-v1' else 'semantic activation')
                return a
        return run
    out.append((reasoning, 'run', w_peer))

    def w_stage(name, mech):
        def factory(real):
            def stage(rei, task, seconds, *a, **k):
                with scope('STRATEGY_STARTED', 'STRATEGY_FINISHED', mech, name, {'seconds': round(seconds, 6)},
                           stats=True, cases=task['cases'] if _ST['level'] >= 2 else None) as o:
                    p = real(rei, task, seconds, *a, **k)
                    o['found'] = p is not None
                    if p is not None and _ST['level'] >= 2:
                        o['program'] = _short(p)
                    return p
            return stage
        return factory
    from rei import const1, compose1
    out.append((const1, 'stage', w_stage('const1', 'rei.const1')))
    out.append((compose1, 'stage', w_stage('compose1', 'rei.compose1')))

    def w_post(real):
        def run_post(rei, task, lib, offer, left):
            with scope('STRATEGY_STARTED', 'STRATEGY_FINISHED', 'rei.scheduler', 'specialists',
                       {'installed': [getattr(sp, 'name', type(sp).__name__) for sp in SCH.SPECIALISTS]}) as o:
                r = real(rei, task, lib, offer, left)
                o['found'] = bool(r and r.get('program') is not None); o['via'] = r.get('via') if r else None
                return r
        return run_post
    out.append((SCH, 'run_post', w_post))

    from rei import portfolio as PF

    def w_portfolio(real):
        def solve(rei, task, seconds, lib, how, offer=None):
            with scope('STRATEGY_STARTED', 'STRATEGY_FINISHED', 'rei.portfolio', 'portfolio',
                       {'executor': how, 'seconds': round(seconds, 6),
                        'note': 'forked members are not traced inside (their events stay in the child); '
                                'REI_PORTFOLIO=seq traces every member'}) as o:
                r = real(rei, task, seconds, lib, how, offer)
                o['found'] = bool(r and r.get('program') is not None); o['via'] = r.get('via') if r else None
                return r
        return solve
    out.append((PF, 'solve', w_portfolio))

    def w_collect(real):
        def collect_mh2(rei, task, deadline, offer, real_solve, inc):
            with scope('STRATEGY_STARTED', 'STRATEGY_FINISHED', 'rei.multihyp', 'mh2-alternatives') as o:
                cands, status = real(rei, task, deadline, offer, real_solve, inc)
                o['candidates'] = len(cands); o['sources'] = _short(status)
                for c in cands:
                    emit('HYPOTHESIS_CREATED', 'rei.multihyp', source=c.get('source'),
                         outputs={'program': _short(c['program']), 'via': c.get('via')},
                         rule='an independent strategy produced another visible fit')
                return cands, status
        return collect_mh2
    out.append((MH, 'collect_mh2', w_collect))

    def w_group(real):
        def group_mh2(task, inc, cands):
            groups, npro = real(task, inc, cands)
            emit('PROBE_GENERATED', 'rei.multihyp.probes2', outputs={'n_probes': npro},
                 rule='type-valid inputs aimed at disagreements (outputs never known)')
            gids = []
            for g in groups:
                outs = {'sources': g['sources'], 'members': g['syntax'], 'incumbent': g['incumbent'],
                        'program': _short(g['simplest']['program'])}
                if _ST['level'] >= 3:
                    outs['behaviour'] = _short(list(g['beh'])[:24])
                gids.append(emit('HYPOTHESIS_GROUPED', 'rei.multihyp', source=g['first_source'], outputs=outs,
                                 rule='same outputs on visible + probe inputs = one behavior'))
            if len(groups) > 1:
                emit('HYPOTHESES_DISAGREE', 'rei.multihyp', outputs={'groups': len(groups)}, deps=[g for g in gids if g],
                     rule='fitting hypotheses differ on REI\'s own probes')
            return groups, npro
        return group_mh2
    out.append((MH, 'group_mh2', w_group))

    def w_select(real):
        def select_mh2(rei, task, inc, groups, selector='occam'):
            kept = MH.cap_mh2(groups)                      # pure (no execution, no charge): what MH2 will keep
            before = {_short(g['simplest']['program'] if not g['incumbent'] else inc['program']):
                      {'mh2_sources': len(g['sources']), 'mh2_members': g['syntax'], 'incumbent': g['incumbent']} for g in kept}
            for g in groups:
                if g not in kept:
                    emit('HYPOTHESIS_REJECTED', 'rei.multihyp.cap_mh2', source=g['first_source'],
                         outputs={'program': _short(g['simplest']['program'])},
                         rule=f'at most MAX_GROUPS={MH.MAX_GROUPS} groups: incumbent, reserved source slots, then simplicity')
            _AUDIT['before'] = before
            chosen, chosen_g, kept2, vrec = real(rei, task, inc, groups, selector)
            emit('CANDIDATE_SELECTED', 'rei.multihyp.select_mh2', source=str(chosen.get('via')),
                 outputs={'replaced': not chosen_g['incumbent'], 'program': _short(chosen['program']),
                          'kept_groups': len(kept2), 'verifier': _short(vrec) if vrec else None},
                 rule=f'{selector}: ' + ('P3 verifier rerank, keep the incumbent unless p(best) >= p(incumbent) + margin'
                                         if selector == 'verifier' else 'Occam score with margin'))
            _AUDIT['before'] = None
            return chosen, chosen_g, kept2, vrec
        return select_mh2
    out.append((MH, 'select_mh2', w_select))

    def w_vselect(real):
        def select(rei, task, incumbent, alts, model_path=None):
            mine = VF.CAPTURE is None
            if mine:
                VF.CAPTURE = []
            try:
                chosen, rec = real(rei, task, incumbent, alts, model_path)
            finally:
                cap = VF.CAPTURE[-1] if VF.CAPTURE else None
                if mine:
                    VF.CAPTURE = None
            if cap is not None and on('NEURAL_INFERENCE'):
                _neural_event(cap, rec, model_path)
            return chosen, rec
        return select
    out.append((VF, 'select', w_vselect))

    def w_learn(real):
        def learn(self, task, program, via=None, source='experience'):
            n0 = len(self.pool)
            r = real(self, task, program, via, source)
            if program is not None and len(self.pool) > n0:
                emit('KNOWLEDGE_ACQUIRED', 'rei.solver.learn', source=via,
                     outputs={'program': _short(program), 'episodic': True}, rule='a visible fit REI found herself')
                used = solver.calls(program) & set(self.names())
                if used:
                    emit('KNOWLEDGE_REUSED', 'rei.solver.learn', source=via, outputs={'library_entries': sorted(used)})
            return r
        return learn
    out.append((solver.Rei, 'learn', w_learn))

    def w_cons(real):
        def consolidate(self, *a, **k):
            arch0 = set(getattr(self, 'archived', []))
            new = real(self, *a, **k)
            if _ST['episode'] is None and _ST['level'] >= 1:     # consolidation happens between episodes
                _ST['episode'] = 'consolidation'
                try:
                    emit('KNOWLEDGE_ACQUIRED', 'rei.solver.consolidate', outputs={'library_entries_added': len(new or [])},
                         rule='recursive abstraction library: subtrees of solutions scored count x (size - 1)')
                    gone = set(getattr(self, 'archived', [])) - arch0
                    if gone:
                        emit('KNOWLEDGE_ARCHIVED', 'rei.solver.consolidate', outputs={'archived': sorted(gone)})
                finally:
                    _ST['episode'] = None
            return new
        return consolidate
    out.append((solver.Rei, 'consolidate', w_cons))
    return out


_AUDIT = {'before': None}


def _neural_event(cap, rec, model_path):
    """NEURAL_INFERENCE for the verifier's scoring of every hypothesis (P2 detail at DEEP), with the MH2V.1 audit:
    agreement features as MH2 grouped them (before the handoff) and as the verifier recomputed them (after)."""
    from rei import verifier as VF
    model = VF.load(model_path)
    names = VF.feature_names()
    before = _AUDIT.get('before') or {}
    hyps = []
    for h, f in zip(cap['hyps'], cap['features']):
        d = {'via': h['via'], 'incumbent': h['incumbent'], 'p': h.get('p'),
             'agreement_after': {k: f[names.index(k)] for k in ('agree', 'group_share', 'in_largest_group', 'n_groups_frac', 'n_hyps')}}
        b = before.get(_short(h['program']))
        if b is not None:
            d['agreement_before'] = b
        if _ST['level'] >= 2:
            d['features'] = {n: round(v, 6) for n, v in zip(names, f)}
        if _ST['level'] >= 3 and model is not None:
            d['explain'] = VF.explain(model, f)
        hyps.append(d)
    ps = [h['p'] for h in hyps if h['p'] is not None]
    inc_p = next((h['p'] for h in hyps if h['incumbent']), None)
    emit('NEURAL_INFERENCE', 'rei.verifier', source='verifier',
         outputs={'hypotheses': hyps, 'replaced': rec.get('replaced'), 'abstain': rec.get('abstain'),
                  'margin_best_minus_incumbent': round(max(ps) - inc_p, 9) if ps and inc_p is not None else None,
                  'model_margin': model.get('margin') if model else None},
         rule='keep the incumbent unless p(best) >= p(incumbent) + margin',
         provenance={'feature_version': VF.FEATURE_VERSION, 'model': model.get('version') if model else None})


@contextlib.contextmanager
def episode(tag, inputs=None, mechanism='rei'):
    """An episode that is not a Rei.solve (e.g. an EDEN-0 world-model run, rei/eden_trace.py): events inside it are
    recorded with this episode id; TASK_RECEIVED carries `inputs` (visible material only). Yields the root event id."""
    if _ST['level'] == 0 or _ST['episode'] is not None:
        yield None
        return
    from rei import work
    m = work.active()
    _ST['ep_n'] += 1
    _ST.update(episode=f'ep{_ST["ep_n"]:05d}-{tag}', order=0, stack=[], cap={}, t0=_time.perf_counter(),
               u0=m.units() if m is not None else 0, count=0, dropped=0)
    root = emit('TASK_RECEIVED', mechanism, inputs=inputs or {}, provenance={'schema': SCHEMA, 'tag': tag})
    _ST['stack'] = [root] if root is not None else []
    try:
        yield root
    finally:
        if _ST['dropped']:
            emit('EPISODE_TRUNCATED', 'rei.observe', outputs={'dropped_events': _ST['dropped']})
        _ST['episode'] = None; _ST['stack'] = []


@contextlib.contextmanager
def recording(level='SUMMARY', path=None, append=False):
    """Record REI's reasoning at `level` for the block; events go to EVENTS and, if `path`, to a JSONL file. The file is
    TRUNCATED when the recording opens (it holds exactly this recording's events, equal to EVENTS); append=True adds to
    an existing file instead (episode ids restart at ep00001 in each recording; harnesses that append, like bench_mode
    with its appended rows, tag episodes). Nested recordings are not supported (the outer one stays in force)."""
    lv = LEVELS[level] if isinstance(level, str) else int(level)
    if lv == 0 or _ST['level'] > 0:
        yield EVENTS
        return
    EVENTS.clear()
    saved = []
    for obj, attr, factory in _wrappers() + _enum_wrappers():
        real = getattr(obj, attr)
        saved.append((obj, attr, real)); setattr(obj, attr, factory(real))
    fh = open(path, 'a' if append else 'w', encoding='utf-8') if path else None
    _ST.update(level=lv, fh=fh, seq=0, episode=None, ep_n=0, libs=set(), lib_bodies=set(), enums=[])
    try:
        yield EVENTS
    finally:
        for obj, attr, real in reversed(saved):
            setattr(obj, attr, real)
        _ST.update(level=0, episode=None, stack=[])
        if fh is not None:
            fh.close(); _ST['fh'] = None
