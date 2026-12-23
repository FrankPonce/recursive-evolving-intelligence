"""Causal control for the developmental loop (Codex review 2026-12-01). DEVELOPMENT, CA2 families.

Question: after round 0, do laws discovered from NEW library macros cause additional training solves, beyond what the
growing library and grammar give with the base laws alone?
Design: one shared round 0 (backward solving with base laws, identical for all conditions); then each condition continues
from that checkpoint for R-1 rounds. In every round the jobs of ALL conditions run shuffled in ONE worker pool, so any
machine slowdown is shared. Conditions
  grown    laws from base operators AND the current library (the claimed loop)
  base     laws from base operators only (library still grows; grammar still refits)
  forward  no backward solving after round 0 (library still grows)
Every backward solve records which law (f, g) produced it; a solve "needs a library law" if f or g is a library macro.

  python examples/loop_control.py run OUT.json [--seconds 10] [--rounds 3] [--workers 18] [--tasks 40] [--seed 1]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump, IDENT  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from seed_eval import ERR  # noqa: E402
from ca2_diag import generate, compress, fits  # noqa: E402
from dreamcoder_lite import solve, discover_inverses, fit_grammar, _apply  # noqa: E402


def solve_logged(task, macros, op_cost, seconds, inverses, forward=0.5):
    t0 = time.perf_counter(); p = solve(task, macros, op_cost, (forward if inverses else 1.0) * seconds)
    if p is not None or not inverses: return p, None
    back, seen = [], set()
    for f, g in inverses:
        try:
            ys = [execute(_apply(g, IDENT), c['output'], {}) for c in task['cases']]
            if not all(dump(execute(_apply(f, IDENT), y, {})) == dump(c['output']) for y, c in zip(ys, task['cases'])): continue
        except ERR: continue
        key = dump(ys)
        if key in seen or key == dump([c['output'] for c in task['cases']]): continue
        seen.add(key); back.append((f, g, ys))
    for i, (f, g, ys) in enumerate(back):
        left = seconds - (time.perf_counter() - t0)
        if left <= 0: break
        q = solve({'cases': [{'input': c['input'], 'output': y} for c, y in zip(task['cases'], ys)]}, macros, op_cost, left / (len(back) - i))
        if q is not None and fits(_apply(f, q), task['cases']):
            return _apply(f, q), {'f': f[1] if f[0] == 'op' else dump(f[1]), 'g': g[1] if g[0] == 'op' else dump(g[1]),
                                  'library_law': f[0] == 'macro' or g[0] == 'macro'}
    return None, None


def job(a):
    cond, task, macros, op_cost, seconds, inverses = a
    with installed(A3), higher_installed(HIGHER_OPS):
        p, law = solve_logged(task, macros, op_cost, seconds, inverses)
    return cond, task['id'], p, law


def refit(sols, K):
    bodies = compress(list(sols.values()), K); op_cost, mc = fit_grammar(list(sols.values()), bodies)
    return [('list', b, c) for b, c in zip(bodies, mc)], op_cost


def main(argv):
    out = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    seconds = float(opt('--seconds', 10)); R = int(opt('--rounds', 3)); W = int(opt('--workers', 18)); N = int(opt('--tasks', 40))
    seed = int(opt('--seed', 1)); K = 8
    _, train, _, _ = generate(seed, K, N)
    with installed(A3), higher_installed(HIGHER_OPS): base_laws = discover_inverses([])
    with Pool(W) as p: got = p.map(job, [('r0', t, [], {}, seconds, base_laws) for t in train], chunksize=1)
    sols0 = {tid: prog for _, tid, prog, _ in got if prog is not None}
    state = {c: {'sols': dict(sols0), 'laws_used': []} for c in ('grown', 'base', 'forward')}
    for c in state: state[c]['macros'], state[c]['op_cost'] = refit(state[c]['sols'], K)
    hist = [{'round': 0, 'shared_solved': len(sols0)}]; print(hist[-1], flush=True)
    for r in range(1, R):
        jobs = []
        for c, st in state.items():
            with installed(A3), higher_installed(HIGHER_OPS):
                inv = discover_inverses(st['macros']) if c == 'grown' else (base_laws if c == 'base' else [])
            st['n_laws'] = len(inv)
            jobs += [(c, t, st['macros'], st['op_cost'], seconds, inv) for t in train if t['id'] not in st['sols']]
        random.Random(seed * 100 + r).shuffle(jobs)
        with Pool(W) as p: got = p.map(job, jobs, chunksize=1)
        for c, tid, prog, law in got:
            if prog is not None:
                state[c]['sols'][tid] = prog
                if law: state[c]['laws_used'].append({'round': r, 'task': tid, **law})
        row = {'round': r}
        for c, st in state.items():
            st['macros'], st['op_cost'] = refit(st['sols'], K)
            row[c] = {'solved': len(st['sols']), 'laws': st['n_laws'], 'library_law_solves': sum(1 for u in st['laws_used'] if u['library_law'])}
        hist.append(row); print(row, flush=True)
    res = {'status': 'development (causal control)', 'seed': seed, 'seconds': seconds, 'workers': W, 'history': hist,
           'laws_used': {c: st['laws_used'] for c, st in state.items()}}
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1:])
