"""DreamCoder-lite (DEVELOPMENT): wake / abstraction-sleep / grammar-fit cycles on the CA2 generated families.

Borrowed from DreamCoder (Ellis et al., 2021, arXiv:2006.08381): the learner improves BOTH its library and a grammar
that says how likely each production is, so knowledge can make search narrower, not only wider.
  wake        solve the training tasks still unsolved, with the current library and grammar (enumeration by cost)
  abstraction compress all solutions so far: subtrees recurring in >= 2 solutions (Stitch-like utility) -> macros
  grammar     price every production (base operator or macro) by its frequency in the solutions: frequent = 1 level,
              medium = 2, rare or unused = 3 (still reachable, never forbidden)
Recognition (task-conditioned grammar) and dreaming are later steps. All acquisition time is measured and reported; it is
NOT inside the per-task evaluation budget (amortised over tasks, like H28's discovered seed); the evaluation compares at
equal per-task wall-clock.

Arms on related and unrelated families (same generator as CA2): empty; grammar-only (learned operator prices, no
macros); dc (macros + prices); dc-portfolio (65 % empty, then 35 % dc); oracle (hidden concepts as cost-1 macros).

  python examples/dreamcoder_lite.py run OUT.json [--seconds 10] [--rounds 3] [--workers 6] [--tasks 40] [--seed 1]
"""
import json
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump, contains_memory, substitute, IDENT, OPS  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import libenum  # noqa: E402
from seed_eval import ERR  # noqa: E402
from ca2_diag import generate, compress, fits  # noqa: E402


def solve(task, macros, op_cost, seconds):
    xs = [c['input'] for c in task['cases']]
    e = libenum.Enumerator({'t': {'train': xs, 'probe': xs}}, macros); e.op_cost = dict(op_cost); e.run(0.0)
    e.run(seconds)
    for t in e.trials:
        if fits(t['program'], task['cases']): return t['program']
    return None


def _apply(f, p):
    return [f[1], p] if f[0] == 'op' else substitute(f[1], p)


def discover_inverses(macros, n_probe=40, seed=0):
    """Computational-law discovery (Astra): find pairs (f, g) of list->list steps with g(f(x)) = x on random lists.
    Candidates are the unary base operators and the current library macros. Nothing is supplied by hand."""
    rng = random.Random(seed); probe = [[rng.randrange(100) for _ in range(rng.randint(2, 9))] for _ in range(n_probe)]
    cands = [('op', op) for op, (ins, o, _) in sorted(OPS.items()) if len(ins) == 1 and ins[0] in ('*', 'list') and o == 'list']
    cands += [('macro', m[1]) for m in macros]
    def run(f, x):
        return execute(_apply(f, IDENT), x, {})
    pairs = []
    for f in cands:
        try: fx = [run(f, x) for x in probe]
        except ERR: continue
        if not all(isinstance(y, list) for y in fx) or all(dump(a) == dump(b) for a, b in zip(fx, probe)): continue
        for g in cands:
            try:
                if all(dump(run(g, y)) == dump(x) for x, y in zip(probe, fx)): pairs.append((f, g))
            except ERR: pass
    return pairs


def solve_bidir(task, macros, op_cost, seconds, inverses, forward=0.5):
    """Meet the problem from the output side: after a forward slice, for each learned inverse pair (f, g) that is valid on
    the visible outputs (f(g(y)) = y), solve the easier task x -> g(y) and answer f(solution)."""
    t0 = time.perf_counter(); p = solve(task, macros, op_cost, forward * seconds)
    if p is not None: return p
    back, seen = [], set()
    for f, g in inverses:
        try:
            ys = [execute(_apply(g, IDENT), c['output'], {}) for c in task['cases']]
            if not all(dump(execute(_apply(f, IDENT), y, {})) == dump(c['output']) for y, c in zip(ys, task['cases'])): continue
        except ERR: continue
        key = dump(ys)
        if key in seen or key == dump([c['output'] for c in task['cases']]): continue
        seen.add(key); back.append((f, ys))
    for i, (f, ys) in enumerate(back):
        left = seconds - (time.perf_counter() - t0)
        if left <= 0: break
        sub = {'cases': [{'input': c['input'], 'output': y} for c, y in zip(task['cases'], ys)]}
        q = solve(sub, macros, op_cost, left / (len(back) - i))
        if q is not None:
            cand = _apply(f, q)
            if fits(cand, task['cases']): return cand
    return None


def _ops(p):
    if isinstance(p, list) and p and isinstance(p[0], str) and len(p) > 1:
        yield p[0]
        for c in p[1:]: yield from _ops(c)


def fit_grammar(solutions, macro_bodies):
    """Frequency tiers over productions. Returns (op_cost, macro_costs)."""
    with installed(A3), higher_installed(HIGHER_OPS):
        from exnihilo import cosmos; ops = sorted(OPS) + sorted(cosmos.HIGHER)
    cnt = {op: 0 for op in ops}
    for p in solutions:
        for op in _ops(p): cnt[op] = cnt.get(op, 0) + 1
    mc = [sum(1 for p in solutions if contains_memory(p, [b])) for b in macro_bodies]
    used = sorted([c for c in list(cnt.values()) + mc if c > 0], reverse=True)
    if not used: return {}, [1] * len(macro_bodies)
    hi = used[max(0, int(len(used) * 0.3) - 1)]  # top 30 % of used productions -> cost 1
    tier = lambda c: 1 if c >= hi else (2 if c > 0 else 3)
    return {op: tier(c) for op, c in cnt.items()}, [tier(c) for c in mc]


