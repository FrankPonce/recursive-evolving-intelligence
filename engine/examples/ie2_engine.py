"""IE-2 engine (development only): relations between programs as acquired mechanisms, with protected search channels.

What a mechanism is here (plain data, no code): a RELATION SET
    {'relations': [[family, left id, right id], ...], 'views': [{'id', 'spec', 'dir'}, ...]}
A relation (ie2_table) says "program p of the encoded input equals program q of the encoded output on every visible
case". A view is an encoder or decoder of a primitive composition applied before p or q; the views of the GENUINE arm
are the representations the organism itself adopted earlier. The engineer's scaffolding: the relation form, the three
view placements (both sides, left, right), the count as the score, the selection procedure below, the channels.

Trust boundary (unchanged): a relation set only ORDERS candidates inside one channel. Validation, probes, the adoption
rule and scoring are fixed code. Every arm has the same three channels and the same budgets:
    B  baseline   diagonal tests (IE-1's inv and sol) on 2 tasks, all candidates             KB probe slots
    A  mechanism  the arm's relation set on all tasks, for candidates taken alternately from the B order and the
                  enumeration order, until the work spent equals the work of channel B       KA probe slots
    E  explore    enumeration order                                                           KE probe slots
B and E are identical in every arm, so an inaccurate mechanism can cost at most the KA slots of channel A.
Work is counted in deterministic units (ie2_table.COUNT). Probes are timed, so each (environment, candidate) is probed
ONCE and the result is shared by all arms; second-stage probes are repeated and the median decides.
"""
import math
import random
import statistics as st
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import witnesses as W  # noqa: E402
import eh2_envs as V  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a1_build as C  # noqa: E402
import ie_envs as IE  # noqa: E402
import ie_engine as G  # noqa: E402
import ie2_table as T  # noqa: E402

KB, KA, KE, KR = 8, 8, 4, 8            # probe slots per channel (KR: seeded random candidates, experience phases only)
PROBE = (0.3, 1.0); PROMOTE = 3; REPEATS = 3
LAMBDA, CAP, POOL = 0.05, 40, 400      # selection: cost weight, largest relation set, relations kept after the univariate filter
N_BG = 300                             # unprobed candidates per environment used as presumed negatives in selection (label-free)
HAND = {'hand:firsts': lambda z: [p[0] for p in z], 'hand:seconds': lambda z: [p[1] for p in z], 'hand:flat': lambda z: [a for p in z for a in p]}

G.KINDS.setdefault('relation-set', {'contract': 'orders candidates inside channel A by counting relations between programs; cannot validate, probe, adopt or score',
                                    'validation': 'truth in probe slots and unseen solves on environments not used to select it, at matched work, against control pools'})


# ------------------------------------------------------------------------------------------------ relation families
def hand_views(): return [{'id': k} for k in HAND]


def _view(v): return dict(v, fn=HAND[v['id']]) if v['id'] in HAND else v


def families(base, views):
    b = base + [T.IDENT]; f = {'base': (b, b)}
    for v in views:
        tv = T.through(_view(v), base); f[f'both/{v["id"]}'] = (tv, tv); f[f'left/{v["id"]}'] = (tv, b); f[f'right/{v["id"]}'] = (b, tv)
    return f


def diag(base): return {'base': {(p['id'], p['id']) for p in base} | {(p['id'], 'id') for p in base}}


def key(k): return '|'.join(k)


def views_of(specs, tag):
    """Encoder and decoder of each adopted (or control) representation, as views."""
    return [T.view(s, d, f'{tag}{i}{d}') for i, s in enumerate(specs) for d in ('f', 'i')]


# ------------------------------------------------------------------------------------------------ marginal utility
def _auc(pos, neg):
    """Soft concordance: mean over (useful, not useful) pairs of the logistic of the score difference. It is 0.5 without
    information and keeps growing with the margin, so a set is not complete the moment it separates a few positives
    (the hard concordance saturated after one or two relations in the smoke test)."""
    if not pos or not neg: return None
    return sum(1.0 / (1.0 + math.exp(-(a - b))) for a in pos for b in neg) / (len(pos) * len(neg))


def value(rows, score):
    """Mean over environments of the soft concordance between a score and the organism's own probe outcomes."""
    by = {}
    for r in rows: by.setdefault(r['env'], []).append(r)
    a = [_auc([score(r) for r in rs if r['y'] >= 1], [score(r) for r in rs if r['y'] <= 0]) for rs in by.values()]
    a = [x for x in a if x is not None]
    return st.mean(a) if a else 0.5


