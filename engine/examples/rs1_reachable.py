"""RS1 — reachable-state expansion in stateful worlds where inventions change what actions are possible (Cosmos track,
DEVELOPMENT). Question: does purpose-free exploration driven by CHANGES IN AVAILABLE INTERVENTIONS (affordances) reach
more designer-hidden deep capabilities than state novelty, breadth-first search and random exploration, at equal
environment steps? And which acquired capabilities have downstream (enabling) value?

World (procedurally generated; deterministic; restorable, so every arm may return to any stored state for free):
  materials  M counters 0..CAP; gather_i adds 1, discard_i removes 1. Some materials are RARE: gather_i exists only once a tool unlocks it.
  tools      T persistent capabilities in L layers; craft_t needs tools from earlier layers plus materials (consumed).
             Tools of layer >= 1 may unlock a rare material: a capability that creates a new intervention.
  dials      D distractor dials 0..V-1 (turn up/down): many distinct states, no new capability (state-novelty bait).
  decoys     (variant) at dial position 0, a useless 'peek_j' action becomes available: fake affordances.
Hidden targets = tools of the deepest two layers. No arm sees targets or tool identities; arms see the state vector
(state novelty) or the names of currently available actions (affordance signature, material quantities ignored).

Arms (equal budget in environment steps; restoring a stored state is free for all):
  random    random walk with periodic restarts
  bfs       breadth-first graph search over full states (exact, deduplicated): the strong conventional baseline
  novelty   Go-Explore with cells = full states (count-based novelty)
  afford    Go-Explore with cells = affordance signature (+ material bucket for intra-cell progress)
  afford+m  afford, plus INVENTED MACROS: the action path that first opened a new affordance cell is archived as a
            compound action and reused during exploration (every constituent step is charged)
  toolset   Go-Explore with cells = owned tools (TARGET-AWARE reference: sees capabilities directly)
Causal downstream value: for every tool, availability ablation (forbid crafting it) in an exact abstract search over tool
sets: how many hidden targets become unreachable. Reported per arm as the enabling value of what it acquired.

  python examples/rs1_reachable.py run OUT.json [--worlds 12] [--reps 4] [--steps 20000] [--variants clean,distract,decoy]
"""
import json
import math
import random
import sys
import time
from pathlib import Path

CAP = 4
EXPLORE = 50   # Go-Explore steps per return (pilot v0 used 12; random walk restarts every 200)


def make_world(seed, variant):
    rng = random.Random(seed)
    M, R = 5, 2                       # materials, of which the last R are rare (need unlocking)
    layers = [3, 3, 3, 2, 2]          # tools per layer
    D = 0 if variant == 'clean' else 6
    V = 6
    tools = []; tid = 0; unlock_pool = list(range(M - R, M))
    for li, n in enumerate(layers):
        for _ in range(n):
            prev = [t['id'] for t in tools if t['layer'] < li]
            need = sorted(rng.sample(prev, min(len(prev), rng.choice([1, 2])))) if prev else []
            if li >= 1 and not any(tools[x]['layer'] == li - 1 for x in need):
                need = sorted(set(need) | {rng.choice([t['id'] for t in tools if t['layer'] == li - 1])})
            avail = [i for i in range(M - R)] + [u for u in range(M - R, M) if any(t.get('unlocks') == u for t in tools)]
            cost = [0] * M
            for _ in range(rng.choice([2, 3, 4])): cost[rng.choice(avail)] += 1
            cost = [min(c, CAP) for c in cost]
            t = {'id': tid, 'layer': li, 'need': need, 'cost': cost}
            if li in (1, 2) and unlock_pool and rng.random() < 0.6: t['unlocks'] = unlock_pool.pop(0)
            tools.append(t); tid += 1
    targets = [t['id'] for t in tools if t['layer'] >= len(layers) - 2]
    return {'seed': seed, 'variant': variant, 'M': M, 'R': R, 'D': D, 'V': V, 'tools': tools, 'targets': targets,
            'decoy': variant == 'decoy'}


# state = (materials tuple, tools frozenset as sorted tuple, dials tuple)
def start(w): return (tuple([0] * w['M']), (), tuple([1] * w['D']))


def unlocked(w, tools):
    u = set(range(w['M'] - w['R']))
    for t in tools:
        if 'unlocks' in w['tools'][t]: u.add(w['tools'][t]['unlocks'])
    return u


def actions(w, s, forbid=None):
    mats, tools, dials = s; ts = set(tools); out = []
    for i in sorted(unlocked(w, tools)):
        if mats[i] < CAP: out.append(('g', i))
    out += [('x', i) for i in range(w['M']) if mats[i] > 0]   # discard one unit
    for t in w['tools']:
        if t['id'] in ts or t['id'] == forbid: continue
        if all(n in ts for n in t['need']) and all(m >= c for m, c in zip(mats, t['cost'])): out.append(('c', t['id']))
    for j in range(w['D']): out += [('u', j), ('d', j)]
    if w['decoy']:
        for j in range(w['D']):
            if dials[j] == 0: out.append(('p', j))
    return out


def step(w, s, a):
    mats, tools, dials = s; k, i = a
    if k in 'gx': m = list(mats); m[i] += 1 if k == 'g' else -1; return (tuple(m), tools, dials)
    if k == 'c':
        t = w['tools'][i]; m = tuple(x - c for x, c in zip(mats, t['cost'])); return (m, tuple(sorted(tools + (i,))), dials)
    if k in 'ud':
        d = list(dials); d[i] = (d[i] + (1 if k == 'u' else -1)) % w['V']; return (mats, tools, tuple(d))
    return s  # peek: no effect


