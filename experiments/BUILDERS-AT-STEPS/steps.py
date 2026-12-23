"""BUILDERS-AT-STEPS: the parts both measurements share (PLAN.md has the definitions). Reads no reference.

at_bidir_end(rei, task, fn) runs today's default solve and calls fn(State) at the moment bidir has ended without a program, with every
part of the default profile switched on; then the solve is abandoned.
"""
import builtins
import collections
import contextlib
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'rei_native' / 'target' / 'pyimport')]
from rei import engine, backend  # noqa: E402,F401
from rei import compose1, const1, deduce as D, neuro_c2, solver, work as W  # noqa: E402
from exnihilo import backward, cosmos, reasoning  # noqa: E402
from exnihilo.cosmos import IDENT, dump, size  # noqa: E402

N_DEV, N_RIGHT, N_WRONG, N_NONE = 592, 184, 2, 406        # today's default on dev592 (rei-build/sw1, PEER-METER's check)
SECONDS = 10.0
DEPTH = 3                                                  # inverses in a row, as bidir
WITNESSES = {('one-sided', 'add'), ('one-sided', 'd_cons'), ('inverse', 'd_single'), ('one-sided', 'd_snoc'), ('one-sided', 'pair'), ('inverse', 'reverse'),
             ('one-sided', 'subtract'), ('decompose', 'd_cons'), ('decompose', 'd_snoc'), ('decompose', 'pair')}
ERR = D.ERR + (MemoryError,)


class Stop(BaseException):
    """Abandons the solve once the measurement at bidir's end is done."""


class Integrity(Exception):
    pass


def ints(v): return isinstance(v, list) and all(type(i) is int for i in v)
def all_lists(vs): return all(map(ints, vs))
def all_ints(vs): return all(type(v) is int for v in vs)


def error_name(e):
    """The type of an error, built-in types only: authors' own class names stay out."""
    n = type(e).__name__; return n if hasattr(builtins, n) else 'WorkExhausted' if n == 'WorkExhausted' else 'other'


@contextlib.contextmanager
def silent():
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): yield


def ready():
    """A fresh REI in today's default single-shot mode. Call before solver.language()."""
    backend.apply('native3'); solver.warm_process(1.0); return solver.Rei(mode='single-shot')


def assert_language(rei):
    if not {n for n in solver.EXTRAS} <= set(cosmos.OPS) or 'e_mapi' not in cosmos.HIGHER: raise Integrity('the full language is not active')
    with solver.ab_ctx():
        if not {n for n in solver.A3} <= set(cosmos.OPS) or 'h_map' not in cosmos.HIGHER: raise Integrity('her own components lack operators')
    if {(w['form'], w['op']) for w in rei.g._runtime_witnesses()} != WITNESSES: raise Integrity('her active inverses are not the ones in the plan')


# ---- the state at the end of bidir ---------------------------------------------------------------------------------
class State:
    """tab: behavior on the visible cases -> smallest program, from bidir's own enumerator as it stands when bidir ends."""

    def __init__(self, rei, task, e, struct, meter):
        self.rei, self.task, self.e, self.meter = rei, task, e, meter
        self.xs = [c['input'] for c in task['cases']]; self.ys = [c['output'] for c in task['cases']]
        self.hx = [c['input'] for c in task['hidden']]; self.hy = [c['output'] for c in task['hidden']]
        self.use(backward.build_table(e))
        self.near = {dump(self.xs)}                                          # the input and one structural operator away: today's reach
        with solver.ab_ctx():
            for op in struct:
                v = D.run(op, self.xs)
                if v is not None: self.near.add(dump(v))

    def use(self, table):
        self.tab, _, lists = table; self.tab = dict(self.tab); self.tab.setdefault(dump(self.xs), list(IDENT))
        ls = {dump(self.xs): (self.xs, list(IDENT))}
        for v, q in lists:
            if all_lists(v): ls.setdefault(dump(v), (v, q))
        self.lists = sorted(ls.values(), key=lambda t: (size(t[1]), dump(t[1])))

    def level2(self):
        """The table after ALL programs of level 2 or less (not reached in a solve today; reported beside)."""
        E = type(self.e)
        with solver.ab_ctx():
            e = E({'t': {'train': self.xs, 'probe': self.xs}}, []); e.run(0.0); e.run(1e9, max_level=2)
        return backward.build_table(e)


