"""Σ2: a general, versioned computational substrate beside the frozen kernel (docs/INVENTION_ENGINE.md 72, 72.1, 72.6).
Reference interpreter: correctness first, not speed. The frozen kernel (cosmos.py, "Σ1") is untouched.

Programs are JSON lists ``[tag, ...]``. Variables are de Bruijn indices into the environment (0 = innermost binding).
A program runs with the environment ``[input]``, so ``["var", 0]`` is the input at top level.

  ["lit", v]                     bounded constant (number, bool, or nested list of literals)
  ["var", i]                     lexical variable
  ["let", e, body]               body runs with e's value bound at index 0 (immutable)
  ["lam", n, body]               closure of n parameters; inside, param 1 is index 0, param n is index n-1, then outer
  ["app", f, a1 .. an]           call a closure
  ["if", c, a, b]                LAZY: only the taken branch runs; c must be a bool
  ["and", a, b] ["or", a, b]     LAZY short-circuit special forms (guards); `not` is a primitive
  ["prim", name, a1 ..]          a primitive operation (eager arguments, explicit cost model); see PRIMS
  ["list", e ..] ["tuple", e ..] structured values (tuples are fixed-size, may mix types)
  ["map", f, xs] ["filter", p, xs]
  ["fold", f, init, xs]          f(acc, x) -> acc, any typed state (numbers, lists, tuples)
  ["scan", f, init, xs]          list of the accumulators after each element
  ["range", n]                   [0, 1, .., n-1]; n < 0 gives []
  ["iterate", f, init, n]        apply f to the state n times
  ["while", c, f, init, cap]     while c(state): state = f(state); more than `cap` steps is exhaustion
  ["call", name, a1 ..]          a stored, immutable, content-addressed procedure (procedure(), procedures())

Errors are three classes, never converted to values: Invalid (malformed program, wrong types), Undefined (operation
undefined on its argument: head of [], division by zero, index out of range), Exhausted (fuel, size, depth or step
limits). No raw Python exception escapes `run` (72.6).

Resource accounting (72.6, Astra's audit): every evaluated node costs 1; every primitive charges its own cost model
BEFORE it runs (sum/product/max/min/member: the work over their input; eq: the size of the compared values; sort:
n·log2 n); every list or tuple built charges its length. Fuel = 20,000 + 400 per input node, under a global ceiling.
Values are validated recursively (inputs, outputs, literals): numbers finite and |v| <= 1e12; lists <= 10,000
elements; nesting <= 32; total size <= 200,000. Depth is counted through function calls.
"""
import copy
import hashlib

from . import sigma2_map as PM
import json
import math
import time

VERSION = 'sigma2-v3'
BOUND, MAX_LEN, CEILING, MAX_NEST, MAX_TOTAL, MAX_DEPTH = 1e12, 10_000, 5_000_000, 32, 200_000, 400


class Invalid(Exception): pass
class Undefined(Exception): pass
class Exhausted(Exception): pass


class Meter:
    """Fuel plus logical-size tracking: every list or tuple built during a run gets its EXPANDED size and nesting
    (shared references counted as often as they appear), computed in O(length) from its children's cached sizes, so
    intermediate values obey MAX_TOTAL and MAX_NEST even when Python shares the storage (72.7)."""
    def __init__(self, budget): self.left = min(budget, CEILING); self.used = 0; self.sizes = {}

    def tick(self, n=1):
        self.left -= n; self.used += n
        if self.left < 0: raise Exhausted('fuel')

    def logical(self, v):
        """(expanded size, nesting) of a value; containers are cached by identity for the run (objects kept alive)."""
        if isinstance(v, PM.PMap):
            sz = v.logical_size()
            if sz > MAX_TOTAL: raise Exhausted('logical value size')
            return sz, 2
        if not isinstance(v, (list, tuple)): return 1, 0
        hit = self.sizes.get(id(v))
        if hit is not None and hit[0] is v: return hit[1], hit[2]
        sz, dp = 1, 0
        for u in v:
            a, b = self.logical(u); sz += a; dp = max(dp, b)
        dp += 1
        if sz > MAX_TOTAL: raise Exhausted('logical value size')
        if dp > MAX_NEST: raise Exhausted('nesting')
        self.sizes[id(v)] = (v, sz, dp); return sz, dp


