# EFFORT-1: result (test frozen in TEST-PLAN.md, 2d6b997; estimate in RESULT-ESTIMATE.md)

**Verdict under the frozen rule:** **BANKT STAYS OPT-IN.** Conditions 1, 2, 5 and 6 fail; 3 and 4 hold. The default is
unchanged. BANKT (the work bank's bonus given only to tasks a budget predictor flags) paid **no bonus at all** on dev,
so this run tested "the default without the bonus" more than it tested targeting.

**Run:**
- commit 66fab36 (archive: claude/effort-value);
- launched by the main session on Verda, AMD EPYC 9655 (Turin) 16V, 8 workers;
- SMOKE=1 first;
- unit gates OK.

Outputs: `D:/Repos/rei-build/eff1/out/results/effort1` and `D:/Repos/rei-build/eff1/out/verda-job.log`. Aggregates
copied to `results/effort1/` (summaries, environment, data hashes and run log; no rows, no task inputs).

| set | default (uniform bonus): hidden-valid / wrong | BANKT: hidden-valid / wrong | work, default vs BANKT (units) |
|---|---|---|---|
| dev592 | 183 / 2 | **182** / 2 | 4.820e14 vs 4.750e14 |
| dev83 | 25 / 6 | 25 / 6 | 5.255e13 vs 5.245e13 |
| SM55 | 36 / 1 | 36 / 1 | |
| **total** | **244 / 9** | **243 / 9** | **5.698e14 vs 5.625e14** |
| wall dev83, 3 runs | 31 / 11 in 458.7, 458.7, 458.4 s (median 31, 458.7 s) | 30 / 11 in 470.6, 469.9, 469.4 s (median 30, 469.9 s) | |

**Rule, as the numbers decide it:**
1. Not lower on any set: **fails** (dev592 183 → 182).
2. Higher in total: **fails** (244 → 243).
3. Wrong fits not higher: holds (9 = 9).
4. Work not higher: holds (5.625e14 < 5.698e14).
5. Median wall not higher: **fails** (469.9 vs 458.7 s).
6. Median wall hidden-valid not lower: **fails** (30 vs 31).

## Correction to the printed summary (frozen `summary.py` not edited, nothing rerun)

`summary.py` prints conditions 3 and 4 as failed. It computes them as `ok and …`, where `ok` is condition 1's result,
so a failed condition 1 drags both down. The script was adapted from META-1's `summary_default.py`, where the same
pattern was harmless because condition 1 held.

From the numbers in the same `summary.json`, both hold: wrong fits 9 = 9, and units 5.625e14 < 5.698e14. The
conditions actually failed are 1, 2, 5 and 6. The verdict is unchanged.

## The one lost work task: dev592 S1A:S1-A-L1-12

- The default solved it via conceptgraph with a bonus from its uniform bank.
- Under BANKT the predictor did not flag it (P = 0.018, threshold 0.5), so it got no bonus and went unsolved. BANKT's
  bank held 1.99 s at that point.
- This is one of the tasks a larger allowance solves: META-1 Stage C solved it at 11.8 s of work.
- So the predictor missed exactly the kind of dev task it was meant to find.

## Why no bonus was paid (as far as the rows show)

- **dev592 and SM55:** the predictor never reached its threshold. The largest P was 0.242 on dev592 (median 0.034) and
  0.237 on SM55 (median 0.096), so 0 of 647 tasks were flagged. It was trained on generated tasks only (90 positives
  in 2,555), and its signal does not transfer to these dev families.
- **dev83:** 14 of 77 tasks were flagged (P up to 0.96). Every one came early in its worker's task sequence, when that
  worker's BANKT bank was still 0 or slightly negative (−0.0002 s at most, from the meter's one-charge overshoot), so
  min(1 s, bank / 10) paid 0. The bank filled later, but no flagged task came after that.
- **Meanwhile** the default's uniform bank paid 92.0 s on 525 dev592 solves and 1.1 s on 11 dev83 solves. That is
  where its extra solve came from.
- **Deposits were nearly identical in both arms** (dev592 33.7 vs 34.2 s-eq; dev83 3.38 in both): the same MH2 skips,
  27 vs 28 on dev592. Only the spending differed.

## The wall difference

The one task behind 31 vs 30 is `list_functions/c179` in all three runs. The default solved it via compose1 with a
bonus of 0, and BANKT did not. The bonus is not involved.

This is the arm-position effect recorded for this task since NEURO-C2 RESULT4. `--arm-order rotate` rotates arms by
task index, so c179 has the same arm order in every run, and rotation does not remove its effect across repeated runs.
Condition 5's wall-time difference (+11.2 s, 2.4 %) has no task-level explanation in the rows beyond this.

## What it means, and the limits

- **The estimate's choice did not transfer.** budget-up's recoverable benefit (RESULT-ESTIMATE: +16.2 on generated
  EVAL tasks) rested on 4 distinct generated tasks. A predictor fitted to them flags nothing on dev592 or SM55. The
  saved runs could not have shown this in advance, because more budget was never run on dev for any default
  configuration (INVENTORY.md).
- **The uniform bonus earns its keep on dev**, at least here: one solve and one wall task, which targeting removed.
- **Limits:**
  - one run;
  - development material only;
  - the predictor was never exercised with a positive bank on a flagged dev task, so BANKT's targeting itself is
    untested rather than refuted;
  - the arm-position artifact affects the wall condition;
  - the summary-script defect above.
- **Per the one-iteration rule, nothing further is run here.** A future targeting test would need a predictor whose
  positives include dev-like tasks, and a warm bank before the first flagged task. It would get its own frozen rule.
