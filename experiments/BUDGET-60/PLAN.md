# BUDGET-60: what today's REI scores with six times the work

**Status:** frozen by the commit that adds this file (2026-12-22). Descriptive: it decides no mechanism and changes no default.

**Question.** The scoreboard gives each task 10 reference seconds of work, which is about 1 to 3 real seconds on one core. The owner's
efficiency target is about 10 real seconds. What does the same REI score on the 724 development tasks at 60 reference seconds?

**Known beforehand.** ASK-RETRY: 60 reference seconds opened 15 of 410 failed dev592 tasks with 2 new wrong fits, on an older default.

**Arms.** Today's single-shot default (`NEW+ALL+M2r+W2`, native3) on dev592, dev83 and SM55, at `work:10` and `work:60`, same machine, every task.

**Reported.** Right, wrong and right minus 2 x wrong per set and in total; tasks opened and lost from 10 to 60; wall time per task (mean, median,
90th percentile). Expectation, not a rule: +8 to +20 right.

**How it is used.** As a second figure beside the scoreboard ("with 60 reference seconds"), never mixed with it. The scoreboard of record stays at
10. All comparisons of mechanisms stay at equal work. A change of the standard budget is the owner's decision.

**Limits.** Development tasks, same-vendor authors; wall time depends on the machine.
