"""Static type checker for Σ2 (docs/INVENTION_ENGINE.md 72.6; Astra's audit point C).

Unification-based inference (Hindley-Milner style, monomorphic let) over the IR, before any execution:
  N number, B bool, ('L', t) list, ('T', (t1..tn)) tuple, ('F', (a1..an), r) function, type variables.
It enforces what the interpreter only checks at run time: a fold's state keeps one type; both branches of a lazy `if`
are checked (without evaluating either); lambda parameters and results are typed by use; procedures are typed from
their definitions. `nth` on a tuple needs a literal index (heterogeneous components); on a list any number.
Raises sigma2.Invalid on a type error. Used by typed-hole synthesis to reject impossible partial programs early.
"""
import itertools

from . import sigma2 as S

N, B = 'N', 'B'
_ids = itertools.count()


class TV:
    __slots__ = ('id', 'ref')
    def __init__(self): self.id = next(_ids); self.ref = None
    def __repr__(self): return f't{self.id}'


def L(t): return ('L', t)
def T(*ts): return ('T', tuple(ts))
def F(args, r): return ('F', tuple(args), r)


def find(t):
    while isinstance(t, TV) and t.ref is not None: t = t.ref
    return t


def M(k, v): return ('M', (k, v))


def resolve(t):
    t = find(t)
    if isinstance(t, tuple):
        if t[0] == 'L': return ('L', resolve(t[1]))
        if t[0] in ('T', 'M'): return (t[0], tuple(resolve(u) for u in t[1]))
        if t[0] == 'F': return ('F', tuple(resolve(u) for u in t[1]), resolve(t[2]))
    return t


def occurs(v, t):
    t = find(t)
    if t is v: return True
    if isinstance(t, tuple):
        parts = [t[1]] if t[0] == 'L' else (list(t[1]) if t[0] in ('T', 'M') else list(t[1]) + [t[2]])
        return any(occurs(v, u) for u in parts)
    return False


def unify(a, b):
    a, b = find(a), find(b)
    if a is b or a == b and not isinstance(a, TV): return
    if isinstance(a, TV):
        if occurs(a, b): raise S.Invalid('recursive type')
        a.ref = b; return
    if isinstance(b, TV): return unify(b, a)
    if isinstance(a, tuple) and isinstance(b, tuple) and a[0] == b[0]:
        if a[0] == 'L': return unify(a[1], b[1])
        if len(a[1]) != len(b[1]): raise S.Invalid(f'arity mismatch {resolve(a)} vs {resolve(b)}')
        for u, w in zip(a[1], b[1]): unify(u, w)
        if a[0] == 'F': unify(a[2], b[2])
        return
    raise S.Invalid(f'type mismatch: {resolve(a)} vs {resolve(b)}')


def _sig(name):
    a, k, v = TV(), TV(), TV()
    maps = {'mempty': ((), M(k, v)), 'mput': ((M(k, v), k, v), M(k, v)), 'mget': ((M(k, v), k, v), v), 'mhas': ((M(k, v), k), B),
            'mkeys': ((M(k, v),), L(k)), 'mvalues': ((M(k, v),), L(v)), 'msize': ((M(k, v),), N)}
    if name in maps: return maps[name]
    s = {'add': ((N, N), N), 'sub': ((N, N), N), 'mul': ((N, N), N), 'div': ((N, N), N), 'fdiv': ((N, N), N), 'mod': ((N, N), N),
         'neg': ((N,), N), 'abs': ((N,), N), 'floor': ((N,), N), 'min2': ((N, N), N), 'max2': ((N, N), N),
         'eq': ((a, a), B), 'ne': ((a, a), B), 'lt': ((N, N), B), 'le': ((N, N), B), 'gt': ((N, N), B), 'ge': ((N, N), B),
         'not': ((B,), B), 'head': ((L(a),), a), 'last': ((L(a),), a), 'tail': ((L(a),), L(a)), 'init': ((L(a),), L(a)),
         'reverse': ((L(a),), L(a)), 'sort': ((L(a),), L(a)), 'cons': ((a, L(a)), L(a)), 'snoc': ((L(a), a), L(a)),
         'concat': ((L(a), L(a)), L(a)), 'take': ((L(a), N), L(a)), 'drop': ((L(a), N), L(a)),
         'sum': ((L(N),), N), 'product': ((L(N),), N), 'max': ((L(N),), N), 'min': ((L(N),), N), 'member': ((a, L(a)), B)}
    return s[name]