def cost(H, n_base):
    """Work of a relation set relative to executing every base program on both sides: distinct (program, side) plus
    distinct (view, side) applications."""
    need = set()
    for k in H:
        f, a, b = k.split('|'); mode, _, vid = f.partition('/')
        need.add(('L', a)); need.add(('R', b))
        if mode in ('both', 'left'): need.add(('VL', vid))
        if mode in ('both', 'right'): need.add(('VR', vid))
    return sum(1 for s, i in need if i != 'id') / (2.0 * n_base)


def select(rows, n_base, lam=LAMBDA, cap=CAP, pool=POOL):
    """Greedy forward selection by MARGINAL utility U(h | H) = V(H + h) - V(H), V = value - lam * cost.
    rows: [{'env', 'y': probe utility (0 for background candidates), 'g': {relation key: gain}}]. Returns (H, trace)."""
    seen = {}
    for r in rows:
        for k, v in r['g'].items():
            if v: seen[k] = seen.get(k, 0) + 1
    cand = [k for k, n in seen.items() if n >= 2]
    uni = {k: value(rows, lambda r, k=k: r['g'].get(k, 0)) for k in cand}
    cand = sorted(cand, key=lambda k: (-abs(uni[k] - 0.5), k))[:pool]
    H, trace = [], []; s = {id(r): 0 for r in rows}; v0 = 0.5
    while len(H) < cap:
        best = None
        for k in cand:
            if k in H: continue
            v = value(rows, lambda r, k=k: s[id(r)] + r['g'].get(k, 0)) - lam * cost(H + [k], n_base)
            if best is None or v > best[0] + 1e-12: best = (v, k)
        if best is None or best[0] - v0 <= 1e-4: break
        v0 = best[0]; H.append(best[1]); trace.append({'relation': best[1], 'value': round(v0, 4), 'univariate': round(uni[best[1]], 3)})
        for r in rows: s[id(r)] += r['g'].get(best[1], 0)
    return H, {'steps': trace, 'pool': len(cand), 'with_evidence': len(seen), 'rows': len(rows), 'positives': sum(r['y'] >= 1 for r in rows),
               'value': round(v0, 4), 'cost': round(cost(H, n_base), 3)}


def fit_ranker(rows, n=40):
    """Control arm: the pure-Python logistic regression of IE-1 on the gains of base relations (a human-written learner
    whose parameters are fitted to the same experience)."""
    keys = sorted({k for r in rows for k, v in r['g'].items() if v and k.startswith('base|')})
    uni = {k: value(rows, lambda r, k=k: r['g'].get(k, 0)) for k in keys}
    keys = sorted(keys, key=lambda k: (-abs(uni[k] - 0.5), k))[:n]
    if not keys: return None
    w = G.fit_logit([([r['g'].get(k, 0) for k in keys], int(r['y'] >= 1)) for r in rows])
    return dict(w, keys=keys)


# ------------------------------------------------------------------------------------------------ one environment
def context(env, tasks, seed):
    stp = [L.strip(t, k) for k, t in enumerate(tasks)]; draws = V.inputs(env, random.Random(seed * 977 + len(env)), 200)
    vals = [c[k] for t in stp for c in t['cases'] + t['hidden'] for k in ('input', 'output')]
    cands, _ = C.construct(vals, draws[:100]); by = {}
    for i, c in enumerate(cands): c['cid'] = f'k{i:04d}'; by[c['cid']] = c
    return {'env': env, 'tasks': stp, 'draws': draws, 'cands': cands, 'by': by, 'true': IE.reachable(env, cands, draws)}


def _enc(c): return lambda x, s=c['spec']: C.encode(s, x)


def _score(g, body):
    if body.get('logit'):
        w = body['logit']; return sum(a * (g.get(k, 0) - m) / s for a, k, m, s in zip(w['w'], w['keys'], w['mu'], w['sd']))
    return sum(g.values())


def channel_b(ctx, base):
    """Diagonal tests on 2 tasks over all candidates. Returns (order, scores, work)."""
    two = ctx['tasks'][:2]; fam = {'base': (base + [T.IDENT],) * 2}; dg = diag(base); w = T.work(); raw = T.counts(two, lambda x: x, fam, dg); s = {}
    for c in ctx['cands']:
        cn = T.counts(two, _enc(c), fam, dg)
        if cn is not None: s[c['cid']] = sum(T.gains(cn, raw).values())
    order = sorted(s, key=lambda i: (-s[i], i)) + [c['cid'] for c in ctx['cands'] if c['cid'] not in s]
    return order, s, T.work() - w


