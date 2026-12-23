"""HIDE-1 (PLAN.md, frozen with it): can REI tell, from her own failed search, what kind of piece she is missing?
Self-made practice on generated integer-list tasks; volume-1 textbook functions are the pieces. No dev or sealed material
is used for training; dev592 appears only in the transfer check (ids from ORACLE-2, tasks read by the runner).

  python3 hide1.py build    --out DIR [--workers N] [--train N] [--unseen N] [--secs S]
  python3 hide1.py fit      --out DIR
  python3 hide1.py transfer --out DIR --tasks all.jsonl --oracle-ids ids.json [--workers N] [--secs S]

Per generated task (two pieces f, g; same task under two causes):
  V   all six held (f, g, four distractors), work S: must be right on the hidden cases, else the task is dropped
  F   f hidden (a fifth distractor in its place), work S: must not be right       -> item, label kind(f)
  G   g hidden (the same fifth distractor in its place), work S: must not be right -> item, label kind(g)
  T   all six held, work 0.5 s: kept if not right -> secondary item "time" (the allowance gives it away; reported apart)
Features never include work, units, candidates, levels or time. Rows hold labels, features (numbers) and flags only.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import random
import sys
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for _p in (ROOT, ROOT / 'experiments' / 'TEXTBOOK-1'):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

SECS = 10.0               # reference s of work per solve (V, F, G)
T_SECS = 0.5              # the secondary "time" condition
N_TRAIN = 2000            # candidate tasks from the three training groups (80 % train, 20 % seen-test, by seed)
N_UNSEEN = 1000           # candidate tasks from the two unseen groups
N_CASES, N_HIDDEN = 8, 8
KINDS = ('aggregate', 'reorder', 'select', 'elementwise', 'reshape')
TRAIN_GROUPS, UNSEEN_GROUPS = (0, 1, 2), (3, 4)
MIN_UNSEEN_ITEMS = 200    # discriminating unseen items below this: NO VERDICT
STAGES = ('compose1', 'deduce', 'bidir', 'const1', 'decompose-v1', 'macfac-v1')


def groups():
    idx = list(range(50)); random.Random('hide-1-groups-v1').shuffle(idx)
    return [sorted(idx[i * 10:(i + 1) * 10]) for i in range(5)]


def _book():
    import offer as T
    return T, T.book()[:50]


def _probes():
    rng = random.Random('hide-1-probes-v1')
    return [[rng.randint(-9, 20) for _ in range(rng.randint(3, 8))] for _ in range(12)]


def _subseq(a, b):
    it = iter(b); return all(x in it for x in a)


def kind_of(i, k):
    """The piece's kind from its behavior on fixed probes (mechanical, no human label); None if it fails on a probe."""
    T, B = _book(); outs = []
    for x in _probes():
        try:
            outs.append(T.apply(B[i], x, k, lambda v: None))
        except Exception:  # noqa: BLE001
            return None
    if not isinstance(outs[0], list):
        return 'aggregate'
    P = _probes()
    if all(sorted(o) == sorted(x) for o, x in zip(outs, P)):
        return 'reorder'
    if all(_subseq(o, x) for o, x in zip(outs, P)):
        return 'select'
    if all(len(o) == len(x) for o, x in zip(outs, P)):
        return 'elementwise'
    return 'reshape'


def _run(i, k, x):
    T, B = _book()
    return T.apply(B[i], x, k, lambda v: None)


