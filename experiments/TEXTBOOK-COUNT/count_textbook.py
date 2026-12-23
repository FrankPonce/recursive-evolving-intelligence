"""TEXTBOOK-COUNT (PLAN.md): how many concepts equal a textbook function, or are one step from one. CUSTODIAN tool: it executes
the authors' concept code and prints COUNTS ONLY (no name, id, program or value). No solver.

    py -3.12 -I count_textbook.py --families DIR --oracle2 DIR --textbook FILE --sha256 HEX [--json OUT]
    py -3.12 -I count_textbook.py --families DIR --oracle2 DIR --check
"""
import argparse
import hashlib
import importlib.util
import inspect
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT, HERE.parent / 'ORACLE-2'): sys.path.insert(0, str(p))
KS = range(10)
FIRST, TOTAL, NEED, GAINED = 50, 100, 6, 3
UNARY = ('reverse', 'sort', 'unique', 'flatten', 'adjacent', 'delta', 'd_every2', 'd_nsort', 'd_scan', 'd_tail', 'd_init',
         'sum', 'length', 'd_head', 'd_last', 'd_max', 'd_min', 'd_product', 'abs', 'd_single')
WITH_K = {'d_take': (0,), 'd_drop': (0,), 'd_snoc': (0,), 'd_nth': (0,), 'd_cons': (1,), 'add': (0, 1), 'subtract': (0, 1), 'd_mul': (0, 1),
          'd_fdiv': (0, 1), 'd_mod': (0, 1), 'pair': (0, 1)}                                   # operator: slots the value may take
MAPS, FILTERS = ('abs', 'add', 'subtract', 'd_mul', 'd_fdiv', 'd_mod'), {'d_even': (0,), 'd_gt': (0, 1), 'equal': (0,)}


class Undefined(Exception): pass


def norm(v):
    if isinstance(v, (list, tuple)): return [norm(x) for x in v]
    if type(v) in (int, bool, float): return v
    raise Undefined


def safe(f):
    """f on a copy, normalized; every failure is Undefined"""
    def g(x):
        try: return norm(f(norm(x)))
        except Exception: raise Undefined from None  # noqa: BLE001
    return g


def fits(kind, v): return kind == '*' or (type(v) is list if kind == 'list' else type(v) in (int, float))


def operator(ops, name, slot=0, k=None):
    args, _, fn = ops[name][:3]
    def f(v):
        if not fits(args[slot], v): raise Undefined
        return fn(v) if len(args) == 1 else fn(*((v, k) if slot == 0 else (k, v)))
    return safe(f)


def steps(ops):
    return [operator(ops, n) for n in UNARY] + [operator(ops, n, s, k) for n, ss in WITH_K.items() for s in ss for k in KS]


def element_steps(ops):
    def mapped(q): return safe(lambda x: [q(v) for v in x] if type(x) is list else 1 / 0)
    def kept(q): return safe(lambda x: [v for v in x if q(v) is True] if type(x) is list else 1 / 0)
    inst = lambda n, ss: [operator(ops, n)] if len(ops[n][0]) == 1 else [operator(ops, n, s, k) for s in ss for k in KS]  # noqa: E731
    return [mapped(q) for n in MAPS for q in inst(n, (0, 1))] + [kept(q) for n, ss in FILTERS.items() for q in inst(n, ss)]


def inputs():
    g = random.Random('textbook-count/inputs/1'); rnd = lambda hi: [g.randint(0, hi) for _ in range(g.randint(3, 9))]  # noqa: E731
    edge = [[7] * 5, [0] * 4, [99] * 3, list(range(1, 10)), list(range(9, 0, -1)), [2, 5] * 4, [0, 8, 3, 8], [6, 1, 9, 0], [1, 2, 3], [4, 4, 4, 1, 1, 2, 2, 2, 4], [99, 0, 99, 0, 50], [10, 20, 30, 40, 50, 60, 70, 80, 90]]
    return [rnd(99) for _ in range(16)] + [rnd(9) for _ in range(12)] + edge


def more_inputs():
    g = random.Random('textbook-count/inputs/2'); return [[g.randint(0, g.choice((9, 99))) for _ in range(g.randint(3, 9))] for _ in range(400)]


SHORT = [[], [0], [7], [3, 3], [1, 5], [8, 2]]


def key(f, x):
    try: return repr(f(x))
    except Undefined: return None


