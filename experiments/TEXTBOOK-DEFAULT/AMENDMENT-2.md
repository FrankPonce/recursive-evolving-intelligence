# Amendment 2 (2026-12-23): fewer parts, by the owner's decision

The owner decided, relayed by the main session: validate the end product hard, but do not run several passes for every single change. `PLAN.md`, `gate.py` and `verda_gate.sh` stay as frozen at `e85f5f4`.

**Known when this was written:** `unit-last` from `e85f5f4` had failed, on a solve that went over its allowance (`AMENDMENT-1.md`). **Not known:** the results of `single` (job tds) and `unit-first` (job tdu), both still running.

## Dropped

| parts | what they would have decided | where it is measured instead |
|---|---|---|
| wall-1, wall-2, wall-3 | rule 2d, right answers at 10 real seconds | the validation of the combined REI (textbook, memory, lessons, library fix), once |
| life-today, life-first, life-last | rule 4, the lifelong default | the same validation |

`gate.py final` will therefore stay at "incomplete, no verdict". The adoption is a decision on fewer checks than the frozen rule asked for, and RESULT.md has to say so.

## What adoption rests on

1. **Which place:** rule 1, unchanged. `last` if it scores above `first` directly on the 724, otherwise `first`.
2. **Rules 2a and 2b, unchanged,** from `single`: score above 0 with p < 0.05 on the 724; repeated rows equal; both switches give main's rows exactly.
3. **Rule 2c, unchanged,** on the version that ships. That is the one with the picker's limit (`9b4e959` or later), because `e85f5f4` breaks the strict allowance in both places. The winner's unit suites have to pass there once,
   with the default on.
4. **The numbers of `single` carry over** to that version if `limit_check.py` finds no row at the limit in the raw rows of `first` and `last`. This replaces the second run of `single` that Amendment 1 asked for. If a row is at the limit,
   `single` runs again.
5. **No fallback.** Rule 3 used it only for a failure of rule 2d, which is no longer measured here. If the chosen place fails 2 or 3, nothing is adopted until the fault is fixed.

F0-F7 still only warn.

## What stays open

Speed and lifelong learning are unmeasured for both places at adoption. Under the work budget `first` took 2.3 times today's wall time on the 724 in TEXTBOOK-3. Rule 4 gave the lifelong default only after a score above 0 on the 8 streams.
That score will not exist before the combined validation, so until then the lifelong default stays off, and the combined validation turns it on for its own arm.
