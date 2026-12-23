# NATIVE-CORE follow-up: may 2a, 2b and 2c be switched on?

**FROZEN 2026-12-23** by the last commit that changes this file, before the run. The verdict of job `ng1` stays **NO VERDICT** (`RESULT.md`). `GATE.md` asks for a new gate under a new freeze after a fix; this is that gate. It judges identity and tests, not time: the wall times are `ng1`'s.

## What changed since `409f976`

- **Cause of the failed test:** `per_call.py` now enters REI's `language()`. A measuring script only; no solver code.
- **The three switches** are `native` by default as before; new: `REI_LEGACY_DEFAULTS=1` sets them to `python`, and `REI_TEXT`, `REI_METER`, `REI_RUN` still win over it one by one.
- **`rei/neuro_c2.py`:** choosing the 400 smallest programs of a pool writes the text only for programs that can be among them. **This also runs under work budgets**; it must give the same programs in the same order (checked in `tests/test_stage_pools.py` and by the rows below).
- **Real time only:** the deadline fix (`RESULT.md`). The Rust line changed in `run.rs` reads the clock only if a time limit was given.
- Main `e5e0254` is merged in: a plain lifelong REI now runs ONE REI's loop.

## Run (`verda_followup.sh`), development material only

1. **Single shot,** 724 tasks, work 10 s, no switch set: 8 workers; 5 workers in reversed order with a second hash seed; the first half with 1 worker and the second seed; the second half with 2 workers.
2. **Lifelong with contexts:** 4 streams, 4 workers; 1 worker with a second seed; a cut in the middle.
3. **Lifelong default:** one stream, 2 sessions. ONE REI with the three switches on `python`, then a plain `Rei()` with the defaults. `ng1`'s lifelong rows are no reference here, because main's lifelong path changed since.
4. **Unit suites,** `tests` and `engine/tests`, one process per module. As before, a failing module runs once more alone and the second outcome counts.

## Passes if all hold

- every single-shot row equals `ng1`'s row of main `16724b6` in every field but clock and memory (reference pinned by hash);
- the lifelong rows of 2 are equal over the three runs, and those of 3 are equal in the fields `identity.py` compares, units included;
- both hash seeds took effect; native build of this tree, `native3` and all three steps in Rust in every worker that records it; no unexplained fallback to Python;
- no unit test fails except `test_eh2a1`'s time-limited test, which failed on main in `ng1`; every module of main ran; the modules of this change pass completely.

**Then** the branch merges with the three steps on. Otherwise nothing merges.

**`REI_STAGE_POOLS_WALL` stays `python` whatever comes out.** Its own check: `DEADLINE=1` with the same script, 724 tasks twice at 10 real seconds with Rust pools. It passes if no solve runs past the limit by 5 % or more. Even then, turning it on is a separate decision.

Expected on 8 vCPU: smoke about 8 minutes, full 20 to 25. `DEADLINE=1` on 16 vCPU: about 30 minutes.
