"""WHY-MISSED (experiments/WHY-MISSED/PLAN.md): the first step of a known solution that a failed solve did not produce,
and the cause. OBSERVATION ONLY and OFF by default: nothing in the solver imports this module.

During a solve (inside observe.recording('DETAILED')):
    with whymissed.watching(rei, task, steps) as w:      # steps: known values per visible case; never passed to the solver
        rei.solve(task, 10.0)
  At the end of every search stage the watcher reads which step values the stage's enumerators KEPT (Python enumerators,
  native bidir and native REI-best searches alike), and how far they got. It executes nothing and charges nothing.
After the process's last measured solve (it searches, so it must not run between measured solves):
    whymissed.diagnose(rei, w, returned_wrong=..., found=...)    # one record: cause, reason, flags; no values, no programs

A step is {'kind': 'concept' | 'join', 'u': [input value per case] (concept only), 'v': [value per case],
'witness': optional program over ['input'] = u}. Steps are in execution order; the last one's v is the task's output.
Causes: see CAUSES. Every cause comes from the kept state, or from asking the enumerator / the solver for that one step.
"""
from __future__ import annotations

import contextlib
import hashlib

from rei import engine as _engine  # noqa: F401  (engine on sys.path)
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import IDENT, dump, kind  # noqa: E402

CAUSES = {'a': 'form: outside what her search builds', 'b': 'buildable, but level or budget not reached',
          'c': 'built, but dropped', 'd': 'in her library, but not offered', 'e': 'parts there, never combined',
          'f': 'another program was returned, and it is wrong', '?': 'cannot tell'}
NOT_OFFERED = ('cut by the cap', 'demoted', 'an equal entry was offered', 'not eligible', 'not a learned entry')   # nearest miss first
ASK_CANDS = 200_000        # candidates the enumerator may generate when asked for one step
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError, AttributeError)


# ---- steps -------------------------------------------------------------------------------------------------------------
def prepare(task, steps):
    """Adds the dependency structure: 'in' = indices of the earlier steps a step reads (-1 = the task's input); 'cons' = the
    steps that read it. Raises ValueError when a concept step reads a value no earlier step gives (the caller must insert
    the join that makes it)."""
    xs = [c['input'] for c in task['cases']]
    xk = dump(xs); out = []
    used = set()                                                    # steps read by a concept step
    for i, s in enumerate(steps):
        s = dict(s, key=dump(s['v'])); src = []
        if s['kind'] == 'concept':
            uk = dump(s['u'])
            j = next((j for j in range(i - 1, -1, -1) if out[j]['key'] == uk), None)
            if j is None and uk != xk:
                raise ValueError('a concept step reads a value no earlier step gives')
            src = [-1 if j is None else j]
            if j is not None: used.add(j)
        else:                                                       # a join may read every value not consumed so far
            src = [j for j in range(i) if j not in used] or [-1]
            used |= {j for j in src if j >= 0}
        s['in'] = src; s['cons'] = []; out.append(s)
    for i, s in enumerate(out):
        for j in s['in']:
            if j >= 0: out[j]['cons'].append(i)
    if not out or out[-1]['key'] != dump([c['output'] for c in task['cases']]):
        raise ValueError('the last step does not give the task output')
    return out


# ---- reading what a search kept ------------------------------------------------------------------------------------------
def pool_levels(pools):
    """{(element input kind, dump(body)): cheapest level} of an enumerator's element-function pools."""
    out = {}
    for (fin, _), items in (pools or {}).items():
        for F, lvl in items:
            k = (fin, dump(F)); out[k] = min(lvl, out.get(k, lvl))
    return out


def level_of(p, pools, leaf=None):
    """The level the forward enumerator builds p at (every operator costs 1; a higher-order call also costs its body's
    pool level). leaf: {operator name or 'input': level} for given values. None if a body is not in the pools."""
    leaf = leaf or {}
    if p == IDENT:
        return leaf.get('input', 0)
    if p[0] in leaf:
        return leaf[p[0]]
    if p[0] in cosmos.HIGHER:
        b = pools.get((cosmos.HIGHER[p[0]][0], dump(p[1])))
        rest = [level_of(c, pools, leaf) for c in p[2:]]
        return None if b is None or None in rest else 1 + b + sum(rest)
    rest = [level_of(c, pools, leaf) for c in p[1:]]
    return None if None in rest else 1 + sum(rest)


