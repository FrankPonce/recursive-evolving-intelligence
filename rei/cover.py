"""COVER: EUSolver-style divide-and-conquer body synthesis (Alur, Radhakrishna and Udupa, "Scaling Enumerative Program
Synthesis via Divide and Conquer", TACAS 2017, Algorithms 2 and 3). Design: docs/research/cover-1.md. Default OFF.

    synthesize(rows, targets, grammar, budget)     the same signature as LANG-2b's induce.synthesize (a drop-in; also
                                                   usable behind HOLE-1's SOLVERS and lang-str's typed synthesize)
  1. TERM SOLVER: enumerate terms bottom-up over the grammar (variables, constants, LANG-2b's number operators, smallest
     first, observationally deduplicated on the rows). Each term gets a COVER: the set (bitset) of rows it is correct
     on. Only the cheapest term per distinct cover is kept as a label (later equivalents are stored for repair, as the
     paper's Eq map). A term correct on ALL rows ends the search at once: a plain body is always preferred (no
     unnecessary branch). Otherwise enumeration continues until the kept covers jointly cover every row, then for
     EXTRA_TERMS more candidates (the paper's Remark 1).
  2. PREDICATES over the grammar's variables, in order of size (data-derived literals before others, so arbitrary
     literals are penalized): v == c, v > c (c between consecutive data values: CONST-1-style thresholds), v mod k == r
     (k = 2..MAX_MOD: CONST-1-style residues), v == w, v > w.
  3. UNIFIER: the multi-label decision tree learner (Algorithm 3) with the paper's information-gain heuristic (labels
     weighted by cover size); depth at most MAX_DT_DEPTH; every leaf must hold at least MIN_LEAF distinct rows (a guard
     must not isolate a single exception: memorization); among the terms covering a leaf, the smallest.
  4. The expression is nested d_ifn(predicate, left, right); it reproduces every row by construction (each leaf term is
     correct on its rows; the predicates partition the rows). deduce then verifies the whole program on the kernel.
Sound pruning: rows with identical variable values but different targets make the problem unsolvable for ANY
function of those variables, conditional or not, so None is returned at once.

Charging (work mode): per candidate term `generated` + `executed` + `visits_logical` (nodes x rows), as LANG-2b; per
predicate `generated` + `visits_logical` (rows); per decision-tree node `visits_logical` (rows x terms). Deadlines are
the caller's budget deadline (deduce's clock). Statistics in STATS (recorded only).

Switch: `installed()` replaces induce.synthesize, scoped. `member(...)` is the PARALLEL-B portfolio member;
rei.sm_plugins:cover is the cross1 plugin.
"""
from __future__ import annotations

import contextlib
import math

from rei import induce as I
from rei import induce_cond as _C  # noqa: E402  (imported at load: its capture of the original is shared)

EXTRA_TERMS = 256        # candidates enumerated after the kept covers first cover every row (Remark 1)
MAX_DT_DEPTH = 3         # decision-tree depth bound (at most 2^3 leaves)
MIN_LEAF = 2             # distinct rows per leaf
# COVER-3 strict acceptance (opt-in; experiments/COVER-3/RULE.md). Derived from the structure of COVER-2's new wrong fits
# (row fields only): a tree with >= 2 predicates may use only small literals (|c| <= LIT_MAX) in its predicates and
# constant leaves, and no residue predicate; a violating tree is relearned from the allowed predicates / labels, else
# rejected. Single-predicate trees are unrestricted. STRICT_MIN_LEAF raises the per-piece support when STRICT is on.
STRICT = False
LIT_MAX = 10
STRICT_MIN_LEAF = 2
# COVER-4 structural regularization (opt-in; experiments/COVER-4/RULE.md): RANK competing exact-fit trees by
#   C(P) = L(P) + LAM * literal bits + MU * depth + RHO * predicate complexity + NU * low-support leaves
# (L = nodes; literal bits = log2(|c| + 1) + 1 per literal in a predicate or a constant leaf, so `x > 95` costs more than
# `x > 5` but stays available; predicate complexity 1, residue 2; a leaf is low-support with < LOW_SUPPORT distinct rows),
# and require STABILITY outside the finite-table regime: the tree's variant is rebuilt on 3 deterministic folds of the
# rows (row i in fold i % 3) and must predict the omitted rows with mean accuracy >= STAB_MIN. In the finite-table
# regime (every variable takes <= FINITE_VALUES distinct values: a finite machine's table, where every row is its own
# entry and held-out rows are unpredictable by design) stability is not required. Visible rows only.
RANK = False
LAM, MU, RHO, NU = 1.0, 1.0, 1.0, 3.0
LOW_SUPPORT = 3
STAB_MIN = 0.75
FINITE_VALUES = 6
RANK_CHOICE = {}         # variant chosen by COVER-4 (recorded only)
_META = {}               # id(term) -> ('lit', value) for constant labels and literal predicates, ('residue', k) for residues
MAX_MOD = 5
MAX_TERMS = 64           # labels kept (distinct covers)
if not hasattr(I, '_rei_original_synthesize'):   # ONE capture of LANG-2b's own synthesize, shared by every wrapper
    I._rei_original_synthesize = I.synthesize      # (set on the module object at first import; rei/induce.py untouched)
