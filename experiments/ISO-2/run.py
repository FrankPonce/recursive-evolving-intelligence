"""ISO-2: procedure search under iso-compute (roadmap P0b). Pre-registration: experiments/ISO-2/PREREG.md.

Three search arms (RANDOM, EVOLUTION, EXPERIENCE) each evaluate the same number of ISO v1 procedures on LIST2
(acquisition 300 / search-validation 100 laws, as ISO-1), scored by anytime AUC over the search budgets. Each arm's
best is then judged at the full ISO-1 budgets with fresh seeds on the 1,502 held-out LIST2 laws, against the
baselines V10-FIXED-NOKEEP (ISO-1's winner) and V2-FIXED.

    python experiments/ISO-2/run.py search OUT --arm EXPERIENCE --rep 0     # one search run (sequential)
    python experiments/ISO-2/run.py judge OUT [--workers 5] [--shard i/n]  # after all 6 search runs
    python experiments/ISO-2/run.py summarise OUT                           # readings, exactly as PREREG section 5
    python experiments/ISO-2/run.py smoke OUT                               # tiny budgets, end to end; not a result

Generators are ISO adaptations of pilot 1's (engine/examples/procedure_search.py, section 49), which use seconds;
here a search step carries a share of the evaluator's budget, so no generator can obtain more compute.
"""
import argparse
import copy
import hashlib
import json
import random
import statistics
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(REPO))
from rei import engine, isocompute as iso  # noqa: E402
import headroom51 as H  # noqa: E402  (engine/examples, verbatim)
import procedure_search as PS  # noqa: E402
import transform_acquire as TA  # noqa: E402

MINED = engine.ENGINE / 'results' / 'law-mine2-2026-12-06'
FAM = 'LIST2'
SEARCH_BUDGETS = (15000, 60000, 240000)            # search fitness: anytime AUC on search-validation (seed 0)
JUDGE_BUDGETS = (15000, 60000, 240000, 960000)     # judging: ISO-1's grid, seeds 1-3, held-out laws
JUDGE_SEEDS = (1, 2, 3)
ARMS = ('RANDOM', 'EVOLUTION', 'EXPERIENCE')
REPS = (0, 1)
EVALS = 30                                          # matched evaluation count per arm and replicate
N_INIT = 6                                          # V2-FIXED + 5 random procedures, identical across arms within a replicate
MARGIN = 0.03
KEEP_SHARES = (0.0, 0.02, 0.05, 0.1)               # pilot 1's keep grid
BASELINES = {'V10-FIXED-NOKEEP': [['antiunify'], ['search', 16, 1.0]],
             'V2-FIXED': [['antiunify'], ['search', 16, 1.0], ['keep', 0.05]]}
SMOKE = {'search_budgets': (1000, 4000), 'judge_budgets': (1000, 4000), 'evals': 8, 'held': 150}
_G = {}


# ---- material and scoring -----------------------------------------------------------------------------------------
def material():
    if 'm' not in _G:
        acq, val = H.material(str(MINED))[FAM]
        laws = [tuple(x) for x in json.loads((MINED / 'LIST2.json').read_text())['certified']]
        random.Random(5101).shuffle(laws); _G['m'] = (acq, val, laws[400:])     # same split as ISO-1
    return _G['m']


def genesis():
    if 'g' not in _G: _G['g'] = engine.load_checkpoint(engine.PILOT1_CHECKPOINT)
    return _G['g']


def score(cands, laws):
    """Coverage of `laws` and per-step yield (which step produced the first-fit rewrite)."""
    from exnihilo import programs
    from exnihilo.genesis import _ctx
    g = genesis(); vprobes = _G.setdefault('vp', TA.probe_lists(433, 16)); hits = 0; yld = {}
    with _ctx(g.state['substrate']), programs.installed():
        for l, _ in laws:
            q, st = PS.simplify(cands, l, vprobes)
            if q is not None: hits += 1; yld[str(st)] = yld.get(str(st), 0) + 1
    return hits / len(laws), yld


