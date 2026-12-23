"""CPS: concept-presentation screen (ACQUIRE-1, M1-E). CUSTODIAN ONLY. LABELLED DIAGNOSTIC: development and spent
material.

Question: the concepts REI never held were all met earlier in a task that used them ALONE, and REI failed it
(acquirability.py). Could presentation-time deduction find them,
  (a) as it is (rei.deduce at two wall budgets), or
  (b) with M1-E's in-language extensions (probe-only search here, using deduce's own body / predicate learners), or
  (c) only with whole-list statistics inside element bodies (outside REI's language; LANG-1) as a control?

For every distinct concept used by the audited tasks (acquirability.jsonl's concept digests, grouped 'never held' vs
'ever held'), a single-concept task is built: seeded visible inputs (8) and separate hidden inputs (12), outputs from
the author's concept. Each method may first apply at most one of deduce's structural steps (as deduce does), then:
  DEDUCE_2s / DEDUCE_8s   rei.deduce.deduce(task, [], seconds) (wall-clock deadline: a screen, not a budgeted run)
  E1 map-then-filter      h_filter(p, h_map(b, x)): b from deduce's body grammar, p from its predicate learners
  E2 filter-then-map, data thresholds   h_map(b, h_filter(p, x)) with p from thresholds learned on kept/dropped
  E3 conditional body     h_map(d_ifn(p(x), b1(x), b2(x))): p from deduce's predicate family, b1/b2 by find_body
  E4 two-layer body       h_map(b2(b1(x))) over deduce's one-constant bodies
  E5 index-dependent      y_i = f(x_i, i) for a small family (x+i, x-i, i-x, x*i, x+c*i, c*x+i, (x+i) mod c, i), and
                          keep-by-index (i mod k == r, i < c, i >= c)   [REI: e_mapi / e_filteri where semantics allow;
                          evaluated here in Python, labelled probe-only]
  S  statistics control   y_i = f(x_i, s) with s in {len, sum, max, min, first, last} of the list, f in {+, -, rev -,
                          *, mod, div}, and keep x > s / x < s / x >= s / x <= s     [outside REI's language]
Every found program is judged on the hidden inputs. Output: counts per group and method (no code, values or labels).

    py -3.12 -I concept_screen.py A0_OUT --families FAMILY_JSON_DIR [--workers 2] [--limit N]
    py -3.12 -I concept_screen.py --check        (fake concepts only)
"""
import collections
import json
import multiprocessing as mp
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as D  # noqa: E402
import analyst as A  # noqa: E402

METHODS = ('DEDUCE_2s', 'DEDUCE_8s', 'E1', 'E2', 'E3', 'E4', 'E5', 'S')
IN_LANGUAGE = ('E1', 'E2', 'E3', 'E4')


def make_task(fn, seed):
    rng = random.Random(seed)

    def draw(n, lo, hi, lmin, lmax):
        out = []
        tries = 0
        while len(out) < n and tries < 20 * n:
            tries += 1
            x = [rng.randint(lo, hi) for _ in range(rng.randint(lmin, lmax))]
            try:
                y = fn(list(x))
            except Exception:  # noqa: BLE001
                continue
            if isinstance(y, list) and all(type(v) is int for v in y):
                out.append({'input': x, 'output': y})
        return out
    vis = draw(8, 0, 30, 4, 9)
    hid = draw(12, 0, 50, 3, 10)
    return ({'id': 'CPS', 'cases': vis, 'hidden': hid} if len(vis) >= 5 and len(hid) >= 8 else None)


def ev(term, x):
    from exnihilo.cosmos import execute
    from rei.deduce import ERR
    try:
        return execute(term, x, {})
    except ERR:
        return None


def fits_all(prog_fn, cases):
    for c in cases:
        try:
            y = prog_fn(list(c['input']))
        except Exception:  # noqa: BLE001
            return False
        if y != c['output']:
            return False
    return True


def structural_mids(cases):
    """Identity plus each single structural step of deduce: [(name, fn on a list)]."""
    from rei import deduce as DD
    out = [('id', lambda x: x)]
    for op in DD.STRUCT([]):
        out.append((json.dumps(op), (lambda op: lambda x: ev(op, x))(op)))
    return out


def _body_fn(b):
    return lambda v: ev(b, v)