BASE = I._rei_original_synthesize                  # never a patched wrapper, whatever the import order
STATS = {'calls': 0, 'plain': 0, 'conditional': 0, 'none': 0, 'terms': 0, 'preds': 0, 'unsolvable': 0}


def _K(c):
    from rei.deduce import K
    return K(c)


def _charge(gen=0, exe=0, vis=0):
    m = I._meter()
    if m is None:
        return
    if gen:
        m.charge('generated', gen)
    if exe:
        m.charge('executed', exe)
    if vis:
        m.charge('visits_logical', vis)
    if m.defer and m.limit is not None and m.units() > m.limit:
        from rei.work import WorkExhausted
        raise WorkExhausted('candidate')


class _Stop(Exception):
    pass


# ---- 1. term solver --------------------------------------------------------------------------------------------------
def _terms(rows, targets, grammar, budget):
    """Bottom-up enumeration with covers. Returns (labels, full): labels = [(cover bitmask, size, term)], one per distinct
    cover (cheapest first); full = a term correct on every row, or None."""
    n = len(rows)
    allmask = (1 << n) - 1
    names = [nm for nm, _ in grammar.variables]
    seen, by_size, labels, union = set(), {}, {}, 0
    want = targets
    extra = [None]
    spent = [0]

    def cover_of(vals):
        m = 0
        for i, (v, t) in enumerate(zip(vals, want)):
            if v == t:
                m |= 1 << i
        return m

    def add(vals, term, size):
        nonlocal union
        if vals is None or vals in seen:
            return None
        seen.add(vals); by_size.setdefault(size, []).append((vals, term))
        spent[0] += 1
        if spent[0] % 64 == 0 and I._clock() > budget.deadline:
            raise _Stop
        if spent[0] >= budget.max_candidates:
            raise _Stop
        c = cover_of(vals)
        if c == allmask:
            return term
        if c and c not in labels and len(labels) < MAX_TERMS:
            labels[c] = (size, term)
            union |= c
        if union == allmask:
            if extra[0] is None:
                extra[0] = spent[0]
            elif spent[0] - extra[0] >= EXTRA_TERMS:
                raise _Stop
        return None

    def charge(size):
        _charge(gen=1, exe=1, vis=size * n)

    full = None
    try:
        for nm, term in grammar.variables:
            charge(1)
            hit = add(tuple(r[nm] for r in rows), term, 1)
            if hit is not None:
                raise _Found(hit)
        consts = set()
        for c in grammar.constants:
            vals = (c,) * n
            consts.add(vals); charge(1)
            kt = _K(c); _META[id(kt)] = ('lit', c)
            add(vals, kt, 1)                        # a constant is a legitimate LEAF label (a reset, a wall)
        ops = tuple(grammar.ops) + tuple(grammar.extra_ops)
        for size in range(2, grammar.max_size + 1):
            for sa in sorted(range(1, size - 1), key=lambda k: (min(k, size - 1 - k), -k)):
                sb = size - 1 - sa
                la, lb = list(by_size.get(sa, [])), list(by_size.get(sb, []))
                for ia, (va, ta) in enumerate(la):
                    for ib, (vb, tb) in enumerate(lb):
                        if va in consts and vb in consts:
                            continue
                        for op in ops:
                            if op.arity != 2 or (op.commutative and (sa > sb or (sa == sb and ia > ib))):
                                continue
                            charge(size)
                            out = []
                            for a, b in zip(va, vb):
                                r = op.fn(a, b)
                                if r is None:
                                    out = None; break
                                out.append(r)
                            if out is None:
                                continue
                            hit = add(tuple(out), op.build(ta, tb), size)
                            if hit is not None:
                                raise _Found(hit)
            for op in ops:
                if op.arity != 1:
                    continue
                for vals, term in list(by_size.get(size - 1, [])):
                    if vals in consts:
                        continue
                    charge(size)
                    out = tuple(op.fn(v) for v in vals)
                    if any(v is None for v in out):
                        continue
                    hit = add(out, op.build(term), size)
                    if hit is not None:
                        raise _Found(hit)
    except _Found as f:
        full = f.term
    except _Stop:
        pass
    lab = sorted(((c, s, t) for c, (s, t) in labels.items()), key=lambda x: (x[1], -bin(x[0]).count('1')))
    return lab, full


