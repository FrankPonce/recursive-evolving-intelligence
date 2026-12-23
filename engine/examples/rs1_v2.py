"""RS1 v2 (Cosmos, DEVELOPMENT) — protocol revision after Astra's review (research/chatgpt_outbox.md, 2026-12-01 late).
v1 (examples/rs1_reachable.py) and its smoke numbers are kept unchanged.

Changes relative to v1:
  * Affordance conditions separated (Astra): ORACLE (v1's signature: reads the world's tool-dependency definitions, so it
    lists crafts whose tool prerequisites hold even when materials are missing — privileged), OBSERVABLE (the set of
    actions actually executable in this state, nothing else), LEARNED (observable actions minus those the organism has
    itself observed to have no effect; learned from interaction).
  * Macro controls: obs+m archives the action window that first crossed into a new affordance cell (invented compound
    action); obs+rm archives a RANDOM window of the same length from the organism's own history at the same moments
    (matched temporal abstraction without selection).
  * Worlds: clean, distract (diagnostics); decoy (fake affordances); ENTANGLED (some crafts need a specific dial setting,
    so dials sometimes matter); COMPLEMENTARY (deep tools need two tools that individually enable nothing).
    The exact causal evaluator handles dial prerequisites (dials are freely settable, so they never block abstract
    reachability; they cost steps only).
  * Statistics: the WORLD is the unit (reps averaged inside a world); paired arm differences with bootstrap over worlds;
    targets in percentage points; wall-clock seconds and archive size per run reported alongside environment steps.

  python examples/rs1_v2.py run OUT.json [--worlds 12] [--reps 3] [--steps 20000] [--variants ...] [--workers 1]
"""
import json
import math
import random
import sys
import time
from collections import deque
from multiprocessing import Pool
from pathlib import Path

CAP = 4
EXPLORE = 50
VARIANTS = ('clean', 'distract', 'decoy', 'entangled', 'complementary')
ARMS = ('random', 'bfs', 'novelty', 'oracle', 'obs', 'learn', 'obs+m', 'obs+rm', 'learn+m', 'toolset')


def make_world(seed, variant):
    rng = random.Random(seed * 7 + VARIANTS.index(variant))
    M, R = 5, 2; layers = [3, 3, 3, 2, 2]; D = 0 if variant == 'clean' else 6; V = 6
    comp = variant == 'complementary'
    tools = []; tid = 0; unlock_pool = list(range(M - R, M))
    for li, n in enumerate(layers):
        prevL = [t['id'] for t in tools if t['layer'] == li - 1]
        for k in range(n):
            if comp and li >= 2:
                need = sorted(rng.sample(prevL, 2))
            else:
                prev = [t['id'] for t in tools if t['layer'] < li]
                need = sorted(rng.sample(prev, min(len(prev), rng.choice([1, 2])))) if prev else []
                if li >= 1 and not any(tools[x]['layer'] == li - 1 for x in need): need = sorted(set(need) | {rng.choice(prevL)})
            avail = list(range(M - R)) + [u for u in range(M - R, M) if any(t.get('unlocks') == u for t in tools)]
            cost = [0] * M
            for _ in range(rng.choice([2, 3, 4])): cost[rng.choice(avail)] += 1
            t = {'id': tid, 'layer': li, 'need': need, 'cost': [min(c, CAP) for c in cost]}
            if unlock_pool and ((comp and li == 1) or (not comp and li in (1, 2) and rng.random() < 0.6)): t['unlocks'] = unlock_pool.pop(0)
            if variant == 'entangled' and li >= 1 and rng.random() < 0.4: t['dial'] = [rng.randrange(D), rng.randrange(V)]
            tools.append(t); tid += 1
    return {'seed': seed, 'variant': variant, 'M': M, 'R': R, 'D': D, 'V': V, 'tools': tools, 'decoy': variant == 'decoy',
            'targets': [t['id'] for t in tools if t['layer'] >= len(layers) - 2]}


def start(w): return (tuple([0] * w['M']), (), tuple([1] * w['D']))


def unlocked(w, tools):
    u = set(range(w['M'] - w['R']))
    for t in tools:
        if 'unlocks' in w['tools'][t]: u.add(w['tools'][t]['unlocks'])
    return u


_ACTS = {}; _ACTS_ON = [False]  # PULSAR M4 (exnihilo.pulsar flag rs1_actions, default off)


