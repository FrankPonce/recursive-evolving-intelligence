# META-1 P5 reflexes: KEEP OFF (correct and cheap where it fires, but it almost never fires)

**Run:** code 41793b7 (`claude/meta1-reflex`, main 6e268f6 + reflexes).
- Machine: Verda Turin 16V.
- Duration: 60 minutes.

**Records:** `results-p5/` holds the verdict, environment, data hashes, unit log, run log and the cascade analyses. Raw
rows are at `D:\Repos\rei-build\rfx\out\results\meta1-reflex` (and `-smoke`).

**Rule:** frozen in `PLAN-P5.md` before the run.

## Verdict (REFLEX vs BASE = the 6e268f6 default)

| measure | BASE | REFLEX |
|---|---|---|
| lifelong hidden-valid (S0 / S1 / S2 / S3) | 1324 (419 / 262 / 319 / 324) | 1324 (identical) |
| lifelong wrong fits | 65 | 65 |
| work on 1,324 commonly hidden-valid solves | 2163.6 ref s | 2162.9 ref s |
| ... exam phases only (409) | 992.0 | 992.2 |
| reflex activations (incorrect) | – | 2 (0) |
| work on the 2 activated tasks | 1.0 ref s | 0.1 ref s |
| single shot dev592 / dev83 / SM55 | 181/2, 24/6, 36/1 | identical |

| rule | outcome |
|---|---|
| hidden-valid not lower in total or per family | PASS |
| wrong fits not higher | PASS |
| **work ≥ 5 % lower** | **FAIL** (−0.03 %) |
| incorrect activations ≤ 5 % | PASS |
| single shot not lower / wrong fits not higher | PASS |
| unit gate | PASS |

**KEEP OFF.**

## Why it fires so rarely (from the rows)

All 8 REFLEX streams were reconstructed. Positive events were rebuilt from the learning rows: own stored program, exact
recall, and memories called as components. The applicability model was replayed offline on the development io files'
visible cases, with the same signature, smoothing and threshold.

| stage | count |
|---|---|
| solves after a recall miss | 6,006 |
| ... with at least one familiar memory available | 5,896 (98 %) |
| familiar memories at the end of the streams | 266 of 617 seen |
| hidden-valid search solves (after a recall miss) | 948 |
| ... calling a memory | 424 |
| ... calling a **familiar** memory | **321** |
| ... where the used memory is among the model's 3 best by score | 198 (rank 1: 106, rank 2: 60, rank 3: 32) |
| ... where any familiar memory scores ≥ 0 (the threshold) | 53 |
| ... where the used memory is among the reflex's actual candidates (top 3 with score ≥ 0) | 28 |
| reflex fits (activations) | 2 |

1. **Familiarity is not the bottleneck.** The 2-event threshold leaves familiar memories available on 98 % of recall
   misses.
2. **The threshold is the main filter.** The model ranks the right memory well: first in 106 of the 321 solves, top 3
   in 198. But the absolute score is a log-likelihood ratio against all observed tasks, and it is below 0 for almost
   every task. Memories are used across many families, so their positive tasks look like the background. 321 cases fall
   to 28.
3. **The one-step forms rarely fit.** Of the 28 solves where the right memory was tried, about 2 fit
   `op(m(x))` / `m(op(x))`. The solutions that use a familiar memory are mostly something else, for example deeper or
   binary compositions. Rows hold program hashes, not programs, so the exact forms are not visible.

## Is a broader version worth one more iteration?

The ceiling is large. The 321 hidden-valid solves that call a familiar memory account for **973 of 2,163 reference
seconds (45 %)** of the work on all hidden-valid lifelong solves. By stage:

| stage | solves |
|---|---|
| bidir | 197 |
| decompose-v1 | 60 |
| conceptgraph-v1 | 45 |
| deduce | 19 |

A broader reflex would need both:
- the ranking, not the absolute score: the top 3 by rank, which contains the used memory in 198 of 321 cases;
- broader checked forms around the memory, for example a small bounded enumeration of depth 2 seeded with those
  memories (unary and binary operators with the input and small constants), charged and capped well below a search's
  cost.

The forms the solutions actually take are not recorded. A cheap way to find out before any Verda run: record program
text for these 321 solves (a diagnostic run, or dumping the programs from a local replay of one stream), and count how
many a given form family would cover.