def e1_map_filter(mid, cases, deadline):
    from rei import deduce as DD
    pool = DD.consts([(0, 0)])
    for b in DD.bodies(pool):
        if time.perf_counter() > deadline:
            return None
        bf = _body_fn(b)
        mapped = []
        ok = True
        for c in cases:
            m = mid(c['input'])
            if m is None:
                return None
            ys = [bf(v) for v in m]
            if any(type(y) is not int for y in ys):
                ok = False; break
            mapped.append(ys)
        if not ok:
            continue
        labels = [DD.subseq_labels(m, c['output']) for m, c in zip(mapped, cases)]
        if any(l is None for l in labels) or all(all(l) for l in labels):
            continue
        kept = [v for m, l in zip(mapped, labels) for v, k in zip(m, l) if k]
        dropped = [v for m, l in zip(mapped, labels) for v, k in zip(m, l) if not k]
        for p in DD.preds(kept, dropped):
            if all((ev(p, v) is True) == k for m, l in zip(mapped, labels) for v, k in zip(m, l)):
                return lambda x, b=b, p=p: _mf(mid, b, p, x)
    return None


def _mf(mid, b, p, x):
    m = mid(x)
    if m is None:
        return None
    ys = [ev(b, v) for v in m]
    return [y for y in ys if ev(p, y) is True]


def e2_filter_map_thresholds(mid, cases, deadline):
    from rei import deduce as DD
    mids = [mid(c['input']) for c in cases]
    if any(m is None for m in mids):
        return None
    allv = sorted({v for m in mids for v in m})
    for c0 in allv:
        for p in (['d_gt', DD.X, DD.K(c0)], ['d_gt', DD.K(c0), DD.X]):
            if time.perf_counter() > deadline:
                return None
            ks = [[v for v in m if ev(p, v) is True] for m in mids]
            if all(len(k) == len(c['output']) for k, c in zip(ks, cases)) and any(len(k) < len(m) for k, m in zip(ks, mids)):
                b = DD.find_body([(v, y) for k, c in zip(ks, cases) for v, y in zip(k, c['output'])], deadline)
                if b is not None:
                    return lambda x, b=b, p=p: _fm(mid, b, p, x)
    return None


def _fm(mid, b, p, x):
    m = mid(x)
    if m is None:
        return None
    return [ev(b, v) for v in m if ev(p, v) is True]


def _aligned_pairs(mid, cases):
    pairs = []
    for c in cases:
        m = mid(c['input'])
        if m is None or len(m) != len(c['output']):
            return None
        pairs += list(zip(m, c['output']))
    return pairs


def e3_conditional(mid, cases, deadline):
    from rei import deduce as DD
    pairs = _aligned_pairs(mid, cases)
    if not pairs:
        return None
    xs = sorted({x for x, _ in pairs})
    ps = DD.preds() + [['d_gt', DD.X, DD.K(c)] for c in xs if 0 <= c <= 200]
    for p in ps:
        if time.perf_counter() > deadline:
            return None
        t = [(x, y) for x, y in pairs if ev(p, x) is True]
        f = [(x, y) for x, y in pairs if ev(p, x) is not True]
        if not t or not f:
            continue
        b1 = DD.find_body(t, deadline)
        if b1 is None:
            continue
        b2 = DD.find_body(f, deadline)
        if b2 is None:
            continue
        return lambda x, p=p, b1=b1, b2=b2: _cond(mid, p, b1, b2, x)
    return None


def _cond(mid, p, b1, b2, x):
    m = mid(x)
    if m is None:
        return None
    return [ev(b1, v) if ev(p, v) is True else ev(b2, v) for v in m]


def e4_two_layer(mid, cases, deadline):
    from rei import deduce as DD
    pairs = _aligned_pairs(mid, cases)
    if not pairs:
        return None
    seen = {}
    for x, y in pairs:
        if seen.setdefault(x, y) != y:
            return None
    pool = DD.consts(pairs)
    layer = list(DD.bodies(pool))[:400]
    for b1 in layer:
        if time.perf_counter() > deadline:
            return None
        inner = [(ev(b1, x), y) for x, y in pairs]
        if any(type(v) is not int for v, _ in inner):
            continue
        b2 = DD.find_body(inner, min(deadline, time.perf_counter() + 0.05))
        if b2 is not None:
            return lambda x, b1=b1, b2=b2: [ev(b2, ev(b1, v)) for v in (mid(x) or [])] if mid(x) is not None else None
    return None


