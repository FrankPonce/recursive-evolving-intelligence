# TEXTBOOK-1: does REI solve more when offered ordinary list functions?

**Label: taught knowledge, development evidence.** Whatever this shows was given to REI, not discovered by it, on tasks
REI's builders have worked with for weeks. **Frozen before any run.** First freeze `847a010`; frozen again the same
day, 2026-12-23, still before any run, with the owner's new rule (net gain against the baseline instead of fixed cutoffs) and
the CEILING file pinned. Operators, picker and charge did not change.

ORACLE-2 gave REI the exact concepts of dev592's tasks: 183 -> 483 right. Here it gets functions written by someone who
never saw the tasks.

## What is offered

[textbook.py](textbook.py), copied unchanged (SHA-256 `d3d19578...92dbf3ee`; [offer.py](offer.py) refuses any other): 100
plain Python functions on lists of integers, written from general knowledge without task material. A custodian counted
that the first 50 cover 11 of dev592's 24 concepts, equal or one step away, 7 of them new to REI; the second 50 cover
nothing new. Which functions match was not told to the builder, and the verdict script prints counts only.

**Same vendor.** The authors of dev592 and the author of the textbook are models of the same vendor. They may share
habits about which functions are "standard". A gain here can overstate what the same book does for tasks from elsewhere.

Each function is an opaque operator, plus a library entry that calls it, installed as ORACLE-2's concepts were, for one
task and its hidden check, then removed. Functions with k are (list, number) operators. REI's library holds list -> list
entries only, so the functions that return a number are operators without a library entry.

**Charge.** On top of what every operator costs (one visit + elements / 64): one visit per 8 steps, rounded up. Steps are
the values read plus the values returned, or the function's own loop count where that is larger (18 double-loop
functions, `window_sums`, `repeat_each`, `extend_by_last_two`, and the two that try divisors). Fails as an operator error,
charged: anything but a flat list of integers, more than 100,000 steps, a result beyond 10^12, any exception.

## Arms

The 724 development tasks (dev592, dev83, sm55), single shot, today's default, work 10 s, native backend with these
operators run in Python.

| arm | offered |
|---|---|
| BASE | nothing; must equal main b768838 row for row |
| ALL50 | the first 50, no picker, so no k is chosen: functions with k are (list, number) operators only |
| PICK6 | at most 6 of the first 50, chosen per task |
| PLACEBO | the same picker over the second 50 |
| CEILING | dev592 only: the functions the custodian's file lists for the task, at most 15; the picker only chooses a k where there is one. The builder never opened the file (the runner checks its SHA-256, `5f9e47aa...1c07f49`). Rows carry no program and no name |

**The picker** (no training) reads the visible cases only, up to 8. It runs every function, k = 0..9, on the inputs as
they are and after reverse, sort, drop first or drop last. Score: the measure REI uses for its own library entries
(output similarity, transformation features, `one_step`), 2.5 in place of `one_step` when the target is exactly one of ten
cheap steps after the output, minus 0.25 when a step came first. A function that changes nothing, ignores its input, or
behaves like a better placed one is skipped. Ties go to the earlier function. The chosen k is built into one extra operator. The
work, about 0.8 s of the 10 s on made-up tasks, is charged to the solve.

**What it cannot see**
- a function in the middle of a longer program, or with more than one step on a side;
- a function applied inside a map, a filter or a condition, or to anything but the whole input;
- a k above 9, or one computed from the input;
- a function that returns a number when the target is a list (a count used as a length, a position used to cut);
- a target that a function reaches but does not resemble. For lists of equal length `one_step` is weak: any
  consistent value -> value map scores 1, and with few repeated values almost everything is consistent;
- whether REI already has the function: a place can go to something it does not need.

## Rule, fixed before the run

Score = extra right - 2 x extra wrong, paired per task against BASE on the 724. p = one-sided paired sign test over the tasks
that change between right and not right. PICK6 and ALL50 are two candidates, so two looks: each needs **p < 0.025**.

| score | p < 0.025 | above PLACEBO's score | verdict |
|---|---|---|---|
| above 0 | yes | yes | **GOES FORWARD** to a next check |
| above 0 | no | either | **PROMISING**: next a better picker or more tasks, not a stop |
| above 0 | yes | no | **NOT ABOVE PLACEBO**: does not go forward |
| 0 or below | | | **NO GAIN** |

- A score below 0 on dev83 or sm55 is stated next to the verdict. It blocks a default, not further work.
- CEILING is guidance, without a threshold: on dev592, how much a better picker could still add to PICK6.
- No verdict if a check fails: a row for every task without an error, BASE equal to main, PICK6 repeated in reverse task order
  with another hash seed equal in every row.

Limits stated now. The sign test counts right answers only; new wrong answers count in the score. p < 0.025 needs at least 6
newly right tasks with none lost. PLACEBO matches PICK6 (6 functions, same picker), not ALL50, so for ALL50 it does
not control for the cost of offering 50. ALL50 gets no chosen k, so a low ALL50 is not evidence against the functions with k.

Going forward means a next check on tasks REI's builders have not used, not a new default.

## Run

[verda_textbook.sh](verda_textbook.sh), one machine with 16 vCPU: build, unit tests under both backends, seven runs of 724 two at a
time, verdict. Estimate **30 to 45 minutes** (ORACLE-2: 4 minutes per arm of 592 on 8 cores; ALL50 is the uncertain one),
smoke about 5. Off by default: nothing is imported unless `REI_TEXTBOOK` is set.
