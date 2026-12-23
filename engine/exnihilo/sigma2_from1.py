"""Translate Σ1 programs (the frozen kernel's JSON programs) into Σ2, preserving Σ1's semantics on the shared fragment
(docs/INVENTION_ENGINE.md 72.2). Used for differential tests and to carry taught Σ1 knowledge into Σ2 with its provenance.

Compositional: Σ1 operators without a Σ2 primitive become Σ2 compositions (unique -> fold with member; delta -> map over
range; e_mapi -> let + map over indices). Σ1 quirks are kept: nth wraps modulo the length; tail/init of [] give [];
d_even is x mod 2 == 0. Conditionals become Σ2's lazy `if`, which can succeed where Σ1's eager one fails.
Raises NotTranslatable for operators outside the fragment.
"""


class NotTranslatable(ValueError): pass


def V(i): return ['var', i]
def P(name, *a): return ['prim', name] + list(a)


FIRST = {'add': 'add', 'subtract': 'sub', 'd_mul': 'mul', 'd_div': 'div', 'd_floor': 'floor', 'd_mod': 'mod', 'abs': 'abs',
         'equal': 'eq', 'd_gt': 'gt', 'length': 'len', 'sum': 'sum', 'd_product': 'product', 'd_max': 'max', 'd_min': 'min',
         'd_head': 'head', 'd_last': 'last', 'reverse': 'reverse', 'd_nsort': 'sort', 'd_take': 'take', 'd_drop': 'drop',
         'd_cons': 'cons', 'd_snoc': 'snoc', 'concat': 'concat'}


def tr(p, X=None):
    """Σ2 term for Σ1 program p, where X is the Σ2 term standing for Σ1's `input` in this context."""
    X = X if X is not None else V(0)
    if p == ['input']: return X
    op = p[0]; a = p[1:]
    if op.startswith('d_k') and op[3:].isdigit(): return ['lit', int(op[3:])]
    if op in FIRST: return P(FIRST[op], *[tr(q, X) for q in a])
    if op == 'd_even': return P('eq', P('mod', tr(a[0], X), ['lit', 2]), ['lit', 0])
    if op in ('d_ifn', 'd_ifl'): return ['if'] + [tr(q, X) for q in a]
    if op == 'pair': return ['list', tr(a[0], X), tr(a[1], X)]
    if op == 'd_tail': return P('drop', tr(a[0], X), ['lit', 1])
    if op == 'd_init': return ['let', tr(a[0], X), P('take', V(0), P('sub', P('len', V(0)), ['lit', 1]))]
    if op == 'd_nth': return ['let', tr(a[0], X), P('nth', V(0), P('mod', tr(a[1], X) if _closed(a[1]) else _no(a[1]), P('len', V(0))))]
    if op == 'unique': return ['fold', ['lam', 2, ['if', P('member', V(1), V(0)), V(0), P('snoc', V(0), V(1))]], ['lit', []], tr(a[0], X)]
    if op == 'delta': return ['let', tr(a[0], X), ['map', ['lam', 1, P('sub', P('nth', V(1), P('add', V(0), ['lit', 1])), P('nth', V(1), V(0)))],
                                                    ['range', P('sub', P('len', V(0)), ['lit', 1])]]]
    if op == 'h_map': return ['map', ['lam', 1, tr(a[0], V(0))], tr(a[1], X)]
    if op == 'h_filter': return ['filter', ['lam', 1, tr(a[0], V(0))], tr(a[1], X)]
    if op in ('e_scan0', 'e_fold0'):
        return ['scan' if op == 'e_scan0' else 'fold', ['lam', 2, tr(a[0], ['list', V(0), V(1)])], ['lit', 0], tr(a[1], X)]
    if op == 'e_mapi': return ['let', tr(a[1], X), ['map', ['lam', 1, tr(a[0], ['list', V(0), P('nth', V(1), V(0))])], ['range', P('len', V(0))]]]
    if op == 'e_filteri':
        return ['let', tr(a[1], X), ['map', ['lam', 1, P('nth', V(1), V(0))], ['filter', ['lam', 1, tr(a[0], ['list', V(0), P('nth', V(1), V(0))])],
                                                                               ['range', P('len', V(0))]]]]
    raise NotTranslatable(op)


def _closed(p):
    """An index expression that does not mention the input (constants), safe to place under the let binder."""
    return 'input' not in str(p) or p[0].startswith('d_k')


def _no(p): raise NotTranslatable('d_nth with an input-dependent index')
