"""COMPOUND-1: chance that the WHOLE rule passes, by number of domains (PLAN.md section 6). Simulation from assumed rates; no data.

    python3 -I experiments/COMPOUND-1/power.py                                     (the plan's table)
    python3 -I experiments/COMPOUND-1/power.py --real                              (with the material's own counts)
    python3 -I experiments/COMPOUND-1/power.py --a 0.64 --gain 0.5 [--base 0.05] [--use 0.5]   (measured rates, once known)

Whole rule: SAME above NONE and SAME above OTHER, each by the one-sided sign test over domains; a question's p is the larger of the two; Holm over
learning and solving; at least 12 domains with an acquired A concept. Kept-wrong pieces and wrong answers are taken as 0 (LESSONS-2 kept 0 wrong).
"""
import argparse
import math
import random


def sign_p(w, l): return sum(math.comb(w + l, k) for k in range(w, w + l + 1)) / 2 ** (w + l) if w + l else 1.0


def passes(p, q, alpha=0.05):
    """Holm: is the question with p a YES, given the other question's q?"""
    return p < alpha / 2 or (q < alpha / 2 and p < alpha)


def power(domains, a, gain, base=0.05, plain=0.4, use=0.5, clutter=0.1, direct=0.1, uses=3, n_a=3, two=0.0, two_uses=2, n_b=4, bare=0, bare_two=False, layout=None, spread=0.6, reps=4000, seed=1):
    """a: an A concept is acquired; gain: a B concept that uses one A concept is learned given that piece; base: such a concept is learned without it; plain: a B concept that uses no A concept is learned;
    use: a task is solved given all its concepts; direct: a task is solved without them; clutter: a success that needed no earlier piece is lost
    when earlier pieces are held (SAME and OTHER, drawn apart); uses, n_a: B concepts that use A and A concepts, per domain; two: share of domains with 2 A concepts and `two_uses` such B concepts;
    bare: domains with 3 B concepts that all use A and none that does not (version 5), among the domains with 2 A concepts if bare_two, otherwise with 3;
    layout: [(A concepts, A concepts used by B, B concepts, B concepts that use A)] per domain, instead of all of these; spread: sd (logit) between domains.
    Returns shares of runs: SAME vs NONE alone at 0.025, learning YES, solving YES, both YES, too little learned."""
    rng = random.Random(seed); n = [0] * 5
    for _ in range(reps):
        d = {k: [] for k in ('LN', 'LO', 'SN', 'SO')}; chance = 0
        for k in range(domains):
            m, u = (2, two_uses) if k < round(two * domains) else (n_a, uses)
            nb = n_b
            if bare and (k < bare if bare_two else k >= domains - bare): nb = u = 3
            used = m
            if layout: m, used, nb, u = layout[k]
            e = rng.gauss(0, spread); hit = lambda p: rng.random() < (1 / (1 + math.exp(-(math.log(p / (1 - p)) + e))) if 0 < p < 1 else p)  # noqa: E731
            A = [hit(a) for _ in range(m)]; chance += any(A); B = {'S': [], 'N': [], 'O': []}
            for j in range(nb):
                alone = hit(base if j < u else plain); B['N'].append(alone); B['O'].append(alone and rng.random() >= clutter)
                B['S'].append((alone and rng.random() >= clutter) or (j < u and A[j % used] and hit(gain)))
            T = {'S': 0, 'N': 0, 'O': 0}
            for kind in ['AB'] * 6 + ['A'] * 2 + ['control'] * 2:
                alone = hit(direct); i, j = rng.randrange(m), rng.randrange(nb); T['N'] += alone; T['O'] += alone and rng.random() >= clutter
                T['S'] += (alone and rng.random() >= clutter) or (kind != 'control' and A[i] and (kind == 'A' or B['S'][j]) and hit(use))
            for q, x in (('L', {k: sum(v) for k, v in B.items()}), ('S', T)): d[q + 'N'].append(x['S'] - x['N']); d[q + 'O'].append(x['S'] - x['O'])
        p = {k: sign_p(sum(x > 0 for x in v), sum(x < 0 for x in v)) if sum(v) > 0 else 1.0 for k, v in d.items()}
        L, S = max(p['LN'], p['LO']), max(p['SN'], p['SO']); few = chance < 12; l, s = not few and passes(L, S), not few and passes(S, L)
        for i, v in enumerate((p['LN'] < 0.025, l, s, l and s, few)): n[i] += v
    return [x / reps for x in n]


# the material's counts (PLAN.md section 6): 25 domains; the last four rows are the 5 domains without a comparison concept
REAL = [(2, 2, 4, 3)] * 8 + [(3, 2, 4, 3)] * 7 + [(3, 3, 4, 3)] * 5 + [(2, 1, 3, 3)] * 2 + [(3, 2, 3, 3)] + [(2, 2, 3, 3)] + [(3, 3, 3, 3)]
HEAD = 'domains   one comparison   learning YES   solving YES   both YES   not measured'


def show(sizes=(20, 24, 28, 32), **k):
    print(HEAD)
    for d in sizes: print('{:7d}   {:14.2f}   {:12.2f}   {:11.2f}   {:8.2f}   {:12.2f}'.format(d, *power(d, **k)))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--a', type=float); ap.add_argument('--gain', type=float); ap.add_argument('--base', type=float, default=0.05); ap.add_argument('--use', type=float, default=0.5); ap.add_argument('--real', action='store_true'); g = ap.parse_args()
    print('fewest domains up that pass, by domains down (p < 0.05 / p < 0.025):', {l: [next(w for w in range(1, 60) if sign_p(w, l) < x) for x in (0.05, 0.025)] for l in range(5)})
    if g.real:                                                                 # the frozen plan's table: 25 domains, 24 without D29 (2, 1, 3, 3), the 20 of version 4
        for a, gain, use in ((0.64, 0.5, 0.5), (0.64, 0.35, 0.5), (0.57, 0.35, 0.5), (0.64, 0.35, 0.25), (0.64, 0.25, 0.25), (0.45, 0.35, 0.5), (0.45, 0.25, 0.25), (0.64, 0, 0)):
            print(f'A {a:.2f}, B given A {gain:.2f}, task {use:.2f}', *('| {} domains: learning {:.2f}, solving {:.2f}, both {:.2f}'.format(len(x), *power(len(x), a, gain, use=use, layout=x)[1:4]) for x in (REAL, REAL[:20] + REAL[21:], REAL[:20])))
    elif g.a:
        for u in (2, 3): print(f'\n45 % of domains have 2 A concepts, {u} B concepts there use A'); show(a=g.a, gain=g.gain, base=g.base, use=g.use, two=0.45, two_uses=u)
    else:
        for name, a, gain in (('A 64 % (LESSONS-3), B given A 50 %', 0.64, 0.5), ('A 64 %, B given A 35 %', 0.64, 0.35), ('A 64 %, B given A 25 %', 0.64, 0.25), ('A 45 % (low end), B given A 35 %', 0.45, 0.35), ('no effect', 0.64, 0)):
            for u in (2, 3): print(f'\n{name}; 45 % of domains have 2 A concepts, {u} B concepts there use A'); show(a=a, gain=gain, two=0.45, two_uses=u, use=0.5 if gain else 0)
