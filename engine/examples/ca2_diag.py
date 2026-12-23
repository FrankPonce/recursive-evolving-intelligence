"""CA2 — knowledge-quality diagnostic (Astra's 2x2; DEVELOPMENT, generated families).

Hidden concepts: K random well-typed list->list programs (4-5 nodes) over base + A3 operators. A generator builds
  related   tasks = compositions of two hidden concepts (+ sometimes a unary base wrapper): reuse is possible
  unrelated tasks = random programs of the same sizes with no shared concepts: reuse is impossible by construction
Libraries
  oracle    the hidden concepts themselves (diagnostic upper bound: knowledge known to be useful on related tasks)
  learned   DreamCoder-lite: solve a TRAINING set of easy related tasks (single concepts, wrappers) with plain
            enumeration, then compress the solutions (subtrees recurring in >= 2 solutions, Stitch-like utility).
            Acquisition time is reported separately (amortised over the evaluation tasks).
Access policies (identical for both libraries): free (every macro costs 1 level) and portfolio (65 % plain enumeration,
then 35 % with the library at cost 1). Plain enumeration (empty) is the control. Equal wall-clock per task.

  python examples/ca2_diag.py run OUT.json [--seconds 10] [--workers 6] [--concepts 8] [--tasks 40] [--seed 1]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump, infer, size, substitute, redundant, IDENT, OPS  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.memory import sham_program  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import libenum  # noqa: E402
from seed_eval import ERR  # noqa: E402


def inputs(rng, n):
    out, seen = [], set()
    while len(out) < n:
        x = [rng.randrange(100) for _ in range(rng.randint(3, 9))]
        if dump(x) not in seen: seen.add(dump(x)); out.append(x)
    return out


def behaves(p, xs, kind_out='list'):
    try:
        if infer(p, 'list', {}) != kind_out: return False
        ys = [dump(execute(p, x, {})) for x in xs]
    except ERR: return False
    return len(set(ys)) >= max(3, len(xs) // 2) and ys != [dump(x) for x in xs]


def make_task(tid, prog, rng):
    """None if the program fails on any drawn input (e.g. numeric bound); the generator then draws another program."""
    xs = inputs(rng, 16)
    try:
        for x in xs: execute(prog, x, {})
    except ERR: return None
    return {'id': tid, 'reference': prog, 'cases': [{'input': x, 'output': execute(prog, x, {})} for x in xs[:8]],
            'hidden': [{'input': x, 'output': execute(prog, x, {})} for x in xs[8:]]}


def generate(seed, K, n_tasks):
    rng = random.Random(seed); probe = inputs(random.Random(seed + 1), 12)
    with installed(A3), higher_installed(HIGHER_OPS):
        concepts, seen = [], set()
        while len(concepts) < K:
            p = sham_program(rng, 'list', rng.choice([4, 5]))
            if p is None or not behaves(p, probe): continue
            sig = dump([execute(p, x, {}) for x in probe])
            if sig in seen: continue
            seen.add(sig); concepts.append(p)
        unary = [op for op, (ins, o, _) in sorted(OPS.items()) if len(ins) == 1 and ins[0] in ('*', 'list') and o == 'list']
        train, related, unrelated = [], [], []
        i = 0
        while len(train) < n_tasks:  # easy related tasks: one concept, sometimes wrapped
            c = rng.choice(concepts); p = c if rng.random() < 0.5 else [rng.choice(unary), c]
            if not redundant(p) and behaves(p, probe) and (m := make_task(f'tr{i}', p, rng)): train.append(m); i += 1
        sizes = []
        while len(related) < n_tasks:
            a, b = rng.sample(concepts, 2); p = substitute(b, a)
            if rng.random() < 0.3: p = [rng.choice(unary), p]
            if not redundant(p) and behaves(p, probe) and (m := make_task(f'rel{len(related)}', p, rng)): related.append(m); sizes.append(size(p))
        j = 0
        while len(unrelated) < n_tasks:
            p = sham_program(rng, 'list', sizes[len(unrelated)])
            if p is not None and behaves(p, probe) and dump(p) not in {dump(c) for c in concepts}:
                m = make_task(f'unr{len(unrelated)}', p, rng)
                if m: unrelated.append(m)
    return concepts, train, related, unrelated


def solve(task, macros, seconds):
    xs = [c['input'] for c in task['cases']]
    e = libenum.Enumerator({'t': {'train': xs, 'probe': xs}}, macros); e.run(0.0); t0 = time.perf_counter()
    e.run(seconds)
    for t in e.trials:
        try:
            if all(dump(execute(t['program'], c['input'], {})) == dump(c['output']) for c in task['cases']): return t['program']
        except ERR: pass
    return None


def fits(p, cases):
    try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
    except ERR: return False


def job(a):
    arm, task, lib, seconds = a; t0 = time.perf_counter()
    with installed(A3), higher_installed(HIGHER_OPS):
        macros = [('list', b) for b in lib]
        if arm == 'empty': p = solve(task, [], seconds)
        elif arm.endswith(':free'): p = solve(task, macros, seconds)
        else:
            p = solve(task, [], 0.65 * seconds)
            if p is None: p = solve(task, macros, max(0.0, seconds - (time.perf_counter() - t0)))
        ok = p is not None and fits(p, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'solved': p is not None, 'hidden_ok': ok, 'seconds': round(time.perf_counter() - t0, 3), 'program': p}


def train_job(a):
    task, seconds = a
    with installed(A3), higher_installed(HIGHER_OPS):
        p = solve(task, [], seconds)
        return {'task': task['id'], 'program': p, 'hidden_ok': p is not None and fits(p, task['hidden'])}


def compress(programs, k):
    counts = {}
    def subtrees(q):
        yield q
        for c in q[1:]:
            if isinstance(c, list): yield from subtrees(c)
    for p in programs:
        for q in {dump(x): x for x in subtrees(p) if x != IDENT and size(x) >= 3 and not redundant(x)}.values():
            counts.setdefault(dump(q), [q, 0])[1] += 1
    cands = [(q, c) for q, c in counts.values() if c >= 2]
    cands.sort(key=lambda x: (-(x[1] - 1) * (size(x[0]) - 1), dump(x[0])))
    with installed(A3), higher_installed(HIGHER_OPS):
        out = []
        for q, c in cands:
            try:
                if infer(q, 'list', {}) == 'list': out.append(q)
            except ERR: pass
            if len(out) == k: break
    return out


def main(argv):
    out = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    seconds = float(opt('--seconds', 10)); W = int(opt('--workers', 6)); K = int(opt('--concepts', 8)); N = int(opt('--tasks', 40)); seed = int(opt('--seed', 1))
    concepts, train, related, unrelated = generate(seed, K, N)
    t0 = time.perf_counter()
    with Pool(W) as p: tr = p.map(train_job, [(t, seconds) for t in train], chunksize=1)
    acq = time.perf_counter() - t0
    learned = compress([r['program'] for r in tr if r['program']], K)
    arms = ['empty', 'oracle:free', 'oracle:portfolio', 'learned:free', 'learned:portfolio']
    libs = {'empty': [], 'oracle': concepts, 'learned': learned}
    jobs = [(a, t, libs[a.split(':')[0]], seconds) for a in arms for t in related + unrelated]; random.Random(5).shuffle(jobs)
    with Pool(W) as p: rows = p.map(job, jobs, chunksize=1)
    summ = {}
    for fam in ('rel', 'unr'):
        for a in arms: summ[f'{fam}:{a}'] = sum(r['hidden_ok'] for r in rows if r['arm'] == a and r['task'].startswith(fam))
    res = {'status': 'development (generated families)', 'seed': seed, 'seconds': seconds, 'concepts': concepts, 'learned': learned,
           'train_solved': sum(1 for r in tr if r['hidden_ok']), 'train_tasks': len(train), 'acquisition_seconds_wall': round(acq, 1),
           'tasks_per_family': N, 'summary': summ, 'rows': rows,
           'families': {'related': related, 'unrelated': unrelated}}
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('train_solved', 'train_tasks', 'acquisition_seconds_wall', 'summary')}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