def make_task(split, seed):
    """A generated task from the split's functions (train: groups 0-2; unseen: groups 3-4), or None."""
    G = groups(); pool = sorted(sum((G[g] for g in (TRAIN_GROUPS if split == 'train' else UNSEEN_GROUPS)), []))
    rng = random.Random(f'hide-1-task-{split}-{seed}')
    _, B = _book()
    piece = lambda i: (i, rng.randint(1, 5) if B[i]['param'] else None)  # noqa: E731
    for _ in range(40):
        form = 'chain'                                              # g(f(x)): f list -> list, g any kind
        f, g = piece(rng.choice(pool)), piece(rng.choice(pool))
        if f[0] == g[0]:
            continue
        kf, kg = kind_of(*f), kind_of(*g)
        if kf is None or kg is None:
            continue
        if form == 'chain' and kf == 'aggregate':
            continue
        xs = [[rng.randint(-9, 20) for _ in range(rng.randint(3, 8))] for _ in range(N_CASES + N_HIDDEN)]
        try:
            mid = [_run(*f, x) for x in xs]; ys = [_run(*g, m) for m in mid]
            alone = [_run(*g, x) for x in xs]                       # f must matter
            other = mid                                             # g must matter
        except Exception:  # noqa: BLE001
            continue
        vis = ys[:N_CASES]
        if len({json.dumps(y) for y in vis}) < 3 or any(isinstance(y, list) and not y for y in ys):
            continue
        if all(json.dumps(p) == json.dumps(q) for p, q in zip(alone, ys)) or all(json.dumps(p) == json.dumps(q) for p, q in zip(other, ys)):
            continue
        rest = [i for i in pool if i not in (f[0], g[0])]; rng.shuffle(rest)
        distract = [piece(i) for i in rest[:5]]
        if any(kind_of(*d) is None for d in distract):
            continue
        cases = [{'input': x, 'output': y} for x, y in zip(xs, ys)]
        return {'split': split, 'seed': seed, 'form': form, 'f': list(f), 'g': list(g), 'kf': kf, 'kg': kg,
                'distract': [list(d) for d in distract], 'cases': cases[:N_CASES], 'hidden': cases[N_CASES:]}
    return None


# ---- in a solve context ------------------------------------------------------------------------------------------------
class Held:
    """The held pieces installed as operators exactly as TEXTBOOK-1 installs a chosen function with its k, plus a library
    entry for list -> list ones; removed on exit."""

    def __init__(self, rei, pieces):
        self.rei, self.pieces, self.names, self.bodies = rei, [tuple(p) for p in pieces], [], []

    def __enter__(self):
        from exnihilo import cosmos
        T, B = _book()
        for i, k in self.pieces:
            name, op = T.spec(B[i], k)
            if name in cosmos.OPS:
                raise ValueError('operator already installed')
            cosmos.OPS[name] = op; self.names.append(name)
            if len(op[0]) == 1 and op[1] == 'list':
                self.bodies.append([name, ['input']])
        self.rei.library = list(self.rei.library) + self.bodies
        return self

    def __exit__(self, *exc):
        from exnihilo import cosmos
        from exnihilo.cosmos import dump
        for n in self.names:
            cosmos.OPS.pop(n, None)
        keys = {dump(b) for b in self.bodies}
        self.rei.library = [q for q in self.rei.library if dump(q) not in keys]


def solve(rei, task, pieces, secs):
    from rei import work as W
    with Held(rei, pieces):
        m = W.Meter()
        with W.work_mode(m), rei.exam():
            r = rei.solve({'cases': task['cases']}, secs)
        p = r.get('program')
        right = bool(p is not None and task['hidden'] and r['ok'](task['hidden']))
        return {'found': p is not None, 'right': right, 'via': r.get('via') if p is not None else None}


def _ops_in(p, names):
    out = []

    def walk(t):
        if isinstance(t, list) and t and isinstance(t[0], str):
            if t[0] in names:
                out.append(t[0])
            for a in t[1:]:
                walk(a)
    walk(p)
    return out


