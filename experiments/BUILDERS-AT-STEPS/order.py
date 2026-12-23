"""BUILDERS-AT-STEPS measurement 2: the pairs in one fixed order, no reference. PLAN.md has every rule.

    python order.py OUT.json --tasks failed_blind.jsonl [--workers N]        (Verda; made-up tasks: add --made-up)

Totals only, also on errors. Refuses a task file with anything besides cases and hidden.
"""
import argparse
import collections
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steps as P  # noqa: E402
from steps import D, W, const1, cosmos, dump, size, solver  # noqa: E402,F401

BUDGET, MARKS, PAIR = 5.0, (1.2, 2.0, 5.0), 0.1             # reference seconds: per task, reported at, per pair


def relation(u, v):
    """The free check: how a builder could turn u into v, or None. 'same' lengths, 'shorter' by 1 or by 2 everywhere, 'kept' items, 'number'."""
    if P.all_ints(v):
        seen = {}
        return 'number' if all(seen.setdefault(tuple(a), b) == b for a, b in zip(u, v)) else None
    d = {len(a) - len(b) for a, b in zip(u, v)}
    if d == {0}: return 'same'
    if d in ({1}, {2}): return 'shorter'
    if min(d) < 0: return None
    label = {}
    for a, b in zip(u, v):
        ks = D.subseq_labels(a, b)
        if ks is None or any(label.setdefault(x, k) != k for x, k in zip(a, ks)): return None
    return 'kept'


def bodies(st, u, v, kind, deadline):
    """The direct builders on one pair, cheapest first: const's solved forms, deduce's map and filter bodies, induction."""
    step = {'cases': [{'input': a, 'output': b} for a, b in zip(u, v)]}
    for h in P.finite(const1.hypotheses(step, list(P.IDENT), u, const1.domain(step), collections.defaultdict(int))): yield h[-1]
    if P.all_lists(v):
        if kind != 'answer': yield from P.finite(D.candidates_for(u, v, deadline))
        if D.INDUCE is not None: yield from P.finite(D.INDUCE.cores(u, v, deadline, 0))


def pairs(st):
    """(goal, leaf to build, {leaf: known program}, u, program of u) by total size, then goal size, goal text, program of u."""
    goals = []
    for g in P.inverse_goals(st.ys):
        st.meter.charge('witness_ops')
        known = {i: st.tab[dump(l)] for i, l in enumerate(g.leaves) if dump(l) in st.tab}
        need = [i for i in range(len(g.leaves)) if i not in known]
        if len(need) == 1: goals.append((g.size + sum(size(q) for q in known.values()), g.text, dump(g.leaves), g, need[0], known))
    for g, q in P.rest_goals(st.lists, st.ys):
        st.meter.charge('witness_ops', len(P.REST))
        if dump(g.leaves[0]) not in st.tab: goals.append((g.size, g.text, dump(q), g, 0, {1: q}))
    goals.sort(key=lambda t: t[:3]); seen = set()
    kept = []
    for n, _, _, g, i, known in goals:                         # one goal per value to build: the smallest
        k = dump(g.leaves[i])
        if k not in seen: seen.add(k); kept.append((n, g, i, known))
    by = collections.defaultdict(list)
    for vals, q in st.lists: by[size(q)].append((vals, q))
    top = max((n for n, *_ in kept), default=0) + max(by)
    for total in range(top + 1):
        for n, g, i, known in kept:
            for vals, q in by.get(total - n, ()): yield g, i, known, vals, q


def stage(st):
    """(right, wrong, units when found or None, pairs seen, pairs left by the check, pairs handed to builders until the end)"""
    m = st.meter; u0 = m.units(); end = u0 + round(BUDGET * W.SCALE); n = collections.Counter(); found = None
    m.limit = end
    try:
        for g, i, known, u, q in pairs(st):
            n['seen'] += 1; m.charge('witness_ops'); v = g.leaves[i]; ku = dump(u)
            if g.kind == 'answer' and ku in st.near: n["today's reach"] += 1; continue
            if u == v or relation(u, v) is None: continue
            n['tried'] += 1; m.limit = min(end, m.units() + round(PAIR * W.SCALE))
            try:
                with P.clean_ops(), P.own_allowance(), solver.ab_ctx():
                    for p in bodies(st, u, v, g.kind, D.time.perf_counter() + PAIR):
                        got = P.D.run(p, u)
                        if got is None or dump(got) != dump(v): continue
                        found = (g, i, known, q, p); break
            except W.WorkExhausted: n['pairs cut at the cap'] += 1
            m.limit = end
            if found: break
            if m.units() >= end: break
    except W.WorkExhausted: pass
    m.limit = None; spent = m.units() - u0
    if found is None or spent > round(BUDGET * W.SCALE): return dict(n, spent=spent)
    g, i, known, q, p = found
    if not P.outcome(st, q, {i: (p, None)}, g, known, st.xs, st.ys): return dict(n, spent=spent, broken=1)
    return dict(n, spent=spent, found=spent, right=P.outcome(st, q, {i: (p, None)}, g, known, st.hx, st.hy), goal=g.kind)