def channel_a(ctx, base, body, b_order, budget):
    """The arm's relation set on all tasks; candidates alternately from the B order and the enumeration order; stops
    when `budget` work units are spent. Returns (order of scored candidates, scores, work, gains by cid)."""
    views = body.get('views', []); fam = families(base, views)
    if body.get('set') == 'diag': pairs = diag(base); fam = {'base': fam['base']}
    elif body.get('set') == 'all' or body.get('logit'):
        fam = {'base': fam['base']}; pairs = None
        if body.get('logit'): pairs = {'base': {tuple(k.split('|')[1:]) for k in body['logit']['keys']}}
    else:
        pairs = {}
        for k in body['relations']:
            f, a, b = k.split('|'); pairs.setdefault(f, set()).add((a, b))
        fam = {f: fam[f] for f in pairs}
    if not fam: return [], {}, 0, {}
    w0 = T.work(); raw = T.counts(ctx['tasks'], lambda x: x, fam, pairs); s, gs = {}, {}; seen = set()
    en = iter([c['cid'] for c in ctx['cands']]); bo = iter(b_order); turn = 0
    while T.work() - w0 < budget:
        src = (bo, en)[turn % 2]; turn += 1; cid = next((i for i in src if i not in seen), None)
        if cid is None:
            cid = next((i for i in (en if src is bo else bo) if i not in seen), None)
            if cid is None: break
        seen.add(cid); cn = T.counts(ctx['tasks'], _enc(ctx['by'][cid]), fam, pairs)
        if cn is None: continue
        g = {key(k): v for k, v in T.gains(cn, raw).items()}; gs[cid] = g; s[cid] = _score(g, body)
    order = sorted(s, key=lambda i: (-s[i], i))
    return order, s, T.work() - w0, gs


def slots(b_order, a_order, cands, rnd=None):
    """Probe slots by channel; later channels skip candidates already chosen. A falls back to the B order."""
    out, used = {}, set()
    def take(name, src, n):
        got = []
        for i in src:
            if len(got) >= n: break
            if i not in used: got.append(i); used.add(i)
        out[name] = got
    take('B', b_order, KB); take('A', list(a_order) + list(b_order), KA); take('E', [c['cid'] for c in cands], KE)
    if rnd is not None: take('R', rnd, KR)
    return out


class Probes:
    """Shared, timed probes of one environment: each candidate is probed once per stage, whatever arm asks."""
    def __init__(self, ctx, org):
        self.ctx, self.org, self.s1, self.s2, self.valid = ctx, org, {}, {}, {}; t = ctx['tasks']
        self.raw1 = {tk['id'] for tk in t if G._probe(org, tk, None, PROBE[0])[0]}
        self.raw2 = [sum(G._probe(org, tk, None, PROBE[1])[0] for tk in t) for _ in range(REPEATS)]

    def rep(self, cid): return C.rebuild(self.ctx['by'][cid]['spec'], cid)

    def stage1(self, cid):
        if cid not in self.s1:
            r = self.rep(cid); ok = L.validate(r, self.ctx['draws'])['valid'] and all(L.admissible(r, tk) for tk in self.ctx['tasks']); self.valid[cid] = ok
            self.s1[cid] = (sum(G._probe(self.org, tk, r, PROBE[0])[0] for tk in self.ctx['tasks']) - len(self.raw1)) if ok else None
        return self.s1[cid]

    def stage2(self, cid):
        if cid not in self.s2:
            r = self.rep(cid); u = [sum(G._probe(self.org, tk, r, PROBE[1])[0] for tk in self.ctx['tasks']) - self.raw2[k] for k in range(REPEATS)]
            self.s2[cid] = {'utilities': u, 'median': st.median(u)}
        return self.s2[cid]

    def decide(self, chosen):
        """Adoption among an arm's probe slots: top PROMOTE by first-stage utility, best second-stage median, margin."""
        u = [(self.stage1(i), i) for i in chosen]; u = [(a, i) for a, i in u if a is not None]
        top = [i for a, i in sorted(u, key=lambda x: (-x[0], chosen.index(x[1])))[:PROMOTE]]
        if not top: return None
        best = max(top, key=lambda i: (self.stage2(i)['median'], -top.index(i)))
        return best if self.stage2(best)['median'] >= L.ADOPT_MARGIN else None