def features(rei, task, pieces, outcome):
    """Numbers only. task: macfac features of the visible pairs. inventory: kinds of the held pieces. search: her level-2
    pool (rei.specgap, observation only, uncharged) with the held pieces installed, near misses, derived specs, the failed
    solve's outcome (visible fit found, stage). Never work, units, candidates, levels or time."""
    from exnihilo import macfac, semantic_memory as SM
    from rei import specgap
    T, B = _book()
    vis = task['cases']; ys = [c['output'] for c in vis]
    ft = {'t:' + k: v for k, v in macfac.features([(c['input'], c['output']) for c in vis]).items()}
    inv = collections.Counter(kind_of(*p) for p in pieces)
    fi = {f'i:{k}': inv.get(k, 0) for k in KINDS}
    import contextlib
    with Held(rei, pieces) as h:
        vals, owned_fits = specgap.pool(rei, {'cases': vis})
        with contextlib.ExitStack() as st:
            specgap._enter(st, rei, {'cases': vis})
            specs = specgap.derive({'cases': vis}, vals, owned_fits)
        names = set(h.names)
        best = []
        for p, v in vals:
            ex = sum(json.dumps(a) == json.dumps(y) for a, y in zip(v, ys)) / len(ys)
            sim = sum(SM.similarity(a, y) for a, y in zip(v, ys)) / len(ys)
            best.append((ex, sim, p))
        best.sort(key=lambda t: (-t[0], -t[1]))
        used = collections.Counter()
        name_kind = {T.spec(B[i], k)[0]: kind_of(i, k) for i, k in pieces}
        for _, _, p in best[:5]:
            for n in _ops_in(p, names):
                used[name_kind[n]] += 1
        gen = generic_specs(vals, ys)
    s = specgap.summarize(specs)
    fs = {'s:pool': len(vals), 's:near_exact': best[0][0] if best else 0.0, 's:near_sim': best[0][1] if best else 0.0,
          **{f's:{k}': s[k] for k in ('specs', 'counted', 'owned', 'counted_map', 'counted_filter', 'counted_branch',
                                      'owned_map', 'owned_filter', 'owned_branch', 'best_distinct')},
          **{f's:used_{k}': used.get(k, 0) for k in KINDS},
          's:generic': len(gen), 's:fit_found': int(outcome['found']),
          **{f's:via_{st}': int(outcome['via'] == st) for st in STAGES}}
    if gen:
        u, w = gen[0]
        fs.update({'s:g_int': int(not isinstance(w[0], list)),
                   's:g_len_eq': int(all(isinstance(b, list) and len(b) == len(a) for a, b in zip(u, w))),
                   's:g_len_lt': int(all(isinstance(b, list) and len(b) < len(a) for a, b in zip(u, w))),
                   's:g_perm': int(all(isinstance(b, list) and sorted(b) == sorted(a) for a, b in zip(u, w))),
                   's:g_subseq': int(all(isinstance(b, list) and _subseq(b, a) for a, b in zip(u, w)))})
    return {**ft, **fi, **fs}, specs, gen


def generic_specs(vals, ys, min_distinct=4):
    """Pool values v with v_i -> y_i a function across the visible cases (at least min_distinct distinct v_i), not equal to
    y and not the input itself: (us, ws) pairs, most distinct first. The missing piece would map each v_i to y_i."""
    out = []
    for p, v in vals:
        if p == ['input'] or not all(isinstance(a, list) for a in v):
            continue
        m, ok = {}, True
        for a, y in zip(v, ys):
            k = json.dumps(a)
            if k in m and m[k] != json.dumps(y):
                ok = False; break
            m[k] = json.dumps(y)
        if ok and len(m) >= min_distinct and any(json.dumps(a) != json.dumps(y) for a, y in zip(v, ys)):
            out.append((len(m), v))
    out.sort(key=lambda t: -t[0])
    return [(v, ys) for _, v in out[:20]]


def describes(piece, specs, gen):
    """Does the hidden piece satisfy one of the derived specs (specgap's list pairs, as ASK-SPEC counted) / one of the
    generic specs?"""
    def ok(pairs):
        try:
            return all(json.dumps(_run(*piece, u)) == json.dumps(w) for u, w in pairs)
        except Exception:  # noqa: BLE001
            return False
    sg = any(sp['counted'] and ok(sp['list_pairs']) for sp in specs)
    gg = any(ok(list(zip(u, w))) for u, w in gen)
    return sg, gg


def picker_kind(task, train_pool):
    """Baseline 1: today's picker (TEXTBOOK-1's pick, unedited) over the functions of the training groups; the kind of
    its top function."""
    T, B = _book()
    top, _ = T.pick(task['cases'], [(i, B[i]) for i in train_pool], 1)
    return kind_of(*top[0]) if top else None


def job(args):
    split, seed, secs = args
    out = {'split': split, 'seed': seed}
    try:
        from rei import engine  # noqa: F401
        from rei.solver import Rei, language
        task = make_task(split, seed)
        if task is None:
            out['drop'] = 'generate'; return out
        out.update(form=task['form'], kf=task['kf'], kg=task['kg'])
        rei = Rei(mode='single-shot')
        f, g, d = [tuple(task['f'])], [tuple(task['g'])], [tuple(x) for x in task['distract']]
        held = f + g + d[:4]
        train_pool = sorted(sum((groups()[x] for x in TRAIN_GROUPS), []))
        with language():
            v = solve(rei, task, held, secs)
            out['V'] = v
            if not v['right']:
                out['drop'] = 'V not right'; return out
            items = []; pk = picker_kind(task, train_pool)
            for cond, hide, lab, hidden_piece in (('F', f[0], task['kf'], f[0]), ('G', g[0], task['kg'], g[0])):
                pieces = [p for p in held if p != hide] + [d[4]]
                o = solve(rei, task, pieces, secs)
                if o['right']:
                    out['drop'] = f'{cond} right'; return out
                fx, specs, gen = features(rei, task, pieces, o)
                sg, gg = describes(hidden_piece, specs, gen)
                pos = 'inner' if cond == 'F' else 'outer'
                items.append({'cond': cond, 'label': lab, 'pos': pos, 'x': fx, 'describe_specgap': sg, 'describe_generic': gg,
                              'picker_kind': pk, 'found': o['found']})
            t = solve(rei, task, held, T_SECS)
            if not t['right']:
                fx, _, _ = features(rei, task, held, t)
                items.append({'cond': 'T', 'label': 'time', 'pos': None, 'x': fx, 'found': t['found']})
            out['items'] = items
    except Exception as e:  # noqa: BLE001  (type and place only)
        tb = e.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        out['error'] = f'{type(e).__name__} at {Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}'
    return out


