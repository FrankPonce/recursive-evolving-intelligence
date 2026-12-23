# LIB-RESTORE: result

**Job:** rb2, from the refreeze 68f5a48. Verda, AMD EPYC 9655, launched once by the main session. Exit 0, 45 minutes.
Aggregates are in `results/run1/` (comparison outputs, unit gate, logs); the rows stay outside git.

## Literal outcome under the frozen rule: DO NOT MERGE (single shot not identical)

| condition (PLAN.md) | measured | holds |
|---|---|---|
| single shot identical (`compare.py single`) | **593 of 724 rows differ** | **no** |
| identity gate identical (one stream against REF) | 808 of 808 rows equal | yes |
| unit suite passes | gate passed (1,338 tests in 209 modules; only the known module failed) | yes |
| test_context did not regress | ok with the default and with `REI_LIB_RESTORE=0` | yes |
| net ≥ 0 over the 8 streams | 0 of 6,400 solve rows changed, net 0 | yes |

Read literally, the rule says DO NOT MERGE, because the single-shot comparison is not identical.

## The comparison's fault (dated addition, 2026-12-23, after the run)

- **What differs:** the main session compared the 593 differing rows field by field. Apart from the clock fields that
  `compare.py` already strips (wall_s, cpu_s), the only differing field is **`rss_peak_mb`**, the worker's memory
  high-water mark. It is a measurement of the process, like the clock, not an outcome of the solve.
- **Everything else is equal:** every answer, program, stage and work unit. Both runs score 259 right and 10 wrong.
- **The corrected comparison:** `compare.py` stays as frozen. A new script, `compare_mem.py`, imports it and also
  ignores `rss_peak_mb` in the single-shot check. On the same rows it reports **0 of 724 differing, identical**
  (`results/run1/check_single_mem.json`).
- **Reading:** a fault of the comparison, not of REI. With the corrected comparison every condition holds. The main
  session merges the fix on that basis.

## What this run shows and does not show

- **Harmless here:**
  - single shot is identical, apart from the memory reading;
  - the identity stream is identical;
  - lifelong changed no row.
- **Its benefit is not shown by this run.** No install in the 8 lifelong streams held a library entry that needed
  restoring (0 installs, 0 entries in the restore log). This material never exercised the fix.
- The fix stays justified by its tests: a saved store whose entries call solve-only operators runs after a reload,
  where before it failed with "unknown operator".

## Limits

- Development material: dev592 streams, the 724.
- The corrected comparison was written after the run, for a field the frozen script did not anticipate. It is
  recorded beside the frozen script, not in place of it.
