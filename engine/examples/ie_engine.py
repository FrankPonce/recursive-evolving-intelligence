"""Invention Engine v0 (docs/INVENTION_ENGINE.md; development only): a budgeted, multi-fidelity invention SESSION whose
search policy is itself a mechanism the organism can acquire.

  mechanism      plain data with a kind, an executable body, a contract, provenance, a budget and a validation record.
                 Kinds here: search-policy, construction-prior, ranker-weights, representation. New kinds register in KINDS.
  signatures     the organism's own short programs (enumerated, levels 1-2). For a candidate encoding E and a task:
                   inv(q) = q(E(x)) == q(E(y)) on all visible cases, and q(E(x)) not constant
                   sol(q) = q(E(x)) == E(y) on all visible cases
                 A candidate's GAIN is its count minus the raw (identity) count. No downstream search is run.
  search policy  how candidates are ordered before any expensive probe: enumeration order, random, or screening
                 stages (signature family, level, number of tasks, share kept), optionally a learned linear ranker,
                 optionally preceded by a construction prior. Every policy keeps exploration (every 5th probe follows
                 enumeration order) and leaves PROBE_SHARE of the budget for probes.
  session        construct -> raw probes -> order by policy -> validate and probe in that order while the CPU budget
                 lasts -> second probe of the top 3 -> the committed adoption rule (eh2a_lib.decide, margin 2).

Trust boundary: a mechanism can only change WHICH candidates are examined and in what order. Validation
(eh2a_lib.validate), probes, the adoption rule and scoring on held-back cases are fixed code that no mechanism can edit.
"""
import math
import random
import time

from exnihilo.cosmos import dump
import eh2_envs as V
import eh2a_lib as L
import eh2a1_build as C
import ie0_signal as S0
import ie_envs as IE

PROBE = (0.3, 1.0)        # seconds per task (development scale, as in the EH2-A smoke tests)
PROBE_SHARE = 0.3         # share of the session budget that scoring may not consume
EXPLORE_EVERY = 5         # every 5th probe is taken in enumeration order
PROMOTE = 3
_SIG = {}

KINDS = {
    'search-policy': {'contract': 'orders constructed candidates before probing; cannot validate, probe, adopt or score',
                      'validation': 'adoptions and CPU to the adopted candidate in budgeted sessions on environments not used to select it'},
    'construction-prior': {'contract': 'reorders candidates before screening by step patterns of earlier adoptions; cannot remove a candidate',
                           'validation': 'sessions with and without the prior at equal budget'},
    'ranker-weights': {'contract': 'linear score over level-1 signature gains on the first 2 tasks; only orders candidates',
                       'validation': 'sessions against the unweighted count at equal budget, training CPU reported'},
    'representation': {'contract': 'E/D pair as a primitive composition; explicit domain; raw search outside it',
                       'validation': 'eh2a_lib.validate round trips; two probes; adoption margin; unseen tasks'},
}


def mechanism(kind, body, origin, generation, derived_from=(), note=''):
    """origin: 'innate' (written by the engineer), 'grammar' (enumerated from a human-written grammar),
    'acquired' (selected, derived or fitted by the organism from its own experiments)."""
    m = {'kind': kind, 'body': body, 'contract': KINDS[kind]['contract'], 'validation': {'procedure': KINDS[kind]['validation'], 'evidence': []},
         'provenance': {'origin': origin, 'generation': generation, 'derived_from': list(derived_from), 'note': note}, 'status': 'candidate'}
    m['id'] = kind[:3] + '-' + __import__('hashlib').sha256(dump([kind, body]).encode()).hexdigest()[:10]
    return m


def sigs(level):
    if level not in _SIG: _SIG[level] = S0.signatures(level)
    return _SIG[level]