def size(v):
    if isinstance(v, (list, tuple)): return 1 + sum(size(u) for u in v)
    return 1


def budget(x, per=400, base=20_000): return base + per * size(x)


def validate(v, nest=0, total=None):
    """Recursively check a value against Σ2's bounds; returns its size."""
    total = total if total is not None else [0]
    total[0] += 1
    if total[0] > MAX_TOTAL: raise Exhausted('value size')
    if type(v) is bool: return total[0]
    if type(v) in (int, float):
        if isinstance(v, float) and not math.isfinite(v) or abs(v) > BOUND: raise Exhausted('number bound')
        return total[0]
    if isinstance(v, (list, tuple)):
        if nest >= MAX_NEST: raise Exhausted('nesting')
        if len(v) > MAX_LEN: raise Exhausted('list length')
        for u in v: validate(u, nest + 1, total)
        return total[0]
    if isinstance(v, PM.PMap):
        if len(v) > MAX_LEN: raise Exhausted('map size')
        total[0] += v.logical_size()
        if total[0] > MAX_TOTAL: raise Exhausted('value size')
        return total[0]
    raise Invalid(f'not a Σ2 value: {type(v).__name__}')


class Closure:
    __slots__ = ('n', 'body', 'env')
    def __init__(self, n, body, env): self.n, self.body, self.env = n, body, env


def _num(v):
    if type(v) not in (int, float): raise Invalid(f'number required, got {type(v).__name__}')
    if isinstance(v, float) and not math.isfinite(v) or abs(v) > BOUND: raise Exhausted('number bound')
    return v


def _int(v):
    v = _num(v)
    if isinstance(v, float):
        if not v.is_integer(): raise Invalid('integer required')
        v = int(v)
    return v


def _bool(v):
    if type(v) is not bool: raise Invalid('bool required')
    return v


def _lst(v):
    if not isinstance(v, list): raise Invalid(f'list required, got {type(v).__name__}')
    return v


def _seq(v):
    if not isinstance(v, (list, tuple)): raise Invalid('list or tuple required')
    return v


def _mk(xs, m):
    if len(xs) > MAX_LEN: raise Exhausted('list length')
    m.tick(len(xs)); m.logical(xs); return xs


def _div(a, b):
    _num(a); _num(b)
    if b == 0: raise Undefined('division by zero')
    if type(a) is int and type(b) is int and a % b == 0: return a // b
    return _num(round(a / b, 12))


def _fdiv(a, b):
    a, b = _int(a), _int(b)
    if b == 0: raise Undefined('division by zero')
    return a // b


def _mod(a, b):
    a, b = _num(a), _num(b)
    if b == 0: raise Undefined('modulo zero')
    return a % b


def _nth(xs, i):
    xs, i = _seq(xs), _int(i)
    if not 0 <= i < len(xs): raise Undefined('index out of range')
    return xs[i]


def _nonempty(xs, f):
    xs = _lst(xs)
    if not xs: raise Undefined('empty list')
    return f(xs)


def _cmp(a, b):
    if type(a) in (int, float) and type(b) in (int, float): return a, b
    raise Invalid('ordered comparison needs numbers')


def _ordkey(v):
    try: return PM.key_of(v)
    except TypeError: raise Invalid('ordering needs numbers or tuples of numbers')


def _eq(a, b):
    """Structural equality without serialization (72.6): booleans never equal numbers; lists equal tuples only if both are
    the same kind; 1 == 1.0 as numbers."""
    ta, tb = type(a), type(b)
    if ta is bool or tb is bool: return ta is tb and a == b
    if ta in (int, float) and tb in (int, float): return a == b
    if isinstance(a, list) and isinstance(b, list) or isinstance(a, tuple) and isinstance(b, tuple):
        return len(a) == len(b) and all(_eq(u, w) for u, w in zip(a, b))
    if isinstance(a, PM.PMap) and isinstance(b, PM.PMap):
        ia, ib = PM.items(a), PM.items(b)
        return len(ia) == len(ib) and all(_eq(k1, k2) and _eq(v1, v2) for (k1, v1), (k2, v2) in zip(ia, ib))
    return False