@contextlib.contextmanager
def unlimited(meter):
    old = meter.limit; meter.limit = None
    try: yield
    finally: meter.limit = old


def at_bidir_end(rei, task, fn):
    """fn's result, or None if today's default never gets there (it returned a program first, or spent its work)."""
    got, tables, struct, out = [], [], [], []
    real_b, real_s, real_t = reasoning.solve, D.STRUCT, backward.build_table

    def table(e, *a, **k): tables.append(e); return real_t(e, *a, **k)
    def structs(lib): r = real_s(lib); struct[:] = [r]; return r

    def hook(g, t, seconds, **k):
        backward.build_table = real_t; D.STRUCT = real_s; reasoning.solve = real_b
        try:
            if tables:
                with unlimited(meter): out.append(fn(State(rei, task, tables[-1], struct[0] if struct else real_s([]), meter)))
        finally: got.append(True)
        raise Stop
    meter = W.Meter(); reasoning.solve, D.STRUCT, backward.build_table = hook, structs, table
    try:
        with W.work_mode(meter), rei.exam(): rei.solve({'cases': task['cases']}, SECONDS)
    except Stop: pass
    finally: reasoning.solve, D.STRUCT, backward.build_table = real_b, real_s, real_t
    return out[0] if out else None


# ---- goals ---------------------------------------------------------------------------------------------------------
Goal = collections.namedtuple('Goal', 'kind leaves build size text')
# kind 'answer' (the answer or its reverse: today's stages aim there) | 'inverse' | 'rest'. leaves: values per visible case that are needed.
# build(parts) -> the answer of one case, parts: one value per leaf (and, for 'rest', the known half last).


def inverse_goals(Y, depth=DEPTH):
    """What she can work out from the answer with her certified inverses, at most `depth` in a row."""
    out, seen = [], set()

    def add(leaves, build, n, path):
        k = dump(leaves)
        if k in seen: return
        seen.add(k); out.append(Goal('answer' if path in ('', 'r') else 'inverse', leaves, build, n, path or '-'))
    todo = [([], Y, (lambda known: (lambda v: v)), 0, '')]                      # numbers split off, the list still open, how to rebuild
    while todo:
        nums, L, mk, n, path = todo.pop(0); k = len(nums)
        add(nums + [L], (lambda parts, mk=mk, k=k: mk(parts[:k])(parts[k])), n, path)
        if n == depth: continue
        todo.append((nums, [v[::-1] for v in L], (lambda ks, mk=mk: (lambda v: mk(ks)(v[::-1]))), n + 1, path + 'r'))
        if all(len(v) >= 1 for v in L):
            todo.append((nums + [[v[0] for v in L]], [v[1:] for v in L], (lambda ks, mk=mk, k=k: (lambda v: mk(ks[:k])([ks[k]] + v))), n + 1, path + 'c'))
            todo.append((nums + [[v[-1] for v in L]], [v[:-1] for v in L], (lambda ks, mk=mk, k=k: (lambda v: mk(ks[:k])(v + [ks[k]]))), n + 1, path + 's'))
        if all(len(v) == 1 for v in L):
            add(nums + [[v[0] for v in L]], (lambda parts, mk=mk, k=k: mk(parts[:k])([parts[k]])), n + 1, path + '1')
        if all(len(v) == 2 for v in L):
            add(nums + [[v[0] for v in L], [v[1] for v in L]], (lambda parts, mk=mk, k=k: mk(parts[:k])([parts[k], parts[k + 1]])), n + 1, path + '2')
    return out


