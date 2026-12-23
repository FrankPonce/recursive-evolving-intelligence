"""COMPOSE-1: two-branch synthesis by complement lookup instead of pairing (docs/research/compose-1-proposal.md).
Development prototype; default OFF. Nothing here runs unless `installed(...)` is entered, so with every switch off REI
is unchanged.

Target y = COMBINE(A(x), B(x)) with existing operators only:
  concat           y = A ++ B                      (structural split: A's outputs are prefixes (or suffixes) of y)
  e_mapn o zip     y_i = f(a_i, b_i)               (f a row body). Emitted by default in its exact base-language form
                                                   e_mapi(f[X := d_tail(flatten(X))], zip(A, B)) (see combine), so the
                                                   program is storable and reusable by REI's own stages
Unrestricted pairing would try |pool|^2 (A, B) pairs. COMPOSE-1 instead, for each candidate branch A from a pool of
REI's own small programs:
  1. output-signature indexing: the pool is indexed by per-case length vectors, so only entries that can be a branch
     are visited (concat: len(A_c) <= len(y_c); e_mapn o zip: len(A_c) == len(y_c));
  2. complement lookup: for an invertible combination the other branch's REQUIRED outputs follow from y and A
     (concat: the remaining suffix / prefix; f = + : b = y - a; f = b - a : b = y + a; f = a - b : b = a - y;
     f = * : b = y / a when exact) and are looked up in the pool's behaviour table (one dictionary probe);
  3. certified inverse witnesses (switch `witness`): a complement that is not in the table is handed, as a goal, to the
     engine's backward search (exnihilo/backward.py) with REI's active certified witnesses, depth 1;
  4. learned concepts on either branch (switch `concepts`): REI's offered library entries / activated memories are pool
     entries too (the enumerator also sees them, as named operators);
  5. bounded pairing (switch `pair`, off by default; an ablation, not the mechanism): the PAIR_K smallest length-matched
     entries are paired and a row body is synthesized from (a_i, b_i, y_i) by BODY_SYNTH (pluggable: LANG-2b's body
     induction can be installed here).
The pool is a forward enumeration (search.Enumerator, REI's bidir enumerator class, in REI's own substrate) run for a
share of the stage, so every pool candidate is charged as enumeration (`generated` / `executed`). Index insertions,
prefix / suffix checks and table probes charge `witness_ops` (the backward search's operation counter; its own ticks
are charged by the patched Backward.tick), complement arithmetic charges `visits_logical` per element, every verification
is a metered kernel execution, and every clock read is a charged solver clock read.
Memory is recorded per solve: table entries, list-pool entries, index buckets and the table's key bytes.
"""
from __future__ import annotations

import contextlib

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import IDENT, dump, size  # noqa: E402
from rei import native_run  # noqa: E402

X = ['input']
SWITCHES = {'S': False, 'concat': True, 'zipn': True, 'index': True, 'witness': False, 'concepts': True, 'pair': False,
            'rep': 'base', 'synth': 'standin', 'partial': False, 'nolib': False}
SHARE = 0.10               # the stage's share of a solve's allowance (unused time passes on to REI's plan)
FORWARD = 0.5              # share of the stage spent building the pool by forward enumeration
PAIR_K = 12
WIT_GOAL_OPS = 400         # backward operations per complement goal
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
LAST = None
SKIP = [False]             # set by rei/multihyp.py (MH2) around component-alone runs; default False: no effect
EXCLUDE = set()            # program dumps compose1.stage must not return (MH2's second composition); empty: no effect

ROW = ['d_tail', ['flatten', X]]      # e_mapi's element [i, [a, b]] -> the row [a, b] (exact for every list row)
ADD = ['sum', X]                      # row [a, b] -> a + b
MUL = ['d_product', X]                # row [a, b] -> a * b
RSUB = ['d_head', ['delta', X]]       # row [a, b] -> b - a
MAXB = ['d_max', X]                   # row [a, b] -> max(a, b)  (COMPOSE-1b partial-constraint lookup)
MINB = ['d_min', X]                   # row [a, b] -> min(a, b)
NONINV = (['d_max', X], ['d_min', X], ['d_mod', ['d_head', X], ['d_last', X]], ['d_mod', ['d_last', X], ['d_head', X]],
          ['subtract', ['d_mul', ['d_head', X], ['d_head', X]], ['d_last', X]])