def _sort(xs):
    """Numbers, or tuples/lists of numbers in lexicographic order (decorate-sort-undecorate, 72.8)."""
    xs = _lst(xs)
    keys = [_ordkey(v) for v in xs]
    if len({k[0] for k in keys}) > 1: raise Invalid('sort needs one kind of element')
    return [v for _, v in sorted(zip(keys, xs), key=lambda p: p[0])]


def _mlog(m): return 1 + 2 * max(1, len(m)).bit_length()      # AVL height bound: about 1.44 log2 n; charged up front


def _map(v):
    if not isinstance(v, PM.PMap): raise Invalid('map required')
    return v


def _entry_size(k, v): return (len(k) + 1 if isinstance(k, (list, tuple)) else 1) + (size(v) if not isinstance(v, PM.PMap) else v.logical_size())


def _mput(m, k, v):
    _ordkey(k); out, _ = PM.put(_map(m), k, v, _entry_size); return out


def _mget(m, k, default):
    _ordkey(k); found, v, _ = PM.get(_map(m), k); return v if found else default


def _len_of(v): return len(v) if isinstance(v, (list, tuple)) else 1
def _nlogn(n): return n * max(1, math.ceil(math.log2(n + 1)))


ONE = lambda *a: 1
# name -> (arity, function, cost model over the evaluated arguments, charged BEFORE the function runs)
PRIMS = {
    'add': (2, lambda a, b: _num(_num(a) + _num(b)), ONE), 'sub': (2, lambda a, b: _num(_num(a) - _num(b)), ONE),
    'mul': (2, lambda a, b: _num(_num(a) * _num(b)), ONE), 'div': (2, _div, ONE), 'fdiv': (2, _fdiv, ONE), 'mod': (2, _mod, ONE),
    'neg': (1, lambda a: -_num(a), ONE), 'abs': (1, lambda a: abs(_num(a)), ONE), 'floor': (1, lambda a: math.floor(_num(a)), ONE),
    'min2': (2, lambda a, b: min(_num(a), _num(b)), ONE), 'max2': (2, lambda a, b: max(_num(a), _num(b)), ONE),
    'eq': (2, _eq, lambda a, b: size(a) + size(b)), 'ne': (2, lambda a, b: not _eq(a, b), lambda a, b: size(a) + size(b)),
    'lt': (2, lambda a, b: (lambda p: p[0] < p[1])(_cmp(a, b)), ONE), 'le': (2, lambda a, b: (lambda p: p[0] <= p[1])(_cmp(a, b)), ONE),
    'gt': (2, lambda a, b: (lambda p: p[0] > p[1])(_cmp(a, b)), ONE), 'ge': (2, lambda a, b: (lambda p: p[0] >= p[1])(_cmp(a, b)), ONE),
    'not': (1, lambda a: not _bool(a), ONE),
    'len': (1, lambda xs: len(_seq(xs)), ONE), 'nth': (2, _nth, ONE),
    'head': (1, lambda xs: _nonempty(xs, lambda v: v[0]), ONE), 'last': (1, lambda xs: _nonempty(xs, lambda v: v[-1]), ONE),
    'tail': (1, lambda xs: _nonempty(xs, lambda v: v[1:]), ONE), 'init': (1, lambda xs: _nonempty(xs, lambda v: v[:-1]), ONE),
    'cons': (2, lambda v, xs: [v] + _lst(xs), ONE), 'snoc': (2, lambda xs, v: _lst(xs) + [v], ONE),
    'concat': (2, lambda a, b: _lst(a) + _lst(b), ONE),
    'take': (2, lambda xs, n: _lst(xs)[:max(0, _int(n))], ONE), 'drop': (2, lambda xs, n: _lst(xs)[max(0, _int(n)):], ONE),
    'reverse': (1, lambda xs: _lst(xs)[::-1], ONE), 'sort': (1, _sort, lambda xs: _nlogn(_len_of(xs)) * max(1, size(xs) // max(1, _len_of(xs)))),
    'sum': (1, lambda xs: _num(sum(_num(v) for v in _lst(xs))), lambda xs: _len_of(xs)),
    'product': (1, lambda xs: _num(math.prod(_num(v) for v in _lst(xs))), lambda xs: _len_of(xs)),
    'max': (1, lambda xs: _nonempty(xs, lambda v: max(_num(u) for u in v)), lambda xs: _len_of(xs)),
    'min': (1, lambda xs: _nonempty(xs, lambda v: min(_num(u) for u in v)), lambda xs: _len_of(xs)),
    'member': (2, lambda v, xs: any(_eq(v, u) for u in _seq(xs)), lambda v, xs: (size(v) + 1) * _len_of(xs) + 1),
    # persistent keyed maps (72.8): logarithmic updates by path copying; maps never leave a program (run refuses them)
    'mempty': (0, lambda: PM.PMap(), ONE),
    'mput': (3, _mput, lambda m, k, v: _mlog(_map(m)) * (size(k) + 1)), 'mget': (3, _mget, lambda m, k, d: _mlog(_map(m)) * (size(k) + 1)),
    'mhas': (2, lambda m, k: PM.get(_map(m), (_ordkey(k), k)[1])[0], lambda m, k: _mlog(_map(m)) * (size(k) + 1)),
    'mkeys': (1, lambda m: [k for k, _ in PM.items(_map(m))], lambda m: len(_map(m)) + 1),
    'mvalues': (1, lambda m: [v for _, v in PM.items(_map(m))], lambda m: len(_map(m)) + 1),
    'msize': (1, lambda m: len(_map(m)), ONE),
}
# Copy-producing list primitives also pay for their output through _mk (one unit per element built).

# ---- immutable procedures with an append-only provenance ledger (72.6) ----
_PROCS = {}      # name -> (canonical JSON text, parsed definition): verified and type-checked once, when stored or loaded;
                 # the parsed form is private and never handed out or mutated (callers get deep copies)
_LEDGER = []     # append-only events: {'procedure', 'event', 'provenance', 'note', 'at'}
PROVENANCE = ('taught', 'acquired', 'transferred', 'translated-taught')


def _fingerprint(text): return 'p_' + hashlib.sha256(text.encode()).hexdigest()[:16]


def procedure(params, body, provenance, note=''):
    """Store an immutable, content-addressed procedure (identity = its definition only) and append a provenance event.
    The same definition taught today and rediscovered later is one procedure with two ledger events."""
    if provenance not in PROVENANCE: raise Invalid(f'provenance must be one of {PROVENANCE}')
    if type(params) is not int or params < 1: raise Invalid('procedure arity')
    check_ast(body)
    from . import sigma2_types
    sigma2_types.check_procedure(params, body)          # a procedure must type-check before it becomes knowledge
    text = json.dumps({'version': VERSION, 'params': params, 'body': body}, sort_keys=True)
    name = _fingerprint(text); _PROCS.setdefault(name, (text, json.loads(text)))
    _LEDGER.append({'procedure': name, 'event': 'defined' if len([e for e in _LEDGER if e['procedure'] == name]) == 0 else 'reaffirmed',
                    'provenance': provenance, 'note': note, 'at': round(time.time(), 1)})
    return name


def _proc(name):
    hit = _PROCS.get(name)
    if hit is None: raise Invalid(f'unknown procedure {name}')
    return hit[1]


def definition(name):
    """A fresh deep copy of a stored definition (verified when it was stored or loaded)."""
    return copy.deepcopy(_proc(name))


def save_library(path):
    """Persist definitions (canonical texts) and the append-only ledger."""
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'version': VERSION, 'procedures': {n: t for n, (t, _) in sorted(_PROCS.items())}, 'ledger': _LEDGER}, f, indent=1)