REST = (('prefix', lambda a, y: y[len(a):] if len(a) <= len(y) and y[:len(a)] == a else None, lambda b, a: a + b),
        ('suffix', lambda a, y: y[:len(y) - len(a)] if len(a) <= len(y) and y[len(y) - len(a):] == a else None, lambda b, a: b + a),
        ('sum', lambda a, y: [q - p for p, q in zip(a, y)] if len(a) == len(y) else None, lambda b, a: _zip(b, a, lambda p, q: p + q)),
        ('minus known', lambda a, y: [q + p for p, q in zip(a, y)] if len(a) == len(y) else None, lambda b, a: _zip(b, a, lambda p, q: p - q)),
        ('known minus', lambda a, y: [p - q for p, q in zip(a, y)] if len(a) == len(y) else None, lambda b, a: _zip(b, a, lambda p, q: q - p)),
        ('product', lambda a, y: [q // p for p, q in zip(a, y)] if len(a) == len(y) and all(p != 0 and q % p == 0 for p, q in zip(a, y)) else None,
         lambda b, a: _zip(b, a, lambda p, q: p * q)))


def _zip(a, b, f):
    if len(a) != len(b): raise ValueError('lengths')
    return [f(p, q) for p, q in zip(a, b)]


def rest_goals(lists, Y):
    """The rest of the answer once one half is a value she has: compose1's six forms. Yields (Goal, program of the known half)."""
    for vals, q in lists:
        for i, (name, rest, build) in enumerate(REST):
            B = [rest(a, y) for a, y in zip(vals, Y)]
            if any(b is None for b in B) or (i < 2 and (all(not a for a in vals) or all(not b for b in B))): continue
            yield Goal('rest', [B], (lambda parts, build=build: build(parts[0], parts[1])), size(q) + 1, name), q


# ---- running programs piece by piece --------------------------------------------------------------------------------
def _lits(p):
    return {int(o[2:].replace('n', '-')) for o in solver.calls(p) if re.fullmatch(r'c_n?\d+', o)}


def values(p, xs, rei=None, peer=None):
    """The program's value on every input, or None."""
    ctx = reasoning._context(peer, rei.g) if peer else solver.ab_ctx()
    with ctx, const1.literals_installed(_lits(p)), (contextlib.nullcontext() if peer else compose1.typed_ctx()):
        try: return [cosmos.execute(p, x, {}) for x in xs]
        except ERR: return None


@contextlib.contextmanager
def clean_ops():
    """Literals that a builder installs for itself never outlive it."""
    before = set(cosmos.OPS)
    try: yield
    finally:
        for n in [n for n in cosmos.OPS if n not in before and n.startswith('c_')]: del cosmos.OPS[n]
        const1._K_ADDED[:] = [n for n in const1._K_ADDED if n in cosmos.OPS]


def outcome(st, u, built, goal, known, xs, ys):
    """Is the whole path right on these cases? built: {leaf index: (program, peer)} from u; known: {leaf index: program} of values she has;
    a 'rest' goal's known half has index len(leaves)."""
    U = values(u, xs)
    if U is None: return False
    parts = []
    for i in range(len(goal.leaves) + (goal.kind == 'rest')):
        v = values(known[i], xs) if i in known else values(built[i][0], U, st.rei, built[i][1])
        if v is None: return False
        parts.append(v)
    try: return all(dump(goal.build([p[j] for p in parts])) == dump(y) for j, y in enumerate(ys))
    except ERR: return False


@contextlib.contextmanager
def own_allowance():
    """Induction keeps to 30 % of deduce's time inside a solve. Handed a step alone it may use all of its allowance: windows and maps the
    first half, running values the rest."""
    from rei import induce, induce_sm
    a, b = induce.SHARE, induce_sm.SM_SHARE; induce.SHARE, induce_sm.SM_SHARE = {0: 0.5, 1: 0.5}, 1.0
    try: yield
    finally: induce.SHARE, induce_sm.SM_SHARE = a, b


def finite(xs):
    """A finished generator or an error of the kernel ends a builder; everything else is a fault."""
    try: yield from xs
    except ERR: return
