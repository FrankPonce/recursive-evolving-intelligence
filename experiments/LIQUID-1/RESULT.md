# LIQUID-1 P0 + P1 RESULT: DO NOT ADVANCE (development)

**Run:** Verda CPU.32V.128G, frozen commit 6319920, 55 minutes, after a clean smoke. PyTorch is the CPU build from
download.pytorch.org.
**Rule:** experiments/LIQUID-1/PREREG.md, committed before any result.
**Record:** `results/run1/` (`metrics.json`, `LIQUID1_SUMMARY.json`, logs, data manifest) and `results/run1-smoke/`.
Model weights and the 829 MB of generated sequences are kept out of git (AGENTS.md rule 4).
**Material:**

| split | streams | sequences | events |
|---|---|---|---|
| train | 806 (800 kinematic, 6 planet) | 18,353 | n/a |
| validation | 120 kinematic | 2,651 | 11,702 |
| test | 243 (240 kinematic, 3 planet) | 6,377 | 51,936 |

The unit gate passed (7 tests, including torch-vs-numpy parity and the parameter match).

## Verdict under the frozen rule
CfC-32 was selected on validation events. Validation medians: CfC-32 3,005 mm, CfC-64 3,035, CfC-128 3,265.

| condition | result |
|---|---|
| 1. pooled median below geometric and constant velocity | **fails**: 3,433 mm vs 1,775 and 2,051 |
| 2. below the better baseline on moving and on long occlusions | **fails** on moving (4,039 vs constant velocity 3,149); passes on long (5,780 vs 22,860) |
| 3. within 1.10x of the matched GRU / LSTM | **fails**: 3,433 vs GRU 2,413 (1.42x) |
| 4. planet guard | **fails**: 4,551 mm vs geometric 1.5 mm |
| 5. runtime | **passes**: 5,858 parameters, 0.038 ms per object-step at batch 1 (0.006 at batch 32), numpy parity 3.1e-7 |

**DO NOT ADVANCE.** P2 to P5 wait for a later go-ahead.

## Test medians (mm; p90 in metrics.json)
| condition | CfC-32 | CfC-64 | CfC-128 | GRU | LSTM | geometric | const. velocity | last seen |
|---|---|---|---|---|---|---|---|---|
| all (n 51,936) | 3,433 | 3,642 | 3,841 | 2,413 | 2,574 | **1,775** | 2,051 | 4,083 |
| kinematic | 3,398 | 3,560 | 3,785 | 2,411 | 2,605 | **2,085** | 2,425 | 4,222 |
| planet | 4,551 | 5,418 | 5,628 | 2,461 | 2,070 | **1.5** | 3.9 | 1,204 |
| moving | 4,039 | 4,044 | 4,344 | 3,346 | 3,463 | 3,906 | **3,149** | 4,886 |
| static (kinematic) | 3,123 | 3,320 | 3,519 | 1,928 | 2,203 | **1,026** | 2,050 | 3,902 |
| long occlusion | 5,780 | 6,210 | 6,319 | **5,115** | 5,515 | 22,861 | 24,464 | 8,811 |
| synthetic span 60 | 4,913 | 4,367 | 4,517 | 2,317 | 3,334 | **1,214** | 1,731 | 9,543 |
| synthetic span 20 | 3,405 | 3,332 | 3,646 | 1,494 | 2,108 | **647** | 803 | 5,361 |
| synthetic span 5 | 2,050 | 1,887 | 2,048 | 1,088 | 1,257 | 255 | **233** | 2,293 |
| natural reappearance | 3,804 | 4,115 | 4,272 | **2,912** | 3,017 | 3,473 | 3,968 | 4,435 |
| irregular intervals | 3,669 | 3,789 | 4,020 | **2,939** | 3,119 | 4,695 | 5,936 | 5,047 |
| regular intervals | 3,073 | 3,373 | 3,501 | 1,673 | 1,839 | 491 | **419** | 2,628 |
| walked >= 5 m while hidden | 5,667 | 6,077 | 6,179 | **5,022** | 5,521 | 23,231 | 24,976 | 9,049 |
| turned >= 16 steps while hidden | 5,776 | 6,106 | 6,323 | **4,834** | 5,266 | 22,885 | 24,369 | 8,626 |

**Pooled p90 (mm):**

| CfC-32 | GRU | LSTM | geometric | constant velocity | last seen |
|---|---|---|---|---|---|
| 9,353 | 8,214 | 8,976 | 36,384 | 42,590 | 14,746 |

**Training CPU (seconds):**

| CfC-32 | CfC-64 | CfC-128 | GRU | LSTM |
|---|---|---|---|---|
| 5,914 | 6,684 | 8,445 | 4,839 | 5,013 |

**Parameters:**

| CfC-32 | CfC-64 | CfC-128 | GRU | LSTM |
|---|---|---|---|---|
| 5,858 | 21,954 | 84,866 | 22,101 | 21,712 |

## What it means (descriptive; development evidence)
**The learned models cut the tail about 4x but lose the median.**
- Where the geometric carry fails, the learned networks are much better: long absences, walking or turning far while
  hidden, irregular sampling and natural reappearances. Their median error is 5-6 m against 23 m, and the pooled p90 is
  8-9 m against 36 m.
- But on the many short and regular occlusions, the geometric method is far more precise: 255 mm vs about 2 m at
  5 frames, and 491 mm vs 3 m at regular intervals. That decides the pooled median.

**On the planet, the learned models did not transfer.** EDEN-1's dense static scenes let the rigid fit recover objects
almost exactly (1.5 mm). The networks, trained almost entirely on the kinematic world (6 planet streams of 806), miss by
2-5 m.

**CfC lost to the parameter-matched GRU and LSTM on this data.** That holds on every condition, including irregular
intervals, where its continuous-time gate was expected to help (3,669 vs GRU 2,939). Larger CfCs were worse, not
better (32 < 64 < 128 by error).

**Runtime is not the obstacle.** CfC-32 runs at 0.04 ms per object-step in numpy and has 47 KB of parameters.

**Limits:**
- The kinematic world is ours.
- Moving-object claims rest on it.
- The planet test has 3 seeds.
- The geometric baseline re-implements rei/inhabit.py's carry on these sequences.
- One training seed per model.

## Recorded only (not tested)
A hybrid is the obvious next idea: keep the geometric carry for short gaps and well-conditioned scenes, and hand over to
a learned model for long absences and drift. Any test of it needs its own frozen rule. Per the owner, no further tests
were run after this one.
