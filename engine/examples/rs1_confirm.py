"""RS1 confirmation harness (FROZEN by docs/PREREG_RS1.md before the independent worlds were authored).

Works on any module implementing research/world_spec.md: make/start/observe/actions/step/achievements/targets/
reachable_targets. Agents see only observe() and actions(); the harness holds internal states and lets agents return
to visited states through opaque handles (Go-Explore-style restore, allowed for every arm). Achievements are evaluated
by the harness OUTSIDE each arm's clock.

Arms (frozen):
  random     uniform random actions, restart every 200 steps
  bfs        breadth-first search; deduplicates on the INTERNAL state (privileged; a conservative, stronger baseline)
  novelty    Go-Explore, cell = observation
  abstract   Go-Explore, cell = observation with every integer halved (standard downscaled cell)
  empower    epsilon-greedy (0.2) one-step lookahead to the successor with the most executable actions, restart every 200
  obs        Go-Explore, cell = tuple of executable actions
  learn      obs minus actions observed to change neither observation nor action set
  obs+m      obs + retain the action window (<= 8) that crossed into a new cell; used with p = 0.25
  obs+rm     obs + retain a random window of the same length from the agent's own history at the same moments
  learn+m    learn + retained crossing windows
Budgets: primary = equal elapsed seconds per run (clock excludes the evaluator); secondary = equal environment steps.

  python examples/rs1_confirm.py run WORLDS_MODULE.py OUT.json [--seconds 3] [--steps 20000] [--instances 20] [--reps 3] [--workers 18]
  python examples/rs1_confirm.py check WORLDS_MODULE.py      # interface validation only; prints counts, never contents
"""
import importlib.util
import json
import math
import random
import sys
import time
from collections import deque
from multiprocessing import Pool
from pathlib import Path

ARMS = ('random', 'bfs', 'novelty', 'abstract', 'empower', 'obs', 'learn', 'obs+m', 'obs+rm', 'learn+m')
BASELINES = ('random', 'bfs', 'novelty', 'abstract', 'empower')
EXPLORE = 50


def load(path):
    spec = importlib.util.spec_from_file_location('worlds_under_test', path); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m


class Budget:
    def __init__(self, seconds=None, steps=None): self.sec = seconds; self.steps = steps; self.n = 0; self.t0 = time.perf_counter(); self.paused = 0.0

    def alive(self):
        if self.steps is not None: return self.n < self.steps
        return time.perf_counter() - self.t0 - self.paused < self.sec


