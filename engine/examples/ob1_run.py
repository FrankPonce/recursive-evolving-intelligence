"""OB1 (development) — OUROBOROS with repaired controls (docs/OUROBOROS.md v2 + Astra's OB1-0 review).

Acquisition (all charged; CPU seconds reported):
  Genesis traces   CA2 seeds 1-3 solved tasks (examples/ob1_diag.trace_job)
  Cosmos traces    Cosmos EXPLORES: it generates its own synthetic tasks (random well-typed programs of the CA2 size
                   range, never the evaluation generator's concepts) and traces Genesis's search on them
Mechanisms (same feature set and the same predicate-synthesis machinery wherever stated):
  D     Genesis frequency self-mining (operator x output-kind cells with no training positive)
  D+    Genesis self-mining with the SAME predicate synthesis as E, on Genesis traces only (attribution control)
  E     predicate synthesis on Genesis + Cosmos-exploration traces (the OUROBOROS arm)
  S     logistic classifier on the same features and data as E; threshold chosen on TRAINING data to match E's
        training deferral rate (repaired calibration)
  B2    certified pruning, bounded: type reachability within the declared space (<= Lmax levels; this substrate)
Execution (examples/ob1_engine.py): every learned mechanism runs as GUIDANCE with a persistent deferred frontier and
exact catch-up (no restart, completeness tested); predicates whose atoms are structural (operator, level) are checked
BEFORE execution. E is also run as hard pruning (diagnostic only). B2 is hard (certified within its bounds).
Evaluation: fresh CA2 seeds 4..13 = 10 independent concept families (the statistical unit), 24 tasks each; plain is
run three times (repeat variability). Budgets: wall seconds (primary) and a fixed number of executed candidates.

  python examples/ob1_run.py run OUT.json [--seconds 10] [--cands 60000] [--workers 18] [--explore 120]
"""
import json
import random
import sys
import time
import zlib
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import dump, kind, execute  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.memory import sham_program  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import ob1_diag as O  # noqa: E402
import ob1_engine as G  # noqa: E402

FAMS = list(range(14, 24))  # never used before (Codex: seeds 4-6 had supplied OB1-0 live evidence)


def cosmos_tasks(n, seed=777):
    """Cosmos exploration: synthetic tasks from random well-typed programs (not the evaluation concepts)."""
    rng = random.Random(seed); probe = ca2_diag.inputs(random.Random(seed + 1), 12); out = []
    with installed(A3), higher_installed(HIGHER_OPS):
        while len(out) < n:
            p = sham_program(rng, 'list', rng.choice([3, 4, 5, 6]))
            if p is None or not ca2_diag.behaves(p, probe): continue
            t = ca2_diag.make_task(f'cx{len(out)}', p, rng)
            if t: out.append(t)
    return out


def timed_trace(a):
    t0 = time.process_time(); r = O.trace_job(a); r['cpu'] = time.process_time() - t0; return r


def s_vec(S, f):
    """S sees the same information as the predicate miner: the numeric features (standardized), output kind and
    root operator (one-hot), Codex review."""
    x = [(float(f[k]) - m) / sd for k, m, sd in zip(O.NUM, S['mu'], S['sd'])]
    return [1.0] + x + [float(f['kind'] == k) for k in O.KINDS] + [float(f['op'] == o) for o in S['ops']]


def s_score(S, f):
    return sum(a * b for a, b in zip(S['w'], s_vec(S, f)))  # linear score (no sigmoid clipping)


def fit_s(data, epochs=4, lr=0.02):
    import math
    rows = [(f, 1) for t in data for f in t['pos']] + [(f, 0) for t in data for f in t['neg']]
    ops = sorted({f['op'] for f, _ in rows}); mu = [sum(float(f[k]) for f, _ in rows) / len(rows) for k in O.NUM]
    sd = [max(1e-9, (sum((float(f[k]) - m) ** 2 for f, _ in rows) / len(rows)) ** 0.5) for k, m in zip(O.NUM, mu)]
    S = {'ops': ops, 'mu': mu, 'sd': sd}; S['w'] = [0.0] * len(s_vec(dict(S, w=[]), rows[0][0]))
    rng = random.Random(1); X = [(s_vec(S, f), y) for f, y in rows]
    for _ in range(epochs):
        rng.shuffle(X)
        for x, y in X:
            z = sum(a * b for a, b in zip(S['w'], x)); p = 1 / (1 + math.exp(-max(-30, min(30, z))))
            S['w'] = [a - lr * (p - y) * b for a, b in zip(S['w'], x)]
    return S


