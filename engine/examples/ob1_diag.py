"""OB1-0 — cheap OUROBOROS diagnostic on enumeration traces (docs/OUROBOROS.md v2; 2026-12-01; dev, CA2 families).

Question (Astra): before a full OB1, can mechanisms mined from Genesis's own search traces tell useful candidate
families from useless ones on UNSEEN tasks, how much of the AB1 oracle headroom do they capture, what does evaluating
them cost relative to what they save, and can any be certified?

Traces. For every CA2 task the plain enumerator solves within the budget (as in AB1-0), every candidate generated below
the solution level L* is recorded with cheap observable features computed from its outputs on the visible inputs and
the visible target outputs (never hidden cases). Label = its behaviour lies on some solution at L* (AB1 keep-all).
All positives are kept; negatives are subsampled per task (counts kept for headroom estimates).

Mined mechanisms (trained on generator seeds 1-2, tested on seed 3 = unseen concept families):
  D     frequency self-mining: per (root operator, output kind) cell, the training rate of useful candidates; prune
        cells with no useful training candidate
  D+/E  executable predicate synthesis: conjunctions of <= 2 atomic tests (feature threshold or operator identity)
        that cover NO training positive; greedy cover of training negatives, up to 8 rules. (In OB1-0 D+ and E are the
        same algorithm on the same data; the architectural comparison needs the live OB1, see the design doc.)
  S     logistic classifier on the same features; threshold keeps 99 % of training positives
  T     certified type rule: inside the declared search space "programs of at most Lmax levels", prune a candidate at
        level l if the task's output kind is unreachable from its kind in Lmax - l operator applications, by the
        operator signatures (sound by construction for that bounded space and substrate; reported with its bounds)
Metrics on test tasks: ranking AUC, fraction of negatives removed, positives lost, and per-candidate evaluation cost.
Then LIVE end-to-end on all 240 tasks of fresh seeds 4-6 (10 s): plain, hard pruning by each mechanism, guidance with
protected fallback (pruned search first, then plain search with the remaining budget), oracle-free throughout.

  python examples/ob1_diag.py run OUT.json [--budget 60] [--seconds 10] [--workers 18]
"""
import json
import math
import random
import sys
import time
import zlib
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import search, cosmos  # noqa: E402
from exnihilo.cosmos import dump, digest, outputs, kind  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from seed_eval import ERR  # noqa: E402
import ca2_diag  # noqa: E402

KINDS = ('list', 'number', 'bool', 'text', 'record', 'other')
NEG_PER_TASK = 3000
ROW_CAP = 400_000  # rows recorded per task (bottom-up, so lower levels come first); truncation is reported
FKEYS = ('op', 'kind', 'level', 'same_kind', 'const', 'is_input', 'len_ratio', 'elems_in_target', 'target_covered')


class Stop(Exception):
    pass


def feats(q, out, xs, ys, lvl):
    """Cheap observable features of a candidate (outputs on visible inputs vs visible targets)."""
    ko = kind(out[0]) if out else 'other'; ko = ko if ko in KINDS else 'other'; kt = kind(ys[0])
    f = {'op': q[0], 'kind': ko, 'level': lvl, 'same_kind': float(ko == kt), 'const': float(len({dump(o) for o in out}) == 1),
         'is_input': float(all(dump(o) == dump(x) for o, x in zip(out, xs)))}
    lr = el_in = tg_in = 0.0; n = 0
    for o, y in zip(out, ys):
        if isinstance(o, list) and isinstance(y, list):
            n += 1; lr += (len(o) + 1) / (len(y) + 1); so = {dump(v) for v in o}; sy = {dump(v) for v in y}
            el_in += len(so & sy) / max(1, len(so)); tg_in += len(so & sy) / max(1, len(sy))
        elif isinstance(y, list):
            n += 1; el_in += float(dump(o) in {dump(v) for v in y}); tg_in += 0.0; lr += 1 / (len(y) + 1)
        else:
            n += 1; el_in += float(dump(o) == dump(y)); tg_in += float(dump(o) == dump(y)); lr += 1.0
    f.update({'len_ratio': lr / n, 'elems_in_target': el_in / n, 'target_covered': tg_in / n})
    return f


NUM = ('level', 'same_kind', 'const', 'is_input', 'len_ratio', 'elems_in_target', 'target_covered')


