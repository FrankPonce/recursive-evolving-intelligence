# EFFORT-1 test: give the work bank's bonus only to tasks predicted to benefit (frozen rule, one run)

**Status:** frozen 2026-12-22, after RESULT-ESTIMATE.md chose **budget-up**, and before the test's model was trained
or anything was run. Branch `claude/effort-value`, from main ddfa933.

## Why this test

The estimate found that more allowance pays on a small set of tasks that a predictor can recognize in advance, on
generated tasks. Main's default already has a per-Rei work bank (META1V2, `rei/meta1.bank_installed`). Today it pays
every solve the same bonus, min(1 s, bank / 10), funded by skipped MH2 work.

The test changes **who receives that bonus**, and nothing else:
- a task the budget predictor flags receives the bonus exactly as today;
- an unflagged task receives none, and the bank keeps it for later solves.

The bank's deposits and withdrawals are unchanged, so total work stays funded by the same savings: equal work by
construction, as before.

## The predictor (`rei/meta1_budget_target.json`, trained by `train_target.py`)

- **Data:** META-1 Stage A's generated tasks, all of them (FIT and EVAL; the estimate is done). The budget-up samples
  are default at B ∈ {10.5, 11, 11.5, 12, 13} vs default at 10 s, same run.
- **Label:** V > 0 with the estimate's V and λ.
- **Features:** the 12 visible-case task features only (`meta1.task_features`). The decision is taken before the
  solve starts, so no route or solve features are used.
- **Model:** logistic, class-weighted, L2 (META-1 `fit_logistic`); flag if and only if P ≥ 0.5.
- **No dev material** is used to train it.

## Arms and runs (`verda_effort1.sh`, SMOKE=1 first)

- `NEW+ALL+M2r+W2`: today's default (uniform bonus).
- `NEW+ALL+M2r+W2+BANKT`: the default with the targeted bonus (extra `BANKT`).

Both arms in every invocation, `--arm-order rotate`:
- work 10 s on dev592, dev83 and SM55;
- wall 10 s on dev83, three independent runs.

## Frozen rule

BANKT enters the default only if all of these hold, vs today's default:
1. hidden-valid is not lower on any work set;
2. hidden-valid is higher in total;
3. total wrong fits are not higher;
4. total work units are not higher;
5. the median, over the three wall runs, of total wall seconds on dev83 is not higher;
6. the median wall hidden-valid on dev83 is not lower.

Otherwise BANKT stays an opt-in extra, with the record.

**Expected, stated before the run:** the bank on dev is small (META1V2 skipped MH2 on about 15 % of decisions), so the
most likely outcome is a tie, which fails condition 2. One run, one iteration.

**Reported regardless:**
- flagged / unflagged tasks per set;
- bonus paid per arm;
- per-task differences;
- the bank at the end of each worker.
