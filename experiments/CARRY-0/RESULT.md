# CARRY-0: result

**Job:** cy0, from the freeze 319bc4d. Verda, AMD EPYC 9655, 8 vCPUs, 4 workers, native build, launched once by the main
session after the smoke. Exit 0, 417 tasks, 0 errors, 4 minutes. Aggregates are in `results/run1/` (summary and logs).
The rows stay outside git.

**Evidence status: development.** The 724 are development tasks. The textbook and PICK6 were chosen on them in
TEXTBOOK-1 to 3. The runner read the tasks; the builder did not.

## Verdict under the frozen rule: NOT WORTH BUILDING FOR SINGLE SHOT

The rule: fewer than 5 net new (right − 2 × wrong) on the 404 tasks without a PICK6 answer, at the better budget, with
the measured version (`KEPT_NAME_FIX` off) kills the build.

| measured version, 404 no-answer tasks | finds | right | wrong | net |
|---|---|---|---|---|
| 1 s of search work | 1 | 1 | 0 | +1 |
| **2 s of search work** | 7 | 6 | 1 | **+4** |

Best net **+4**, under the line of 5.

## Why: the search stops at level 2 when it does not know which function is needed

- With six functions offered and one or two required, size 3 finished within the budget on only **9 of 404** tasks at
  2 s, and on 1 of 404 at 1 s.
- Every other task stopped at size 2. All seven finds at 2 s have program size 4 or 5, counting the input; the search
  reached them only on those few tasks.
- In COMPONENT-1 the teacher's cut named the step's own pieces, so every piece was required and the space was small.
  Here REI does not know which of the six is needed. The one-or-two rule leaves 21 choices in one shared search, and
  the space at size 3 is too large for 1 or 2 s.
- The picker cost a median of 1.0 s of work on top, recorded apart as planned.

## Overlap with PICK6 and LAST

Every right find on a no-answer task is new against PICK6. Against LAST:
- At 2 s, measured version: 3 of the 6 right finds are on tasks LAST does not get right. On the 397 tasks that neither
  PICK6 nor LAST answered: 3 right, 1 wrong, net +1.
- At 1 s, the single right find is on a task LAST already gets right.

## Descriptive only: the fixed name filter and the wrong line

**Fixed name filter** (`KEPT_NAME_FIX` on, d_last, d_tail and d_take in the table). This is descriptive; the frozen
rule names the measured version.
- At 2 s: 7 found, 7 right, 0 wrong, net +7. At 1 s: the same as measured (+1).
- Only 3 of the 7 are on tasks LAST does not get right; on the 397 that neither answered, 3 right and 0 wrong.
- So the fix adds no new task against LAST. It removes the one wrong find and adds right finds on tasks LAST already
  answers.

**The 13 tasks PICK6 answers wrongly** (separate line; they cannot gain under the held-find rule):
- 7 found at 2 s, 3 right and 4 wrong; the same with the fix.
- If these finds replaced PICK6's answers, 4 of 7 would still be wrong.

## Limits and what was not tested

- One run, development tasks, one entry source (PICK6's six textbook functions), single shot only.
- **The lifelong half of `../COMPONENT-1/CARRY.md` was not tested here:** ONE REI's own entries, her own offer, the
  8 streams. Entries she built herself may compose differently from textbook functions picked from the visible cases.
  This result does not decide that case.
- It stays unbuilt until the COMPOUND-1 and ONE-MEM rerun results are read (main session, 2026-12-23).
- The search ran alone, outside the solver. A build would also have to share the solve's remaining time.
