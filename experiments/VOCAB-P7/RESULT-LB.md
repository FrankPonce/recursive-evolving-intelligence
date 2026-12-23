# VOCAB-P7 on top of LIB-BOUND: KEEP OFF. P7 is closed (this was its last iteration)

**Run:** code 7e4b685 (`claude/vocab-p7-lb`, main 6e268f6 + P7 + the LIB-BOUND composition + learned-semantic masking).
- Duration: 64 minutes.

**Records:** `results-lb/` holds the verdict, environment, data hashes, unit log, run log, archive build summaries and
the cascade analyses. Raw rows are at `D:\Repos\rei-build\p7lb\out\results\vocab-p7lb` (and `-smoke`).

**Rule:** frozen in `PLAN-LB.md` before the run. The wall set is judged on the median of three runs.

## Verdict (P7LB vs BASE = the 6e268f6 default with LIB-BOUND)

Cells are hidden-valid / wrong fits.

| set | BASE | P7LB |
|---|---|---|
| dev592 S0 | 49 / 2 | 51 / 2 |
| dev592 S1 | 40 / 0 | **37 / 0** |
| dev592 S2 | 43 / 0 | 44 / 0 |
| dev592 S3 | 49 / 0 | **48 / 0** |
| dev83 | 24 / 6 | 24 / 6 |
| SM55 | 36 / 1 | **29 / 1** |
| dev83, wall 10 s (median of 3) | 30 / 11 | 30 / 12 |
| lifelong total | 1324 / 65 | 1326 / 60 |
| lifelong S0 / S1 / S2 / S3 | 419 / 262 / 319 / 324 | **409 / 261 / 317** / 339 |

| rule | outcome |
|---|---|
| no set or family group lower | **FAIL** |
| total higher | **FAIL** (1595 → 1589) |
| single-shot wrong fits not higher | **FAIL** (wall median 11 → 12) |
| lifelong wrong fits not higher | PASS (65 → 60) |
| unit gate | PASS |

**KEEP OFF.** P7 is closed.

## Why SM55 dropped by 7 (from the rows)

All 7 lost SM55 tasks share one pattern:
- **BASE:** solved by **deduce**, routed `final`, at 6.8–7.0 reference seconds, with the scheduler giving deduce a cap of
  1.84 s.
- **P7LB:** not found and **exhausted** (10.0 s), in phase `home`. The fallback phase never ran.

### 1. What split these solves
Masking split them, not library archive entries. On every SM55 solve, `away = 0`: no library archive entry was gated.
The split came only from the archive's learned semantic memories (`acquired_masked = 116`). These state-machine tasks are
solved by deduce, not by macfac or conceptgraph, so hiding the memories changed nothing in what the solve could see. It
only triggered the 70/30 split.

### 2. The split shrank deduce's cap
The scheduler's caps follow the `seconds` the home phase is given: deduce's cap fell from 1.84 to 1.27 s. The scheduler's
horizon (S0 = 10.0) and the work meter stayed at the full allowance. The deduce solutions BASE found needed more than
1.27 s of deduce.

### 3. The home phase ran the whole allowance, so the fallback never ran
The inner solve is planned and metered against the outer allowance, so the reduced `seconds` did not bound its work. On
SM55, 17 of the unfound solves ended in the home phase with no fallback.

The same mechanism is visible elsewhere. With an archive loaded, **every** single-shot solve was split (148 of 148 per
dev592 group, 77 of 77 on dev83, 55 of 55 on SM55), and 11 to 26 unfound solves per set never reached the fallback.

**Lesson for any future fallback-phase mechanism:**
- a phase split must bound the inner solve's *work* (its share of the meter), not only the `seconds` handed to the
  scheduler;
- a split should happen only when the hidden material could matter to the task.

Neither held here. The lifelong side (the LIB-BOUND composition) behaved as designed: wrong fits went 65 → 60 and S3 +15,
but S0 fell by 10.

## Lifelong

| measure | BASE | P7LB |
|---|---|---|
| total hidden-valid | 1324 | 1326 |
| wrong fits | 65 | 60 |
| S3 | 324 | 339 |
| S0 | 419 | 409 |

The family movement is the learning-history divergence seen in every lifelong comparison.