def generator_gap(p):
    """The base enumerator's generator never builds a two- or three-argument call whose LAST argument is the bare input
    (engine construction.CompleteEnumerator's docstring); REI-best's complete enumerators do."""
    if p == IDENT:
        return False
    args = p[2:] if p[0] in cosmos.HIGHER else p[1:]
    if p[0] not in cosmos.HIGHER and len(args) >= 2 and args[-1] == IDENT:
        return True
    return any(generator_gap(a) for a in args)


def kept(e, want):
    """{key: program} for the keys in `want` among the behaviours enumerator e kept (its own keys; nothing executed)."""
    d = e.__dict__
    if type(e).__name__ == 'NativeEnumerator':
        out = {}
        if d.get('_ne') is not None:
            for p, vals, _ in d['_ne'].cached_entries():
                if any(v is None for v in vals): continue
                try: k = dump(vals)
                except (TypeError, ValueError): continue
                if k in want: out.setdefault(k, p)
        return out
    if d.get('_mode') == 'native' and d.get('_ne') is not None:
        out = {}
        for t in d['_ne'].trials(0):
            if t[4] in want: out.setdefault(t[4], t[1])
        return out
    py = d.get('_py', e)
    (r,) = py.worlds
    sig = {hashlib.sha256(k.encode()).hexdigest(): k for k in want if k in py.seen[r]}
    out = {}
    if sig:
        for t in py.trials:
            k = sig.get(t.get('signature'))
            if k is not None: out.setdefault(k, t['program'])
    return out


class Watch:
    """What one solve produced of the known steps: see `watching`."""

    def __init__(self, rei, task, steps):
        self.xs = [c['input'] for c in task['cases']]; self.ys = [c['output'] for c in task['cases']]
        self.steps = prepare(task, steps)
        self.cases = [{'input': x, 'output': y} for x, y in zip(self.xs, self.ys)]
        self.mode = getattr(rei, 'mode', None); self.extras = getattr(rei, 'ss_extras', None)
        self.library = list(rei.library); self.archived = list(rei.archived)
        self.calls = None           # names the returned program calls (set by the harness; None: not recorded)
        self.offer_why = {}         # learned entry not offered -> why (set by a learning harness)
        self.produced = {}          # step -> stages whose enumerators kept its value
        self.bidir = None           # the forward enumerator's state: done level, representatives, limits, pools
        self.offered = None         # names offered to the solve (None: no offer event seen)
        self.offer_cut = False      # an offer event listed only part of its names (observe.MAX_NAMES)
        self.pools = []             # the distinct element-function pools the solve's enumerators used
        self.errors = 0
        xk = dump(self.xs)
        for i, s in enumerate(self.steps):
            if s['key'] == xk: self.produced[i] = ['input']

    def _keys(self, train):
        at = {}
        for i, x in enumerate(self.xs): at.setdefault(dump(x), i)
        idx = [at.get(dump(x)) for x in train]
        if None in idx or len(set(idx)) != len(at): return None      # a sub-problem (some cases, other inputs): not comparable
        return {i: dump([s['v'][j] for j in idx]) for i, s in enumerate(self.steps)}

    def stage(self, source, fr):
        """observe.STEP_PROBE: called when a search stage ends, with the enumerators it ran"""
        from rei import observe
        for e in fr['objs']:
            try:
                py = e.__dict__.get('_py', e)
                train = observe._train(py)
                keys = self._keys(train) if train else None
                if keys is None: continue
                P = getattr(e, 'pools', None)
                if P and not any(P is q or P == q for q in self.pools): self.pools.append(P)
                got = kept(e, set(keys.values())); hit = {i: got[k] for i, k in keys.items() if k in got}
                for i in hit:
                    if source not in self.produced.setdefault(i, []): self.produced[i].append(source)
                if source == 'bidir':
                    done = fr['done'].get(id(e), 0); b = self.bidir
                    if b is None or done > b['done']:
                        self.bidir = {'done': max(done, 0), 'reps': hit, 'max_size': getattr(py, 'max_size', 48),
                                      'prune': getattr(py, 'prune', 'novelty'), 'pools': pool_levels(getattr(e, 'pools', None) or {})}
            except Exception:  # noqa: BLE001  (an observer failure never changes the run; it is counted)
                self.errors += 1

    def offer(self, events):
        for e in events:
            if e['kind'] == 'MEMORY_RETRIEVED' and e.get('source') == 'library-offer':
                o = e.get('outputs') or {}; n = o.get('offered_names')
                if n is not None: self.offered = (self.offered or set()) | set(n)
                self.offer_cut = self.offer_cut or bool(o.get('offered_names_truncated'))