def run_arm(W, env, arm, budget, seed):
    rng = random.Random(seed); s0 = W.start(env); tg = set(W.targets(env)); got = set()

    def note(s):  # evaluator, outside the arm's clock
        t = time.perf_counter(); got.update(tg & set(W.achievements(env, s))); budget.paused += time.perf_counter() - t

    def act(s, a): budget.n += 1; s2 = W.step(env, s, a); note(s2); return s2
    note(s0); acts = lambda s: W.actions(env, s); obs = lambda s: W.observe(env, s)
    if arm in ('random', 'empower'):
        s = s0; k = 0
        while budget.alive():
            if k % 200 == 0: s = s0
            A = acts(s)
            if not A: s = s0; k = 0; continue
            if arm == 'random' or rng.random() < 0.2: a = rng.choice(A)
            else: a = max(((len(acts(W.step(env, s, b))), rng.random(), i) for i, b in enumerate(A)))[2]; a = A[a]
            s = act(s, a); k += 1
    elif arm == 'bfs':
        q = deque([s0]); seen = {s0}
        while q and budget.alive():
            s = q.popleft()
            for a in acts(s):
                if not budget.alive(): break
                t = act(s, a)
                if t not in seen: seen.add(t); q.append(t)
    else:
        base = arm.split('+')[0]; mac = arm.split('+')[1] if '+' in arm else None; noop = {}

        def cell(s):
            if base == 'novelty': return obs(s)
            if base == 'abstract': return tuple(x // 2 for x in obs(s))
            A = acts(s)
            if base == 'learn': A = [a for a in A if not noop.get(a, False)]
            return tuple(A)

        arch = {cell(s0): [s0, 0]}; macros = []; hist = []
        while budget.alive():
            keys = list(arch); c = rng.choices(keys, [1 / math.sqrt(arch[k][1] + 1) for k in keys])[0]
            arch[c][1] += 1; s = arch[c][0]; path = []
            for _ in range(EXPLORE):
                if not budget.alive(): break
                A = acts(s)
                if not A: break
                seq = rng.choice(macros) if mac and macros and rng.random() < 0.25 else [rng.choice(A)]
                for a in seq:
                    if not budget.alive() or a not in acts(s): break
                    s2 = act(s, a); path.append(a); hist.append(a)
                    if base == 'learn': noop[a] = noop.get(a, True) and obs(s2) == obs(s) and acts(s2) == acts(s)
                    s = s2; k = cell(s)
                    if k not in arch:
                        arch[k] = [s, 0]
                        if mac and k != c:
                            L = min(8, len(path))
                            if mac == 'm': macros.append(path[-L:])
                            elif len(hist) >= L: i = rng.randrange(len(hist) - L + 1); macros.append(hist[i:i + L])
                            macros[:] = macros[-64:]
            hist[:] = hist[-5000:]
    return got, budget.n


def job(a):
    path, fam, inst, arm, rep, mode, amount = a
    W = load(path); env = W.make(fam, inst); reach = set(W.reachable_targets(env))
    b = Budget(seconds=amount) if mode == 'seconds' else Budget(steps=amount)
    got, n = run_arm(W, env, arm, b, seed=inst * 100 + rep)
    return {'family': fam, 'instance': inst, 'arm': arm, 'rep': rep, 'mode': mode, 'reachable': len(reach),
            'reached': len(got & reach), 'steps': n}


def check(path, instances=20):
    """Interface validation; prints counts only (sealed worlds are never displayed)."""
    W = load(path); rep = {}
    for fam in W.FAMILIES:
        ok = 0; why = {}
        for i in range(instances):
            try:
                env = W.make(fam, i); json.dumps(env); s = W.start(env); A = W.actions(env, s); o = W.observe(env, s)
                assert isinstance(o, tuple) and len(o) <= 200 and all(isinstance(x, int) for x in o), 'observe'
                assert len(A) <= 60, 'actions>60'
                r = W.reachable_targets(env); assert set(r) <= set(W.targets(env)), 'reachable not subset'
                if not r: why['no reachable targets'] = why.get('no reachable targets', 0) + 1; continue
                ok += 1
            except Exception as e: why[type(e).__name__ + ':' + str(e)[:40]] = why.get(type(e).__name__ + ':' + str(e)[:40], 0) + 1
        rep[fam] = {'eligible': ok, 'excluded': why}
    return rep


def boot(d, n=10000, seed=0):
    rng = random.Random(seed); k = len(d); ms = sorted(sum(rng.choice(d) for _ in range(k)) / k for _ in range(n))
    return [round(ms[int(.025 * n)], 1), round(ms[int(.975 * n)], 1)]


def analyse(rows, mode):
    out = {}
    for fam in sorted({r['family'] for r in rows}):
        R = [r for r in rows if r['family'] == fam and r['mode'] == mode]; insts = sorted({r['instance'] for r in R})
        pw = {a: [] for a in ARMS}
        for i in insts:
            for a in ARMS:
                X = [r for r in R if r['instance'] == i and r['arm'] == a]; pw[a].append(100 * sum(x['reached'] / x['reachable'] for x in X) / len(X))
        mean = {a: round(sum(v) / len(v), 1) for a, v in pw.items()}
        strongest = max(BASELINES, key=lambda a: mean[a]); res = {'instances': len(insts), 'targets_pp': mean, 'strongest_baseline': strongest}
        for name, a, b in (('P1', 'learn+m', strongest), ('P2', 'obs+m', 'obs+rm'), ('P3', 'obs+m', 'obs'), ('S1', 'obs', strongest)):
            d = [x - y for x, y in zip(pw[a], pw[b])]; ci = boot(d)
            res[name] = {'pair': f'{a}-{b}', 'mean_pp': round(sum(d) / len(d), 1), 'ci95': ci, 'supported': ci[0] > 0,
                         'better': sum(x > 0 for x in d), 'worse': sum(x < 0 for x in d)}
        out[fam] = res
    verdict = {p: sum(out[f][p]['supported'] for f in out) for p in ('P1', 'P2', 'P3', 'S1')}
    return out, {p: f'{k}/{len(out)} families' + (' -> CONFIRMED' if k >= 3 and len(out) == 4 else '') for p, k in verdict.items()}


def main(argv):
    if argv[1] == 'check': print(json.dumps(check(argv[2]), indent=1)); return
    path = str(Path(argv[2]).resolve()); out = Path(argv[3]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    secs = float(opt('--seconds', 3)); steps = int(opt('--steps', 20000)); N = int(opt('--instances', 20)); reps = int(opt('--reps', 3)); Wk = int(opt('--workers', 18))
    elig = check(path, N); W = load(path); jobs = []
    for fam in W.FAMILIES:
        if elig[fam]['eligible'] < 10: continue  # prereg: a family with < 10 eligible instances is reported invalid
        for i in range(N):
            try:
                if not W.reachable_targets(W.make(fam, i)): continue
            except Exception: continue
            for arm in ARMS:
                for r in range(1 if arm == 'bfs' else reps):
                    jobs += [(path, fam, i, arm, r, 'seconds', secs), (path, fam, i, arm, r, 'steps', steps)]
    random.Random(2026).shuffle(jobs); t0 = time.perf_counter()
    with Pool(Wk) as p: rows = p.map(job, jobs, chunksize=2)
    prim, vp = analyse(rows, 'seconds'); sec, vs = analyse(rows, 'steps')
    res = {'status': 'RS1 confirmation (PREREG_RS1.md)', 'eligibility': elig, 'seconds': secs, 'steps': steps, 'reps': reps,
           'wall': round(time.perf_counter() - t0, 1), 'primary_equal_seconds': prim, 'verdict_primary': vp,
           'secondary_equal_steps': sec, 'verdict_secondary': vs, 'rows': rows}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({'eligibility': elig, 'verdict_primary': vp, 'verdict_secondary': vs}, indent=1))
    for fam, r in prim.items(): print(fam, r['targets_pp'], {p: (r[p]['mean_pp'], r[p]['ci95']) for p in ('P1', 'P2', 'P3', 'S1')})


if __name__ == '__main__':
    main(sys.argv)
