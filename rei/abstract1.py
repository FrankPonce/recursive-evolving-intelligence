"""ABSTRACT-1: typed schemas by anti-unification, and retrieval by domain-neutral structure (docs/research/
abstract-1-proposal.md; transfer-plan.md pieces 2 and 3). Development prototype; default OFF: nothing runs unless
`installed(...)` is entered, so with the switch off REI is unchanged.

Schemas (built outside any solve, at memory load and at consolidation; recorded, not charged, like consolidation):
  sources    REI's solved experiences with their visible cases (rei.pool) plus the preloaded memory corpus and lessons
  normalize  constants become one literal leaf (rei.const1.compacted), so a constant is one position
  group      sources by their task's behaviour SIGNATURE (below); anti-unify pairs within a group only
  lgg        Plotkin's least general generalization of two program trees, with TYPED holes ['?', i, kind]:
               two different constants               -> a const hole
               two different higher-order bodies      -> one body hole of that operator ('body:h_map', ...): bodies are
                                                         parameters, never descended into
               any other difference                   -> a hole of the kind the parent operator expects there
             the same pair of differing subtrees maps to the same hole (shared parameters, e.g. min(x, k) = if x>k k x)
  keep       2..MAX_HOLES... at most MAX_HOLES holes, at least MIN_FIXED operator nodes; score = covered sources x
             fixed nodes x (1 + measured reuse); at most MAX_SCHEMAS kept (no library bloat: schemas live apart from
             the library and never enter any enumerator's operator table)
  fillers    every hole remembers the distinct subtrees that filled it in the covered sources

Signatures (domain-neutral: only equality, order and lengths of the visible values, never the values themselves, so
the same signature arises for integer lists and for any other sequence type that shares the list operators):
  output kind; length relation (eq / d<k> / const / var); element relation (subsequence / permutation / subset / new);
  dependence (pointwise / prefix-state / window / other, for equal lengths); monotone output (asc / desc / none)

The ABSTRACT stage (switch S, share SHARE of each solve, before REI's plan; unused time passes on):
  1. the task's signature; schemas retrieved by exact signature, then by coarser keys, ranked by score (top R)
  2. holes instantiated: number holes from the observed fillers and CONST-1's data-derived constants; list holes from
     observed fillers and deduce's structural steps; a body hole of a root map (h_map, e_mapi, e_mapw) whose list
     argument is hole-free also gets a body from LANG-2b's induce.synthesize on the element constraints (if rei.induce
     is importable); other holes from observed fillers
  3. instances (at most INST_CAP per schema, observed fillers first) verified on all visible cases by the kernel
Charged through rei/work.py: signature reads visits_logical per element, each scored schema retrieval 1, each
instance generated 1, kernel verifications as executions + visits, clock reads as solver clock reads.
"""
from __future__ import annotations

import contextlib
import itertools

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from rei import native_run  # noqa: E402

X = ['input']
SWITCHES = {'S': False}
SHARE = 0.05
MAX_SCHEMAS = 24
MAX_HOLES = 3
MIN_FIXED = 2
GROUP_CAP = 40             # sources per signature group that are anti-unified pairwise
R = 6                      # schemas retrieved per task
INST_CAP = 48              # instances verified per schema
FILLER_CAP = 8
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
LAST = None
COUNTS = {'builds': 0, 'pairs': 0, 'candidates': 0}


# ---- signatures ----------------------------------------------------------------------------------------------------
def _kind(v):
    try:
        return cosmos.kind(v)
    except ValueError:
        return 'other'


def _subseq(y, x):
    i = 0
    for v in x:
        if i < len(y) and dump(v) == dump(y[i]):
            i += 1
    return i == len(y)