IDX_FORMS = {'x+i': lambda x, i, c: x + i, 'x-i': lambda x, i, c: x - i, 'i-x': lambda x, i, c: i - x,
             'x*i': lambda x, i, c: x * i, 'i': lambda x, i, c: i, 'x+c*i': lambda x, i, c: x + c * i,
             'c*x+i': lambda x, i, c: c * x + i, '(x+i)%c': lambda x, i, c: (x + i) % c if c else None}


def e5_index(mid, cases, deadline):
    mids = [mid(c['input']) for c in cases]
    if any(m is None for m in mids):
        return None
    if all(len(m) == len(c['output']) for m, c in zip(mids, cases)):
        for name, f in IDX_FORMS.items():
            for c0 in range(0, 11):
                if all([f(x, i, c0) for i, x in enumerate(m)] == c['output'] for m, c in zip(mids, cases)):
                    return lambda x, f=f, c0=c0: (lambda m: None if m is None else [f(v, i, c0) for i, v in enumerate(m)])(mid(x))
                if name in ('x+i', 'x-i', 'i-x', 'x*i', 'i'):
                    break
    for k in range(2, 6):
        for r in range(k):
            if all([v for i, v in enumerate(m) if i % k == r] == c['output'] for m, c in zip(mids, cases)):
                return lambda x, k=k, r=r: (lambda m: None if m is None else [v for i, v in enumerate(m) if i % k == r])(mid(x))
    return None


STATS = {'len': len, 'sum': sum, 'max': lambda l: max(l) if l else None, 'min': lambda l: min(l) if l else None,
         'first': lambda l: l[0] if l else None, 'last': lambda l: l[-1] if l else None}