def evaluate(proc, budgets, seed, laws_sets):
    """Run `proc` once per budget; score the candidates on each named law set. Returns AUC per set plus the yield
    and per-step CPU of the largest-budget run (information for the generators, never part of fitness)."""
    from exnihilo import folds
    g = genesis(); acq = material()[0]; rows = []
    with folds.installed():
        for b in budgets:
            r = iso.run(proc, g, acq, b, seed)
            row = {'budget': b, 'work': r['work'], 'cpu': r['cpu'], 'candidates': len(r['candidates']), 'bound': r['bound']}
            for name, laws in laws_sets.items():
                cov, yld = score(r['candidates'], laws); row[name] = cov
                if b == budgets[-1] and name == 'val': row['yield'] = yld
            row['step_cpu'] = [x.get('cpu', 0.0) for x in r['log']]; rows.append(row)
    return {name: round(iso.auc([x[name] for x in rows]), 6) for name in laws_sets} | {'rows': rows}


# ---- ISO generators (adapted from pilot 1) -----------------------------------------------------------------------
def ok(p):
    try: iso.validate(p); return True
    except ValueError: return False


def flat_share(p): return sum(s[2] for s in p if s[0] == 'search')


def rand_step(rng, room):
    op = rng.choice(iso.WORK_STEPS)
    if op == 'search':
        fits = [x for x in iso.SHARES if x <= room + 1e-9]
        return ['search', rng.choice(iso.KS), rng.choice(fits)] if fits else ['residual']
    return ['keep', rng.choice(KEEP_SHARES)] if op == 'keep' else [op]


def rand_proc(rng):
    for _ in range(100):
        p = []
        for _ in range(rng.randint(1, 8)): p.append(rand_step(rng, 1.0 - flat_share(p)))
        if ok(p): return p
    return copy.deepcopy(BASELINES['V2-FIXED'])


def mutate(p, rng):
    for _ in range(50):
        q = copy.deepcopy(p); m = rng.choice(('param', 'insert', 'delete', 'swap'))
        if m == 'param':
            ix = [i for i, s in enumerate(q) if s[0] in ('search', 'keep')]
            if not ix: continue
            s = q[rng.choice(ix)]
            if s[0] == 'keep': s[1] = rng.choice(KEEP_SHARES)
            elif rng.random() < 0.5: s[1] = rng.choice(iso.KS)
            else: s[2] = rng.choice([x for x in iso.SHARES if x <= 1.0 - (flat_share(q) - s[2]) + 1e-9])
        elif m == 'insert': q.insert(rng.randint(0, len(q)), rand_step(rng, 1.0 - flat_share(q)))
        elif m == 'delete' and len(q) > 1: del q[rng.randrange(len(q))]
        elif m == 'swap' and len(q) > 1: i = rng.randrange(len(q) - 1); q[i], q[i + 1] = q[i + 1], q[i]
        if q != p and ok(q): return q
    return rand_proc(rng)


def crossover(a, b, rng):
    for _ in range(20):
        q = copy.deepcopy(a[:rng.randint(1, len(a))] + b[rng.randint(0, len(b) - 1):])[:8]
        if ok(q): return q
    return copy.deepcopy(a)


def _down(x):      # the next smaller share on the grid (or x if none)
    s = [v for v in iso.SHARES if v < x - 1e-9]; return s[-1] if s else x


