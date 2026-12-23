"""LANG-STR: strings and typed argument selectors in REI's shared solver, on the shared type system (rei/seqtypes.py).

Default OFF (`rei.solver.LANG_STR`). A string is a SEQUENCE of character codes (seqtypes Str = Seq[Char]), so REI's
existing list machinery (reverse, take / drop, concat, h_map, h_filter, positional and window operators, scans, folds,
deduce's chains and bodies, the library) runs on strings unchanged; the layer adds only rei/seqops.py's primitives.

Per task, by declared type (task['types'], scheme seqtypes-v0) or legacy packing record (task['packing']):
  * a task whose declared types mention Char (strings): seqops' generic and string primitives, the typed row
    operators e_map / e_mapn / e_filter (lists of strings are lists of rows), row and number element pools, and the
    sequence backward step in bidir (SeqBackward) with data-derived string literals d_kt<hex> (a Str constant);
  * a task whose input is a Pack (declared, or a legacy packing record): typed argument selectors d_a<i><k>, generic
    over element types (k is only the kernel kind: n = number, so Int / Char / Tok / State; l = list; b = bool);
  * anything else (every integer-list task): nothing is installed, the switch-off code runs.
While anything is installed the solve runs on the Python reference path (the native ports do not know the operators).
"""
from __future__ import annotations

import contextlib
import json
import re

from rei import engine as _engine  # noqa: F401  (engine/ on sys.path)
from rei import seqops, seqtypes as ST  # noqa: E402
from exnihilo import cosmos  # noqa: E402

STATS = {'string_tasks': 0, 'packed_tasks': 0, 'inactive_tasks': 0, 'memory_skipped': 0}
LAYER = frozenset(seqops.ALL)

# ---- typed argument selectors (generic) ---------------------------------------------------------------------------
SEL_RE = ST.SEL_RE
KK = {'n': 'number', 'l': 'list', 'b': 'bool'}
PACK_KIND = {'int': 'n', 'list[int]': 'l', 'list[str]': 'l', 'list[]': 'l', 'list': 'l', 'str': 'l', 'bool': 'b'}


def sel_name(i, k): return f'd_a{i}{k}'


def _selector(i, k):
    want = KK[k]

    def run(x):
        if not isinstance(x, list) or len(x) <= i: raise ValueError('argument')
        v = x[i]
        if cosmos.kind(v) != want: raise ValueError('argument kind')
        return v
    run.selector = sel_name(i, k)
    return run


def selector_spec(name):
    m = SEL_RE.match(name)
    if not m: return None
    i, k = int(m.group(1)), m.group(2)
    return (('list',), KK[k], _selector(i, k))


# ---- string literals (Str constants) ------------------------------------------------------------------------------
MAX_LIT = 8


def lit_name(text): return 'd_kt' + text.encode('utf-8').hex()


def literal_spec(name):
    m = ST.LIT_STR_RE.match(name)
    if not m or len(m.group(1)) % 2: return None
    try:
        c = bytes.fromhex(m.group(1)).decode('utf-8')
    except ValueError:
        return None
    if not 1 <= len(c) <= MAX_LIT or lit_name(c) != name: return None
    codes = [ord(ch) for ch in c]
    return (('*',), 'list', lambda _: list(codes))


def per_task_name(name):
    return bool(SEL_RE.match(name) or literal_spec(name) is not None)


# ---- activation ---------------------------------------------------------------------------------------------------
def _mentions(t, prim):
    if isinstance(t, ST.Prim): return t == prim
    if isinstance(t, ST.Seq): return _mentions(t.elem, prim)
    if isinstance(t, ST.Tup): return any(_mentions(i, prim) for i in t.items)
    return False


def _has_rows(t):
    """a list whose elements are lists"""
    if isinstance(t, ST.Seq): return isinstance(t.elem, (ST.Seq, ST.Tup)) or _has_rows(t.elem)
    return isinstance(t, ST.Tup) and any(map(_has_rows, t.items))


FLAG_OP = 'd_b2n'                                    # TYPES-1: true/false -> 1/0, only in tasks whose output holds a list of true/false


def _b2n(v):
    if type(v) is not bool: raise ValueError('bool required')
    return 1 if v else 0


FLAG_SPEC = (('bool',), 'number', _b2n)
QUOT_OP = 'd_quot'                                   # TYPES-1 step 3: Python's own division, only in tasks with decimals (rei/decimals.py)