class Trace(search.Enumerator):
    def setup(self, xs, ys):
        self.xs = xs; self.ys = ys; self.ysig = digest(ys); self.rows = []; self.sols = []; self.sol_level = None

    def _try(self, r, q, lvl):
        if self.sol_level is not None and lvl > self.sol_level: raise Stop()
        try: out = outputs(q, self.worlds[r]['train'])
        except ERR: out = None
        if out is not None and digest(out) == self.ysig:
            self.sols.append(q); self.sol_level = self.sol_level or lvl
        elif out is not None and not any(isinstance(o, dict) and o.get('__undefined__') for o in out):
            n0 = len(self.trials); super()._try(r, q, lvl)
            if len(self.trials) > n0 and len(self.rows) < ROW_CAP:
                f = feats(q, out, self.xs, self.ys, lvl); self.rows.append((hash(dump(out)), tuple(f[k] for k in FKEYS)))
            return
        super()._try(r, q, lvl)


def _xy(task):
    u = {}
    for c in task['cases']: u.setdefault(dump(c['input']), (c['input'], c['output']))
    return [v[0] for v in u.values()], [v[1] for v in u.values()]


def _subtrees(q):
    yield q
    for c in q[1:]:
        if isinstance(c, list): yield from _subtrees(c)


def trace_job(a):
    task, budget = a; xs, ys = _xy(task); rng = random.Random(zlib.crc32(task['id'].encode()))
    with installed(A3), higher_installed(HIGHER_OPS):
        e = Trace({'t': {'train': xs, 'probe': xs}}); e.setup(xs, ys)
        try: e.run(budget)
        except Stop: pass
        if not e.sols: return {'task': task['id'], 'solved': False}
        kept = set()
        for s in e.sols:
            for q in _subtrees(s):
                try: kept.add(hash(dump(outputs(q, xs))))
                except ERR: pass
        D = lambda v: dict(zip(FKEYS, v))
        pos = [D(f) for k, f in e.rows if k in kept]; neg = [f for k, f in e.rows if k not in kept]
        n_neg = len(neg); neg = [D(f) for f in rng.sample(neg, min(NEG_PER_TASK, n_neg))]; trunc = len(e.rows) >= ROW_CAP
    return {'task': task['id'], 'solved': True, 'level': e.sol_level, 'n_candidates': len(e.rows), 'n_neg': n_neg, 'truncated': trunc, 'pos': pos, 'neg': neg,
            'target_kind': kind(ys[0])}


# ------------------------------------------------------------------ miners
def mine_freq(train):
    cnt = {}
    for t in train:
        for f in t['pos']: cnt.setdefault((f['op'], f['kind']), [0, 0])[0] += 1
        for f in t['neg']: cnt.setdefault((f['op'], f['kind']), [0, 0])[1] += 1
    return {'useless_cells': sorted([list(k) for k, (p, n) in cnt.items() if p == 0 and n > 0])}


def atoms(train):
    ops = sorted({f['op'] for t in train for f in t['pos'] + t['neg']}); out = [('op', '==', o) for o in ops]
    out += [('kind', '==', k) for k in KINDS]
    vals = {k: sorted(f[k] for t in train for f in t['neg'] + t['pos']) for k in NUM}
    for k in NUM:
        v = vals[k]; qs = sorted({v[int(p * (len(v) - 1))] for p in (0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95)})
        out += [(k, '<=', x) for x in qs] + [(k, '>=', x) for x in qs]
    return out


def holds(a, f):
    k, op, x = a; v = f[k]
    return v == x if op == '==' else (v <= x if op == '<=' else v >= x)


def mine_predicates(train, max_rules=8):
    """Executable 'useless' predicates: conjunctions of <= 2 atoms covering no training positive; greedy cover."""
    P = [f for t in train for f in t['pos']]; N = [f for t in train for f in t['neg']]; A = atoms(train)
    safe1 = [a for a in A if not any(holds(a, f) for f in P)]
    cands = [(a,) for a in safe1]
    hot = sorted(A, key=lambda a: -sum(holds(a, f) for f in N[:4000]))[:60]
    for i, a in enumerate(hot):
        for b in hot[i + 1:]:
            if not any(holds(a, f) and holds(b, f) for f in P): cands.append((a, b))
    rules = []; left = list(range(len(N)))
    for _ in range(max_rules):
        best = max(cands, key=lambda r: sum(all(holds(a, N[i]) for a in r) for i in left[:20000]), default=None)
        if best is None: break
        cov = {i for i in left if all(holds(a, N[i]) for a in best)}
        if not cov: break
        rules.append(best); left = [i for i in left if i not in cov]
    return {'rules': [[list(a) for a in r] for r in rules]}


def vec(f):
    return [1.0] + [float(f[k]) for k in NUM] + [float(f['kind'] == k) for k in KINDS]