_R = {}


def init():
    """Inside the guarded call: a fault here is counted, it does not make the pool start workers forever."""
    _R['rei'] = P.ready(); _R['lang'] = solver.language(); _R['lang'].__enter__(); P.assert_language(_R['rei'])


def one(task):
    """Counts of one task; never leaves the process pool except as numbers."""
    try:
        with P.silent():
            if 'rei' not in _R: init()
            rei = _R['rei']; P.assert_language(rei); m = W.Meter()
            with W.work_mode(m), rei.exam(): r = rei.solve({'cases': task['cases']}, P.SECONDS)
            if r.get('program') is not None: return {'default finds a program': 1}
            r = P.at_bidir_end(rei, task, stage)
            return r if r is not None else {'not reached': 1}
    except BaseException as e:  # noqa: BLE001
        return {'error': P.error_name(e)}


def total(rows, wall):
    f = [r for r in rows if 'found' in r]; out = {'tasks': len(rows), 'wall_s': wall, 'errors': dict(collections.Counter(r['error'] for r in rows if 'error' in r))}
    for k in ('default finds a program', 'not reached', 'broken'): out[k] = sum(r.get(k, 0) for r in rows)
    for s in MARKS:
        z = [r['right'] for r in f if r['found'] <= round(s * W.SCALE)]; out[f'at {s} s'] = {'right': sum(z), 'wrong': len(z) - sum(z), 'net': 3 * sum(z) - 2 * len(z)}
    out['goal kind of the right ones at 5 s'] = dict(collections.Counter(r['goal'] for r in f if r['right']))
    for k in ('seen', "today's reach", 'tried', 'pairs cut at the cap'):
        v = sorted(r.get(k, 0) for r in rows if 'spent' in r); out[f'pairs per task, {k}'] = {'median': v[len(v) // 2], 'largest': v[-1], 'sum': sum(v)} if v else None
    ends = [r['spent'] for r in rows if 'spent' in r and 'found' not in r]; out['ended with nothing left to try'] = sum(e < round(BUDGET * W.SCALE) for e in ends)
    return out


def verdict(res):
    """A lost task could have added 1 right or 1 wrong (-2): the gate is decided only if neither changes it."""
    net = res['at 5.0 s']['net']; lost = sum(res['errors'].values()) + sum(res[k] for k in ('default finds a program', 'not reached', 'broken'))
    word = 'passed' if net - 2 * lost >= 20 else 'FAILED' if net + lost < 20 else 'NOT DECIDED (tasks lost to faults)'
    return f'gate 2 {word}: net {net}, 20 needed, {lost} tasks lost'


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tasks', required=True); ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--made-up', action='store_true'); a = ap.parse_args(argv); t0 = time.time()
    tasks = [json.loads(l) for l in Path(a.tasks).read_text(encoding='utf-8').splitlines() if l.strip()]
    if any(set(t) != {'cases', 'hidden'} for t in tasks): sys.exit('refused: the task file holds more than cases and hidden')
    if not a.made_up and len(tasks) != P.N_NONE: sys.exit(f'integrity: {len(tasks)} tasks, the plan says {P.N_NONE}')
    with mp.get_context('spawn').Pool(a.workers) as pool:
        rows = []
        for r in pool.imap(one, tasks, chunksize=1):
            rows.append(r)
            if len(rows) % 50 == 0: print(f'{len(rows)} of {len(tasks)} tasks', flush=True)
    res = total(rows, round(time.time() - t0)); res['verdict'] = 'MADE UP' if a.made_up else verdict(res)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(res, indent=1)); return 0


if __name__ == '__main__':
    try: code = main()
    except Exception as e: code = f'stopped: {P.error_name(e)}'  # noqa: BLE001
    sys.exit(code)
