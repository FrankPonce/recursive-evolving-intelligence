"""SEL-1 — selective activation of acquired witnesses (exnihilo/backward.Selective; 2026-12-02; dev diagnostic).

Same task sets, witness pool, forward tables (FastGuided 20k candidates) and operation budgets as SEL-0
(examples/sel0_selection.py), so SEL-0's PROG / RAND / ORACLE-SEL rows are reused per task; ALL and BASE are recomputed
here and must reproduce SEL-0 exactly (deterministic budgets) before any reuse is reported.

Policies (core engine exnihilo/backward.py; witnesses get ids = their slot key):
  ALL            Backward, every witness (current deployment)        BASE   Backward, first-generation only
  SEL1           Selective: passes (cheap+prior core -> all guarded -> all unguarded), image guard, failure memo,
                 cost/utility order
  SEL1-noguard / SEL1-nomemo / SEL1-noprog   ablations. The RECORDED SEL1-noprog rows (run 1) are one guarded pass with
                 guard + memo and NO unguarded fallback (backward.py before the SEL1-G change).
  SEL1-G         labelled follow-up after run 1 (`followup` command, rows_followup.json): one guarded pass with the full
                 budget, unguarded fallback only if the guarded search is exhausted (Selective progressive=False now)
Prior utility: solution-path rate per witness slot from SEL-0's training phase (NEWOP seed 778 + CA2 family 4;
disjoint from evaluation), i.e. what Genesis's utility records would hold after that experience.

Scaling (Astra: degradation as the archive grows): the pool is enlarged by +64 and +192 GENUINE witnesses that are
irrelevant or redundant here, installed only for the backward phase and verification (forward search identical):
  half  one-sided witnesses of synthetic binary number operators d_shK(a, b) = a + b + K (K >= 101), exact
  quarter inverse witnesses of synthetic list operators d_apK(x) = x + [K], exact
  quarter redundant copies of first-generation witnesses (same programs, new ids, no prior record)
Readouts: valid, budget-exhausted, mean operations, gained/lost vs ALL and vs BASE, mean active witnesses per pass,
passes run, selector wall time.

  python examples/sel1_selection.py run OUT [--workers 12]
  python examples/sel1_selection.py summary OUT
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import backward, pulsar  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop0_bidir as P0  # noqa: E402
import prop1b_discover as B1  # noqa: E402
import pulsar_ob1 as PO  # noqa: E402
import sel0_selection as S0  # noqa: E402

SEL0 = ROOT / 'results/sel0-2026-12-02/rows.json'
BUDGETS = (50_000, 200_000)
POLICIES = ['ALL', 'BASE', 'SEL1', 'SEL1-noguard', 'SEL1-nomemo', 'SEL1-noprog']
SCALE = (64, 192)


def ident(w, tag=''): return json.dumps([w['op'], w['form'], w['arg']]) + tag


def with_ids(ws, tag=''):
    return [dict(w, id=ident(w, tag)) for w in ws]


def _mk_sh(K):
    def f(a, b): B1._num(a, b); return a + b + K
    def w(z): B1._num(*z); return z[0] - z[1] - K
    return f, w


def _mk_ap(K):
    def f(x): return B1._lst(x) + [K]
    def w(y):
        if not isinstance(y, list) or not y or y[-1] != K: raise ValueError('outside image')
        return y[:-1]
    return f, w


def scale_ops(n):
    """+n genuine irrelevant/redundant witnesses: n/4 binary number ops (2 one-sided witnesses each = n/2),
    n/4 list ops (1 inverse each); the remaining n/4 are redundant copies (see redundant())."""
    ops = {}; ws = []
    for i in range(n // 4):
        K = 101 + i; name = f'd_sh{K}'; f, w = _mk_sh(K)
        ops[name] = (('number', 'number'), 'number', f)
        for j in (0, 1):
            ws.append({'op': name, 'ins': ('number', 'number'), 'out': 'number', 'form': 'one-sided', 'arg': j, 'program': w, 'id': f'{name}:{j}'})
    for i in range(n // 4):
        K = 101 + i; name = f'd_ap{K}'; f, w = _mk_ap(K)
        ops[name] = (('list',), 'list', f)
        ws.append({'op': name, 'ins': ('list',), 'out': 'list', 'form': 'inverse', 'arg': 0, 'program': w, 'id': f'{name}:inv'})
    return ops, ws


def redundant(base, n):
    return [dict(base[i % len(base)], id=ident(base[i % len(base)], f'#copy{i}')) for i in range(n)]


def priors():
    D = json.loads(SEL0.read_text(encoding='utf-8')); tr = [r for r in D['train'] if r['policy'] == 'TRAIN']
    n = max(1, sum(r['valid'] for r in tr)); cnt = {}
    for r in tr:
        if r['valid']:
            for k in r['on_path']: cnt[k] = cnt.get(k, 0) + 1
    return {k: c / n for k, c in cnt.items()}


def run_one(tab, nums, lists, ys, W, O, pol, prior):
    t0 = time.perf_counter()
    if pol in ('ALL', 'BASE'): E = backward.Backward(tab, nums, lists, W, ops=O)
    else:
        E = backward.Selective(tab, nums, lists, W, ops=O, prior=prior, guard=pol != 'SEL1-noguard', memo=pol != 'SEL1-nomemo',
                               progressive=pol not in ('SEL1-noprog', 'SEL1-G'))
    (cand, path), how = E.run(ys, 3)
    return cand, how, E.ops, round(time.perf_counter() - t0, 3), getattr(E, 'passes_run', 1), getattr(E, 'active_counts', [len(W)])


def job(a):
    task, C, prior = a; pulsar.profile('accelerated')
    with installed(A3), installed(B1.NEW_OPS), higher_installed(HIGHER_OPS):
        base, new = S0.pools(); base = with_ids(base); new = with_ids(new); allw = base + new
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); res = e.go(cands=C)
        b = {'task': task['id'], 'set': task['set']}
        if res['found'] is not None: return [dict(b, policy='FORWARD', valid=ca2_diag.fits(res['found'], task['hidden']))]
        tab, nums, lists = P0.build_table(e); rows = []
        for O in BUDGETS:
            for pol in POLICIES:
                W = base if pol == 'BASE' else allw
                cand, how, ops, wall, passes, act = run_one(tab, nums, lists, ys, W, O, pol, prior)
                vis = cand is not None and ca2_diag.fits(cand, task['cases'])
                rows.append(dict(b, policy=pol, budget=O, pool=len(W), valid=vis and ca2_diag.fits(cand, task['hidden']), visible=vis,
                                 end=how, ops=ops, wall=wall, passes=passes, active=act))
        for n in SCALE:
            sops, sws = scale_ops(n)
            W = allw + sws + redundant(base, n // 4)
            with installed(sops):
                for pol in ('ALL', 'SEL1'):
                    cand, how, ops, wall, passes, act = run_one(tab, nums, lists, ys, W, BUDGETS[-1], pol, prior)
                    vis = cand is not None and ca2_diag.fits(cand, task['cases'])
                    rows.append(dict(b, policy=f'{pol}+{n}', budget=BUDGETS[-1], pool=len(W), valid=vis and ca2_diag.fits(cand, task['hidden']),
                                     visible=vis, end=how, ops=ops, wall=wall, passes=passes, active=act))
        return rows


def job_followup(a):
    task, C, prior = a; pulsar.profile('accelerated')
    with installed(A3), installed(B1.NEW_OPS), higher_installed(HIGHER_OPS):
        base, new = S0.pools(); base = with_ids(base); new = with_ids(new); allw = base + new
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = PO.make_engine(True, xs, ys); e.aim(ys, 'plain'); res = e.go(cands=C)
        b = {'task': task['id'], 'set': task['set']}
        if res['found'] is not None: return []
        tab, nums, lists = P0.build_table(e); rows = []
        runs = [(O, 'SEL1-G', allw, None) for O in BUDGETS] + [(BUDGETS[-1], f'SEL1-G+{n}', None, n) for n in SCALE]
        for O, pol, W, n in runs:
            if n is not None:
                sops, sws = scale_ops(n); W = allw + sws + redundant(base, n // 4)
                ctx = installed(sops)
            else: ctx = installed({})
            with ctx:
                cand, how, ops, wall, passes, act = run_one(tab, nums, lists, ys, W, O, 'SEL1-G', prior)
                vis = cand is not None and ca2_diag.fits(cand, task['cases'])
                rows.append(dict(b, policy=pol, budget=O, pool=len(W), valid=vis and ca2_diag.fits(cand, task['hidden']), visible=vis,
                                 end=how, ops=ops, wall=wall, passes=passes, active=act))
        return rows


def followup(out, C, workers):
    d = Path(out); prior = priors()
    ev = S0.tasks_newop(777, 12) + S0.tasks_ca2((1, 2, 3)); random.Random(5).shuffle(ev)
    with Pool(workers, initializer=B1.warm, initargs=(True,)) as p:
        rows = [r for rr in p.imap_unordered(job_followup, [(t, C, prior) for t in ev], chunksize=1) for r in rr]
    (d / 'rows_followup.json').write_text(json.dumps({'meta': {'policy': 'SEL1-G', 'labelled_followup': True,
        'stamp': pulsar.stamp(budget={'forward_cands': C, 'backward_ops': list(BUDGETS)})}, 'rows': rows}, indent=1), encoding='utf-8')
    return summary(out)


def run(out, C, workers):
    d = Path(out); d.mkdir(parents=True, exist_ok=True); t0 = time.perf_counter()
    prior = priors()
    ev = S0.tasks_newop(777, 12) + S0.tasks_ca2((1, 2, 3)); random.Random(5).shuffle(ev)
    load0 = B1.machine_load()
    with Pool(workers, initializer=B1.warm, initargs=(True,)) as p:
        rows = [r for rr in p.imap_unordered(job, [(t, C, prior) for t in ev], chunksize=1) for r in rr]
    meta = {'cands': C, 'budgets': BUDGETS, 'workers': workers, 'eval_tasks': len(ev), 'prior': prior, 'scale': SCALE,
            'wall': round(time.perf_counter() - t0, 1), 'cpu_load_percent_start_end': [load0, B1.machine_load()],
            'stamp': pulsar.stamp(budget={'forward_cands': C, 'backward_ops': list(BUDGETS)})}
    (d / 'rows.json').write_text(json.dumps({'meta': meta, 'rows': rows}, indent=1), encoding='utf-8')
    return summary(out)


def summary(out):
    D = json.loads((Path(out) / 'rows.json').read_text(encoding='utf-8')); rows = D['rows']
    fu = Path(out) / 'rows_followup.json'
    if fu.exists(): rows = rows + json.loads(fu.read_text(encoding='utf-8'))['rows']
    s0 = json.loads(SEL0.read_text(encoding='utf-8'))['rows']
    s0by = {(r['task'], r['policy'], r.get('budget')): r for r in s0}
    # determinism check: ALL and BASE must reproduce SEL-0 task by task
    mism = sum(1 for r in rows if r['policy'] in ('ALL', 'BASE') and s0by.get((r['task'], r['policy'], r['budget']), {}).get('valid') != r['valid'])
    res = {'meta': {k: v for k, v in D['meta'].items() if k not in ('stamp', 'prior')}, 'determinism_mismatches_vs_SEL0': mism}
    for st in ('NEWOP', 'CA2'):
        R = [r for r in rows if r['set'] == st]; fv = sum(r['valid'] for r in R if r['policy'] == 'FORWARD')
        S = {'tasks': len({r['task'] for r in R}), 'forward_valid': fv}
        for O in BUDGETS:
            by = {}
            for r in R:
                if r.get('budget') == O: by.setdefault(r['task'], {})[r['policy']] = r
            pols = POLICIES + ['SEL1-G'] + ([f'{p}+{n}' for n in SCALE for p in ('ALL', 'SEL1', 'SEL1-G')] if O == BUDGETS[-1] else [])
            T = {}
            for p in pols:
                V = [v[p] for v in by.values() if p in v]
                T[p] = {'valid_total': fv + sum(r['valid'] for r in V), 'budget_exhausted': sum(r['end'] == 'budget' for r in V),
                        'mean_ops': round(sum(r['ops'] for r in V) / max(1, len(V))), 'mean_wall_s': round(sum(r['wall'] for r in V) / max(1, len(V)), 3),
                        'pool': V[0]['pool'] if V else None,
                        'gained_vs_ALL': sum(v[p]['valid'] and not v['ALL']['valid'] for v in by.values() if p in v),
                        'lost_vs_ALL': sum(v['ALL']['valid'] and not v[p]['valid'] for v in by.values() if p in v),
                        'lost_vs_BASE': sum(v['BASE']['valid'] and not v[p]['valid'] for v in by.values() if p in v)}
            for p in ('PROG', 'RAND', 'ORACLE-SEL'):  # reused from SEL-0 (same tables and budgets)
                V = [s0by[(t, p, O)] for t in by if (t, p, O) in s0by]
                T[p + ' (SEL-0)'] = {'valid_total': fv + sum(r['valid'] for r in V), 'budget_exhausted': sum(r['end'] == 'budget' for r in V)}
            S[f'O={O}'] = T
        res[st] = S
    (Path(out) / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1)); return res


def main(argv):
    opt = lambda k, dflt: argv[argv.index(k) + 1] if k in argv else dflt
    if argv[1] == 'summary': return summary(argv[2])
    if argv[1] == 'followup': return followup(argv[2], int(opt('--cands', 20000)), int(opt('--workers', 12)))
    run(argv[2], int(opt('--cands', 20000)), int(opt('--workers', 12)))


if __name__ == '__main__':
    main(sys.argv)
