"""REI's shared type system (POLY-1 / LANG-STR, interface v0, 2026-12-20). Owner: the LANG-STR session.

One static type layer over the pinned kernel's structural values. Every other module (TRANSFER/HOLE-1, MBX relate,
SM-0, DREAM-1, native) consumes this interface instead of defining its own.

1. Runtime values stay JSON-like kernel values (cosmos.kind: number, bool, list, ...); nothing new at run time:

     type       runtime value                                   kernel kind
     Int        int                                             number
     Char       int: the Unicode code point                     number
     Tok        int: stable id of a symbolic token (tok_id)     number
     State      int: stable id of a state / event (tok_id)      number
     Bool       bool                                            bool
     Flag       int 1 / 0: a true/false inside a list (TYPES-1) number
     Dec        int or float: a decimal position (TYPES-1)       number
     Text       str (the kernel's own text; opaque here)        text
     Seq[T]     list of T values                                list
     Tup[A,B..] fixed-arity list (pairs, windows, fold states)  list
     Pack[A,..] fixed-arity list: a multi-argument call         list
                (rei/packing.py's plain-list scheme, args-v1 / args-v2)

   A string is Seq[Char] (alias Str): a list of code points. So EVERY existing list operator and higher-order operator
   (reverse, take/drop, concat, h_map, h_filter, e_mapi/e_filteri, windows, e_scan2, folds, ...) runs on strings
   unchanged, and an algorithm REI learned on integer sequences is the same program on characters or tokens.

2. Kind tags are static. Int, Char, Tok and State are all ints at run time but are different types: unification never
   equates two different primitive types, so an int, a char and a state id are never interchangeable.

3. Capabilities (what an operator may require of an element type):
     EQ     equality                      Int Char Tok State Bool Text, Seq/Tup of EQ
     ORD    a meaningful total order      Int (value), Char (code point = Python str order)
     ARITH  arithmetic                    Int only (so x + 3 on a Char sequence does not type-check)
     SCALAR kernel kind number            Int Char Tok State (what h_map / e_mapi bodies must return)
   Tok and State have EQ only: their ids are hashes, so order and arithmetic are meaningless.

4. The operator registry SIGS gives every kernel operator REI uses a polymorphic signature with capability-constrained
   type variables (`a:EQ`). `infer(program, in_type)` infers the output type by unification (Hindley-Milner style,
   first order plus higher-order bodies typed at their element type). `generalize(program, in_type)` gives each
   primitive occurrence in the input its own type variable and infers the principal schema: positions used
   arithmetically stay Int, positions used only through equality / order become `a:EQ` / `a:ORD`. `specialize(schema,
   in_type)` checks that a concrete input type satisfies the schema (capabilities included) and returns the output
   type: the test for "this acquired procedure applies to that task as is".

5. The boundary: `encode(value, type)` / `decode(value, type)` convert benchmark values (str, tokens) to kernel values
   and back, exactly and reversibly for in-bound values. A task declares its types as
   task['types'] = {'scheme': 'seqtypes-v0', 'in': '<type>', 'out': '<type>'} (type syntax: parse_type / fmt_type).

Kernel bounds apply to the encoding: a string is a list, so at most 256 characters (cosmos.MAX_ITEMS).
"""
from __future__ import annotations

import hashlib
import itertools
import re
from dataclasses import dataclass, field

SCHEME = 'seqtypes-v0'
EQ, ORD, ARITH, SCALAR = 'EQ', 'ORD', 'ARITH', 'SCALAR'
CAPS = (EQ, ORD, ARITH, SCALAR)
PRIM_CAPS = {'Int': frozenset({EQ, ORD, ARITH, SCALAR}), 'Char': frozenset({EQ, ORD, SCALAR}),
             'Tok': frozenset({EQ, SCALAR}), 'State': frozenset({EQ, SCALAR}), 'Bool': frozenset({EQ}),
             'Text': frozenset({EQ}), 'Rec': frozenset({EQ}), 'Flag': frozenset({EQ, ORD, ARITH, SCALAR}), 'Dec': frozenset({EQ, ORD, ARITH, SCALAR})}