@contextlib.contextmanager
def watching(rei, task, steps):
    """Watch one solve; needs an open observe.recording at DETAILED (otherwise nothing is seen, and diagnose says so)."""
    from rei import observe
    w = Watch(rei, task, steps); n0 = len(observe.EVENTS); old = observe.STEP_PROBE
    observe.STEP_PROBE = w.stage
    try:
        yield w
    finally:
        observe.STEP_PROBE = old
        w.offer(observe.EVENTS[n0:])


# ---- the first missed step -----------------------------------------------------------------------------------------------
def first_missed(steps, produced):
    """The first step not produced and not bypassed (everything that reads it was produced or bypassed), or None."""
    by = {}
    for i in range(len(steps) - 1, -1, -1):
        c = steps[i]['cons']
        by[i] = bool(c) and all(j in produced or by[j] for j in c)
    return next((i for i in range(len(steps)) if i not in produced and not by[i]), None)


# ---- asking ----------------------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def _state(rei, w):
    """The library and profile she had at the watched solve."""
    old = rei.library, getattr(rei, 'mode', None), getattr(rei, 'ss_extras', None), rei.archived
    rei.library = list(w.library); rei.archived = list(w.archived); rei.mode = w.mode; rei.ss_extras = w.extras
    try:
        yield
    finally:
        rei.library, rei.mode, rei.ss_extras, rei.archived = old


@contextlib.contextmanager
def _context(rei, w):
    """Her solve context as Rei.solve enters it. Never call Rei.solve inside: operator installs must not nest."""
    from rei import defaults, solver
    with contextlib.ExitStack() as st:
        t = {'cases': w.cases}
        st.enter_context(defaults.teach_ctx(rei, t)); st.enter_context(defaults.solve_ctx(rei, t))
        st.enter_context(rei._named()); st.enter_context(solver.ab_ctx())
        yield


@contextlib.contextmanager
def given(rei, xs, values):
    """Earlier step values as operators d_s<j> on the task input (defined on the visible inputs only) and library entries."""
    names = []; lib = rei.library
    try:
        for j, vs in values.items():
            tab = {dump(x): v for x, v in zip(xs, vs)}

            def fn(x, tab=tab):
                k = dump(x)
                if k not in tab: raise ValueError('a given value exists only for the worked inputs')
                return tab[k]
            n = f'd_s{j}'; cosmos.OPS[n] = ((kind(xs[0]),), kind(vs[0]), fn); names.append(n)
        rei.library = list(lib) + [[n, list(IDENT)] for n in names]
        yield names
    finally:
        for n in names: cosmos.OPS.pop(n, None)
        rei.library = lib


def _distinct(ins, outs):
    """cases with distinct inputs, or None if one input has two outputs"""
    d = {}
    for a, b in zip(ins, outs):
        if d.setdefault(dump(a), (a, b))[1] is not b and dump(d[dump(a)][1]) != dump(b): return None
    return [{'input': a, 'output': b} for a, b in d.values()]


def owned(rei, u, v):
    """Names of her library entries that turn u into v on every case."""
    out = []
    for n in sorted(rei.names()):
        try:
            if all(dump(cosmos.execute([n, list(IDENT)], a, {})) == dump(b) for a, b in zip(u, v)): out.append(n)
        except ERR:
            continue
    return out


