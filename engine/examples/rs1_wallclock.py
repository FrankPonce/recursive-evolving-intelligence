"""RS1 — equal ELAPSED-TIME diagnostic with stronger goal-independent baselines (Cosmos; 2026-12-01; dev).

Astra: do not multiply step budgets; enforce real elapsed-time budgets per arm, including archive maintenance, cell
computation, macro selection and action execution. Every arm here runs until its own clock reaches the budget; the
clock is checked before every environment step, so all bookkeeping is charged. Worlds and arms are those of
examples/rs1_v2.py (unchanged), plus two stronger goal-independent baselines:

  abstract   Go-Explore on a compact state abstraction (tool set, materials // 2, dials // 3): the standard downscaled
             cell, no affordance information
  empower    one-step lookahead: epsilon-greedy choice of the action whose successor has the most executable actions
             (a myopic empowerment proxy), with restarts
Jobs are shuffled across one process pool so machine load is shared by all arms.

  python examples/rs1_wallclock.py run OUT.json [--seconds 1.0] [--worlds 12] [--reps 3] [--workers 18]
"""
import json
import math
import random
import sys
import time
from collections import deque
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rs1_v2 as R  # noqa: E402

ARMS = ('random', 'bfs', 'novelty', 'abstract', 'empower', 'obs', 'learn', 'obs+m', 'obs+rm', 'learn+m')
VARIANTS = ('distract', 'decoy', 'entangled', 'complementary')


def run_timed(w, arm, secs, seed):
    rng = random.Random(seed); s0 = R.start(w); got = set(); n = 0; noop = {}; t0 = time.perf_counter()
    alive = lambda: time.perf_counter() - t0 < secs

    def note(s): got.update(s[1])

    if arm == 'random':
        s = s0
        while alive():
            if n % 200 == 0: s = s0
            s = R.step(w, s, rng.choice(R.actions(w, s))); n += 1; note(s)
    elif arm == 'bfs':
        q = deque([s0]); seen = {s0}
        while q and alive():
            s = q.popleft()
            for a in R.actions(w, s):
                if not alive(): break
                t = R.step(w, s, a); n += 1; note(t)
                if t not in seen: seen.add(t); q.append(t)
    elif arm == 'empower':
        s = s0; k = 0
        while alive():
            if k % 200 == 0: s = s0
            acts = R.actions(w, s)
            if rng.random() < 0.2: a = rng.choice(acts)
            else:
                sc = [(len(R.actions(w, R.step(w, s, b))), rng.random(), b) for b in acts]; a = max(sc)[2]
            s = R.step(w, s, a); n += 1; k += 1; note(s)
    else:
        base = arm.split('+')[0]; mac = arm.split('+')[1] if '+' in arm else None

        def cell(s):
            if base == 'novelty': return s
            if base == 'abstract': return (s[1], tuple(x // 2 for x in s[0]), tuple(d // 3 for d in s[2]))
            acts = R.actions(w, s)
            if base == 'learn': acts = [a for a in acts if not noop.get(a, False)]
            return tuple(acts)

        arch = {cell(s0): [s0, 0]}; macros = []; hist = []
        while alive():
            keys = list(arch); c = rng.choices(keys, [1 / math.sqrt(arch[k][1] + 1) for k in keys])[0]
            arch[c][1] += 1; s = arch[c][0]; path = []; sig0 = c
            for _ in range(R.EXPLORE):
                if not alive(): break
                seq = rng.choice(macros) if mac and macros and rng.random() < 0.25 else [rng.choice(R.actions(w, s))]
                for a in seq:
                    if not alive() or a not in R.actions(w, s): break
                    s2 = R.step(w, s, a); n += 1; note(s2); path.append(a); hist.append(a)
                    if base == 'learn': noop[a] = noop.get(a, True) and s2 == s
                    s = s2; k = cell(s)
                    if k not in arch:
                        arch[k] = [s, 0]
                        if mac and k != sig0:
                            L = min(8, len(path))
                            if mac == 'm': macros.append(path[-L:])
                            elif len(hist) >= L: i = rng.randrange(len(hist) - L + 1); macros.append(hist[i:i + L])
                            macros[:] = macros[-64:]
            hist[:] = hist[-5000:]
    return got, n


def job(a):
    v, wi, arm, r, secs = a
    w = R.make_world(1000 + wi, v); _, tg = R.enabling_value(w); got, n = run_timed(w, arm, secs, seed=wi * 100 + r)
    return {'variant': v, 'world': wi, 'arm': arm, 'rep': r, 'targets_total': len(tg), 'targets': sum(t in got for t in tg), 'steps': n}


PAIRS = [('obs', 'random'), ('obs', 'bfs'), ('obs', 'novelty'), ('obs', 'abstract'), ('obs', 'empower'), ('learn', 'obs'),
         ('obs+m', 'obs'), ('obs+m', 'obs+rm'), ('learn+m', 'learn'), ('learn+m', 'abstract'), ('learn+m', 'empower')]


def main(argv):
    out = Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    secs = float(opt('--seconds', 1.0)); NW = int(opt('--worlds', 12)); reps = int(opt('--reps', 3)); W = int(opt('--workers', 18))
    jobs = [(v, wi, arm, r, secs) for v in VARIANTS for wi in range(NW) for arm in ARMS for r in range(1 if arm == 'bfs' else reps)]
    random.Random(11).shuffle(jobs); t0 = time.perf_counter()
    with Pool(W) as p: rows = p.map(job, jobs, chunksize=4)
    summ = {}; pairs = {}
    for v in VARIANTS:
        pw = {}
        for arm in ARMS:
            Rw = [x for x in rows if x['variant'] == v and x['arm'] == arm]
            pw[arm] = []
            for wi in range(NW):
                X = [x for x in Rw if x['world'] == wi]; pw[arm].append(100 * sum(x['targets'] / x['targets_total'] for x in X) / len(X))
            summ[f'{v}:{arm}'] = {'targets_pp': round(sum(pw[arm]) / NW, 1), 'steps': round(sum(x['steps'] for x in Rw) / len(Rw))}
        for a, b in PAIRS:
            d = [x - y for x, y in zip(pw[a], pw[b])]
            pairs[f'{v}:{a}-{b}'] = {'mean_pp': round(sum(d) / NW, 1), 'ci95': R.boot(d), 'worlds_better': sum(x > 0 for x in d), 'worlds_worse': sum(x < 0 for x in d)}
    res = {'status': 'development (RS1 equal elapsed time)', 'seconds_per_run': secs, 'worlds': NW, 'reps': reps,
           'wall': round(time.perf_counter() - t0, 1), 'summary': summ, 'paired': pairs, 'rows': rows}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, x in summ.items(): print(k, x)
    for k, x in pairs.items(): print(k, x)


if __name__ == '__main__':
    main(sys.argv)