def _isint(v):
    return type(v) is int


def combine(body, qa, qb):
    """The element-wise combination of two branches. rep 'base' (default): e_mapi over zip with the row body read through
    d_tail(flatten(.)), in REI's own language (storable, recallable, library-eligible: CAPABILITY-0's construction-
    consolidation gap does not apply); exactly equal to e_mapn(body, zip(qa, qb)) wherever the latter is defined (kernel
    check, 3,000 random inputs x 15 programs, outputs and errors). rep 'typed': REI-best's e_mapn (an ablation)."""
    if SWITCHES.get('rep', 'base') == 'typed':
        return ['e_mapn', body, ['zip', qa, qb]]
    return ['e_mapi', cosmos.substitute(body, ROW), ['zip', qa, qb]]


def default_body_synth(rows, targets):
    """STAND-IN, TO BE REPLACED by LANG-2b's shared synthesizer (rei/induce.py `synthesize`, MBX branch 5789b3c; owner:
    MBX). A row body f with f([a, b]) == y for every triple, from a small fixed vocabulary. Used only by the pairing
    ablation (switch `pair`) and only while `synth` is 'standin'."""
    for b in (ADD, MUL, RSUB) + NONINV:
        try:
            if all(cosmos.execute(b, r, {}) == y for r, y in zip(rows, targets)):
                return b
        except ERR:
            continue
    return None


def induce_body_synth(rows, targets, deadline=None):
    """Adapter to LANG-2b's shared interface (switch synth='induce'): rows [a, b] become variables a = d_head(row),
    b = d_last(row) and the body comes from rei.induce.synthesize (smallest first, deterministic, charged as an
    enumerator by induce itself). None if rei.induce is not importable (it lives on the MBX branch until merged)."""
    try:
        from rei import induce
    except ImportError:
        return None
    g = induce.Grammar(variables=[('a', ['d_head', X]), ('b', ['d_last', X])], constants=list(range(0, 11)))
    b = induce.Budget(deadline=deadline if deadline is not None else _clock() + 0.05)
    return induce.synthesize([{'a': r[0], 'b': r[1]} for r in rows], list(targets), g, b)


BODY_SYNTH = default_body_synth
# NEURO-C hook (docs/research/neuro-c-proposal.md): RANKER(same, ys) -> ordered list of (i, j) index pairs into `same`
# (at most 100), replacing ONLY the bounded-pairing order of the remainder; exact inverse lookups always run first.
# None (default): the current smallest-first pairing of the PAIR_K smallest entries, unchanged.
RANKER = None


# ---- metering (as rei/const1.py) ------------------------------------------------------------------------------------
def _charge(k, n=1):
    from rei import work
    m = work.active()
    if m is not None and n:
        m.charge(k, n)


def _clock():
    from rei import solver
    return solver.time.perf_counter()


@contextlib.contextmanager
def typed_ctx():
    """REI-best's typed row operators (e_map, e_mapn, e_filter), installed only if absent."""
    from exnihilo import typed
    if all(n in cosmos.HIGHER for n in typed.SPECS):
        yield
    else:
        with typed.installed():
            yield


def fits(p, cases):
    with typed_ctx():
        try:
            return native_run.fits(cosmos.execute, p, cases)
        except ERR:
            return False


# ---- the stage -------------------------------------------------------------------------------------------------------
class _Out(Exception):
    pass


