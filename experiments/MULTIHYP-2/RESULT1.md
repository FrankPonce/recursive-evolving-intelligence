# MULTIHYP-2 Verda run 1 (f108d3d): a wiring crash, not a measurement

Raw outputs: `results/run1-crash/` (and `-smoke`). The frozen PREREG.md is unchanged; the rerun uses it as written.

## What happened
140 rows errored, all with `AttributeError: type object 'Resumed' has no attribute '_try'`: work_dev592 99, work_sm55
31, work_dev83 10, rep_dev83 10. All errors were under the work budget; the wall 10 s run had 0 errors.

- **Cause:** the composition source swapped `search.Enumerator` for a plain `Resumed` class while one compose1.stage
  ran, to resume its forward pool. Under work mode on native3, `rei/native_factorial.py` (`_meter_state`) reads
  `search.Enumerator._try` while a stage runs, and the plain class had no such attribute.
- **Why the smoke and local tests missed it:** the local test backend was Python. Without a meter, and without native
  REI-best, that check is never reached. The exception then escaped MH2's source loop, because AttributeError is not
  in MH.ERR, and errored the whole solve, incumbent included.

## Fix (this commit)
1. `Resumed` now SUBCLASSES the real `search.Enumerator`, so class-level reads resolve to the real (work-mode-patched)
   hooks. Instance attributes are delegated to the cached enumerator.
2. The widening sources are guarded: an ordinary exception in a widening source stalls that source and is recorded in
   `mh.sources.widen.by_source.<source>.error`. It never errors the solve. WorkExhausted (a BaseException) still passes
   through to MH2's limit handling.
3. `tests/test_widen.py::TestWorkBudget` runs widening under a work meter with an allowance for every source (forward,
   typed, compose). It also runs the compose source while a stage reads `search.Enumerator._try` / `.run` as native3
   does. That test fails on f108d3d and passes now.

## Numbers from the crashed run (not interpretable as an effect; recorded for completeness)
| | B hidden-valid / wrong | W |
|---|---|---|
| dev592, work 10 s | 175 / 2 | 76 / 2 (99 errors) |
| dev83, work 10 s | 24 / 6 | 15 / 6 (10 errors) |
| SM55, work 10 s | 36 / 1 | 6 / 0 (31 errors) |
| dev83, wall 10 s (0 errors) | 31 / 11 | 32 / 10 |

- Widening statistics where it ran: 47 tasks, 235 rounds, 2.2M candidates generated, 247 fits harvested.
- Oracle: any kept group passes hidden on 35 of 42 tasks with an oracle (counts only).