def signature(w, s):
    """Names of the interventions that exist in principle here (material quantities ignored)."""
    mats, tools, dials = s; ts = set(tools); sig = [('g', i) for i in sorted(unlocked(w, tools))]
    sig += [('c', t['id']) for t in w['tools'] if t['id'] not in ts and all(n in ts for n in t['need'])]
    if w['decoy']: sig += [('p', j) for j in range(w['D']) if dials[j] == 0]
    return tuple(sig)


# ------------------------------------------------------------------ arms
def run_arm(w, arm, steps, seed):
    rng = random.Random(seed); s0 = start(w); seen_tools = {}; n = 0

    def note(s):
        for t in s[1]: seen_tools.setdefault(t, n)

    if arm == 'random':
        s = s0
        while n < steps:
            if n % 200 == 0: s = s0
            s = step(w, s, rng.choice(actions(w, s))); n += 1; note(s)
    elif arm == 'bfs':
        from collections import deque
        q = deque([s0]); seen = {s0}
        while q and n < steps:
            s = q.popleft()
            for a in actions(w, s):
                if n >= steps: break
                t = step(w, s, a); n += 1; note(t)
                if t not in seen: seen.add(t); q.append(t)
    else:
        def cell(s):
            if arm == 'novelty': return s
            if arm == 'toolset': return (s[1], tuple(x // 2 for x in s[0]))
            return (signature(w, s), tuple(x // 2 for x in s[0]))
        arch = {cell(s0): [s0, 0]}; macros = []
        while n < steps:
            keys = list(arch); wts = [1 / math.sqrt(arch[k][1] + 1) for k in keys]
            c = rng.choices(keys, wts)[0]; arch[c][1] += 1; s = arch[c][0]; path = []
            for _ in range(EXPLORE):
                if n >= steps: break
                if arm == 'afford+m' and macros and rng.random() < 0.25:
                    seq = rng.choice(macros)
                else:
                    seq = [rng.choice(actions(w, s))]
                for a in seq:
                    if n >= steps or a not in actions(w, s): break
                    s = step(w, s, a); n += 1; note(s); path.append(a)
                    k = cell(s)
                    if k not in arch:
                        arch[k] = [s, 0]
                        if arm == 'afford+m' and signature(w, s) != signature(w, arch[c][0]):
                            macros.append(path[-8:]); macros[:] = macros[-64:]
    return seen_tools


# ------------------------------------------------------------------ causal downstream value (exact, abstract)
def reachable_tools(w, forbid=None):
    """Tools reachable with unlimited time (materials refillable to CAP; only gating matters)."""
    have = set(); changed = True
    while changed:
        changed = False; u = unlocked(w, have)
        for t in w['tools']:
            if t['id'] in have or t['id'] == forbid: continue
            if all(n in have for n in t['need']) and all(c == 0 or i in u for i, c in enumerate(t['cost'])):
                have.add(t['id']); changed = True
    return have


def enabling_value(w):
    full = reachable_tools(w); tg = set(w['targets']) & full
    return {t['id']: len(tg - reachable_tools(w, forbid=t['id'])) - (1 if t['id'] in tg else 0) for t in w['tools']}, sorted(tg)


def main(argv):
    out = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    NW = int(opt('--worlds', 12)); reps = int(opt('--reps', 4)); steps = int(opt('--steps', 20000))
    variants = opt('--variants', 'clean,distract,decoy').split(','); arms = ['random', 'bfs', 'novelty', 'afford', 'afford+m', 'toolset']
    rows = []; t0 = time.perf_counter()
    for v in variants:
        for wi in range(NW):
            w = make_world(1000 + wi, v); ev, tg = enabling_value(w)
            for arm in arms:
                for r in range(1 if arm == 'bfs' else reps):
                    t1 = time.perf_counter(); got = run_arm(w, arm, steps, seed=wi * 100 + r)
                    rows.append({'variant': v, 'world': wi, 'arm': arm, 'rep': r, 'targets_total': len(tg),
                                 'targets': sum(t in got for t in tg), 'tools': len(got), 'tools_total': len(w['tools']),
                                 'enabling_acquired': sum(ev[t] for t in got), 'first_target_step': min([got[t] for t in tg if t in got], default=None),
                                 'seconds': round(time.perf_counter() - t1, 2)})
        print(v, 'done', round(time.perf_counter() - t0, 1), flush=True)
    summ = {}
    for v in variants:
        for arm in arms:
            R = [x for x in rows if x['variant'] == v and x['arm'] == arm]
            per_world = [sum(x['targets'] for x in R if x['world'] == wi) / max(1, sum(1 for x in R if x['world'] == wi)) for wi in range(NW)]
            summ[f'{v}:{arm}'] = {'targets_mean': round(sum(per_world) / NW, 2), 'of': round(sum(x['targets_total'] for x in R) / len(R), 2),
                                  'tools_mean': round(sum(x['tools'] for x in R) / len(R), 2), 'per_world': [round(p, 2) for p in per_world]}
    res = {'status': 'development (RS1 pilot)', 'steps': steps, 'worlds': NW, 'reps': reps, 'summary': summ, 'rows': rows}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, x in summ.items(): print(k, x['targets_mean'], '/', x['of'], 'tools', x['tools_mean'])


if __name__ == '__main__':
    main(sys.argv[1:])
