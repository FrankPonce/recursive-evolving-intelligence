# TEXTBOOK-DEFAULT: result

**Verdict under the frozen rules (`PLAN.md`, `AMENDMENT-2.md`): neither place may become the default at `e85f5f4`. Rule 1 names `first` the candidate. Rule 2c fails for both places.** No default is switched here.

- Rule 1 takes `last` only if it scores above `first` directly on the 724. It scored one point below.
- Rules 2a and 2b pass for both places.
- Rule 2c (no unit module fails that passes in main): `first` fails 6 modules, `last` fails 2.
- `gate.py final` stays at "incomplete, no verdict", because the owner dropped the wall and lifelong parts (`AMENDMENT-2.md`). Speed under a real-time limit and lifelong learning are therefore not measured.

**Dated addition, 2026-12-23: the second run passed, and `first` is now the single-shot default (section "Second run").**

The main session recommends `last` to the owner. That would overrule rule 1 after the result is known, so it is the owner's decision and has to be recorded as one.

Run 2026-12-23 on Verda from `e85f5f4`: parts `single`, `unit-first`, `unit-last`. Development evidence: reused tasks and taught knowledge, written by a model of the same vendor (TEXTBOOK-1).
Score = extra right - 2 x extra wrong.

## Single shot, work 10 s

| | today | `first` | `last` |
|---|---|---|---|
| the 724, right / wrong | 259 / 10 | 302 / 13 | 295 / 10 |
| score against today | | +37 (52 gained, 9 lost, p 9e-9) | +36 (36 gained, 0 lost, p 1.5e-11) |
| F0-F7 (1,184, warning only), right / wrong | 312 / 16 | 355 / 29 | 356 / 24 |
| score against today | | +17 (51 gained, 8 lost) | +28 (44 gained, 0 lost) |
| wall on the 724, all tasks | 469 s | 1,090 s | 594 s |
| median wall per task | 0.61 s | 1.54 s | 0.88 s |

- **`last` against `first`:** on the 724, 9 gained, 16 lost, 3 fewer wrong: score -1. On F, 11 gained, 10 lost, 5 fewer wrong: score +11. Neither difference in right answers is significant (one-sided p 0.11 that `last` is worse on the 724).
- **Every check of the part passed:** both off switches give main's rows, repeated runs in other orders and with other hash seeds are equal, every answer with a textbook function compiles.
- **Estimate before the run:** `first` +37, `last` +25 to +37. Both were right. Correcting TEXTBOOK-3's acceptance check took `last` from +23 to +36 on the same tasks.

## The unit failures

1,342 tests in 207 modules per place. (a): the test described today's default. (b): a fault in the textbook. Seven of the eight are faults, and they come from two causes.

| place | module | kind | cause |
|---|---|---|---|
| `last` | test_scheduler | a | expected exactly today's specialists; now states off, `first` and `last` |
| `last` | test_work | b | picker without a limit: a solve went over its allowance |
| `first` | test_seq_default | b | same: on lists of 300 to 2,000 elements the picker used the whole 2 s |
| `first` | test_parallel_batch | b | same: on lists of 30 elements the picker costs 2.0 to 2.7 s and the allowance was 2 s, so no search ran |
| `first` | test_trace_report | b | same: allowances of 0.5 and 0.3 s were gone before any stage |
| `first` | test_whymissed | b | same: the question to the solver had 0.05 s |
| `first` | test_portfolio_pool, test_portfolio_pool_bank | b | the worker pool took REI's state after `first` had added its functions |

**Cause 1, no limit on the picker.** Fixed in `9b4e959` (`AMENDMENT-1.md`): the picker may use a fifth of the allowance and stops before exceeding it.

**Cause 2, the worker pool's snapshot.** Where a process cannot be forked, the portfolio's workers replay a solve from a copy of REI taken before it. `first` enters earlier than that copy, so the copy held the task's functions. The pool sends
a new copy only when the sizes of REI's stores change, so the next task with equally many functions was replayed with the previous task's. The programs were the same in the failing runs, but the charged work differed from the sequential runner's.
The copy is now taken without the textbook (`textbook.before`). The picker's limit alone would have hidden this at the tests' 1 s, where the picker stops and offers nothing, so test_portfolio_pool has a new case at 2 s with functions offered.
It fails without the fix.

This was not only a matter for tests: in real time the pool is REI's normal path on Windows with two or more cores, so with `first` as the default its workers there would have searched with another task's functions. Under a work budget
the default never uses the portfolio, so none of the measured solves did.