def signature(cases):
    """Domain-neutral behaviour signature of visible cases (a tuple of strings)."""
    xs = [c['input'] for c in cases]; ys = [c['output'] for c in cases]
    ok = {_kind(y) for y in ys}; ok = ok.pop() if len(ok) == 1 else 'mixed'
    if ok != 'list' or not all(isinstance(x, list) for x in xs):
        rel = 'scalar' if all(isinstance(x, list) for x in xs) else 'nonlist'
        return (ok, rel, '-', '-', '-')
    d = {len(y) - len(x) for x, y in zip(xs, ys)}
    if d == {0}:
        lr = 'eq'
    elif len(d) == 1 and abs(next(iter(d))) <= 3:
        lr = f'd{next(iter(d))}'
    elif len({len(y) for y in ys}) == 1:
        lr = 'const'
    else:
        lr = 'var'
    if all(_subseq(y, x) for x, y in zip(xs, ys)):
        el = 'sub'
    elif all(sorted(map(dump, y)) == sorted(map(dump, x)) for x, y in zip(xs, ys)):
        el = 'perm'
    elif all({dump(v) for v in y} <= {dump(v) for v in x} for x, y in zip(xs, ys)):
        el = 'subset'
    else:
        el = 'new'
    dep = '-'
    if lr == 'eq':
        def consistent(keyf):
            m = {}
            for x, y in zip(xs, ys):
                for i in range(len(x)):
                    k = keyf(x, y, i)
                    if m.setdefault(k, dump(y[i])) != dump(y[i]):
                        return False
            return True
        if consistent(lambda x, y, i: dump(x[i])):
            dep = 'pointwise'
        elif consistent(lambda x, y, i: dump([y[i - 1] if i else None, x[i]])):
            dep = 'state'
        elif consistent(lambda x, y, i: dump([x[i - 1] if i else None, x[i], x[i + 1] if i + 1 < len(x) else None])):
            dep = 'window'
        else:
            dep = 'other'
    try:
        if all(all(a <= b for a, b in zip(y, y[1:])) for y in ys) and any(len(y) > 1 for y in ys):
            mono = 'asc'
        elif all(all(a >= b for a, b in zip(y, y[1:])) for y in ys) and any(len(y) > 1 for y in ys):
            mono = 'desc'
        else:
            mono = 'none'
    except TypeError:
        mono = 'none'
    return ('list', lr, el, dep, mono)


KEYS = (lambda g: tuple(g), lambda g: tuple(g[:4]), lambda g: (g[0], g[1], g[3]))   # finest first


# ---- anti-unification ------------------------------------------------------------------------------------------------
def _norm(p):
    from rei.const1 import compacted
    return compacted(p)


def _is_const(q):
    from rei.const1 import lit_value
    return isinstance(q, list) and len(q) == 1 and lit_value(q[0]) is not None


def _higher_spec(op):
    """A higher-order operator's spec, installed or not (REI's h_map / h_filter, language v2's positional operators,
    REI-best's typed row operators), so anti-unification sees bodies in any context."""
    if op in cosmos.HIGHER:
        return cosmos.HIGHER[op]
    from exnihilo import positional, substrates, typed
    for table in (substrates.HIGHER_OPS, positional.HIGHER, typed.SPECS):
        if op in table:
            return table[op]
    return None


def _arg_kinds(op):
    spec = _higher_spec(op)
    if spec is not None:
        fin, fout, args, out, _ = spec
        return ['body'] + list(args)
    if op in cosmos.OPS:
        return list(cosmos.OPS[op][0])
    from exnihilo import positional, substrates
    from rei.solver import EXTRAS
    for table in (substrates.A3, getattr(positional, 'OPS', {}), EXTRAS):
        if op in table:
            return list(table[op][0])
    return None


def lgg(p, q):
    """(schema, holes): holes[i] = (kind, filler_p, filler_q)."""
    holes, memo = [], {}

    def hole(a, b, kind):
        k = (dump(a), dump(b))
        if k not in memo:
            memo[k] = len(holes); holes.append((kind, a, b))
        return ['?', memo[k], kind]

    def go(a, b, kind):
        if dump(a) == dump(b):
            return a
        if _is_const(a) and _is_const(b):
            return hole(a, b, 'const')
        if (isinstance(a, list) and isinstance(b, list) and a and b and a[0] == b[0] and len(a) == len(b)
                and isinstance(a[0], str)):
            ks = _arg_kinds(a[0])
            if ks is None or len(ks) != len(a) - 1:
                return hole(a, b, kind)
            out = [a[0]]
            for i, (ca, cb, ck) in enumerate(zip(a[1:], b[1:], ks)):
                if ck == 'body':
                    out.append(ca if dump(ca) == dump(cb) else hole(ca, cb, 'body:' + a[0]))
                else:
                    out.append(go(ca, cb, ck))
            return out
        return hole(a, b, kind)
    return go(p, q, 'top'), holes


