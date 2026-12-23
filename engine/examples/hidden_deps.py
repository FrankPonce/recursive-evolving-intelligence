"""HD1 — hidden technological dependencies (DEVELOPMENT pilot; design docs/COSMOS.md §3 incl. Codex revisions).

Universe (Arthur & Polak 2006 style): a capability is a Boolean function of N input bits, identified by its exact ordered
truth table (an int bitmask over 2^N rows). Primitives: the N input projections. One invention step wires two archived
capabilities into a NAND gate. Targets are hidden from every purpose-free arm.

Arms (identical proposal operator, archive capacity and wall-clock budget):
  random       keep each new table with probability 1/2; random eviction
  exact        keep only targets (Lenski "no subfunction reward"; target-aware control B1)
  arthur       keep a table if it improves the best partial (Hamming) match to some target, or is a cheaper circuit for a
               kept table (Arthur-Polak; target-aware control B2)
  needs        every target rewarded with partial matches AND intermediate needs listed (ceiling; = arthur here with all
               designer needs visible, incl. intermediates)
  novelty      keep any new table; evict the oldest
  compression  keep any new table; evict the table least used as a parent
  affordance   keep a new table if NAND with a sample of the archive opens >= 1 new table; evict the lowest-opening one
               (adjacent possible / Evolvability Search, Mengistu et al. 2016)
  portfolio    bandit (as Cosmos) over novelty / compression / affordance retention, rewarded by new tables
  enumerate    strong baseline: exhaustive bottom-up enumeration by gate cost with semantic dedupe (no capacity limit)
Outcome: hidden targets whose exact table is reached; cost (gates) of each; time to target.

  python examples/hidden_deps.py run OUT.json [--seconds 20] [--reps 6] [--workers 6] [--n 3,4,5,6] [--cap 400]
  python examples/hidden_deps.py retro OUT.json [--seconds 20] [--phase2 10] [--objectives 20] [--n 4,5,6]
    (retrospective objectives: purpose-free phase 1, archive frozen, independent objectives revealed in phase 2)
"""
import json
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path


def universe(n):
    rows = 1 << n; mask = (1 << rows) - 1
    proj = []
    for i in range(n):
        t = 0
        for r in range(rows):
            if (r >> i) & 1: t |= 1 << r
        proj.append(t)
    return rows, mask, proj


def table(n, f):
    rows, mask, _ = universe(n); t = 0
    for r in range(rows):
        if f([(r >> i) & 1 for i in range(n)]): t |= 1 << r
    return t


def dev_targets(n=4):
    """Dev target list modelled on Arthur-Polak's needs (designer-defined; the purpose-free arms never see it).
    Inputs a0, a1, b0, b1 for N = 4. Final targets are the deep ones; intermediates are listed separately (needs arm)."""
    a0, a1, b0, b1 = 0, 1, 2, 3
    inter = {
        'not_a0': lambda x: 1 - x[a0], 'and': lambda x: x[a0] & x[b0], 'or': lambda x: x[a0] | x[b0],
        'xor': lambda x: x[a0] ^ x[b0], 'imply': lambda x: (1 - x[a0]) | x[b0], 'and3': lambda x: x[a0] & x[a1] & x[b0],
        'or3': lambda x: x[a0] | x[a1] | x[b0]}
    final = {
        'xor3': lambda x: x[a0] ^ x[a1] ^ x[b0], 'maj3': lambda x: int(x[a0] + x[a1] + x[b0] >= 2),
        'and4': lambda x: x[0] & x[1] & x[2] & x[3], 'or4': lambda x: x[0] | x[1] | x[2] | x[3],
        'xor4': lambda x: x[0] ^ x[1] ^ x[2] ^ x[3],
        'eq2': lambda x: int(x[a0] == x[b0] and x[a1] == x[b1]),
        'add_s1': lambda x: ((x[a0] + 2 * x[a1] + x[b0] + 2 * x[b1]) >> 1) & 1,
        'add_c': lambda x: ((x[a0] + 2 * x[a1] + x[b0] + 2 * x[b1]) >> 2) & 1,
        'lt2': lambda x: int(x[a0] + 2 * x[a1] < x[b0] + 2 * x[b1]),
        'mux': lambda x: x[a1] if x[a0] else x[b0]}
    def safe(d):
        out = {}
        for k, f in d.items():
            try: out[k] = table(n, f)
            except IndexError: pass  # target needs more inputs than this universe has (n < 4)
        return out
    return safe(inter), safe(final)


