"""Conditional bodies for LANG-2b's body synthesis (COND-1; docs/research/cond-1.md). Default OFF.

SM-0, SM-1 and the planning screen located one bottleneck: conditional transition bodies (reset, saturating, track, lock)
are outside I1's grammar (+ - * mod div abs, at most 7 nodes, no conditional). This module adds a conditional body form
WITHOUT touching rei/induce.py:

    synthesize(rows, targets, grammar, budget)      the same signature as induce.synthesize (a drop-in), so every caller
                                                    (I1's hypotheses, the SM hypotheses, HOLE-1's `fn` solver, and
                                                    lang-str's typed synthesize via its SOLVERS registry) can use it
  1. the base synthesizer (LANG-2b's, unchanged) on all rows; if it finds a body, that body is returned (no conditional
     is ever preferred to a plain body);
  2. otherwise a GUARD SPLIT: for guards over the grammar's variables, in a fixed order
       v == c   (c a value of v in the rows; most frequent first)
       v > c    (c between consecutive distinct values of v)
       v == w   (two variables, e.g. the state and the action)
     the rows split into guard-true and guard-false; each side must keep at least MIN_SIDE distinct rows; each side is
     synthesized by the base synthesizer (or, up to depth MAX_DEPTH, by a further split of the false side), and the body
     is d_ifn(guard, then, else). The first split whose two sides are both solved wins (smallest guards first).
Every combined body reproduces every row by construction (each side reproduces its own rows exactly).

Thresholds and guard constants use deduce's digit constants (K), or CONST-1's compact literals when CONST-1's switch A
is installed (`LITERAL` hook; 1 node and 1 fuel step per constant, which matters because d_ifn evaluates both branches).

Charging (work mode): the base synthesizer charges as in LANG-2b; each guard evaluated on the rows charges `generated`
once and `visits_logical` per row. The deadline is the caller's budget deadline (read from deduce's clock).

Switch: `installed()` replaces induce.synthesize, scoped (restored on exit). The cross1 plugin is rei.sm_plugins:conditional.
"""
from __future__ import annotations

import contextlib

from rei import induce as I

SELECT = 'first'        # 'first': the first split whose sides both fit (the measured COND-1); 'smallest': collect up to
                        # SELECT_MAX fitting splits and keep the smallest body (Occam; opt-in until measured)
SELECT_MAX = 4
MIN_SIDE = 2            # distinct rows each side of a guard must keep (a guard must not isolate a single exception)
MAX_DEPTH = 2           # nested splits on the false side
MAX_EQ_VALUES = 8       # equality guards per variable (most frequent values)
PLAIN_SHARE = 0.5       # fraction of the remaining time the plain (unconditional) attempt may use; the guards get the
                        # rest (a plain attempt that exhausts its grammar early leaves the remainder to the guards)
if not hasattr(I, '_rei_original_synthesize'):   # ONE capture of LANG-2b's own synthesize, shared by every wrapper
    I._rei_original_synthesize = I.synthesize      # (set on the module object at first import; rei/induce.py untouched)
BASE = I._rei_original_synthesize                  # never a patched wrapper, whatever the import order
LITERAL = None          # optional constant builder (CONST-1 A); None: deduce's digit constants
STATS = {'calls': 0, 'plain': 0, 'conditional': 0, 'none': 0, 'guards_tried': 0}


def _K(c):
    if LITERAL is not None:
        return LITERAL(c)
    from rei.deduce import K
    return K(c)


def _charge(rows):
    m = I._meter()
    if m is None:
        return
    m.charge('generated'); m.charge('visits_logical', rows)
    if m.defer and m.limit is not None and m.units() > m.limit:
        from rei.work import WorkExhausted
        raise WorkExhausted('candidate')


def var_caps(rows, grammar, name):
    """Capabilities of a body variable: from the DECLARED types when the grammar carries them (`grammar.var_caps`:
    name -> set of 'EQ' / 'ORD' / 'ARITH', filled by lang-str's typed synthesize from rei/seqtypes.caps_of), because chars
    and tokens are ints at run time and must not get thresholds or residues; otherwise (today's untyped integer grammars)
    a variable whose row values are all ints is an Int: EQ, ORD and ARITH."""
    declared = getattr(grammar, 'var_caps', None)
    if declared is not None:
        return frozenset(declared.get(name, ()))
    return frozenset({'EQ', 'ORD', 'ARITH'}) if all(type(r.get(name)) is int for r in rows) else frozenset()