def train_job(a):
    task, macros, op_cost, seconds, inverses = a
    with installed(A3), higher_installed(HIGHER_OPS):
        p = solve_bidir(task, macros, op_cost, seconds, inverses) if inverses else solve(task, macros, op_cost, seconds)
    return task['id'], p


def _enum(task, macros, op_cost):
    xs = [c['input'] for c in task['cases']]
    e = libenum.Enumerator({'t': {'train': xs, 'probe': xs}}, macros); e.op_cost = dict(op_cost); e.run(0.0); return e


def _best(e, task):
    """Partial-solution signal (Probe-like): most visible cases matched by any program found so far; also a full fit."""
    best = 0
    for t in e.trials:
        m = 0
        for c in task['cases']:
            try: m += dump(execute(t['program'], c['input'], {})) == dump(c['output'])
            except ERR: pass
        if m == len(task['cases']): return m, t['program']
        best = max(best, m)
    return best, None


def race(task, macros, op_cost, seconds, probe=0.1):
    """Recognition by racing: plain and library search each get `probe` of the budget; the one closer to a solution
    (partial matches on visible cases) gets the rest, resumed where it stopped. Ties go to plain search."""
    t0 = time.perf_counter(); es = {'plain': _enum(task, [], {}), 'lib': _enum(task, macros, op_cost)}; done = {}; score = {}
    for k, e in es.items():
        done[k] = e.run(probe * seconds); s, prog = _best(e, task)
        if prog is not None: return prog, k
        score[k] = s
    k = 'lib' if score['lib'] > score['plain'] else 'plain'; e = es[k]
    e.run(max(0.0, seconds - (time.perf_counter() - t0)), start=done[k] + 1)
    s, prog = _best(e, task)
    return prog, k


def eval_job(a):
    arm, task, macros, op_cost, seconds, inv = a; t0 = time.perf_counter()
    with installed(A3), higher_installed(HIGHER_OPS):
        if arm == 'empty': p = solve(task, [], {}, seconds)
        elif arm == 'grammar-only': p = solve(task, [], op_cost, seconds)
        elif arm in ('dc', 'oracle'): p = solve(task, macros, op_cost, seconds)
        elif arm == 'dc-race': p, choice = race(task, macros, op_cost, seconds)
        elif arm == 'dc-bidir': p = solve_bidir(task, macros, op_cost, seconds, inv)
        else:
            p = solve(task, [], {}, 0.65 * seconds)
            if p is None: p = solve(task, macros, op_cost, max(0.0, seconds - (time.perf_counter() - t0)))
        ok = p is not None and fits(p, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'solved': p is not None, 'hidden_ok': ok, 'program': p}


def main(argv):
    out = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    seconds = float(opt('--seconds', 10)); R = int(opt('--rounds', 3)); W = int(opt('--workers', 6)); N = int(opt('--tasks', 40))
    seed = int(opt('--seed', 1)); K = 8; bidir = '--bidir' in argv; laws = opt('--laws', 'grown')
    concepts, train, related, unrelated = generate(seed, K, N)
    sols, macros, op_cost, hist = {}, [], {}, []; t0 = time.perf_counter()
    for r in range(R):
        todo = [t for t in train if t['id'] not in sols]
        inverses = []
        if bidir:
            # --laws base: control for the developmental loop; library macros never contribute laws.
            with installed(A3), higher_installed(HIGHER_OPS): inverses = discover_inverses([] if laws == 'base' else macros)
        with Pool(W) as p: got = p.map(train_job, [(t, macros, op_cost, seconds, inverses) for t in todo], chunksize=1)
        for tid, prog in got:
            if prog is not None: sols[tid] = prog
        bodies = compress(list(sols.values()), K)
        op_cost, mcost = fit_grammar(list(sols.values()), bodies)
        macros = [('list', b, c) for b, c in zip(bodies, mcost)]
        hist.append({'round': r, 'inverse_pairs': len(inverses), 'solved_train': len(sols), 'macros': len(macros), 'cost1_ops': sorted(o for o, c in op_cost.items() if c == 1),
                     'seconds': round(time.perf_counter() - t0, 1)})
        print(hist[-1], flush=True)
    acq = time.perf_counter() - t0
    arms = {'empty': ([], {}), 'grammar-only': ([], op_cost), 'dc': (macros, op_cost), 'dc-portfolio': (macros, op_cost),
            'oracle': ([('list', c) for c in concepts], {}), 'dc-race': (macros, op_cost)}
    inv = []
    if bidir:
        arms['dc-bidir'] = (macros, op_cost)
        with installed(A3), higher_installed(HIGHER_OPS): inv = discover_inverses([] if laws == 'base' else macros)
    jobs = [(a, t, m, oc, seconds, inv) for a, (m, oc) in arms.items() for t in related + unrelated]; random.Random(9).shuffle(jobs)
    with Pool(W) as p: rows = p.map(eval_job, jobs, chunksize=1)
    summ = {f'{fam}:{a}': sum(r['hidden_ok'] for r in rows if r['arm'] == a and r['task'].startswith(fam)) for fam in ('rel', 'unr') for a in arms}
    res = {'status': 'development (generated families)', 'seed': seed, 'bidir': bidir, 'laws': laws,
           'inverse_pairs': [[f[1] if f[0] == 'op' else dump(f[1]), g[1] if g[0] == 'op' else dump(g[1])] for f, g in inv], 'seconds': seconds, 'rounds': hist, 'acquisition_seconds_wall': round(acq, 1),
           'library': [m[1] for m in macros], 'macro_costs': [m[2] for m in macros], 'op_cost': op_cost, 'summary': summ, 'rows': rows}
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