def _quot(a, b):
    if type(a) not in (int, float) or type(b) not in (int, float) or b == 0: raise ValueError('division')
    return a // b if type(a) is type(b) is int and a % b == 0 else a / b


QUOT_SPEC = (('number', 'number'), 'number', _quot)


def selectors_for(task):
    tt = ST.task_types(task)
    if tt is not None:
        t = tt[0]
        if not (isinstance(t, ST.Tup) and t.pack): return {}
        out = {}
        for i, it in enumerate(t.items):
            k = {'number': 'n', 'list': 'l', 'bool': 'b'}.get(ST.kernel_kind(it))
            if k is None: raise ValueError(f'no selector for {ST.fmt_type(it)}')
            out[sel_name(i, k)] = selector_spec(sel_name(i, k))
        return out
    rec = task.get('packing') if isinstance(task, dict) else None
    if not rec or rec.get('arity', 1) < 2: return {}
    out = {}
    for i, k in enumerate(rec['kinds']):
        s = PACK_KIND.get(k)
        if s is None: raise ValueError(f'no selector for argument kind {k!r}')
        out[sel_name(i, s)] = selector_spec(sel_name(i, s))
    return out


def plan(task):
    tt = ST.task_types(task) if isinstance(task, dict) else None
    strings = tt is not None and any(_mentions(t, ST.Char) for t in tt)
    front = tt is not None and bool(task['types'].get('front'))          # TYPES-1 (rei/types1.py): only its own tasks
    per = selectors_for(task)
    if front and _mentions(tt[1], ST.Flag): per[FLAG_OP] = FLAG_SPEC
    if front and task['types'].get('decimals'): per[QUOT_OP] = QUOT_SPEC
    return {'strings': strings, 'per_task': per, 'rows': strings or front and any(_has_rows(t) for t in tt),
            'front': tt if front else None}


# ---- pools: number pools (char primitives included), row pools for row bodies -------------------------------------
@contextlib.contextmanager
def _without_per_task():
    saved = {n: cosmos.OPS.pop(n) for n in sorted(cosmos.OPS) if per_task_name(n)}
    try:
        yield
    finally:
        cosmos.OPS.update(saved)


@contextlib.contextmanager
def pools_patched(rows=True):
    """Element pools independent of per-task operators (selectors, literals): built without them and keyed without them
    (deterministic, process-level caches as every engine pool). List-element higher-order operators get typed.row_pools'
    bodies, as REI-best's typed enumerators already do (the pinned search builds number-element pools only)."""
    from exnihilo import search, typed
    with_rows = rows
    orig_count, orig_time, orig_key, orig_rows, orig_inst = (search.make_pools_count, search.Enumerator._make_pools,
                                                             search.pool_key, typed.row_pools, typed.installed)

    def add_rows(pools):
        if not with_rows: return pools
        rows = None
        for name, (fin, fout, *_r) in sorted(cosmos.HIGHER.items()):
            if fin == 'list' and not pools.get((fin, fout)):
                rows = orig_rows() if rows is None else rows
                pools[(fin, fout)] = rows.get((fin, fout), [])
        return pools

    def make_pools_count(cap, max_ops=3):
        with _without_per_task():
            return add_rows(orig_count(cap, max_ops))

    def _make_pools(self, seconds, max_ops=3):
        with _without_per_task():
            return add_rows(orig_time(self, seconds, max_ops))

    def pool_key():
        with _without_per_task():
            return orig_key() + (('lang-str', 'v2', with_rows),)

    def row_pools(cap=None, max_ops=3):
        with _without_per_task():
            return orig_rows(cap, max_ops)

    @contextlib.contextmanager
    def installed():                    # REI-best's typed contexts: the row operators may already be installed here
        added = []
        for name, spec in typed.SPECS.items():
            if name in cosmos.HIGHER: continue
            if name in cosmos.OPS: raise ValueError('name taken')
            cosmos.HIGHER[name] = spec; added.append(name)
        try: yield
        finally:
            for n in added: cosmos.HIGHER.pop(n, None)

    search.make_pools_count, search.Enumerator._make_pools, search.pool_key, typed.row_pools, typed.installed = (
        make_pools_count, _make_pools, pool_key, row_pools, installed)
    try:
        yield
    finally:
        search.make_pools_count, search.Enumerator._make_pools, search.pool_key, typed.row_pools, typed.installed = (
            orig_count, orig_time, orig_key, orig_rows, orig_inst)