def _guards(rows, grammar):
    names = [n for n, _ in grammar.variables]
    terms = dict(grammar.variables)
    caps = {n: var_caps(rows, grammar, n) for n in names}
    out = []
    for n in names:
        vals = [r[n] for r in rows if type(r.get(n)) is int]
        if len(vals) != len(rows) or 'EQ' not in caps[n]:      # constant equality: EQ, and an integer literal
            continue
        freq = {}
        for v in vals:
            freq[v] = freq.get(v, 0) + 1
        for v, _ in sorted(freq.items(), key=lambda t: (-t[1], abs(t[0]), t[0]))[:MAX_EQ_VALUES]:
            out.append((lambda r, n=n, v=v: r[n] == v, ['equal', terms[n], _K(v)]))
    for n in names:
        if 'ORD' not in caps[n] or not all(type(r.get(n)) is int for r in rows):
            continue                                            # thresholds need a meaningful order (not Tok / State)
        ds = sorted({r[n] for r in rows if type(r.get(n)) is int})
        for a, b in zip(ds, ds[1:]):
            if b - a >= 1:
                out.append((lambda r, n=n, a=a: r[n] > a, ['d_gt', terms[n], _K(a)]))
    for i, n in enumerate(names):
        for w in names[i + 1:]:
            if 'EQ' in caps[n] and 'EQ' in caps[w]:
                out.append((lambda r, n=n, w=w: r[n] == r[w], ['equal', terms[n], terms[w]]))
    return out


def _distinct(rows, names):
    return len({tuple(r[n] for n in names) for r in rows})


def _const(targets):
    """A constant side (LANG-2b's base synthesizer never returns a bare constant body, by design for maps; inside a
    guarded branch a constant is exactly what a reset or a saturation needs)."""
    v = targets[0]
    return _K(v) if type(v) is int and abs(v) <= 10 ** 6 else None


def _sub(budget):
    """A fresh LANG-2b Budget for one sub-synthesis: the same deadline (the time / work allowance still binds), its own
    candidate cap (the caller's cumulative cap would otherwise be spent by the plain attempt)."""
    return I.Budget(deadline=budget.deadline, max_candidates=budget.max_candidates)


def _side(rows, targets, grammar, budget, base):
    return _const(targets) if len(set(targets)) == 1 else base(rows, targets, grammar, _sub(budget))


def synthesize(rows, targets, grammar, budget, depth=0, base=None):
    """A body term reproducing every row (plain first, then a guarded conditional), or None. `base`: the plain
    synthesizer to wrap (default: LANG-2b's own; lang-str's typed synthesize passes itself)."""
    base = base or BASE
    if depth == 0:
        STATS['calls'] += 1
    now = I._clock()
    plain = I.Budget(deadline=min(budget.deadline, now + PLAIN_SHARE * max(0.0, budget.deadline - now)),
                     max_candidates=budget.max_candidates)
    body = base(rows, targets, grammar, plain)
    budget.spent += plain.spent
    if body is not None:
        if depth == 0:
            STATS['plain'] += 1
        return body
    if depth >= MAX_DEPTH or not rows or I._clock() > budget.deadline:
        if depth == 0:
            STATS['none'] += 1
        return None
    names = [n for n, _ in grammar.variables]
    # guards leaving a CONSTANT side first (the simplest conditional: a reset, a saturation, an absorbing state), then
    # the rest, each group in the fixed generation order (deterministic)
    gs = _guards(rows, grammar)
    sides = [[t for r, t in zip(rows, targets) if test(r)] for test, _ in gs]
    rest = [[t for r, t in zip(rows, targets) if not test(r)] for test, _ in gs]
    order = sorted(range(len(gs)), key=lambda i: (0 if (sides[i] and len(set(sides[i])) == 1) or
                                                  (rest[i] and len(set(rest[i])) == 1) else 1, i))
    _charge(len(rows) * len(gs))
    found = []
    for gi in order:
        test, gterm = gs[gi]
        if I._clock() > budget.deadline:
            break
        STATS['guards_tried'] += 1
        sel = [bool(test(r)) for r in rows]
        tr = [r for r, s in zip(rows, sel) if s]; tt = [t for t, s in zip(targets, sel) if s]
        fr = [r for r, s in zip(rows, sel) if not s]; ft = [t for t, s in zip(targets, sel) if not s]
        if _distinct(tr, names) < MIN_SIDE or _distinct(fr, names) < MIN_SIDE:
            continue                                  # a guard must not isolate a single exception (memorization)
        a = _side(tr, tt, grammar, budget, base)
        if a is None:
            continue
        b = _const(ft) if len(set(ft)) == 1 else synthesize(fr, ft, grammar, _sub(budget), depth + 1, base)
        if b is None:
            continue
        body = ['d_ifn', gterm, a, b]
        if SELECT != 'smallest':
            if depth == 0:
                STATS['conditional'] += 1
            return body
        found.append(body)
        if len(found) >= SELECT_MAX:
            break
    if found:
        if depth == 0:
            STATS['conditional'] += 1
        return min(found, key=lambda t: (_nodes(t), found.index(t)))      # smallest; ties: earlier guard
    if depth == 0:
        STATS['none'] += 1
    return None


def _nodes(t):
    return 1 + sum(_nodes(c) for c in t[1:] if isinstance(c, list)) if isinstance(t, list) else 0


@contextlib.contextmanager
def installed():
    old = I.synthesize
    I.synthesize = synthesize
    try:
        yield
    finally:
        I.synthesize = old