KERNEL_KIND = {'Int': 'number', 'Char': 'number', 'Tok': 'number', 'State': 'number', 'Bool': 'bool', 'Text': 'text',
               'Rec': 'record', 'Flag': 'number', 'Dec': 'number'}


class TypeErr(ValueError):
    """A program does not type-check at the requested types (or a capability is missing)."""


# ---- types ---------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Prim:
    name: str


@dataclass(frozen=True)
class Seq:
    elem: object


@dataclass(frozen=True)
class Tup:
    items: tuple
    pack: bool = False          # a multi-argument pack (printing / boundary only; typed like a tuple)


@dataclass(frozen=True)
class Var:
    id: int
    caps: frozenset = field(default=frozenset())


Int, Char, Tok, State, Bool, Text, Rec, Flag, Dec = (Prim(n) for n in ('Int', 'Char', 'Tok', 'State', 'Bool', 'Text', 'Rec', 'Flag', 'Dec'))
Str = Seq(Char)
_ids = itertools.count(1)


def fresh(caps=()):
    return Var(next(_ids), frozenset(caps))


def kernel_kind(t):
    """The kernel's structural kind for values of type t ('*' for an unresolved variable)."""
    if isinstance(t, Prim): return KERNEL_KIND[t.name]
    if isinstance(t, (Seq, Tup)): return 'list'
    return '*'


def caps_of(t):
    if isinstance(t, Prim): return PRIM_CAPS[t.name]
    if isinstance(t, Seq): return frozenset({EQ}) if EQ in caps_of(t.elem) else frozenset()
    if isinstance(t, Tup): return frozenset({EQ}) if all(EQ in caps_of(i) for i in t.items) else frozenset()
    return t.caps


# ---- type syntax ---------------------------------------------------------------------------------------------------
def fmt_type(t, names=None):
    names = {} if names is None else names
    if isinstance(t, Prim): return t.name
    if isinstance(t, Seq): return 'Str' if t.elem == Char else f'Seq[{fmt_type(t.elem, names)}]'
    if isinstance(t, Tup): return ('Pack' if t.pack else 'Tup') + '[' + ','.join(fmt_type(i, names) for i in t.items) + ']'
    n = names.setdefault(t.id, 'abcdefghijklmnopqrstuvw'[len(names) % 23] + ('' if len(names) < 23 else str(len(names))))
    return n + (':' + '+'.join(sorted(t.caps)) if t.caps else '')


_TOK = re.compile(r'\s*([A-Za-z_][A-Za-z0-9_+:]*|\[|\]|,)')


def parse_type(s, env=None):
    """'Seq[Int]', 'Str', 'Pack[Str,Int]', 'Tup[a:ORD,Int]', 'Seq[Seq[Char]]' -> type. Lower-case names are variables
    (shared within one call through `env`); 'a:EQ+ORD' adds capabilities."""
    env = {} if env is None else env
    toks = [m.group(1) for m in _TOK.finditer(s)]
    if ''.join(toks) != re.sub(r'\s+', '', s): raise ValueError(f'bad type {s!r}')
    pos = [0]

    def nxt():
        t = toks[pos[0]]; pos[0] += 1; return t

    def one():
        t = nxt()
        if t in ('Seq', 'Tup', 'Pack'):
            if nxt() != '[': raise ValueError(f'bad type {s!r}')
            items = [one()]
            while toks[pos[0]] == ',': pos[0] += 1; items.append(one())
            if nxt() != ']': raise ValueError(f'bad type {s!r}')
            if t == 'Seq':
                if len(items) != 1: raise ValueError(f'bad type {s!r}')
                return Seq(items[0])
            return Tup(tuple(items), pack=(t == 'Pack'))
        if t == 'Str': return Str
        if t in PRIM_CAPS: return Prim(t)
        if t[0].islower():
            name, _, caps = t.partition(':')
            cs = frozenset(c for c in caps.split('+') if c)
            if not cs <= set(CAPS): raise ValueError(f'unknown capability in {t!r}')
            if name not in env: env[name] = fresh(cs)
            elif cs and not cs <= env[name].caps: env[name] = Var(env[name].id, env[name].caps | cs)
            return env[name]
        raise ValueError(f'bad type {s!r}')
    t = one()
    if pos[0] != len(toks): raise ValueError(f'bad type {s!r}')
    return t


