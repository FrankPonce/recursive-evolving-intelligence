# DEV-2: can REI learn how to spend her own search time? (development plan)

Written 2026-12-17, before any DEV-2 run. Follows DEV-1 (`experiments/DEV-1-solver-ablation/RESULT.md`). **Development
only, not confirmatory.**

## Why

In DEV-1, `Rei` (REI's default solver) gave its library-using components a fixed 50 % of each task's budget: deduce
20 % and bidir 30 %. The recursive library added only +2 at L2-L3 inside `Rei`, against +19 inside AB-2's solver,
which gives them 100 %. If the overlap with REI-best's memory explains the gap, more time won't help; if the time
share does, it will. The self-improving answer is to let REI set the shares from her own experience: credit a
component for every task it solves, then shift budget toward it.

## Policies (`Rei(policy=...)`, `rei/solver.py`)

| policy | deduce | bidir | REI-best |
|---|---|---|---|
| `fixed` | 20 % | 30 % | the rest (DEV-1's default, arm `rei:recursive`) |
| `libshare` | 25 % | 50 % | the rest (hand-set; not tuned on data) |
| `adaptive` | learned | learned | the rest |

`adaptive` is learned from experience. Each component c (deduce, bidir, REI-best) has a credit that starts at its
`fixed` share × 5 pseudo-solves and grows by 1 for every task it solves for REI. The share is
0.1 + 0.7 × credit_c / Σ credit, updated after every task. Nothing about the tasks is hand-coded.

## Material

Three fresh development families, K0, K1 and K2, written blind by Sonnet subagents from the unchanged brief and passed
by `validate-v2.py`. They are in `D:/automata-eval/ab1/dev3/`, with hashes in `RESULT.md`. J0-J2 and G0 have now been
tuned on, and are not used.

## Arms

All arms are run with `experiments/DEV-1-solver-ablation/ablate.py` at 10 s per task and 5 workers, one stream per
(family, arm):
- `rei:none`;
- `rei:recursive` (`fixed`);
- `rei:libshare`;
- `rei:adaptive`.

## Decision rule (fixed before the run; K0-K2 only)

1. **REI's default policy.** Take the policy with the most L1-L3 solves. A policy other than `fixed` is adopted only
   if it beats `fixed` by at least 3. If `adaptive` and `libshare` are within 2 of each other, `adaptive` is preferred,
   because it is learned rather than hand-set. Otherwise `fixed` stays.
2. **Replication of DEV-1 rule 2 on fresh material.** `rei:recursive` − `rei:none` at L2-L3 is reported, and must be
   > 0 for the library to stay part of the default.
3. **Descriptive:**
   - each policy's library increment over `rei:none` (L2-L3);
   - the adaptive arm's final shares;
   - which component solves what;
   - controls.