def value_type(v):
    if type(v) is bool: return B
    if type(v) in (int, float): return N
    if isinstance(v, tuple): return T(*[value_type(u) for u in v])
    if isinstance(v, list):
        t = TV()
        for u in v: unify(t, value_type(u))
        return L(t)
    raise S.Invalid('untypable value')


def fn_of(t, env, params, ret=None):
    """Check a function argument against expected parameter types (bidirectional): a literal lambda gets `params`
    bound directly, so its body sees them resolved; any other function expression is unified with F(params, r)."""
    r = ret if ret is not None else TV()
    if t[0] == 'lam':
        if t[1] != len(params): raise S.Invalid(f'lambda arity {t[1]}, expected {len(params)}')
        unify(infer(t[2], list(params) + env), r); return r
    unify(infer(t, env), F(params, r)); return r


def infer(t, env, procs=None):
    tag = t[0]
    if tag == 'lit': return value_type(t[1])
    if tag == 'var':
        if not 0 <= t[1] < len(env): raise S.Invalid('unbound variable')
        return env[t[1]]
    if tag == 'let': return infer(t[2], [infer(t[1], env)] + env)
    if tag == 'lam':
        ps = [TV() for _ in range(t[1])]; return F(ps, infer(t[2], ps + env))
    if tag == 'app':
        r = TV(); unify(infer(t[1], env), F([infer(a, env) for a in t[2:]], r)); return r
    if tag == 'if':
        unify(infer(t[1], env), B); a = infer(t[2], env); unify(a, infer(t[3], env)); return a
    if tag in ('and', 'or'):
        unify(infer(t[1], env), B); unify(infer(t[2], env), B); return B
    if tag == 'prim':
        name, args = t[1], t[2:]
        if name in ('nth', 'len'):
            ta = find(infer(args[0], env))
            if isinstance(ta, tuple) and ta[0] == 'T':
                if name == 'len': return N
                if args[1][0] != 'lit' or type(args[1][1]) is not int or not 0 <= args[1][1] < len(ta[1]):
                    raise S.Invalid('tuple index must be a literal in range')
                return ta[1][args[1][1]]
            e = TV(); unify(ta, L(e))
            if name == 'len': return N
            unify(infer(args[1], env), N); return e
        ins, out = _sig(name)
        for a, want in zip(args, ins): unify(infer(a, env), want)
        return out
    if tag == 'list':
        e = TV()
        for a in t[1:]: unify(e, infer(a, env))
        return L(e)
    if tag == 'tuple': return T(*[infer(a, env) for a in t[1:]])
    if tag in ('map', 'filter'):                       # data first, then the function against the element type
        a = TV(); unify(infer(t[2], env), L(a))
        r = fn_of(t[1], env, [a], B if tag == 'filter' else None)
        return L(a) if tag == 'filter' else L(r)
    if tag in ('fold', 'scan'):
        s = infer(t[2], env); a = TV(); unify(infer(t[3], env), L(a))
        fn_of(t[1], env, [s, a], s)                     # the state keeps one type
        return s if tag == 'fold' else L(s)
    if tag == 'range': unify(infer(t[1], env), N); return L(N)
    if tag == 'iterate':
        s = infer(t[2], env); unify(infer(t[3], env), N); fn_of(t[1], env, [s], s); return s
    if tag == 'while':
        s = infer(t[3], env); unify(infer(t[4], env), N); fn_of(t[1], env, [s], B); fn_of(t[2], env, [s], s); return s
    if tag == 'call':                                  # bidirectional (72.7): arguments first, then the body at their types
        d = S._proc(t[1])
        if len(t) - 2 != d['params']: raise S.Invalid('procedure arity')
        return infer(d['body'], [infer(a, env) for a in t[2:]])
    raise S.Invalid(f'unknown tag {tag}')


def check(program, x=None, input_type=None):
    """Static type of `program` on an input of x's type (or input_type). Raises sigma2.Invalid on a type error."""
    S.check_ast(program)
    tin = input_type if input_type is not None else value_type(x)
    return resolve(infer(program, [tin]))


def check_procedure(params, body):
    """A procedure body must type-check for SOME parameter types (fresh variables); raises sigma2.Invalid otherwise.
    Required before a procedure enters REI's executable knowledge (72.7)."""
    S.check_ast(body)
    ps = [TV() for _ in range(params)]
    return resolve(F(ps, infer(body, ps)))
