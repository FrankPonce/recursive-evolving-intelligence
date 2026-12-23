# HIDE-1: does the near-miss signal have range on real failures? (dated addition; the verdict in RESULT.md is unchanged)

Short wording for HIDE-1, used everywhere (main session, 2026-12-23): "on generated two-step tasks, how near her own
failed search came helps tell the kind of the missing piece; shown over tasks, not yet shown across functions
(19 functions, p 0.105), and no transfer to real failures".

## Stop rule, written 2026-12-23 before any count

The steering test (her predicted kind restricting today's picker) is parked, and the reason recorded, if either holds:
1. fewer than 25 % of the real dev592 failures fall inside the middle 80 % (10th to 90th percentile) of HIDE-1's
   unseen items on the near-miss features;
2. restricting today's picker to M4's predicted kind changes its top six on fewer than 25 % of those failures.

If both pass, a one-page design on generated deeper tasks goes to the main session for the next batch.

## What can be counted from saved rows only

The question allows saved rows only: no solves, no Verda, no dev task opened by the builder.
- **HIDE-1's own features for real failures were not saved.** The transfer step computed them on Verda and wrote only
  `transfer.json` (aggregates). So the exact features (`s:near_exact`, `s:near_sim`) cannot be read for real failures.
- **The nearest saved measure** is FAILURE-PROFILER's `near_miss` (freeze 2a61703; rows and traces in
  `rei-build/fpr`): the best fraction of visible cases matched by a partial program of any stage, the signal that
  when-to-ask's offline check used. It is the same idea as `s:near_exact`, the best share of cases matched exactly, but
  it comes from the solve's own stages, not from the specgap pool.
- There is no saved counterpart of `s:near_sim` (likeness).
- **Item 2 (M4's kind against M3's, and the picker's top six under M4's kind) cannot be counted** from saved rows. It
  needs the features and a picker run on the real failures.

The count below is therefore condition 1 on the proxy only. If the proxy fails condition 1, the steering test is
parked on that ground alone. If it passes, condition 2 needs a small run that saves per-failure predictions, counts
only; that decision is the main session's.

`range_check.py` reads HIDE-1's unseen items (`s:near_exact`, `s:near_sim`) from the saved rows. It reads
FAILURE-PROFILER's `near_miss` with when-to-ask's `offline_check.py` functions for ORACLE-2's 409 failures. It prints
quantiles and shares only.

## Counts (2026-12-23, after the rule was committed at 5236bed)

Output in `results/run1/range_check.json`.

| quantile | HIDE-1 unseen, `s:near_exact` (888 items) | real dev592 failures, FAILURE-PROFILER `near_miss` (409) | HIDE-1 unseen, `s:near_sim` (no real counterpart) |
|---|---|---|---|
| 10th | 0.00 | 0.00 | 0.47 |
| 25th | 0.00 | 0.00 | 0.53 |
| median | **0.25** | **0.00** | 0.65 |
| 75th | 0.50 | 0.25 | 0.79 |
| 90th | 0.75 | 0.50 | 0.92 |
| share at exactly 0 | 29.1 % | **54.0 %** | |

**Condition 1, by the letter: passes.**
- HIDE-1's middle 80 % on near_exact is 0.00 to 0.75, and it includes zero, because 29 % of HIDE-1's items sit there.
- So 406 of 409 real failures (99.3 %) fall inside.

**But the test is weak, and the distributions differ:**
- The interval starts at zero, so "inside" mostly means "at zero", where the feature says least.
- Real failures have median 0 against HIDE-1's 0.25, and 54 % at zero against 29 %.
- The likeness feature, which carries part of the signal, has no real counterpart in saved rows.
- The proxy comes from the solve's stages, not from the specgap pool.

**Condition 2: cannot be counted** from saved rows (see above).

**Decision under the rule: neither part triggers a stop as written, but the rule cannot be completed.**
- Condition 2 is unknown, so no design for the next batch is sent.
- Two choices for the main session:
  - (a) park the steering test now, on the shift shown above: most real failures sit at zero, where HIDE-1's signal is
    weakest;
  - (b) a small Verda run of HIDE-1's transfer stage that saves, per real failure, counts only: both near-miss features,
    M3's and M4's predicted kinds, and whether today's picker's top six change under M4's kind. Then condition 2 is
    counted under the same rule.
- My recommendation is (a). The real failures concentrate where the signal has no range, and the likeness feature
  cannot be checked without new computation.

## Decision (2026-12-23, main session): the steering test is parked

- **The frozen stop rule did not trigger.** Condition 1 passed as written (99.3 %). Condition 2 was not measured.
  Parking is the main session's judgment after seeing the counts, not an outcome of the rule.
- **Condition 1 was badly drawn** (the main session's own assessment). A middle 80 % that starts at zero lets in every
  failure that has no signal, so it could hardly fail.
- **Reasons for parking:**
  - 54 % of real failures sit at exactly zero, against 29 % of HIDE-1's items; the median is 0 against 0.25. And this is
    a neighboring measure (FAILURE-PROFILER's `near_miss`), not the model's own feature.
  - Likeness is unmeasured on real failures.
  - The possible gain is small. In the remedy overlap (`docs/research/choose-and-diagnose.md` section 3, on
    `claude/choose-diagnose`), the textbook alone opened 29 of 395 failures, and 356 were opened by none of textbook,
    time or both.
- **What would reopen it:**
  - a signal that is present on most real failures; or
  - a textbook that covers many more of them (volume 2 may change that).
- If HIDE-1's transfer stage is ever rerun for another reason, save both near-miss features and the M3 and M4
  predicted kinds per failure then.
- **HIDE-1's own verdict and wording stay as they are** (`RESULT.md` and the short wording at the top of this file).