def load_library(path):
    """Load a saved library: every definition must match its fingerprint and type-check, else nothing is loaded."""
    from . import sigma2_types
    with open(path, encoding='utf-8') as f: lib = json.load(f)
    staged = {}
    for name, text in lib['procedures'].items():
        if _fingerprint(text) != name: raise Invalid(f'procedure {name} fails its fingerprint')
        d = json.loads(text); check_ast(d['body']); sigma2_types.check_procedure(d['params'], d['body']); staged[name] = (text, d)
    _PROCS.update(staged); _LEDGER.extend(e for e in lib['ledger'] if e not in _LEDGER)
    return len(staged)


def procedures(): return {n: definition(n) for n in _PROCS}
def ledger(): return copy.deepcopy(_LEDGER)


# ---- static structure check (72.6) ----
FIXED = {'lit': 1, 'var': 1, 'let': 2, 'lam': 2, 'if': 3, 'and': 2, 'or': 2, 'map': 2, 'filter': 2, 'fold': 3, 'scan': 3,
         'range': 1, 'iterate': 3, 'while': 4}


def check_ast(t, depth=0):
    """Structural validation of a whole program: known tags, arities, literal values. Raises Invalid (or Exhausted)."""
    if depth > MAX_DEPTH: raise Exhausted('program depth')
    if not isinstance(t, list) or not t or not isinstance(t[0], str): raise Invalid(f'not a node: {str(t)[:60]}')
    tag, args = t[0], t[1:]
    if tag in FIXED and len(args) != FIXED[tag]: raise Invalid(f'{tag} takes {FIXED[tag]} arguments, got {len(args)}')
    if tag == 'lit': validate(args[0]); return
    if tag == 'var':
        if type(args[0]) is not int or args[0] < 0: raise Invalid('variable index'); return
        return
    if tag == 'lam':
        if type(args[0]) is not int or args[0] < 1: raise Invalid('lambda arity')
        return check_ast(args[1], depth + 1)
    if tag == 'prim':
        if not args or not isinstance(args[0], str) or args[0] not in PRIMS: raise Invalid(f'unknown primitive {str(args[:1])[:40]}')
        if len(args) - 1 != PRIMS[args[0]][0]: raise Invalid(f'{args[0]} takes {PRIMS[args[0]][0]} arguments')
        for a in args[1:]: check_ast(a, depth + 1)
        return
    if tag == 'call':
        if not args or not isinstance(args[0], str): raise Invalid('call needs a procedure name')
        for a in args[1:]: check_ast(a, depth + 1)
        return
    if tag == 'app':
        if not args: raise Invalid('app needs a function')
    elif tag not in FIXED and tag not in ('list', 'tuple'): raise Invalid(f'unknown tag {tag}')
    for a in args: check_ast(a, depth + 1)


