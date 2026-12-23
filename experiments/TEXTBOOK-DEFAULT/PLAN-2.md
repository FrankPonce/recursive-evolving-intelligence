# TEXTBOOK-DEFAULT, second run (FROZEN 2026-12-23, before this run)

**Question:** as `PLAN.md`: may the textbook be on by default in single shot, and in which place, `first` or `last`?

**The first result was known when this was frozen.** `RESULT.md`: on the 724, `first` +37 and `last` +36, `last` one point below `first` directly; on F0-F7 +17 and +28; unit modules failed for both places. This run repeats a known
comparison on known tasks. It is not an independent confirmation, and its numbers must not be added to the first run's.

`PLAN.md`, `gate.py`, `verda_gate.sh` and the two amendments stay as they were. This file replaces them for the second run where it says so.

## Why a second run

Ordered by the main session. What would ship is no longer what was measured:

- **Main moved** from `59f072c` to `b6dd962`: memory on by default in lifelong mode, the library-restore fix, piece-first lessons.
- **The picker has a limit** (`AMENDMENT-1.md`). By `limit_check.py` this changed no measured row: none was at the limit. The same holds for the corrected worker pool and the clock limit, which do not act under a work budget.
- **The unit failures are corrected**, and rule 2c has to hold on the version that ships.

Two gaps showed up only in the combination with the new main, and are corrected with tests:

- **Memory:** a kept program that calls a textbook function was neither stored nor recalled, because the memory runs programs outside a solve's tables.
- **Lessons:** a taught step whose program calls a textbook function could not be kept as a procedure.

Both concern lifelong learning and lessons, not the single-shot solves of part `single`.

## Unit modules, checked before the freeze

On the laptop, Python backend, both defaults switched on, one module at a time:

- **All modules that failed in the first run pass with `first` and with `last`,** except test_parallel_batch, which needs the native backend. test_seq_default, unsettled in `RESULT.md`, passes for both.
- **23 modules that came or changed with the new main** ran as well. One was a real difference: a toy lesson in test_compound is not acquired with `last` at an allowance of 2 s, because ordinary search finds a step after 1.85 s and `last`
  keeps the last 20 %. At 10 s, the lessons' real allowance, it is acquired. The test now runs without the textbook, with that reason in it.
- **Expected on Verda:** test_component2 compares files with a git commit and fails in any archive, today's main included, so the gate does not count it.

## Arms

| arm | tree |
|---|---|
| today | main `b6dd962`, untouched |
| first | the freeze commit with the default set to `first`, single shot and lifelong |
| last | the same with `last` |

## Parts

`verda_gate2.sh`, 8 vCPU: `single` (24 minutes in the first run), `unit-first` and `unit-last` (12 and 10 minutes, now more modules). They may run on separate machines or one after another on one. Everything a part does is unchanged.
The unit parts switch the textbook on in lifelong mode too, although only single shot is decided here, because the combined validation will run it there.

## Rule

`PLAN.md`'s rules 1, 2a, 2b and 2c as amended by `AMENDMENT-2.md`, applied by `gate2.py`:

1. **Candidate:** `last` if it scores above `first` directly on the 724, otherwise `first`.
2. **The candidate may become the single-shot default** if its score against today on the 724 is above 0 with p < 0.05, every check of `single` that is not about the other place alone passes, and no unit module fails that passes in
   today's main.
3. **No fallback.** If the candidate fails, nothing is adopted until the fault is fixed.
4. **F0-F7** can only warn.

The lifelong default is not decided here. It stays off until the validation of the combined REI, which also measures speed at real time.

The main session's preference for `last` does not override rule 1 (its own instruction).

## Expectation

The same numbers as in the first run, because nothing that changed acts on these solves: today 259 / 10, `first` 302 / 13, `last` 295 / 10, so `first` by one point. If they differ, something changed that I do not know of, and that has to be
explained before anything is adopted.
