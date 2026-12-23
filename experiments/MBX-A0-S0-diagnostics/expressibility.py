"""EXPR-1: analyst-side expressibility probe for the A0 tasks that no intervention solved (CTX-2 Track N / ACQUIRE-1).
CUSTODIAN ONLY. LABELLED DIAGNOSTIC: development and spent material.

analyst.py left tasks 'unresolved' when neither 16x search nor the task's own reference concepts (also with 16x) found
a hidden-valid program. A failed finite search does not establish a language limit. This probe asks constructively
whether a program EXISTS, independently of REI's search:

  A  construct audit: the reference program's syntactic constructs (Python AST), names only.
  B  bounded existence in REI's CURRENT language. Vocabulary: the task's reference concepts as list->list operators
     (exactly as analyst.py injects them), REI's unary list operators, and the binary list combinators concat / zip /
     intersect. Terms: chains of length <= 3 over the unary vocabulary; two-branch terms v(B(a, b)) with a, b chains
     of length <= 2 (the input itself included), B a binary combinator, v the identity or one unary operator. Every
     term is evaluated on the visible cases; visible fits are then judged on the hidden cases, and a hidden-valid term
     is confirmed by the kernel's own execute (exnihilo.cosmos) with the concepts registered as operators.
  C  bounded existence with COUNTERFACTUAL language extensions (probe-only functions; nothing is added to REI):
     ZW    zipWith over two derived lists, element op in {add, subtract, multiply, max, min, absolute difference,
           equal-as-0/1, floor division, modulo}: v(ZW_op(a, b))
     MS    map with a whole-list statistic, element op as above, statistic in {sum, max, min, length, first, last}:
           v(MS_op_stat(a))    (LANG-1: "element bodies cannot use whole-list statistics")
     The same term space as B, with the extension in place of B.

Per task: constructs; B found (visible / hidden-valid, smallest term size); C found per extension family; the number
of terms evaluated. Readings, per task, in order:
  expressible now (B hidden-valid)       a program exists in REI's language with the task's concepts: the failure was
                                         search (structure never proposed), not expressibility
  expressible with extension X (C)       demonstrated gap: REI's language lacks X (constructive evidence)
  not found in the bounded spaces        constructs from A describe what is missing; no claim of a limit
Outputs: counts, construct names and labels only (no code, values, cases or concept labels).

    py -3.12 -I expressibility.py A0_OUT --families FAMILY_JSON_DIR [--analyst ANALYST_JSONL] [--all-unresolved]
                                  [--workers 2] [--limit N]
    py -3.12 -I expressibility.py --check        (fake families and synthetic cases only)
"""
import ast
import collections
import gzip
import itertools
import json
import multiprocessing as mp
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as D  # noqa: E402
import analyst as A  # noqa: E402

