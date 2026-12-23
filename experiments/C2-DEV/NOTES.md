# C2-DEV notes

## First run (aaab1cf, Verda, 2026-12-20): INVALID

The run failed its own native-path assertion, in matched wall clock and under both memory ceilings.
- Native search fell back to Python ("units beyond exact float range"): about 1,060-1,090 fallbacks per job for
  native2 and 1,570-1,620 for native3; native3 also had 548-561 fit-scan fallbacks.
- Each 7-session stream runs under one meter on the real clock. Its cumulative work units passed 2^52, and
  `rei/native_factorial._meter_state` then refused native execution.
- The guard existed because the Rust meter mirror computed virtual seconds as `units as f64 / scale as f64`, which
  equals Python's correctly rounded `int / int` only while the operands are exact in f64.
- The first run's outcomes are not interpretable as a NATIVE-2 vs NATIVE-3 comparison.

## Rerun: branch `claude/c2dev-fix` = aaab1cf plus only this fix

- `native/rei_native/src/search.rs`: `div_round`, a correctly rounded integer division (round half to even) equal to
  Python's `int / int` at any magnitude, used by the mirror's `seconds()`. Below 2^53 it is the same single exact
  division as before (bit-identical).
- `rei/native_factorial.py`: the guard moves from 2^52 to the i64 boundary (2^62).
- Test support only:
  - `native/rei_native/src/lib.rs`: the hook `units_to_seconds`;
  - `tests/test_big_units.py`;
  - `--preload-units` in `native/harness/factorial_equiv.py`.
- The same fix is on `claude/native-factorial-fd3a1f` as 20f749c.

**Smoke additions** in `verda_c2dev.sh` (they stop on failure): `tests.test_big_units`, and the search harness with
every meter preloaded at 4 × 2^53 (0 mismatching, no fallbacks).

**Local checks:**
- test_big_units, test_v7 and test_work: OK.
- Search harness at 4 × 2^53 (native3 flags): 288 runs, 0 mismatching, no fallbacks. Without preload: 288 runs, 0
  mismatching.
- C2-DEV smoke (2 sessions, 1 s): native-path assertion PASSED.
