"""LOOK-VALUE: can REI learn from experience WHEN walking round to look is worth it? (DESIGN-LESSON6.md, step 1)
numpy only: no renderer, no Godot, no EDEN world. Frozen in the commit that adds this file, before any result. Run once.

    OMP_NUM_THREADS=1 py -3.12 -I experiments/EDEN-3D/look_value_sim.py OUT_JSON          (under a minute, one process)

TRIALS. Two stones of one kind, one chimes. Gaps between her two options are drawn from lesson 2's judged run (48 marked, 48
covered first views, results/lesson2). R = her choice is right.
  V  mark in front   gap from marked;  R 0.98 with or without a look
  H  mark behind     gap from covered; R 0.50 without; after a look 0.95, gap from marked
  N  no mark         gap from covered; R 0.50 without; after a look 0.50 (redrawn: a look can flip the choice), gap from covered
COSTS. 30 acts per trial, 28 more for a look. In a decision a look costs 0.14 (today's 0.05 for 10 acts, scaled).
ARMS (the same trials for every arm)
  never, always
  reflex   look whenever the gap is below 0.2 ("blank, so walk round")
  fixed    today's rule with 0.3 for ever: 0.5 x (0.3 - gap) - 0.05 > 0. The code's constants, not the scaled cost
  today    today's code: the same, with 0.3 replaced by its one running mean of how much looks moved the gap (0.3, weight 2)
  rate     per kind of stone: how often a look at a close call (gap below 0.2) ended right, start 0.5 + 0.3 with weight 2; look at a
           close call if rate - 0.5 > 0.14. Nothing else
  learned  value = (1 - gap / 0.5, at least 0) x (how often looks at close calls of this kind ended right - how often close calls
           without a look did); look if value > 0.14. Per kind start = the mean over all kinds (itself starting at 0.5 + 0.3,
           weight 2), weight 2; older looks count 0.97 of the next newer one; without a look: one mean over all kinds, start
           0.5, weight 2. At close calls it would skip it looks anyway with probability 0.10
Only outcomes she would really see are used: whether the stone she touched chimed, and whether she had looked.

STAGES, 200 seeds
  main       300 trials in random order, a quarter each: V grey, V dark, H grey, N dark. No experience at the start
  forgetting a fresh mind: 60 N dark, then 160 trials, half H dark, half H of a kind not met before (red), random order
  new kind   after main: 60 trials, half H red, half N blue, random order

RULE, for each candidate X = learned, rate; 95 % intervals by resampling seeds 4,000 times
  C1  in main, after her 20th look or trial 150, whichever comes first: looks per N trial are under half of looks per H trial
      (upper end of the ratio of means < 0.5), and she looks at >= 0.80 of the H trials (mean)
  C2  right choices per 100 acts over all of main exceed those of fixed (lower end of the paired difference > 0)
  C3  the same against reflex: otherwise "blank, so walk round" does as well
STOP the project if neither candidate meets all three: the decision needs a new idea and no lesson is built.
If both pass, take learned only if its right choices per 100 acts in main exceed rate's (lower end > 0); else the simpler rate.
Reported whatever the verdict, and not part of it: the forgetting stage (looks in the last 40 trials of each kind; "stopped for good"
= no look at all in the last 40 dark trials), the new-kind stage (looks at the first meeting, in the first 5 and last 10 trials
per kind), and all arms on all measures.

KNOWN LIMIT, written before the run: right choices per act hardly reward a look even on H (0.95 / 58 = 0.0164 against 0.50 / 30 =
0.0167). So "per act" is used only to compare ways of deciding, and looking is assumed to be wanted on H (value 0.45 against a
cost of 0.14). Trials with one marked and one blank stone, wrong readings of the kind, and learning to read marks are left out.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SEEDS, MAIN, CLOSE, COST, ACTS, LOOK_ACTS = 200, 300, 0.2, 0.14, 30, 28
START, WEIGHT, DECAY, EXPLORE = 0.3, 2.0, 0.97, 0.10
P = {'V': (0.98, 0.98), 'H': (0.50, 0.95), 'N': (0.50, 0.50)}


def saved_gaps():
    out = {'marked': [], 'covered': []}
    for p in sorted((HERE / 'results' / 'lesson2').glob('seed*/seed.json')):
        for t in json.loads(p.read_text(encoding='utf-8'))['tests']:
            key = {'never': 'marked', 'covered': 'covered'}.get(t['arm'])
            if key:
                c = (t['decision'].get('look') or {}).get('first') or t['decision']['candidates']
                v = sorted((x['value'] for x in c), reverse=True); out[key].append(v[0] - v[1])
    return {k: np.array(v) for k, v in out.items()}


def trials(plan, gaps, rng):
    """[(type, kind, gap, right without a look, right after one, how much the look moves the gap)] in the given order."""
    out = []
    for typ, kind in plan:
        g = rng.choice(gaps['marked' if typ == 'V' else 'covered']); first = rng.random() < P[typ][0]
        after = first if typ == 'V' else rng.random() < P[typ][1]              # V: the look shows nothing new
        g2 = rng.choice(gaps['covered' if typ == 'N' else 'marked']); same = first == after
        out.append((typ, kind, float(g), bool(first), bool(after), float(abs((g2 if same else -g2) - g))))
    return out


class Never:
    def __init__(self, rng): self.rng = rng
    def look(self, kind, gap): return False
    def seen(self, kind, gap, looked, right, moved): pass


class Always(Never):
    def look(self, kind, gap): return True


class Reflex(Never):
    def look(self, kind, gap): return gap < CLOSE


class Fixed(Never):
    shift, n = START, WEIGHT
    def look(self, kind, gap): return 0.5 * max(0.0, self.shift - gap) - 0.05 > 0


class Today(Fixed):
    def seen(self, kind, gap, looked, right, moved):
        if looked:
            self.shift = (self.shift * self.n + moved) / (self.n + 1); self.n += 1


class Rate(Never):
    def __init__(self, rng): self.t = {}
    def look(self, kind, gap):
        s, n = self.t.get(kind, (0, 0))
        return gap < CLOSE and (WEIGHT * (0.5 + START) + s) / (WEIGHT + n) - 0.5 > COST
    def seen(self, kind, gap, looked, right, moved):
        if looked and gap < CLOSE:
            s, n = self.t.get(kind, (0, 0)); self.t[kind] = (s + right, n + 1)


class Learned(Never):
    def __init__(self, rng):
        self.rng, self.t, self.pool, self.base = rng, {}, [0.0, 0.0], [0.0, 0.0]
    def value(self, kind, gap):
        pool = (WEIGHT * (0.5 + START) + self.pool[0]) / (WEIGHT + self.pool[1]); s, w = self.t.get(kind, (0.0, 0.0))
        without = (WEIGHT * 0.5 + self.base[0]) / (WEIGHT + self.base[1])
        return max(0.0, 1 - gap / 0.5) * ((WEIGHT * pool + s) / (WEIGHT + w) - without)
    def look(self, kind, gap):
        return self.value(kind, gap) > COST or (gap < CLOSE and self.rng.random() < EXPLORE)
    def seen(self, kind, gap, looked, right, moved):
        if gap >= CLOSE:
            return
        if looked:
            s, w = self.t.get(kind, (0.0, 0.0)); self.t[kind] = (DECAY * s + right, DECAY * w + 1)
            self.pool[0] += right; self.pool[1] += 1
        else:
            self.base[0] += right; self.base[1] += 1


ARMS = {'never': Never, 'always': Always, 'reflex': Reflex, 'fixed': Fixed, 'today': Today, 'rate': Rate, 'learned': Learned}


def live(mind, tr):
    """What she did: arrays looked, right."""
    lk, rt = [], []
    for typ, kind, gap, first, after, moved in tr:
        a = bool(mind.look(kind, gap)); r = after if a else first
        mind.seen(kind, gap, a, r, moved); lk.append(a); rt.append(r)
    return np.array(lk), np.array(rt)


def shuffled(rng, parts):
    plan = [x for x, n in parts for _ in range(n)]; rng.shuffle(plan); return [tuple(x) for x in plan]


def interval(x, rng, fn=lambda a: a.mean(0)):
    x = np.asarray(x, float); d = [fn(x[rng.integers(0, len(x), len(x))]) for _ in range(4000)]
    return [round(float(v), 4) for v in (fn(x), np.quantile(d, .025), np.quantile(d, .975))]


def main():
    t0 = time.time(); gaps = saved_gaps(); assert (len(gaps['marked']), len(gaps['covered'])) == (48, 48)
    rec = {a: {k: [] for k in ('per100', 'right', 'looks', 'late', 'type_looks', 'forget', 'new', 'learning')} for a in ARMS}
    for seed in range(SEEDS):
        rng = np.random.default_rng([6, seed])
        main_tr = trials(shuffled(rng, [(('V', 'grey'), 75), (('V', 'dark'), 75), (('H', 'grey'), 75), (('N', 'dark'), 75)]), gaps, rng)
        forget_tr = trials([('N', 'dark')] * 60 + shuffled(rng, [(('H', 'dark'), 80), (('H', 'red'), 80)]), gaps, rng)
        new_tr = trials(shuffled(rng, [(('H', 'red'), 30), (('N', 'blue'), 30)]), gaps, rng)
        for a, cls in ARMS.items():
            m = cls(np.random.default_rng([7, seed])); lk, rt = live(m, main_tr); r = rec[a]; typ = np.array([t[0] for t in main_tr])
            acts = ACTS * len(lk) + LOOK_ACTS * lk.sum(); r['per100'].append(100 * rt.sum() / acts); r['right'].append(rt.mean()); r['looks'].append(lk.mean())
            r['type_looks'].append([lk[typ == t].mean() for t in 'VHN'])
            c = np.cumsum(lk); start = min(150, int(np.argmax(c >= 20)) + 1 if c[-1] >= 20 else 150); late = np.arange(len(lk)) >= start
            r['late'].append([lk[late & (typ == t)].mean() for t in 'HN'])
            nt = [t[1] for t in new_tr]; nl, _ = live(m, new_tr)                                  # the same mind goes on
            r['new'].append([f for k in ('red', 'blue') for x in [nl[[i for i, q in enumerate(nt) if q == k]]] for f in (x[0], x[:5].mean(), x[-10:].mean())])
            fl, _ = live(cls(np.random.default_rng([8, seed])), forget_tr); fk = np.array([t[1] for t in forget_tr]); ph = np.arange(len(fl)) >= 60
            d, e = fl[ph & (fk == 'dark')], fl[ph & (fk == 'red')]
            r['forget'].append([fl[:60].mean(), fl[40:60].mean(), d[-40:].mean(), e[-40:].mean(), float(d[-40:].sum() == 0), float(e[-40:].sum() == 0)])
    b = np.random.default_rng(99); out = {'arms': {}, 'rule': {}}
    for a, r in rec.items():
        T, L, F, N = (np.mean(r[k], 0) for k in ('type_looks', 'late', 'forget', 'new'))
        out['arms'][a] = {'right_per_100_acts': interval(r['per100'], b), 'right': round(float(np.mean(r['right'])), 4), 'looks': round(float(np.mean(r['looks'])), 4),
                          'looks_V_H_N': T.round(3).tolist(), 'late_looks_H_N': L.round(3).tolist(),
                          'forgetting': dict(zip(('N_all', 'N_last20', 'dark_H_last40', 'red_H_last40', 'dark_stopped_for_good', 'red_stopped_for_good'), F.round(3).tolist())),
                          'new_kind': dict(zip(('red_H_first', 'red_H_first5', 'red_H_last10', 'blue_N_first', 'blue_N_first5', 'blue_N_last10'), N.round(3).tolist()))}
    def paired(x, y): return interval(np.array(rec[x]['per100']) - np.array(rec[y]['per100']), b)
    for x in ('learned', 'rate'):
        late = np.array(rec[x]['late']); h = float(late[:, 0].mean())
        ratio = interval(late, b, lambda a: a[:, 1].mean() / max(a[:, 0].mean(), 1e-9)); vf, vr = paired(x, 'fixed'), paired(x, 'reflex')
        out['rule'][x] = {'N_over_H': ratio, 'H_looks': round(h, 4), 'minus_fixed': vf, 'minus_reflex': vr,
                          'C1': ratio[2] < 0.5 and h >= 0.80, 'C2': vf[1] > 0, 'C3': vr[1] > 0}
        out['rule'][x]['pass'] = all(out['rule'][x][c] for c in ('C1', 'C2', 'C3'))
    lr = paired('learned', 'rate'); ok = {x: out['rule'][x]['pass'] for x in ('learned', 'rate')}
    out['learned_minus_rate'] = lr
    out['verdict'] = 'STOP' if not any(ok.values()) else 'learned' if ok['learned'] and (not ok['rate'] or lr[1] > 0) else 'rate'
    out['seconds'] = round(time.time() - t0, 1)
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