class Targets:
    """the concepts' outputs; match(cand) gives the concepts that cand equals on every input where they are defined"""

    def __init__(self, concepts, xs):
        self.xs = xs; self.out = [[key(c, x) for x in xs] for c in concepts]
        self.live = [i for i, o in enumerate(self.out) if any(v is not None for v in o)]     # defined nowhere: matches nothing

    def match(self, value):
        """value(j): the candidate's value on input j, or Undefined"""
        left = self.live
        for j in range(len(self.xs)):
            try: v = repr(value(j))
            except Undefined: v = None
            left = [i for i in left if self.out[i][j] is None or self.out[i][j] == v]
            if not left: return left
        return left


def table(f, xs):
    out = []
    for x in xs:
        try: out.append(f(x))
        except Undefined: out.append(Undefined)
    return out


def at(tab, j):
    if tab[j] is Undefined: raise Undefined
    return tab[j]


def cover(T, funcs, stp):
    """({concept: matching functions, equal}, {concept: matching functions, one step})"""
    eq, one = {}, {}; before = [(s, table(s, T.xs)) for s in stp]
    for f in funcs:
        tf = table(f, T.xs)
        for i in T.match(lambda j: at(tf, j)): eq.setdefault(i, []).append(f)
        for s, ts in before:
            for i in T.match(lambda j: s(at(tf, j))): one.setdefault(i, []).append(lambda x, s=s, f=f: s(f(x)))  # noqa: B023
            for i in T.match(lambda j: f(at(ts, j))): one.setdefault(i, []).append(lambda x, s=s, f=f: f(s(x)))  # noqa: B023
    return eq, one


def also_on(concepts, found, xs):
    """how many of the concepts have a matching function that also agrees on xs (where the concept is defined)"""
    n = 0
    for i, fs in found.items():
        want = [key(concepts[i], x) for x in xs]; n += any(all(w is None or key(f, x) == w for x, w in zip(xs, want)) for f in fs)
    return n


def count(concepts, solved, book, taught, ops):
    """concepts: functions; solved: flags; book: [[instances of one textbook function]] in order; taught: functions"""
    xs = inputs(); concepts = [safe(c) for c in concepts]; T = Targets(concepts, xs); stp, el = steps(ops), element_steps(ops); N = range(len(concepts))
    hers = {i for d in cover(T, stp + el + [safe(t) for t in taught], stp) for i in d}
    split = lambda S: {'all': len(S), 'she solves alone': sum(solved[i] for i in S), 'she does not': sum(not solved[i] for i in S)}  # noqa: E731
    rep = {'concepts': split(set(N)), 'already hers': split(hers), 'chance control (up to two steps, no textbook)': split({i for d in cover(T, stp, stp) for i in d})}
    def part(n):
        fs = [safe(f) for inst in book[:n] for f in inst]; eq, one = cover(T, fs, stp); E, O = set(eq), set(one) - set(eq); A = E | O
        found = {i: eq.get(i, []) + one.get(i, []) for i in A}; wide = {i for d in cover(T, fs, stp + el) for i in d}
        return A, {'equal': split(E), 'one step (not equal)': split(O), 'equal or one step': split(A), 'of these already hers': split(A & hers), 'of these not already hers': split(A - hers),
                   'descriptive': {'also agree on 400 further inputs': also_on(concepts, found, more_inputs()), 'also agree on 6 lists of 0 to 2 numbers': also_on(concepts, found, SHORT),
                                   'equal or one step, element steps allowed': split(wide), 'of these not already hers': split(wide - hers)}}
    A, rep[f'first {FIRST}'] = part(FIRST); _, rep[f'all {len(book)}'] = part(len(book))
    rep['descriptive: chance control, element steps allowed'] = split({i for d in cover(T, stp + el, stp + el) for i in d})
    g = sum(not solved[i] and i not in hers for i in A)
    rep['decision'] = {'equal or one step, first 50': len(A), 'distinct behaviors among them': len({tuple(map(str, T.out[i])) for i in A}), 'needed': NEED, 'verdict': 'DEAD' if len(A) < NEED else 'NOT DEAD', 'not solved alone and not already hers': g,
                       'note': f'fewer than {GAINED}: a pass is mostly about things she already has' if g < GAINED else f'at least {GAINED} are new to her'}
    return rep


