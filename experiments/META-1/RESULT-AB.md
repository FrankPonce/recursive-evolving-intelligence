# META-1 Stages A and B: result (rule in PREREG.md, frozen before any data)

**Verdicts:**
- Stage A: **PURSUE mh2**.
- Stage B: **GATE PASSED**. On held-out generated tasks, the learned policy has higher hidden-valid than the fixed
  policy at matched total work, with wrong fits not higher.

**Run:**
- commit a47b03f (archive: claude/meta-1);
- launched by the main session on Verda, AMD EPYC 9655 (Turin) 16V, 8 workers, 37 min;
- SMOKE=1 first;
- unit gates OK.

Results: `results/meta1-a/` (`analysis.json`, `tasks.jsonl` with its report, every bench_mode row at every budget)
and `results/meta1-a-smoke/`.

## Generated tasks (`tasks.jsonl.report.json`; sha256 033b381c…)

| source | generated | kept | excluded (reproduce a dev task's visible outputs) |
|---|---|---|---|
| TEACH families, seed 1 | 217 | 151 | 66 |
| NC2-style programs, seeds 90001+ | 262 | 220 | 28 (and 14 degenerate) |
| SM-0 random machines, seeds 7001+ | 32 machines | 140 tasks | 0 dev machines |
| total | | **511** (341 train, 170 held out) | |

The exclusion filter used the visible cases of 724 dev tasks.

## The default's budget curve (train)

| work budget (s) | 10 | 10.5 | 11 | 11.5 | 12 | 13 |
|---|---|---|---|---|---|---|
| hidden-valid | 170 | 176 | 176 | 176 | 176 | 176 |

All of the default's extra budget gain on these tasks is the step from 10 to 10.5 s; above that it is flat.
λ = 6 hidden-valid over 3.63e13 work units between 10 and 12 s = 1.65e-13 per unit.

## Stage A (train split, 341 tasks; fixed policy at 10 s: 170 hidden-valid, 24 wrong)

| decision | applicable at 10 s | gains / losses | wrong +/− | share of the default's work | share on zero-increment runs | oracle matched budget | headroom |
|---|---|---|---|---|---|---|---|
| **mh2** | 194 | 2 / 1 | 1 / 2 | **28.8%** | 28.6% | 13 s | **+7** |
| nc2 | 148 | 1 / 0 | 0 / 0 | 4.4% | 4.3% | 10.5 s | +6 |
| spec | 87 | **59** / 0 | 1 / 0 | 0.0% | 0.0% | none | undefined |

- **MH2** is where the compute goes on these tasks: 29% of the default's total work, almost all of it on runs that
  change nothing (2 gains, 1 loss in 194).
- **Spec (COVER-4)** is the opposite. It is plainly useful (59 gains, 0 losses on routed tasks) and costs no extra
  work, so there is nothing to recover by skipping it. Its headroom is undefined only because of one routed task
  where it adds a wrong fit: there the oracle declines the specialist, the ordinary solve costs more, and the oracle's
  total exceeds the fixed policy's at every budget.
- **NC2**'s headroom (+6) also comes almost entirely from the budget step, funded by its 4.4% share.

## Stage B (decision mh2)

Model (`analysis.json` → `model`):
- trained on 1,195 train samples (task × budget, applicable only);
- features: 12 visible-case task features, plus the solve without MH2 up to the incumbent (work fraction, route,
  searches, incumbent size, route one-hot).

| held-out (170 tasks) | matched budget | hidden-valid | wrong | work units |
|---|---|---|---|---|
| fixed policy, 10 s | – | 99 | 13 | 1.102e14 |
| **learned policy** | **13 s** | **102** | 13 | 9.50e13 |
| oracle policy | 13 s | 102 | 13 | 8.57e13 |

At 10 s the learned policy runs MH2 on 24 of 113 applicable held-out tasks. The gate holds: 102 > 99, and 13 = 13 wrong
fits.

## Reading, and what it means for Stage C

The learned policy wins by skipping MH2 on most solved tasks, which saves 29% of the work there, and spending the
savings on a larger per-task allowance. The matched allowance is 13 s, the largest in the grid.

That works on these generated tasks because 60% are solved (306 of 511), so MH2's cost on solved tasks is large next
to the extra allowance that unsolved tasks consume. An unsolved task spends its whole allowance: 9.7 s of work at 10 s,
12.5 s at 13 s, because NC2 takes the leftover.

On dev only about 31% of tasks are solved. A projection from today's default rows (PREREG4) puts the learned policy at
13 s **above** the fixed policy's total dev work: about 6,350 against 5,750 reference seconds. If that holds, Stage C's
condition 1 (matched work) and condition 5 (matched latency) fail by construction. The uniform allowance does not
transfer between task mixes with different solve rates.

This is a projection, not a result. Stage C is built and run exactly as frozen.