class _Found(Exception):
    def __init__(self, term):
        super().__init__(); self.term = term


# ---- 2. predicates -----------------------------------------------------------------------------------------------------
def _preds(rows, grammar):
    """(size, test, term), smaller first; data-derived constants before others (literal penalty)."""
    names = [nm for nm, _ in grammar.variables]
    terms = dict(grammar.variables)
    out = []
    # capabilities from DECLARED types when present (induce_cond.var_caps; chars and tokens are ints at run time)
    caps = {nm: _C.var_caps(rows, grammar, nm) for nm in names}
    ints = [nm for nm in names if all(type(r.get(nm)) is int for r in rows)]
    for nm in ints:
        vals = sorted({r[nm] for r in rows})
        if 'EQ' in caps[nm]:
            for v in vals:
                t = ['equal', terms[nm], _K(v)]; _META[id(t)] = ('lit', v)
                out.append((3, lambda r, nm=nm, v=v: r[nm] == v, t))
        if 'ORD' in caps[nm]:
            for a, b in zip(vals, vals[1:]):
                t = ['d_gt', terms[nm], _K(a)]; _META[id(t)] = ('lit', a)
                out.append((3, lambda r, nm=nm, a=a: r[nm] > a, t))
    for i, nm in enumerate(ints):
        for w in ints[i + 1:]:
            if 'EQ' in caps[nm] and 'EQ' in caps[w]:
                out.append((3, lambda r, nm=nm, w=w: r[nm] == r[w], ['equal', terms[nm], terms[w]]))
            if 'ORD' in caps[nm] and 'ORD' in caps[w]:
                out.append((3, lambda r, nm=nm, w=w: r[nm] > r[w], ['d_gt', terms[nm], terms[w]]))
                out.append((3, lambda r, nm=nm, w=w: r[w] > r[nm], ['d_gt', terms[w], terms[nm]]))
    for nm in [x for x in ints if 'ARITH' in caps[x]]:
        for k in range(2, MAX_MOD + 1):
            for rr in range(k):
                t = ['equal', ['d_mod', terms[nm], _K(k)], _K(rr)]; _META[id(t)] = ('residue', k)
                out.append((5, lambda r, nm=nm, k=k, rr=rr: r[nm] % k == rr, t))
    out.sort(key=lambda x: x[0])
    return out


# ---- 3. unifier: multi-label decision tree (Algorithm 3, information gain) ---------------------------------------------
def _entropy(idx, labels):
    """H(pts') with the paper's label probabilities (a point's label is drawn among the terms covering it, weighted by
    |cover[t] cap pts'|)."""
    if not idx:
        return 0.0
    sub = set(idx)
    w = [len(sub & c) for c in labels]
    p = [0.0] * len(labels)
    for pt in idx:
        tot = sum(w[j] for j, c in enumerate(labels) if pt in c)
        if tot:
            for j, c in enumerate(labels):
                if pt in c:
                    p[j] += w[j] / tot
    n = len(idx)
    return -sum((q / n) * math.log2(q / n) for q in p if q > 0)


def _learn(idx, labels, terms, preds, rows, names, depth):
    for j, c in enumerate(labels):                     # a single label covering the node (labels: smallest first)
        if set(idx) <= c:
            return ('leaf', terms[j])
    if depth >= MAX_DT_DEPTH or not preds:
        return None
    _charge(vis=len(idx) * len(labels))
    best = None
    for pi, (size, test, term) in enumerate(preds):
        yes = [i for i in idx if test(rows[i])]
        no = [i for i in idx if not test(rows[i])]
        if not yes or not no:
            continue
        if _distinct(yes, rows, names) < MIN_LEAF or _distinct(no, rows, names) < MIN_LEAF:
            continue
        g = (len(yes) * _entropy(yes, labels) + len(no) * _entropy(no, labels)) / len(idx)
        key = (g, size, pi)                            # lower weighted entropy = higher gain; then smaller predicate
        if best is None or key < best[0]:
            best = (key, pi, yes, no)
    if best is None:
        return None
    _, pi, yes, no = best
    rest = preds[:pi] + preds[pi + 1:]
    L = _learn(yes, labels, terms, rest, rows, names, depth + 1)
    if L is None:
        return None
    R = _learn(no, labels, terms, rest, rows, names, depth + 1)
    if R is None:
        return None
    return ('node', preds[pi][2], L, R)