def experience(hist, rng):
    """REI's taught generators (pilot 1, section 49), informed by step-level yield and CPU of its own runs. ISO
    adaptation: 'reinvest' moves share to the most productive search from the others (the total cannot grow);
    'extend' splits the most productive search's share between it and a new residual-then-search."""
    top = sorted(hist, key=lambda h: (-h['fitness'], len(h['proc']), h['n']))[:3]
    def yl(h, i): return h['yield'].get(str(i), 0)
    def sc(h, i): return h['step_cpu'][i] if i < len(h['step_cpu']) else 0.0
    def prune(h):
        z = [(sc(h, i), i) for i in range(len(h['proc'])) if yl(h, i) == 0]
        if not z or len(h['proc']) < 2: return None
        i = max(z)[1]; return h['proc'][:i] + h['proc'][i + 1:]
    def rate(h, i): return yl(h, i) / max(sc(h, i), 0.01)
    def best_search(h):
        ix = [i for i, s in enumerate(h['proc']) if s[0] == 'search']
        return max(ix, key=lambda i: rate(h, i)) if ix else None
    def reinvest(h):
        i = best_search(h)
        if i is None: return None
        q = copy.deepcopy(h['proc']); others = [j for j, s in enumerate(q) if s[0] == 'search' and j != i]
        for j in others: q[j][2] = _down(q[j][2])
        room = 1.0 - (flat_share(q) - q[i][2]); up = [v for v in iso.SHARES if q[i][2] < v <= room + 1e-9]
        if up: q[i][2] = up[0]
        return q if q != h['proc'] else None
    def extend(h):
        i = best_search(h)
        if i is None: return None
        q = copy.deepcopy(h['proc']); s = q[i]; half = [v for v in iso.SHARES if v <= s[2] / 2 + 1e-9]
        if not half: return None
        s[2] = half[-1]; return q[:i + 1] + [['residual'], ['search', s[1], half[-1]]] + q[i + 1:]
    def productive(h): return [copy.deepcopy(s) for i, s in enumerate(h['proc']) if yl(h, i) > 0]
    def recombine(_):
        if len(top) < 2: return None
        a, b = rng.sample(top, 2); return (productive(a) + productive(b))[:8] or None
    def abstract(_):
        if len(top) < 3: return None
        kinds = PS.lcs(PS.lcs([s[0] for s in top[0]['proc']], [s[0] for s in top[1]['proc']]), [s[0] for s in top[2]['proc']])
        src = list(top[0]['proc']); out = []
        for k in kinds:
            j = next(j for j, s in enumerate(src) if s[0] == k); out.append(copy.deepcopy(src[j])); src = src[j + 1:]
        return out or None
    gens = {'prune': prune, 'reinvest': reinvest, 'extend': extend, 'recombine': recombine, 'abstract': abstract}
    seen = {json.dumps(h['proc']) for h in hist}
    if rng.random() >= 0.25:
        for name in rng.sample(sorted(gens), len(gens)):
            q = gens[name](rng.choice(top))
            if q and ok(q) and json.dumps(q) not in seen: return q, name
    for _ in range(50):
        q = mutate(rng.choice(top)['proc'], rng)
        if json.dumps(q) not in seen: return q, 'mutate'
    return rand_proc(rng), 'random'


def evolve(hist, rng):
    pop = sorted(hist, key=lambda h: (-h['fitness'], len(h['proc']), h['n']))[:6]; seen = {json.dumps(h['proc']) for h in hist}
    def pick(): a, b = rng.sample(pop, 2) if len(pop) > 1 else (pop[0], pop[0]); return max((a, b), key=lambda h: h['fitness'])['proc']
    for _ in range(50):
        q = crossover(pick(), pick(), rng) if rng.random() < 0.5 else copy.deepcopy(pick())
        q = mutate(q, rng)
        if json.dumps(q) not in seen: return q, 'evolve'
    return rand_proc(rng), 'random'


def random_arm(hist, rng):
    seen = {json.dumps(h['proc']) for h in hist}
    for _ in range(50):
        q = rand_proc(rng)
        if json.dumps(q) not in seen: return q, 'random'
    return rand_proc(rng), 'random'


GEN = {'RANDOM': random_arm, 'EVOLUTION': evolve, 'EXPERIENCE': experience}
ARM_SEED = {'RANDOM': 6103, 'EVOLUTION': 6104, 'EXPERIENCE': 6105}


def initial(rep):
    """Identical across arms within a replicate: V2-FIXED plus five random procedures."""
    return [copy.deepcopy(BASELINES['V2-FIXED'])] + [rand_proc(random.Random(6100 + 10 * rep + i)) for i in range(N_INIT - 1)]


