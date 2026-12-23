# BUDGET-60: result (2026-12-22)

Run once from `0a78dc1` on a Verda EPYC 7C13 machine, 8 workers, native3. Descriptive, as the plan says: it decides no mechanism and changes
no default. The scoreboard of record stays at 10 reference seconds. Aggregates: `results/summary.json`.

| set | tasks | 10 ref s: right / wrong | 60 ref s: right / wrong | opened | right lost |
|---|---|---|---|---|---|
| dev592 | 592 | 184 / 2 | 195 / 3 | 11 | 0 |
| dev83 | 77 | 25 / 6 | 31 / 10 | 8 | 2 |
| SM55 | 55 | 37 / 1 | 41 / 1 | 4 | 0 |
| **all** | **724** | **246 / 9** | **267 / 14** | **23** | **2** |
| right minus 2 x wrong | | 228 | 239 | | |

- **Expectation in the plan:** +8 to +20 right. Observed +21, one above the range, with 5 more wrong answers. By the adoption score: +11.
- **The two lost answers** became wrong answers, both through a MULTIHYP stage (one ended in macfac). The other three new wrong answers were
  failures at 10.
- In both arms 5 dev83 answers fit the visible cases and have no hidden verdict in the rows; they count as neither right nor wrong.
- **Real time per task, one core:** 2.31 s mean, 2.68 median, 3.20 at the 90th percentile, 5.13 maximum at 10 reference seconds; 9.44, 10.22,
  11.65 and 15.23 at 60. So 60 reference seconds is about the owner's target of 10 real seconds on this machine.
- **Which stage found the 23:** deduce 9, compose1 9 (one inside MULTIHYP), bidir 4, conceptgraph 1.

## Reading (after the fact)
- Six times the work raises right answers by 9 %. 443 of 724 tasks still have no right or wrong answer (438 with no program, 5 without a
  hidden verdict). Time alone is not the main limit.
- **For the guide on hold (GUIDE-2b desk study):** its best plausible gain is about 5x on the forward search. Only 5 of the 23 came from the
  stages that are mainly forward search, and compose1's pool would gain in part. The reopening condition is not met: closed as designed.

## Limits
Development tasks REI was tuned on, by same-vendor authors. One run per arm; the solver is deterministic at a given work budget, and the wall
times are one machine's. The 10-second arm reproduced the scoreboard exactly (246 / 9).