def _distinct(idx, rows, names):
    return len({tuple(rows[i][n] for n in names) for i in idx})


def _expr(t):
    return t[1] if t[0] == 'leaf' else ['d_ifn', t[1], _expr(t[2]), _expr(t[3])]


# ---- the synthesizer ---------------------------------------------------------------------------------------------------
def synthesize(rows, targets, grammar, budget, base=None):
    """`base` is accepted for interface parity with induce_cond / lang-str's typed synthesize; COVER's term solver is its
    own bottom-up enumerator, so it is not used here."""
    STATS['calls'] += 1
    _META.clear()
    if not rows or any(type(t) is not int for t in targets):
        return None
    names = [nm for nm, _ in grammar.variables]
    uniq, utarg, seen = [], [], {}
    for r, t in zip(rows, targets):
        k = tuple(r[nm] for nm in names)
        if k in seen:
            if seen[k] != t:
                STATS['unsolvable'] += 1               # sound: no function of these variables, conditional or not
                return None
            continue
        seen[k] = t; uniq.append(r); utarg.append(t)
    labels3, full = _terms(uniq, tuple(utarg), grammar, budget)
    STATS['terms'] += len(labels3)
    if full is not None:
        STATS['plain'] += 1
        return full
    if not labels3 or I._clock() > budget.deadline:
        STATS['none'] += 1
        return None
    covers = [{i for i in range(len(uniq)) if c >> i & 1} for c, _, _ in labels3]
    union = set().union(*covers)
    if len(union) < len(uniq):
        STATS['none'] += 1
        return None
    preds = _preds(uniq, grammar)
    _charge(gen=len(preds), vis=len(preds) * len(uniq))
    STATS['preds'] += len(preds)
    terms_ = [t for _, _, t in labels3]
    if RANK:
        try:
            return _ranked(uniq, names, covers, terms_, preds)
        finally:
            _META.clear()
    global MIN_LEAF
    keep_leaf = MIN_LEAF
    if STRICT:
        MIN_LEAF = max(MIN_LEAF, STRICT_MIN_LEAF)
    try:
        tree = _learn(list(range(len(uniq))), covers, terms_, preds, uniq, names, 0)
        if STRICT and tree is not None and not _strict_ok(tree):
            STATS['strict_relearn'] = STATS.get('strict_relearn', 0) + 1
            ok = [i for i, t in enumerate(terms_) if not _big(t)]
            sp = [p for p in preds if not _big(p[2]) and _META.get(id(p[2]), ('',))[0] != 'residue']
            tree = _learn(list(range(len(uniq))), [covers[i] for i in ok], [terms_[i] for i in ok], sp, uniq, names, 0)
            if tree is not None and not _strict_ok(tree):
                tree = None
            if tree is None:
                STATS['strict_rejected'] = STATS.get('strict_rejected', 0) + 1
    finally:
        MIN_LEAF = keep_leaf
        _META.clear()
    if tree is None:
        STATS['none'] += 1
        return None
    STATS['conditional'] += 1
    return _expr(tree)


def _bits(c):
    import math
    return math.log2(abs(c) + 1) + 1


def _cost(tree, rows, names, covers, terms):
    """C(P) for a learned tree (with the leaf supports from the rows it was learned on)."""
    lit = comp = low = 0.0
    depth = [0]

    def walk(t, d, idx):
        nonlocal lit, comp, low
        if t[0] == 'leaf':
            depth[0] = max(depth[0], d)
            m = _META.get(id(t[1]))
            if m and m[0] == 'lit':
                lit += _bits(m[1])
            if _distinct(idx, rows, names) < LOW_SUPPORT:
                low += 1
            return
        m = _META.get(id(t[1]))
        if m:
            lit += _bits(m[1]) if m[0] == 'lit' else _bits(m[1]) + 1
            comp += 2 if m[0] == 'residue' else 1
        else:
            comp += 1
        test = t[4]
        walk(t[2], d + 1, [i for i in idx if test(rows[i])]); walk(t[3], d + 1, [i for i in idx if not test(rows[i])])
    walk(tree, 0, list(range(len(rows))))
    return _nodes(_expr(tree)) + LAM * lit + MU * depth[0] + RHO * comp + NU * low