def apply(f, args, m, depth):
    if not isinstance(f, Closure): raise Invalid('apply needs a function')
    if len(args) != f.n: raise Invalid(f'arity {f.n}, got {len(args)}')
    return ev(f.body, list(args) + f.env, m, depth + 1)


PY_ERRORS = (TypeError, ValueError, OverflowError, IndexError, KeyError, ZeroDivisionError, AttributeError)


def ev(t, env, m, depth=0):
    m.tick()
    if depth > MAX_DEPTH: raise Exhausted('depth')
    tag = t[0]; d = depth + 1
    if tag == 'lit':
        v = t[1]
        if isinstance(v, list): v = copy.deepcopy(v); m.tick(m.logical(v)[0]); return v
        return v
    if tag == 'var':
        i = t[1]
        if not 0 <= i < len(env): raise Invalid('unbound variable')
        return env[i]
    if tag == 'let': return ev(t[2], [ev(t[1], env, m, d)] + env, m, d)
    if tag == 'lam': return Closure(t[1], t[2], env)
    if tag == 'app': return apply(ev(t[1], env, m, d), [ev(a, env, m, d) for a in t[2:]], m, d)
    if tag == 'if': return ev(t[2] if _bool(ev(t[1], env, m, d)) else t[3], env, m, d)
    if tag == 'and': return _bool(ev(t[2], env, m, d)) if _bool(ev(t[1], env, m, d)) else False
    if tag == 'or': return True if _bool(ev(t[1], env, m, d)) else _bool(ev(t[2], env, m, d))
    if tag == 'prim':
        n, f, cost = PRIMS[t[1]]; args = [ev(a, env, m, d) for a in t[2:]]
        try: m.tick(cost(*args)); out = f(*args)
        except PY_ERRORS as e: raise Invalid(f'{t[1]}: {type(e).__name__}')
        if isinstance(out, list): _mk(out, m)
        return out
    if tag == 'list': return _mk([ev(a, env, m, d) for a in t[1:]], m)
    if tag == 'tuple':
        m.tick(len(t) - 1); out = tuple(ev(a, env, m, d) for a in t[1:]); m.logical(out); return out
    if tag in ('map', 'filter'):
        f, xs = ev(t[1], env, m, d), _lst(ev(t[2], env, m, d)); out = []
        for x in xs:
            y = apply(f, [x], m, d)
            if tag == 'map': out.append(y)
            elif _bool(y): out.append(x)
        return _mk(out, m)
    if tag in ('fold', 'scan'):
        f, acc, xs = ev(t[1], env, m, d), ev(t[2], env, m, d), _lst(ev(t[3], env, m, d)); out = []
        for x in xs:
            acc = apply(f, [acc, x], m, d)
            if tag == 'scan': out.append(acc)
        return _mk(out, m) if tag == 'scan' else acc
    if tag == 'range':
        n = _int(ev(t[1], env, m, d))
        if n > MAX_LEN: raise Exhausted('range length')
        return _mk(list(range(max(0, n))), m)
    if tag == 'iterate':
        f, s, n = ev(t[1], env, m, d), ev(t[2], env, m, d), _int(ev(t[3], env, m, d))
        if n > MAX_LEN: raise Exhausted('iterate count')
        for _ in range(max(0, n)): s = apply(f, [s], m, d)
        return s
    if tag == 'while':
        c, f, s, cap = ev(t[1], env, m, d), ev(t[2], env, m, d), ev(t[3], env, m, d), _int(ev(t[4], env, m, d))
        for _ in range(min(cap, MAX_LEN)):
            if not _bool(apply(c, [s], m, d)): return s
            s = apply(f, [s], m, d)
        if _bool(apply(c, [s], m, d)): raise Exhausted('while cap')
        return s
    if tag == 'call':
        p = _proc(t[1]); m.tick()                       # one unit for the call itself; the body is metered as it runs
        return apply(Closure(p['params'], p['body'], []), [ev(a, env, m, d) for a in t[2:]], m, d)
    raise Invalid(f'unknown tag {tag}')


