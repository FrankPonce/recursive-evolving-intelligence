"""Experiment C — experimental imagination (Astra): Cosmos invents experiments that discriminate Genesis's hypotheses.
DEVELOPMENT; generated tasks (CA2 families: related + unrelated).

Genesis sees 2 visible cases of a hidden program and enumerates (OE over the visible inputs PLUS a pool of candidate
inputs, so behaviourally different hypotheses are not merged) every program consistent with them: its hypothesis set H.
Each round a query policy picks one input; an oracle (the hidden program) answers; H is filtered; Genesis's answer is
the earliest-found (cheapest) surviving hypothesis. No re-search after the initial enumeration (equal compute per arm).
  random        a random input from the pool
  discriminate  the pool input whose predicted outputs split H most evenly (max entropy) = Cosmos's experiment
  invent        as discriminate, but Cosmos may also MUTATE pool inputs (swap, drop, duplicate, change one value) to
                create new experiments, scored on H the same way (pool grows by invention)
Outcome after q = 0..4 queries: answer correct on all hidden cases; size of H.

  python examples/imagination_queries.py run OUT.json [--seconds 6] [--workers 12] [--tasks 40] [--seed 1]
"""
import json
import math
import random
import sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import libenum  # noqa: E402
from seed_eval import ERR  # noqa: E402
from ca2_diag import generate, inputs, fits  # noqa: E402

Q = 4; VISIBLE = 2; POOL = 24; MAXH = 5000


def out(p, x):
    try: return dump(execute(p, x, {}))
    except ERR: return '!err'


def entropy(H, x):
    c = {}
    for p in H: k = out(p, x); c[k] = c.get(k, 0) + 1
    n = len(H); return -sum(v / n * math.log(v / n) for v in c.values())


def mutate(rng, x):
    x = list(x); r = rng.random()
    if r < 0.25 and len(x) > 1: i, j = rng.sample(range(len(x)), 2); x[i], x[j] = x[j], x[i]
    elif r < 0.5 and len(x) > 3: x.pop(rng.randrange(len(x)))
    elif r < 0.75 and len(x) < 9: x.insert(rng.randrange(len(x) + 1), rng.choice(x))
    else: x[rng.randrange(len(x))] = rng.randrange(100)
    return x


def job(a):
    task, seconds, seed, preds = a; rng0 = random.Random(seed)
    with installed(A3), higher_installed(HIGHER_OPS):
        vis = task['cases'][:VISIBLE]; ref = task['reference']
        pool = inputs(random.Random(seed + 7), POOL)
        # OE must not merge hypotheses that differ only on rare values: add coverage lists (all values 0..99) to the
        # inputs that define behavioural identity. They are NOT in the query pool.
        cover = [list(range(i, i + 10)) for i in range(0, 100, 10)]
        e = libenum.Enumerator({'t': {'train': [c['input'] for c in vis] + pool + cover, 'probe': [c['input'] for c in vis]}}, [])
        e.run(0.0)
        if 'pred' not in task: e.run(seconds)
        if 'pred' in task:
            # Threshold family: hypothesis space = "filter by one predicate of the FROZEN pool" (deduplicated by scalar
            # signature), so the truth is always representable and the test isolates experiment choice.
            H0 = [['h_filter', F, ['input']] for F in preds if fits(['h_filter', F, ['input']], vis)]
        else:
            H0 = [t['program'] for t in e.trials if fits(t['program'], vis)][:MAXH]
        res = {}
        for pol in ('random', 'discriminate', 'invent', 'singleton'):
            rng = random.Random(seed); H = list(H0); P = list(pool) if pol != 'singleton' else [[v] for v in range(100)]; curve = []
            for q in range(Q + 1):
                ans = H[0] if H else None
                # Identified = behaviourally equal to the truth on the hidden cases AND on coverage lists (every value
                # 0..99), so rare-value errors count (random hidden cases alone rarely contain the distinguishing value).
                if 'pred' in task: ident = bool(ans) and predicate_signature(ans[1]) == predicate_signature(task['pred'])
                else: ident = bool(ans) and fits(ans, task['hidden']) and all(out(ans, x) == out(ref, x) for x in cover)
                curve.append({'q': q, 'H': len(H), 'correct': ident})
                if q == Q or not H: continue
                if pol == 'invent': P = P + [mutate(rng, rng.choice(P)) for _ in range(POOL)]
                if pol == 'random': x = rng.choice(P)
                else: x = max(P, key=lambda z: (entropy(H, z), -P.index(z)))
                y = out(ref, x); H = [p for p in H if out(p, x) == y]
            res[pol] = curve
        if 'pred' in task: truth = any(predicate_signature(h[1]) == predicate_signature(task['pred']) for h in H0)
        else: truth = any(fits(p, task['hidden']) and all(out(p, x) == out(ref, x) for x in cover) for p in H0)
    return {'task': task['id'], 'H0': len(H0), 'truth_in_H0': truth, 'curves': res}


