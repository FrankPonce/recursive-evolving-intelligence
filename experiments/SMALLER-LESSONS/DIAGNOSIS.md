# SMALLER-LESSONS diagnosis: why do small inner steps fail at 10 s? (reading plan, before running)

**Status:** plan and runner, 2026-12-22, written before any diagnosis run. This is descriptive. The frozen kill test
(`KILL-TEST.md`, freeze 261226c) and its result (`RESULT.md`, STOP, K = 1 of 23) are unchanged, and nothing here can
reopen the STOP. Asked for by the main session after the result: 17 of 21 failing chains broke at an inner step.

## Material and runner

The same 23 concepts, witnesses and custodian files as run 1 (hashes in `KILL-TEST.md`), read only by the runner on
Verda. The builder does not open them. Runner: `diag.py`, which uses the frozen `killtest.py` functions unchanged.
Verda script: `verda_diag.sh`. Tests: `tests/test_smaller_lessons_diag.py`.

**Phase 1, replay.**
- Run 1's chain is replayed for every concept, step for step: same cut, seeds, cases, budgets (10 s, relearn 5 s) and
  gate.
- It records which steps were kept and, before each step, the pieces REI held.
- **Replay check:** the per-concept counts are compared with run 1's `rows.jsonl` (taught and kept, outer and element,
  bare and repeat skips). The number of matching concepts is reported. Work budgets are deterministic across processes
  (Gate 0), so all 23 should match. Any mismatch is reported and qualifies the reading.

**Phase 2, the 2 × 2.** Every non-skipped step that was not kept in the replay is solved again, each cell in a fresh
process:

| cell | pieces held | work |
|---|---|---|
| S10 | as run 1 left them | 10 s (the replay itself) |
| S60 | as run 1 left them | 60 s |
| W10 | run 1's pieces **plus every child step installed as a correct piece** from the witness | 10 s |
| W60 | the same | 60 s |

- **Child steps:** the nearest steps strictly inside the step, in any scope. A loop body inside the step is a child
  (installed as an element procedure).
- **Installing:** a child is installed with the kill test's own `keep_step`, as the witness subtree on its own visible
  cases: a library entry for list → list, a procedure otherwise. Installation failures are counted.
- **Gate:** every cell uses the same gate as run 1, with one relearn at half the cell's work.
- **Which steps:** roots are included and reported apart from inner steps.

**Per step** (ids and counts only, never a program, input, output or concept text):
- outcome in each cell: found, kept (passed the gate), right on hidden cases, gate rejection;
- whether the found program calls a held or installed piece;
- the step's children: how many, how many bare, how many kept in run 1;
- size (nodes, a constant = 1), depth in the witness, and input and output kind (number, bool, list, list of lists,
  nested);
- whether the step lies inside a loop body;
- whether it is the concept itself.

**Bare-skip counter:** per concept, the bare skips that have a direct argument `['lit', n]` with |n| ≥ 10. Such a
constant is built from several kernel nodes, so that skip may have lost a piece.

## Reading (fixed now, applied in this order to each step not kept in S10)

| class | condition | reads as |
|---|---|---|
| **budget** | kept in S60 | the step is reachable with more work, with the pieces she had |
| **no children, not built at 60 s** | not kept in S60, and no non-bare child | not a missing-piece question: the step itself is out of reach |
| **missing piece** | not kept in S60, kept in W10 | a child piece she lacked was the obstacle |
| **missing piece and budget** | not kept in S60 or W10, kept in W60 | both |
| **not built from given pieces** | not kept in any cell | even with correct children installed and 60 s, the search does not build this one step |

**Reported for each class:** the step sizes, types, depth and in-body count. For the last class also the input → output
types, so that "which types and sizes" can be named.

**Also reported per cell:**
- kept-but-wrong;
- gate rejections;
- found programs that call a piece;
- steps whose run-1 children were all kept.

**What each class would imply** (a reading, not a decision):
- **budget:** the search reaches the step at 60 s.
- **missing piece:** a better cut, or keeping more of the children, would help.
- **not built from given pieces:** the search does not compose correct pieces into one more step. The fix belongs in
  how pieces are offered or composed (and for loop bodies, whether procedures are usable inside them), not in lesson
  size.