SFORMS = {'x+s': lambda x, s: x + s, 'x-s': lambda x, s: x - s, 's-x': lambda x, s: s - x, 'x*s': lambda x, s: x * s,
          'x%s': lambda x, s: x % s if s else None, 'x//s': lambda x, s: x // s if s else None}
SPREDS = {'x>s': lambda x, s: x > s, 'x<s': lambda x, s: x < s, 'x>=s': lambda x, s: x >= s, 'x<=s': lambda x, s: x <= s,
          '2x>s': lambda x, s: 2 * x > s, '2x<s': lambda x, s: 2 * x < s}


def s_statistics(mid, cases, deadline):
    mids = [mid(c['input']) for c in cases]
    if any(m is None for m in mids):
        return None
    for sn, st in STATS.items():
        ss = [st(m) for m in mids]
        if any(s is None for s in ss):
            continue
        for f in SFORMS.values():
            if all([f(x, s) for x in m] == c['output'] for m, s, c in zip(mids, ss, cases)):
                return lambda x, st=st, f=f: (lambda m: None if m is None else [f(v, st(m)) for v in m])(mid(x))
        for p in SPREDS.values():
            if all([x for x in m if p(x, s)] == c['output'] for m, s, c in zip(mids, ss, cases)):
                return lambda x, st=st, p=p: (lambda m: None if m is None else [v for v in m if p(v, st(m))])(mid(x))
    return None


EXT = {'E1': e1_map_filter, 'E2': e2_filter_map_thresholds, 'E3': e3_conditional, 'E4': e4_two_layer,
       'E5': e5_index, 'S': s_statistics}


def screen(task, per_method_s=4.0):
    """{method: 'hidden' | 'visible' | None} for one single-concept task (inside REI's language contexts)."""
    from rei import deduce as DD
    res = {}
    for name, secs in (('DEDUCE_2s', 2.0), ('DEDUCE_8s', 8.0)):
        p = DD.deduce(task, [], secs)
        res[name] = None if p is None else ('hidden' if all(ev(p, c['input']) == c['output'] for c in task['hidden']) else 'visible')
    mids = structural_mids(task['cases'])
    for m, f in EXT.items():
        deadline = time.perf_counter() + per_method_s
        found = None
        for _, mid in mids:
            if time.perf_counter() > deadline:
                break
            fn = f(mid, task['cases'], deadline)
            if fn is not None and fits_all(fn, task['cases']):
                found = 'hidden' if fits_all(fn, task['hidden']) else 'visible'
                if found == 'hidden':
                    break
        res[m] = found
    return res


def one(args):
    fam_dir, family, label, digest, group, seed = args
    try:
        srcs, _ = A.load_family(fam_dir, family)
        env = {}
        for s in srcs.values():
            exec(s, env)  # noqa: S102  (custodian-side author code)
        task = make_task(env[label], seed)
        if task is None:
            return {'id': digest, 'group': group, 'note': 'could not build a task'}
        from rei.solver import ab_ctx, language
        with language(), ab_ctx():
            r = screen(task)
        return {'id': digest, 'group': group, 'family': family, 'methods': r}
    except BaseException:  # noqa: BLE001
        return {'id': digest, 'group': group, 'error': A.safe_error()}


def summarize(rs):
    ok = [r for r in rs if 'methods' in r]
    out = {'diagnostic': 'CPS concept-presentation screen (LABELLED DIAGNOSTIC; analyst-side; wall-clock screen)',
           'concepts': len(ok), 'errors': sum('error' in r for r in rs), 'not built': sum('note' in r for r in rs)}
    for grp in ('never held', 'ever held'):
        g = [r for r in ok if r['group'] == grp]
        h = lambda r, m: r['methods'].get(m) == 'hidden'  # noqa: E731
        dd = [r for r in g if h(r, 'DEDUCE_2s') or h(r, 'DEDUCE_8s')]
        ext = [r for r in g if r not in dd and any(h(r, m) for m in IN_LANGUAGE + ('E5',))]
        stat = [r for r in g if r not in dd and r not in ext and h(r, 'S')]
        out[grp] = {'concepts': len(g),
                    'hidden-valid by method': {m: sum(h(r, m) for r in g) for m in METHODS},
                    'visible fit only, by method': {m: sum(r['methods'].get(m) == 'visible' for r in g) for m in METHODS},
                    "today's deduce alone (2 s or 8 s)": len(dd),
                    'deduce 8 s but not 2 s': sum(h(r, 'DEDUCE_8s') and not h(r, 'DEDUCE_2s') for r in g),
                    'only an M1-E extension (E1-E5)': len(ext),
                    'of which in-language E1-E4': sum(any(h(r, m) for m in IN_LANGUAGE) for r in ext),
                    'only the statistics control (outside the language)': len(stat),
                    'none': len(g) - len(dd) - len(ext) - len(stat)}
    return out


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
    fams = sorted({g['family'] for g in groups.values()})
    for fam in fams:
        srcs, _ = A.load_family(fam_dir, fam)
        for label, src in sorted(srcs.items()):
            d = A.op_id(fam, label, src)
            if d in groups:
                jobs.append((fam_dir, fam, label, d, 'ever held' if groups[d]['held'] else 'never held',
                             int(d[:8], 16)))
    if D.opt('--limit'):
        jobs = jobs[:int(D.opt('--limit'))]
    backend = json.loads((out / 'trunk_config.json').read_text())['cfg']['backend']
    path = out / 'concept_screen.jsonl'
    res = []
    with mp.get_context('spawn').Pool(int(D.opt('--workers', 2)), initializer=D._init, initargs=(backend,)) as pool, \
            path.open('w', encoding='utf-8') as f:
        for r in pool.imap_unordered(one, jobs):
            r.pop('family', None)
            f.write(json.dumps(r) + '\n'); f.flush(); res.append(r)
    summary = summarize(res)
    summary['matched concepts'] = len(jobs)
    summary['concept digests in acquirability'] = len(groups)
    (out / 'concept_screen_summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def check():
    D._init('native2')
    from rei.solver import ab_ctx, language
    fakes = {
        'plain map (deduce)': (lambda xs: [v * 3 + 1 for v in xs], 'DEDUCE_2s'),
        'map then filter (E1)': (lambda xs: [y for y in (v * 3 for v in xs) if y % 2 == 0], 'E1'),
        'filter then map, odd threshold (E2)': (lambda xs: [v + 7 for v in xs if v > 13], 'E2'),
        'conditional body (E3)': (lambda xs: [v * 2 if v % 2 == 0 else v + 11 for v in xs], 'E3'),
        'index body (E5)': (lambda xs: [v + i for i, v in enumerate(xs)], 'E5'),
        'statistic (S)': (lambda xs: [v - max(xs) for v in xs], 'S'),
    }
    got = {}
    with language(), ab_ctx():
        for k, (fn, must) in fakes.items():
            task = make_task(fn, 7)
            r = screen(task, per_method_s=3.0)
            got[k] = r
            assert r[must] == 'hidden', (k, r)
    assert got['statistic (S)']['E3'] != 'hidden' and got['index body (E5)']['DEDUCE_2s'] != 'hidden', got
    print('concept screen check PASSED', json.dumps(got))


if __name__ == '__main__':
    if sys.argv[1] == '--check':
        check()
    else:
        main()