def fixed_nodes(s):
    if not isinstance(s, list) or not s:
        return 0
    if s[0] == '?':
        return 0
    return 1 + sum(fixed_nodes(c) for c in s[1:] if isinstance(c, list))


def n_holes(s):
    if not isinstance(s, list) or not s:
        return 0
    if s[0] == '?':
        return 1
    return sum(n_holes(c) for c in s[1:] if isinstance(c, list))


def match(s, p, bind=None):
    """Hole bindings if program p is an instance of schema s, else None."""
    bind = {} if bind is None else bind
    if isinstance(s, list) and s and s[0] == '?':
        i = s[1]
        if i in bind:
            return bind if dump(bind[i]) == dump(p) else None
        if s[2] == 'const' and not _is_const(p):
            return None
        bind[i] = p
        return bind
    if not (isinstance(s, list) and isinstance(p, list)) or len(s) != len(p) or not s or s[0] != p[0]:
        return bind if dump(s) == dump(p) else None
    for a, b in zip(s[1:], p[1:]):
        if match(a, b, bind) is None:
            return None
    return bind


def sources_of(rei):
    out = []
    for e in getattr(rei, 'pool', []) or []:
        if e.get('program') is not None and len(e.get('cases', [])) >= 2:
            out.append((e['program'], e['cases']))
    for prog, cases in getattr(rei, '_cc', []) or []:
        if len(cases) >= 2:
            out.append((prog, cases))
    for l in getattr(rei, '_les', []) or []:
        if len(l.get('examples', [])) >= 2:
            out.append((l['program'], l['examples']))
    return out


def build(rei):
    """(Re)build rei.schemas from REI's sources; schemas keep their measured reuse across rebuilds."""
    COUNTS['builds'] += 1
    old = {s['id']: s for s in getattr(rei, 'schemas', []) or []}
    groups = {}
    seen = set()
    for prog, cases in sources_of(rei):
        try:
            n = _norm(prog); k = dump(n)
        except ERR:
            continue
        if k in seen:
            continue
        seen.add(k)
        try:
            sig = signature(cases)
        except ERR:
            continue
        groups.setdefault(sig, []).append(n)
    cands = {}
    for sig, progs in sorted(groups.items()):
        ps = progs[:GROUP_CAP]
        for a, b in itertools.combinations(ps, 2):
            COUNTS['pairs'] += 1
            s, hs = lgg(a, b)
            if s[0] == '?' or not hs or len(hs) > MAX_HOLES or fixed_nodes(s) < MIN_FIXED:
                continue
            k = dump(s)
            c = cands.setdefault(k, {'schema': s, 'sigs': set(), 'cover': set()})
            c['sigs'].add(sig)
    COUNTS['candidates'] += len(cands)
    out = []
    for k, c in cands.items():
        s = c['schema']; fillers = {}; sigs = set(); cover = 0
        for sig, progs in groups.items():
            for p in progs:
                b = match(s, p)
                if b is not None:
                    cover += 1; sigs.add(sig)
                    for i, v in b.items():
                        lst = fillers.setdefault(i, [])
                        if dump(v) not in {dump(x) for x in lst} and len(lst) < FILLER_CAP:
                            lst.append(v)
        sid = 'sch_' + __import__('hashlib').sha256(k.encode()).hexdigest()[:10]
        uses = old.get(sid, {}).get('uses', 0)
        out.append({'id': sid, 'schema': s, 'holes': n_holes(s), 'fixed': fixed_nodes(s), 'cover': cover,
                    'sigs': sorted(sigs), 'fillers': {str(i): v for i, v in sorted(fillers.items())}, 'uses': uses,
                    'score': cover * fixed_nodes(s) * (1 + uses)})
    out = [s for s in out if s['cover'] >= 2]                 # a schema must generalize at least two sources
    out.sort(key=lambda s: (-s['score'], dump(s['schema'])))
    rei.schemas = out[:MAX_SCHEMAS]
    return rei.schemas


