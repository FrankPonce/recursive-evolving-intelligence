# TRACKER-SEL: per-event selection between geometric tracking and a learned tracker (next cycle, item 4)

Preregistration, frozen 2026-12-22, before any headroom number is computed. One iteration. Development material only:
the saved LIQUID-1 data and models (rei-build/lq1/out/results/liquid1, Verda run of 6319920). There is no new training.

## Question
LIQUID-1 found that EDEN-1's geometric carry wins short and regular occlusions while the learned GRU wins long
absences. That result is in experiments/LIQUID-1/RESULT.md (geometric pooled median 1,775 mm, GRU 2,413; long occlusion
geometric 22,861 vs GRU 5,115).

How much would an ORACLE gain over the best single tracker if it picked, per event, whichever of geometric and GRU was
closer? And if the gain is real, how much of it can a cheap selector recover using only information available before
the object reappears?

## Data
- LIQUID-1's per-event predictions were not saved; train.py wrote per-condition summaries only. They are regenerated
  by inference with the saved weights (models/gru.pt) on the saved events (data/val.pkl, data/test.pkl), using
  LIQUID-1's own code (experiments/LIQUID-1/train.py `net_errors`, rei/liquid/baselines.py). The script first checks
  that the regenerated per-condition medians equal LIQUID-1's metrics.json (to 0.1 mm).
- Events are LIQUID-1's: natural reappearances, and synthetic occlusions of 5 / 20 / 60 frames.
  - TEST: 51,936 events, kinematic world plus EDEN-1 planet (3 world seeds).
  - VALIDATION: 11,702 events, kinematic only.
- Constant velocity, LSTM and CfC-32 errors are also computed and reported descriptively.

## Decision rule 1: is there real headroom? (TEST events; computed once)
- best single = whichever of geometric and GRU has the lower pooled median error.
- oracle = per-event min(error_geometric, error_GRU).
- H = 1 - median(oracle) / median(best single).
- A = median(best single) - median(oracle), in mm.

**REAL HEADROOM if and only if H >= 0.25 AND A >= 250 mm.** Otherwise the item closes with "no actionable headroom", and
no selector is evaluated.

Reported either way (descriptive): H and A, plus p90 values,
- by gap: synthetic spans 5 / 20 / 60; natural gaps of fewer than 10, 10-29, and 30 or more ticks;
- for the planet events, and for kinematic moving vs static.

The share of events where the GRU is closer is also reported, plus the 3-way oracle over geometric, constant velocity
and GRU.

## Decision rule 2: the selector (only if rule 1 says REAL HEADROOM)
**Inputs** (known before reappearance, per event; computed from the sequence up to the frame before k_end):
- ticks unseen;
- frames unseen;
- distance walked while unseen (proprioception);
- turn steps while unseen;
- the share of unseen frames with a well-conditioned scene-motion fit (fit quality);
- the share of the 5 frames before the object was lost that had a well-conditioned fit;
- the irregular-sampling indicator (mean ticks per frame > 1 while unseen).

Excluded: the moving label, the source (planet vs kinematic) and the event type (natural vs synthetic) are not REI's
information.

**Model:** a decision tree of depth 3 or less, chosen on VALIDATION events only (kinematic). Its leaves pick geometric or
GRU. Splits are thresholds at feature quantiles (deciles), and the tree minimizes the sum of log(1 + chosen error).
Validation and test are disjoint worlds (seeds 50000+ vs 90000+ / planet 101-103). The planet is never seen in fitting.

**The selector CAPTURES HEADROOM if and only if, on TEST:**
- (a) its pooled median error is at most median(best single) - 0.5 x A, i.e. it recovers at least half the oracle gap;
- (b) planet guard: its planet median is at most max(1.10 x the best single tracker's planet median, that median +
  50 mm).

## Third option (design only; not measured in this iteration)
"Turn and reacquire a landmark": instead of predicting where the lost object is, REI turns toward where it expects a
known static landmark, re-anchors its self-motion on it, and then searches for the object. This can only be judged by
acting in a world. The criterion is frames, or work units, until the object is seen again, compared with searching at
the predicted position.

The saved LIQUID-1 events contain no interventions, so this option needs its own episode harness and frozen rule in a
later item. It is recorded here, not tested.

## Disclosures
- These numbers rest on LIQUID-1's kinematic world (ours) and 3 planet seeds.
- The oracle uses the test labels by definition; it is an upper bound, not a method.
- Selector fitting uses validation events only.