def ask_enumerator(cases, cands):
    """(program or None, levels completed, pools) of a fresh forward enumerator on one step. It uses the complete generator
    (a superset of the base one: generator_gap), so a program only the complete generator builds is found and named."""
    from exnihilo import construction
    xs = [c['input'] for c in cases]
    e = construction.CompleteEnumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.arm({'cases': cases})
    p = e.slice(cands=cands)
    return p, e.done, pool_levels(e.pools)


def ask_solver(rei, cases, seconds):
    """The stage that solves the step alone at the task's allowance (its own meter), or None."""
    from rei import work
    with rei.exam(), work.work_mode(work.Meter()):
        r = rei.solve({'cases': cases}, seconds)
    return r.get('via') if r.get('program') is not None and r['ok'](cases) else None


def refused(p, max_size, prune):
    """Why the enumerator's own rule drops p before running it, or None."""
    try:
        if cosmos.size(p) > max_size: return 'size'
    except ValueError:
        return 'size or depth'
    return 'redundant' if prune == 'novelty' and cosmos.redundant(p) else None


def fill(p, reps):
    """p with each given leaf ('input' or an operator d_s<j>) replaced by the program that stands for it"""
    if p == IDENT: return reps.get('input', p)
    if p[0] in reps: return reps[p[0]]
    if p[0] in cosmos.HIGHER: return [p[0], p[1]] + [fill(c, reps) for c in p[2:]]
    return [p[0]] + [fill(c, reps) for c in p[1:]]


def leaves(p):
    if p == IDENT: return {'input'}
    args = p[2:] if p[0] in cosmos.HIGHER else p[1:]
    return {p[0]} if p[0].startswith('d_s') and args == [IDENT] else set().union(*[leaves(c) for c in args], set())


def _received(p, us):
    """(argument programs evaluated) the elements the body of the higher-order call p receives on the inputs us"""
    run = cosmos.HIGHER[p[0]][4]; out = []
    for u in us:
        def f(x):
            out.append(x); return cosmos.execute(p[1], x, {})
        try: run(f, *[cosmos.execute(a, u, {}) for a in p[2:]])
        except ERR: continue
    return list({dump(x): x for x in out}.values())


def _values(F, xs):
    out = []
    for x in xs:
        try: out.append(dump(cosmos.execute(F, x, {})))
        except ERR: out.append(None)
    return out


def witness_form(p, us, pools):
    """None if every operator of a known program is in her forward vocabulary and every element function is, by behaviour
    (on the elements it receives here and, for numbers, on 0..99), in a pool some enumerator of the solve used; else what
    is outside. pools: [{(fin, fout): [(F, level)]}]."""
    def walk(q):
        if q == IDENT: return None
        if q[0] in cosmos.HIGHER:
            fin = cosmos.HIGHER[q[0]][0]; xs = _received(q, us) + (list(range(100)) if fin == 'number' else [])
            v = _values(q[1], xs)
            if not any(_values(F, xs) == v for P in pools for (a, _), items in P.items() if a == fin for F, _ in items):
                return 'element function outside the pools'
            args = q[2:]
        elif q[0] in cosmos.OPS: args = q[1:]
        else: return 'operator outside the vocabulary'
        return next((r for r in map(walk, args) if r), None)
    return walk(p)


def witness_level(p):
    """Level of a known program if its bodies were in the pools at their own operator count (a lower bound on the search)."""
    if p == IDENT: return 0
    return 1 + sum(witness_level(a) for a in p[1:])


# ---- the verdict ---------------------------------------------------------------------------------------------------------
def flags(rei, w, i):
    """Descriptive flags of one step: produced; for a concept also owned by a library entry, offered (and why not), and
    called by the returned program."""
    s = w.steps[i]; f = {'kind': s['kind'], 'produced': i in w.produced, 'stages': list(w.produced.get(i, []))}
    if s['kind'] == 'concept':
        names = owned(rei, s['u'], s['v'])
        f['owned'] = bool(names)
        hit = bool(names) and w.offered is not None and bool(set(names) & w.offered)
        f['offered'] = True if hit else None if w.offered is None or w.offer_cut or not names else False
        if f['offered'] is False:
            why = {w.offer_why.get(n, 'not a learned entry') for n in names}
            f['not_offered'] = next(k for k in NOT_OFFERED if k in why)
        if names and w.calls is not None: f['called'] = bool(set(names) & w.calls)
    return f