def split_rules(rules):
    pre = [r for r in rules if all(a[0] in ('op', 'level') for a in r)]; post = [r for r in rules if r not in pre]
    return pre, post


def hooks(name, M, xs, ys, reach, lmax):
    kt = kind(ys[0])
    featfn = lambda q, out, lvl: O.feats(q, out, xs, ys, lvl)
    if name == 'D':
        cells = {tuple(c) for c in M['D']['useless_cells']}
        return None, (lambda f: (f['op'], f['kind']) in cells), featfn
    if name in ('D+', 'E'):
        pre, post = split_rules(M[name]['rules'])
        prefn = (lambda q, lvl: any(all((q[0] == a[2]) if a[0] == 'op' else O.holds(tuple(a), {'level': lvl}) for a in r) for r in pre)) if pre else None
        postfn = (lambda f: any(all(O.holds(tuple(a), f) for a in r) for r in post)) if post else None
        return prefn, postfn, featfn
    if name == 'S': return None, (lambda f: s_score(M['S'], f) <= M['S']['threshold']), featfn
    if name == 'B2': return None, (lambda f: f['level'] <= lmax and O.useless(None, 'T', f, kt, lmax, reach)), featfn  # only inside the certified space
    return None, None, featfn


def live_job(a):
    arm, task, M, budget = a
    with installed(A3), higher_installed(HIGHER_OPS):
        xs, ys = O._xy(task); reach = O.type_reach(); name = arm.split(':')[0]
        mode = 'plain' if name.startswith('plain') else ('hard' if arm.endswith(':hard') or name == 'B2' else 'guide')
        pre, post, featfn = hooks(name, M, xs, ys, reach, M['lmax'])
        e = G.Guided({'t': {'train': xs, 'probe': xs}}); e.aim(ys, mode, pre=pre, post=post, featfn=featfn, share=0.5)
        res = e.go(seconds=budget[1]) if budget[0] == 'wall' else e.go(cands=budget[1], seconds=budget[2])  # wall safety cap: pre-execution deferrals do not count as executed candidates
        prog = res['found']; ok = prog is not None and ca2_diag.fits(prog, task['hidden'])
    res.pop('found'); return dict(res, arm=arm, task=task['id'], family=task['family'], budget=budget[0], solved=prog is not None, valid=ok)


def mine_all(gen_tr, cos_tr):
    with installed(A3), higher_installed(HIGHER_OPS):
        gS = [t for t in gen_tr if t['solved']]; cS = [t for t in cos_tr if t['solved']]; t0 = time.process_time()
        M = {'D': O.mine_freq(gS), 'D+': O.mine_predicates(gS), 'E': O.mine_predicates(gS + cS)}
        data = gS + cS; S = fit_s(data)
        # repaired calibration: unweighted scores, threshold rate-matched on TRAINING data to E's deferral rate
        negs = [f for t in data for f in t['neg']]; poss = [f for t in data for f in t['pos']]
        e_rate = sum(any(all(O.holds(tuple(x), f) for x in r) for r in M['E']['rules']) for f in negs + poss) / max(1, len(negs + poss))
        sc = sorted(s_score(S, f) for f in negs + poss); S['threshold'] = sc[max(0, min(len(sc) - 1, int(e_rate * len(sc)) - 1))]
        S['train_defer_rate'] = sum(s_score(S, f) <= S['threshold'] for f in negs + poss) / max(1, len(negs + poss))
        S['train_positive_loss'] = sum(s_score(S, f) <= S['threshold'] for f in poss) / max(1, len(poss)); M['S'] = S
        M['lmax'] = max(t['level'] for t in gS); M['mining_cpu'] = round(time.process_time() - t0, 1); M['e_train_rate'] = round(e_rate, 3)
    return M


