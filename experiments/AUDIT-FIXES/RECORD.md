# How to record the outcome

`tests/test_records.py` fails when a folder has a `*RESULT*.md` without a row in `docs/results-ledger.md`. This folder therefore has
no such file yet. When the full run ends, commit these together:

1. `experiments/AUDIT-FIXES/RESULT.md`: the generated `verdict.md`, below the behavior change as stated here;
2. `experiments/AUDIT-FIXES/results/`: `verdict.md`, `changed_tasks.json`, `differ_*.json` if any, `env.txt`, `run.log`, the
   scoreboard rows and every `config.json`;
3. the ledger row below, under "Produced in this repository";
4. a failed gate is recorded the same way, with the defect instead of the score. It blocks the merge.

## Behavior change to state in RESULT.md

Under `rei.exam()` a task's result and allowance no longer depend on earlier tasks, their order or the worker count (audit D6):

- META1V2's work bank stays out of exam tasks: no benchmark task gets a bonus from earlier savings, and the BANKT arm is inert
  under exam. Learning and other non-exam solves keep the bank.
- The lazy memory load is done on entry to the exam and charged to no task.
- LIB-BOUND's use and miss counts are restored after an exam, so lifelong evaluation rows can change.

Single-shot scoreboards before this commit depend on `--workers` and on the task order. Compare a new score with an old one only
through the before / after table of this run.

## Ledger row (fill the braces from verdict.md)

```
| AUDIT-FIXES (D6 to D9, O9) | {date} | Do exam results depend on earlier tasks, their order or the worker count, and are both default profiles deterministic? dev592, dev83, SM55 and 8 lifelong streams, work 10 s, rule frozen before results ({commit}) | development | **{Gate PASSED / FAILED}**: {n} differing rows over 8 / 4 / 1 workers, reversed order, two hash seeds and a restart. Before the fix {m} of 724 rows differed between 8 workers and 1. Scoreboard of record: {valid} / {wrong} against {valid} / {wrong} before; adopted as a correctness fix whatever the score | [RESULT](../experiments/AUDIT-FIXES/RESULT.md) |
```
