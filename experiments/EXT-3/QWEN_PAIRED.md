# EXT-3: today's REI against Qwen3.5-2B on the same 72 tasks (2026-12-22, development, from saved rows)

**Result.** On the same 72 scored tasks (task ids identical), today's default REI solves **31** and Qwen3.5-2B in its best
measured mode (thinking on, 32k tokens) solves **21**. Both solve 11, only REI 20, only Qwen 10, neither 31. Two-sided sign test on
the 30 tasks where they differ: p = 0.099, so **this set alone does not establish the difference**.

This is a comparison put together afterwards from saved rows, not a pre-registered test. Nothing was rerun.

| Qwen3.5-2B mode | Qwen solves | REI solves | both | only REI | only Qwen | sign test p |
|---|---|---|---|---|---|---|
| thinking on, 32k tokens | 21 | 31 | 11 | 20 | 10 | 0.099 |
| thinking on, 16k tokens | 18 | 31 | 9 | 22 | 9 | 0.029 |
| thinking off, 8k tokens | 4 | 31 | 2 | 29 | 2 | < 0.001 |

The rows share REI's result and most tasks, so they are not independent tests. The first row is the fair one: Qwen's best mode.

**Wrong answers that fit the visible cases:** REI 11, Qwen 3 (32k). When REI finds a fitting program it is right 31 times of 42;
Qwen 21 of 24. REI answers more often and is less often right when she does.

**By source** (REI / Qwen 32k): list_functions 28 / 18 of 61; MBPP+ 3 / 3 of 10; HumanEval+ 0 / 0 of 1.

## Where the numbers come from
- REI: arm NEW+ALL+M2r+W2, the default arm of EFFORT-1's three wall runs (66fab36), 10 s of wall time a task, learning off, one core of an
  AMD EPYC 9655. All three runs give the same 31. One of them, list_functions/c179, depends on the arm's position in the run
  (`experiments/EFFORT-1/RESULT.md`), so 30 is as fair a figure as 31.
- Qwen: the v2 pilot of 2026-12-20, up to 3 attempts with visible-case feedback, one RTX 6000 Ada.
- The set is the "83-task set" of older records: 77 tasks, of which 72 have hidden cases (5 LCB tasks do not).
- Script `qwen_paired.py`; counts in `results/qwen_paired.json`.

## Limits
- **Development material that REI was developed on.** Mechanisms were kept or dropped partly by their effect on this set. That
  favors REI, by an unknown amount. Public tasks may also have been in Qwen's training data. Only fresh sealed tasks can
  settle who is better.
- **Compute is not matched:** 10 s on one CPU core against a mean of 110 s a task on a shared GPU (concurrent requests).
- Seventy-two tasks, mostly one source (list_functions), examples only, integer and list tasks that suit REI.

## Correction this makes
`docs/status/2026-12-20-day.md` (section 6) and HANDOFF.md said the denominators or the task sets differ. They do not: both systems ran the
same 77 tasks, and 72 are scored for both. Found by lang-str during the P0 recount, confirmed here by task id.

## Added after the audit (2026-12-22; `docs/audit/2026-12-22-full-audit.md`, D4 and D5)
- **Under the work budget, the accounting of record, REI solves 25, not 31**, against Qwen's 21 (32k): both 12, only REI 13, only Qwen 9,
  sign test p = 0.52. Wrong visible fits 6 against 3. No difference is shown. Same script, run `work_dev83` of EFFORT-1.
- The 31 comes from 10 s of wall time on a fast core, several times more search than the work budget (about 1.2 s of CPU time a task).
- The three wall runs are not replicates: their outcomes are identical on every task.
- "31 against 21" must not be quoted without this.