# ---- unification ---------------------------------------------------------------------------------------------------
class Subst:
    def __init__(self):
        self.m = {}

    def walk(self, t):
        while isinstance(t, Var) and t.id in self.m: t = self.m[t.id]
        return t

    def resolve(self, t):
        t = self.walk(t)
        if isinstance(t, Seq): return Seq(self.resolve(t.elem))
        if isinstance(t, Tup): return Tup(tuple(self.resolve(i) for i in t.items), t.pack)
        if isinstance(t, Var):                       # capabilities may have grown through merges
            return t
        return t

    def occurs(self, v, t):
        t = self.walk(t)
        if isinstance(t, Var): return t.id == v.id
        if isinstance(t, Seq): return self.occurs(v, t.elem)
        if isinstance(t, Tup): return any(self.occurs(v, i) for i in t.items)
        return False

    def require(self, t, caps):
        """t must have every capability in caps (variables accumulate requirements)."""
        caps = frozenset(caps)
        if not caps: return
        t = self.walk(t)
        if isinstance(t, Var):
            if not caps <= t.caps: self.m[t.id] = Var(next(_ids), t.caps | caps)
            return
        if isinstance(t, Seq):
            if caps - {EQ}: raise TypeErr(f'{fmt_type(t)} lacks {sorted(caps - {EQ})}')
            self.require(t.elem, {EQ}); return
        if isinstance(t, Tup):
            if caps - {EQ}: raise TypeErr(f'{fmt_type(t)} lacks {sorted(caps - {EQ})}')
            for i in t.items: self.require(i, {EQ})
            return
        if not caps <= PRIM_CAPS[t.name]: raise TypeErr(f'{t.name} lacks {sorted(caps - PRIM_CAPS[t.name])}')

    def unify(self, a, b):
        a, b = self.walk(a), self.walk(b)
        if a == b: return
        if isinstance(a, Var) or isinstance(b, Var):
            v, t = (a, b) if isinstance(a, Var) else (b, a)
            if isinstance(t, Var):
                n = Var(next(_ids), v.caps | t.caps); self.m[v.id] = n; self.m[t.id] = n; return
            if self.occurs(v, t): raise TypeErr('recursive type')
            self.m[v.id] = t; self.require(t, v.caps); return
        if isinstance(a, Seq) and isinstance(b, Seq): return self.unify(a.elem, b.elem)
        if isinstance(a, Tup) and isinstance(b, Tup) and len(a.items) == len(b.items):
            for x, y in zip(a.items, b.items): self.unify(x, y)
            return
        if isinstance(a, Tup) and isinstance(b, Seq): return self.unify_tup_seq(a, b)
        if isinstance(a, Seq) and isinstance(b, Tup): return self.unify_tup_seq(b, a)
        raise TypeErr(f'{fmt_type(self.resolve(a))} is not {fmt_type(self.resolve(b))}')

    def unify_tup_seq(self, tup, seq):
        """A tuple used where a sequence is expected (the kernel does not distinguish them): every item must have the
        sequence's element type. The reverse direction is the same rule."""
        for i in tup.items: self.unify(i, seq.elem)