# ---- phases -------------------------------------------------------------------------------------------------------
def search(arm, rep, out, budgets=SEARCH_BUDGETS, evals=EVALS):
    f = out / f'search-{arm}-{rep}.jsonl'
    hist = [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []   # resumable, deterministic
    rng = random.Random(ARM_SEED[arm] * 10 + rep); init = initial(rep)
    for h in hist:                                       # replay the generator stream to the same state
        if h['n'] >= N_INIT: GEN[arm](hist[:h['n']], rng)
    _, val, _ = material()
    while len(hist) < evals:
        n = len(hist)
        proc, tag = (init[n], 'initial') if n < N_INIT else GEN[arm](hist, rng)
        t0 = time.process_time(); e = evaluate(proc, budgets, 0, {'val': val})
        last = e['rows'][-1]
        h = {'arm': arm, 'rep': rep, 'n': n, 'generator': tag, 'proc': proc, 'fitness': e['val'],
             'coverages': [x['val'] for x in e['rows']], 'yield': last['yield'], 'step_cpu': last['step_cpu'],
             'work': [x['work'] for x in e['rows']], 'bound': any(x['bound'] for x in e['rows']),
             'eval_cpu': round(time.process_time() - t0, 2)}
        hist.append(h)
        with f.open('a') as fh: fh.write(json.dumps(h) + '\n')
        print(arm, rep, n, tag, h['fitness'], json.dumps(proc), h['eval_cpu'], flush=True)
    return hist


def best_of(hist): return max(hist, key=lambda h: (h['fitness'], -len(h['proc']), -h['n']))


def judge_jobs(out, budgets=JUDGE_BUDGETS, held_limit=None):
    jobs = []
    for arm in ARMS:
        for rep in REPS:
            f = out / f'search-{arm}-{rep}.jsonl'
            hist = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
            b = best_of(hist); jobs += [(f'{arm}-{rep}', b['proc'], s, budgets, held_limit) for s in JUDGE_SEEDS]
    jobs += [(name, p, s, budgets, held_limit) for name, p in BASELINES.items() for s in JUDGE_SEEDS]
    return jobs


def judge_one(job):
    name, proc, seed, budgets, held_limit = job; _, val, held = material()
    if held_limit: held = held[:held_limit]           # smoke only
    t0 = time.process_time(); e = evaluate(proc, budgets, seed, {'val': val, 'held': held})
    for x in e['rows']: x.pop('yield', None); x.pop('step_cpu', None)
    return {'name': name, 'proc': proc, 'seed': seed, 'held_auc': e['held'], 'val_auc': e['val'], 'rows': e['rows'],
            'n_held': len(held), 'job_cpu': round(time.process_time() - t0, 2)}


def judge(out, workers, shard='', budgets=JUDGE_BUDGETS, held_limit=None):
    jobs = judge_jobs(out, budgets, held_limit); f = out / 'judge.jsonl'
    if shard:
        i, n = map(int, shard.split('/')); jobs = jobs[i::n]; f = out / f'judge.shard-{i}.jsonl'
    have = {(r['name'], r['seed']) for p in out.glob('judge*.jsonl') for r in map(json.loads, filter(str.strip, p.read_text().splitlines()))}
    todo = [j for j in jobs if (j[0], j[2]) not in have]
    with Pool(max(1, min(workers, len(todo)))) as pool, f.open('a') as fh:
        for r in pool.imap_unordered(judge_one, todo):
            fh.write(json.dumps(r) + '\n'); fh.flush(); print(r['name'], r['seed'], r['held_auc'], r['val_auc'], r['job_cpu'], flush=True)


def summarise(out):
    J = [json.loads(l) for p in sorted(out.glob('judge*.jsonl')) for l in p.read_text().splitlines() if l.strip()]
    J = list({(r['name'], r['seed']): r for r in J}.values())
    S = {(a, r): [json.loads(l) for l in (out / f'search-{a}-{r}.jsonl').read_text().splitlines() if l.strip()] for a in ARMS for r in REPS}
    def xs(prefix, key='held_auc'): return [r[key] for r in J if r['name'] == prefix or r['name'].startswith(prefix + '-')]
    def m(v): return statistics.mean(v)
    def sd(v): return statistics.stdev(v) if len(v) > 1 else 0.0
    def cmp(a, b):
        A, B = xs(a), xs(b); d = m(A) - m(B); thr = max(MARGIN, 2 * max(sd(A), sd(B)))
        return {'a': a, 'b': b, 'delta_held_auc': round(d, 4), 'threshold': round(thr, 4), 'beats': d >= thr}
    table = {k: {'held_auc_mean': round(m(xs(k)), 4), 'held_auc_sd': round(sd(xs(k)), 4), 'val_auc_mean': round(m(xs(k, 'val_auc')), 4), 'n': len(xs(k))}
             for k in ARMS + tuple(BASELINES)}
    bests = {f'{a}-{r}': {k: best_of(S[(a, r)])[k] for k in ('proc', 'fitness', 'n', 'generator')} for a in ARMS for r in REPS}
    R = {}
    R['R1'] = {a: cmp(a, 'V10-FIXED-NOKEEP') for a in ARMS}
    R['R1']['any_arm_beats_V10'] = any(R['R1'][a]['beats'] for a in ARMS)
    R['R2'] = {'vs_RANDOM': cmp('EXPERIENCE', 'RANDOM'), 'vs_EVOLUTION': cmp('EXPERIENCE', 'EVOLUTION')}
    R['R2']['experience_advantage'] = R['R2']['vs_RANDOM']['beats'] and R['R2']['vs_EVOLUTION']['beats']
    ref = {}
    for a in ARMS:
        for r in REPS:
            v10_fit = next((h['fitness'] for h in S[(a, r)] if h['proc'] == BASELINES['V10-FIXED-NOKEEP']), None)
            nokeep = [h for h in S[(a, r)] if not any(s[0] == 'keep' and s[1] > 0 for s in h['proc'])]
            ref[f'{a}-{r}'] = {'evaluated_V10_itself': v10_fit is not None, 'best_has_no_keep': not any(s[0] == 'keep' and s[1] > 0 for s in bests[f'{a}-{r}']['proc']),
                               'first_no_keep_n': min((h['n'] for h in nokeep), default=None),
                               'best_fitness': bests[f'{a}-{r}']['fitness'], 'best_found_at_n': bests[f'{a}-{r}']['n']}
    R['R3'] = ref
    R['R4'] = {k: {'search_fitness': bests[k]['fitness'], 'judged_val_auc': round(m(xs(k, 'val_auc')), 4), 'judged_held_auc': round(m(xs(k)), 4)} for k in bests}
    if R['R1']['any_arm_beats_V10']: verdict = 'search over ISO v1 finds procedures beyond V10: freeze with ISO v1 (P1)'
    else: verdict = 'no arm beats V10: ISO v1 headroom is exhausted by dropping keep; language v2 (P2/P3) before the freeze, V10 is the fixed procedure'
    R['R5'] = {'decision': verdict, 'mechanism': 'EXPERIENCE' if R['R2']['experience_advantage'] else 'no experiential advantage shown'}
    integ = {'bound_evaluations': sum(h['bound'] for v in S.values() for h in v) + sum(x['bound'] for r in J for x in r['rows']),
             'max_work_over_budget': max(x['work'] - x['budget'] for r in J for x in r['rows']),
             'evals_per_arm_rep': {f'{a}-{r}': len(S[(a, r)]) for a in ARMS for r in REPS}, 'judge_rows': len(J)}
    return {'table': table, 'bests': bests, 'readings': R, 'integrity': integ}


def provenance():
    def git(*a): return subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True).stdout.strip()
    files = [Path(__file__), REPO / 'rei' / 'isocompute.py', engine.LINEAGE / 'checkpoints' / engine.PILOT1_CHECKPOINT, MINED / 'LIST2.json']
    return {'commit': git('rev-parse', 'HEAD'), 'dirty': bool(git('status', '--porcelain')), 'python': sys.version.split()[0],
            'sha256': {str(f.relative_to(REPO)).replace('\\', '/'): hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
            'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('phase', choices=('search', 'judge', 'summarise', 'smoke')); ap.add_argument('out')
    ap.add_argument('--arm', choices=ARMS); ap.add_argument('--rep', type=int, choices=REPS)
    ap.add_argument('--workers', type=int, default=5); ap.add_argument('--shard', default='')
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if not (out / 'provenance.json').exists(): (out / 'provenance.json').write_text(json.dumps(provenance(), indent=1))
    if a.phase == 'search': search(a.arm, a.rep, out)
    elif a.phase == 'judge': judge(out, a.workers, a.shard)
    elif a.phase == 'summarise':
        if (out / 'summary.json').exists(): sys.exit('refusing to overwrite summary.json')
        s = summarise(out); s['provenance'] = json.loads((out / 'provenance.json').read_text())
        (out / 'summary.json').write_text(json.dumps(s, indent=1)); print(json.dumps(s['readings'], indent=1))
    else:                                                # smoke: everything at tiny budgets, held-out truncated
        with Pool(a.workers) as pool:
            pool.starmap(search, [(arm, rep, out, SMOKE['search_budgets'], SMOKE['evals']) for arm in ARMS for rep in REPS])
        judge(out, a.workers, '', SMOKE['judge_budgets'], SMOKE['held'])
        print(json.dumps(summarise(out)['readings'], indent=1))


if __name__ == '__main__':
    main()
