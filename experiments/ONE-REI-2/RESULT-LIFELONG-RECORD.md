# Lifelong number of record on main 77db0c3 (2026-12-23)

**ONE REI, the lifelong default: 1,807 right / 43 wrong of 6,400 solves. The earlier default on the same code: 1,518 / 113.**
Net gain (extra right - 2 x extra wrong) **+429**, positive in all 8 streams (one-sided sign test over streams, p = 0.004).

This is a measurement of the default already switched on, not a new decision. Development evidence: these 8 streams
(dev592, S0-S3, 8 orders, 100 solves in each of 8 sessions) are the ones ONE REI was chosen on.

- **Run:** once, code 77db0c3, native3, work 10 s, accounting v8+graph0, one Verda machine (EPYC 9655, 8 vCPU), 59 minutes.
  Both arms side by side; results do not depend on time under work budgets. 0 errors.
- **Check:** the earlier default gives exactly the number recorded under RELATIVE-1 (1,518 / 113).

| solves | n | ONE right / wrong | earlier default | net |
|---|---|---|---|---|
| all | 6,400 | 1,807 / 43 | 1,518 / 113 | +429 |
| learn, level 0 | 768 | 768 / 0 | 571 / 64 | +325 |
| learn, level 1 | 768 | 337 / 16 | 290 / 20 | +55 |
| learn, level 2 | 1,280 | 98 / 0 | 118 / 2 | **-16** |
| end-of-session, controls | 640 | 402 / 3 | 292 / 4 | +112 |
| end-of-session, level 3 | 1,280 | 16 / 8 | 49 / 7 | **-35** |
| cold, level 1 | 384 | 154 / 8 | 153 / 8 | +1 |
| cold, level 2 | 640 | 30 / 0 | 37 / 2 | **-3** |
| cold, level 3 | 640 | 2 / 8 | 8 / 6 | **-10** |

**What it does not say.** Three quarters of the gain is level 0: the earlier default had stopped solving simple tasks as its
library grew, and ONE REI does not. On the composed tasks, levels 2 and 3, where earlier learning should help most, ONE REI
is **worse** than the earlier default. ONE-MEM is the mechanism aimed at that.

The per-solve rows stay outside the repository; [score_lifelong_record.py](score_lifelong_record.py) made the table
([results/lifelong-record/score.txt](results/lifelong-record/score.txt)), run by [verda_lifelong_record.sh](verda_lifelong_record.sh).