# ---- the operator registry -----------------------------------------------------------------------------------------
# name -> (argument types, result type) in type syntax; variables are local to one use (fresh per occurrence).
# '*' in an argument position accepts any type. Higher-order: HSIGS name -> (body input, body output, args, result).
_SIG_SRC = {
    # base kernel (cosmos.OPS)
    'reverse': (['Seq[a]'], 'Seq[a]'), 'unique': (['Seq[a:EQ]'], 'Seq[a]'), 'sort': (['Seq[a:EQ]'], 'Seq[a]'),
    'histogram': (['Seq[a:EQ]'], 'Rec'), 'adjacent': (['Seq[a]'], 'Seq[Tup[a,a]]'), 'graph': (['Seq[a]'], 'Rec'),
    'columns': (['Seq[a]'], 'Rec'), 'flatten': (['*'], '@flatten'), 'length': (['*'], 'Int'),
    'sum': (['Seq[a:ARITH]'], 'a'), 'delta': (['Seq[a:ARITH]'], 'Seq[a]'), 'keys': (['Rec'], 'Seq[Text]'),
    'values': (['Rec'], 'Seq[a]'), 'rows': (['Rec'], 'Seq[Rec]'), 'items': (['Rec'], 'Seq[a]'),
    'words': (['Text'], 'Seq[Text]'), 'lines': (['Text'], 'Seq[Text]'), 'chars': (['Text'], 'Seq[Text]'),
    'lower': (['Text'], 'Text'), 'render': (['*'], 'Text'), 'abs': (['a:ARITH'], 'a'),
    'add': (['a:ARITH', 'a'], 'a'), 'subtract': (['a:ARITH', 'a'], 'a'), 'concat': (['Seq[a]', 'Seq[a]'], 'Seq[a]'),
    'intersect': (['Seq[a:EQ]', 'Seq[a]'], 'Seq[a]'), 'pair': (['a', 'b'], 'Tup[a,b]'),
    'zip': (['Seq[a]', 'Seq[b]'], 'Seq[Tup[a,b]]'), 'equal': (['a:EQ', 'a'], 'Bool'),
    # A1-A3 (substrates) and REI's extras
    'd_head': (['@seq'], '@first'), 'd_last': (['@seq'], '@last'), 'd_tail': (['Seq[a]'], 'Seq[a]'),
    'd_init': (['Seq[a]'], 'Seq[a]'), 'd_single': (['a:SCALAR'], 'Seq[a]'), 'd_take': (['Seq[a]', 'Int'], 'Seq[a]'),
    'd_drop': (['Seq[a]', 'Int'], 'Seq[a]'), 'd_nth': (['Seq[a]', 'Int'], 'a'), 'd_cons': (['a:SCALAR', 'Seq[a]'], 'Seq[a]'),
    'd_snoc': (['Seq[a]', 'a:SCALAR'], 'Seq[a]'), 'd_mul': (['a:ARITH', 'a'], 'a'), 'd_mod': (['a:ARITH', 'a'], 'a'),
    'd_max': (['Seq[a:ORD+SCALAR]'], 'a'), 'd_min': (['Seq[a:ORD+SCALAR]'], 'a'), 'd_product': (['Seq[a:ARITH]'], 'a'),
    'd_gt': (['a:ORD+SCALAR', 'a'], 'Bool'), 'd_even': (['a:ARITH'], 'Bool'), 'd_ifn': (['Bool', 'a:SCALAR', 'a'], 'a'),
    'd_ifl': (['Bool', 'Seq[a]', 'Seq[a]'], 'Seq[a]'), 'd_every2': (['Seq[a]'], 'Seq[a]'),
    'd_scan': (['Seq[a:ARITH]'], 'Seq[a]'), 'd_fdiv': (['a:ARITH', 'a'], 'a'), 'd_nsort': (['Seq[a:ORD+SCALAR]'], 'Seq[a]'),
    'd_div': (['a:ARITH', 'a'], 'a'), 'd_floor': (['a:ARITH'], 'a'),
    # generic sequence primitives (rei/seqops.py): grouping and membership, over any EQ element type
    'd_runs': (['Seq[a:EQ]'], 'Seq[Seq[a]]'), 'd_member': (['Seq[a:EQ]', 'a'], 'Bool'),
    'd_count': (['Seq[a:EQ]', 'a'], 'Int'), 'd_remove': (['Seq[a:EQ]', 'a'], 'Seq[a]'),
    'd_split': (['Seq[a:EQ]', 'Seq[a]'], 'Seq[Seq[a]]'), 'd_join': (['Seq[Seq[a]]', 'Seq[a]'], 'Seq[a]'),
    'd_rhead': (['Seq[Seq[a]]'], 'Seq[a]'), 'd_rlast': (['Seq[Seq[a]]'], 'Seq[a]'),
    # string-specific primitives (rei/seqops.py): character classes, case, whitespace words, int <-> str
    'd_cdigit': (['Char'], 'Bool'), 'd_calpha': (['Char'], 'Bool'), 'd_cupper': (['Char'], 'Bool'),
    'd_clower': (['Char'], 'Bool'), 'd_cspace': (['Char'], 'Bool'), 'd_cup': (['Char'], 'Char'),
    'd_clow': (['Char'], 'Char'), 'd_cswap': (['Char'], 'Char'), 'd_words': (['Str'], 'Seq[Str]'),
    'd_b2n': (['Bool'], 'Flag'),                                          # TYPES-1 (rei/types1.py)
    'd_quot': (['a:ARITH', 'a'], 'a'),                                    # TYPES-1 step 3 (rei/decimals.py)
    'd_parse': (['Str'], 'Int'), 'd_fmt': (['Int'], 'Str'), 'd_ksp': (['*'], 'Str'),
}
_HSIG_SRC = {
    'h_map': ('a:SCALAR', 'b:SCALAR', ['Seq[a]'], 'Seq[b]'), 'h_filter': ('a:SCALAR', 'Bool', ['Seq[a]'], 'Seq[a]'),
    'e_mapi': ('Tup[Int,a]', 'b:SCALAR', ['Seq[a]'], 'Seq[b]'), 'e_mapw': ('Tup[a,a,a]', 'b:SCALAR', ['Seq[a]'], 'Seq[b]'),
    'e_filteri': ('Tup[Int,a]', 'Bool', ['Seq[a]'], 'Seq[a]'), 'e_filterw': ('Tup[a,a,a]', 'Bool', ['Seq[a]'], 'Seq[a]'),
    'e_scan2': ('Tup[Int,Int,a]', 'Tup[Int,Int]', ['Seq[a]'], 'Seq[Int]'),
    'e_scan2h': ('Tup[a,a,a]', 'Tup[a,a]', ['Seq[a]'], 'Seq[a]'), 'e_fix': ('Seq[a]', 'Seq[a]', ['Seq[a]'], 'Seq[a]'),
    'e_fold0': ('Tup[Int,a]', 'Int', ['Seq[a]'], 'Int'), 'e_reduce': ('Tup[a,a]', 'a:SCALAR', ['Seq[a]'], 'a'),
    'e_scan0': ('Tup[Int,a]', 'Int', ['Seq[a]'], 'Seq[Int]'),
    'e_fold2': ('Tup[Int,Int,a]', 'Tup[Int,Int]', ['Seq[a]'], 'Tup[Int,Int]'),
    'e_fold2h': ('Tup[a,a,a]', 'Tup[a,a]', ['Seq[a]'], 'Tup[a,a]'),
    'e_map': ('Seq[a]', 'Seq[b]', ['Seq[Seq[a]]'], 'Seq[Seq[b]]'), 'e_mapn': ('Seq[a]', 'b:SCALAR', ['Seq[Seq[a]]'], 'Seq[b]'),
    'e_filter': ('Seq[a]', 'Bool', ['Seq[Seq[a]]'], 'Seq[Seq[a]]'),
    'e_zscan': ('Tup[s,a,b]', 's:SCALAR', ['s', 'Seq[Tup[a,b]]'], 'Seq[s]'),     # CS-1 (rei/scanz.py)
    'e_each': ('Tup[c,a,Int]', 'Seq[b]', ['c', 'Seq[a]'], 'Seq[b]'),             # CURRICULUM-2 (rei/taught.py)
    'e_loop': ('Tup[s,c,Int]', 'Tup[Bool,s]', ['Tup[Int,s]', 'c'], 's'),
}
SEL_RE = re.compile(r'd_a(\d+)([ntlb])$')               # typed argument selectors: item i of a pack
LIT_INT_RE = re.compile(r'(?:c_(\d+)|c_n(\d+))$')       # CONST-1 integer literals (zero arity)
LIT_STR_RE = re.compile(r'd_kt([0-9a-f]+)$')            # string literal (hex of UTF-8): a Str constant
CONST_RE = re.compile(r'd_k\d$')


