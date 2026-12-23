"""The textbook (rei/textbook.py) on more than integer lists: text, true/false, tuples, grids, pairs, decimals and several arguments.

A task of these kinds reaches the solver ENCODED, with its types (rei/types1.py); rei/kinds.py converts one value at a time. Here: which of a
volume's functions can be held in their own form, their operator, their source for compiled programs, and the picker for such tasks.
A function is offered in one of two ways: on the task's input or its arguments, or on every element of the input list (map; a true/false one
also as a filter). If its last argument is an integer the task does not supply, the picker tries k = 0..9, as for integer lists.
REI_TEXTBOOK_KINDS=0: tasks of these kinds get what integer lists get, as before.
"""
import inspect
import os
import re

from rei import kinds as K, seqtypes as ST

ON = [os.environ.get('REI_TEXTBOOK_KINDS', '') != '0']
MOST_ARGUMENTS = 3
MOST_WAYS = 4                                              # ways to supply a function's arguments from one task
DIRECT = [None]                                            # a program of one function that fits every visible case, from the last run
X = ['input']


def held(args, returns):
    """can REI hold a function of these annotations in its own form?"""
    try: [K.parse(a) for a in (*args, returns)]
    except (ValueError, SyntaxError): return False
    return 1 <= len(args) <= MOST_ARGUMENTS


# ---- the operator ----------------------------------------------------------------------------------------------------
def leaves(v): return 1 + sum(map(leaves, v)) if isinstance(v, list) else 1


def cost(vs):
    """steps of a call whose real cost is not known: quadratic in the size, and linear in every whole-number argument"""
    s = sum(map(leaves, vs))
    return s * s + s * sum(int(abs(v)) for v in vs if type(v) in (int, float)) + 1


def steps(e, vs):
    if all(type(v) is int for v in vs) and len(vs) <= 2 and set(e['args']) == {'int'}: return e['count'](1, vs[:1], vs[1] if len(vs) == 2 else None)
    return cost(vs)


def apply(e, vs, charge):
    """the function's value as the kernel holds it; ValueError if it is undefined, too large or too long; charge(visits) comes before the work"""
    from rei import textbook as T
    try: xs = [K.take(v, a) for v, a in zip(vs, e['parsed'])]
    except (ValueError, OverflowError): charge(1); raise ValueError('textbook: argument kind') from None
    s = steps(e, vs)
    if s > T.MAX_STEPS: charge(1); raise ValueError('textbook: too many steps')
    charge(T.visits(s))
    try: y = K.give(e['fn'](*xs), e['gives'])
    except Exception as err: raise ValueError(f'textbook: {type(err).__name__}') from None  # noqa: BLE001
    charge(T.visits(leaves(y)))
    return y


def spec(e, k, charge):
    kinds = tuple(map(K.kernel_kind, e['parsed'])); out = K.kernel_kind(e['gives'])
    if k is None: return kinds, out, lambda *vs, e=e: apply(e, vs, charge)
    return kinds[:-1], out, lambda *vs, e=e, k=k: apply(e, (*vs, k), charge)


def source(name, e, k, own):
    """(signature, source lines of _<name>) of an operator of this kind, for rei/to_python.py; own: the function's own source lines"""
    from rei import textbook as T
    n = len(e['args']); given = [f'x{i}' for i in range(n - (k is not None))]; ins, out, _ = spec(e, k, None)
    plain = set(e['args']) == {'int'} and n <= 2
    code = [l for f in (K.take, K.give, leaves, cost) for l in inspect.getsource(f).rstrip().splitlines()]
    code = [re.sub(r'\b(take|give|leaves|cost)\b(?=\(|,)', r'_\1', l) for l in code]
    head = [f'def _{name}({", ".join(given)}):', '    import math', *('    ' + l if l else l for l in own), f'    _fn = {e["base"]}', *('    ' + l if l else l for l in code),
            f'    vs = [{", ".join(given + ([str(k)] if k is not None else []))}]',
            f'    a = [_take(v, t) for v, t in zip(vs, {list(e["parsed"])!r})]']
    if plain: head += ['    n = 1; xs = vs[:1]' + ('; k = vs[1]' if n == 2 else ''), f'    s = {e["steps"]}']
    else: head += ['    s = _cost(vs)']
    return (ins, out), head + [f"    if s > {T.MAX_STEPS}: raise ValueError('too many steps')", f'    try: return _give(_fn(*a), {e["gives"]!r})',
                               "    except Exception as err: raise ValueError('undefined') from None"]


# ---- the picker ------------------------------------------------------------------------------------------------------
def typed(task):
    """the task with its types if this picker is for it, else None: a front-door task, or integers / integer lists to what the ordinary picker
    does not take (an integer as input, true/false as output)"""
    if not ON[0] or not task.get('cases'): return None
    if task.get('types'): return task
    ints = lambda v: type(v) is list and all(type(a) is int for a in v)  # noqa: E731
    xs, ys = ([c[k] for c in task['cases']] for k in ('input', 'output'))
    kind = lambda vs: 'Int' if all(type(v) is int for v in vs) else 'Bool' if all(type(v) is bool for v in vs) else 'Seq[Int]' if all(map(ints, vs)) else None  # noqa: E731
    i, o = kind(xs), kind(ys)
    if i is None or o is None or i == 'Bool' or i == 'Seq[Int]' and o != 'Bool': return None
    return dict(task, types={'scheme': ST.SCHEME, 'in': i, 'out': o})


