# MH2V.1 (the verifier sees MH2's whole group support): result

**Verdict under PREREG.md:** KEEP MH2V. MH2V.1 stays an opt-in extra (`MH2V1`). It fails rule 2 ("higher in total"):
work hidden-valid tied, 241 = 241.

**Run:**
- commit 9a86a7a (archive: claude/mh2v1 with main 9a21cca merged);
- launched by the main session on Verda, AMD EPYC 9655 (Turin) 16V, 8 workers, 15 min;
- SMOKE=1 first;
- unit gates OK.

Results: `results/mh2v1/` (`summary.json`) and `results/mh2v1-smoke/`.

The portfolio was off in every run (base note). Cells below are hidden-valid / wrong fits.

| set | default (MH2V) | MH2V1 |
|---|---|---|
| work 10 s dev592 | 181 / 2 | 181 / 2 |
| work 10 s dev83 | 24 / 6 | 24 / 6 |
| work 10 s SM55 | 36 / 1 | 36 / 1 |
| work total | 241 / 9 | 241 / 9 |
| wall 10 s dev83, runs 1–3 | 30 / 11 ×3 (median 30) | **32 / 10** ×3 (median 32) |

Rule:
1. Not lower on any work set: holds.
2. Higher in total: **fails** (tie).
3. Wrong fits not higher: holds.
4. Median wall not lower: holds.

## The change at work

The verifier now sees about twice as many hypotheses per selection, as intended:

| work set | hypotheses per selection, MH2V | MH2V1 |
|---|---|---|
| dev592 | 1.10 | 2.22 |
| dev83 | 1.62 | 2.50 |
| SM55 | 1.16 | 1.84 |

Selections exhausted are unchanged (dev592 5, dev83 1). Replacements went from 9 / 11 / 1 to 9 / 10 / 1.

**Work, the only selection change:** dev83 mbppplus/476.
- MH2V replaced the incumbent with a conceptgraph alternative.
- MH2V.1 kept the incumbent (const1).
- Both answers are wrong, so the score is unchanged.

## Wall: the median rose by 2 while work tied

The two wall differences, identical in all three runs:
- **list_functions/c070 is MH2V.1's.**
  - MH2V replaced a hidden-valid compose1 incumbent with a bidir alternative that fits the visible cases but is wrong.
  - With MH2's support restored, the verifier kept the incumbent, which is hidden-valid.
  - That is one wrong answer removed and one correct answer gained, hence wrong fits 11 → 10. It is the kind of flip
    the audit pointed to.
  - Under the work budget the same task took a different path (both arms answer through multihyp:deduce, hidden-valid),
    so it did not move the work score.
- **list_functions/c179 is not MH2V.1's.** The second arm solved it via compose1, the ordinary solve, and the default
  arm did not. This is the same arm-position effect recorded in NEURO-C2 RESULT4.md for this task.

So on wall time MH2V.1 gained one task genuinely and removed one wrong fit, but the rule's work condition decides, and
there it tied.

## Note for a future rule (nothing now)

MH2V.1 changes only the inputs of `select_mh2`. That function is also the selector of the multi-core
portfolio-with-selector, which hands it every portfolio member's fits: many more candidates and groups than the
serial MH2 run measured here. With the portfolio off on this layout, that path was not exercised.

A future frozen rule could test MH2V.1 together with the portfolio, on the measured wall layout (W/4 workers × 4
physical cores). There the restored support should matter most.