def env_job(a):
    """All arms of one environment. a = (env, spec, acquisition tasks, evaluation tasks, org, arms, seed, mode);
    arms: {name: relation-set body}; mode 'experience' adds the random channel and returns rows for selection."""
    import ie_run as RUN
    env, spec, acq, ev, org, arms, seed, mode = a; RUN._setup(spec); L.warm(); t0 = time.process_time()
    ctx = context(env, acq, seed); base, _ = T.enumerate_programs('L', 1); true = (ctx['true'] or {}).get('cid'); out = {'env': env, 'true': ctx['true'], 'candidates': len(ctx['cands']), 'arms': {}}
    with W.substrate():
        b_order, b_score, wb = channel_b(ctx, base); out['work_b'] = wb; out['true_rank_b'] = b_order.index(true) if true in b_order else None
        rnd = random.Random(seed * 131 + len(env)).sample([c['cid'] for c in ctx['cands']], min(4 * KR, len(ctx['cands']))) if mode == 'experience' else None
        plan = {}
        for name, body in arms.items():
            a_order, a_score, wa, gs = channel_a(ctx, base, body, b_order, wb)
            sl = slots(b_order, a_order, ctx['cands'], rnd); chosen = [i for ch in ('B', 'A', 'E', 'R') for i in sl.get(ch, [])]
            plan[name] = chosen
            out['arms'][name] = {'slots': sl, 'scored_a': len(a_score), 'work_a': wa, 'true_rank_a': a_order.index(true) if true in a_order else None,
                                 'true_top_a': true in a_order[:KA],
                                 'true_scored_a': true in a_score, 'true_in_slots': true in chosen, 'true_in_a_slots': true in sl['A']}
    out['cpu_screen'] = round(time.process_time() - t0, 1); pr = Probes(ctx, org)
    for name, chosen in plan.items():
        k = pr.decide(chosen); c = ctx['by'][k] if k else None
        same = [x['spec'] for x in ctx['cands'] if c is not None and x['depth'] == c['depth'] and x['cid'] != k]
        out['arms'][name]['adopted'] = None if c is None else {'cid': k, 'spec': c['spec'], 'text': C.text(c['spec']), 'depth': c['depth'], 'is_true': k == true,
                                                              'second_stage': pr.s2[k], 'random_same_depth': random.Random(seed * 17 + len(k)).choice(same) if same else None}
    out['probes'] = {i: {'utility': u, 'spec': ctx['by'][i]['spec'], 'depth': ctx['by'][i]['depth']} for i, u in pr.s1.items()}
    out['second_stage'] = pr.s2; out['raw'] = {'first': len(pr.raw1), 'second': pr.raw2}
    hows = {'RAW': None}
    if spec is not None: hows['ORACLE'] = {'inv': spec['coding']}
    for name in arms:
        ad = out['arms'][name]['adopted']
        if ad: hows[ad['cid']] = {'spec': ad['spec']}
    res = {h: sum(RUN.eval_job(((env, h), t, org, how, spec))['valid'] for t in ev) for h, how in hows.items()}
    out['unseen'] = dict({n: res[(out['arms'][n]['adopted'] or {}).get('cid', 'RAW')] for n in arms}, RAW=res['RAW'], ORACLE=res.get('ORACLE'), tasks=len(ev))
    out['cpu'] = round(time.process_time() - t0, 1)
    return out


def gain_job(a):
    """Relation gains over a pool of views, for selection: the probed candidates and N_BG seeded unprobed ones (the
    background, presumed not useful: the organism's only label-free assumption). a = (env, spec, tasks, seed, views, cids).
    Returns (env, gains by cid, number of base programs, background cids, work units spent)."""
    import ie_run as RUN
    env, spec, acq, seed, views, cids = a; RUN._setup(spec); ctx = context(env, acq, seed); base, _ = T.enumerate_programs('L', 1); fam = families(base, views); out = {}
    rest = [c['cid'] for c in ctx['cands'] if c['cid'] not in set(cids)]; bg = random.Random(seed * 211 + len(env)).sample(rest, min(N_BG, len(rest))); w0 = T.work()
    with W.substrate():
        raw = T.counts(ctx['tasks'], lambda x: x, fam)
        for cid in list(cids) + bg:
            cn = T.counts(ctx['tasks'], _enc(ctx['by'][cid]), fam)
            if cn is not None: out[cid] = {key(k): v for k, v in T.gains(cn, raw).items()}
    return env, out, len(base), bg, T.work() - w0