def random_objectives(n, k, seed, gates=(8, 24)):
    """Phase-2 objectives for the retrospective variant: tables of random NAND circuits drawn by an independent generator
    (seeded, never seen in phase 1). Excludes primitives, constants and duplicates."""
    rng = random.Random(seed); rows, mask, proj = universe(n); out = {}
    # Difficulty filter, independent of every archive: reject what plain enumeration from the inputs reaches with <= 4 gates.
    easy = set(proj); lv = {0: list(proj)}
    for c in range(1, 5):
        lv[c] = []
        for ca in range(c):
            for a in lv[ca]:
                for b in lv[c - 1 - ca]:
                    x = ~(a & b) & mask
                    if x not in easy: easy.add(x); lv[c].append(x)
    tries = 0
    while len(out) < k:
        tries += 1
        if tries > 200000: raise ValueError('objective generator exhausted')
        pool = list(proj)
        for _ in range(rng.randint(*gates)): a, b = rng.choice(pool), rng.choice(pool); pool.append(~(a & b) & mask)
        t = pool[-1]
        if t in easy or t in (0, mask) or t in out.values(): continue
        out[f'obj{len(out)}'] = t
    return out


def phase2(base, n, seconds, objectives, price=0):
    """Retrospective test: frozen archive tables are level-0 primitives (deployment cost 0 each; archive size is capped
    equally for every arm); exact bottom-up enumeration by added gates for `seconds`. Returns reached objective names."""
    rows, mask, proj = universe(n); t0 = time.perf_counter(); want = {v: k for k, v in objectives.items()}
    # CA1: archive entries (beyond the input projections) enter at level `price` (0 = free, as in the original pilot).
    extra = [b for b in dict.fromkeys(base) if b not in proj]
    seen = set(base); levels = {0: list(proj) + (extra if price == 0 else [])}
    if price: levels[price] = list(extra)
    reached = {want[t]: {'level': 0, 'seconds': 0.0} for t in seen if t in want}; c = 0; steps = 0
    while time.perf_counter() - t0 < seconds and len(reached) < len(want):
        c += 1; new = []; stop = False
        for ca in range(c):
            cb = c - 1 - ca
            if ca > cb or stop: break
            for i, a in enumerate(levels.get(ca, [])):
                if stop: break
                for b in (levels.get(cb, [])[i:] if ca == cb else levels.get(cb, [])):
                    steps += 1
                    if steps & 1023 == 0 and time.perf_counter() - t0 >= seconds: stop = True; break
                    t = ~(a & b) & mask
                    if t not in seen:
                        seen.add(t); new.append(t)
                        if t in want: reached[want[t]] = {'level': c, 'seconds': round(time.perf_counter() - t0, 4)}
        levels[c] = levels.get(c, []) + new
        if not levels[c] and c >= price: break
    return reached


def popcount(x): return bin(x).count('1')


class Archive:
    """Archive of capabilities: table -> {'cost': expanded gates, 'uses': times used as a parent, 'born': step, 'open': score}."""
    def __init__(self, proj, cap):
        self.cap = cap; self.items = {t: {'cost': 0, 'uses': 0, 'born': 0, 'open': 0, 'prim': True} for t in proj}
        self.keys = list(self.items)

    def add(self, t, cost, step, **kw):
        self.items[t] = {'cost': cost, 'uses': 0, 'born': step, 'open': 0, 'prim': False, **kw}; self.keys.append(t)

    def remove(self, t):
        del self.items[t]; self.keys.remove(t)

    def full(self): return len(self.items) >= self.cap

    def evictable(self): return [t for t in self.keys if not self.items[t]['prim']]


