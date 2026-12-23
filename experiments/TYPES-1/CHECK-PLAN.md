# TYPES-1 steps 1 and 2: plan for the one frozen check (not frozen: waits for the pinned material; 2026-12-23)

**Superseded the same day, never frozen or run:** the build phase (`docs/methodology.md`) judges TYPES-1 on the two scoreboards of the build branch.

**Question:** does `REI_TYPES=1` answer more tasks of the new kinds, without changing anything on integer tasks?
Decimals are not part of it: they have a second switch (`REI_TYPES_DECIMALS`), which stays off in both arms, and get their own check with file B.

**Arms:** today's default with the switch off (OFF) and on (ON). Same commit, machine type and work budget: 10 reference seconds per task, the budget of record, in both halves.

## Half 1: integer tasks, identical row for row

- **Material:** the 724 development tasks, single shot; and one lifelong stream of the development sets, `S0-S3:XYZW`
  (8 sessions), with today's default (ONE with memory). Proposed here, because LIB-RESTORE used it too; the main session may name another.
- **Compared per task:** solved or not, right or wrong on hidden cases, program, route, work units. Not compared: seconds and the memory
  reading (`rss_peak_mb`), which differ between identical runs.
- **Passes** only if no row differs. One differing row fails the check, whatever half 2 shows.
- The runner also counts tasks that entered the front door. If any of the 724 holds a new kind by itself, it is listed by number and compared
  apart, because there a difference is intended. That count is taken before the freeze.
- Rows that differ are run once more with OFF. If OFF disagrees with itself there, the verdict is "not decided", not "passed".

## Half 2: tasks of the new kinds, by another author

- **Material:** 100 tasks from `MATERIAL-REQUEST.md`, written blind, used once, single shot.
- **OFF gets a fair chance:** tuples are given to it as lists and compared as lists, so it does not lose for the container alone. A value it cannot
  read counts as not answered.
- **Right:** every hidden case is right. **Wrong:** a program was returned and at least one hidden case is not.
- **Passes** if extra right minus 2 x extra wrong is above 0 and the one-sided paired sign test over the changed tasks gives p < 0.05. With no
  losses that takes at least 5 changed tasks.
- **First line of the result:** the solved share per group with its denominator, three numbers: ON, OFF, and what a constant or identity program scores
  (the same answer for every input, the input itself, or one argument as it is; it counts if it fits every visible and every hidden case). Easy tasks
  are visible as such.
- **Reported, not decisive:** wrong answers in both arms, the gains without the tasks a constant or identity program solves, and the near-rule tasks,
  which the custodian counts because the runner does not see which ones they are.

**Adopted** (on by default, `REI_TYPES=0` to turn off) only if both halves pass.

**How to read a pass:** OFF cannot read some of these kinds at all. A gain therefore shows that REI can now take such tasks and solve some of
them, not that she reasons better. The solved share per group is the more useful number.

**Before the freeze, on Verda:** a smoke run of `verda_types1.sh` (`SMOKE=1`) on my made-up tasks. It includes the test for forked workers (Linux only) and
the count of development tasks that enter the front door.

**Run:** `verda_types1.sh` with `TASKS` and `TASKS_SHA`. It stops before any arm if the file is not the pinned one or a unit test fails. `run.py` runs half 2,
`verdict.py` decides; its rules are tested by `verdict.py selftest`.

**Size, at most** (many tasks end before their budget): half 2 is 100 tasks x 2 arms x 10 s, about 33 reference minutes. The 724 x 2 arms x 10 s are about
4 reference hours, shared among the workers. The lifelong stream is one worker per arm, both at the same time.
