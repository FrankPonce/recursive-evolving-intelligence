# NATIVE-CORE gate: 2a + 2b + 2c together

**Frozen on 2026-12-22 with the commit that adds this file, before any gate timing.** Steps: `PLAN.md`. Job: `verda_gate.sh`. Verdict: `gate_verdict.py`. Development material only.

**The question:** may JSON text (2a), the work meter (2b) and program executions (2c) run in Rust by default? They must change nothing but the time. **They add no solves at the same work budget.**

## Arms

| arm | code |
|---|---|
| **M** | main `16724b6` (RELATIVE-1 on), its own tree and its own native build |
| **N** | this branch, 2a + 2b + 2c in Rust |
| A, B | this branch with 2a only, with 2a + 2b. Single shot only, to see what each step gives. Not part of the rule |
| P | this branch with the three switches on `python` |
| C1, C2 | check runs: every call computed both ways and compared, 2a + 2b in C1, 2c in C2 |

## 1. Identity: all of it must pass

Every row is compared with main's in **every field except clock and memory readings**, including charged units.

- **Single shot,** 724 tasks, work 10 s: the 12 timing runs, P, C1, C2.
- **Lifelong,** today's default and ONE REI, 4 streams each with 4 sessions (one returning family): the 6 timing runs, and P, C1, C2 on one stream each.
- **Check runs:** no call differs in value, error, charges or strict counts, and enough calls of each kind were compared (at least 100,000 texts, 1,000 property calls, 1,000,000 meter calls, 100,000 executions, 1,000 `fits`, 100 pool tests).
- **Gate 0** on both default profiles with N: 1 and 8 workers, two hash seeds, reversed task order, a cut in the middle. All equal to main as well (lifelong: 8 streams).
- **Unit suites** in both trees: no test fails that passes on main.
- Every run used the native build of its own tree and the switches of its arm, and no fallback to Python is unexplained.

**One differing row means NO VERDICT.** The first round of single shot is compared at once and ends the job if it differs.

## 2. Wall time

Three independent runs per arm on one machine, arms alternating, one worker per physical core (8), nothing else running. Compared: the median of the three sums over all solves; for lifelong with consolidation.

| profile | needed: N less than M | my estimate |
|---|---|---|
| **single shot** | **at least 10 %** | 27 % (23 to 32) |
| **lifelong, today's default** | **at least 5 %** | 16 % (13 to 20) |
| lifelong, ONE REI | not slower | 27 % (23 to 32) |

- **No profile may be more than 1 % slower.** If the runs of an arm spread more than that ((slowest - fastest) / median), the larger spread replaces the 1 %.
- A saving must also be larger than the spread.
- **Where the estimate comes from:** the `ptr2` profile gives 23 to 35, 13 to 21 and 23 to 34 %. The calls measured since (job `core4`) save what was assumed or more for text (87 to 94 % per call) and the meter (70 to 75 %), but a single execution saves only 10 %, so 2c should end near its low end.
  `ptr2` ran before RELATIVE-1, whose tests are such single executions.
- **Why 10 and 5:** a bit less than half of the low estimates. Below that the profile was misread, and about 600 lines of Rust with a second Python path are not worth their upkeep on speed alone. The earlier 3 % was meant for one step.

## Verdict

| identity | time | result |
|---|---|---|
| pass | pass | **TURN ON** all three. `native` is already the default on this branch, so it merges as it is |
| pass | fail | **KEEP OFF.** Before the merge the defaults of `REI_TEXT`, `REI_METER` and `REI_RUN` become `python`. **What stays:** the Rust code, its switches and tests, because 2d and 2e build on them; the fix of the older text writer; the reports in `runinfo`. A step that saved at least 3 % alone in single shot (arms A, B, N) may be proposed again with its own gate |
| fail | any | **NO VERDICT.** Nothing merges. The differing rows are named; after a fix a new gate runs under a new freeze |

The old text writer's fix has no switch, so it is part of every arm except M. Its rows are compared with main's like all others.

## 3. Ten real seconds (descriptive, decides nothing here)

The same 724 tasks with 10 s of real time each, one worker per physical core, after the verdict is written:

- **main** twice, **new with Rust pools under real time** (`REI_STAGE_POOLS_WALL=native`) twice, and **new with today's Python pools** once, to tell the pools apart from the rest.
- Reported: right and wrong per set, which stage answered, solves that overran by more than 5 %, tasks gained or lost in both runs, and the case that failed in job `nc21` (S0B:S0-B-C-06).
- COMPOSE-1 and NEURO-C2 alone on four made-up tasks (`stage_times.py`).

Results depend on the clock, so two runs of one arm differ too. **`REI_STAGE_POOLS_WALL` stays `python` whatever comes out;** turning it on needs its own decision.
The pools' constant `AFTER` was set to 1 from `core4` before this freeze: the rest of a stage took 7 to 15 µs per program and `Room` reserves about 20 µs. At 3 it stopped the enumeration with half of the time unused.

## Machine and length

One machine with 16 vCPU (8 physical cores), Ubuntu, root. **Expected: smoke about 15 minutes, full about 2.5 hours on an EPYC 9655, up to 4 hours on an older one.** About 50 minutes of it are the real-time part, which is last.
The machine needs no git; `numpy` is installed by the script.
