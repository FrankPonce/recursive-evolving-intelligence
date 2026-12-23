# BARE-STEP: notes after the freeze

## 2026-12-22: scorer fix, before any reporting run

**What happened.** Job bs1 (freeze `dd533dc`) stopped in its smoke run, in the scorer: `ZeroDivisionError` at `score.py:115`. The smoke takes the first 24 tasks, so one concept had bare
tasks and no wrapped ones. Build, hash check and solves were fine. The full run never started, and no reporting result exists.

**What changed (`score.py` only).**
1. The size table, which is descriptive, skips a concept with no wrapped tasks. In smoke this lets a cut list through; the smoke verdict stays "SMOKE ONLY".
2. In a full run, a cut task list now makes the verdict **INVALID**, without a crash. A concept is cut if an arm is empty, or if its 3 input sets do not all have the same tasks. The count
   is printed as `concepts_with_cut_task_lists`.

**Not changed:** the measures, thresholds, verdicts, task file, generator, solver arm, budget and script. The plan already made a missing row INVALID; this extends the same check to tasks
missing from the list itself.

**Checked on made-up concepts only.** The frozen scorer reproduces the crash on a cut list, and the fixed one does not. Every possible first-n cut, a missing arm, a missing set and a missing task
give INVALID in a full run and no crash in smoke. On the complete dry-run list, the old and new scorers give identical totals.

**The reporting run uses the commit that adds this note.** mbx's task file is unchanged (SHA-256 `c0ff47ea...55166`).

## 2026-12-22: the first scoring is INVALID; cause, and a corrected scorer

**First scoring (stands in the record).** The reporting run (`4db0dbe`, 414 of 414 rows, no row errors) ended **INVALID**: the scorer's re-run disagreed with the solver's own hidden check on
36 of 171 programs (21 %, limit 2 %).

**Cause, in the scorer only.** `score.py` re-ran every program with one basic set of operators. Each solver stage checks its programs with its own set. All 36 programs use the running fold
`e_scan0`, which only REI-best's stages install (macfac-v1 30, conceptgraph-v1 6). The re-run raised "unknown operator", and the scorer read that as "wrong". mbx, who holds the rows, counted
this and reported counts only. With `e_scan0` present, all 36 agree with the solver, and the other 135 still do. Pieces with `e_scan0` failed the same silent way, so "acquired" and D in the
first scoring are not usable. Right and wrong come from the solver and are not affected.

**Correction: `score_corrected.py`, a new file; `score.py` is unchanged.** Each program and its pieces run with the operators of the stage that returned it. An unknown operator is now counted
in the integrity block as well as failing. The measures, the piece definition, the summary, the thresholds and the 2 % check are imported from `score.py`.

**Checked on made-up concepts only** (10 s, native3, laptop): on 24 tasks from four made-up running-state concepts, the first scorer disagrees with the solver on 6 of 8 programs, the
corrected one on 0 of 8. On 48 tasks from eight other made-up concepts, both disagree on 0 of 15 and give the same totals. Tests: `tests/test_bare_step_corrected.py`.

**Next.** mbx scores the same rows once with `score_corrected.py`, into a new file. No new solve. The result is reported as a corrected scoring after an INVALID first scoring, with both shown.
The correction was written after the first totals were known. If the corrected check still exceeds 2 %, BARE-STEP ends INVALID.