# ---- the Python reference path while the layer is installed -------------------------------------------------------
NATIVE_LAYER = True   # 2026-12-21: the native ports run with the layer installed (rei_native seqops.rs; identity-checked)


def native_layer():
    """True if the native ports can run this layer: switch on, native3 in force, and lang-str's operators accepted
    natively (rei.native_exec: tables of this Python's Unicode version)."""
    import sys
    nx = sys.modules.get('rei.native_exec')
    from rei import work
    return bool(NATIVE_LAYER and work.NATIVE_EXEC and nx is not None and nx.ready and all(nx.BASE_OPS.get(n) is f for n, (_, _, f) in seqops.ALL.items()))


@contextlib.contextmanager
def python_backend(force=False):
    """The native ports (rei/backend.py native3) do not know the layer's operators, so a solve with the layer installed
    runs on the Python reference path: every backend switch is set to its 'python' value for the block and restored
    after (rei.backend.EXPLICIT is not touched). Nothing changes when the switches are already Python. `force`: also when the
    native ports know the layer (TYPES-1: they compare decimals by exact text)."""
    import sys
    from rei import solver, work
    saved = []

    def put(obj, attr, val):
        if obj is not None and hasattr(obj, attr) and getattr(obj, attr) != val:
            saved.append((obj, attr, getattr(obj, attr))); setattr(obj, attr, val)
    if native_layer() and not force:
        yield; return
    put(solver, 'BIDIR_ENUMERATOR', None); put(solver, 'REIBEST_NATIVE', False); put(solver, 'NATIVE_FITSCAN', False)
    put(work, 'NATIVE_EXEC', False)
    put(sys.modules.get('rei.native_exec'), 'EXTENDED_HIGHER', False)
    nf = sys.modules.get('rei.native_factorial')
    for k in ('LAZY_LEVELS', 'COMPACT', 'NATIVE_REACH', 'NATIVE_KGSEARCH'): put(nf, k, False)
    put(sys.modules.get('rei.deduce'), 'NATIVE', False)
    nb, bw = sys.modules.get('rei.native_backward'), sys.modules.get('exnihilo.backward')
    nb_on = bool(nb and bw and getattr(nb, 'B_scan', None) is not None and bw.Backward._scan is nb.B_scan)
    if nb_on: nb.disable()
    try:
        yield
    finally:
        if nb_on: nb.enable()
        for obj, attr, val in reversed(saved): setattr(obj, attr, val)


# ---- the scoped context -------------------------------------------------------------------------------------------
_LIVE = []        # per active task_context: names of literal operators installed on demand (removed on exit)


def install_literal(text):
    """Install the string literal operator for `text` in the innermost active task context (no-op if present)."""
    name = lit_name(text)
    if name not in cosmos.OPS:
        if not _LIVE: raise RuntimeError('no active LANG-STR task context')
        cosmos.OPS[name] = literal_spec(name); _LIVE[-1].append(name)
    return name


@contextlib.contextmanager
def task_context(task, literals=()):
    pl = plan(task)
    lits = sorted({n for n in literals if literal_spec(n) is not None})
    if not pl['rows'] and not pl['per_task'] and not lits and not pl['front']:
        STATS['inactive_tasks'] += 1
        yield pl; return
    STATS['string_tasks'] += pl['strings']; STATS['packed_tasks'] += bool(pl['per_task'])
    from exnihilo import typed
    ops = dict(seqops.ALL) if pl['strings'] else dict(seqops.GENERIC) if pl['front'] else {}
    ops.update(pl['per_task']); ops.update({n: literal_spec(n) for n in lits})
    added_ops, added_h = [], []
    from rei import deduce
    old_args = deduce.ARGS
    _LIVE.append([])
    try:
        if pl['front']:                        # TYPES-1: deduce's first step for this task's arguments and flags
            from rei import types1
            deduce.ARGS = lambda t, deadline: types1.first_step(t, *pl['front'], deadline)
        for name, spec in ops.items():
            if name in cosmos.OPS and SEL_RE.match(name) and getattr(cosmos.OPS[name][2], 'selector', None) == name:
                continue                       # the same generic selector, already installed by an enclosing context
            if name in cosmos.OPS or name in cosmos.HIGHER: raise ValueError(f'name taken: {name}')
            cosmos.OPS[name] = spec; added_ops.append(name)
        if pl['rows']:
            for name, spec in typed.SPECS.items():
                if name not in cosmos.HIGHER: cosmos.HIGHER[name] = spec; added_h.append(name)
        with pools_patched(rows=pl['rows']), python_backend():
            yield pl
    finally:
        deduce.ARGS = old_args
        for n in added_ops + _LIVE.pop(): cosmos.OPS.pop(n, None)
        for n in added_h: cosmos.HIGHER.pop(n, None)


