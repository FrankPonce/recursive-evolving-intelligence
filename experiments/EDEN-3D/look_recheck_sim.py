"""LOOK-VALUE 2: the plain per-kind count plus a rare re-check. The last simulation on this question.
Frozen in the commit that adds this file, before any result. Run once. numpy only; trials, costs and arms come from
look_value_sim.py (57ecd25), unchanged.

    OMP_NUM_THREADS=1 py -3.12 -I experiments/EDEN-3D/look_recheck_sim.py OUT_JSON        (under a minute, one process)

RE-CHECK, one mechanism with two constants, chosen by hand and not varied. While the count says "do not look at this kind":
  every close call she skips is numbered; after 10 skipped ones she looks at the next one; the outcome does not enter the
  count; 3 such looks in a row that ended right clear the count of that kind (it starts again as for a new kind).
  10: about one look in eleven close calls, a price she can afford (below). 3: by chance 1 in 8, by a useful look 0.86.
  Re-checks stay out of the count so that a long useless stretch does not make later learning slower.

ARMS on the same trials: count (Rate, as adopted), recheck, fixed (today's rule at 0.3, for reference).
STREAMS, 400 seeds, random streams not used before
  still   1,000 trials, a quarter each V grey, V dark, H grey, N dark; nothing ever changes
  switch  60 N dark, then 200 trials, half H dark, half H red (red never met), random order
  long    the same after 300 N dark
  mirror  100 H dark, then 100 N dark: the opposite change
  new     fresh mind, 60 trials, half H red, half N blue, random order

CONDITIONS, 95 % intervals over seeds (4,000 resamples); all must hold
  (a) still, all 1,000 trials: right per 100 acts, recheck minus count, lower end > -0.06.
      Why 0.06: it equals about 0.95 extra acts per trial (2.6 % of 36), worth 0.005 right choices at the price of a look
      (0.14 per 28 acts). A kind she wrongly gave up on costs about 0.45 x 0.82 - 0.14 = 0.23 per trial. So the price is repaid
      if about 1 trial in 50 concerns such a kind.
  (b) switch: in dark trials 81 to 100 after the change she looks at 10 or more of the 20 (at most about 17 are close calls), in
      over 80 % of the runs (lower end > 0.80)
  (c) still, after her 20th look or trial 150: looks at >= 0.80 of H trials (lower end), and at <= 0.15 of N trials (upper end)
VERDICT. PASS if (a), (b) and (c) hold: recheck is taken. If not: the plain count is taken for lesson 6, where nothing changes
  between trials, provided it meets (c) itself; if it does not either, STOP.
Expected by hand, before the run: H 0.84 (0.854 is the ceiling: 41 of the 48 saved covered gaps are below 0.2), N 0.13, loss
  about 0.04, resumed after about 45 dark trials in about 0.9 of the runs. (c) and (a) could go either way.
REPORTED, not part of the rule: what happens at the edge of 0.80 (H looks per close call, share of runs under 0.80, runs that
  gave up on H grey at some time), still in blocks of 250 trials, long, mirror and new.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from look_value_sim import CLOSE, COST, START, WEIGHT, ACTS, LOOK_ACTS, Fixed, Rate, interval, live, saved_gaps, shuffled, trials  # noqa: E402

SEEDS, SKIP, RUN = 400, 10, 3


class Recheck(Rate):
    """Rate, and while a kind is given up: one look after SKIP skipped close calls; RUN right ones in a row clear its count."""

    def __init__(self, rng):
        super().__init__(rng); self.skipped, self.row, self.gave_up = {}, {}, set()

    def look(self, kind, gap):
        if gap >= CLOSE:
            return False
        if super().look(kind, gap):
            return True
        self.gave_up.add(kind)
        return self.skipped.get(kind, 0) >= SKIP

    def seen(self, kind, gap, looked, right, moved):
        if gap >= CLOSE:
            return
        if Rate.look(self, kind, gap):                      # not given up: the plain count
            super().seen(kind, gap, looked, right, moved)
        elif not looked:
            self.skipped[kind] = self.skipped.get(kind, 0) + 1
        else:                                               # a re-check
            self.skipped[kind] = 0; self.row[kind] = self.row.get(kind, 0) + 1 if right else 0
            if self.row[kind] >= RUN:
                self.t.pop(kind, None); self.row[kind] = 0


ARMS = {'count': Rate, 'recheck': Recheck, 'fixed': Fixed}


def main():
    t0 = time.time(); gaps = saved_gaps(); names = ('per100', 'still', 'edge', 'blocks', 'switch', 'long', 'mirror', 'new')
    rec = {a: {k: [] for k in names} for a in ARMS}
    for seed in range(SEEDS):
        rng = np.random.default_rng([26, seed]); q = 250
        tr = {'still': trials(shuffled(rng, [(('V', 'grey'), q), (('V', 'dark'), q), (('H', 'grey'), q), (('N', 'dark'), q)]), gaps, rng)}
        for name, n in (('switch', 60), ('long', 300)):
            tr[name] = trials([('N', 'dark')] * n + shuffled(rng, [(('H', 'dark'), 100), (('H', 'red'), 100)]), gaps, rng)
        tr['mirror'] = trials([('H', 'dark')] * 100 + [('N', 'dark')] * 100, gaps, rng)
        tr['new'] = trials(shuffled(rng, [(('H', 'red'), 30), (('N', 'blue'), 30)]), gaps, rng)
        for a, cls in ARMS.items():
            r = rec[a]; L = {}
            for name, t in tr.items():
                L[name], right = live(cls(np.random.default_rng([27, seed])), t)
                if name == 'still':
                    acts = ACTS + LOOK_ACTS * L[name]; r['per100'].append(100 * right.sum() / acts.sum())
                    blocks = [100 * right[i:i + q].sum() / acts[i:i + q].sum() for i in range(0, 1000, q)]
            lk = L['still']; typ = np.array([x[0] for x in tr['still']]); close = np.array([x[2] < CLOSE for x in tr['still']])
            c = np.cumsum(lk); start = min(150, int(np.argmax(c >= 20)) + 1 if c[-1] >= 20 else 150); late = np.arange(1000) >= start
            r['still'].append([lk[late & (typ == k)].mean() for k in 'HN'])
            hc = late & (typ == 'H') & close; r['edge'].append([lk[hc].mean(), float(lk[late & (typ == 'H')].mean() < 0.80), float((~lk[hc]).any())])
            r['blocks'].append(blocks + [lk[(typ == 'N') & (np.arange(1000) // q == b)].mean() for b in range(4)])
            for name, n in (('switch', 60), ('long', 300)):
                kind = np.array([x[1] for x in tr[name][n:]]); after = L[name][n:]; d, e = after[kind == 'dark'], after[kind == 'red']
                r[name].append([float(d[80:].sum() >= 10), d[80:].mean(), d[:20].mean(), d[40:60].mean(), e[80:].mean(), float(d.sum() == 0)])
            m = L['mirror']; r['mirror'].append([m[60:100].mean(), m[100:120].mean(), m[180:].mean()])
            nk = np.array([x[1] for x in tr['new']]); r['new'].append([f for k in ('red', 'blue') for x in [L['new'][nk == k]] for f in (x[0], x[-10:].mean())])
    b = np.random.default_rng(98); out = {'arms': {}}
    label = {'edge': ('H_looks_per_close_call', 'runs_under_0.80', 'runs_that_skipped_a_close_H'),
             'blocks': ('per100_1', 'per100_2', 'per100_3', 'per100_4', 'N_looks_1', 'N_looks_2', 'N_looks_3', 'N_looks_4'),
             'switch': ('resumed', 'dark_81_100', 'dark_1_20', 'dark_41_60', 'red_81_100', 'dark_never_again'),
             'mirror': ('H_last40', 'N_first20', 'N_last20'), 'new': ('red_H_first', 'red_H_last10', 'blue_N_first', 'blue_N_last10')}
    label['long'] = label['switch']
    for a, r in rec.items():
        s = np.array(r['still']); out['arms'][a] = {'right_per_100_acts': interval(r['per100'], b), 'H_looks': interval(s[:, 0], b), 'N_looks': interval(s[:, 1], b),
                                                   'resumed': interval([x[0] for x in r['switch']], b),
                                                   **{k: dict(zip(v, np.mean(r[k], 0).round(3).tolist())) for k, v in label.items()}}
    A = out['arms']; loss = interval(np.array(rec['recheck']['per100']) - np.array(rec['count']['per100']), b)
    meets_c = {a: A[a]['H_looks'][1] >= 0.80 and A[a]['N_looks'][2] <= 0.15 for a in ('count', 'recheck')}
    out['recheck_minus_count'] = loss; out['rule'] = {'a': loss[1] > -0.06, 'b': A['recheck']['resumed'][1] > 0.80, 'c': meets_c['recheck'], 'count_meets_c': meets_c['count']}
    out['verdict'] = 'PASS: recheck' if all(out['rule'][k] for k in 'abc') else 'plain count' if meets_c['count'] else 'STOP'
    out['seconds'] = round(time.time() - t0, 1); Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding='utf-8')
    for a, v in A.items():
        print(a); [print('   ', k, x) for k, x in v.items()]
    print({k: out[k] for k in ('recheck_minus_count', 'rule', 'verdict', 'seconds')})


if __name__ == '__main__':
    main()