def actions(w, s):
    """Memoized when PULSAR M4 is on: actions is a pure function of (world, state) and callers never mutate the list."""
    if _ACTS_ON[0]:
        memo = _ACTS.get(id(w))
        if memo is None or memo[0] is not w: _ACTS.clear(); memo = _ACTS[id(w)] = (w, {})  # one world at a time
        out = memo[1].get(s)
        if out is None: out = memo[1][s] = _actions(w, s)
        return out
    return _actions(w, s)


def _actions(w, s):
    mats, tools, dials = s; ts = set(tools); out = []
    for i in sorted(unlocked(w, tools)):
        if mats[i] < CAP: out.append(('g', i))
    out += [('x', i) for i in range(w['M']) if mats[i] > 0]
    for t in w['tools']:
        if t['id'] in ts or not all(n in ts for n in t['need']) or not all(m >= c for m, c in zip(mats, t['cost'])): continue
        if 'dial' in t and dials[t['dial'][0]] != t['dial'][1]: continue
        out.append(('c', t['id']))
    for j in range(w['D']): out += [('u', j), ('d', j)]
    if w['decoy']: out += [('p', j) for j in range(w['D']) if dials[j] == 0]
    return out


def step(w, s, a):
    mats, tools, dials = s; k, i = a
    if k in 'gx': m = list(mats); m[i] += 1 if k == 'g' else -1; return (tuple(m), tools, dials)
    if k == 'c':
        t = w['tools'][i]; return (tuple(x - c for x, c in zip(mats, t['cost'])), tuple(sorted(tools + (i,))), dials)
    if k in 'ud':
        d = list(dials); d[i] = (d[i] + (1 if k == 'u' else -1)) % w['V']; return (mats, tools, tuple(d))
    return s


def oracle_sig(w, s):
    """v1 signature (PRIVILEGED: reads tool prerequisites from the world definition)."""
    mats, tools, dials = s; ts = set(tools); sig = [('g', i) for i in sorted(unlocked(w, tools))]
    sig += [('c', t['id']) for t in w['tools'] if t['id'] not in ts and all(n in ts for n in t['need'])]
    if w['decoy']: sig += [('p', j) for j in range(w['D']) if dials[j] == 0]
    return tuple(sig)


