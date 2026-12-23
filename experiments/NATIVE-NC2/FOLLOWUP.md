# NATIVE-NC2 follow-up: may 1b, the Rust stage pools, become the default?

**FROZEN 2026-12-22** by the last commit that changes this file, before the run. It replaces the freeze `7f00ecd`, which was not run: the main session asked that the switch read each call's own limits. The verdict of job `nc21` stays NO VERDICT for 1b (`RESULT.md`). This gate decides only whether 1b may be switched on.

## What changed since `5d0c8da`

- **Solver code, `rei/stage_pools.py`:** native and check mode apply only if charged work is the only limit of the call. This is read at each call: the clock of the enumerator and of the stage must be the active meter's, and there must be no wall deadline of a portfolio worker. With real time as a limit, alone or beside a work limit, the stages use the Python enumerator. Reason: `RESULT.md`.
- Default of `REI_STAGE_POOLS`: `python`. The arms set the switch themselves.
- `tests/test_stage_pools.py`: two new tests for the rule above, one of them through whole solves with a work limit, with both limits and with real time only; the test of the default follows it. **`tests/test_const_compose.py` is unchanged.**
- Current main is merged in.

## Run (`verda_followup.sh`), one job, identity first

Arms by switches, as in PLAN.md: P both Python, A 1b, B 1b and 3a. Development material only.

1. 724 tasks, work 10 s, once in P, A, B and once with both switches on `check`; one lifelong stream (3 sessions) in P, A, B.
2. The full unit suites in P, A and B.

The identity runs cover the changed line where it lets the Rust pools through (work budget). Where it keeps them out (real clock) no two runs are equal, because time decides; there the new unit tests check that the Python class is used, and the three
tests that failed run in all arms.

## Passes if all hold

- the identity gates of 1b and 3a in the frozen `verdict.py`;
- at least 2,000 enumerator runs compared in the check run, so the rule does not quietly keep the Rust pools out (`nc21`: 2,816);
- no test fails in A or B that passes in P, with the same modules in all arms. As in `nc21`, a failing module is run once more after the others of its arm and the second outcome counts;
- `test_const_compose.py` and `test_stage_pools.py` run and pass completely in all three arms.

**Then** the default of `REI_STAGE_POOLS` becomes `native`, in one line and its test. Otherwise 1b stays off. The timings are not rerun: 20.9 % less under a work budget (`nc21`). **Under a real clock REI keeps running the slow Python pools,** so 1b saves nothing there. The wall times of this job are not judged.

Expected length: about 55 minutes (`nc21`: 24 for the same identity runs, 29 for the suites).
