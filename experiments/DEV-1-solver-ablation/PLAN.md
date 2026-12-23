# DEV-1: one REI entry point, and which solver REI's learning loop should use (development plan)

Written 2026-12-17, before any DEV-1 run. Capability audit actions 1 and 2 (`docs/inventory/CAPABILITY-MATRIX.md` §5),
approved by the owner ("continue with the best choices for making REI smarter and capable of self-improvement").
**Development only.** No sealed family is used, and this is not a confirmatory result. The decision it feeds is which
solver AB-3's pre-registration names.

## What is new

`rei/solver.py` (`Rei`) is REI's single entry point. It switches on together everything the audit found dormant:
- checkpoint 14 (with its 15 certified witnesses);
- the PULSAR `accelerated` profile;
- language v2, plus REI's extras `d_every2`, `d_scan` and `d_fdiv`;
- REI-best's semantic memory (preloaded and in-stream);
- the AB recursive library.

Its search plan:
1. `rei/deduce.py` (AB-2's decomposer, with floor division renamed `d_fdiv`): 20 %;
2. the PULSAR enumerator with library macros, plus backward search with the witnesses (`sel1gi`): 30 %;
3. REI-best's BESTD plan (macfac 25 %, conceptgraph 15 %, decompose-v1 60 %) on the rest.

## Material

- **Fresh development families J0, J1 and J2**, written blind by three Sonnet subagents from the unchanged graded
  brief (`D:/automata-eval/ab1/authoring/brief-v2.txt`) and passed by `validate-v2.py`. They are materialized in
  `D:/automata-eval/ab1/dev2/`. Neither solver was tuned on them, and the implementer has not read them.

  | family | source sha256 | I/O sha256 | tasks |
  |---|---|---|---|
  | J0 | `c698b95d…4f98` | `149b32b9…949` | 74 |
  | J1 | `561e4571…0277` | `1463454c…87e` | 73 (L3-14 dropped by the materializer) |
  | J2 | `06b054a4…21d` | `c5243a7d…7e5` | 74 |

- **G0** is run as well, but only as a consistency check against the audit and AB-2 numbers. It is tuned-on, so it is
  excluded from the decision.

## Arms (`ablate.py`)

The budget is 10 s per task, one stream per (family, arm), 5 workers.

| arm | what it is |
|---|---|
| `ab2:none` | AB-2's `full` solver, unchanged code |
| `ab2:recursive` | AB-2's winning configuration |
| `reibest` | REI-best alone, through `Rei` |
| `rei:none` | `Rei` without the library |
| `rei:recursive` | `Rei`'s default configuration |

## Decision rule (fixed before the run; on J0-J2 only)

1. **The solver for the loop.** `rei:recursive` becomes the default if its total L1-L3 solves are at least
   `ab2:recursive`'s minus 3. A small tolerance is allowed because `Rei` also carries the memory and the canonical
   lineage that later steps build on. Otherwise AB-2's `full` stays the loop's solver, and `Rei` is revised before AB-3.
2. **Self-improvement check.** The recursive library must still help inside `Rei`: `rei:recursive` − `rei:none` on
   L2-L3 must be > 0, with more families positive than negative. If it is not, that is reported as a failure of the
   merged design.
3. **Everything else is descriptive:** which component solves what (`solved via`), library growth and recursion, and
   controls.