# ---------------------------------------------------------------------------------------------------------- policies
def grammar():
    """The human-written policy grammar (26 bodies). Which body is good is NOT stated anywhere; it is selected by experiment."""
    out = [{'order': 'enum'}, {'order': 'random'}]
    for fam in ('inv', 'sol', 'both', 'fuse'):
        for lvl in (1, 2):
            for nt in (2, 0):                                        # 0 = all acquisition tasks
                out.append({'order': 'screen', 'stages': [{'family': fam, 'level': lvl, 'tasks': nt, 'keep': 1.0}]})
        out.append({'order': 'screen', 'stages': [{'family': fam, 'level': 1, 'tasks': 2, 'keep': 0.1}, {'family': fam, 'level': 2, 'tasks': 0, 'keep': 1.0}]})
        out.append({'order': 'screen', 'stages': [{'family': fam, 'level': 1, 'tasks': 2, 'keep': 0.2}, {'family': fam, 'level': 1, 'tasks': 0, 'keep': 1.0}]})
    return out


def bigrams(spec):
    s = ['^'] + [n + d for n, d, _ in spec] + ['$']; return [a + '>' + b for a, b in zip(s, s[1:])]


def _fam(g, fam):
    inv, sol = sum(g[0::2]), sum(g[1::2]); return {'inv': inv, 'sol': sol, 'both': inv + sol}[fam]


def _interleave(a, b):
    out, seen = [], set()
    for x, y in zip(a, b):
        for z in (x, y):
            if z not in seen: seen.add(z); out.append(z)
    return out


def plan(body, cands, tasks, left, floor, seed, feats):
    """Order of candidate ids under a policy body. Scoring stops when `left()` falls to `floor`; unscored candidates
    follow in their prior order. `feats(cid, level, ntasks)` returns signature gains (cached, CPU on the session clock)."""
    ids = [c['cid'] for c in cands]; info = {'stages': []}
    if body.get('prior'):
        want = set(body['prior']); hit = {c['cid']: sum(b in want for b in bigrams(c['spec'])) / (len(c['spec']) + 1) for c in cands}
        ids = sorted(ids, key=lambda i: -hit[i])                    # stable: enumeration order inside equal scores
    if body['order'] == 'enum': return ids, info
    if body['order'] == 'random': r = list(ids); random.Random(seed).shuffle(r); return r, info
    pool, tail = ids, []
    stages = body['stages'] if body['order'] == 'screen' else [{'family': 'logit', 'level': 1, 'tasks': 2, 'keep': 1.0}]
    for st in stages:
        sc = {}
        for i in pool:
            if left() <= floor: break
            g = feats(i, st['level'], st['tasks'])
            if g is not None: sc[i] = g
        rest = [i for i in pool if i not in sc]; pos = {i: k for k, i in enumerate(pool)}
        if st['family'] == 'fuse':
            order = _interleave(sorted(sc, key=lambda i: (-_fam(sc[i], 'inv'), pos[i])), sorted(sc, key=lambda i: (-_fam(sc[i], 'sol'), pos[i])))
        elif st['family'] == 'logit':
            w = body['weights']; z = lambda g: sum(a * (x - m) / s for a, x, m, s in zip(w['w'], g, w['mu'], w['sd']))
            order = sorted(sc, key=lambda i: (-z(sc[i]), pos[i]))
        else: order = sorted(sc, key=lambda i: (-_fam(sc[i], st['family']), pos[i]))
        k = max(1, math.ceil(st['keep'] * len(order))) if order else 0
        info['stages'].append({'scored': len(sc), 'of': len(pool), 'kept': k}); tail = order[k:] + rest + tail; pool = order[:k]
    return pool + tail, info