def solve(rei, task, seconds):
    """Rei.solve with the layer installed for this task (rei.solver.Rei.solve calls this when LANG_STR is on).
    Raw-value entry: a task whose cases contain Python strings (a harness that passes raw benchmark values) is encoded
    here at its declared types (task['types']), or at seqtypes.infer_types' when it declares none; its `ok` checker
    encodes the cases it is given. An encoded task holds no Python string, so it passes through untouched."""
    raw = None
    if any(ST.has_str(c['input']) or ST.has_str(c['output']) for c in task['cases']):
        try:                                   # raw values: the declared types if any, else inferred from the cases
            ti, to = ST.task_types(task) or ST.infer_types(task['cases'])
            raw = (ti, to); task = ST.declare(task['cases'], ti, to)
        except (ValueError, ST.TypeErr):
            raw = None
    r = _solve_typed(rei, task, seconds)
    if raw is None: return r
    ok = r['ok']; ti, to = raw

    def ok_raw(cases):
        try:
            enc = [{'input': ST.encode(c['input'], ti), 'output': ST.encode(c['output'], to)} for c in cases]
        except ValueError:
            return False
        return ok(enc)
    return dict(r, ok=ok_raw, types={'in': ST.fmt_type(ti), 'out': ST.fmt_type(to)})


def _solve_typed(rei, task, seconds):
    with task_context(task):
        rei._lang_str_inside = True
        try:
            r = rei.solve(task, seconds)
        finally:
            rei._lang_str_inside = False
    ok = r['ok']
    lits = sorted(n for n in calls(r['program']) if literal_spec(n) is not None) if r.get('program') is not None else []

    def ok_layer(cases):
        with task_context(task, lits):
            return ok(cases)
    return dict(r, ok=ok_layer, literals=lits)


def calls(p):
    out = set()
    if isinstance(p, list) and p and isinstance(p[0], str):
        out.add(p[0])
        for c in p[1:]: out |= calls(c)
    return out


def uses_layer(p):
    return any(n in LAYER or n in (FLAG_OP, QUOT_OP) or per_task_name(n) for n in calls(p))


def active():
    """The string layer is installed (a LANG-STR task context for a string task is active)."""
    return 'd_runs' in cosmos.OPS


# ---- sequence backward step (design 2.9): the bidir stage's backward step, generic over element types ----------------
# The pinned backward search (exnihilo/backward.py) expands number and list goals with certified witnesses. SeqBackward
# is a subclass that works on the SAME forward behaviour table (bidir's enumerator) top-down with iterative deepening:
#   lookup       the goal's behaviour is in the table
#   literal      (sub-goals only, string tasks) one short code sequence, the same in every case: a d_kt<hex> literal
#   unary scan   op(A) == goal for a table entry A and any unary operator (one level above the table)
#   sequences    concat (prefix / suffix from the table), d_join (separator from the table; or rows from the table and
#                the separator inferred), d_take / d_drop (count inferred), d_remove (the removed value inferred),
#                h_map / h_filter (aligned table sequence; element body from the number pools; thresholds as deduce),
#                e_mapn (aligned table rows; row body from the row pools), d_fmt (number goal), reverse
#   rows         d_split / d_words (the joined sequence), d_runs (the flattened sequence), e_map / e_filter (aligned
#                table rows; row bodies), reverse
#   scalars      d_count / d_member over a table sequence and a table scalar
# Every expansion, scan step and body check ticks Backward's counter (charged as witness_ops by rei/work.py); deadlines
# read backward's virtual clock. The caller keeps a program only if the kernel reproduces every visible case.
SHARE = 0.5          # of the bidir time left after the forward pass
DEPTH = 3
K_SEQ = 40           # table entries tried per one-sided witness (smallest programs first)
K_PAIR = 12
STAGE = {'runs': 0, 'found': 0}


def _is_seq(v): return isinstance(v, list) and all(type(e) in (int, float) for e in v)
def _is_rows(v): return isinstance(v, list) and all(isinstance(e, list) for e in v)
def _is_num(v): return type(v) in (int, float)