**Real time, corrected as well.** The picker's limit counted work units only, so on a slow machine it could take more of the clock than its share. Without a work budget the clock now stops it too. A pool worker now gets the parent's pick
instead of repeating it, which had cost each member that time again. Neither change touches a solve under a work budget.

No test was deleted, and none of `first`'s six was pinned or loosened. test_scheduler's portfolio case needed the same restatement as its serial ones: every specialist is a member there, so the textbook has an entry.

### Checked on the laptop, Python backend only

- **Control:** four of the six failing modules of `first` (test_seq_default, test_trace_report, test_whymissed, test_portfolio_pool) were run on `e85f5f4` and fail there the same way.
- **Corrected version, default switched on:** test_scheduler, test_work, test_portfolio_pool, test_portfolio_pool_bank, test_trace_report and test_whymissed pass with `first` and with `last`.
- **test_seq_default is not settled.** With the default switched on it failed here for both places. In a separate timing check both places solved its task in 2 of 2 tries at the test's 2 s. The laptop leaves little margin: without the
  textbook the lifelong solve finds nothing at 1 s. On Verda with the native backend `last` passed it at `e85f5f4`. Only a native run can tell whether it passes now.
- **test_parallel_batch was not run after the fix.** It needs the native backend. Its cause is the missing limit by measurement: the picker's cost on its inputs is above its whole allowance.

## Do the numbers carry over to the corrected version?

Yes, for both places. `limit_check.py` finds no row of `first` or `last` at the limit, on the 724 or F: the largest picker cost is 1.81 s and the limit 2.0 s. The pool fix and the clock limit do not act under a work budget. So `single` need not run again.
Still needed for rule 2c: the unit suites once, on the corrected version and the native backend, with the chosen place on.

## What the limit costs

The picker costs about 1.0 s for a median task of the 724 (0.8 to 1.2 s for the middle 80 %), whatever the allowance. A picker that is stopped offers nothing. So the gain above holds for 10 s of work, and shrinks with the allowance:

- at 5 s, about half of the 724 tasks would get no functions
- at 2 s, about 98 %
- at 10 s, lists of 30 elements already reach the limit (2.0 to 2.7 s for four examples)

These shares are computed from the measured picker costs, not from runs. A cheaper picker, or one that offers its best functions so far when stopped, would change answers and needs its own check.

**Addition, 2026-12-23:** a second run is frozen in `PLAN-2.md`, on main `b6dd962` and the corrected version. test_seq_default passed for both places in the check before that freeze.

## Second run (`PLAN-2.md`, frozen at `b0e8f1f`, main `b6dd962`)

**Verdict under the frozen rule: `first` becomes the single-shot default.** Every check of the three parts passed. Switched on 2026-12-23; `REI_TEXTBOOK=0` switches it off. Lifelong stays off.

| | today | `first` | `last` |
|---|---|---|---|
| the 724, right / wrong | 259 / 10 | 302 / 13 | 295 / 10 |
| score against today | | +37 (52 gained, 9 lost) | +36 (36 gained, 0 lost) |
| F0-F7 (reused, warning only), right / wrong | 312 / 16 | 355 / 29 | 356 / 24 |
| score against today | | +17 (51 gained, 8 lost) | +28 (44 gained, 0 lost) |
| wall on the 724, all tasks | 461 s | 1,062 s | 566 s |

- **Only the first 50 of the 100 functions were used:** the picker looks at no others, so the result says nothing about the second half.
- **The scores are those of the first run,** as expected: the corrections act only at the picker's limit and outside a work budget.
- **Unit suites:** 222 modules, 1,434 tests per place, no module fails that passes in main.
- **The choice rests on one point.** `last` loses no answer, has fewer wrong ones, scores 11 points higher on F and takes about half the time. The rule counted the 724 only.
- **An error in the gate's comment.** `gate.py` skips `engine/tests/test_eh2a1.py` as known to fail because it "needs a git history". That is wrong: it fails on an assertion (`None` instead of `'k000'`). The main session ran it on
  main without the textbook, and it fails there the same way, so the textbook is not the cause. The frozen gate is left as it is.
- **Still not measured:** a real-time limit and lifelong learning.

## Evidence

`results/single.json`, `results/unit-first.json`, `results/unit-last.json`; second run: the same names with `run2-` (counts only). The rows contain programs and stay outside the repository.