def check(concepts, solved):
    xs = inputs(); T = Targets([safe(c) for c in concepts], xs); left = [[j for j, v in enumerate(o) if v is not None] for o in T.out]
    return {'concepts': len(concepts), 'inputs': len(xs), 'solved alone': sum(solved), 'fewest inputs left': min(map(len, left)), 'concepts with fewer than 30 inputs left': sum(len(l) < 30 for l in left),
            'constant': sum(len({o[j] for j in l}) == 1 for o, l in zip(T.out, left)), 'identity': sum(bool(l) and all(o[j] == repr(xs[j]) for j in l) for o, l in zip(T.out, left)),
            'distinct behaviors': len({tuple(map(str, o)) for o in T.out}), 'output is a list of numbers': sum(all(type(v) is int for j in l for v in (lambda y: y if isinstance(y, list) else [None])(json.loads(o[j]))) for o, l in zip(T.out, left))}


def instances(entry):
    """one registry entry as functions of the list alone: itself, or one per k"""
    vals = [entry] if callable(entry) else list(entry.values()) if isinstance(entry, dict) else list(entry) if isinstance(entry, (list, tuple)) else []
    fs = [v for v in vals if callable(v)]
    if len(fs) != 1: sys.exit('refused: a registry entry does not hold exactly one function')
    f = fs[0]; ps = [p.name for p in inspect.signature(f).parameters.values() if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    if len(ps) == 1: return [f]
    if len(ps) != 2: sys.exit('refused: a function takes neither the list nor the list and k')
    return [(lambda x, k=k: f(k, x)) if ps[0] == 'k' else (lambda x, k=k: f(x, k)) for k in KS]


def load_book(path, sha):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != sha.lower(): sys.exit('refused: the textbook does not have the given hash')
    sp = importlib.util.spec_from_file_location('textbook_under_count', path); m = importlib.util.module_from_spec(sp); sys.dont_write_bytecode = True; sp.loader.exec_module(m)
    reg = list(m.FUNCTIONS.values()) if isinstance(m.FUNCTIONS, dict) else list(m.FUNCTIONS)
    if len(reg) != TOTAL: sys.exit(f'refused: {len(reg)} functions, {TOTAL} expected')
    return [instances(e) for e in reg]


def material(families, oracle2):
    """the 24 concepts and whether arm A of ORACLE-2 solves an alone task of each (split_counts.py's rule)"""
    import oracle2 as O
    from verdict_oracle2 import rows
    fams = O._families(families); A = rows(Path(oracle2), 'dev592', 'A'); alone = O.alone_tasks(families)
    ids = [(f, c) for f in sorted(fams) for c in sorted(fams[f]['concepts'])]
    solved = [any((A.get(x) or {}).get('hidden_kernel') is True for x in alone.get(i, [])) for i in ids]
    if sorted(fams) != ['S0', 'S1', 'S2', 'S3'] or len(ids) != 24 or sum(solved) != 12: sys.exit(f'refused: {len(fams)} families, {len(ids)} concepts, {sum(solved)} solved alone; 4, 24 and 12 expected')
    return [fams[f]['env'][c] for f, c in ids], solved


def vocabulary(run):
    """run(ops, taught functions) inside her language, with the 64 taught entries installed by name"""
    from rei.solver import ab_ctx, language
    from exnihilo import cosmos
    es = json.loads((ROOT / 'rei' / 'knowledge' / 'teach_store_v1.json').read_text(encoding='utf-8'))['entries']
    with language(), ab_ctx():
        names = [e['name'] for e in es if e['name'] not in cosmos.OPS]
        try:
            for e in es: cosmos.OPS[e['name']] = (('list',), 'list', lambda x, b=e['body']: cosmos.execute(b, x, {}))
            return run(cosmos.OPS, [cosmos.OPS[e['name']][2] for e in es])
        finally:
            for n in names: cosmos.OPS.pop(n, None)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('--families', required=True); ap.add_argument('--oracle2', required=True); ap.add_argument('--textbook'); ap.add_argument('--sha256')
    ap.add_argument('--check', action='store_true'); ap.add_argument('--json'); a = ap.parse_args(argv)
    concepts, solved = material(a.families, a.oracle2)
    if a.check: print(json.dumps(check(concepts, solved), indent=1)); return
    if not (a.textbook and a.sha256): sys.exit('refused: --textbook and --sha256 are needed')
    book = load_book(a.textbook, a.sha256)
    rep = {'textbook_sha256': a.sha256.lower(), 'functions': len(book), 'of them with k': sum(len(i) > 1 for i in book), 'material': check(concepts, solved),
           **vocabulary(lambda ops, taught: count(concepts, solved, book, taught, ops))}
    print(json.dumps(rep, indent=1))
    if a.json: Path(a.json).write_bytes((json.dumps(rep, indent=1) + '\n').encode())


if __name__ == '__main__':
    main()
