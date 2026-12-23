# META-1 v2: a suite-level work pool and a wrong-fit-protecting MH2 policy (frozen rule, one iteration)

**Status:** frozen 2026-12-21, after Stage C (RESULT-C.md) and before the v2 model was trained or any v2 run. The design
was approved by the main session for one iteration. Branch `claude/meta-1c`.

## Why v2 (RESULT-C.md)

Stage C failed for two separable reasons:
1. **The uniform 13 s allowance overspent on dev.** Every unsolved task consumes its whole allowance, and dev's solve
   rate (31%) is half the generated tasks' (60%).
2. **Skipping MH2 removed its wrong-fit protection.** On dev83 c070 / c116 / c026, MH2 replaced a wrong compose1
   incumbent with a hidden-valid program. The Stage B model, trained on a correctness label with 2 positives, could
   not see that.

## The policy (extra `META1V2`, model `rei/meta1_mh2_policy_v2.json`)

- **Label:** "MH2 replaces the incumbent" (`mh.replaced` in the default's rows), on Stage A's generated train split,
  every budget, applicable samples (the solve without MH2 found a program).
  - On generated tasks this label is dense (about 38 per 310 solved tasks per budget), unlike correctness changes
    (3).
  - A replacement is where MH2's protection lives. On dev, replacements correct wrong fits (P1, RESULT-C).
- **Model:** logistic, class-weighted, L2, the same 26 decision-time features and code as Stage B (`analyze.py`
  `fit_logistic`); training script `experiments/META-1/train_v2.py`.
- **Decision:** run MH2 if and only if P(replace) ≥ τ = **0.05**. MH2 is skipped only where it is predicted to act
  less than once in 20 solves.
  - Every likely replacement is treated as potential protection.
  - τ is fixed here, not tuned on any data, generated or dev.

## The work pool (bench_mode `--pool-ledger DIR --pool-cap S`)

The fixed policy runs first, on the same tasks, with the same workers and task order. Its per-task cost is the ledger:
work units in work runs, seconds in wall runs.

The learned policy then processes each worker's tasks in the same deterministic order, keeping a bank (starts at 0):
- before task j: bonus_j = min(cap, max(0, bank) / n_remaining_j), and allowance_j = base + bonus_j;
- after task j: bank += ledger_j − spent_j.

So work saved on a task (mainly a skipped MH2 on a solved task) is banked and handed to later tasks. Only unsolved
tasks consume their bonus: NC2 takes the leftover, while solved tasks with MH2 skipped stop early.

**cap = 1.0 s.** The default's budget curve on generated tasks rose only between 10 and 10.5 s (170 → 176, flat to 13 s;
RESULT-AB). That is the "near the boundary" evidence; 1 s covers it with margin.

**Matched work, and its one exception.** A bonus is paid only out of a positive bank, so cumulative spend stays at or
below the ledger's. The exception: a task whose ledger cost is below its base allowance (the fixed policy solved it)
may, under the slightly larger allowance (stage caps scale with it), take a different and longer path. That overspend
is recorded per task. After it, bonuses stop until the bank recovers. Condition 1 still decides.

The ledger reads only the fixed policy's costs, never an outcome. In deployment, the ledger's role would be played by
a suite budget. Here it makes the comparison exact.

## Run (`experiments/META-1/verda_meta1_c2.sh`, SMOKE=1 first)

**Equal work:**
- fixed (the default) at work 10 s on dev592, dev83 and SM55;
- then learned (META1V2) at base work 10 s with `--pool-ledger` pointing at the fixed run of the same set and
  `--pool-cap 1.0`.

**Equal latency (wall dev83):**
- order F1, L1, L2, F2, F3, L3;
- fixed at wall 10 s; learned at base wall 10 s with the pool ledger taken from F1's per-task wall seconds (cap 1.0 s).

`--arm-order rotate` is passed throughout. Each invocation has one arm, so the interleaving across runs is what
alternates order.

## Frozen rule (the six conditions of PREREG.md Stage C)

Learned with the pool vs fixed; adopt only if all hold:
1. the learned policy's total work over the three sets does not exceed the fixed policy's;
2. hidden-valid is not lower on any set;
3. hidden-valid is higher in total;
4. wrong fits are not higher in total;
5. the median of the learned policy's total wall seconds over its three runs is at most the fixed policy's median;
6. the median wall hidden-valid is not lower.

If any condition fails, META1V2 stays opt-in. This is the last META-1 iteration for MH2 under this design.

**Reported regardless:**
- the v2 model's generated held-out statistics: skip rate, replacements kept, replacements skipped;
- per task: bonus, bank and pool overspend;
- MH2 skipped / run;
- per-task differences;
- whether dev83 c070 / c116 / c026 keep MH2.