def _pool(fn, jobs, workers):
    with get_context('spawn').Pool(max(1, workers), maxtasksperchild=1) as pool:
        return list(pool.imap_unordered(fn, jobs))


def cmd_build(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    jobs = [('train', s, a.secs) for s in range(a.train)] + [('unseen', s, a.secs) for s in range(a.unseen)]
    rows = _pool(job, jobs, a.workers)
    rows.sort(key=lambda r: (r['split'], r['seed']))
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    c = {'candidates': len(rows), 'errors': dict(collections.Counter(r['error'] for r in rows if 'error' in r)),
         'drops': dict(collections.Counter(r['drop'] for r in rows if 'drop' in r)),
         'kept_tasks': dict(collections.Counter(r['split'] for r in rows if 'items' in r))}
    (out / 'build.json').write_text(json.dumps(c, indent=1), encoding='utf-8'); print(json.dumps(c))
    if c['errors']:
        print('harness fault: row errors'); sys.exit(2)


# ---- models (numpy, deterministic) -------------------------------------------------------------------------------------
def _matrix(items, keys):
    import numpy as np
    return np.array([[float(it['x'].get(k, 0.0)) for k in keys] for it in items])


def fit_logreg(X, y, classes, l2=1e-2, iters=400, lr=0.5):
    import numpy as np
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.hstack([(X - mu) / sd, np.ones((len(X), 1))])
    Y = np.zeros((len(y), len(classes))); Y[np.arange(len(y)), [classes.index(c) for c in y]] = 1
    W = np.zeros((Z.shape[1], len(classes)))
    for _ in range(iters):
        S = Z @ W; S -= S.max(1, keepdims=True); P = np.exp(S); P /= P.sum(1, keepdims=True)
        W -= lr * (Z.T @ (P - Y) / len(y) + l2 * W)
    return lambda X2: [classes[j] for j in (np.hstack([(X2 - mu) / sd, np.ones((len(X2), 1))]) @ W).argmax(1)]


def split_items(rows):
    """(train items, seen-test items, unseen items) of the main (F, G) conditions, and the T items; train / seen-test by seed
    (seed % 5 == 4 is seen-test). Each item carries its task key."""
    tr, se, un, tt = [], [], [], []
    for r in rows:
        for it in r.get('items', []):
            it = dict(it, task=(r['split'], r['seed']), disc=r['kf'] != r['kg'])
            if it['cond'] == 'T':
                tt.append(it)
            elif r['split'] == 'unseen':
                un.append(it)
            elif r['seed'] % 5 == 4:
                se.append(it)
            else:
                tr.append(it)
    return tr, se, un, tt


def mcnemar(a_right, b_right):
    """one-sided p that a beats b on paired items: exact binomial on the discordant pairs"""
    b = sum(x and not y for x, y in zip(a_right, b_right)); c = sum(y and not x for x, y in zip(a_right, b_right))
    n = b + c
    p = sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n if n else 1.0
    return {'a_only': b, 'b_only': c, 'p_one_sided': round(p, 6)}


def evaluate(rows):
    tr, se, un, tt = split_items(rows)
    keys = sorted({k for it in tr for k in it['x']})
    kt = [k for k in keys if k.startswith('t:')]; ki = [k for k in keys if k.startswith('i:')]; ks = [k for k in keys if k.startswith('s:')]
    sets = {'M2 task': kt, 'M3 task+inventory': kt + ki, 'M4 task+inventory+search': kt + ki + ks, 'M5 task+search': kt + ks}
    classes = sorted({it['label'] for it in tr})
    common = collections.Counter(it['label'] for it in tr).most_common(1)[0][0] if tr else None
    preds = {}
    for name, cols in sets.items():
        f = fit_logreg(_matrix(tr, cols), [it['label'] for it in tr], classes) if tr else None
        preds[name] = {part: (f(_matrix(items, cols)) if f and items else []) for part, items in (('seen', se), ('unseen', un))}
    preds['M0 commonest'] = {part: [common] * len(items) for part, items in (('seen', se), ('unseen', un))}
    preds['M1 picker'] = {part: [it['picker_kind'] for it in items] for part, items in (('seen', se), ('unseen', un))}
    res = {'items': {'train': len(tr), 'seen': len(se), 'unseen': len(un), 'time': len(tt)}, 'classes': classes, 'commonest': common}
    right = {}
    for part, items in (('seen', se), ('unseen', un)):
        res[part] = {}
        for name in preds:
            r_all = [p == it['label'] for p, it in zip(preds[name][part], items)]
            right[(name, part)] = r_all
            d = [x for x, it in zip(r_all, items) if it['disc']]
            res[part][name] = {'acc_all': round(sum(r_all) / max(1, len(r_all)), 4), 'acc_disc': round(sum(d) / max(1, len(d)), 4), 'n_disc': len(d)}
    disc_un = [it['disc'] for it in un]
    pick = lambda name: [x for x, dd in zip(right[(name, 'unseen')], disc_un) if dd]  # noqa: E731
    res['tests_unseen_disc'] = {'M4 vs M3 (her own search adds)': mcnemar(pick('M4 task+inventory+search'), pick('M3 task+inventory')),
                                'M3 vs M2 (her inventory adds)': mcnemar(pick('M3 task+inventory'), pick('M2 task')),
                                'M4 vs M0': mcnemar(pick('M4 task+inventory+search'), pick('M0 commonest')),
                                'M4 vs M1 picker': mcnemar(pick('M4 task+inventory+search'), pick('M1 picker'))}
    res['describe'] = {part: {'items': len(items), 'specgap': sum(it['describe_specgap'] for it in items),
                              'generic': sum(it['describe_generic'] for it in items),
                              'by_pos': {pos: [sum(it['describe_specgap'] or it['describe_generic'] for it in items if it['pos'] == pos),
                                               sum(it['pos'] == pos for it in items)] for pos in ('inner', 'outer')}}
                       for part, items in (('seen', se), ('unseen', un))}
    res['verdict'] = verdict(res)
    # secondary, reported apart: piece (F, G) against time (T), task + search features only, on held-out tasks
    trb = [it for it in tr + tt if it['task'][0] == 'train' and it['task'][1] % 5 != 4]
    teb = [it for it in se + un + tt if not (it['task'][0] == 'train' and it['task'][1] % 5 != 4)]
    if trb and teb and len({it['label'] == 'time' for it in trb}) == 2:
        lab = lambda it: 'time' if it['label'] == 'time' else 'piece'  # noqa: E731
        f = fit_logreg(_matrix(trb, kt + ks), [lab(it) for it in trb], ['piece', 'time'])
        pr = f(_matrix(teb, kt + ks))
        res['secondary_piece_vs_time'] = {'items': len(teb), 'acc': round(sum(p == lab(it) for p, it in zip(pr, teb)) / len(teb), 4),
                                          'time_share': round(sum(lab(it) == 'time' for it in teb) / len(teb), 4),
                                          'note': 'the short allowance gives this label away; reported apart, not part of the verdict'}
    return res


def verdict(res):
    """PLAN.md's rule, fixed before the run."""
    n = res['unseen']['M4 task+inventory+search']['n_disc']
    if n < MIN_UNSEEN_ITEMS:
        return {'main': 'NO VERDICT', 'why': f'{n} discriminating unseen items (at least {MIN_UNSEEN_ITEMS} needed)'}
    t = res['tests_unseen_disc']
    adds = t['M4 vs M3 (her own search adds)']['p_one_sided'] < 0.05
    inv = t['M3 vs M2 (her inventory adds)']['p_one_sided'] < 0.05
    a0 = res['unseen']['M0 commonest']['acc_disc']; a_un = res['unseen']['M4 task+inventory+search']['acc_disc']
    a_se = res['seen']['M4 task+inventory+search']['acc_disc']
    if a_un >= a0 + 0.15 and a_un >= a_se - 0.10:
        kind = 'UNDERSTANDING'
    elif a_se >= a0 + 0.15 and a_un < a0 + 0.05:
        kind = 'RECOGNITION'
    else:
        kind = 'NEITHER CLEARLY'
    main = 'HER SEARCH ADDS' if adds else 'KILLED: HER SEARCH ADDS NOTHING MEASURABLE'
    return {'main': main, 'inventory': 'HER INVENTORY ADDS' if inv else 'inventory adds nothing measurable', 'generalization': kind,
            'acc_unseen_disc': a_un, 'acc_seen_disc': a_se, 'commonest_unseen_disc': a0}


def cmd_fit(a):
    out = Path(a.out)
    rows = [json.loads(x) for x in (out / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    res = evaluate(rows)
    (out / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res))


# ---- transfer check (cannot rescue a failed main result) ---------------------------------------------------------------
def transfer_job(args):
    task, opened, secs = args
    out = {'id': task['id'], 'opened': opened}
    try:
        from rei import engine  # noqa: F401
        from rei.solver import Rei, language
        rei = Rei(mode='single-shot')
        with language():
            o = solve(rei, task, [], secs)
            out['right'] = o['right']
            if not o['right']:
                out['x'], _, _ = features(rei, task, [], o)
    except Exception as e:  # noqa: BLE001
        out['error'] = type(e).__name__
    return out


def auroc(scores, labels):
    pos = [s for s, l in zip(scores, labels) if l]; neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return None
    w = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return round(w / (len(pos) * len(neg)), 4)


def cmd_transfer(a):
    import numpy as np
    out = Path(a.out)
    ids = json.loads(Path(a.oracle_ids).read_text(encoding='utf-8'))
    lab = {i.split('|', 1)[1]: True for i in ids['solved_with_own_concepts']}
    lab.update({i.split('|', 1)[1]: False for i in ids['not_solved']})
    tasks = [t for t in (json.loads(x) for x in Path(a.tasks).read_text(encoding='utf-8').splitlines() if x.strip()) if t['id'] in lab]
    tasks.sort(key=lambda t: t['id'])
    if a.limit:
        tasks = tasks[:a.limit]
    elif len(tasks) != len(lab):
        print(f'harness fault: {len(lab) - len(tasks)} ORACLE-2 ids not among the tasks'); sys.exit(2)
    rows = _pool(transfer_job, [(t, lab[t['id']], a.secs) for t in tasks], a.workers)
    build = [json.loads(x) for x in (out / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    tr, se, un, tt = split_items(build)
    trb = tr + [it for it in tt if it['task'][0] == 'train' and it['task'][1] % 5 != 4]
    keys = sorted({k for it in trb for k in it['x'] if k.startswith(('t:', 's:'))})
    X = _matrix(trb, keys); y = [0 if it['label'] == 'time' else 1 for it in trb]
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.hstack([(X - mu) / sd, np.ones((len(X), 1))]); w = np.zeros(Z.shape[1]); yy = np.array(y, float)
    for _ in range(400):
        p = 1 / (1 + np.exp(-(Z @ w))); w -= 0.5 * (Z.T @ (p - yy) / len(yy) + 1e-2 * w)
    fails = [r for r in rows if 'x' in r]
    Xf = np.array([[float(r['x'].get(k, 0.0)) for k in keys] for r in fails]) if fails else np.zeros((0, len(keys)))
    sc = list((np.hstack([(Xf - mu) / sd, np.ones((len(Xf), 1))]) @ w)) if fails else []
    res = {'tasks': len(rows), 'errors': dict(collections.Counter(r['error'] for r in rows if 'error' in r)),
           'still_failing': len(fails), 'opened': sum(r['opened'] for r in fails),
           'auroc_piece_missing': auroc(sc, [r['opened'] for r in fails]), 'needed': 0.65,
           'note': 'transfer check only; it cannot rescue a failed main result'}
    (out / 'transfer.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res))


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build'); b.add_argument('--out', required=True); b.add_argument('--workers', type=int, default=1)
    b.add_argument('--train', type=int, default=N_TRAIN); b.add_argument('--unseen', type=int, default=N_UNSEEN); b.add_argument('--secs', type=float, default=SECS)
    f = sub.add_parser('fit'); f.add_argument('--out', required=True)
    t = sub.add_parser('transfer'); t.add_argument('--out', required=True); t.add_argument('--tasks', required=True)
    t.add_argument('--oracle-ids', required=True); t.add_argument('--workers', type=int, default=1); t.add_argument('--secs', type=float, default=SECS)
    t.add_argument('--limit', type=int, default=0)
    a = ap.parse_args(argv)
    {'build': cmd_build, 'fit': cmd_fit, 'transfer': cmd_transfer}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