def _set_visible(v):
    global VISIBLE; VISIBLE = v


def predicate_signature(F):
    """Behaviour of an element predicate, evaluated one number at a time (each call has its own fuel; Astra's fix: a
    single 100-element filter exhausted the 256-node fuel and collapsed 27/28 predicates into one '!err' signature).
    None if undefined anywhere on 0..99 (total predicates only)."""
    vals = tuple(out(F, v) for v in range(100))
    return None if '!err' in vals else vals


def frozen_pool():
    """Built ONCE in the parent and passed to the generator and every worker (pools are time-limited per process)."""
    with installed(A3), higher_installed(HIGHER_OPS):
        e = libenum.Enumerator({'t': {'train': [[1, 2, 3]], 'probe': [[1, 2, 3]]}}, []); e.run(0.0)
        pool, seen = [], set()
        for F, _ in e.pools.get(('number', 'bool'), []):
            s = predicate_signature(F)
            if s is not None and s not in seen: seen.add(s); pool.append(F)
    return pool


def threshold_family(seed, n, pool=None):
    """v2 tasks: keep the elements satisfying a hidden predicate from the element-function pool (e.g. x > c, x mod k).
    Neighbouring predicates agree on most inputs and differ only on rare values: discrimination should matter."""
    rng = random.Random(seed); pool = pool if pool is not None else frozen_pool()
    with installed(A3), higher_installed(HIGHER_OPS):
        preds = list(pool)
        probe = inputs(random.Random(seed + 3), 30); tasks = []; seen = set()
        rng.shuffle(preds)
        for F in preds:
            prog = ['h_filter', F, ['input']]
            try: sig = dump([execute(prog, x, {}) for x in probe])
            except ERR: continue
            outs = [execute(prog, x, {}) for x in probe]
            if sig in seen or all(o == [] for o in outs) or all(o == x for o, x in zip(outs, probe)): continue
            seen.add(sig); xs = inputs(rng, 16)
            tasks.append({'id': f'thr{len(tasks)}', 'reference': prog, 'pred': F,
                          'cases': [{'input': x, 'output': execute(prog, x, {})} for x in xs[:8]],
                          'hidden': [{'input': x, 'output': execute(prog, x, {})} for x in xs[8:]]})
            if len(tasks) == n: break
    return tasks


def main(argv):
    o = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    seconds = float(opt('--seconds', 6)); W = int(opt('--workers', 12)); N = int(opt('--tasks', 40)); seed = int(opt('--seed', 1))
    global VISIBLE; VISIBLE = int(opt('--visible', VISIBLE))
    _, train, related, unrelated = generate(seed, 8, N)
    # Identification needs a representable truth: the deep related/unrelated tasks are mostly out of reach at this budget.
    tasks = train  # single concepts (+ wrapper): mostly within reach, so the truth can be among the hypotheses
    pool = frozen_pool()
    if opt('--family', 'concepts') == 'threshold': tasks = threshold_family(seed, N, pool)
    with Pool(W, initializer=_set_visible, initargs=(VISIBLE,)) as p: rows = p.map(job, [(t, seconds, 100 + i, pool) for i, t in enumerate(tasks)], chunksize=1)
    summ = {}
    for pol in ('random', 'discriminate', 'invent', 'singleton'):
        summ[pol] = [sum(r['curves'][pol][q]['correct'] for r in rows) for q in range(Q + 1)]
    res = {'status': 'development', 'family': opt('--family', 'concepts'), 'seed': seed, 'seconds': seconds, 'visible': VISIBLE, 'pool': POOL, 'tasks': len(tasks),
           'truth_representable': sum(r['truth_in_H0'] for r in rows), 'correct_by_queries': summ, 'rows': rows}
    o.parent.mkdir(parents=True, exist_ok=True); o.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
