"""EXPR-2: concept-level expressibility audit (LANG-2 step 0). CUSTODIAN ONLY. LABELLED DIAGNOSTIC: development and
spent material.

For each distinct concept in the acquirability audit (never held / ever held), on the single-concept task that
concept_screen.py builds (same builder, same seed), does a program EXIST:
  current language (LANG-2b candidates), each after at most one structural pre-step (identity, d_tail, d_init,
  d_every2, reverse, d_nsort, unique) and with an optional final reverse:
    MAP      h_map(body(x))                       FILTER   h_filter(pred(x))
    FM / MF  h_map after h_filter, h_filter after h_map (bodies and predicates as below)
    COND     h_map(d_ifn(pred(x), body1(x), body2(x)))
    MAPI / FILTERI    e_mapi / e_filteri: body / pred over (i, x)
    MAPW / FILTERW    e_mapw / e_filterw: body / pred over (left, x, right), edges padded with x
    SCAN     e_scan2 with one live state (s0) or e_scan2h: out_k = body(out_{k-1}, x_k), init 0 or x_0
  counterfactual additions (not in REI):
    A2       statistic broadcast: body / pred over (s, x), s in {len, sum, max, min, first, last} of the list
    A1       zipWith: body over (u, v) of two lists, each the input after at most one structural step
Bodies are enumerated bottom-up over the operator's inputs with REI's number operators only (add, subtract, d_mul,
d_mod, d_fdiv, abs) and constants (0-10 plus data-derived, as deduce's consts); predicates are d_gt / equal / d_even
over bodies and constants. Python mirrors of the documented operator semantics evaluate everything (division or
modulus by zero fails, as REI's raise); no kernel confirmation for higher-order bodies (labelled). Expressions are
deduplicated by their values on visible AND hidden points (inputs only), so no hidden-valid variant is lost.

Readings per concept: 'current: METHOD' (expressible now: a search / induction gap, LANG-2b); 'A2 only' / 'A1 only'
(a language gap, LANG-2a); 'none' (described by its constructs). Counts only.

    py -3.12 -I expr2.py A0_OUT --families FAMILY_JSON_DIR [--full CPSFULL_JSONL] [--workers 2] [--limit N]
    py -3.12 -I expr2.py --check
"""
import collections
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as D  # noqa: E402
import analyst as A  # noqa: E402
import concept_screen as CS  # noqa: E402

BOUND = 10 ** 12
CURRENT = ('MAP', 'FILTER', 'FM', 'MF', 'COND', 'MAPI', 'FILTERI', 'MAPW', 'FILTERW', 'SCAN')
COUNTER = ('A2', 'A1')
PRE = {'id': lambda x: list(x), 'tail': lambda x: x[1:], 'init': lambda x: x[:-1], 'every2': lambda x: x[::2],
       'reverse': lambda x: x[::-1], 'nsort': lambda x: sorted(x), 'unique': lambda x: list(dict.fromkeys(x))}
STATS = {'len': len, 'sum': sum, 'max': lambda l: max(l) if l else None, 'min': lambda l: min(l) if l else None,
         'first': lambda l: l[0] if l else None, 'last': lambda l: l[-1] if l else None}


def _b(v):
    return None if v is None or abs(v) > BOUND else v