def _subseq_labels(xs, ys):
    i, lab = 0, []
    for x in xs:
        k = i < len(ys) and x == ys[i]; lab.append(k); i += k
    return lab if i == len(ys) else None


def _valid_text(codes):
    return all(type(c) is int and 0 <= c <= 0x10FFFF for c in codes)


def seq_backward_class():
    from exnihilo import backward as BW
    from exnihilo.cosmos import dump, size
    ERRX = BW.ERR + (AttributeError,)          # base operators do not check argument types

    class SeqBackward(BW.Backward):
        def __init__(self, tab, pools, ops=10 ** 12, deadline=None):
            super().__init__(tab, [], [], [], ops=ops, deadline=deadline)
            ents = sorted(((json.loads(k), q) for k, q in tab.items()), key=lambda e: (size(e[1]), dump(e[1])))
            self.all = ents
            self.seqs = [(v, q) for v, q in ents if all(_is_seq(x) for x in v)]
            self.rows = [(v, q) for v, q in ents if all(_is_rows(x) for x in v) and any(x for x in v)]
            self.nums = [(v, q) for v, q in ents if all(_is_num(x) for x in v)]
            self.pools = pools
            self.unary = sorted((n, sp) for n, sp in cosmos.OPS.items() if len(sp[0]) == 1 and not n.startswith('d_k'))
            self.top = None; self.stack = set()

        def run(self, Y, d=DEPTH):
            try:
                for k in range(1, d + 1):
                    self.top = k
                    r = self.solve(Y, k)
                    if r is not None: return r, 'returned'
                return None, 'returned'
            except BW.Budget:
                return None, 'budget'

        def solve(self, Y, d):
            self.goals += 1; self.tick()
            hit = self.look(Y)
            if hit is not None: return hit
            key = dump(Y)
            if key in self.stack: return None
            self.stack.add(key)
            try:
                return self._expand(Y, d)
            finally:
                self.stack.discard(key)

        def _expand(self, Y, d):
            if (d < self.top and Y and all(_is_seq(y) for y in Y) and len({dump(y) for y in Y}) == 1
                    and 1 <= len(Y[0]) <= MAX_LIT and _valid_text(Y[0])):
                return [install_literal(''.join(chr(c) for c in Y[0])), ['input']]
            if d == 0: return None
            r = self.unary_scan(Y)
            if r is not None: return r
            if all(_is_seq(y) for y in Y):
                r = self.seq_goal(Y, d)
                if r is not None: return r
            if all(_is_rows(y) for y in Y) and any(Y):
                r = self.rows_goal(Y, d)
                if r is not None: return r
            if all(_is_num(y) for y in Y) or all(type(y) is bool for y in Y):
                return self.scalar_goal(Y)
            return None

        def unary_scan(self, Y):
            ky = [dump(y) for y in Y]
            for n, (ins, out, fn) in self.unary:
                for A, qa in self.all:
                    self.tick()
                    try:
                        if all(dump(fn(a)) == k for a, k in zip(A, ky)): return [n, qa]
                    except ERRX:
                        continue
            return None

        def seq_goal(self, Y, d):
            sub = lambda V: self.solve(V, d - 1)  # noqa: E731
            for A, qa in self.seqs[:K_SEQ]:                       # concat: prefix from the table
                self.tick()
                if any(A) and all(y[:len(a)] == a for a, y in zip(A, Y)) and any(len(a) < len(y) for a, y in zip(A, Y)):
                    q = sub([y[len(a):] for a, y in zip(A, Y)])
                    if q is not None: return ['concat', qa, q]
            for B, qb in self.seqs[:K_SEQ]:                       # concat: suffix from the table
                self.tick()
                if any(B) and all(len(b) <= len(y) and y[len(y) - len(b):] == b for b, y in zip(B, Y)) \
                        and any(len(b) < len(y) for b, y in zip(B, Y)):
                    q = sub([y[:len(y) - len(b)] for b, y in zip(B, Y)])
                    if q is not None: return ['concat', q, qb]
            for S, qs in self.seqs[:K_SEQ]:                       # d_join: separator from the table
                self.tick()
                if all(S):
                    try:
                        R = [seqops._split(y, s) for s, y in zip(S, Y)]
                    except ValueError:
                        continue
                    if any(len(r) > 1 for r in R):
                        q = sub(R)
                        if q is not None: return ['d_join', q, qs]
            for L, ql in self.rows:                               # d_join: rows from the table, separator inferred
                self.tick()
                S = []
                for l, y in zip(L, Y):
                    rest = len(y) - sum(len(e) for e in l)
                    if len(l) < 2 or rest < 0 or rest % (len(l) - 1): S = None; break
                    k = rest // (len(l) - 1); s = y[len(l[0]):len(l[0]) + k]
                    try:
                        if seqops._join(l, s) != y: S = None; break
                    except ValueError:
                        S = None; break
                    S.append(s)
                if S:
                    q = sub(S)
                    if q is not None: return ['d_join', ql, q]
            for S, qs in self.seqs[:K_SEQ]:                       # d_take / d_drop / d_remove / h_filter / h_map
                self.tick()
                if all(s[:len(y)] == y for s, y in zip(S, Y)) and any(len(y) < len(s) for s, y in zip(S, Y)):
                    q = sub([len(y) for y in Y])
                    if q is not None: return ['d_take', qs, q]
                if all(len(y) <= len(s) and s[len(s) - len(y):] == y for s, y in zip(S, Y)) \
                        and any(len(y) < len(s) for s, y in zip(S, Y)):
                    q = sub([len(s) - len(y) for s, y in zip(S, Y)])
                    if q is not None: return ['d_drop', qs, q]
                labs = [_subseq_labels(s, y) for s, y in zip(S, Y)]
                if all(l is not None for l in labs) and not all(all(l) for l in labs):
                    gone = [{dump(e) for e, k in zip(s, l) if not k} for s, l in zip(S, labs)]
                    if all(len(g) <= 1 for g in gone) and all(not g or all(dump(e) not in g for e in y)
                                                              for g, y in zip(gone, Y)):
                        known = [json.loads(next(iter(g))) for g in gone if g]
                        if all(g for g in gone) or len({dump(v) for v in known}) == 1:
                            V = [json.loads(next(iter(g))) if g else known[0] for g in gone]
                            q = sub(V)
                            if q is not None: return ['d_remove', qs, q]
                    F = self.body(('number', 'bool'), [(e, k) for s, l in zip(S, labs) for e, k in zip(s, l)], pred=True)
                    if F is not None: return ['h_filter', F, qs]
                if all(len(s) == len(y) for s, y in zip(S, Y)) and S != Y:
                    F = self.body(('number', 'number'), [(a, b) for s, y in zip(S, Y) for a, b in zip(s, y)])
                    if F is not None: return ['h_map', F, qs]
            for L, ql in self.rows:                               # e_mapn: a number per row
                self.tick()
                if all(len(l) == len(y) for l, y in zip(L, Y)):
                    F = self.body(('list', 'number'), [(a, b) for l, y in zip(L, Y) for a, b in zip(l, y)])
                    if F is not None: return ['e_mapn', F, ql]
            if all(y and _valid_text(y) for y in Y):              # d_fmt: the decimal digits of a number
                txt = [''.join(chr(c) for c in y) for y in Y]
                if all(re.fullmatch(r'-?(0|[1-9][0-9]{0,11})', t) for t in txt):
                    self.tick(); q = sub([int(t) for t in txt])
                    if q is not None: return ['d_fmt', q]
            self.tick(); V = [y[::-1] for y in Y]
            if V != Y:
                q = sub(V)
                if q is not None: return ['reverse', q]
            return None

        def rows_goal(self, Y, d):
            sub = lambda V: self.solve(V, d - 1)  # noqa: E731
            for SEP, qsep in self.seqs[:K_SEQ]:                   # d_split: the joined sequence
                self.tick()
                if all(SEP):
                    try:
                        J = [seqops._join(y, sep) for sep, y in zip(SEP, Y)]
                        if any(seqops._split(j, sep) != y for j, sep, y in zip(J, SEP, Y)): continue
                    except ValueError:
                        continue
                    q = sub(J)
                    if q is not None: return ['d_split', q, qsep]
            self.tick()
            if all(all(r and _valid_text(r) and not any(chr(c).isspace() for c in r) for r in y) for y in Y):
                try:
                    J = [seqops._join(y, [32]) for y in Y]
                except ValueError:
                    J = None
                q = sub(J) if J is not None else None
                if q is not None: return ['d_words', q]
            self.tick()                                           # d_runs: rows are the maximal runs of their flattening
            flat = [[e for r in y for e in r] for y in Y]
            try:
                if all(seqops._runs(f) == y for f, y in zip(flat, Y)):
                    q = sub(flat)
                    if q is not None: return ['d_runs', q]
            except ValueError:
                pass
            for L, ql in self.rows:                               # e_map / e_filter over table rows
                self.tick()
                if all(len(l) == len(y) for l, y in zip(L, Y)) and L != Y:
                    F = self.body(('list', 'list'), [(a, b) for l, y in zip(L, Y) for a, b in zip(l, y)])
                    if F is not None: return ['e_map', F, ql]
                labs = [_subseq_labels(l, y) for l, y in zip(L, Y)]
                if all(l is not None for l in labs) and not all(all(l) for l in labs):
                    F = self.body(('list', 'bool'), [(e, k) for l, lab in zip(L, labs) for e, k in zip(l, lab)], pred=True)
                    if F is not None: return ['e_filter', F, ql]
            self.tick(); V = [y[::-1] for y in Y]
            if V != Y:
                q = sub(V)
                if q is not None: return ['reverse', q]
            return None

        def scalar_goal(self, Y):
            num = all(_is_num(y) for y in Y)
            for S, qs in self.seqs[:K_PAIR]:
                for V, qv in self.nums[:K_PAIR]:
                    self.tick()
                    try:
                        if num and all(seqops._count(s, v) == y for s, v, y in zip(S, V, Y)): return ['d_count', qs, qv]
                        if not num and all(seqops._member(s, v) is y for s, v, y in zip(S, V, Y)):
                            return ['d_member', qs, qv]
                    except ValueError:
                        continue
            return None

        def body(self, key, pairs, pred=False):
            """The first element body in the pool `key` that maps every element as the pairs say; for predicates also a
            threshold d_gt(G, k) over a numeric body G (k read from the kept / dropped values, as deduce's preds)."""
            if not pairs: return None
            for F, _ in self.pools.get(key, []):
                f = BW.compile_program(F); good = True
                for a, b in pairs:
                    self.tick()
                    try:
                        v = f(a)
                    except ERRX:
                        good = False; break
                    if (v is not b) if pred else (type(v) is not type(b) or v != b):
                        good = False; break
                if good: return F
            if pred:
                from rei.deduce import K
                cands = [(['input'], 0)] if key[0] == 'number' else []
                for G, _ in cands + list(self.pools.get((key[0], 'number'), [])):
                    g = BW.compile_program(G); kept, dropped = [], []
                    for a, k in pairs:
                        self.tick()
                        try:
                            v = g(a)
                        except ERRX:
                            kept = None; break
                        if not _is_num(v) or type(v) is bool: kept = None; break
                        (kept if k else dropped).append(v)
                    if not kept or not dropped: continue
                    lo, hi = max(dropped), min(kept)
                    if lo < hi and lo == int(lo) and 0 <= lo <= 200: return ['d_gt', G, K(int(lo))]
                    lo, hi = max(kept), min(dropped)
                    if lo < hi and hi == int(hi) and 0 <= hi <= 200: return ['d_gt', K(int(hi)), G]
            return None

    return SeqBackward


def seq_backward(e, task, deadline):
    """The sequence backward step on enumerator e's forward table, until `deadline` (virtual clock). A program or None."""
    from exnihilo import backward as BW
    STAGE['runs'] += 1
    tab, _, _ = BW.build_table(e)
    B = seq_backward_class()(tab, e.pools or {}, deadline=deadline)
    xs = e.worlds[next(iter(e.worlds))]['train']
    Y = [c['output'] for c in task['cases']]
    if len(xs) != len(Y): return None
    p, how = B.run(Y)
    STAGE['found'] += p is not None
    return p


text_backward = seq_backward          # the name rei/solver.py's bidir hook calls


# ---- plugin for shared benchmark harnesses (EXT-3 cross1.py "P") ----------------------------------------------------
@contextlib.contextmanager
def plugin():
    """Switch LANG-STR / POLY-1 on for the block (rei.solver.LANG_STR), restoring the previous value after."""
    from rei import solver
    old = solver.LANG_STR; solver.LANG_STR = True
    try:
        yield
    finally:
        solver.LANG_STR = old


def stats():
    """Activation and backward-step counts so far in this process."""
    return {**STATS, 'backward_runs': STAGE['runs'], 'backward_found': STAGE['found']}