def run_arm(arm, n, seconds, cap, seed, targets_final, targets_inter):
    rng = random.Random(seed); rows, mask, proj = universe(n)
    A = Archive(proj, cap); ever = {}  # table -> (first time, cost) for every table that was ever *constructed and kept*
    tf = set(targets_final.values()); needs = set(tf) | set(targets_inter.values())
    best = {t: min(popcount(p ^ t) for p in proj) for t in needs}
    t0 = time.perf_counter(); step = 0; reached = {}
    sels = ['novelty', 'compression', 'affordance']; Q = {s: 1.0 for s in sels}; N = {s: 1 for s in sels}

    def note(t, cost):
        for name, tt in targets_final.items():
            if t == tt and name not in reached: reached[name] = {'seconds': time.perf_counter() - t0, 'cost': cost, 'step': step}

    if arm == 'enumerate':
        # Bottom-up by cost: level c holds tables first built with c gates. NAND(a, b) costs cost(a) + cost(b) + 1
        # (tree cost, no sharing: same accounting as every other arm).
        best_cost = {t: 0 for t in proj}; levels = {0: list(proj)}; c = 0
        while time.perf_counter() - t0 < seconds:
            c += 1; new = []
            for ca in range(c):
                cb = c - 1 - ca
                if ca > cb: break
                for a in levels.get(ca, []):
                    for b in levels.get(cb, []):
                        step += 1
                        if step & 1023 == 0 and time.perf_counter() - t0 >= seconds: break
                        t = ~(a & b) & mask
                        if t not in best_cost: best_cost[t] = c; new.append(t); note(t, c)
                    else: continue
                    break
            levels[c] = new
            if not new and all(not levels.get(k) for k in range(max(0, c - 8), c + 1)): break
        return {'arm': arm, 'seed': seed, 'reached': reached, 'archive': len(best_cost), 'steps': step, 'levels': c,
                'tables': list(best_cost)[:cap]}  # cheapest-first archive, capped like the others (retrospective use)

    def open_score(t):
        ks = A.keys; samp = ks if len(ks) <= 24 else rng.sample(ks, 24)
        return sum(1 for o in samp if (~(t & o) & mask) not in A.items)

    while time.perf_counter() - t0 < seconds:
        step += 1
        a, b = rng.choice(A.keys), rng.choice(A.keys)
        t = ~(a & b) & mask; cost = A.items[a]['cost'] + A.items[b]['cost'] + 1
        sel = arm
        if arm == 'portfolio':
            tot = sum(N.values()); sel = max(sels, key=lambda s: Q[s] / N[s] + math.sqrt(2 * math.log(tot) / N[s]))
        if t in A.items:
            if cost < A.items[t]['cost']: A.items[t]['cost'] = cost  # cheaper equivalent circuit
            continue
        keep = False
        if sel == 'random': keep = rng.random() < 0.5
        elif sel == 'exact': keep = t in tf
        elif sel in ('arthur', 'needs'):
            goal = tf if sel == 'arthur' else needs
            for g in goal:
                d = popcount(t ^ g)
                if d < best.get(g, 1 << rows): best[g] = d; keep = True
        elif sel in ('novelty', 'compression'): keep = True
        elif sel == 'affordance':
            sc = open_score(t); keep = sc >= 1
        if arm == 'portfolio': N[sel] += 1; Q[sel] += 1.0 if keep else 0.0
        if not keep: continue
        A.items[a]['uses'] += 1; A.items[b]['uses'] += 1
        if A.full():
            ev = A.evictable()
            if not ev: continue
            if sel in ('random', 'exact', 'arthur', 'needs'): victim = rng.choice(ev)
            elif sel == 'novelty': victim = min(ev, key=lambda x: A.items[x]['born'])
            elif sel == 'compression': victim = min(ev, key=lambda x: (A.items[x]['uses'], A.items[x]['born']))
            else:
                for x in rng.sample(ev, min(16, len(ev))): A.items[x]['open'] = open_score(x)
                victim = min(ev, key=lambda x: (A.items[x]['open'], A.items[x]['born']))
            if victim in tf: continue  # reached targets are never evicted (they are the outcome)
            A.remove(victim)
        A.add(t, cost, step, open=open_score(t) if sel == 'affordance' else 0)
        ever.setdefault(t, cost); note(t, cost)
    # Export order (retrospective use): primitives first, then each arm's own priority. No target information is used.
    rest = A.evictable()
    if arm == 'affordance': key = lambda x: (-open_score(x), -A.items[x]['born'])
    elif arm in ('compression', 'portfolio'): key = lambda x: (-A.items[x]['uses'], -A.items[x]['born'])
    elif arm == 'novelty': key = lambda x: -A.items[x]['born']
    else: rng.shuffle(rest); key = None
    if key: rest.sort(key=key)
    return {'arm': arm, 'seed': seed, 'reached': reached, 'archive': len(A.items), 'ever': len(ever), 'steps': step,
            'tables': list(proj) + rest}