# -------------------------------------------------------------------------------------------------- learned ranker
def fit_logit(rows, iters=400, lr=0.3, l2=0.05):
    """Pure-Python L2 logistic regression on standardised gains. rows: [(gains, label)]. A human-written learner whose
    PARAMETERS are acquired; reported as such."""
    t0 = time.process_time(); n = len(rows[0][0]); m = len(rows)
    mu = [sum(r[0][j] for r in rows) / m for j in range(n)]
    sd = [max(1e-6, (sum((r[0][j] - mu[j]) ** 2 for r in rows) / m) ** 0.5) for j in range(n)]
    X = [[(r[0][j] - mu[j]) / sd[j] for j in range(n)] for r in rows]; y = [r[1] for r in rows]
    pos = max(1, sum(y)); wt = [(m - pos) / pos if v else 1.0 for v in y]; w = [0.0] * n; b = 0.0; tot = sum(wt)
    for _ in range(iters):
        gw = [0.0] * n; gb = 0.0
        for x, v, c in zip(X, y, wt):
            p = 1 / (1 + math.exp(-max(-30, min(30, b + sum(a * q for a, q in zip(w, x)))))); e = c * (p - v); gb += e
            for j in range(n): gw[j] += e * x[j]
        w = [a - lr * (g / tot + l2 * a) for a, g in zip(w, gw)]; b -= lr * gb / tot
    return {'w': w, 'b': b, 'mu': mu, 'sd': sd, 'rows': m, 'positives': sum(y), 'training_cpu_seconds': round(time.process_time() - t0, 3)}


# ----------------------------------------------------------------------------------------------------------- session
def _probe(org, task, rep, secs):
    t0 = time.perf_counter()
    if rep is None:
        p = L.reason_raw(org, task['cases'], secs); fn = L.raw_fn(p) if p is not None else None
    else: fn = L.coded(org, task, rep, secs)
    w = time.perf_counter() - t0
    return fn is not None and w <= secs * (1 + L.LATE_TOLERANCE) and L.fits(fn, task['hidden']), w