def signature(name):
    """(argument types, result type) with fresh variables, or a marker string for the special rules; None if unknown."""
    if name in _SIG_SRC:
        env = {}; args, res = _SIG_SRC[name]
        return ([a if a.startswith(('*', '@')) else parse_type(a, env) for a in args],
                res if res.startswith('@') else parse_type(res, env))
    if CONST_RE.match(name): return (['*'], Int)
    if LIT_INT_RE.match(name): return ([], Int)
    if LIT_STR_RE.match(name): return (['*'], Str)
    m = SEL_RE.match(name)
    if m: return (['@pack'], ('@item', int(m.group(1))))
    return None


def hsignature(name):
    if name not in _HSIG_SRC: return None
    env = {}; fin, fout, args, res = _HSIG_SRC[name]
    return parse_type(fin, env), parse_type(fout, env), [parse_type(a, env) for a in args], parse_type(res, env)


def known(name):
    return name in _SIG_SRC or name in _HSIG_SRC or signature(name) is not None


# ---- inference -----------------------------------------------------------------------------------------------------
def infer(p, in_type, lib=None, s=None):
    """The output type of program p on an input of type in_type (raises TypeErr). lib: {name: body} named library
    entries (typed by their bodies). Returns the resolved type; pass `s` (a Subst) to keep the substitution."""
    s = Subst() if s is None else s
    return s.resolve(_infer(p, in_type, lib or {}, s, 0))


