# COND-1: conditional bodies in LANG-2b's body synthesis (development result)

2026-12-20. This acts on the measured bottleneck of SM-0, SM-1 and the planning track: transition bodies of conditional
machines (reset, saturating, track, lock) are outside I1's grammar. Label: development. Code: `rei/induce_cond.py`;
cross1 plugins in `rei/sm_plugins.py`; tests in `tests/test_induce_cond.py`. `rei/induce.py` is unchanged (its sha256
is pinned by the tests).

## Mechanism

`induce_cond.synthesize(rows, targets, grammar, budget)` has the same signature as LANG-2b's `synthesize`, so it is a
drop-in. It plugs into every body synthesis through a scoped `installed()`: I1's hypotheses, the SM hypotheses, and
HOLE-1's `fn` solver, which lang-str's typed synthesize reaches via HOLE-1's SOLVERS registry. Steps:
1. **Plain first.** LANG-2b's synthesizer on all rows, with half of the remaining time. A conditional is never
   preferred to a plain body.
2. **Guard split.** Guards are `v == c`, `v > c` and `v == w` over the grammar's variables. Guards that leave a
   **constant side** come first: the simplest conditionals, such as a reset, a saturation or an absorbing state. Each
   side must keep at least 2 distinct rows, so a guard cannot isolate a single exception. Each side is synthesized
   (constants handled directly, because LANG-2b's synthesizer never returns a bare constant), with nesting to depth 2
   on the false side. The result is `d_ifn(guard, then, else)`.

Two implementation facts mattered:
- each sub-synthesis needs its own LANG-2b `Budget`, because the caller's cumulative candidate cap is otherwise spent
  by the plain attempt;
- the plain attempt must not take the whole share.

Charging: LANG-2b's synthesizer charges as before; guard evaluation charges `generated` and `visits_logical` per row.

## Results (v7, 10 reference seconds, Python reference backend, local, development)

**SM dev v2, 55 tasks** (`experiments/SM-1/results/cond_sm`):

| arm | hidden-valid | T | P | O | C1 | C2 | wrong fits | median work (reference s) |
|---|---|---|---|---|---|---|---|---|
| B1+M2r (SM-1's Stage B arm) | 13 | 3 | 2 | 3 | 5 | 0 | 0 | 8.52 |
| **B1+M2r + conditional bodies** | **23** | 8 | 3 | 4 | 8 | 0 | 1 | 8.18 |

Gains (11):
- symparity2 T and C1;
- reset3 T and O;
- reset5 T;
- satreset4 T and C1;
- lock3a3 C1;
- random3x2s11 P and T;
- random3x3s12 C1.

Loss (1): modk53-C1, out of time.

The wrong fit is track6-T. The 8 visible traces never show the right-wall transition (5, right → 5), and the learned
body is right on every transition it saw. This is an evidence-coverage limit, not memorization.

**Learn-then-plan, 13 machines** (`results/plan_dev_cond`):

| arm (planning over learned programs) | models learned (T) | C2 exact | hidden plans valid (and optimal) |
|---|---|---|---|
| PL (new default schedule) | 4 | 4 | 32 / 108 |
| PLr (rebalanced schedule, no conditionals) | 4 | 4 | 32 / 108 |
| **PLC (rebalanced + conditional bodies)** | **8** | **8** | **64 / 108** |
| oracle model (any of the planning arms) | 12 | 11 | 102 / 108 |

Conditional bodies double the machines REI learns and then plans exactly; they add reset 4 and 5, and saturating 4 and
5. Every learned machine is planned exactly, with 0 wrong fits on T. Still not learned within the budget: track
machines (a two-sided clamp) and random4x2.

## Not yet measured

- The 592 integer-list regression and the ext3 benchmark's COND_ELEM category with the conditional grammar. That needs
  a Verda run (SM-1 harness arms `B1+M2r+C` and `B1+M2r+C+W2`).
- Interaction with WITNESS-2, which has passed its own carry-forward rule.
