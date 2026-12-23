# NEURO-C2 run 2: frozen rule (committed before any run-2 result)

**Status:** frozen 2026-12-21, after run 1 (`RESULT1.md`) and before run 2.

## Changes since run 1 (only these)

1. **Placement `unused` (the default; `placement='split'` reproduces run 1).**
   - REI's ordinary solve runs on the full allowance, with uncharged bookkeeping, so it is charged and decided exactly
     as without NEURO-C2.
   - NEURO-C2 runs only when that solve returned no program, on the allowance it left unused.
2. **Scorer v2** (`nc2-feat-v2`):
   - six target-relative value features added (prefix / suffix of the target, shorter than it, element-wise ≤ / ≥ / =);
   - retrained on-policy for 6 iterations × 250 generated tasks from known programs (seed 2). The model file and the
     training log are committed with this rule.

Operators, sampling, type masks, charging and the specialist's internal budget split are unchanged.

## Run

Same as run 1: `experiments/NEURO-C2/verda_neuro_c2.sh`. Arms `NEW+ALL+M2r+W2` (current default) and
`NEW+ALL+M2r+W2+NC2`. Work 10 s on dev592 / dev83 / SM55, plus wall 10 s on dev83. Unit gate as in run 1.

## Frozen rule (unchanged)

NC2 is adopted only if all of these hold:
1. hidden-valid is not lower on any work set;
2. hidden-valid is higher in total;
3. wrong fits are not higher in total;
4. hidden-valid on wall 10 s dev83 is not lower.

**Reported regardless:** NEURO-C2 stage runs, programs found by route `neuro_c2` (hidden-valid or wrong), per-task
gains and losses, and the training log.