def _infer(p, x, lib, s, depth):
    if depth > 40: raise TypeErr('program too deep')
    if not isinstance(p, list) or not p or not isinstance(p[0], str): raise TypeErr('program shape')
    op = p[0]
    if op == 'input': return x
    if op in lib:
        if len(p) != 2: raise TypeErr('library arity')
        return _infer(lib[op], _infer(p[1], x, lib, s, depth + 1), lib, s, depth + 1)
    h = hsignature(op)
    if h is not None:
        fin, fout, args, res = h
        if len(p) != len(args) + 2: raise TypeErr(f'{op} arity')
        for a, want in zip(p[2:], args): s.unify(_infer(a, x, lib, s, depth + 1), want)
        s.unify(_infer(p[1], fin, lib, s, depth + 1), fout)
        return res
    sig = signature(op)
    if sig is None: raise TypeErr(f'unknown operator {op}')
    args, res = sig
    if len(p) != len(args) + 1: raise TypeErr(f'{op} arity')
    got = [_infer(a, x, lib, s, depth + 1) for a in p[1:]]
    for g, want in zip(got, args):
        if want == '*': continue
        if want == '@seq':
            t = s.walk(g)
            if not isinstance(t, (Seq, Tup)): s.unify(g, Seq(fresh()))
            continue
        if want == '@pack':
            if not isinstance(s.walk(g), Tup): raise TypeErr(f'{op} needs a pack')
            continue
        s.unify(g, want)
    if isinstance(res, tuple):                                   # selector: item i of a pack
        t = s.walk(got[0]); i = res[1]
        if i >= len(t.items): raise TypeErr(f'{op}: pack has {len(t.items)} items')
        return t.items[i]
    if res in ('@first', '@last'):                                # d_head / d_last: tuples positionally, else the element
        t = s.walk(got[0])
        if isinstance(t, Tup): return t.items[0] if res == '@first' else t.items[-1]
        e = fresh(); s.unify(t, Seq(e)); return e
    if res == '@flatten':                                         # one level: Seq[Seq[a]] or Seq[scalar a] -> Seq[a]
        t = s.walk(got[0])
        if isinstance(t, Tup):
            e = fresh()
            for i in t.items:
                it = s.walk(i)
                s.unify(it.elem if isinstance(it, Seq) else it, e) if isinstance(it, (Seq, Var, Prim)) else s.unify(it, e)
            return Seq(e)
        e = fresh(); s.unify(t, Seq(fresh())); inner = s.walk(s.walk(t).elem)
        if isinstance(inner, Seq): return inner
        if isinstance(inner, Tup):
            for i in inner.items: s.unify(i, e)
            return Seq(e)
        return Seq(inner)
    return res


# ---- generalization and specialization ------------------------------------------------------------------------------
@dataclass(frozen=True)
class Schema:
    """forall vars (with capabilities). in_type -> out_type. Printable with str()."""
    in_type: object
    out_type: object

    def __str__(self):
        names = {}
        return f'{fmt_type(self.in_type, names)} -> {fmt_type(self.out_type, names)}'


