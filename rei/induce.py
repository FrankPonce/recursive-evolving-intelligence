"""Higher-order body induction (LANG-2b; docs/research/lang-2b-prereg.md). Reference implementation, level I1.

REI's language already has higher-order operators whose bodies deduce cannot construct (CAPABILITY-0; CLASSIFY-V
witnesses). This module constructs such programs from the visible cases, deterministically, inside deduce's own share,
and returns ordinary REI programs: deduce verifies them on the visible cases and REI's ordinary acquisition stores them.

Pipeline (per structural chain state of deduce, depth <= MAX_DEPTH):
  1. structural hypotheses from observable properties of the visible cases only
       same length              h_map(body(x)), e_mapw(body(left, x, right))
       length - 1               d_init(e_mapw(body(x, right)))  and  d_tail(e_mapw(body(left, x)))   (both alignments kept)
       length - 2               d_tail(d_init(e_mapw(body(left, x, right))))
     the order of hypotheses is a pluggable function (ORDER), so that it can later be learned (strategic knowledge)
  2. local constraints: rows of the body's inputs -> target element, from the visible cases only; a hypothesis is kept
     only if the supervision is reliable (enough rows; the same row never maps to two targets)
  3. body synthesis (`synthesize`, the shared "body from local constraints" interface; COMPOSE-1 may call it): bottom-up
     enumeration of number expressions over the rows' variables with REI's own number operators and constants,
     observationally deduplicated on the rows, under an explicit work allowance, smallest body first
  4. reconstruction as an ordinary REI program (no new primitive); deduce checks it on every visible case

Charging (work mode): the synthesizer is an enumerator, charged like one, by the existing counters: 'generated' per
candidate, 'executed' per candidate evaluated on the rows, 'visits_logical' = candidate nodes x rows (the M1 rule:
children's visits are charged even though their values are reused). Deadlines are read from deduce's clock
(rei.deduce.time, virtual in work mode). Outside work mode nothing is charged and the wall clock governs, as for deduce.

Switch: rei.deduce.INDUCE is None by default (REI byte-identical). install('I1') / uninstall(), or `with enabled('I1')`.
No family templates, no reference-derived content. Levels I2-I4 extend HYPOTHESES / the grammar (prereg section 2).
"""
from __future__ import annotations

import contextlib
from dataclasses import dataclass, field

BOUND = 10 ** 12
MAX_DEPTH = 1                         # deduce chain depths at which induction is attempted (0: the input itself)
SHARE = {0: 0.30, 1: 0.15}            # fraction of deduce's remaining time one induction call may use, by chain depth
MIN_ROWS = 4                          # reliable supervision: at least this many body rows
MAX_BODY = 7                          # body size in grammar nodes (variables and constants count 1)
MAX_CANDIDATES = 200000               # hard cap per synthesis call (bounds wall-clock mode; in work mode the deadline binds)
OE_ROWS = 16                          # distinct rows used for observational equivalence; a match is verified on all rows
CHECK_EVERY = 64                      # candidates between clock reads (as the enumerator's batches)
X = ['input']


# ---- the body grammar ----------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Op:
    """A number operator of the body language: name, arity, value function (None = undefined), term builder."""
    name: str
    arity: int
    fn: object
    commutative: bool = False

    def build(self, *args):
        return [self.name, *args]


def _b(v):
    return v if v is None or (type(v) is int and abs(v) <= BOUND) else None


