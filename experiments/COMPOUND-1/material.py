"""COMPOUND-1 material (CUSTODIAN-BRIEF.md): two batches per domain, B's witnesses written with ["use", <A concept>, argument]. Pure functions:
expansion of `use`, the two cuts, the pairing of domains and the paired test. Executes nothing."""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent / 'SMALLER-LESSONS', HERE.parent / 'STEPPING-STONES', HERE):
    if str(p) not in sys.path: sys.path.insert(0, str(p))
import killtest as KT  # noqa: E402
CUTS = ('short', 'full')


def load(spec):
    """(concepts {id: {'id', 'domain', 'batch', 'witness', maybe 'earlier'}}, module with draw / draw_hidden, tasks)"""
    if spec == 'toys':
        import toys_compound as toys
        return {c['id']: c for c in toys.CONCEPTS}, toys, toys.TASKS
    import importlib.util
    d = Path(spec); wit = json.loads((d / 'witnesses.json').read_text(encoding='utf-8')); wit = wit.get('witnesses', wit)
    cs = {c['id']: {**c, 'witness': wit[c['id']]} for c in json.loads((d / 'concepts.json').read_text(encoding='utf-8'))['concepts']}
    s = importlib.util.spec_from_file_location('compound_material', d / 'concepts.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return cs, m, json.loads((d / 'tasks.json').read_text(encoding='utf-8'))['tasks'] if (d / 'tasks.json').exists() else []   # no tasks yet: count and screen


def expand_uses(w, wits, higher):
    """(plain program, inside, uses): every ["use", A, arg] replaced by A's witness with arg in place of its input. inside: paths of nodes that
    belong to an A concept below its root (what a short lesson leaves out); uses: {path of the A concept's root: A}."""
    inside, uses = set(), {}

    def put(p, path):                                       # a node of B's own program
        if not isinstance(p, list) or not p: return p
        if p[0] == 'use': uses[path] = p[1]; return graft(wits[p[1]], p[2], path, path, True)
        return [p[0]] + [put(c, path + (i,)) for i, c in enumerate(p[1:], start=1)]

    def graft(a, arg, path, root, outer):                   # a node of A's program; outer: its input is the concept's input
        if not isinstance(a, list) or not a: return a
        if a == ['input'] and outer: return put(arg, path)
        if a[0] == 'use': raise ValueError('a batch A witness may not use another concept')
        if path != root: inside.add(path)
        if KT.is_const(a): return a
        return [a[0]] + [graft(c, arg, path + (i,), root, outer and not (a[0] in higher and i == 1)) for i, c in enumerate(a[1:], start=1)]
    return put(w, ()), inside, uses


def lesson(w, wits, higher, cut):
    """(program, steps, uses). full: every step, A's own steps included. short: A's inner steps are left out; A's value is still asked for, as
    examples, never by name."""
    p, inside, uses = expand_uses(w, wits, higher); steps = KT.cut(p, higher)
    return p, [s for s in steps if cut == 'full' or s['path'] not in inside], uses


def others(sizes):
    """{domain: the other domain whose batch A it gets as placebo}: neighbors by number of kept pieces swap; an odd one out makes a ring of three"""
    d = sorted(sizes, key=lambda x: (sizes[x], x)); out = {}
    if len(d) < 2: raise ValueError('the placebo needs two domains')
    end = len(d) - 3 if len(d) % 2 else len(d)
    for i in range(0, end, 2): out[d[i]], out[d[i + 1]] = d[i + 1], d[i]
    if len(d) % 2: a, b, c = d[-3:]; out.update({a: b, b: c, c: a})
    return out


def sign_p(w, l): return sum(math.comb(w + l, k) for k in range(w, w + l + 1)) / 2 ** (w + l) if w + l else 1.0


def paired(score_a, score_b):
    """two {domain: score}; the domain is the unit"""
    d = {k: score_a[k] - score_b[k] for k in score_a}; w, l = sum(v > 0 for v in d.values()), sum(v < 0 for v in d.values())
    return {'domains': len(d), 'net': sum(d.values()), 'domains_up': w, 'domains_down': l, 'p_one_sided': round(sign_p(w, l), 5)}


def holm(p_learning, p_solving, alpha=0.05):
    """two questions, one family: the smaller p needs alpha / 2, the other alpha (only if the first passed)"""
    lo = min(p_learning, p_solving) < alpha / 2
    return {'learning': p_learning < alpha / 2 or (lo and p_learning < alpha), 'solving': p_solving < alpha / 2 or (lo and p_solving < alpha)}