## Budget

- **Steps:** about 83 not kept in run 1 (133 taught − 50 kept), roots included. Each gets 3 extra cells, each at most
  its work plus a half relearn.
- **Estimate:** at run 1's rate (1,719 reference s in 142 s of wall time on 2 workers), about 15 to 20 minutes on
  2 workers, including the native build.
- **If time is short:** `INNER_ONLY=1` leaves the root cells out, about a quarter of the work.
- **Smoke first:** `SMOKE=1` on the builder's toys, budgets 1 s and 2 s.

## Disclosures

Development evidence, same-vendor material (mbx), spent concepts.

**Installed children come from the witness:** a teacher with the reference program. W cells say what correct pieces
would allow, not what REI finds.

## Result (run sd1, appended after the run; the plan above is unchanged)

**Run:** `df4f233`, job rei-build/sd1, launched by the main session. Verda, AMD EPYC 9655, 2 workers, 13 minutes. Smoke
was clean.

**Integrity:**
- The replay matches run 1 on 23 of 23 concepts.
- 0 replay errors, 0 cell errors, 0 installation failures.
- Kept-but-wrong in a cell: 1 (a root at S60).

**Aggregates:** `results/diag1/` (`diag-summary.json`, `steps.jsonl`, `replay.jsonl`; ids, flags and counts only).

| class | inner steps (62) | roots (21) |
|---|---|---|
| budget (kept at 60 s with run 1's pieces) | 2 | 2 |
| no children, not built at 60 s | 5 | 0 |
| missing piece (kept at 10 s with correct children) | 4 | 5 |
| missing piece and budget (kept only at 60 s with correct children) | 4 | 2 |
| **not built from given pieces** | **47** | **12** |

### Reading

- **The largest class by far: not built from given pieces, 47 of 62 inner steps.**
  - These steps stay out of reach even with every child installed as a correct piece and 60 s.
  - In 43 of the 47 the W60 cell found nothing at all (mean work 54.9 of 60 s). 4 found a program that the gate
    rejected.
  - Their full sizes run from 5 to 28 nodes (median 8).
  - Types: list → list 22, list → number 14, number → number 4, other 7.
  - 39 are outer steps and 8 are inside a loop body.
  - With the children replaced by calls, most should be one or two operators plus bare arguments. That is a very
    small program, so the failure is not explained by size alone. DIAGNOSIS-2 asks why.
- **Missing piece and budget are small classes:** 8 and 2 inner steps, 7 and 2 roots. Neither a finer cut nor more work
  alone would open most of the failures.
- **Bare-skip constants:** 7 of the 82 bare skips have a constant of 10 or more as a direct argument. Those skips may
  have dropped a piece the kernel builds from several nodes. That is at most 7 steps.
- **Rows that cannot be separated here:** whether the 47 fail because the pieces are not offered to the stage that
  would need them, or because they are offered but not reached. DIAGNOSIS-2 checks each stage's vocabulary and caps
  against the assembled program.

## Annotation (2026-12-23): the hidden-helper fault

This is annotation only. The verdict and every number above are unchanged.

- **The fault:** this experiment solved with learned procedures hidden from ordinary search (rei/relevant.py
  `installed()`, `taught.HIDDEN`). Under that setting, a kept library entry (a list piece) that calls a learned procedure
  stops running, because its helper is hidden. sm0 found this; LESSONS-3 measured it.
- **What it means here:** where the run kept such pieces, results that depend on them may be understated, and a
  negative result may be more negative than the mechanism deserves. How much is not known: whether any kept piece here
  called a procedure is not recorded.
- **Since 2026-12-23**, rei/taught.py keeps such helpers visible by default (`taught.HELPERS`; see
  experiments/LESSONS-3/RESULT.md). The behavior is identical whenever no library entry calls a procedure.
  `REI_TAUGHT_HELPERS=0` restores the behavior this run had, for exact replays.