def stage(rei, task, seconds, offer=None):
    global LAST
    from exnihilo import backward
    from rei import stage_pools
    from rei.solver import ab_ctx
    t0 = _clock(); deadline = t0 + seconds
    st = {'p_A': 0, 'p_forced': 0, 'p_postings_read': 0, 'p_rarest_total': 0, 'p_survivors': 0, 'p_comparisons': 0,
          'p_index_entries': 0, 'p_self': 0, 'p_worst_case': 0,
          'pool_generated': 0, 'table': 0, 'lists': 0, 'buckets': 0, 'table_key_bytes': 0, 'concepts': 0,
          'visited': 0, 'probes': 0, 'hits': 0, 'witness_goals': 0, 'witness_hits': 0, 'pairs': 0, 'verified': 0,
          'found': None, 'how': None, 'exhausted': False, 'switches': dict(SWITCHES)}
    LAST = st
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    if not all(isinstance(y, list) for y in ys) or not all(isinstance(x, list) for x in xs):
        return None
    with ab_ctx():
        end = stage_pools.real_deadline(seconds)          # None: only charged work limits this call
        e = stage_pools.enumerator(xs, 'compose1', task['cases'], end)
        e.run(0.0)
        e.run(max(0.0, FORWARD * seconds))
        st['pool_generated'] = len(e.trials)
        progs = [t['program'] for t in e.trials]
        with typed_ctx():                                 # once for all of them; fits() installs the same operators for each
            i, how = native_run.first_fit(cosmos.execute, progs, task['cases'], stage_pools.left(end))
        if how == 'fits':
            st.update(found='forward', how='forward'); return progs[i]
        if how == 'time':
            st['exhausted'] = True; return None
        tab, nums, lists = backward.build_table(e)
        if stage_pools.left(end) == 0.0:
            st['exhausted'] = True; return None
        if SWITCHES['concepts']:
            if getattr(rei, 'ctx', None) is not None:
                names = sorted(getattr(rei, '_last_offer', None) or [])
            else:
                names = sorted(offer if offer is not None else rei.names())
            for n in names:
                q = [n, list(IDENT)]
                try:
                    vals = native_run.run_all(cosmos.execute, q, xs)
                    k = dump(vals)
                except ERR:
                    continue
                if k not in tab and all(isinstance(v, list) for v in vals):
                    tab[k] = q; lists.append((vals, q)); st['concepts'] += 1
        st['table'] = len(tab); st['lists'] = len(lists); st['table_key_bytes'] = sum(len(k) for k in tab)
        lists = sorted(lists, key=lambda e: (size(e[1]), dump(e[1])))
        _charge('witness_ops', len(lists))                # index construction: one insertion per list entry
        by_len = {}
        for vals, q in lists:
            by_len.setdefault(tuple(len(v) for v in vals), []).append((vals, q))
        st['buckets'] = len(by_len)
        ylen = tuple(len(y) for y in ys)
        wit = None
        if SWITCHES['witness'] and rei.g.witness_ids('active'):
            from exnihilo import witnesses as W
            with W.substrate():
                wit = backward.Backward(tab, nums, lists, rei.g._runtime_witnesses(), ops=0, deadline=None)

        def lookup(B):
            st['probes'] += 1; _charge('witness_ops')
            try:
                q = tab.get(dump(B))
            except ERR:
                q = None
            if q is not None:
                st['hits'] += 1; return q
            if wit is not None:
                st['witness_goals'] += 1
                wit.ops_budget = wit.ops + WIT_GOAL_OPS; wit.deadline = deadline
                try:
                    r = wit.solve(B, 1)
                except backward.Budget:
                    r = None
                except ERR:
                    r = None
                if r is not None:
                    st['witness_hits'] += 1; return r[0]
            return None

        def check(p, how):
            st['verified'] += 1
            if EXCLUDE and dump(p) in EXCLUDE:            # MH2: an alternative composition must differ from these
                return
            if fits(p, task['cases']):
                st.update(found=p[0], how=how); raise _Out(p)

        def cands(pred):
            """Entries that can be a branch: via the length index, or by scanning the whole pool (index off)."""
            if SWITCHES['index']:
                for key in sorted(by_len):
                    if pred(key):
                        yield from by_len[key]
            else:                                         # same candidates, found by testing every pool entry
                for ent in lists:
                    _charge('witness_ops')
                    if pred(tuple(len(v) for v in ent[0])):
                        yield ent
        try:
            if SWITCHES['concat']:
                for vals, q in cands(lambda k: all(a <= b for a, b in zip(k, ylen))):
                    st['visited'] += 1
                    if st['visited'] % 64 == 0 and _clock() > deadline:
                        raise TimeoutError
                    if not all(len(a) <= len(y) for a, y in zip(vals, ys)) or all(len(a) == 0 for a in vals):
                        continue
                    if all(len(a) == len(y) for a, y in zip(vals, ys)):
                        continue                                     # A == y or not a split
                    _charge('witness_ops')
                    if all(dump(y[:len(a)]) == dump(a) for a, y in zip(vals, ys)):
                        qb = lookup([y[len(a):] for a, y in zip(vals, ys)])
                        if qb is not None:
                            check(['concat', q, qb], 'prefix')
                    if all(dump(y[len(y) - len(a):]) == dump(a) for a, y in zip(vals, ys)):
                        qb = lookup([y[:len(y) - len(a)] for a, y in zip(vals, ys)])
                        if qb is not None:
                            check(['concat', qb, q], 'suffix')
            if SWITCHES['zipn'] and all(all(_isint(v) for v in y) for y in ys):
                same = [(vals, q) for vals, q in cands(lambda k: k == ylen)
                        if all(all(_isint(v) for v in a) for a in vals)]
                pidx = _partial_index(same, st) if SWITCHES['partial'] else None
                for i, (vals, q) in enumerate(same):
                    st['visited'] += 1
                    if i % 64 == 0 and _clock() > deadline:
                        raise TimeoutError
                    n = sum(len(y) for y in ys)
                    _charge('visits_logical', 3 * n)
                    for B, prog in (([[b - a for a, b in zip(av, y)] for av, y in zip(vals, ys)], lambda qb: combine(ADD, q, qb)),
                                    ([[b + a for a, b in zip(av, y)] for av, y in zip(vals, ys)], lambda qb: combine(RSUB, q, qb)),
                                    ([[a - b for a, b in zip(av, y)] for av, y in zip(vals, ys)], lambda qb: combine(RSUB, qb, q))):
                        qb = lookup(B)
                        if qb is not None:
                            check(prog(qb), 'complement')
                    if all(all(a != 0 and b % a == 0 for a, b in zip(av, y)) for av, y in zip(vals, ys)):
                        _charge('visits_logical', n)
                        qb = lookup([[b // a for a, b in zip(av, y)] for av, y in zip(vals, ys)])
                        if qb is not None:
                            check(combine(MUL, q, qb), 'complement')
                    if pidx is not None:                 # COMPOSE-1b: same candidate A, partial constraints
                        _partial_one(i, same, ys, st, check, pidx)
                if SWITCHES['pair']:
                    top = same[:PAIR_K]
                    order = ([(i, j) for i in range(len(top)) for j in range(i + 1, len(top))] if RANKER is None
                             else list(RANKER(same, ys))[:100])
                    src = top if RANKER is None else same
                    for i, j in order:
                        (av, qa), (bv, qb) = src[i], src[j]
                        if True:
                            st['pairs'] += 1
                            if _clock() > deadline:
                                raise TimeoutError
                            rows = [[a, b] for A, Bv in zip(av, bv) for a, b in zip(A, Bv)]
                            tg = [v for y in ys for v in y]
                            _charge('visits_logical', len(rows))
                            for qa_, qb_, rows_ in ((qa, qb, rows), (qb, qa, [[b, a] for a, b in rows])):
                                body = (induce_body_synth(rows_, tg, deadline) if SWITCHES['synth'] == 'induce'
                                        else BODY_SYNTH(rows_, tg))
                                if body is not None:
                                    check(combine(body, qa_, qb_), 'pair')
        except _Out as o:
            return o.args[0]
        except TimeoutError:
            st['exhausted'] = True
    return None


# ---- COMPOSE-1b: partial-constraint lookup (docs/research/compose-1b-prereg.md, frozen) -------------------------------
def _constraints(body, av, yv):
    """Per position of one case: ('f', value) forced, ('le'|'ge'|'any', y) free, or None if A is rejected."""
    out = []
    for a, y in zip(av, yv):
        if body == 'max':
            if a > y: return None
            out.append(('f', y) if a < y else ('le', y))
        elif body == 'min':
            if a < y: return None
            out.append(('f', y) if a > y else ('ge', y))
        else:                                                    # multiplication (correction 1)
            if a != 0:
                if y % a: return None
                out.append(('f', y // a))
            elif y == 0:
                out.append(('any', None))
            else:
                return None
    return out


def _partial_index(same, st):
    """Inverted index (case, position, value) -> entry indices over the length-matched integer pool (charged per
    insertion). Worst case: a posting list holds the whole pool, so work over all A can approach |same|^2 (correction 3)."""
    post = {}
    for i, (vals, q) in enumerate(same):
        for c, v in enumerate(vals):
            for j, x in enumerate(v):
                post.setdefault((c, j, x), []).append(i)
                st['p_index_entries'] += 1
    _charge('witness_ops', st['p_index_entries'])
    st['p_worst_case'] += len(same) * len(same)
    return post


def _partial_one(ia, same, ys, st, check, post):
    """For candidate A = same[ia] and body in (max, min, *): forced values of B are looked up rarest posting list first;
    survivors are checked on the free positions, then verified. No forced position: A itself is admissible (A = y) and
    is verified alone (correction 2)."""
    av, qa = same[ia]
    for name, body in (('max', MAXB), ('min', MINB), ('mul', MUL)):
        cons = [_constraints(name, a, y) for a, y in zip(av, ys)]
        if any(c is None for c in cons):
            continue
        st['p_A'] += 1
        forced = [(c, j, k[1]) for c, cc in enumerate(cons) for j, k in enumerate(cc) if k[0] == 'f']
        st['p_forced'] += len(forced)
        if not forced:                                           # A = y: A alone is admissible
            st['p_self'] += 1
            check(qa, 'partial-self'); continue
        lists = sorted((post.get(key, []) for key in forced), key=len)
        st['p_rarest_total'] += len(lists[0])
        cand = set(lists[0]); read = len(lists[0])
        for l in lists[1:]:
            if not cand:
                break
            read += len(l)
            cand &= set(l)
        st['p_postings_read'] += read
        _charge('witness_ops', read)                           # every posting entry read is charged
        for ib in sorted(cand):
            bv, qb = same[ib]
            ok = True
            for cc, b in zip(cons, bv):
                for (kind, y), x in zip(cc, b):
                    if kind == 'f':
                        continue
                    st['p_comparisons'] += 1
                    if (kind == 'le' and x > y) or (kind == 'ge' and x < y):
                        ok = False; break
                if not ok:
                    break
            _charge('witness_ops', 1)
            if ok:
                st['p_survivors'] += 1
                check(combine(body, qa, qb), 'partial')


# ---- integration -----------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def installed(S=False, share=None, **switches):
    """Switch the COMPOSE stage on for the block (other switches select its parts). S False: nothing is patched."""
    global SHARE
    from rei import solver
    old = dict(SWITCHES), SHARE
    SWITCHES.update(S=S, **switches)
    if share is not None:
        SHARE = share
    saved = []
    if S:
        real_solve = solver.Rei._solve

        def _solve(self, task, seconds, offer=None):
            if SKIP[0]:                                  # MULTIHYP's component-alone alternative runs bypass this stage
                return real_solve(self, task, seconds, offer)
            from rei import portfolio
            if portfolio.PORTFOLIO != '0' and portfolio.executor() is not None:
                return real_solve(self, task, seconds, offer)   # PARALLEL-B: the stage is the portfolio's first member
            t0 = _clock()
            self._load_memory()
            p = stage(self, {'cases': task['cases']}, SHARE * seconds, offer)
            if p is not None:
                def ok(cases, p=p):
                    from rei.solver import ab_ctx
                    with ab_ctx():
                        return fits(p, cases)
                return {'program': p, 'via': 'compose1', 'ok': ok}
            return real_solve(self, task, max(0.0, seconds - (_clock() - t0)), offer)
        saved.append((solver.Rei, '_solve', real_solve)); solver.Rei._solve = _solve
        if SWITCHES.get('nolib'):
            # P-1b-NL (COMPOSE-1b Stage B interference diagnostic): a COMPOSE-route program is learned as usual (episodic
            # pool, semantic memory, CTX procedural store) but kept out of library consolidation, whose candidates come
            # from rei.solutions (and, under CTX, the context's solutions_of)
            real_learn = solver.Rei.learn

            def learn(self, task, program, via=None, source='experience'):
                out = real_learn(self, task, program, via, source)
                if via == 'compose1' and program is not None:
                    k = dump(program)
                    self.solutions[:] = [q for q in self.solutions if dump(q) != k]
                    ctx = getattr(self, 'ctx', None)
                    if ctx:
                        for key, lst in ctx.get('solutions_of', {}).items():
                            lst[:] = [q for q in lst if dump(q) != k]
                    self.nolib_kept = getattr(self, 'nolib_kept', 0) + 1
                return out
            saved.append((solver.Rei, 'learn', real_learn)); solver.Rei.learn = learn
    try:
        yield
    finally:
        for obj, attr, val in reversed(saved):
            setattr(obj, attr, val)
        SWITCHES.clear(); SWITCHES.update(old[0]); SHARE = old[1]
