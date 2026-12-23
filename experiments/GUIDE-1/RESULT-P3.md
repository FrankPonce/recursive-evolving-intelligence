# NEURO-B P3 / COMPASS-1 A result: KEEP OFF (the runtime goal is met; the stage does not pay)

**Run:** code 3f2b868 (`claude/neurob-fast`, main bac4afe plus COMPASS-1 A), with the system `python3-numpy` package added
by the launcher.
- Machine: Verda CPU.16V, AMD EPYC 7B12, Python 3.12.3.
- Order: smoke, then the full run, about 15 minutes.
- 0 worker errors.

**Records:** `results-p3/` holds the verdict, profiles, data hashes, environment and run log. Raw rows are at
`D:\Repos\rei-build\nb1\out\results\neurob-p3` (and `-smoke`).

**Rule:** frozen in `PLAN-P3.md` §7 before the run.

## Verdict (GUIDED vs BASE = the current main default)

Cells are hidden-valid / wrong fits. The number in parentheses counts hidden-valid solves returned by the guide stage.

| set | BASE | GUIDED | UNGUIDED |
|---|---|---|---|
| dev592, work 10 s | 175 / 2 | 175 / 2 (6) | 174 / 2 (5) |
| dev83, work 10 s | 24 / 6 | **23** / 6 (2) | 23 / 6 (1) |
| SM55, work 10 s | 36 / 1 | 36 / 1 (0) | 36 / 1 (0) |
| dev83, wall 10 s | 31 / 11 | 31 / 10 (3) | 31 / 10 (4) |
| **total** | **266 / 20** | 265 / 19 | 264 / 19 |

| rule | outcome |
|---|---|
| 1. no set lower | **FAIL** (dev83 at work 10 s: 24 → 23) |
| 2. total higher | **FAIL** (265 vs 266) |
| 3. wrong fits not higher | PASS (19 vs 20) |
| 4. unit gate | PASS |

**KEEP OFF.** The model's own effect (GUIDED − UNGUIDED, the same stage) is +1 at equal work and 0 at equal wall time.

## Per task (GUIDED vs BASE)

| set | lost under GUIDED | gained under GUIDED |
|---|---|---|
| dev592 | S1-A-L1-12 (BASE: conceptgraph-v1) | S0-A-L2-11 (via `guide`) |
| dev83, work | list_functions/c098 (BASE: decompose-v1) | none |
| dev83, wall | none | none |

- UNGUIDED loses the same two tasks and gains nothing.
- The stage returns 6 + 2 + 3 solves, but all except S0-A-L2-11 are tasks the default also solves.
- Work spent rises about 10 % (dev592 4,464 → 4,932 reference seconds; dev83 492 → 540).

**Reading:** both losses are late REI-best solves (conceptgraph, decompose). The stage's 15 % share comes out of the end
of the plan, and these tasks needed that time: this is displacement, not a scoring fault. The stage's search space
(first-order compositions) is largely covered by the default's earlier mechanisms. Guidance does reorder that search
correctly, but on these sets there is almost nothing left in it to find.

## Runtime (the COMPASS-1 A goal): met

Profile on Verda: 12 synthetic tasks, 20,000 candidates each, one core.

| configuration | time |
|---|---|
| unguided | 1.62 s |
| v1 guided (profiler on) | 33.4 s, of which property signatures 21.2 s |
| P3 guided (profiler on) | 6.6 s |
| P3 guided, profiler off: total | 3.02 s |
| P3 guided, profiler off: features | 1.27 s |
| P3 guided, profiler off: prediction | 0.04 s |
| P3 guided, profiler off: enumeration and the rest | 1.72 s |

- The same 7 of 12 tasks are solved by v1 and by P3, and the same 33,546 values are scored: batching is exact.
- The Rust core's cargo tests did not run on Verda: the image has no `cargo`, and the script skips that step. They pass
  locally (5 tests: equal to the Python reference on 600 vectors).
- After this run, 5451bb3 made the runtime numpy-free. Speed is unchanged, and the guided search's results do not depend
  on it.

## Next role (main session's decision, 2026-12-21)

There is no further NEURO-B stage run. The fast scorer (`rei.guidance.fast.FastModel.probabilities`, or
`guide_core::Model::score_batch` once bound) becomes a scorer for the shared value pool (`Scorer.score_batch` on
`claude/scheduler2`). There it ranks values for other searches rather than claiming a share of the allowance.
