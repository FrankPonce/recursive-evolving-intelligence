"""Procedure search, pilot 1 (docs/INVENTION_ENGINE.md section 49): five arms search acquisition procedures
(exnihilo/procedures.py) at matched CPU, on a copy of REI's current checkpoint (nothing is committed to the lineage).

  python examples/procedure_search.py arm OUT --arm FIXED|ANTICIPATED|RANDOM|EVOLUTION|EXPERIENCE [--budget 3000 --per 150]
  python examples/procedure_search.py judge OUT          # after all arms: re-runs each arm's best with seeds 1-3
"""
import argparse
import copy
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import antiunify, procedures, programs, pulsar  # noqa: E402
from exnihilo.cosmos import execute, size  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import transform_acquire as TA  # noqa: E402

RATE, PRICE = 12000, 0.0005
K, SECS, SHARES = (4, 8, 16, 32, 64), (5, 10, 20, 40, 60, 120), (0, 0.02, 0.05, 0.1)
FIXED = [['antiunify'], ['search', 16, 120], ['rescore'], ['keep', 0.05]]
ANTICIPATED = {'claude-1': [['antiunify'], ['search', 16, 60], ['rescore'], ['keep', 0.05]],
               'claude-2/astra-A': [['antiunify'], ['residual'], ['search', 16, 60], ['rescore'], ['keep', 0.05]],
               'astra-B': [['antiunify'], ['residual'], ['search', 16, 20], ['rescore'], ['residual'], ['search', 16, 40], ['rescore'], ['keep', 0.05]],
               'astra-C': [['search', 16, 20], ['rescore'], ['residual'], ['antiunify'], ['rescore'], ['keep', 0.05]]}
ARMS = ('FIXED', 'ANTICIPATED', 'RANDOM', 'EVOLUTION', 'EXPERIENCE')
_G = {}


def material():
    laws = json.loads(TA.LAWS.read_bytes())['certified']
    rng = random.Random(431); idx = list(range(len(laws))); rng.shuffle(idx)
    train = [laws[i] for i in idx[:400]]; held = [laws[i] for i in idx[400:2400]]
    perm = list(range(400)); random.Random(4901).shuffle(perm)
    return laws, [train[i] for i in perm[:300]], [train[i] for i in perm[300:]], held


def genesis():
    if 'g' not in _G: pulsar.profile('accelerated'); _G['g'] = Lineage(str(ROOT / 'lineage' / 'rei')).current()
    return _G['g']


def apply(c, p):
    if c['kind'] == 'pattern': return antiunify.rewrite(c['body'], p)
    try: out = execute(c['body'], programs.quote(p), {})
    except Exception: return None
    return out.get(programs.TAG) if isinstance(out, dict) else None


def simplify(cands, p, probes, min_defined=8):
    """First-fit over candidates in coverage order: (rewrite, producing step) or (None, None)."""
    for c in cands:
        q = apply(c, p)
        try: good = q is not None and size(q) < size(p) and TA.agrees(q, p, probes, min_defined)
        except Exception: good = False                                       # a tagged value that is not a program
        if good: return q, c.get('step')
    return None, None


def evaluate(proc, seed, per, acq, val, vprobes):
    g = genesis(); r = procedures.run(proc, g, acq, per, seed, cand_rate=RATE); t = time.process_time(); hits = 0; yld = {}
    with _ctx(g.state['substrate']), programs.installed():
        for l, _ in val:
            q, st = simplify(r['candidates'], l, vprobes)
            if q is not None: hits += 1; yld[st] = yld.get(st, 0) + 1
    cov = hits / len(val)
    return {'proc': proc, 'seed': seed, 'coverage': cov, 'cpu': r['cpu'], 'fitness': round(cov - PRICE * r['cpu'], 5),
            'yield': {str(k): v for k, v in yld.items()}, 'step_cpu': [x.get('cpu', 0.0) for x in r['log']],
            'candidates': len(r['candidates']), 'score_cpu': round(time.process_time() - t, 2), 'cands': r['candidates']}


# ---- generators ---------------------------------------------------------------------------------------------------
def rand_step(rng):
    op = rng.choice(procedures.STEPS)
    return ['search', rng.choice(K), rng.choice(SECS)] if op == 'search' else ['keep', rng.choice(SHARES)] if op == 'keep' else [op]


def rand_proc(rng): return [rand_step(rng) for _ in range(rng.randint(1, procedures.MAX_STEPS))]


def ok(p):
    try: procedures.validate(p); return True
    except ValueError: return False