def session(env, tasks, org, mech, budget, seed, probe=PROBE, oracle_first=False):
    """One budgeted invention experiment in one environment. Returns the experiment record (plain data)."""
    L.warm(); c0 = time.process_time(); off = [0.0]; used = lambda: time.process_time() - c0 - off[0]; left = lambda: budget - used()
    st = [L.strip(t, k) for k, t in enumerate(tasks)]; nt = len(st); draws = V.inputs(env, random.Random(seed * 977 + len(env)), 200); body = mech['body']
    vals = [c[k] for t in st for c in t['cases'] + t['hidden'] for k in ('input', 'output')]
    cands, crep = C.construct(vals, draws[:100]); by = {}
    for i, c in enumerate(cands): c['cid'] = f'k{i:04d}'; by[c['cid']] = c
    cost = {'construction': round(used(), 2)}; t = used()
    raw = [set(), set()]
    for s, secs in enumerate(probe):
        for tk in st:
            if _probe(org, tk, None, secs)[0]: raw[s].add(tk['id'])
    cost['raw_probes'] = round(used() - t, 2); t = used(); cache = {}

    def feats(cid, level, ntasks):
        ts = st[:ntasks] if ntasks else st; k = (level, ntasks)
        if ('raw',) + k not in cache: cache[('raw',) + k] = S0.features(sigs(level), ts, lambda x: x)
        if (cid,) + k not in cache:
            f = S0.features(sigs(level), ts, lambda x, s=by[cid]['spec']: C.encode(s, x))
            cache[(cid,) + k] = None if f is None else [a - b for a, b in zip(f, cache[('raw',) + k])]
        return cache[(cid,) + k]
    truth = None
    if oracle_first:                                                 # labelled diagnostic arm: the label is computed off the clock
        a = time.process_time(); truth = IE.reachable(env, cands, draws); off[0] += time.process_time() - a
    reserve = PROMOTE * nt * probe[1]; order, info = plan(body, cands, st, left, max(reserve + nt * probe[0], PROBE_SHARE * budget), seed, feats)
    if oracle_first and truth: order = [truth['cid']] + [i for i in order if i != truth['cid']]
    cost['scoring'] = round(used() - t, 2); t = used(); table, probes, recs, n, val = {}, [], {}, 0, 0.0
    enum_left = iter([c['cid'] for c in cands]); main = iter(order)
    while left() > reserve + nt * probe[0]:
        n += 1; src = enum_left if n % EXPLORE_EVERY == 0 else main; cid = next((i for i in src if i not in recs), None)
        if cid is None:
            cid = next((i for i in main if i not in recs), None)
            if cid is None: break
        c = by[cid]; r = C.rebuild(c['spec'], cid); v = L.validate(r, draws); val += v['validation_cpu_seconds']
        ok = v['valid'] and all(L.admissible(r, tk) for tk in st); recs[cid] = ok
        if not ok: continue
        solved, walls = set(), []
        for tk in st:
            good, w = _probe(org, tk, r, probe[0]); walls.append(w)
            if good: solved.add(tk['id'])
        table[cid] = {'solved': solved, 'mean_seconds': sum(walls) / nt, 'conversion': v['conversion_seconds_per_case']}
        probes.append({'cid': cid, 'spec': c['spec'], 'depth': c['depth'], 'utility': len(solved) - len(raw[0]), 'cpu_at_probe': round(used(), 2),
                       'explore': src is enum_left, 'f': feats(cid, 1, 2)})
    cost['validation'] = round(val, 2); cost['probes_stage1'] = round(used() - t - val, 2); t = used()
    promoted = [i for i, u in L.rank(table, raw[0])[:PROMOTE]]; t2 = {}
    for cid in promoted:
        r = C.rebuild(by[cid]['spec'], cid); solved, walls = set(), []
        for tk in st:
            good, w = _probe(org, tk, r, probe[1]); walls.append(w)
            if good: solved.add(tk['id'])
        t2[cid] = {'solved': solved, 'mean_seconds': sum(walls) / nt, 'conversion': table[cid]['conversion']}
    d = L.decide(t2, raw[1]); k = d['adopted']; cost['probes_stage2'] = round(used() - t, 2); cost['total'] = round(used(), 2)
    a = time.process_time(); truth = truth or IE.reachable(env, cands, draws); off[0] += time.process_time() - a
    tc = truth['cid'] if truth else None; best = max(probes, key=lambda p: (p['utility'], -p['cpu_at_probe'])) if probes else None
    rec = {'env': env, 'mechanism': mech['id'], 'body': body, 'budget_cpu': budget, 'cost_cpu': cost, 'wall_seconds': None,
           'candidates': len(cands), 'by_depth': crep['by_depth'], 'plan': info, 'validated': len(recs), 'probed': len(probes),
           'raw_solved': [len(raw[0]), len(raw[1])], 'tasks': nt, 'promoted': promoted, 'decision': d,
           'adopted': {'cid': k, 'spec': by[k]['spec'], 'text': C.text(by[k]['spec']), 'depth': by[k]['depth'],
                       'cpu_at_probe': next(p['cpu_at_probe'] for p in probes if p['cid'] == k)} if k else None,
           'best_stage1': {'cid': best['cid'], 'utility': best['utility'], 'cpu_at_probe': best['cpu_at_probe']} if best else None,
           'probes': probes,
           'label': {'true_cid': tc, 'true_depth': truth['depth'] if truth else None, 'true_rank_in_order': order.index(tc) if tc in order else None,
                     'true_probed': tc in table, 'adopted_is_true': bool(k) and k == tc}}
    rec['verdict'], rec['suggests'] = conclude(rec)
    return rec


def conclude(r):
    """Rule-written reading of an experiment, stored with it (also for failures)."""
    s = []
    if r['adopted']: v = f"adopted a depth-{r['adopted']['depth']} representation after {r['adopted']['cpu_at_probe']} CPU s"
    elif r['probed'] == 0: v = 'budget spent before any probe'; s.append('the policy is too expensive for this budget: use a cheaper first stage')
    else: v = f"no candidate reached the adoption margin in {r['probed']} probes"
    if not r['adopted'] and r['probed']:
        if r['best_stage1']['utility'] <= 0: s.append('nothing beat raw search: the environment may need no representation, or none is constructible')
        else: s.append('a candidate beat raw search but below the margin: longer probes or more tasks would decide it')
    for st in r['plan'].get('stages', []):
        if st['scored'] < st['of']: s.append(f"scoring covered {st['scored']} of {st['of']} candidates: a cheaper screen or a construction prior would widen coverage")
    return v, s