NUMBER_OPS = (
    Op('add', 2, lambda a, b: _b(a + b), True),
    Op('subtract', 2, lambda a, b: _b(a - b)),
    Op('d_mul', 2, lambda a, b: _b(a * b), True),
    Op('d_mod', 2, lambda a, b: a % b if b else None),
    Op('d_fdiv', 2, lambda a, b: a // b if b else None),
    Op('abs', 1, lambda a: abs(a)),
)


@dataclass
class Grammar:
    """Variables: (name, REI term reading it from the operator's body input). Constants: integer values (built with
    deduce.K). Ops: the number operators; `extra_ops` is where I4 adds acquired number -> number abstractions."""
    variables: list
    constants: list
    ops: tuple = NUMBER_OPS
    extra_ops: tuple = ()
    max_size: int = MAX_BODY


@dataclass
class Budget:
    deadline: float
    max_candidates: int = MAX_CANDIDATES
    spent: int = 0
    stats: dict = field(default_factory=lambda: {'generated': 0, 'executed': 0, 'visits': 0})


def _meter():
    from rei import work
    return work._ACTIVE[-1] if work._ACTIVE else None


def _clock():
    from rei import deduce
    return deduce.time.perf_counter()


def synthesize(rows, targets, grammar, budget):
    """The shared interface: a body term whose value on every row equals the target, or None.
    rows: list of dicts {variable name: int}; targets: list of ints (same length). Smallest body first; deterministic.
    Enumeration is observationally deduplicated on at most OE_ROWS distinct rows (charged per row used); a candidate that
    matches there is verified on all distinct rows (charged) before it is returned."""
    if not rows or any(type(t) is not int for t in targets):
        return None
    names = [n for n, _ in grammar.variables]
    uniq, utarg, seen_rows = [], [], {}
    for r, t in zip(rows, targets):
        k = tuple(r[n] for n in names)
        if k in seen_rows:
            if seen_rows[k] != t:
                return None                      # not a function of the variables
            continue
        seen_rows[k] = t; uniq.append(r); utarg.append(t)
    sub = uniq[:OE_ROWS]
    n = len(sub)
    want = tuple(utarg[:n])
    meter = _meter()
    seen = {}
    by_size = {}

    def charge(size, rows_used):
        budget.stats['generated'] += 1; budget.stats['executed'] += 1; budget.stats['visits'] += size * rows_used
        if meter is not None:
            # accounting v7: outside an Enumerator.run (defer == 0) every charge checks the allowance, so the stop is
            # exact at the charge that crosses it; inside one (defer > 0, e.g. a caller enumerating) the allowance is
            # checked at this candidate's boundary, as v7's Enumerator._try does
            meter.charge('generated'); meter.charge('executed'); meter.charge('visits_logical', size * rows_used)
            if meter.defer and meter.limit is not None and meter.units() > meter.limit:
                from rei.work import WorkExhausted
                raise WorkExhausted('candidate')

    def full_check(term, size):
        rest = uniq[n:]
        if not rest:
            return True
        from rei.deduce import execute, ERR
        charge(size, len(rest))
        for r, t in zip(rest, utarg[n:]):
            try:
                if _eval(term, r, grammar) != t:
                    return False
            except ERR:
                return False
        return True

    def add(vals, term, size):
        if vals is None or vals in seen:
            return None
        seen[vals] = (term, size); by_size.setdefault(size, []).append((vals, term))
        if vals == want and full_check(term, size):
            return term
        return None

    def tick():
        budget.spent += 1
        if budget.spent % CHECK_EVERY == 0 and _clock() > budget.deadline:
            raise _Stop
        if budget.spent >= budget.max_candidates:
            raise _Stop

    from rei.deduce import K
    try:
        for name, term in grammar.variables:
            tick(); charge(1, n)
            hit = add(tuple(r[name] for r in sub), term, 1)
            if hit is not None:
                return hit
        consts = set()
        for c in grammar.constants:
            vals = (c,) * n
            consts.add(vals)
            tick(); charge(1, n)
            add(vals, K(c), 1)
        ops = tuple(grammar.ops) + tuple(grammar.extra_ops)
        for size in range(2, grammar.max_size + 1):
            splits = sorted(range(1, size - 1), key=lambda k: (min(k, size - 1 - k), -k))   # leaf operands first
            bin_ops = [o for o in ops if o.arity == 2]
            for sa in splits:                    # operand pairs outer, every operator per pair (smallest bodies early)
                sb = size - 1 - sa
                la, lb = list(by_size.get(sa, [])), list(by_size.get(sb, []))
                for ia, (va, ta) in enumerate(la):
                    for ib, (vb, tb) in enumerate(lb):
                        if va in consts and vb in consts:
                            continue
                        for op in bin_ops:
                            if op.commutative and (sa > sb or (sa == sb and ia > ib)):
                                continue
                            tick(); charge(size, n)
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
                                return hit
            for op in ops:
                if op.arity != 1:
                    continue
                for vals, term in list(by_size.get(size - 1, [])):
                    if vals in consts:
                        continue
                    tick(); charge(size, n)
                    out = tuple(op.fn(v) for v in vals)
                    if any(v is None for v in out):
                        continue
                    hit = add(out, op.build(term), size)
                    if hit is not None:
                        return hit
    except _Stop:
        return None
    return None


def _eval(term, row, grammar):
    """Value of a body term on one row, in Python, with the grammar's own operator functions (exactly the values the
    enumeration composed); variables are recognized by their REI term."""
    for name, t in grammar.variables:
        if term == t:
            return row[name]
    from rei.deduce import execute
    op = term[0]
    for o in tuple(grammar.ops) + tuple(grammar.extra_ops):
        if o.name == op and len(term) - 1 == o.arity:
            args = [_eval(a, row, grammar) for a in term[1:]]
            if any(a is None for a in args):
                return None
            return o.fn(*args)
    return execute(term, 0, {})                  # a constant built from digits (d_k / arithmetic over them)


class _Stop(Exception):
    pass


def data_constants(pairs, limit=6):
    """0-10 plus the most frequent data-derived constants (differences, outputs, exact ratios), bounded."""
    import collections
    base = list(range(0, 11))
    freq = collections.Counter()
    for x, y in pairs:
        for v in (y - x, x - y, y):
            if -200 <= v <= 1000 and v not in base:
                freq[v] += 1
        if x and y % x == 0 and 1 < abs(y // x) <= 50 and y // x not in base:
            freq[y // x] += 1
    return base + [v for v, _ in sorted(freq.items(), key=lambda t: (-t[1], abs(t[0]), t[0]))[:limit]]


# ---- structural hypotheses (I1) ------------------------------------------------------------------------------------
L_T, X_T, R_T = ['d_head', X], None, ['d_last', X]


def _x_term():
    from rei.deduce import K
    return ['d_nth', X, K(1)]


def _win(m, i):
    return (m[i - 1] if i > 0 else m[i], m[i], m[i + 1] if i + 1 < len(m) else m[i])


@dataclass(frozen=True)
class Hypothesis:
    name: str
    vars: tuple            # variable names the body sees
    shape: str             # 'same' | 'minus1' | 'minus2'

    def rows(self, mids, outs):
        rows, targets = [], []
        for m, o in zip(mids, outs):
            if self.shape == 'same':
                idx = list(range(len(m)))
            elif self.name == 'win1_right':          # out_i <- (x_i, x_{i+1}), i < n - 1
                idx = list(range(len(m) - 1))
            elif self.name == 'win1_left':           # out_i <- (x_{i+1} as x, x_i as left)
                idx = list(range(1, len(m)))
            else:                                    # minus2: out_i <- window at i + 1
                idx = list(range(1, len(m) - 1))
            if len(idx) != len(o):
                return None
            for i, y in zip(idx, o):
                l, x, r = _win(m, i)
                rows.append({'l': l, 'x': x, 'r': r, 'sum': l + x + r, 'max': max(l, x, r), 'min': min(l, x, r)})
                targets.append(y)
        return rows, targets

    def grammar_vars(self):
        if self.name == 'map':
            return [('x', X)]
        terms = {'l': L_T, 'x': _x_term(), 'r': R_T}
        out = [(v, terms[v]) for v in self.vars]
        if len(self.vars) == 3:          # the body's input is the row [left, x, right]: list operators over it are terms
            out += [('sum', ['sum', X]), ('max', ['d_max', X]), ('min', ['d_min', X])]
        return out

    def program(self, body):
        if self.name == 'map':
            return ['h_map', body, X]
        core = ['e_mapw', body, X]
        if self.name == 'win1_right':
            return ['d_init', core]
        if self.name == 'win1_left':
            return ['d_tail', core]
        if self.name == 'win2':
            return ['d_tail', ['d_init', core]]
        return core


I1_HYPOTHESES = (
    Hypothesis('map', ('x',), 'same'),
    Hypothesis('window', ('l', 'x', 'r'), 'same'),
    Hypothesis('win1_right', ('x', 'r'), 'minus1'),
    Hypothesis('win1_left', ('l', 'x'), 'minus1'),
    Hypothesis('win2', ('l', 'x', 'r'), 'minus2'),
)


def observable(mids, outs):
    """Observable shape of the visible cases: 'same', 'minus1', 'minus2' or None."""
    d = {len(m) - len(o) for m, o in zip(mids, outs)}
    if len(d) != 1:
        return None
    return {0: 'same', 1: 'minus1', 2: 'minus2'}.get(d.pop())


def default_order(hyps, features):
    """Hypotheses consistent with the observable shape, in a fixed order. Replaceable (strategic knowledge, MBX)."""
    return [h for h in hyps if h.shape == features['shape']]


ORDER = default_order


class Inducer:
    def __init__(self, level='I1'):
        if level != 'I1':
            raise NotImplementedError(f'{level}: not implemented yet (prereg section 3: staged)')
        self.level = level
        self.hypotheses = I1_HYPOTHESES
        self.max_depth = MAX_DEPTH
        self.log = []                                     # per attempt: (hypothesis, rows, outcome, candidates)
        self._failed = set()                              # (hypothesis, rows, targets) already synthesized without a body
        self.accepted = []                                # programs deduce accepted from induction (provenance)

    def note(self, program):
        from exnihilo.cosmos import dump
        self.accepted.append(dump(program))

    def cores(self, mids, outs, deadline, depth):
        """Programs core(input) with core(mids[i]) == outs[i] on the visible cases (deduce checks), smallest first."""
        if depth > self.max_depth:
            return
        if not mids or not all(isinstance(m, list) and all(type(v) is int for v in m) for m in mids):
            return
        if not all(isinstance(o, list) and all(type(v) is int for v in o) for o in outs):
            return
        if all(m == o for m, o in zip(mids, outs)):
            return
        shape = observable(mids, outs)
        if shape is None:
            return
        now = _clock()
        sub = min(deadline, now + SHARE.get(depth, 0.0) * max(0.0, deadline - now))
        for h in ORDER(self.hypotheses, {'shape': shape, 'depth': depth}):
            if _clock() > sub:
                return
            got = h.rows(mids, outs)
            if got is None:
                continue
            rows, targets = got
            if len(rows) < MIN_ROWS or not _functional(rows, targets, h.vars):
                self.log.append((h.name, len(rows), 'unreliable supervision', 0)); continue
            key = (h.name, tuple(tuple(r[v] for v in h.vars) for r in rows), tuple(targets))
            if key in self._failed:                       # identical constraints met again (another chain state)
                self.log.append((h.name, len(rows), 'repeat of a failed synthesis', 0)); continue
            pairs = [(r['x'], t) for r, t in zip(rows, targets)]
            g = Grammar(variables=h.grammar_vars(), constants=data_constants(pairs))
            b = Budget(deadline=sub)
            body = synthesize(rows, targets, g, b)
            self.log.append((h.name, len(rows), 'body' if body is not None else 'none', b.spent))
            if body is None and b.spent < b.max_candidates and _clock() <= sub:
                if len(self._failed) > 10000:
                    self._failed.clear()
                self._failed.add(key)                     # exhausted the grammar, not the budget: never retry
            if body is not None:
                yield h.program(body)


def _functional(rows, targets, names):
    seen = {}
    for r, t in zip(rows, targets):
        k = tuple(r[n] for n in names)
        if seen.setdefault(k, t) != t:
            return False
    return True


# ---- switch ----------------------------------------------------------------------------------------------------------
def install(level='I1'):
    from rei import deduce
    deduce.INDUCE = Inducer(level)
    return deduce.INDUCE


def uninstall():
    from rei import deduce
    deduce.INDUCE = None


@contextlib.contextmanager
def enabled(level='I1'):
    ind = install(level)
    try:
        yield ind
    finally:
        uninstall()
