# Erratum (DEV-1 and DEV-2): oversized memories disabled REI-best mid-stream

Found 2026-12-17, while REI's first study session ran.

## What happened

- A solution built from library entries can exceed the kernel's program limits (`cosmos.MAX_NODES` = 48,
  `MAX_DEPTH` = 9).
- `Rei.learn` stored such a solution in semantic memory. From then on, macfac-v1's retrieval raised
  `ValueError('program size/depth')` on every later task, so REI-best's whole stage was lost for the rest of the
  stream.
- The ablation runner caught the exception per task (`via = error:ValueError`), so the runs completed silently
  handicapped.
- Affected rows (deduce and bidir had already run first; only the REI-best stage was lost):
  - DEV-1: 265 of 1,079 REI-arm rows (`reibest` G0; `rei:none` G0/J1/J2; `rei:recursive` G0/J1/J2);
  - DEV-2: 263 of 888 rows (every arm, every K family).
- The AB-2 arms use no memory and are unaffected.
- The earlier G0 audit of REI-best (`experiments/AB-2-search-reach/audit_reibest_dev.py`, which also catches
  exceptions per task) probably hit the same failure. Its 7/0/0 is a lower bound.

## The fix (`rei/solver.py`)

- `within_limits(p)`: memory only stores programs inside the kernel's limits, and library extraction skips subtrees
  beyond them.
- The REI-best stage fails soft: it counts errors in `Rei.errors` and the runner reports them under `soft errors`.

## Corrected runs

Re-run once with the same runner, material, budgets and decision rules (`PLAN.md` here and in DEV-2). Only the affected
arms are re-run:
- DEV-1: `reibest`, `rei:none` and `rei:recursive` on J0-J2 + G0. The AB-2 arms keep their original rows.
- DEV-2: all four arms on K0-K2.

The corrected numbers replace the earlier readings in RESULT.md. The original result files stay as recorded.

## Second correction (2026-12-18): the first fix missed the cause

- The corrected runs (`D:/automata-eval/ab1/errata/dev1c.json`, `dev2c.json`) showed the same soft-error counts.
  A traceback on G0 found the real cause.
- `macfac.encode` stores **variants** of every memory (`semantic_memory.variants`: the program with one unary operator
  before or after it). A memory at the depth limit is valid, but its variant is one level deeper. `macfac.activate`
  then calls `size()` on the cached variant and raises.
- No remembered program was itself oversized, so the first guard (`within_limits`) never fired.
- **Fix:** `rei.solver.memorable(p)` admits a program to memory only if every variant is also within the limits. With
  it, REI-best runs through all of G0 without an error.
- The first corrected runs therefore measured the same handicapped system. They are kept for the record but are
  **superseded**. The affected arms are re-run again with the same rules (`dev1c2.json`, `dev2c2.json`).
- **REI's living lineage.** Her first study session (checkpoints 0001-0007) ran with the first, insufficient guard.
  Checkpoint 0008 (`python -m rei.life repair`) archived the 3 memories that broke retrieval. They stay in her
  vocabulary, with the reason recorded. Her study results in those checkpoints, including the cross-family drop, are
  confounded by the bug.