def _nodes(t):
    return 1 + sum(_nodes(c) for c in t[1:] if isinstance(c, list)) if isinstance(t, list) else 0


def _learn_t(idx, labels, terms, preds, rows, names, depth):
    """_learn, keeping each node's predicate test (for cost and held-out evaluation): ('node', term, L, R, test)."""
    for j, c in enumerate(labels):
        if set(idx) <= c:
            return ('leaf', terms[j], j)
    if depth >= MAX_DT_DEPTH or not preds:
        return None
    _charge(vis=len(idx) * len(labels))
    best = None
    for pi, (size, test, term) in enumerate(preds):
        yes = [i for i in idx if test(rows[i])]; no = [i for i in idx if not test(rows[i])]
        if not yes or not no or _distinct(yes, rows, names) < MIN_LEAF or _distinct(no, rows, names) < MIN_LEAF:
            continue
        g = (len(yes) * _entropy(yes, labels) + len(no) * _entropy(no, labels)) / len(idx)
        if best is None or (g, size, pi) < best[0]:
            best = ((g, size, pi), pi, yes, no)
    if best is None:
        return None
    _, pi, yes, no = best
    rest = preds[:pi] + preds[pi + 1:]
    L = _learn_t(yes, labels, terms, rest, rows, names, depth + 1)
    R = _learn_t(no, labels, terms, rest, rows, names, depth + 1) if L is not None else None
    return None if R is None else ('node', preds[pi][2], L, R, preds[pi][1])


def _predict_ok(tree, row_i, rows, covers):
    t = tree
    while t[0] == 'node':
        t = t[2] if t[4](rows[row_i]) else t[3]
    return row_i in covers[t[2]]


def _ranked(rows, names, covers, terms, preds):
    """COVER-4: candidate trees from predicate / label variants, ranked by C(P), stability-checked; or None."""
    global MIN_LEAF
    n = len(rows)
    big = lambda t: _big(t)                                    # noqa: E731
    res = lambda p: _META.get(id(p[2]), ('',))[0] == 'residue'  # noqa: E731
    small_lab = [i for i, t in enumerate(terms) if not big(t)]
    variants = [('all', list(range(len(terms))), preds, MIN_LEAF),
                ('small-literals', small_lab, [p for p in preds if not big(p[2])], MIN_LEAF),
                ('no-residue', list(range(len(terms))), [p for p in preds if not res(p)], MIN_LEAF),
                ('small-no-residue', small_lab, [p for p in preds if not big(p[2]) and not res(p)], MIN_LEAF),
                ('support-3', list(range(len(terms))), preds, max(MIN_LEAF, 3))]
    finite = all(len({r[nm] for r in rows}) <= FINITE_VALUES for nm in names)
    cands, seen = [], set()
    keep = MIN_LEAF
    try:
        for name, labs, ps, ml in variants:
            MIN_LEAF = ml
            cov = [covers[i] for i in labs]; tm = [terms[i] for i in labs]
            tree = _learn_t(list(range(n)), cov, tm, ps, rows, names, 0)
            if tree is None:
                continue
            key = __import__('json').dumps(_expr(tree))
            if key in seen:
                continue
            seen.add(key)
            c = _cost(tree, rows, names, cov, tm)
            stab = 1.0
            if not finite:                                    # rebuild on 3 folds, test on the omitted rows
                accs = []
                for k in range(3):
                    train = [i for i in range(n) if i % 3 != k]; test_ = [i for i in range(n) if i % 3 == k]
                    if not test_:
                        continue
                    t2 = _learn_t(train, cov, tm, ps, rows, names, 0)
                    accs.append(0.0 if t2 is None else sum(_predict_ok(t2, i, rows, cov) for i in test_) / len(test_))
                stab = sum(accs) / len(accs) if accs else 1.0
            cands.append((c, name, stab, tree))
    finally:
        MIN_LEAF = keep
    STATS['rank_candidates'] = STATS.get('rank_candidates', 0) + len(cands)
    ok = [x for x in cands if x[2] >= STAB_MIN]
    if not ok:
        STATS['rank_rejected'] = STATS.get('rank_rejected', 0) + (1 if cands else 0)
        STATS['none'] += 1
        return None
    c, name, stab, tree = min(ok, key=lambda x: (x[0], x[1]))
    STATS['conditional'] += 1
    RANK_CHOICE[name] = RANK_CHOICE.get(name, 0) + 1
    return _expr(tree)