def ways(task, tt, e):
    """[(on elements?, k or None, argument programs)] for one function"""
    args = e['args']; short = len(args) > 1 and args[-1] == 'int'; out = []
    for w in K.arguments(task, args)[:MOST_WAYS]: out.append((False, None, w))
    for w in K.arguments(task, args[:-1])[:MOST_WAYS] if short else (): out += [(False, k, w) for k in range(10)]
    t = tt[0]
    if isinstance(t, ST.Seq) and t != ST.Str and len(args) - short == 1 and K.fits(e['parsed'][0], t.elem): out += [(True, k, None) for k in (range(10) if short else (None,))]
    return out


def value(p, x): return x if p == X else x[int(re.match(r'd_a(\d+)', p[0]).group(1))]


def _program(name, e, each, w, keeps):
    if not each: return [name, *w]
    i, o = K.kernel_kind(e['parsed'][0]), K.kernel_kind(e['gives'])
    if keeps: return [{'number': 'h_filter', 'list': 'e_filter'}.get(i), [name, X], X]
    return [{('number', 'number'): 'h_map', ('list', 'number'): 'e_mapn', ('list', 'list'): 'e_map'}.get((i, o)), [name, X], X]


def pick(task, entries, n, room=None, until=None):
    """as textbook.pick: ([(position, k or None)] best first, at most n; visits; whether it was stopped). Functions whose result has the kind of
    the answers are looked at first. DIRECT: a program that already fits"""
    from exnihilo import macfac, semantic_memory as SM
    from rei import textbook as T
    from rei.solver import Rei
    tt = ST.task_types(task); cases = task['cases'][:T.MAX_CASES]; xs = [c['input'] for c in cases]; ys = [c['output'] for c in cases]
    spent = [0]; ranked, same = [], set(); DIRECT[0] = None; T.REACHED[0] = done = []; base = sum(map(leaves, xs)) + sum(map(leaves, ys))

    def charge(v):
        spent[0] += v
        if room is not None and spent[0] > room or until is not None and T._time.perf_counter() > until: raise T.Stop

    def score(outs):
        if repr(outs) == repr(ys): return 4.0
        charge(2 * (sum(map(leaves, outs)) + base))
        s = 0.5 * sum(SM.similarity(o, y) for o, y in zip(outs, ys)) / len(ys)
        if isinstance(xs[0], list): s += 0.5 * macfac.cosine(ft, macfac.features(list(zip(xs, outs))))
        if type(ys[0]) is bool and all(type(o) is bool and o != y for o, y in zip(outs, ys)): return s + T.EXACT_AFTER_STEP
        near = Rei.one_step(outs, ys) if isinstance(ys[0], list) and isinstance(outs[0], list) else 0.0
        if near < T.EXACT_AFTER_STEP and isinstance(outs[0], list) and T._after(outs, ys): near = T.EXACT_AFTER_STEP
        return s + near

    def outputs(e, each, k, w):
        """[(values, is it a filter?)]"""
        more = () if k is None else (k,)
        if not each: return [([apply(e, (*(value(p, x) for p in w), *more), charge) for x in xs], False)]
        vals = [[apply(e, (v, *more), charge) for v in x] for x in xs]
        if e['gives'] != ('bool',): return [(vals, False)]
        return [([[v for v, r in zip(x, rs) if r] for x, rs in zip(xs, vals)], True), ([[int(r) for r in rs] for rs in vals], False)]
    try:
        charge(T.visits(base)); ft = macfac.features(list(zip(xs, ys))) if isinstance(xs[0], list) else None
        found = [(not K.fits(e['gives'], tt[1]), j, i, e) for j, (i, e) in enumerate(entries) if e.get('args')]
        T.COMPARED[0] = len(found)
        for _, _, i, e in sorted(found, key=lambda f: f[:2]):
            best = None
            for each, k, w in ways(task, tt, e):
                try: got = outputs(e, each, k, w)
                except ValueError: continue
                for outs, keeps in got:
                    if outs == xs or len(outs) > 1 and all(o == outs[0] for o in outs) and outs != ys: continue      # does nothing, or ignores the input
                    s = score(outs)
                    if s == 4.0 and DIRECT[0] is None:
                        p = _program(T.spec(e, k)[0], e, each, w, keeps)
                        if p[0] is not None and (not each or tt[1] != ST.Seq(ST.Flag)): DIRECT[0] = p
                    if best is None or s > best[0]: best = (s, k, repr(outs))
            if best is not None and best[2] not in same: same.add(best[2]); ranked.append((-best[0], i, best[1]))
            done.append(i)
        stopped = False
    except T.Stop: stopped = True
    return [(i, k) for _, i, k in sorted(ranked, key=lambda r: r[:2])[:n]], spent[0] if room is None else min(spent[0], room), stopped