# ---- the stage -------------------------------------------------------------------------------------------------------
def _charge(k, n=1):
    from rei import work
    m = work.active()
    if m is not None and n:
        m.charge(k, n)


def _clock():
    from rei import solver
    return solver.time.perf_counter()


def retrieve(rei, sig):
    """Schemas whose source signatures match the task's: exact, then without monotonicity, then kind + length relation +
    dependence; ranked by score within each level; at most R."""
    schemas = getattr(rei, 'schemas', None) or []
    got, ids = [], set()
    for kf in KEYS:
        want = kf(tuple(sig))
        for s in schemas:
            _charge('retrieval')
            if s['id'] not in ids and any(kf(tuple(x)) == want for x in s['sigs']):
                got.append(s); ids.add(s['id'])
        if len(got) >= R:
            break
    return got[:R]


def _holes_of(s, out=None):
    out = {} if out is None else out
    if isinstance(s, list) and s:
        if s[0] == '?':
            out[s[1]] = s[2]
        else:
            for c in s[1:]:
                _holes_of(c, out)
    return out


def _fill(s, bind):
    if isinstance(s, list) and s:
        if s[0] == '?':
            return bind[s[1]]
        return [s[0]] + [_fill(c, bind) for c in s[1:]]
    return s


def _induced_body(s, hole_id, task, deadline):
    """Body for a root-map body hole from element constraints, through LANG-2b's synthesizer (None if unavailable)."""
    if not (isinstance(s, list) and s[0] in ('h_map', 'e_mapi', 'e_mapw') and s[1] == ['?', hole_id, 'body:' + s[0]]
            and len(s) == 3 and not _holes_of(s[2])):
        return None
    try:
        from rei import induce
    except ImportError:
        return None
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    try:
        mids = native_run.run_all(cosmos.execute, s[2], xs)
    except ERR:
        return None
    if not all(isinstance(m, list) and isinstance(y, list) and len(m) == len(y) for m, y in zip(mids, ys)):
        return None
    rows, tg = [], []
    for m, y in zip(mids, ys):
        for i, (v, t) in enumerate(zip(m, y)):
            if type(t) is not int or type(v) is not int:
                return None
            if s[0] == 'h_map':
                rows.append({'x': v})
            elif s[0] == 'e_mapi':
                rows.append({'i': i, 'x': v})
            else:
                rows.append({'l': m[i - 1] if i else v, 'x': v, 'r': m[i + 1] if i + 1 < len(m) else v})
            tg.append(t)
    var = {'h_map': [('x', X)], 'e_mapi': [('i', ['d_head', X]), ('x', ['d_last', X])],
           'e_mapw': [('l', ['d_head', X]), ('x', ['d_head', ['d_tail', X]]), ('r', ['d_last', X])]}[s[0]]
    g = induce.Grammar(variables=var, constants=induce.data_constants([(r['x'], t) for r, t in zip(rows, tg)]))
    return induce.synthesize(rows, tg, g, induce.Budget(deadline=deadline))


def _candidates(s, sch, task, deadline):
    from rei.const1 import derived_constants, digits, expand
    from rei import deduce as D
    holes = _holes_of(s)
    per = []
    for i in sorted(holes):
        kind = holes[i]; obs = [expand(v) for v in sch['fillers'].get(str(i), [])]
        if kind in ('const', 'number'):
            vals = [v for v in obs]
            for c in derived_constants(task)[:12]:
                q = digits(c)
                if dump(q) not in {dump(v) for v in vals}:
                    vals.append(q)
        elif kind == 'list':
            vals = obs + [op for op in D.STRUCT([])[:8] if dump(op) not in {dump(v) for v in obs}] + ([X] if dump(X) not in {dump(v) for v in obs} else [])
        elif kind.startswith('body:'):
            vals = list(obs)
            b = _induced_body(s, i, task, deadline)
            if b is not None and dump(b) not in {dump(v) for v in vals}:
                vals.insert(0, b)
        else:
            vals = obs
        per.append((i, vals[:16]))
    return per


