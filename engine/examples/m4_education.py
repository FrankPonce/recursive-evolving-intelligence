"""M4 v1 — autonomous education with persistent Genesis organisms (Astra's five arms). DEVELOPMENT, CA2 families.

All arms are forks of ONE saved round-0 Genesis checkpoint; every later round is saved as a checkpoint per arm.
Every round each arm gets the same compute: SLOTS x SECONDS of search, all arms' jobs shuffled in ONE worker pool.
  external   (A) the whole budget on its unsolved external training tasks
  replay     (B) unsolved external tasks at SECONDS each + leftover slots re-solving already-solved tasks with current
                 knowledge (re-expresses old experience in the library's terms; consolidative)
  random     (C) unsolved + leftover slots on dreams from random well-typed programs (blind exploration)
  frontier   (D) unsolved + leftover slots on dreams built from CURRENT knowledge one step further (consolidative)
  targeted   (E, M4-B) unsolved + leftover slots on SUB-GOAL tasks derived only from the observable cases of tasks it
                 still fails: same inputs, a simpler view of the required output (sorted, distinct values, length, first,
                 last, without first). Their solutions tend to contain the missing core; compression can extract it.
Training tasks are stripped of their reference program before any arm sees them (no hidden-concept leakage); dream
programs are discarded after generating examples. Outcomes: external training tasks unlocked per round (the plateau),
held-out related/unrelated tasks (learned and protected portfolio vs empty), and RETENTION (round-0 solved tasks re-solved
with the final knowledge).

  python examples/m4_education.py run OUTDIR [--seconds 10] [--rounds 3] [--slots 40] [--workers 18] [--tasks 40] [--seed 1]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump  # noqa: E402
from exnihilo.genesis import Genesis, task_key, _ctx, _solve, _fits  # noqa: E402
from ca2_diag import generate, inputs  # noqa: E402
from m4_dreaming import dreams  # noqa: E402

ARMS = ('external', 'replay', 'random', 'frontier', 'targeted')
VIEWS = ['sort', 'unique', 'length', 'd_head', 'd_last', 'd_tail']
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)


def strip(t): return {'id': t['id'], 'cases': t['cases'], 'hidden': t['hidden']}


def subgoals(unsolved, n, substrate):
    """Sub-goal tasks from observable cases only: x -> view(y). Skips views that fail, are constant or equal y."""
    out = []
    with _ctx(substrate):
        for v in VIEWS:
            for t in unsolved:
                if len(out) >= n: return out
                try: ys = [execute([v, ['input']], c['output'], {}) for c in t['cases']]
                except ERR: continue
                if len({dump(y) for y in ys}) < 2 or all(dump(y) == dump(c['output']) for y, c in zip(ys, t['cases'])): continue
                out.append({'id': f"sub-{v}-{t['id']}", 'cases': [{'input': c['input'], 'output': y} for c, y in zip(t['cases'], ys)]})
    return out


def job(a):
    arm, kind_, task, sub, macros, op_cost, seconds = a
    with _ctx(sub): return arm, kind_, task_key(task), _solve(task, macros, op_cost, seconds)


def eval_job(a):
    arm, task, sub, macros, op_cost, seconds = a; t0 = time.perf_counter()
    with _ctx(sub):
        if arm == 'empty': p = _solve(task, [], {}, seconds)
        elif arm.startswith('retain:') or arm.endswith(':learned'): p = _solve(task, macros, op_cost, seconds)
        else:
            p = _solve(task, [], {}, 0.65 * seconds)
            if p is None: p = _solve(task, macros, op_cost, max(0.0, seconds - (time.perf_counter() - t0)))
        ok = p is not None and _fits(p, task.get('hidden', task['cases']))
    return arm, task['id'], ok


def main(argv):
    outdir = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    S = float(opt('--seconds', 10)); R = int(opt('--rounds', 3)); SLOTS = int(opt('--slots', 40)); W = int(opt('--workers', 18))
    N = int(opt('--tasks', 40)); seed = int(opt('--seed', 1)); outdir.mkdir(parents=True, exist_ok=True)
    _, train_full, related, unrelated = generate(seed, 8, N)
    train = [strip(t) for t in train_full]; byk = {task_key(t): t for t in train}
    probe = inputs(random.Random(seed + 1), 12)
    g0 = Genesis(); sub = g0.state['substrate']
    with Pool(W) as p: got = p.map(job, [('r0', 'ext', t, sub, [], {}, S) for t in train], chunksize=1)
    g0.consolidate({k: prog for _, _, k, prog in got if prog is not None}, 'external')
    g0.save(outdir / 'r0.json'); r0_solved = set(g0.state['solved'])
    orgs = {a: Genesis.load(outdir / 'r0.json') for a in ARMS}
    ext_solved = {a: set(r0_solved) for a in ARMS}; extra = {a: {'made': 0, 'solved': 0} for a in ARMS}
    hist = [{'round': 0, 'shared_ext_solved': len(r0_solved), 'state': g0.state_hash()}]; print(hist[-1], flush=True)
    for r in range(1, R):
        jobs = []
        for a in ARMS:
            g = orgs[a]; m, oc = g._macros(), g.state['op_cost']
            todo = [byk[k] for k in byk if k not in ext_solved[a]]; left = max(0, SLOTS - len(todo))
            if a == 'external':
                per = SLOTS * S / max(1, len(todo)) if todo else 0
                jobs += [(a, 'ext', t, sub, m, oc, per) for t in todo]; continue
            jobs += [(a, 'ext', t, sub, m, oc, S) for t in todo]
            rng = random.Random(seed * 1000 + r * 10 + ARMS.index(a))
            if a == 'replay':
                pool_ = [byk[k] for k in sorted(ext_solved[a])]; X = rng.sample(pool_, min(left, len(pool_)))
            elif a in ('random', 'frontier'):
                with _ctx(sub): X = dreams(a, [e['body'] for e in g.state['library']], left, rng, probe, f'{a}-r{r}-')
            else:
                X = subgoals(todo, left, sub)
            extra[a]['made'] += len(X); jobs += [(a, 'extra', t, sub, m, oc, S) for t in X]
        random.Random(seed * 100 + r).shuffle(jobs)
        with Pool(W) as p: got = p.map(job, jobs, chunksize=1)
        row = {'round': r}
        for a in ARMS:
            mine = [(kind_, k, prog) for arm, kind_, k, prog in got if arm == a and prog is not None]
            ext = {k: prog for kind_, k, prog in mine if kind_ == 'ext'}; ex = {k: prog for kind_, k, prog in mine if kind_ == 'extra'}
            ext_solved[a] |= set(ext); extra[a]['solved'] += len(ex)
            orgs[a].consolidate(ext, 'external'); orgs[a].consolidate(ex, {'replay': 'replay', 'targeted': 'subgoal'}.get(a, 'dream'))
            orgs[a].save(outdir / f'{a}-r{r}.json')
            row[a] = {'ext_solved': len(ext_solved[a]), 'extra_made': extra[a]['made'], 'extra_solved': extra[a]['solved'], 'state': orgs[a].state_hash()}
        hist.append(row); print(row, flush=True)
    tasks = [strip(t) for t in related + unrelated]; ej = [('empty', t, sub, [], {}, S) for t in tasks]
    retain = [byk[k] for k in sorted(r0_solved)]
    for a in ARMS:
        g = orgs[a]; m, oc = g._macros(), g.state['op_cost']
        ej += [(f'{a}:learned', t, sub, m, oc, S) for t in tasks] + [(f'{a}:portfolio', t, sub, m, oc, S) for t in tasks]
        ej += [(f'retain:{a}', t, sub, m, oc, S) for t in retain]
    random.Random(seed + 77).shuffle(ej)
    with Pool(W) as p: rows = p.map(eval_job, ej, chunksize=1)
    summ = {}
    for arm in sorted({x[0] for x in rows}):
        if arm.startswith('retain:'): summ[arm] = f"{sum(ok for a, _, ok in rows if a == arm)}/{len(retain)}"; continue
        for fam in ('rel', 'unr'): summ[f'{fam}:{arm}'] = sum(ok for a, tid, ok in rows if a == arm and tid.startswith(fam))
    res = {'status': 'development (M4 v1 pilot)', 'seed': seed, 'seconds': S, 'slots': SLOTS, 'rounds': R, 'history': hist,
           'summary': summ, 'rows': [{'arm': a, 'task': tid, 'ok': ok} for a, tid, ok in rows]}
    (outdir / 'result.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