def main(argv):
    out = Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    T = float(opt('--seconds', 10)); C = int(opt('--cands', 60000)); W = int(opt('--workers', 18)); NX = int(opt('--explore', 120)); B = float(opt('--trace-budget', 60))
    t0 = time.perf_counter()
    gen_tasks = [dict(t, id=f's{sd}:{t["id"]}') for sd in (1, 2, 3) for t in sum(ca2_diag.generate(sd, 8, 40)[2:], [])]
    cx = cosmos_tasks(NX)
    with Pool(W) as p:
        gen_tr = p.map(timed_trace, [(t, B) for t in gen_tasks], chunksize=1)
        cos_tr = p.map(timed_trace, [(t, B) for t in cx], chunksize=1)
    M = mine_all(gen_tr, cos_tr)
    acq = {'genesis_trace_cpu': round(sum(t['cpu'] for t in gen_tr), 1), 'cosmos_explore_cpu': round(sum(t['cpu'] for t in cos_tr), 1),
           'genesis_solved': sum(t['solved'] for t in gen_tr), 'cosmos_solved': sum(t['solved'] for t in cos_tr), 'mining_cpu': M['mining_cpu']}
    fresh = []
    for sd in FAMS:
        _, _, rel, unr = ca2_diag.generate(sd, 8, 12); fresh += [dict(t, id=f's{sd}:{t["id"]}', family=sd) for t in rel + unr]
    arms = ['plain1', 'plain2', 'plain3', 'D', 'D+', 'E', 'S', 'B2', 'E:hard']
    jobs = [(a, t, M, b) for a in arms for t in fresh for b in (('wall', T), ('cands', C, 3 * T))]
    random.Random(2027).shuffle(jobs)
    with Pool(W) as p: rows = p.map(live_job, jobs, chunksize=1)
    summ = {}
    for b in ('wall', 'cands'):
        for a in arms:
            R = [r for r in rows if r['arm'] == a and r['budget'] == b]
            summ[f'{b}:{a}'] = {'valid': sum(r['valid'] for r in R), 'per_family': [sum(r['valid'] for r in R if r['family'] == f) for f in FAMS],
                                'wall': round(sum(r['wall'] for r in R), 1), 'cpu': round(sum(r['cpu'] for r in R), 1),
                                'pred_seconds': round(sum(r['pred_seconds'] for r in R), 1), 'executed': sum(r['executed'] for r in R),
                                'pre_deferred': sum(r['pre_deferred'] for r in R), 'post_deferred': sum(r['post_deferred'] for r in R),
                                'released': sum(r['released_at'] is not None for r in R)}
    def paired(b, x, y):
        d = [p - q for p, q in zip(summ[f'{b}:{x}']['per_family'], summ[f'{b}:{y}']['per_family'])]
        rng = random.Random(0); ms = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(10000))
        return {'mean_per_family': round(sum(d) / len(d), 2), 'ci95': [round(ms[250], 2), round(ms[9750], 2)], 'better': sum(v > 0 for v in d), 'worse': sum(v < 0 for v in d)}
    pairs = {}
    for b in ('wall', 'cands'):
        for x, y in (('plain2', 'plain1'), ('plain3', 'plain1'), ('D', 'plain1'), ('D+', 'plain1'), ('E', 'plain1'), ('S', 'plain1'),
                     ('B2', 'plain1'), ('E:hard', 'plain1'), ('E', 'D+'), ('E', 'D'), ('E', 'S'), ('D+', 'D')):
            pairs[f'{b}:{x}-{y}'] = paired(b, x, y)
    res = {'status': 'development (OB1 with repaired controls)', 'families': FAMS, 'tasks': len(fresh), 'seconds': T, 'cands': C,
           'acquisition': acq, 'mechanisms': {k: M[k] for k in ('D+', 'E')} | {'D_cells': len(M['D']['useless_cells']), 'S_threshold': M['S']['threshold'],
           'S_train_positive_loss': M['S']['train_positive_loss'], 'S_train_defer_rate': M['S']['train_defer_rate'], 'E_train_rate': M['e_train_rate'], 'lmax': M['lmax']},
           'summary': summ, 'paired': pairs, 'wall': round(time.perf_counter() - t0, 1), 'rows': rows}
    out.write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('acquisition', 'mechanisms')}, indent=1, default=str))
    for k, v in summ.items(): print(k, {x: v[x] for x in ('valid', 'per_family', 'wall', 'pred_seconds', 'executed', 'released')})
    for k, v in pairs.items(): print(k, v)


if __name__ == '__main__':
    main(sys.argv)