ARMS = ['random', 'exact', 'arthur', 'needs', 'novelty', 'compression', 'affordance', 'portfolio', 'enumerate']
PURPOSE_FREE = ['none', 'random', 'novelty', 'compression', 'affordance', 'portfolio', 'enumerate']


def job(a):
    r = run_arm(*a); r.pop('tables', None); r['n'] = a[1]; return r


def retro_job(a):
    arm, n, s1, s2, cap, seed, k, export = a; objectives = random_objectives(n, k, 777 + seed)
    if arm == 'none': tables = universe(n)[2]; p1 = {'steps': 0}
    else: p1 = run_arm(arm, n, s1, cap, seed, {}, {}); tables = p1['tables'][:n + export]
    reached = phase2(tables, n, s2, objectives)
    return {'arm': arm, 'n': n, 'seed': seed, 'archive': len(tables), 'phase1_steps': p1['steps'], 'reached': reached}


CA_POLICIES = ['none', 'level0', 'price2', 'price4', 'portfolio']


def ca_job(a):
    """CA1 on Cosmos: same exported archive, different ACCESS policies in phase 2 (all inside the same phase-2 budget)."""
    src, policy, n, s1, s2, cap, seed, k, export = a; objectives = random_objectives(n, k, 777 + seed)
    p1 = run_arm(src, n, s1, cap, seed, {}, {}); tables = p1['tables'][:n + export]; proj = universe(n)[2]
    if policy == 'none': reached = phase2(proj, n, s2, objectives)
    elif policy == 'level0': reached = phase2(tables, n, s2, objectives)
    elif policy in ('price2', 'price4'): reached = phase2(tables, n, s2, objectives, price=int(policy[-1]))
    else:  # protected portfolio: 65 % bare inputs, then 35 % with the archive at level 0
        reached = phase2(proj, n, 0.65 * s2, objectives)
        rest = {kk: v for kk, v in objectives.items() if kk not in reached}
        if rest:
            more = phase2(tables, n, 0.35 * s2, rest)
            for kk, v in more.items(): reached[kk] = {'level': v['level'], 'seconds': round(0.65 * s2 + v['seconds'], 4)}
    return {'source': src, 'policy': policy, 'n': n, 'seed': seed, 'reached': reached}