BIN = {'add': lambda a, b: _b(a + b), 'sub': lambda a, b: _b(a - b), 'mul': lambda a, b: _b(a * b),
       'mod': lambda a, b: a % b if b else None, 'fdiv': lambda a, b: a // b if b else None}
COMM = {'add', 'mul'}


def consts_of(pairs_xy):
    """0-10, plus the most frequent data-derived constants (y - x, x - y, y; as deduce's consts), 20 at most."""
    base = list(range(0, 11))
    freq = collections.Counter()
    for x, y in pairs_xy:
        for v in (y - x, x - y, y):
            if -100 <= v <= 200 and v not in base:
                freq[v] += 1
        if x and y % x == 0 and 1 < abs(y // x) <= 20 and y // x not in base:
            freq[y // x] += 1
    extra = [v for v, _ in sorted(freq.items(), key=lambda t: (-t[1], abs(t[0])))][:9]
    return base + extra


def enum_exprs(varvals, consts, maxsize, cap, deadline):
    """Bottom-up, observationally deduplicated expressions: {values tuple: size}, by size lists [(values, size)]."""
    n = len(next(iter(varvals.values())))
    seen, by = {}, collections.defaultdict(list)

    def add(sz, vals):
        if vals is None or vals in seen:
            return
        seen[vals] = sz; by[sz].append(vals)
    for v in varvals.values():
        add(1, tuple(v))
    consts_vals = set()
    for c in consts:
        t = (c,) * n; consts_vals.add(t); add(1, t)
    for sz in range(2, maxsize + 1):
        for v in by.get(sz - 1, []):
            if v not in consts_vals:
                add(sz, tuple(abs(a) for a in v))
        for sa in sorted(range(1, sz - 1), key=lambda k: (min(k, sz - 1 - k), -k)):   # leaf operands first
            sb = sz - 1 - sa
            for ia, va in enumerate(by.get(sa, [])):
                if time.perf_counter() > deadline or len(seen) > cap:
                    return seen, by
                for ib, vb in enumerate(by.get(sb, [])):
                    if va in consts_vals and vb in consts_vals:
                        continue
                    for op, f in BIN.items():
                        if op in COMM and (sa > sb or (sa == sb and ia > ib)):
                            continue
                        out = []
                        for a, b in zip(va, vb):
                            r = f(a, b)
                            if r is None:
                                out = None; break
                            out.append(r)
                        if out is not None:
                            add(sz, tuple(out))
    return seen, by


def preds_of(by, consts, maxsize):
    """Bool tuples from d_even / d_gt / equal over expressions (size <= maxsize) and constants, simplest first (a list
    without duplicates)."""
    out, seen = [], set()

    def add(t):
        if t not in seen:
            seen.add(t); out.append(t)
    for sz in range(1, maxsize + 1):
        for v in by.get(sz, []):
            add(tuple(a % 2 == 0 for a in v))
            for c in consts:
                add(tuple(a > c for a in v)); add(tuple(c > a for a in v)); add(tuple(a == c for a in v))
        if sz == 2 or sz == maxsize:
            tiny = [v for v in by.get(1, []) + by.get(2, [])][:60]
            for va in tiny:
                for vb in tiny:
                    if va is not vb:
                        add(tuple(a > b for a, b in zip(va, vb))); add(tuple(a == b for a, b in zip(va, vb)))
    return out


class Points:
    """Element-level points over visible + hidden cases with the target, and the per-case structure."""
    def __init__(self, nv):
        self.nv = nv
        self.vars = collections.defaultdict(list)
        self.target = []
        self.case_of = []

    def add(self, case, target, **vs):
        for k, v in vs.items():
            self.vars[k].append(v)
        self.target.append(target); self.case_of.append(case)


def fits_map(pts, deadline, maxsize=7, cap=60000):
    if not pts.target:
        return None
    vis = [i for i, c in enumerate(pts.case_of) if c < pts.nv]
    consts = consts_of([(pts.vars['x'][i], pts.target[i]) for i in vis] if 'x' in pts.vars else [])
    seen, _ = enum_exprs(pts.vars, consts, maxsize, cap, deadline)
    t = tuple(pts.target)
    if t in seen:
        return 'hidden'
    tv = [pts.target[i] for i in vis]
    if any([v[i] for i in vis] == tv for v in list(seen)[:20000]):
        return 'visible'
    return None


def fits_pred(pts, deadline, maxsize=3):
    if not pts.target:
        return None
    vis = [i for i, c in enumerate(pts.case_of) if c < pts.nv]
    consts = consts_of([])
    seen, by = enum_exprs(pts.vars, consts, maxsize, 20000, deadline)
    ps = set(preds_of(by, consts, maxsize))
    t = tuple(pts.target)
    if t in ps:
        return 'hidden'
    tv = [pts.target[i] for i in vis]
    if any([p[i] for i in vis] == tv for p in ps):
        return 'visible'
    return None


def subseq(mid, out):
    i, keep = 0, []
    for v in mid:
        if i < len(out) and v == out[i]:
            keep.append(True); i += 1
        else:
            keep.append(False)
    return keep if i == len(out) else None


def win(x, i):
    return (x[i - 1] if i > 0 else x[i], x[i], x[i + 1] if i + 1 < len(x) else x[i])


PER_METHOD_S = 1.5


def methods_for(mids, outs, nv, total):
    """{method: 'hidden' | 'visible' | None} for one structural pre-step's mids and the outputs. Every method gets
    its own time limit (PER_METHOD_S), bounded by the total."""
    res = {}

    def dl():
        return min(total, time.perf_counter() + PER_METHOD_S)
    aligned = all(len(m) == len(o) for m, o in zip(mids, outs))
    labels = [subseq(m, o) for m, o in zip(mids, outs)]
    is_filter = all(l is not None for l in labels) and any(not all(l) for l in labels)

    def pts_map(var_fn):
        p = Points(nv)
        for c, (m, o) in enumerate(zip(mids, outs)):
            for i, y in enumerate(o):
                vs = var_fn(m, i)
                if vs is None:
                    return None
                p.add(c, y, **vs)
        return p

    def pts_pred(var_fn):
        p = Points(nv)
        for c, (m, l) in enumerate(zip(mids, labels)):
            for i, k in enumerate(l):
                vs = var_fn(m, i)
                if vs is None:
                    return None
                p.add(c, k, **vs)
        return p
    if aligned:
        res['MAP'] = fits_map(pts_map(lambda m, i: {'x': m[i]}), dl())
        res['MAPI'] = fits_map(pts_map(lambda m, i: {'i': i, 'x': m[i]}), dl(), maxsize=5)
        res['MAPW'] = fits_map(pts_map(lambda m, i: dict(zip(('l', 'x', 'r'), win(m, i)))), dl(), maxsize=5)
        for name, st in STATS.items():
            r = fits_map(pts_map(lambda m, i, st=st: None if st(m) is None else {'s': st(m), 'x': m[i]}), dl(), maxsize=5)
            if r == 'hidden' or (r and not res.get('A2')):
                res['A2'] = r
            if r == 'hidden':
                break
        for init in ('zero', 'head'):
            p = Points(nv)
            ok = True
            for c, (m, o) in enumerate(zip(mids, outs)):
                if not m:
                    continue
                if init == 'head':
                    if o[0] != m[0]:
                        ok = False; break
                    for k in range(1, len(m)):
                        p.add(c, o[k], a=o[k - 1], x=m[k])
                else:
                    for k in range(len(m)):
                        p.add(c, o[k], a=o[k - 1] if k else 0, x=m[k])
            if ok and p.target:
                r = fits_map(p, dl(), maxsize=5)
                if r == 'hidden' or (r and not res.get('SCAN')):
                    res['SCAN'] = r
                if r == 'hidden':
                    break
        # COND: partition by a small predicate, a body on each side
        pm = pts_map(lambda m, i: {'x': m[i]})
        cdl = dl()
        if pm is not None and time.perf_counter() < cdl:
            consts = consts_of([(pm.vars['x'][i], pm.target[i]) for i in range(len(pm.target)) if pm.case_of[i] < nv])
            seen, by = enum_exprs(pm.vars, consts, 4, 8000, cdl)
            ps = preds_of(by, consts_of([]), 2)[:600]
            small = [v for s in (1, 2, 3, 4) for v in by.get(s, [])][:3000]
            t = pm.target
            found = None
            for p in ps:
                if time.perf_counter() > cdl:
                    break
                T = [i for i, b in enumerate(p) if b]
                F = [i for i, b in enumerate(p) if not b]
                if not T or not F:
                    continue
                tT, tF = [t[i] for i in T], [t[i] for i in F]
                e1 = next((v for v in small if [v[i] for i in T] == tT), None)
                if e1 is None:
                    continue
                e2 = next((v for v in small if [v[i] for i in F] == tF), None)
                if e2 is not None:
                    found = 'hidden'; break
            res['COND'] = found
    if is_filter:
        res['FILTER'] = fits_pred(pts_pred(lambda m, i: {'x': m[i]}), dl())
        res['FILTERI'] = fits_pred(pts_pred(lambda m, i: {'i': i, 'x': m[i]}), dl())
        res['FILTERW'] = fits_pred(pts_pred(lambda m, i: dict(zip(('l', 'x', 'r'), win(m, i)))), dl())
        for name, st in STATS.items():
            r = fits_pred(pts_pred(lambda m, i, st=st: None if st(m) is None else {'s': st(m), 'x': m[i]}), dl())
            if r == 'hidden' or (r and res.get('A2') != 'hidden'):
                res['A2'] = r if res.get('A2') != 'hidden' else 'hidden'
            if r == 'hidden':
                break
    # FM: filter (predicate family from deduce + data thresholds) then map; MF: map then filter
    fdl = dl()
    if any(len(o) < len(m) for m, o in zip(mids, outs)) and time.perf_counter() < fdl:
        allv = sorted({v for m in mids for v in m})
        cand = [lambda v, c=c: v > c for c in allv] + [lambda v, c=c: v < c for c in allv] + \
               [lambda v, k=k, r=r: v % k == r for k in range(2, 8) for r in range(k)]
        for p in cand:
            if time.perf_counter() > fdl:
                break
            ks = [[v for v in m if p(v)] for m in mids]
            if all(len(k) == len(o) for k, o in zip(ks, outs)):
                pt = Points(nv)
                for c, (k, o) in enumerate(zip(ks, outs)):
                    for v, y in zip(k, o):
                        pt.add(c, y, x=v)
                r = fits_map(pt, fdl, maxsize=5, cap=15000)
                if r == 'hidden':
                    res['FM'] = 'hidden'; break
    mdl = dl()
    if time.perf_counter() < mdl and any(len(o) < len(m) for m, o in zip(mids, outs)):
        pm = Points(nv)
        for c, m in enumerate(mids):
            for v in m:
                pm.add(c, 0, x=v)
        seen, by = enum_exprs(pm.vars, consts_of([]), 4, 6000, mdl)
        idx = [(c, j) for c, m in enumerate(mids) for j in range(len(m))]
        for vals in list(seen)[:6000]:
            if time.perf_counter() > mdl:
                break
            mapped = [[] for _ in mids]
            for (c, j), v in zip(idx, vals):
                mapped[c].append(v)
            labs = [subseq(m, o) for m, o in zip(mapped, outs)]
            if any(l is None for l in labs) or all(all(l) for l in labs):
                continue
            pp = Points(nv)
            for c, (m, l) in enumerate(zip(mapped, labs)):
                for v, k in zip(m, l):
                    pp.add(c, k, x=v)
            if fits_pred(pp, mdl, maxsize=2) == 'hidden':
                res['MF'] = 'hidden'; break
    return res


def a1_zip(xs, outs, nv, deadline):
    arms = {k: [f(list(x)) for x in xs] for k, f in PRE.items()}
    best = None
    for ka, a in arms.items():
        for kb, b in arms.items():
            if time.perf_counter() > deadline:
                return best
            if ka == kb == 'id':
                continue
            if not all(min(len(u), len(v)) == len(o) for u, v, o in zip(a, b, outs)):
                continue
            p = Points(nv)
            for c, (u, v, o) in enumerate(zip(a, b, outs)):
                for k, y in enumerate(o):
                    p.add(c, y, u=u[k], v=v[k])
            r = fits_map(p, deadline, maxsize=5, cap=20000)
            if r == 'hidden':
                return 'hidden'
            best = best or r
    return best


def audit(task, budget_s=90.0):
    cases = task['cases'] + task['hidden']
    nv = len(task['cases'])
    xs = [c['input'] for c in cases]
    outs0 = [c['output'] for c in cases]
    deadline = time.perf_counter() + budget_s
    res = {}
    for post in ('id', 'reverse'):
        outs = outs0 if post == 'id' else [o[::-1] for o in outs0]
        for name, f in PRE.items():
            if time.perf_counter() > deadline:
                break
            mids = [f(list(x)) for x in xs]
            r = methods_for(mids, outs, nv, deadline)
            for k, v in r.items():
                if v == 'hidden' or (v and not res.get(k)):
                    res[k] = v
        if any(res.get(m) == 'hidden' for m in CURRENT):
            break
    res['A1'] = a1_zip(xs, outs0, nv, min(deadline + 5, time.perf_counter() + budget_s / 3))
    h = [m for m in CURRENT if res.get(m) == 'hidden']
    reading = ('current: ' + h[0]) if h else ('A2 only' if res.get('A2') == 'hidden' else
                                               'A1 only' if res.get('A1') == 'hidden' else 'none')
    return {'methods': {m: res.get(m) for m in CURRENT + COUNTER}, 'reading': reading}


def one(args):
    fam_dir, family, label, digest, group, seed = args
    try:
        srcs, _ = A.load_family(fam_dir, family)
        env = {}
        for s in srcs.values():
            exec(s, env)  # noqa: S102  (custodian-side author code)
        task = CS.make_task(env[label], seed)
        if task is None:
            return {'id': digest, 'group': group, 'note': 'could not build a task'}
        return {'id': digest, 'group': group, **audit(task)}
    except BaseException:  # noqa: BLE001
        return {'id': digest, 'group': group, 'error': A.safe_error()}


def summarize(rs, reached):
    ok = [r for r in rs if 'reading' in r]
    out = {'diagnostic': 'EXPR-2 concept-level expressibility audit (LABELLED DIAGNOSTIC; analyst-side; Python mirrors '
                         'of operator semantics)', 'concepts': len(ok), 'errors': sum('error' in r for r in rs),
           'not built': sum('note' in r for r in rs)}
    for grp in ('never held', 'ever held'):
        g = [r for r in ok if r['group'] == grp]
        coarse = lambda r: 'current' if r['reading'].startswith('current') else r['reading']  # noqa: E731
        out[grp] = {'concepts': len(g), 'readings': dict(collections.Counter(r['reading'] for r in g)),
                    'coarse': dict(collections.Counter(coarse(r) for r in g)),
                    'hidden-valid by method (non-exclusive)': {m: sum(r['methods'].get(m) == 'hidden' for r in g)
                                                               for m in CURRENT + COUNTER}}
        if reached:
            u = [r for r in g if not reached.get(r['id'])]
            out[grp]['reached by nothing in CPS / CPS-FULL'] = {'concepts': len(u),
                                                                'coarse': dict(collections.Counter(coarse(r) for r in u))}
    return out


def reached_map(a0_out, full_jsonl):
    res = {}
    p = Path(a0_out) / 'concept_screen.jsonl'
    if p.exists():
        for l in open(p, encoding='utf-8'):
            r = json.loads(l)
            if 'methods' in r:
                res[r['id']] = any(v == 'hidden' for v in r['methods'].values())
    if full_jsonl and Path(full_jsonl).exists():
        for l in open(full_jsonl, encoding='utf-8'):
            r = json.loads(l)
            if 'scales' in r:
                res[r['id']] = res.get(r['id'], False) or any(v['hidden_ok'] for v in r['scales'].values())
    return res


def main():
    out = Path(sys.argv[1]).resolve()
    fam_dir = D.opt('--families')
    if not fam_dir:
        raise SystemExit('--families FAMILY_JSON_DIR is required (custodian path)')
    groups = {}
    for l in open(out / 'acquirability.jsonl', encoding='utf-8'):
        r = json.loads(l)
        for e in r.get('concept_audit') or []:
            g = groups.setdefault(e['id'], {'family': r['meta']['family'], 'held': False})
            g['held'] |= e['class'] == 'held'
    jobs = []
    for fam in sorted({g['family'] for g in groups.values()}):
        srcs, _ = A.load_family(fam_dir, fam)
        for label, src in sorted(srcs.items()):
            d = A.op_id(fam, label, src)
            if d in groups:
                jobs.append((fam_dir, fam, label, d, 'ever held' if groups[d]['held'] else 'never held', int(d[:8], 16)))
    if D.opt('--limit'):
        jobs = jobs[:int(D.opt('--limit'))]
    path = out / 'expr2.jsonl'
    res = []
    with mp.get_context('spawn').Pool(int(D.opt('--workers', 2))) as pool, path.open('w', encoding='utf-8') as f:
        for r in pool.imap_unordered(one, jobs):
            f.write(json.dumps(r) + '\n'); f.flush(); res.append(r)
    summary = summarize(res, reached_map(out, D.opt('--full')))
    summary.update({'matched concepts': len(jobs), 'concept digests in acquirability': len(groups)})
    (out / 'expr2_summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def check():
    fakes = {
        'map, two constants': (lambda xs: [(3 * v + 1) % 7 for v in xs], ('current',)),
        'index body': (lambda xs: [v * i + 1 for i, v in enumerate(xs)], ('current',)),
        'window body': (lambda xs: [xs[i] + (xs[i + 1] if i + 1 < len(xs) else xs[i]) for i in range(len(xs))], ('current',)),
        'running scan': (lambda xs: [sum(xs[:k + 1]) + k + 1 for k in range(len(xs))], ('current',)),
        'conditional body': (lambda xs: [v * 2 if v % 2 == 0 else v + 11 for v in xs], ('current',)),
        'filter by statistic': (lambda xs: [v for v in xs if v > len(xs) + 5], ('A2 only',)),
        'map by statistic': (lambda xs: [v - max(xs) for v in xs], ('A2 only',)),
        'zipWith with reverse': (lambda xs: [a * b for a, b in zip(xs, xs[::-1])], ('A1 only',)),
        'out of reach': (lambda xs: [hash(str(xs[:i + 1])) % 97 for i in range(len(xs))], ('none',)),
    }
    got = {}
    for k, (fn, want) in fakes.items():
        task = CS.make_task(fn, 11)
        r = audit(task, budget_s=60.0)
        got[k] = r['reading']
        assert any(r['reading'].startswith(w) for w in want), (k, r)
    print('expr2 check PASSED', json.dumps(got))


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check()
    else:
        main()
