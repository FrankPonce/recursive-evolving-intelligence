# Note on the wall-clock condition of META1V2's default confirmation (added 2026-12-22)

Concerns `PREREG3.md` and `RESULT-DEFAULT.md`; both stay as written. Source: `docs/audit/2026-12-22-full-audit.md`, D4 and D5.

- **The three wall runs repeat one arm order.** `--arm-order rotate` rotates by task index, so every run gives each task
  the same order. Consecutive runs on one machine then nearly reproduce each other: 30, 30, 30 against 31, 31, 31
  hidden-valid, and total times within about 1 s per arm.
- **So the median of three measured no noise.** It is one comparison repeated, not three independent ones.
- **The "+1" on wall time is one task,** `list_functions/c179`, which is known to change with the arm's position
  (`experiments/NEURO-C2/RESULT4.md`). It is not evidence for META1V2.
- **What stands:** the conditions were met as frozen, and the work-budget result (244/9 against 243/9, −0.9 % work) does
  not depend on this. Whether META1V2 costs or gains wall time is not established beyond this one arm order.

For future runs, `bench_mode.py --arm-offset` (a41c6f8) shifts the order between replicates; replicates should also be
separate jobs.