def _step_cases(w, i):
    """(cases, given values) to ask for step i: a concept on its own input; a join on the task input with the values it
    may read given."""
    s = w.steps[i]
    if s['kind'] == 'concept': return _distinct(s['u'], s['v']), {}
    return _distinct(w.xs, s['v']), {j: w.steps[j]['v'] for j in s['in'] if j >= 0}


def _explain(rei, w, i, f, cands, seconds):
    """(cause, reason) of the first missed step i"""
    s = w.steps[i]; join = s['kind'] == 'join'
    if f.get('owned') and f['offered'] is False: return 'd', 'owned, not offered: ' + f['not_offered']
    if f.get('owned') and f['offered'] is None: return '?', 'owned, but the full offer was not recorded'
    joining = join or bool(f.get('owned'))
    cases, vals = _step_cases(w, i)
    if cases is None: return '?', 'one input with two outputs'
    f['buildable'] = None
    with given(rei, w.xs, vals), _context(rei, w):
        p, f['asked_levels'], _ = ask_enumerator(cases, cands)
        if p is not None:
            f['buildable'] = 'enumerator'; b = w.bidir
            if b is None: return '?', 'the forward enumerator did not run'
            src = {n: (s['in'][0] if n == 'input' and not join else -1 if n == 'input' else int(n[3:])) for n in leaves(p)}
            reps = {n: IDENT if j < 0 else b['reps'].get(j) for n, j in src.items()}
            if any(r is None for r in reps.values()):
                return ('e' if joining else 'b'), 'its input was produced by another stage only'
            need = level_of(fill(p, reps), b['pools'])
            f['needs_level'], f['done_level'] = need, b['done']
            if need is None: return '?', 'level not known'
            if need > b['done']: return ('e' if joining else 'b'), 'needs a higher level than was completed'
            q = fill(p, reps)
            if generator_gap(q): return 'a', 'the forward generator never puts the bare input last'
            why = refused(q, b['max_size'], b['prune'])
            return ('c', 'refused before running: ' + why) if why else ('?', 'within the completed levels, yet not kept')
    with given(rei, w.xs, vals):
        via = ask_solver(rei, cases, seconds)
    if via is not None:
        f['buildable'] = via
        return ('e' if joining else 'b'), 'a stage builds it when given its whole budget'
    f['buildable'] = False
    if s.get('witness') is not None:
        with _context(rei, w): out = witness_form(s['witness'], s['u'], w.pools)
        f['witness_level'] = witness_level(s['witness'])
        if out: return 'a', out
        return 'b', 'a known program is inside the vocabulary, not found when asked'
    return '?', 'not built when asked (form or depth)'


def diagnose(rei, w, found, wrong, cands=None, seconds=10.0, ask=True):
    """The record of one watched solve (inside solver.language(), outside any work mode and any recording). found / wrong:
    the solve returned a program / it is wrong on the hidden cases. ask=False: flags only (solved tasks)."""
    steps = w.steps; cands = cands or ASK_CANDS
    r = {'n_steps': len(steps), 'n_produced': len(w.produced), 'observer_errors': w.errors}
    with _state(rei, w):
        with _context(rei, w):
            r['steps'] = [flags(rei, w, i) for i in range(len(steps))]
        i = first_missed(steps, w.produced); r['first'] = i
        if not ask: return r
        if i is None: inner = ('c', 'the full answer was kept, no program was returned') if not found else (None, 'every step was produced')
        else: inner = _explain(rei, w, i, r['steps'][i], cands, seconds)
    r['inner'], r['inner_reason'] = inner
    r['cause'], r['reason'] = ('f', 'a wrong program was returned') if wrong else inner
    return r