def run(program, x, fuel=None, meter=None, typecheck=False):
    """Evaluate `program` on input x. Returns the value; raises only Invalid, Undefined or Exhausted.
    typecheck=True also runs the static type checker (exnihilo.sigma2_types) before execution."""
    check_ast(program); validate(x)
    if typecheck:
        from . import sigma2_types
        sigma2_types.check(program, x)
    m = meter or Meter(fuel if fuel is not None else budget(x))
    try: out = ev(program, [x], m)
    except RecursionError: raise Exhausted('python recursion')
    if isinstance(out, Closure): raise Invalid('a program must return a value, not a function')
    if isinstance(out, PM.PMap): raise Invalid('a program must return plain values; use mkeys/mvalues')
    validate(out)
    return json.loads(json.dumps(out))                       # tuples become lists at the boundary; a fresh copy


def named(t, scope=('x',)):
    """Compile a named-variable program to canonical de Bruijn form (capture-safe by construction).
    Named forms: ["v", name]; ["fn", [p1 .. pn], body]; ["let", name, value, body]; everything else as in Σ2."""
    scope = list(scope)
    if not isinstance(t, list) or not t or not isinstance(t[0], str): return t
    tag = t[0]
    if tag == 'v':
        if t[1] not in scope: raise Invalid(f'unbound name {t[1]}')
        return ['var', scope.index(t[1])]
    if tag == 'fn': return ['lam', len(t[1]), named(t[2], list(t[1]) + scope)]
    if tag == 'let' and isinstance(t[1], str): return ['let', named(t[2], scope), named(t[3], [t[1]] + scope)]
    if tag in ('lit', 'var'): return t
    if tag in ('prim', 'call'): return [tag, t[1]] + [named(a, scope) for a in t[2:]]
    return [tag] + [named(a, scope) for a in t[1:]]


def nodes(t):
    """AST size: every tagged node counts 1 (literal payloads and variable indices are leaves of their node)."""
    if not (isinstance(t, list) and t and isinstance(t[0], str)): return 0
    return 1 + sum(nodes(c) for c in t[1:] if isinstance(c, list))