def mine_logistic(train, epochs=6, lr=0.05):
    data = [(vec(f), 1) for t in train for f in t['pos']] + [(vec(f), 0) for t in train for f in t['neg']]
    rng = random.Random(1); w = [0.0] * len(data[0][0]); npos = sum(y for _, y in data); wpos = (len(data) - npos) / max(1, npos)
    for _ in range(epochs):
        rng.shuffle(data)
        for x, y in data:
            z = sum(a * b for a, b in zip(w, x)); p = 1 / (1 + math.exp(-max(-30, min(30, z)))); g = (p - y) * (wpos if y else 1.0)
            w = [a - lr * g * b for a, b in zip(w, x)]
    ps = sorted(sigmoid(w, f) for t in train for f in t['pos']); thr = ps[int(0.01 * len(ps))]
    return {'w': w, 'threshold': thr}


def sigmoid(w, f):
    z = sum(a * b for a, b in zip(w, vec(f))); return 1 / (1 + math.exp(-max(-30, min(30, z))))


def type_reach(max_steps=6):
    """reach[r][k] = kinds reachable from kind k in <= r operator applications (other arguments built freely)."""
    sig = [(ins, o) for ins, o, *_ in cosmos.OPS.values()] + [((a[0],), o) for _, _, a, o in [v[:4] for v in cosmos.HIGHER.values()]]
    reach = [{k: {k} for k in KINDS}]
    for r in range(1, max_steps + 1):
        nxt = {}
        for k in KINDS:
            s = set(reach[-1][k])
            for ins, o in sig:
                if any(i in ('*',) or i in reach[-1][k] for i in ins): s.add(o if o in KINDS else 'other')
            nxt[k] = s
        reach.append(nxt)
    return reach


def useless(mech, name, f, target_kind=None, lmax=None, reach=None):
    if name == 'D': return [f['op'], f['kind']] in mech['useless_cells']
    if name == 'E': return any(all(holds(tuple(a), f) for a in r) for r in mech['rules'])
    if name == 'S': return sigmoid(mech['w'], f) < mech['threshold']
    if name == 'T': r = max(0, lmax - f['level']); return target_kind not in reach[min(r, len(reach) - 1)][f['kind']]
    return False


def auc(pos, neg):
    """Mann-Whitney AUC with average ranks for ties (fixed after Codex review: ties were all credited to positives)."""
    s = sorted([(x, 1) for x in pos] + [(x, 0) for x in neg], key=lambda v: v[0]); r = 0; i = 0
    while i < len(s):
        j = i
        while j < len(s) and s[j][0] == s[i][0]: j += 1
        avg = (i + 1 + j) / 2; r += avg * sum(y for _, y in s[i:j]); i = j
    P = len(pos); N = len(neg)
    return round((r - P * (P + 1) / 2) / max(1, P * N), 3) if P and N else None


# ------------------------------------------------------------------ live end-to-end
class Pruned(search.Enumerator):
    def setup(self, xs, ys, pred):
        self.xs = xs; self.ys = ys; self.ysig = digest(ys); self.pred = pred; self.found = None; self.cost = 0.0

    def _try(self, r, q, lvl):
        try: out = outputs(q, self.worlds[r]['train'])
        except ERR: out = None
        if out is not None and digest(out) == self.ysig: self.found = q; raise Stop()
        if self.pred is not None and out is not None:
            t = time.perf_counter(); bad = self.pred(feats(q, out, self.xs, self.ys, lvl), lvl); self.cost += time.perf_counter() - t
            if bad: return
        super()._try(r, q, lvl)


def solve(task, pred, seconds):
    xs, ys = _xy(task); e = Pruned({'t': {'train': xs, 'probe': xs}}); e.setup(xs, ys, pred)
    try: e.run(seconds)
    except Stop: pass
    return e.found, e.cost


def live_job(a):
    arm, task, M, T = a; t0 = time.perf_counter()
    with installed(A3), higher_installed(HIGHER_OPS):
        reach = type_reach(); kt = kind(_xy(task)[1][0]); cost = 0.0
        preds = {'D': lambda f, l: useless(M['D'], 'D', f), 'E': lambda f, l: useless(M['E'], 'E', f), 'S': lambda f, l: useless(M['S'], 'S', f),
                 'T': lambda f, l: useless(None, 'T', f, kt, M['T_lmax'], reach)}
        base = arm.split(':')[0]
        if arm == 'plain': prog, cost = solve(task, None, T)
        elif arm.endswith(':hard'): prog, cost = solve(task, preds[base], T)
        else:  # guidance with protected fallback: pruned search for half the budget, then plain search for the rest
            prog, cost = solve(task, preds[base], T / 2)
            if prog is None: prog, c2 = solve(task, None, T - (time.perf_counter() - t0)); cost += c2
        ok = prog is not None and ca2_diag.fits(prog, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'solved': prog is not None, 'valid': ok, 'seconds': round(time.perf_counter() - t0, 3), 'pred_seconds': round(cost, 3)}


