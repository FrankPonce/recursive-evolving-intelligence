# AUDIT-FIXES: result of run 2 (2026-12-22)

**Gate 0: PASSED** under the frozen rule (`RULE.md`), commit `6a1a258`, Verda, one run, 59 minutes. The candidate may merge.
Run 1 (`a1f43ba`) failed on one recorded counter and stays on record in [RESULT-1.md](RESULT-1.md). Between the runs only
that counter's bookkeeping changed (`rei/neuro_c2.py`); the gate and its rule did not.

- **Single-shot default:** 0 differing rows of 724 in each of seven comparisons (4 workers and 1 worker, reversed order,
  second hash seed at 8 workers and at 1, a restart in the middle, the scoreboard run).
- **Lifelong default:** 0 differing rows of 640 in each of four comparisons.
- **Control, before the fixes (`af68c25`):** 717 of 724 rows differed between 8 workers and 1, 693 of them in work units
  or outcome.

## Behavior change

Under `rei.exam()` a task's result and allowance no longer depend on earlier tasks, their order or the worker count (audit
D6):

- META1V2's work bank stays out of exam tasks: no benchmark task gets a bonus from earlier savings, and the BANKT arm is
  inert under exam. Learning and other non-exam solves keep the bank.
- The lazy memory load is done on entry to the exam and charged to no task.
- LIB-BOUND's use and miss counts are restored after an exam, so lifelong evaluation rows can change.

Single-shot scoreboards from before this commit depend on `--workers` and on the task order.

## Scoreboard of record, work 10 s (information, not part of the gate)

| set | tasks | before, valid / wrong | after, valid / wrong |
|---|---|---|---|
| dev592 | 592 | 183 / 2 | 182 / 2 |
| dev83 | 77 | 25 / 6 | 25 / 6 |
| SM55 | 55 | 36 / 1 | 36 / 1 |
| all | 724 | 244 / 9 | **243 / 9** |

The lost task, S1A:S1-A-L1-12, had been solved with 0.133 reference s of bonus saved on earlier tasks.

Generated tables: `results/run2-6a1a258/verdict.md`. Development material only.
