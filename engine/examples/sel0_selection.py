"""SEL-0 — capability-selection headroom (Astra, 2026-12-02; development diagnostic, cheap first).

Question. Knowledge has a branching cost (CA2, H28, PROP-1B: adding the second-generation witnesses raised
budget-exhausted tasks 4 -> 15). Before building any learned selector: how much would SELECTING which acquired
witnesses to deploy be worth, and do cheap fixed policies already capture it?

Witness pool (the organism after two acquisition rounds): BASE = the 18 PROP-1A acquired witnesses (v2 archive) +
NEW = the second-generation witnesses COSMOS-equipped discovery certified in PROP-1B pilot 1 (best_new). Engine:
prop1_parity.Gen1Counted, unchanged (via prop1b_discover.TagGen); a policy only chooses which witnesses, in which
order, with which share of the operation budget. Deterministic budgets: forward FastGuided C candidates (one run and
one table per task, shared by every policy), backward O operations.

Task sets (both development data; neither is an independent confirmation):
  NEWOP  PROP-1B downstream generator f(P(x)) / f(P1(x), P2(x)) with the 11 new operators (seed 777, 12 per op) —
         tasks where NEW can matter
  CA2    CA2 dev families 1-3 (240 tasks) with the new operators installed but irrelevant — tests harm on a
         distribution where NEW is useless (the "mixed distribution" requirement)
Training data for the utility policy (disjoint): NEWOP seed 778 (4 per op) + CA2 dev family 4 (80 tasks).

Policies (fixed before running):
  BASE        only the 18 first-generation witnesses
  ALL         BASE + NEW, all active (current deployment)
  PROG        progressive: BASE with 50 % of O, then ALL with the remaining 50 % (manual, strong fixed policy)
  UTIL        only witnesses whose operator was a witness step of a valid solution on the training data (operator
              level, TagGen.steps; Genesis.adapt-like)
  UTIL-PROG   UTIL with 50 % of O, then ALL with the rest (dormant witnesses retained as fallback)
  RAND        random subset of ALL with |UTIL| witnesses (seed 0): control for "fewer witnesses"
  ORACLE-SEL  per task, ALL restricted to the witnesses whose operator is a witness step on the solution ALL finds
              with 10x O (TagGen.steps; operator level, so all forms of a used operator are kept: a slight superset);
              selection upper bound given this knowledge; uses the answer, diagnostic only
  ORACLE-W    BASE + hand-written correct witnesses for the new ops, ALL policy (knowledge ceiling; PROP-1B's ORACLE)
Readouts per task set and budget O in {50k, 200k}: valid (hidden cases), budget-exhausted, mean ops, gained/lost vs
ALL. Headroom for selection = ORACLE-SEL - ALL; captured by cheap policies = best fixed policy - ALL.
Decision rule (stated before running): if ORACLE-SEL - ALL <= 2 % of the task set at both budgets, selection has no
headroom here and no learned selector is built on this evidence.

  python examples/sel0_selection.py run OUT [--cands 20000] [--workers 6]
  python examples/sel0_selection.py summary OUT
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop0_bidir as P0  # noqa: E402
import prop1_parity as PP  # noqa: E402
import prop1b_discover as B1  # noqa: E402
import pulsar_ob1 as PO  # noqa: E402

PILOT = ROOT / 'results/prop1b-pilot1-2026-12-02/discovery.json'
BUDGETS = (50_000, 200_000)
POLICIES = ['BASE', 'ALL', 'PROG', 'UTIL', 'UTIL-PROG', 'RAND', 'ORACLE-SEL', 'ORACLE-W']


def key(w): return (w['op'], w['form'], w['arg'])


def pools():
    base = PP.cosmos_W(B1.WDIR, False)
    R = json.loads(PILOT.read_text(encoding='utf-8'))['rows']
    new = B1.as_gen1([w for w in B1.best_new(R, 'COSMOS') if w['class'] == 'certified'])
    return base, new


def tasks_newop(seed, n):
    return [dict(t, set='NEWOP', id=f'{seed}:{t["id"]}') for t in B1.gen_tasks(n, seed=seed)]


def tasks_ca2(families):
    out = []
    for sd in families:
        _, _, rel, unr = ca2_diag.generate(sd, 8, 40); out += [dict(t, set='CA2', id=f's{sd}:{t["id"]}') for t in rel + unr]
    return out


def run_policy(tab, nums, lists, ys, W, O, steps_too=False):
    B = B1.TagGen(tab, nums, lists, O, W); cand, how = B.run(ys, 3)
    return cand, how, B.ops, (B.steps(cand) if (steps_too and cand is not None) else None)


def job(a):
    task, C, util_keys, phase = a; pulsar.profile('accelerated')
    with installed(A3), installed(B1.NEW_OPS), higher_installed(HIGHER_OPS):
        base, new = pools(); allw = base + new
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); res = e.go(cands=C)
        b = {'task': task['id'], 'set': task['set']}
        if res['found'] is not None: return [dict(b, policy='FORWARD', valid=ca2_diag.fits(res['found'], task['hidden']))]
        tab, nums, lists = P0.build_table(e); rows = []
        if phase == 'train':  # on-path witness slots under ALL at the larger budget
            cand, how, ops, st = run_policy(tab, nums, lists, ys, allw, BUDGETS[-1], steps_too=True)
            ok = cand is not None and ca2_diag.fits(cand, task['cases']) and ca2_diag.fits(cand, task['hidden'])
            ops_on_path = set(st or []); used = sorted({json.dumps(key(w)) for w in allw if ok and w['op'] in ops_on_path})
            return [dict(b, policy='TRAIN', valid=ok, on_path=used)]
        uk = {tuple(json.loads(k)) for k in util_keys}
        util = [w for w in allw if key(w) in uk]
        rng = random.Random(0); rand = rng.sample(allw, min(len(util), len(allw)))
        orw = base + B1.oracle_W()
        for O in BUDGETS:
            big, _, _, bst = run_policy(tab, nums, lists, ys, allw, 10 * O, steps_too=True)
            osel = [w for w in allw if big is not None and w['op'] in set(bst or [])]
            for pol in POLICIES:
                t0 = time.perf_counter()
                if pol in ('PROG', 'UTIL-PROG'):
                    first = base if pol == 'PROG' else util
                    cand, how, ops1, _ = run_policy(tab, nums, lists, ys, first, O // 2)
                    ops = ops1
                    if cand is None or not ca2_diag.fits(cand, task['cases']):
                        cand, how, ops2, _ = run_policy(tab, nums, lists, ys, allw, O - min(ops1, O // 2)); ops += ops2
                else:
                    W = {'BASE': base, 'ALL': allw, 'UTIL': util, 'RAND': rand, 'ORACLE-SEL': osel, 'ORACLE-W': orw}[pol]
                    cand, how, ops, _ = run_policy(tab, nums, lists, ys, W, O)
                vis = cand is not None and ca2_diag.fits(cand, task['cases'])
                rows.append(dict(b, policy=pol, budget=O, valid=vis and ca2_diag.fits(cand, task['hidden']), visible=vis, end=how, ops=ops,
                                 n_witnesses=len(util) if pol == 'UTIL' else None, wall=round(time.perf_counter() - t0, 3)))
        return rows


def run(out, C, workers):
    d = Path(out); d.mkdir(parents=True, exist_ok=True); t0 = time.perf_counter()
    train = tasks_newop(778, 4) + tasks_ca2((4,))
    with Pool(workers, initializer=B1.warm, initargs=(True,)) as p:
        tr = [r for rr in p.imap_unordered(job, [(t, C, [], 'train') for t in train], chunksize=1) for r in rr]
    util_keys = sorted({k for r in tr if r['policy'] == 'TRAIN' and r['valid'] for k in r['on_path']})
    ev = tasks_newop(777, 12) + tasks_ca2((1, 2, 3)); random.Random(5).shuffle(ev)
    with Pool(workers, initializer=B1.warm, initargs=(True,)) as p:
        rows = [r for rr in p.imap_unordered(job, [(t, C, util_keys, 'eval') for t in ev], chunksize=1) for r in rr]
    base, new = None, None
    with installed(A3), installed(B1.NEW_OPS), higher_installed(HIGHER_OPS):
        base, new = pools()
    meta = {'cands': C, 'budgets': BUDGETS, 'workers': workers, 'train_tasks': len(train), 'eval_tasks': len(ev),
            'pool': {'base': len(base), 'new': len(new)}, 'util_keys': util_keys, 'wall': round(time.perf_counter() - t0, 1),
            'cpu_load_percent_start_end': [B1.machine_load(), None], 'stamp': pulsar.stamp(budget={'forward_cands': C, 'backward_ops': list(BUDGETS)})}
    meta['cpu_load_percent_start_end'][1] = B1.machine_load()
    (d / 'rows.json').write_text(json.dumps({'meta': meta, 'train': tr, 'rows': rows}, indent=1), encoding='utf-8')
    return summary(out)


def summary(out):
    D = json.loads((Path(out) / 'rows.json').read_text(encoding='utf-8')); rows = D['rows']; res = {'meta': {k: v for k, v in D['meta'].items() if k != 'stamp'}}
    for st in ('NEWOP', 'CA2'):
        R = [r for r in rows if r['set'] == st]; fwd = [r for r in R if r['policy'] == 'FORWARD']
        n_tasks = len({r['task'] for r in R}); fv = sum(r['valid'] for r in fwd)
        S = {'tasks': n_tasks, 'forward_valid': fv}
        for O in BUDGETS:
            by = {}
            for r in R:
                if r.get('budget') == O: by.setdefault(r['task'], {})[r['policy']] = r
            T = {}
            for pol in POLICIES:
                V = [v[pol] for v in by.values()]
                T[pol] = {'valid_total': fv + sum(r['valid'] for r in V), 'budget_exhausted': sum(r['end'] == 'budget' for r in V),
                          'mean_ops': round(sum(r['ops'] for r in V) / max(1, len(V))),
                          'gained_vs_ALL': sum(v[pol]['valid'] and not v['ALL']['valid'] for v in by.values()),
                          'lost_vs_ALL': sum(v['ALL']['valid'] and not v[pol]['valid'] for v in by.values())}
            fixed = max(T[p]['valid_total'] for p in ('BASE', 'PROG', 'UTIL', 'UTIL-PROG'))
            T['_headroom'] = {'ORACLE-SEL_minus_ALL': T['ORACLE-SEL']['valid_total'] - T['ALL']['valid_total'],
                              'best_fixed_minus_ALL': fixed - T['ALL']['valid_total'],
                              'decision_threshold_2pct': round(0.02 * n_tasks, 1)}
            S[f'O={O}'] = T
        res[st] = S
    (Path(out) / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1)); return res


def main(argv):
    opt = lambda k, dflt: argv[argv.index(k) + 1] if k in argv else dflt
    if argv[1] == 'summary': return summary(argv[2])
    run(argv[2], int(opt('--cands', 20000)), int(opt('--workers', 6)))


if __name__ == '__main__':
    main(sys.argv)