UNARY = ('reverse', 'sort', 'unique', 'delta', 'd_tail', 'd_init', 'd_every2', 'd_scan', 'd_nsort')
BINARY = ('concat', 'zip', 'intersect')
EOPS = {'add': lambda a, b: a + b, 'sub': lambda a, b: a - b, 'mul': lambda a, b: a * b, 'max': max, 'min': min,
        'absdiff': lambda a, b: abs(a - b), 'eq': lambda a, b: int(a == b),
        'fdiv': lambda a, b: a // b if b else None, 'mod': lambda a, b: a % b if b else None}
STATS = {'sum': sum, 'max': lambda l: max(l) if l else None, 'min': lambda l: min(l) if l else None, 'len': len,
         'first': lambda l: l[0] if l else None, 'last': lambda l: l[-1] if l else None}
CHAIN_MAX, ARM_MAX = 3, 2


# ---- A: construct audit -------------------------------------------------------------------------------------------
def constructs(code, concepts):
    """Names of the reference's syntactic constructs (no code is returned)."""
    tree = ast.parse(code)
    out = set()
    cset = set(concepts)

    def is_concept_call(n):
        return isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in cset

    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            f = n.func.id
            if f in cset and len(n.args) > 1:
                out.add('concept with several arguments')
            if f == 'zip':
                out.add('zip of %d lists' % len(n.args))
            if f in ('enumerate', 'range'):
                out.add('index iteration (%s)' % f)
            if f in ('sum', 'max', 'min', 'len', 'sorted', 'abs', 'any', 'all', 'reversed', 'list', 'set'):
                out.add('builtin %s' % f)
        if isinstance(n, (ast.ListComp, ast.GeneratorExp)):
            out.add('comprehension')
            elt_calls = [m for m in ast.walk(n.elt) if isinstance(m, ast.Call) and isinstance(m.func, ast.Name)]
            if any(m.func.id in ('sum', 'max', 'min', 'len') for m in elt_calls):
                out.add('whole-list statistic inside an element body')
            if any(is_concept_call(m) for m in elt_calls):
                out.add('concept applied inside an element body')
            if isinstance(n.elt, ast.BinOp) or any(isinstance(m, ast.BinOp) for m in ast.walk(n.elt)):
                out.add('arithmetic element body')
            if any(isinstance(m, ast.IfExp) for m in ast.walk(n.elt)):
                out.add('conditional element body')
            if any(g.ifs for g in n.generators):
                out.add('filter clause')
            if len(n.generators) > 1:
                out.add('nested iteration')
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and (is_concept_call(n.left) or is_concept_call(n.right)
                                                                       or isinstance(n.left, (ast.List, ast.ListComp))
                                                                       or isinstance(n.right, (ast.List, ast.ListComp))):
            out.add('list concatenation')
        if isinstance(n, ast.Subscript):
            out.add('slice' if isinstance(n.slice, ast.Slice) else 'element indexing')
        if isinstance(n, ast.Lambda):
            out.add('lambda')
        if isinstance(n, (ast.If, ast.IfExp)) and not isinstance(n, ast.IfExp):
            out.add('statement-level conditional')
        if isinstance(n, (ast.For, ast.While)):
            out.add('loop statement')
        if isinstance(n, ast.Constant) and type(n.value) is int and n.value not in (0, 1):
            out.add('integer literal other than 0/1')
    return sorted(out)


# ---- B / C: bounded existence ---------------------------------------------------------------------------------------
def _safe(f, *a):
    try:
        y = f(*a)
    except Exception:  # noqa: BLE001
        return None
    return y if isinstance(y, list) and all(type(v) is int for v in y) else (y if isinstance(y, list) else None)


def _ints(y):
    return isinstance(y, list) and all(type(v) is int for v in y)


def unary_table(env, concepts):
    """name -> function list -> list (or None on failure): the task's concepts and REI's unary list operators."""
    from exnihilo import cosmos
    tab = {f'k:{c}': (lambda c: lambda x: _safe(env[c], list(x)))(c) for c in concepts}
    for n in UNARY:
        if n in cosmos.OPS and cosmos.OPS[n][0] == ('list',) and cosmos.OPS[n][1] == 'list':
            tab[n] = (lambda f: lambda x: _safe(f, list(x)))(cosmos.OPS[n][2])
    return tab


def chains(tab, inputs, max_len):
    """Behaviorally distinct chains (by their outputs on the given inputs), shortest first: [(names, outputs)]."""
    seen = {}
    frontier = [((), tuple(json.dumps(x) for x in inputs), [list(x) for x in inputs])]
    seen[frontier[0][1]] = ()
    out = [((), [list(x) for x in inputs])]
    for _ in range(max_len):
        nxt = []
        for names, _, vals in frontier:
            for n, f in tab.items():
                ys = [f(v) if v is not None else None for v in vals]
                if any(y is None for y in ys):
                    continue
                key = tuple(json.dumps(y) for y in ys)
                if key in seen:
                    continue
                seen[key] = names + (n,)
                nxt.append((names + (n,), key, ys))
                out.append((names + (n,), ys))
        frontier = nxt
    return out


def binaries():
    from exnihilo import cosmos
    return {n: (lambda f: lambda a, b: _safe(f, a, b))(cosmos.OPS[n][2]) for n in BINARY if n in cosmos.OPS}


def extensions():
    zw = {f'ZW_{k}': (lambda op: lambda a, b: _zw(op, a, b))(op) for k, op in EOPS.items()}
    ms = {f'MS_{k}_{s}': (lambda op, st: lambda a, _b=None: _ms(op, st, a))(op, st)
          for k, op in EOPS.items() for s, st in STATS.items()}
    return zw, ms


def _zw(op, a, b):
    if not (_ints(a) and _ints(b)):
        return None
    try:
        y = [op(x, z) for x, z in zip(a, b)]
    except Exception:  # noqa: BLE001
        return None
    return None if any(v is None for v in y) else y


def _ms(op, st, a):
    if not _ints(a):
        return None
    try:
        s = st(a)
        if s is None:
            return None
        y = [op(x, s) for x in a]
    except Exception:  # noqa: BLE001
        return None
    return None if any(v is None for v in y) else y


def search(tab, combos, cases, hidden, unary_post, arity2=True, arms=None):
    """Smallest term v(K(a[, b])) over the combinators `combos` that fits every visible case, and the smallest that is
    also hidden-valid. Chains are deduplicated by their outputs on the visible AND hidden inputs (inputs only), so no
    hidden-valid variant is lost. Returns (n_terms, visible_fit_term or None, hidden_valid_term or None)."""
    nv = len(cases)
    xs = [c['input'] for c in cases] + [c['input'] for c in hidden]
    want = [json.dumps(c['output']) for c in cases] + [json.dumps(c['output']) for c in hidden]
    arms = arms if arms is not None else chains(tab, xs, ARM_MAX)
    posts = [None] + list(unary_post)
    n = 0
    best_vis, best_hid = None, None
    pairs = ((a, b) for a in arms for b in arms) if arity2 else ((a, ((), [None] * len(xs))) for a in arms)
    for (na, va), (nb, vb) in sorted(pairs, key=lambda t: len(t[0][0]) + len(t[1][0])):
        size_ab = 1 + len(na) + len(nb)
        if best_hid is not None and size_ab > best_hid['size']:
            break
        for k, f in combos.items():
            y0 = f(va[0], vb[0]) if arity2 else f(va[0])
            n += 1
            if y0 is None:
                continue
            for p in posts:
                n += 1
                z0 = y0 if p is None else tab[p](y0)
                if z0 is None or json.dumps(z0) != want[0]:
                    continue
                ys = [f(a, b) if arity2 else f(a) for a, b in zip(va, vb)]
                zs = [None if y is None else (y if p is None else tab[p](y)) for y in ys]
                enc = [None if z is None else json.dumps(z) for z in zs]
                if enc[:nv] != want[:nv]:
                    continue
                term = {'combinator': k, 'a': list(na), 'b': list(nb) if arity2 else None, 'post': p,
                        'size': size_ab + (p is not None)}
                if best_vis is None or term['size'] < best_vis['size']:
                    best_vis = term
                if enc[nv:] == want[nv:] and (best_hid is None or term['size'] < best_hid['size']):
                    best_hid = term
    return n, best_vis, best_hid


def _apply_chain(tab, names, x):
    v = list(x)
    for nm in names:
        v = tab[nm](v)
        if v is None:
            return None
    return v


def plain_chain(tab, cases, hidden, arms=None):
    """Single chains of length <= CHAIN_MAX (no combinator): (visible fit, hidden-valid chain or None)."""
    nv = len(cases)
    xs = [c['input'] for c in cases] + [c['input'] for c in hidden]
    want = [json.dumps(c['output']) for c in cases] + [json.dumps(c['output']) for c in hidden]
    vis = False
    for names, ys in (arms if arms is not None else chains(tab, xs, CHAIN_MAX)):
        enc = [json.dumps(y) for y in ys]
        if enc[:nv] == want[:nv]:
            vis = True
            if enc[nv:] == want[nv:]:
                return True, {'chain': list(names), 'size': len(names)}
    return vis, None


def kernel_confirm(env, term, cases, hidden, family):
    """Re-evaluate a current-language hit with the kernel's execute, concepts registered as operators."""
    from exnihilo import cosmos
    added = {}
    try:
        def name_of(nm):
            if nm.startswith('k:'):
                c = nm[2:]
                op = 'd_m' + A.op_id(family, c, 'expr')[:10]
                if op not in cosmos.OPS:
                    cosmos.OPS[op] = (('list',), 'list', A.concept_op(env, c)); added[op] = True
                return op
            return nm

        def chain_term(names):
            t = ['input']
            for nm in names:
                t = [name_of(nm), t]
            return t
        if 'chain' in term:
            p = chain_term(term['chain'])
        else:
            p = [term['combinator'], chain_term(term['a']), chain_term(term['b'])]
            if term['post'] is not None:
                p = [name_of(term['post']), p]
        return all(cosmos.dump(cosmos.execute(p, c['input'], {})) == cosmos.dump(c['output']) for c in list(cases) + list(hidden))
    except Exception:  # noqa: BLE001
        return False
    finally:
        for op in added:
            cosmos.OPS.pop(op, None)


def probe(env, code, concepts, cases, hidden, family):
    """All three parts for one task (inside REI's language contexts)."""
    tab = unary_table(env, concepts)
    post = [n for n in tab]
    res = {'constructs': constructs(code, concepts)}
    xs = [c['input'] for c in cases] + [c['input'] for c in hidden]
    arms = chains(tab, xs, ARM_MAX)
    ch_vis, ch = plain_chain(tab, cases, hidden)
    nb, vis, hid = search(tab, binaries(), cases, hidden, post, arms=arms)
    if ch is not None and (hid is None or ch['size'] <= hid['size']):
        hid = ch
    res['B'] = {'terms': nb, 'visible_fit': vis is not None or ch_vis, 'hidden_valid': hid is not None,
                'size': hid['size'] if hid else None, 'combinator': (hid or {}).get('combinator', 'chain' if hid else None),
                'kernel_confirmed': kernel_confirm(env, hid, cases, hidden, family) if hid else None}
    zw, ms = extensions()
    res['C'] = {}
    for fam, combos, ar2 in (('ZW', zw, True), ('MS', ms, False)):
        n, vis, hid = search(tab, combos, cases, hidden, post, arity2=ar2, arms=arms)
        res['C'][fam] = {'terms': n, 'visible_fit': vis is not None, 'hidden_valid': hid is not None,
                         'size': hid['size'] if hid else None, 'op': hid['combinator'] if hid else None}
    if res['B']['hidden_valid']:
        res['reading'] = 'expressible now (search failure)'
    elif res['C']['ZW']['hidden_valid']:
        res['reading'] = 'expressible with zipWith (gap)'
    elif res['C']['MS']['hidden_valid']:
        res['reading'] = 'expressible with map-with-statistic (gap)'
    else:
        res['reading'] = 'not found in the bounded spaces'
    return res


# ---- driver ---------------------------------------------------------------------------------------------------------
def one(args):
    rec, cap_file, fam_dir = args
    try:
        m = rec['meta']
        srcs, by = A.load_family(fam_dir, m['family'])
        env = {}
        for s in srcs.values():
            exec(s, env)  # noqa: S102  (custodian-side author code, as analyst.py)
        ftask, _ = A.find_task(by, m['task_id'], m.get('session'))
        code = ftask.get('code') if ftask else None
        if code is None:
            return {'key': rec['key'], 'note': 'no reference code'}
        uses = [c for c in (ftask.get('uses') or []) if c in srcs]
        used = sorted(set(uses)) if uses else A.used_concepts(code, sorted(srcs))
        with gzip.open(cap_file, 'rb') as fh:
            task = pickle.loads(pickle.load(fh)['task'])
        from rei.solver import ab_ctx, language
        with language(), ab_ctx():
            res = probe(env, code, used, task['cases'], task.get('hidden') or [], m['family'])
        return {'key': rec['key'], 'meta': m, 'primary': rec.get('primary'), 'shape': rec.get('shape'),
                'diagnostic': 'LABELLED DIAGNOSTIC (analyst-side EXPR-1)', **res}
    except BaseException:  # noqa: BLE001
        return {'key': rec.get('key'), 'error': A.safe_error()}


def summarize(rs):
    ok = [r for r in rs if 'reading' in r]
    by_shape = collections.defaultdict(collections.Counter)
    cons = collections.defaultdict(collections.Counter)
    for r in ok:
        by_shape[r.get('shape')][r['reading']] += 1
        for c in r['constructs']:
            cons[r['reading']][c] += 1
    return {'diagnostic': 'EXPR-1 expressibility probe (LABELLED DIAGNOSTIC; analyst-side)',
            'tasks': len(ok), 'errors': sum('error' in r for r in rs), 'no_reference': sum('note' in r for r in rs),
            'readings': dict(collections.Counter(r['reading'] for r in ok)),
            'readings by reference shape': {k: dict(v) for k, v in sorted(by_shape.items(), key=lambda t: str(t[0]))},
            'current-language hits confirmed by the kernel': sum(bool(r['B']['kernel_confirmed']) for r in ok if r['B']['hidden_valid']),
            'current-language hits': sum(r['B']['hidden_valid'] for r in ok),
            'visible fit without hidden validity (B)': sum(r['B']['visible_fit'] and not r['B']['hidden_valid'] for r in ok),
            'zipWith ops that worked': dict(collections.Counter(r['C']['ZW']['op'] for r in ok if r['C']['ZW']['hidden_valid'])),
            'map-with-statistic ops that worked': dict(collections.Counter(r['C']['MS']['op'] for r in ok if r['C']['MS']['hidden_valid'])),
            'constructs by reading': {k: dict(v.most_common()) for k, v in sorted(cons.items())}}


def main():
    out = Path(sys.argv[1]).resolve()
    fam_dir = D.opt('--families')
    if not fam_dir:
        raise SystemExit('--families FAMILY_JSON_DIR is required (custodian path)')
    an = Path(D.opt('--analyst', str(out / 'analyst.jsonl')))
    recs = [json.loads(l) for l in open(an, encoding='utf-8')]
    recs = [r for r in recs if 'error' not in r and (r.get('flags') or {}).get('unresolved')]
    if '--all-unresolved' not in sys.argv:
        recs = [r for r in recs if r.get('shape') != 'chain']
    if D.opt('--limit'):
        recs = recs[:int(D.opt('--limit'))]
    sample = {t['key']: t for t in json.loads((out / 'sample.json').read_text())['a0']['tasks']}
    jobs = [(r, D.resolve_cap(out, sample[r['key']]['file']), fam_dir) for r in recs]
    backend = json.loads((out / 'trunk_config.json').read_text())['cfg']['backend']
    path = out / 'expressibility.jsonl'
    res = []
    with mp.get_context('spawn').Pool(int(D.opt('--workers', 2)), initializer=D._init, initargs=(backend,)) as pool, \
            path.open('w', encoding='utf-8') as f:
        for r in pool.imap_unordered(one, jobs):
            f.write(json.dumps(r) + '\n'); f.flush(); res.append(r)
    summary = summarize(res)
    (out / 'expressibility_summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def check():
    """Fake family, synthetic cases: each reading is produced by the reference built to produce it."""
    D._init('native2')
    from rei.solver import ab_ctx, language
    fam = {'c1': 'def c1(xs):\n    return [v * 2 for v in xs]',
           'c2': 'def c2(xs):\n    return [v + 3 for v in xs][::-1]',
           'c3': 'def c3(xs):\n    return [v % 5 for v in xs]'}
    env = {}
    for s in fam.values():
        exec(s, env)  # noqa: S102  (fake test family)
    refs = {'concat': ('def f(xs):\n    return c1(xs) + c2(xs)', 'expressible now (search failure)'),
            'chain': ('def f(xs):\n    return c3(c1(xs))', 'expressible now (search failure)'),
            'zip': ('def f(xs):\n    return [a + b for a, b in zip(c1(xs), c2(xs))]', 'expressible with zipWith (gap)'),
            'stat': ('def f(xs):\n    return [v - max(c3(xs)) for v in c3(xs)]', 'expressible with map-with-statistic (gap)'),
            'none': ('def f(xs):\n    return [v * i for i, v in enumerate(c1(xs))][::2] + [len(xs) ** 2]',
                     'not found in the bounded spaces')}
    ins = [[3, 1, 4, 1, 5], [9, 2, 6], [5, 3, 5, 8, 9, 7], [2, 7, 1, 8]]
    hid = [[6, 2, 8, 3], [1, 1, 2, 3, 5, 8], [0, 4, 4, 9, 2, 6, 1]]
    got = {}
    with language(), ab_ctx():
        for k, (code, expect) in refs.items():
            loc = dict(env); exec(code, loc)  # noqa: S102
            cases = [{'input': x, 'output': loc['f'](list(x))} for x in ins]
            hidden = [{'input': x, 'output': loc['f'](list(x))} for x in hid]
            used = A.used_concepts(code, sorted(fam))
            r = probe(env, code, used, cases, hidden, 'FAKE')
            got[k] = r
            assert r['reading'] == expect, (k, r)
            if r['B']['hidden_valid']:
                assert r['B']['kernel_confirmed'], (k, r)
    assert 'zip of 2 lists' in got['zip']['constructs'] and 'list concatenation' in got['concat']['constructs']
    assert 'whole-list statistic inside an element body' in got['stat']['constructs']
    print('expressibility check PASSED', json.dumps({k: {'reading': v['reading'], 'B_terms': v['B']['terms'],
                                                         'constructs': v['constructs']} for k, v in got.items()}))


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check()
    else:
        main()