def mutate(p, rng):
    for _ in range(50):
        q = copy.deepcopy(p); m = rng.choice(('param', 'insert', 'delete', 'swap'))
        if m == 'param':
            ix = [i for i, s in enumerate(q) if s[0] in ('search', 'keep')]
            if not ix: continue
            s = q[rng.choice(ix)]
            if s[0] == 'keep': s[1] = rng.choice(SHARES)
            elif rng.random() < 0.5: s[1] = rng.choice(K)
            else: s[2] = rng.choice(SECS)
        elif m == 'insert': q.insert(rng.randint(0, len(q)), rand_step(rng))
        elif m == 'delete' and len(q) > 1: del q[rng.randrange(len(q))]
        elif m == 'swap' and len(q) > 1: i = rng.randrange(len(q) - 1); q[i], q[i + 1] = q[i + 1], q[i]
        if q != p and ok(q): return q
    return rand_proc(rng)


def crossover(a, b, rng):
    for _ in range(20):
        q = copy.deepcopy(a[:rng.randint(1, len(a))] + b[rng.randint(0, len(b) - 1):])[:procedures.MAX_STEPS]
        if ok(q): return q
    return copy.deepcopy(a)


def lcs(a, b):
    T = [[[] for _ in range(len(b) + 1)] for _ in range(len(a) + 1)]
    for i in range(len(a) - 1, -1, -1):
        for j in range(len(b) - 1, -1, -1):
            T[i][j] = [a[i]] + T[i + 1][j + 1] if a[i] == b[j] else max(T[i + 1][j], T[i][j + 1], key=len)
    return T[0][0]


def experience(hist, rng):
    """REI's taught generators, informed by step-level yield and CPU of its own runs (section 49)."""
    top = sorted(hist, key=lambda h: (-h['fitness'], h['cpu']))[:3]
    def prune(h):
        z = [(h['step_cpu'][i] if i < len(h['step_cpu']) else 0, i) for i in range(len(h['proc'])) if h['yield'].get(str(i), 0) == 0]
        if not z or len(h['proc']) < 2: return None
        i = max(z)[1]; return h['proc'][:i] + h['proc'][i + 1:]
    def rate(h, i): return h['yield'].get(str(i), 0) / max(h['step_cpu'][i] if i < len(h['step_cpu']) else 0, 0.01)
    def best_search(h):
        ix = [i for i, s in enumerate(h['proc']) if s[0] == 'search']
        return max(ix, key=lambda i: rate(h, i)) if ix else None
    def reinvest(h):
        i = best_search(h)
        if i is None: return None
        q = copy.deepcopy(h['proc']); q[i][2] = min(q[i][2] * 2, 600); return q
    def extend(h):
        i = best_search(h)
        if i is None: return None
        q = copy.deepcopy(h['proc']); s = q[i]; return q[:i + 1] + [['residual'], ['search', s[1], max(5, s[2] / 2)]] + q[i + 1:]
    def productive(h): return [copy.deepcopy(s) for i, s in enumerate(h['proc']) if h['yield'].get(str(i), 0) > 0]
    def recombine(_):
        if len(top) < 2: return None
        a, b = rng.sample(top, 2); return (productive(a) + productive(b))[:procedures.MAX_STEPS] or None
    def abstract(_):
        if len(top) < 3: return None
        kinds = lcs(lcs([s[0] for s in top[0]['proc']], [s[0] for s in top[1]['proc']]), [s[0] for s in top[2]['proc']])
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
    pop = sorted(hist, key=lambda h: (-h['fitness'], h['cpu']))[:6]; seen = {json.dumps(h['proc']) for h in hist}
    def pick(): a, b = rng.sample(pop, 2) if len(pop) > 1 else (pop[0], pop[0]); return max((a, b), key=lambda h: h['fitness'])['proc']
    for _ in range(50):
        q = crossover(pick(), pick(), rng) if rng.random() < 0.5 else copy.deepcopy(pick())
        q = mutate(q, rng)
        if json.dumps(q) not in seen: return q, 'evolve'
    return rand_proc(rng), 'random'


# ---- arm and judge ------------------------------------------------------------------------------------------------
def run_arm(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); f = out / f'arm-{a.arm}.jsonl'
    if f.exists(): sys.exit('refusing to overwrite')
    _, acq, val, _ = material(); vprobes = TA.probe_lists(433, 16); rng = random.Random({'RANDOM': 4903, 'EVOLUTION': 4904, 'EXPERIENCE': 4905}.get(a.arm, 0))
    genesis(); c0 = time.process_time(); hist = []; init = [FIXED] + [rand_proc(random.Random(4902 + i)) for i in range(5)]; n = 0
    while time.process_time() - c0 < a.budget:
        seed = 0; tag = a.arm
        if a.arm == 'FIXED': proc, seed = FIXED, n
        elif a.arm == 'ANTICIPATED':
            names = sorted(ANTICIPATED); tag = names[n % len(names)]; proc, seed = ANTICIPATED[tag], n // len(names)
        elif a.arm == 'RANDOM': proc = rand_proc(rng)
        elif n < len(init): proc, tag = init[n], 'initial'
        else: proc, tag = (evolve if a.arm == 'EVOLUTION' else experience)(hist, rng)
        h = evaluate(proc, seed, a.per, acq, val, vprobes); h.pop('cands'); h['generator'] = tag; h['n'] = n
        h['arm_cpu'] = round(time.process_time() - c0, 1); hist.append(h); n += 1
        with f.open('a') as fh: fh.write(json.dumps(h) + '\n')
        print(a.arm, n, tag, round(h['fitness'], 3), h['coverage'], h['cpu'], json.dumps(proc), flush=True)