def fits(p, cases):
    try:
        return native_run.fits(cosmos.execute, p, cases)
    except ERR:
        return False


def stage(rei, task, seconds):
    global LAST
    from rei.solver import ab_ctx
    t0 = _clock(); deadline = t0 + seconds
    st = {'sig': None, 'retrieved': 0, 'instances': 0, 'found': None, 'schema': None, 'exhausted': False}
    LAST = st
    with ab_ctx():
        sig = signature(task['cases']); st['sig'] = list(sig)
        _charge('visits_logical', sum(len(c['input']) + (len(c['output']) if isinstance(c['output'], list) else 1)
                                      for c in task['cases'] if isinstance(c['input'], list)))
        got = retrieve(rei, sig); st['retrieved'] = len(got)
        for sch in got:
            if _clock() > deadline:
                st['exhausted'] = True; return None, None
            per = _candidates(sch['schema'], sch, task, deadline)
            n = 0
            for combo in itertools.product(*[vals for _, vals in per]):
                if n >= INST_CAP:
                    break
                n += 1; st['instances'] += 1
                _charge('generated')
                from rei.const1 import expand
                p = expand(_fill(sch['schema'], {i: v for (i, _), v in zip(per, combo)}))   # digits, storable
                if st['instances'] % 16 == 0 and _clock() > deadline:
                    st['exhausted'] = True; return None, None
                if fits(p, task['cases']):
                    st.update(found=sch['id'], schema=dump(sch['schema']))
                    return p, sch['id']
    return None, None


# ---- integration -----------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def installed(S=False, share=None):
    """Switch ABSTRACT-1 on for the block. S False: nothing is patched."""
    global SHARE
    from rei import solver
    old = dict(SWITCHES), SHARE
    SWITCHES.update(S=S)
    if share is not None:
        SHARE = share
    saved = []

    def patch(obj, attr, new):
        saved.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, new)
    if S:
        real_load, real_cons, real_solve, real_learn = (solver.Rei._load_memory, solver.Rei.consolidate,
                                                         solver.Rei._solve, solver.Rei.learn)

        def _load_memory(self):
            fresh = not getattr(self, 'schemas', None)
            out = real_load(self)
            if fresh:
                build(self)
            return out

        def consolidate(self, *a, **k):
            out = real_cons(self, *a, **k)
            build(self)
            return out

        def _solve(self, task, seconds, offer=None):
            t0 = _clock()
            self._load_memory()
            if getattr(self, 'schemas', None) is None:   # memory loaded before the switch: build now (deterministic,
                build(self)                               # from the same sources; uncharged like consolidation)
            p, sid = stage(self, {'cases': task['cases']}, SHARE * seconds)
            if p is not None:
                def ok(cases, p=p):
                    from rei.solver import ab_ctx
                    with ab_ctx():
                        return fits(p, cases)
                self._abstract_last = sid
                return {'program': p, 'via': 'abstract1', 'ok': ok}
            return real_solve(self, task, max(0.0, seconds - (_clock() - t0)), offer)

        def learn(self, task, program, via=None, source='experience'):
            if via == 'abstract1' and program is not None:
                sid = getattr(self, '_abstract_last', None)
                for s in getattr(self, 'schemas', []) or []:
                    if s['id'] == sid:
                        s['uses'] += 1
            return real_learn(self, task, program, via, source)
        patch(solver.Rei, '_load_memory', _load_memory); patch(solver.Rei, 'consolidate', consolidate)
        patch(solver.Rei, '_solve', _solve); patch(solver.Rei, 'learn', learn)
    try:
        yield
    finally:
        for obj, attr, val in reversed(saved):
            setattr(obj, attr, val)
        SWITCHES.clear(); SWITCHES.update(old[0]); SHARE = old[1]