def run_arm(w, arm, steps, seed):
    rng = random.Random(seed); s0 = start(w); got = {}; n = 0; t0 = time.perf_counter(); noop = {}; size = 0

    def note(s):
        for t in s[1]: got.setdefault(t, n)

    if arm == 'random':
        s = s0
        while n < steps:
            if n % 200 == 0: s = s0
            s = step(w, s, rng.choice(actions(w, s))); n += 1; note(s)
    elif arm == 'bfs':
        q = deque([s0]); seen = {s0}
        while q and n < steps:
            s = q.popleft()
            for a in actions(w, s):
                if n >= steps: break
                t = step(w, s, a); n += 1; note(t)
                if t not in seen: seen.add(t); q.append(t)
        size = len(seen)
    else:
        base = arm.split('+')[0]; mac = arm.split('+')[1] if '+' in arm else None

        def cell(s):
            if base == 'novelty': return s
            if base == 'toolset': return (s[1], tuple(x // 2 for x in s[0]))
            if base == 'oracle': return (oracle_sig(w, s), tuple(x // 2 for x in s[0]))
            acts = actions(w, s)
            if base == 'learn': acts = [a for a in acts if not noop.get(a, False)]
            return tuple(acts)

        arch = {cell(s0): [s0, 0]}; macros = []; hist = []
        while n < steps:
            keys = list(arch); c = rng.choices(keys, [1 / math.sqrt(arch[k][1] + 1) for k in keys])[0]
            arch[c][1] += 1; s = arch[c][0]; path = []; sig0 = cell(s)
            for _ in range(EXPLORE):
                if n >= steps: break
                seq = rng.choice(macros) if mac and macros and rng.random() < 0.25 else [rng.choice(actions(w, s))]
                for a in seq:
                    if n >= steps or a not in actions(w, s): break
                    s2 = step(w, s, a); n += 1; note(s2); path.append(a); hist.append(a)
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
        size = len(arch)
    return got, round(time.perf_counter() - t0, 3), size


def reachable_tools(w, forbid=None):
    """Exact abstract reachability with unlimited steps. Dials are freely settable, so a dial prerequisite never blocks
    reachability (it costs steps only); materials refill to CAP, so only unlock gating and tool prerequisites matter."""
    have = set(); changed = True
    while changed:
        changed = False; u = unlocked(w, have)
        for t in w['tools']:
            if t['id'] in have or t['id'] == forbid: continue
            dial_ok = 'dial' not in t or (t['dial'][0] < w['D'] and t['dial'][1] < w['V'])
            if dial_ok and all(n in have for n in t['need']) and all(c == 0 or i in u for i, c in enumerate(t['cost'])):
                have.add(t['id']); changed = True
    return have


def enabling_value(w):
    tg = set(w['targets']) & reachable_tools(w)
    return {t['id']: len(tg - reachable_tools(w, forbid=t['id'])) - (1 if t['id'] in tg else 0) for t in w['tools']}, sorted(tg)


def job(a):
    v, wi, arm, r, steps = a
    w = make_world(1000 + wi, v); ev, tg = enabling_value(w); got, secs, size = run_arm(w, arm, steps, seed=wi * 100 + r)
    return {'variant': v, 'world': wi, 'arm': arm, 'rep': r, 'targets_total': len(tg), 'targets': sum(t in got for t in tg),
            'tools': len(got), 'enabling_acquired': sum(ev[t] for t in got), 'seconds': secs, 'archive': size,
            'first_target_step': min([got[t] for t in tg if t in got], default=None)}


def boot(d, n=10000, seed=0):
    rng = random.Random(seed); k = len(d); ms = sorted(sum(rng.choice(d) for _ in range(k)) / k for _ in range(n))
    return [round(ms[int(.025 * n)], 1), round(ms[int(.975 * n)], 1)]


PAIRS = [('obs', 'novelty'), ('obs', 'bfs'), ('obs', 'random'), ('learn', 'obs'), ('oracle', 'obs'),
         ('obs+m', 'obs'), ('obs+m', 'obs+rm'), ('obs+rm', 'obs'), ('learn+m', 'learn'), ('toolset', 'obs')]


def main(argv):
    out = Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d  # argv = sys.argv: [prog, 'run', OUT, ...]
    NW = int(opt('--worlds', 12)); reps = int(opt('--reps', 3)); steps = int(opt('--steps', 20000)); W = int(opt('--workers', 1))
    variants = opt('--variants', ','.join(VARIANTS)).split(',')
    jobs = [(v, wi, arm, r, steps) for v in variants for wi in range(NW) for arm in ARMS for r in range(1 if arm == 'bfs' else reps)]
    t0 = time.perf_counter()
    if W > 1:
        with Pool(W) as p: rows = p.map(job, jobs, chunksize=4)
    else: rows = [job(j) for j in jobs]
    summ = {}; pairs = {}
    for v in variants:
        pw = {}
        for arm in ARMS:
            R = [x for x in rows if x['variant'] == v and x['arm'] == arm]
            pw[arm] = [100 * sum(x['targets'] / x['targets_total'] for x in R if x['world'] == wi) / sum(1 for x in R if x['world'] == wi) for wi in range(NW)]
            summ[f'{v}:{arm}'] = {'targets_pp': round(sum(pw[arm]) / NW, 1), 'tools': round(sum(x['tools'] for x in R) / len(R), 2),
                                  'enabling': round(sum(x['enabling_acquired'] for x in R) / len(R), 2),
                                  'seconds': round(sum(x['seconds'] for x in R) / len(R), 2), 'archive': round(sum(x['archive'] for x in R) / len(R))}
        for a, b in PAIRS:
            d = [x - y for x, y in zip(pw[a], pw[b])]
            pairs[f'{v}:{a}-{b}'] = {'mean_pp': round(sum(d) / NW, 1), 'ci95': boot(d), 'worlds_better': sum(x > 0 for x in d), 'worlds_worse': sum(x < 0 for x in d)}
    res = {'status': 'development (RS1 v2 pilot)', 'steps': steps, 'worlds': NW, 'reps': reps, 'wall': round(time.perf_counter() - t0, 1),
           'summary': summ, 'paired': pairs, 'rows': rows}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, x in summ.items(): print(k, x)
    for k, x in pairs.items(): print(k, x)


if __name__ == '__main__':
    main(sys.argv)