def main(argv):
    cmd = argv[0]; out = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    seconds = float(opt('--seconds', 20)); reps = int(opt('--reps', 6)); W = int(opt('--workers', 6)); cap = int(opt('--cap', 400))
    ns = [int(x) for x in opt('--n', '4').split(',')]; s0 = int(opt('--seed0', 0))  # replication offset (default reproduces the pilot)
    if cmd == 'run':
        jobs = []
        for n in ns:
            inter, final = dev_targets(n)
            jobs += [(arm, n, seconds, cap, s0 + 1000 + r, final, inter) for arm in ARMS for r in range(reps if arm != 'enumerate' else 1)]
        random.Random(1).shuffle(jobs)
        with Pool(W) as p: rows = p.map(job, jobs, chunksize=1)
        summ = {}
        for n in ns:
            nt = len(dev_targets(n)[1])
            for arm in ARMS:
                rs = [r for r in rows if r['arm'] == arm and r['n'] == n]; k = [len(r['reached']) for r in rs]
                summ[f'{n}:{arm}'] = {'targets_mean': sum(k) / len(k), 'of': nt, 'per_rep': k, 'which': sorted({t for r in rs for t in r['reached']})}
        res = {'status': 'development pilot', 'mode': 'hidden targets', 'n': ns, 'seconds': seconds, 'cap': cap, 'reps': reps, 'summary': summ, 'rows': rows}
    elif cmd == 'ca':
        s2 = float(opt('--phase2', 10)); k = int(opt('--objectives', 20)); ex = int(opt('--export', 16))
        srcs = opt('--sources', 'compression,random').split(',')
        jobs = [(src, pol, n, seconds, s2, cap, s0 + 2000 + r, k, ex) for n in ns for src in srcs for pol in CA_POLICIES for r in range(reps)]
        random.Random(3).shuffle(jobs)
        with Pool(W) as p: rows = p.map(ca_job, jobs, chunksize=1)
        summ = {}
        for n in ns:
            for src in srcs:
                for pol in CA_POLICIES:
                    rs = [r for r in rows if r['n'] == n and r['source'] == src and r['policy'] == pol]
                    kk = [len(r['reached']) for r in rs]
                    tt = [sum(v['seconds'] for v in r['reached'].values()) + s2 * (k - len(r['reached'])) for r in rs]
                    summ[f'{n}:{src}:{pol}'] = {'objectives_mean': sum(kk) / len(kk), 'censored_seconds': round(sum(tt) / len(tt), 1), 'of': k}
        res = {'status': 'development pilot', 'mode': 'CA1 access policies', 'n': ns, 'phase1_seconds': seconds, 'phase2_seconds': s2,
               'export': ex, 'cap': cap, 'reps': reps, 'summary': summ, 'rows': rows}
    else:  # retro: phase 1 purpose-free for --seconds, freeze, phase 2 on independent random objectives for --phase2
        s2 = float(opt('--phase2', 10)); k = int(opt('--objectives', 20))
        ex = int(opt('--export', 16))
        jobs = [(arm, n, seconds, s2, cap, s0 + 2000 + r, k, ex) for n in ns for arm in PURPOSE_FREE for r in range(reps)]
        random.Random(2).shuffle(jobs)
        with Pool(W) as p: rows = p.map(retro_job, jobs, chunksize=1)
        summ = {}
        for n in ns:
            for arm in PURPOSE_FREE:
                k_ = [len(r['reached']) for r in rows if r['arm'] == arm and r['n'] == n]
                summ[f'{n}:{arm}'] = {'objectives_mean': sum(k_) / len(k_), 'of': k, 'per_rep': k_}
        res = {'status': 'development pilot', 'mode': 'retrospective objectives', 'n': ns, 'phase1_seconds': seconds, 'phase2_seconds': s2, 'export': ex,
               'cap': cap, 'reps': reps, 'summary': summ, 'rows': rows}
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    for key, v in summ.items(): print(key, {x: v[x] for x in v if x != 'which'})


if __name__ == '__main__':
    main(sys.argv[1:])
