# META-1: counterfactual computation selection (frozen rule)

**Status:** frozen 2026-12-21, before any META-1 data had been collected. Owner directive META-1, priority P0.

Branch `claude/meta-1`, on top of `claude/nc2-default` 119ebe2 (main 6e268f6 plus NC2 v2 in the default). The fixed
policy is that default: D_COVER4 routed specialist, MH2V selection, NC2 after an ordinary failure, TEACH, and
LIB-BOUND (lifelong only).

## Question

Of three computation decisions REI makes inside a solve, which has recoverable headroom? Can a small learned
predictor of each action's **incremental** correctness and cost beat the fixed policy at equal work, and separately at
equal latency? It predicts the increment, not task difficulty (the MBX lesson).

| decision | action | removing it (paired arm) | applicable when |
|---|---|---|---|
| mh2 | after an incumbent: generate and select alternatives (MH2V) | `-noMH2V` | the solve without MH2V found a program |
| nc2 | after an ordinary failure: run NC2 on the leftover | `-preNC2` | the solve without NC2 found nothing |
| spec | activate the COVER-4 specialist instead of the ordinary allocation | `-noSPEC` | rei/sm_router.py routed the task |

**What the dev records already show (context, not used for any decision):** at work 10 s, under a fixed per-task
allowance, none of the three has correctness to recover.
- MH2: no wrong fit had a hidden-valid alternative group.
- NC2: stopping cannot add an answer.
- COND activation: 0 gains.

The headroom is compute spent on actions that return nothing. NC2 runs on 352 dev tasks and finds 2, at about +8%
work and +59% wall time. Compute saved there becomes correctness only when it is reinvested. So META-1 compares
policies at **matched total work**: a policy that skips actions may use a larger per-task allowance, as long as its
total work over the task set does not exceed the fixed policy's at 10 s. Latency is handled the same way with wall
time.

## Data: paired outcomes from identical states, on generated tasks only

- **Tasks:** `experiments/META-1/gen_tasks.py`.
  - TEACH families at seed 1;
  - NEURO-C2-style programs at seeds from 90001, with hidden cases from executing the known program;
  - SM-0 random machines at seeds from 7001, in every format.
  - Each task has 8 or 24 visible cases and 12 hidden. Generated tasks that reproduce an evaluation task's visible
    outputs are excluded with TEACH's filter, and dev machines are skipped.
  - The split is fixed by a sha256 rule on the id: 1 in 3 held out.
  - **Dev hidden cases are never used before Stage C.**
- **Paired states:** each task runs in the default and in each "action removed" arm under the same work allowance,
  from a fresh state. Work-budget runs are deterministic: identical rows across runs and executors. So the two arms
  share the identical ordinary prefix, and their difference is exactly the action's increment
  (Δ hidden-valid, Δ wrong fits) and cost (Δ work units).
- **Budgets:** 10, 10.5, 11, 11.5, 12 and 13 reference seconds, every arm (`verda_meta1_a.sh`; `--arm-order rotate`).

## Stage A: which decision? (`analyze.py`, train split)

For each decision, the oracle policy runs the action exactly when it improves (Δhv, −Δwrong, −Δunits)
lexicographically.
- Its **matched budget** is the largest grid budget at which its total work does not exceed the fixed policy's total
  at 10 s.
- **Headroom** = oracle hidden-valid at its matched budget − fixed hidden-valid at 10 s.

The decision with the largest headroom is pursued; ties go to the larger share of work spent on zero-increment runs.

**If no decision has headroom ≥ 2 tasks** on the train split, META-1 stops at Stage A and reports the numbers.

## Stage B: predictor and offline gate (`analyze.py`)

**Features**, decision-time information only:
- visible-case task structure;
- for mh2 / nc2, the solve without the action up to the decision point: work used as a fraction of the allowance, the
  route, the number of searches, and for mh2 the incumbent's size and route;
- for spec, only the route, because activation precedes the solve.

No dev material, ids or benchmark names.

**Models** (numpy), trained on the train split over every budget, applicable samples only:
- logistic P(gain) and P(loss), class-weighted, L2;
- linear E[Δunits].

**Policy:** run the action if and only if P(gain) − P(loss) ≥ λ · max(0, E[Δunits]).
- λ is the default's marginal hidden-valid per work unit, from its own train-split budget curve between 10 and 12 s.
  It is not tuned on any evaluation material.

**Offline gate, generated held-out split.** At its matched budget (the largest grid budget with total held-out work
≤ the fixed policy's held-out work at 10 s), the learned policy must:
1. have strictly higher hidden-valid than the fixed policy at 10 s;
2. have no more wrong fits.

If the gate fails, META-1 is recorded and there is no Stage C.

## Stage C: dev confirmation (only if Stage B passes; frozen now)

The online policy is built for the chosen decision. It computes the same features at the decision point, loads the
Stage B model, and runs inside the same arm. It uses the allowance B_L, the learned policy's matched budget from the
generated held-out split.

**Equal work:** fixed (default at work 10 s) vs learned (at work B_L) on dev592, dev83 and SM55. Adopt only if all hold:
1. the learned policy's total work units over the three sets do not exceed the fixed policy's (matched work);
2. hidden-valid is not lower on any set;
3. hidden-valid is higher in total;
4. wrong fits are not higher in total.

**Equal latency:** wall on dev83, fixed at wall 10 s vs learned at wall 10 × B_L / 10 s, three runs each. The runs are
interleaved (fixed, learned, learned, fixed, fixed, learned) because of the first-arm effect recorded in NEURO-C2
RESULT4.md. Adopt only if both hold:
5. the median of the learned policy's total wall seconds is at most the fixed policy's median;
6. the median hidden-valid is not lower.

The policy enters the default only if conditions 1–6 all hold. Otherwise it stays opt-in and the record says which
condition failed.

**Reported regardless:**
- Stage A's table for all three decisions;
- the default's budget curve and λ;
- the oracle and learned policies on both splits;
- how often the action runs under the learned policy;
- in Stage C, per-task differences.
