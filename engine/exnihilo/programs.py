"""First-class programs (docs/INVENTION_ENGINE.md section 43, on explore/invention-engine). Default off.

A program value is a tagged record {"__program__": P}, P being the kernel's JSON program representation. `installed()`
adds operators over such values to the operator table (prefix pg_; `p_` is reserved by the kernel for library
references), so the enumerator can compose them like any other operator:
  pg_size   record -> number        nodes of P (the structural cost estimate)
  pg_head   record -> text          the operator at the root of P
  pg_args   record -> list          the argument programs of P, as program records
  pg_arg0   record -> record        the first argument of P
  pg_wrap   text, record -> record  apply a named unary operator of the table to P
  pg_compose record, record -> record   F after G (G substituted for F's input)
  pg_subst  record, record, record -> record   replace every occurrence of one subprogram by another
  pg_typeok record -> bool          P is well-typed on a list input
  pg_eval   record, list -> list    run P on a value through the trusted evaluator
  pg_agree  record, record, list -> bool   equal outputs on each input of a list (finite-domain agreement)
Boundaries: programs are data run only by cosmos.execute; no Python evaluation; names in pg_wrap must already be
unary operators of the table. Evaluation inside evaluation is limited to depth 2, and one budget of NESTED_BUDGET
evaluated nodes spans all nested evaluations of a top-level evaluation (counted with the kernel's work meter).
"""
import contextlib
from contextvars import ContextVar

from . import cosmos
from .cosmos import IDENT, dump, execute, infer, size, substitute

TAG = '__program__'
MAX_EVAL_DEPTH = 2
NESTED_BUDGET = 4096
_DEPTH = ContextVar('programs_eval_depth', default=0)
_BUDGET = ContextVar('programs_eval_budget', default=None)


def quote(p):
    size(p); return {TAG: p}


def _prog(rec):
    if not isinstance(rec, dict) or set(rec) != {TAG}: raise ValueError('program value required')
    p = rec[TAG]; size(p); return p


def _children(p): return [c for c in p[1:]] if p != IDENT else []


def _subst(p, a, b):
    if dump(p) == dump(a): return b
    if not isinstance(p, list) or p == IDENT: return p
    return [p[0], *(_subst(c, a, b) for c in p[1:])]


def _run(p, x):
    depth = _DEPTH.get()
    if depth >= MAX_EVAL_DEPTH: raise ValueError('evaluation depth')
    budget = _BUDGET.get(); own = budget is None
    if own: budget = {'left': NESTED_BUDGET}
    if budget['left'] <= 0: raise ValueError('nested evaluation budget')
    t_d = _DEPTH.set(depth + 1); t_b = _BUDGET.set(budget); meter = {'nodes': 0, 'bytes': 0}; t_m = cosmos._meter.set(meter)
    try: out = execute(p, x, {})
    finally:
        cosmos._meter.reset(t_m); _DEPTH.reset(t_d); _BUDGET.reset(t_b)
        budget['left'] -= meter['nodes']
    if budget['left'] < 0: raise ValueError('nested evaluation budget')
    return out


def _eval(rec, x):
    out = _run(_prog(rec), x)
    if not isinstance(out, list): raise ValueError('pg_eval returns lists')
    return out


def _agree(f, g, xs):
    if not isinstance(xs, list) or len(xs) > 16: raise ValueError('pg_agree takes at most 16 inputs')
    pf, pg = _prog(f), _prog(g)
    for x in xs:
        try: a = dump(_run(pf, x))
        except ValueError as e:
            if 'budget' in str(e) or 'depth' in str(e): raise
            a = 'undefined'
        try: b = dump(_run(pg, x))
        except ValueError as e:
            if 'budget' in str(e) or 'depth' in str(e): raise
            b = 'undefined'
        if a != b: return False
    return True


def _wrap(name, rec):
    spec = cosmos.OPS.get(name) if isinstance(name, str) else None
    if spec is None or len(spec[0]) != 1 or name.startswith('pg_'): raise ValueError('unknown unary operator')
    return quote([name, _prog(rec)])


def _typeok(rec):
    try: infer(_prog(rec), 'list', {}); return True
    except ValueError: return False


OPS = {
    'pg_size': (('record',), 'number', lambda r: size(_prog(r))),
    'pg_head': (('record',), 'text', lambda r: _prog(r)[0]),
    'pg_args': (('record',), 'list', lambda r: [quote(c) for c in _children(_prog(r))]),
    'pg_arg0': (('record',), 'record', lambda r: quote(_children(_prog(r))[0]) if _children(_prog(r)) else (_ for _ in ()).throw(ValueError('no argument'))),
    'pg_wrap': (('text', 'record'), 'record', _wrap),
    'pg_compose': (('record', 'record'), 'record', lambda f, g: quote(substitute(_prog(f), _prog(g)))),
    'pg_subst': (('record', 'record', 'record'), 'record', lambda p, a, b: quote(_subst(_prog(p), _prog(a), _prog(b)))),
    'pg_typeok': (('record',), 'bool', _typeok),
    'pg_eval': (('record', 'list'), 'list', _eval),
    'pg_agree': (('record', 'record', 'list'), 'bool', _agree),
}


@contextlib.contextmanager
def installed():
    added = []
    for name, spec in OPS.items():
        if name in cosmos.OPS or name in cosmos.HIGHER: raise ValueError('name taken')
        cosmos.OPS[name] = spec; added.append(name)
    try: yield
    finally:
        for name in added: cosmos.OPS.pop(name, None)
