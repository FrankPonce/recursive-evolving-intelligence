# LIB-RESTORE: does running library entries that call solve-only operators change REI? (plan, frozen before the run)

**Status:** frozen by the commit that adds this file with its script, 2026-12-23. Builder: neuro-a. Launch: the main
session, once, on a 16 vCPU machine.

**Tree:** `claude/taught-restore` = main 59f072c + om2's 319c371 (merged, so `experiments/ONE-MEM/run.py`, `rei/onerei.py`
and `rei/onerei_memory.py` are byte-identical to om2's) + the change below. Against 319c371 only `rei/solver.py`,
`rei/work.py`, `rei/taught.py` and `rei/lessons.py` differ.

**The change under test:**
- **`rei/solver.py` `Rei._named`:** a library entry whose body calls an operator that exists only during a solve (a
  stage's or specialist's own, for example `e_zscan`) now runs with that operator installed for the entry's own execution
  only. The search's table never gains it. Before, such an entry failed with "unknown operator" in every later solve,
  lifelong ONE REI included.
- **Default and replays:** on by default (`LIB_RESTORE`); `REI_LIB_RESTORE=0` restores the old behavior. The behavior
  is identical whenever no entry calls an operator missing from the live tables.
- **`rei/work.py`:** ordinary entries are recognised as before (sm0's finding, cfaee57). Restore entries are opaque with
  a stable key.
- **Also on the branch:** `rei/taught.py`'s `restore_ops` / `store_types` and `rei/lessons.py`'s `keep_step`. These
  touch only learned procedures, which ONE REI and the single-shot benchmark do not hold.

## Arms and checks

1. **Single shot, the 724 at work 10 s, native3, arm NEW+ALL+M2r+W2** (bench_mode, as BUDGET-60): one run with
   `REI_LIB_RESTORE=0` and one with the default. **Gate:** every row identical except the clock (`wall_s`, `cpu_s`).
   Single shot holds no library entries, so any difference is a fault.
2. **Lifelong ONE REI, all 8 streams, the default (fix on),** with `experiments/ONE-MEM/run.py --arms ONE`. The
   configuration equals om2's: 319c371, native3, work 10 s, 8 sessions, the same orders, MEMORY off.
   - **Reference:** the ONE arm of om2 (`REF`), on main 59f072c, which is this solver without the fix.
   - **Identity gate:** stream S0-S3:XYZW again with `REI_LIB_RESTORE=0`. It must equal REF's rows for that stream,
     clock aside.
3. **Counts:**
   - how many `_named` installs held an entry needing a solve-only operator, and how many such entries (from
     `REI_LIB_RESTORE_LOG`);
   - how many solve rows differ between the default run and REF.
4. **Unit tests before the arms:**
   - the full unit suite alone, which stops the job on failure (`experiments/ONE-REI-2/unit_gate.py`, as om2);
   - `tests/test_context` alone with the native build, in both settings. The job stops if it fails with the default but
     passes with `REI_LIB_RESTORE=0`, which would be a regression. A failure in both settings is recorded and does not
     stop the job: it fails on the laptop with the fix off too.

## Rule (written before the run)

**Measure for the changed rows:** the net-gain rule, with the distinct task as the unit, over the 8 streams.
- For each task, count its right answers (`hidden_ok`) and wrong answers (a visible fit that fails hidden) across its
  rows, in the default run and in REF.
- A task **wins** if its right count rose and **loses** if it fell.
- **Extra wrong** is the number of tasks whose wrong count rose, minus those whose wrong count fell.
- net = wins − losses − 2 × extra wrong.

**MERGE** (it is a bug fix) if all of these hold:
- single shot is identical;
- the identity gate is identical;
- the unit suite passes;
- test_context did not regress;
- net ≥ 0.

**Otherwise DO NOT MERGE.** A failed identity check is a fault to explain, not a result.

## Run

- **Command:** `REF=<om2's results folder holding one/ONE__*.jsonl> bash experiments/LIB-RESTORE/verda_lib_restore.sh`
- **Smoke:** `SMOKE=1` uses 2 sessions, 1 s, 2 streams and 20 tasks. It needs no REF, and skips the gate and life
  comparisons.
- **Estimate on 16 vCPU:**
  - single shot: two runs of the 724 at 10 s on 16 workers, about 2 × 10 minutes;
  - lifelong: 9 stream processes in parallel, as om2's ONE arm (about om2's time for one arm).
  - In all, about 1.5 to 2.5 hours.


## Refrozen (2026-12-23), the unit gate only

- **Why:** om2 stopped at its unit gate before any arm ran. The cause: test_filter1, test_filter1b and
  test_filter1b_diagnosis switched the backend to Python in `setUpModule` and never back, so later modules in the same
  process ran without the native runner. This script used the same one-process gate and would have stopped too.
- **What changed:** the ONE-MEM rerun's gate (38267b6, from const-compose) is taken over unchanged, and 38267b6 is merged
  into this branch:
  - the four modules om2 stopped on run first, each alone;
  - then every module runs in its own process (`experiments/NATIVE-LOOKUP/suite.py`), judged by
    `experiments/ONE-MEM/unit_gate_modules.py` (a module running 0 tests counts as failed; known set as there);
  - the three test modules now restore the backend in `tearDownModule`.
- **Nothing else changed:** arms, rule and budgets as frozen.
- **REF** is now the ONE arm of the ONE-MEM rerun on 38267b6 (`results/one-mem-rerun/one/ONE__<stream>.jsonl`). That
  tree is the same as this one except the change under test.
