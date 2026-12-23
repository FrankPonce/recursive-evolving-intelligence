"""M4 — autonomous education: do self-generated experiences (dreams) improve learning beyond external tasks?
DEVELOPMENT; CA2 generated families. Design: one shared round 0, then curricula at EQUAL compute in ONE shuffled pool.

Each round after round 0 every arm has the same budget: SLOTS x SECONDS of search (default 40 x 10 s).
  external   all of it on its unsolved external training tasks (more time per task when few remain)
  random     unsolved external tasks at SECONDS each; leftover slots on dream tasks from RANDOM well-typed programs
  frontier   same, but dreams are built from CURRENT knowledge one step further: library∘operator or library∘library
Dream tasks are solved by the learner's own search (the generator's program is never given to it), so a dream only
teaches what the learner can actually reach. Solutions of solved dreams join the corpus that compression learns from.
After R rounds each arm's library is evaluated on held-out related and unrelated tasks (learned and protected portfolio)
against an empty control, all in one shuffled pool.

  python examples/m4_dreaming.py run OUT.json [--seconds 10] [--rounds 3] [--slots 40] [--workers 18] [--tasks 40] [--seed 1]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump, redundant, substitute, OPS  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.memory import sham_program  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from exnihilo import knowledge, search  # noqa: E402
from ca2_diag import generate, inputs, behaves, fits  # noqa: E402

ARMS = ('external', 'random', 'frontier')
ERR = knowledge.ERR


def ctx():
    import contextlib
    s = contextlib.ExitStack(); s.enter_context(installed(A3)); s.enter_context(higher_installed(HIGHER_OPS)); return s


def make_task(tid, prog, rng):
    xs = inputs(rng, 16)
    try: ys = [execute(prog, x, {}) for x in xs]
    except ERR: return None
    if len({dump(y) for y in ys[:8]}) < 3: return None
    return {'id': tid, 'cases': [{'input': x, 'output': y} for x, y in zip(xs[:8], ys[:8])],
            'hidden': [{'input': x, 'output': y} for x, y in zip(xs[8:], ys[8:])]}  # the program itself is NOT stored


def dreams(arm, lib, n, rng, probe, tag):
    """n dream tasks (programs discarded after generating examples)."""
    out, tries = [], 0
    unary = [op for op, (ins, o, _) in sorted(OPS.items()) if len(ins) == 1 and ins[0] in ('*', 'list') and o == 'list']
    while len(out) < n and tries < 200 * max(1, n):
        tries += 1
        if arm == 'random' or not lib:
            p = sham_program(rng, 'list', rng.choice([4, 5, 6]))
        elif rng.random() < 0.5:
            p = [rng.choice(unary), rng.choice(lib)]
        else:
            a, b = rng.choice(lib), rng.choice(lib); p = substitute(b, a)
        if p is None or redundant(p) or not behaves(p, probe): continue
        t = make_task(f'{tag}{len(out)}', p, rng)
        if t: out.append(t)
    return out


def solve(task, macros, op_cost, seconds):
    xs = [c['input'] for c in task['cases']]
    e = search.Enumerator({'t': {'train': xs, 'probe': xs}}, macros); e.op_cost = dict(op_cost); e.run(0.0); e.run(seconds)
    return next((t['program'] for t in e.trials if fits(t['program'], task['cases'])), None)


def job(a):
    arm, kind_, task, macros, op_cost, seconds = a
    with ctx(): return arm, kind_, task['id'], solve(task, macros, op_cost, seconds)


def refit(corpus, K=8):
    with ctx():
        bodies = knowledge.compress(list(corpus.values()), K); op_cost, costs = knowledge.fit_grammar(list(corpus.values()), bodies)
    return [('list', b, c) for b, c in zip(bodies, costs)], op_cost


def eval_job(a):
    arm, task, macros, op_cost, seconds = a; t0 = time.perf_counter()
    with ctx():
        if arm == 'empty': p = solve(task, [], {}, seconds)
        elif arm.endswith(':learned'): p = solve(task, macros, op_cost, seconds)
        else:
            p = solve(task, [], {}, 0.65 * seconds)
            if p is None: p = solve(task, macros, op_cost, max(0.0, seconds - (time.perf_counter() - t0)))
        return arm, task['id'], p is not None and fits(p, task['hidden'])


def main(argv):
    out = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    S = float(opt('--seconds', 10)); R = int(opt('--rounds', 3)); SLOTS = int(opt('--slots', 40)); W = int(opt('--workers', 18))
    N = int(opt('--tasks', 40)); seed = int(opt('--seed', 1))
    _, train, related, unrelated = generate(seed, 8, N)
    probe = inputs(random.Random(seed + 1), 12)
    with Pool(W) as p: got = p.map(job, [('r0', 'ext', t, [], {}, S) for t in train], chunksize=1)
    sol0 = {tid: prog for _, _, tid, prog in got if prog is not None}
    st = {a: {'ext_solved': dict(sol0), 'corpus': dict(sol0), 'dreams_made': 0, 'dreams_solved': 0, 'budget_used': 0.0} for a in ARMS}
    for a in ARMS: st[a]['macros'], st[a]['op_cost'] = refit(st[a]['corpus'])
    hist = [{'round': 0, 'shared_ext_solved': len(sol0)}]; print(hist[-1], flush=True)
    for r in range(1, R):
        jobs = []
        for a in ARMS:
            s = st[a]; todo = [t for t in train if t['id'] not in s['ext_solved']]
            if a == 'external':
                per = SLOTS * S / max(1, len(todo)) if todo else 0  # whole budget on its own unsolved tasks
                jobs += [(a, 'ext', t, s['macros'], s['op_cost'], per) for t in todo]; s['budget_used'] += per * len(todo)
            else:
                jobs += [(a, 'ext', t, s['macros'], s['op_cost'], S) for t in todo]
                with ctx():
                    D = dreams(a, [m[1] for m in s['macros']], max(0, SLOTS - len(todo)), random.Random(seed * 1000 + r * 10 + ARMS.index(a)), probe, f'{a}-r{r}-d')
                s['dreams_made'] += len(D)
                jobs += [(a, 'dream', d, s['macros'], s['op_cost'], S) for d in D]; s['budget_used'] += S * (len(todo) + len(D))
        random.Random(seed * 100 + r).shuffle(jobs)
        with Pool(W) as p: got = p.map(job, jobs, chunksize=1)
        for a, kind_, tid, prog in got:
            if prog is None: continue
            st[a]['corpus'][tid] = prog
            if kind_ == 'ext': st[a]['ext_solved'][tid] = prog
            else: st[a]['dreams_solved'] += 1
        row = {'round': r}
        for a in ARMS:
            st[a]['macros'], st[a]['op_cost'] = refit(st[a]['corpus'])
            row[a] = {'ext_solved': len(st[a]['ext_solved']), 'dreams_made': st[a]['dreams_made'], 'dreams_solved': st[a]['dreams_solved'],
                      'budget_s': round(st[a]['budget_used'])}
        hist.append(row); print(row, flush=True)
    tasks = related + unrelated; ej = [('empty', t, [], {}, S) for t in tasks]
    for a in ARMS:
        ej += [(f'{a}:learned', t, st[a]['macros'], st[a]['op_cost'], S) for t in tasks]
        ej += [(f'{a}:portfolio', t, st[a]['macros'], st[a]['op_cost'], S) for t in tasks]
    random.Random(seed + 77).shuffle(ej)
    with Pool(W) as p: rows = p.map(eval_job, ej, chunksize=1)
    summ = {}
    for arm in sorted({x[0] for x in rows}):
        for fam in ('rel', 'unr'): summ[f'{fam}:{arm}'] = sum(ok for a, tid, ok in rows if a == arm and tid.startswith(fam))
    res = {'status': 'development (M4 pilot)', 'seed': seed, 'seconds': S, 'slots': SLOTS, 'rounds': R, 'history': hist, 'summary': summ,
           'libraries': {a: [m[1] for m in st[a]['macros']] for a in ARMS},
           'rows': [{'arm': a, 'task': tid, 'ok': ok} for a, tid, ok in rows]}
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