def _judge_one(job):
    arm, proc, seed, per = job; _, acq, val, held = material(); laws = json.loads(TA.LAWS.read_bytes())['certified']
    vprobes = TA.probe_lists(433, 16); fprobes = TA.probe_lists(434, 32); g = genesis()
    h = evaluate(proc, seed, per, acq, val, vprobes); cands = h.pop('cands')
    ops = sorted({op for l, _ in laws for op in TA.chain(l)}); urng = random.Random(432)
    unfamiliar = [TA.unchain([urng.choice(ops) for _ in range(urng.randint(3, 6))]) for _ in range(500)]
    with _ctx(g.state['substrate']), programs.installed():
        h['held_out'] = sum(simplify(cands, l, vprobes)[0] is not None for l, _ in held)
        fired = conf = 0
        for u in unfamiliar:
            q, _ = simplify(cands, u, vprobes)
            if q is not None: fired += 1; conf += TA.agrees(q, u, fprobes, 16)
    h.update(arm=arm, unfamiliar_fired=fired, unfamiliar_confirmed=conf, signature=sorted(json.dumps(c['body']) for c in cands))
    return h


def novelty(best, sig_best, sigs_anticipated):
    nb = procedures.normalise(best); na = {k: procedures.normalise(v) for k, v in ANTICIPATED.items()}
    if any(nb == v for v in na.values()): return 'identical to an anticipated procedure'
    if any([s[0] for s in nb] == [s[0] for s in v] for v in na.values()): cls = 'unanticipated parameter choice'
    else: cls = 'unanticipated composition'
    if all(sig_best != s for s in sigs_anticipated.values()): cls += '; candidate set differs from every anticipated one (seed 1)'
    return cls


def judge(a):
    out = Path(a.out); best = {}
    for arm in ARMS:
        hist = [json.loads(x) for x in (out / f'arm-{arm}.jsonl').read_text().splitlines()]
        b = min(hist, key=lambda h: (-h['fitness'], h['cpu'], len(h['proc'])))
        best[arm] = {'proc': b['proc'], 'selection_fitness': b['fitness'], 'evaluations': len(hist), 'arm_cpu': hist[-1]['arm_cpu'],
                     'generator': b['generator'], 'n': b['n']}
    jobs = [(arm, best[arm]['proc'], s, a.per) for arm in ARMS for s in (1, 2, 3)] + [('anticipated:' + k, v, 1, a.per) for k, v in ANTICIPATED.items()]
    with Pool(min(len(jobs), a.workers)) as pool: res = pool.map(_judge_one, jobs)
    sig_ant = {r['arm']: r['signature'] for r in res if r['arm'].startswith('anticipated:')}
    summ = {'design': 'docs/INVENTION_ENGINE.md section 49', 'arms': {}, 'anticipated_seed1': {}}
    for arm in ARMS:
        rs = [r for r in res if r['arm'] == arm]; s1 = next(r for r in rs if r['seed'] == 1)
        summ['arms'][arm] = dict(best[arm], normalised=procedures.normalise(best[arm]['proc']), novelty=novelty(best[arm]['proc'], s1['signature'], sig_ant),
                                 reruns=[{k: r[k] for k in ('seed', 'coverage', 'cpu', 'fitness', 'held_out', 'unfamiliar_fired', 'unfamiliar_confirmed', 'candidates')} for r in rs],
                                 mean_fitness=round(sum(r['fitness'] for r in rs) / 3, 4), mean_held_out=round(sum(r['held_out'] for r in rs) / 3, 1))
    for r in res:
        if r['arm'].startswith('anticipated:'): summ['anticipated_seed1'][r['arm'][12:]] = {k: r[k] for k in ('coverage', 'cpu', 'fitness', 'held_out', 'unfamiliar_fired', 'unfamiliar_confirmed')}
    summ['stamp'] = pulsar.stamp(0, {'arm_budget_cpu': a.budget, 'per_procedure_cpu': a.per, 'cand_rate': RATE, 'price': PRICE})
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=('arm', 'judge')); ap.add_argument('out')
    ap.add_argument('--arm', choices=ARMS); ap.add_argument('--budget', type=float, default=3000.0); ap.add_argument('--per', type=float, default=150.0)
    ap.add_argument('--workers', type=int, default=16, help='judge processes (53.1: <= 5 on this machine)')
    a = ap.parse_args(); (run_arm if a.mode == 'arm' else judge)(a)


if __name__ == '__main__':
    main()