def main(argv):
    out = Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    B = float(opt('--budget', 60)); T = float(opt('--seconds', 10)); W = int(opt('--workers', 18)); t0 = time.perf_counter()
    tasks = {sd: [dict(t, id=f's{sd}:{t["id"]}') for t in sum(ca2_diag.generate(sd, 8, 40)[2:], [])] for sd in (1, 2, 3)}
    with Pool(W) as p: tr = p.map(trace_job, [(t, B) for sd in (1, 2, 3) for t in tasks[sd]], chunksize=1)
    S = [t for t in tr if t['solved']]; train = [t for t in S if not t['task'].startswith('s3:')]; test = [t for t in S if t['task'].startswith('s3:')]
    with installed(A3), higher_installed(HIGHER_OPS):
        reach = type_reach(); lmax = max(t['level'] for t in train)
        M = {'D': mine_freq(train), 'E': mine_predicates(train), 'S': mine_logistic(train), 'T_lmax': lmax}
        offline = {}
        for name in ('D', 'E', 'S', 'T'):
            mech = M.get(name); rm = lost = tot_n = tot_p = 0; tpos = []; tneg = []; tc = time.perf_counter(); nev = 0
            for t in test:
                for f in t['pos']:
                    b = useless(mech, name, f, t['target_kind'], lmax, reach); lost += b; tot_p += 1; nev += 1
                    tpos.append(-sigmoid(mech['w'], f) if name == 'S' else float(b))
                for f in t['neg']:
                    b = useless(mech, name, f, t['target_kind'], lmax, reach); rm += b; tot_n += 1; nev += 1
                    tneg.append(-sigmoid(mech['w'], f) if name == 'S' else float(b))
            per = (time.perf_counter() - tc) / max(1, nev)
            # higher "uselessness" score should go with negatives: AUC of usefulness = P(score_pos < score_neg)
            offline[name] = {'negatives_removed': round(rm / max(1, tot_n), 3), 'positives_lost': round(lost / max(1, tot_p), 4),
                             'tasks_losing_a_positive': sum(any(useless(mech, name, f, t['target_kind'], lmax, reach) for f in t['pos']) for t in test),
                             'auc_useful': auc([-x for x in tpos], [-x for x in tneg]), 'seconds_per_candidate': round(per * 1e6, 2)}
    # live end-to-end on fresh seeds
    fresh = [dict(t, id=f's{sd}:{t["id"]}') for sd in (4, 5, 6) for t in sum(ca2_diag.generate(sd, 8, 40)[2:], [])]
    arms = ['plain'] + [f'{m}:{x}' for m in ('D', 'E', 'S', 'T') for x in ('hard', 'guide')]
    jobs = [(a, t, M, T) for a in arms for t in fresh]; random.Random(4).shuffle(jobs)
    with Pool(W) as p: rows = p.map(live_job, jobs, chunksize=1)
    live = {a: {'valid': sum(r['valid'] for r in rows if r['arm'] == a), 'solved': sum(r['solved'] for r in rows if r['arm'] == a),
                'seconds': round(sum(r['seconds'] for r in rows if r['arm'] == a), 1), 'pred_seconds': round(sum(r['pred_seconds'] for r in rows if r['arm'] == a), 1)}
            for a in arms}
    plain_ok = {r['task'] for r in rows if r['arm'] == 'plain' and r['valid']}
    for a in arms:
        ok = {r['task'] for r in rows if r['arm'] == a and r['valid']}
        live[a]['gained_vs_plain'] = len(ok - plain_ok); live[a]['lost_vs_plain'] = len(plain_ok - ok)
    res = {'status': 'development (OB1-0 diagnostic)', 'budget_trace': B, 'seconds_live': T, 'traced_tasks': len(tr), 'solved_traced': len(S),
           'train_tasks': len(train), 'test_tasks': len(test), 'certified_space': f'programs of at most {lmax} levels, substrate base+A3+higher',
           'mechanisms': {'D_cells': len(M['D']['useless_cells']), 'E_rules': M['E']['rules'], 'S_threshold': M['S']['threshold']},
           'offline_test': offline, 'live_fresh': live, 'wall': round(time.perf_counter() - t0, 1), 'live_rows': rows}
    out.write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('solved_traced', 'train_tasks', 'test_tasks', 'certified_space', 'mechanisms', 'offline_test', 'live_fresh')}, indent=1, default=str))


if __name__ == '__main__':
    main(sys.argv)