def _big(t):
    m = _META.get(id(t))
    return m is not None and m[0] == 'lit' and abs(m[1]) > LIT_MAX


def _strict_ok(tree):
    """COVER-3: a tree with >= 2 predicates uses no large literal (predicate or constant leaf) and no residue."""
    preds, leaves = [], []

    def walk(t):
        if t[0] == 'leaf':
            leaves.append(t[1])
        else:
            preds.append(t[1]); walk(t[2]); walk(t[3])
    walk(tree)
    if len(preds) < 2:
        return True
    return not any(_big(p) or _META.get(id(p), ('',))[0] == 'residue' for p in preds) and not any(_big(l) for l in leaves)


COND_SHARE = 0.5         # combined(): COND-1's share of the remaining time; COVER gets the rest


def combined(rows, targets, grammar, budget, base=None):
    """COND-1 first (top-down, constant-side guard splits: cheap, strong on state-machine transitions), then COVER on the
    remaining time (bottom-up multi-term covers: finds conditionals whose branches are both non-constant, e.g.
    x < 5 ? 2x : x - 3). The same signature as LANG-2b's synthesize."""
    C = _C
    now = I._clock()
    first = I.Budget(deadline=min(budget.deadline, now + COND_SHARE * max(0.0, budget.deadline - now)),
                     max_candidates=budget.max_candidates)
    body = C.synthesize(rows, targets, grammar, first, base=base)
    budget.spent += first.spent
    if body is not None or I._clock() > budget.deadline:
        return body
    rest = I.Budget(deadline=budget.deadline, max_candidates=budget.max_candidates)
    body = synthesize(rows, targets, grammar, rest)
    budget.spent += rest.spent
    return body


@contextlib.contextmanager
def installed(mode='cover'):
    """mode 'cover': COVER alone; 'combined': COND-1 then COVER."""
    old = I.synthesize
    I.synthesize = combined if mode == 'combined' else synthesize
    try:
        yield
    finally:
        I.synthesize = old


def member(task_visible, snapshot=None, meter=None, cancel=None, seconds=10.0, level='SM2'):
    """PARALLEL-B portfolio member (interface proposed in docs/status/2026-12-20-day.md section 4.4):
    member(task_visible, snapshot, meter, cancel) -> Candidate. Solves the VISIBLE task with REI (the snapshot REI if
    given, else a fresh one) under COND-1 + COVER (combined) with the SM hypotheses, charging `meter` (a rei.work.Meter; a fresh one if
    None). `cancel()` returning True stops the attempt at the next work charge. Candidate = {'program', 'via', 'units',
    'exhausted', 'member': 'cover'}; the program is verified on the visible cases only (hidden scoring is the caller's)."""
    from rei import work as W, deduce, induce_sm
    from rei.solver import Rei, language
    rei = snapshot if snapshot is not None else Rei()
    meter = meter if meter is not None else W.Meter()
    cls = type(meter)
    if cancel is not None:                             # cancellation at the next work charge: a subclass of the meter's
        class _Cancelable(cls):                        # own class (work mode's memo replay relies on Meter.charge being a
            def charge(self, k, n=1):                  # class attribute, so no instance attribute is set)
                if self._cancel():
                    raise W.WorkExhausted('cancelled')
                return cls.charge(self, k, n)
        meter._cancel = cancel
        meter.__class__ = _Cancelable
    st = contextlib.ExitStack()
    st.enter_context(installed('combined'))
    old = deduce.INDUCE
    deduce.INDUCE = induce_sm.SMInducer(level)
    st.callback(setattr, deduce, 'INDUCE', old)
    n0 = len(meter.solves)
    with st:
        lang = language() if snapshot is None else contextlib.nullcontext()
        with lang, rei.exam(), W.work_mode(meter):
            r = rei.solve({'cases': task_visible['cases']}, seconds)
    rec = meter.solves[-1] if len(meter.solves) > n0 else {}
    if cancel is not None:
        meter.__class__ = cls
        del meter._cancel
    return {'program': r['program'], 'via': r['via'], 'units': rec.get('units'), 'exhausted': rec.get('exhausted'),
            'member': 'cover'}