def _abstract(t, prims):
    """Replace every occurrence of a primitive in `prims` by its own fresh variable."""
    if isinstance(t, Prim): return fresh() if t.name in prims else t
    if isinstance(t, Seq): return Seq(_abstract(t.elem, prims))
    if isinstance(t, Tup): return Tup(tuple(_abstract(i, prims) for i in t.items), t.pack)
    return t


def generalize(p, in_type, lib=None, prims=('Int', 'Char', 'Tok', 'State')):
    """The principal schema of p at the shape of in_type: every element / scalar occurrence becomes its own variable,
    and inference decides which must stay concrete (arithmetic, indices) and which capabilities the others need.
    Raises TypeErr if p does not type-check at in_type at all."""
    infer(p, in_type, lib)                                         # must type-check concretely first
    s = Subst(); a = _abstract(in_type, set(prims))
    out = infer(p, a, lib, s)
    return Schema(s.resolve(a), out)


def specialize(schema, in_type):
    """The output type of the schema at a concrete input type, or None if the input does not fit (shape, kind tags,
    capabilities). This is the test that an acquired procedure applies to a new task's types unchanged."""
    s = Subst(); env = {}
    try:
        s.unify(_rename(schema.in_type, env), in_type)
        return s.resolve(_rename(schema.out_type, env))
    except TypeErr:
        return None


def _rename(t, env):
    if isinstance(t, Var):
        if t.id not in env: env[t.id] = fresh(t.caps)
        return env[t.id]
    if isinstance(t, Seq): return Seq(_rename(t.elem, env))
    if isinstance(t, Tup): return Tup(tuple(_rename(i, env) for i in t.items), t.pack)
    return t


def applies(p, from_type, to_type, lib=None):
    """Convenience: does program p, acquired at from_type, run on to_type unchanged? Returns the output type or None.
    (Typing only: the caller still verifies on the target task's examples.)"""
    try:
        return specialize(generalize(p, from_type, lib), to_type)
    except TypeErr:
        return None


# ---- the boundary: benchmark values <-> kernel values -----------------------------------------------------------------
_TOKENS = {}                                                     # id -> token text (decode table; process-wide)


def tok_id(text):
    """Stable id of a token / state / event name: 36 bits of SHA-256 (fits the kernel's 1e12 bound)."""
    i = int(hashlib.sha256(text.encode('utf-8')).hexdigest()[:9], 16)
    _TOKENS.setdefault(i, text)
    return i


def encode(v, t):
    """Benchmark value -> kernel value for type t (raises ValueError if v does not have type t)."""
    if isinstance(t, Prim):
        n = t.name
        if n == 'Int':
            if type(v) is not int: raise ValueError('Int expected')
            return v
        if n == 'Char':
            if type(v) is str and len(v) == 1: return ord(v)
            raise ValueError('Char expected (a 1-character str)')
        if n in ('Tok', 'State'):
            if type(v) is str: return tok_id(v)
            raise ValueError(f'{n} expected (a str name)')
        if n == 'Bool':
            if type(v) is not bool: raise ValueError('Bool expected')
            return v
        if n == 'Flag':
            if type(v) is not bool: raise ValueError('Flag expected (a bool)')
            return int(v)
        if n == 'Dec':
            if type(v) not in (int, float) or not abs(v) <= 1e12: raise ValueError('Dec expected (a finite number up to 1e12)')
            return v
        return v
    if isinstance(t, Seq):
        if t.elem == Char and type(v) is str: return [ord(c) for c in v]
        if not isinstance(v, (list, tuple)): raise ValueError('sequence expected')
        return [encode(e, t.elem) for e in v]
    if isinstance(t, Tup):
        if not isinstance(v, (list, tuple)) or len(v) != len(t.items): raise ValueError('tuple arity')
        return [encode(e, i) for e, i in zip(v, t.items)]
    raise ValueError('cannot encode at a type variable')


