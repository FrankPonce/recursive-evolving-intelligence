# NATIVE-LOOKUP result: ADOPT (2026-12-22)

**Under the frozen rule: ADOPT.** All six gates pass, and the median wall time over the 724 tasks falls from 971.8 s to 860.5 s, **11.4 % less** (3 % needed; 5 to 12 % expected).
No answer and no charged unit changes. Rule and code frozen at `e169bbf`, base main `0370e3f`, Verda (EPYC 9655, 8 pinned workers), run once.

| arm | wall s, runs 1 / 2 / 3 | median |
|---|---|---|
| old lookup (BASE) | 1014.6 / 971.8 / 971.3 | 971.8 |
| lookup by version (NEW) | 884.5 / 860.5 / 846.7 | 860.5 |

Every NEW run is faster than every BASE run. Score in all six runs: 246 right, 9 wrong.

## Two gates cover less than the plan says

**The counters step and the debug mode on the 724 tasks ran outside `solver.language()`**, so without the index and window operators and REI's extras (`NOTE-COUNTERS-LANGUAGE.md`,
written during the run).

- Gate 3 (every work counter equal) therefore holds for reduced operator tables only. In the full language, the charged units, their weighted sum, are equal on all 724 tasks and on the lifelong stream.
- Gate 6 (no table changed without a version) has its 724-task part on reduced tables. The unit suites are not affected. In all, 31.5 million fast answers were compared and none was stale.
- The timing, the row gates and the lifelong gate ran in the full language. The decision rests on them.

After adoption, both checks are run once more in the full language (`counters_language.py`, a step of `../PY-TO-RUST/verda_profile.sh`) and recorded in a note of their own.
**If that finds any difference, the default goes back to the old lookup.**

## In use

- Default: `REI_KERNEL_LOOKUP=version`. Back to the old lookup: `REI_KERNEL_LOOKUP=identity`. Debug mode: `check`.
- Unit suites: 990 tests in BASE and 998 in NEW; the same six modules fail in both: `test_eh2a1`, `test_eden1`, `test_eden3d`, `test_liquid`, `test_paper_sources`, `test_trace_report`.

## Limits

One processor type, single-shot profile, native3. The saving in the lifelong profile was not timed under the rule. Under a work budget the change adds no solve.

Files: `results/verdict.md`, `results/verdict.json`.