def decode(v, t):
    """Kernel value -> benchmark value for type t (raises ValueError if v is not a value of type t)."""
    if isinstance(t, Prim):
        n = t.name
        if n == 'Int':
            if type(v) not in (int, float) or type(v) is bool: raise ValueError('Int expected')
            return v
        if n == 'Char':
            if type(v) is not int or not 0 <= v <= 0x10FFFF: raise ValueError('char code expected')
            return chr(v)
        if n in ('Tok', 'State'):
            if v not in _TOKENS: raise ValueError('unknown token id')
            return _TOKENS[v]
        if n == 'Bool':
            if type(v) is not bool: raise ValueError('Bool expected')
            return v
        if n == 'Flag':
            if type(v) not in (int, float) or v not in (0, 1): raise ValueError('flag 1 / 0 expected')
            return bool(v)
        if n == 'Dec':
            if type(v) not in (int, float) or not abs(v) <= 1e12: raise ValueError('Dec expected')
            return float(v)
        return v
    if isinstance(t, Seq):
        if not isinstance(v, list): raise ValueError('sequence expected')
        if t.elem == Char: return ''.join(decode(e, Char) for e in v)
        return [decode(e, t.elem) for e in v]
    if isinstance(t, Tup):
        if not isinstance(v, list) or len(v) != len(t.items): raise ValueError('tuple arity')
        return [decode(e, i) for e, i in zip(v, t.items)]       # tuples decode as lists (JSON)
    raise ValueError('cannot decode at a type variable')


def type_of_value(v):
    """The type a benchmark value most naturally has: str -> Str, list[str] -> Seq[Str], int -> Int, bool -> Bool,
    list[int] -> Seq[Int]; an empty list -> Seq[a] (a variable). Tok / State / Char are never guessed: declare them."""
    if type(v) is bool: return Bool
    if type(v) is int: return Int
    if type(v) is str: return Str
    if isinstance(v, list):
        if not v: return Seq(fresh())
        s = Subst(); e = type_of_value(v[0])
        for x in v[1:]: s.unify(e, type_of_value(x))
        return Seq(s.resolve(e))
    raise ValueError(f'no type for {type(v).__name__}')


def task_types(task):
    """The declared (in, out) types of a task, or None. task['types'] = {'scheme', 'in', 'out'}."""
    rec = task.get('types') if isinstance(task, dict) else None
    if not rec: return None
    if rec.get('scheme') != SCHEME: raise ValueError(f'unknown types scheme {rec.get("scheme")!r}')
    env = {}
    return parse_type(rec['in'], env), parse_type(rec['out'], env)


def declare(task_cases, in_type, out_type):
    """Encode raw benchmark cases [{'input', 'output'}] at the declared types and tag the task."""
    return {'cases': [{'input': encode(c['input'], in_type), 'output': encode(c['output'], out_type)} for c in task_cases],
            'types': {'scheme': SCHEME, 'in': fmt_type(in_type), 'out': fmt_type(out_type)}}


def _default_int(t):
    if isinstance(t, Var): return Int
    if isinstance(t, Seq): return Seq(_default_int(t.elem))
    if isinstance(t, Tup): return Tup(tuple(_default_int(i) for i in t.items), t.pack)
    return t


def _common(vals):
    t = None; s = Subst()
    for v in vals:
        u = type_of_value(v); t = u if t is None else t; s.unify(t, u)
    return _default_int(s.resolve(t))


def infer_types(cases, arity=None):
    """Declared types for raw benchmark cases [{'input', 'output'}] (or (args, output) pairs with `arity`): the
    per-position value types every case agrees on (an all-empty list position defaults to Seq[Int]). A raw input list
    whose items do not share one type (e.g. ['abc', 3]) is read as a Pack of its positions. Raises ValueError / TypeErr
    if no consistent type exists."""
    ins = [c['input'] for c in cases]; outs = [c['output'] for c in cases]
    if arity is not None and arity > 1:
        ti = Tup(tuple(_common([x[i] for x in ins]) for i in range(arity)), pack=True)
    else:
        try:
            ti = _common(ins)
        except (TypeErr, ValueError):
            if not all(isinstance(x, list) for x in ins) or len({len(x) for x in ins}) != 1: raise
            ti = Tup(tuple(_common([x[i] for x in ins]) for i in range(len(ins[0]))), pack=True)
    return ti, _common(outs)


def has_str(v):
    if type(v) is str: return True
    if isinstance(v, (list, tuple)): return any(has_str(e) for e in v)
    return False
