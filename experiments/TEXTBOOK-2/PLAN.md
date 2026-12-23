# TEXTBOOK-2: does the same PICK6 also gain on families it was not tested on?

**Label: taught knowledge, development evidence.** **Frozen 2026-12-23, before any run on F0-F7;** the commit that adds this
file is the freeze.

TEXTBOOK-1 (`7f348be`): PICK6 scored +37 on the 724 development tasks. All of it came from dev592 (+37); dev83 gave +1 and
sm55 -1. This run repeats PICK6 on other families with nothing changed: textbook, picker, charge and solver must have
TEXTBOOK-1's hashes, or the runner stops.

## Material

CTX-1b's F0-F7: 8 families, 16 sessions, 1,184 tasks, **spent** since 2026-12-19 (docs/DATA.md). So this is development
evidence, not a sealed test. The builder has not opened a task, concept or result row of F. The runner
checks the 16 session files against the hashes in CTX-1b's plan and returns ids, flags and counts only.

- The textbook's author wrote it blind, without any task material.
- F's concepts played no part in TEXTBOOK-COUNT's decision to build this, nor in the picker.
- **Same vendor:** the authors of F, of dev592 and of the textbook are models of one vendor. A gain here says less about
  tasks from elsewhere.
- F and dev592 come from the same brief (v3), and 3 % of F's concept tasks behave like a dev592 task. F is new families of the same
  kind, not a new kind of task.

## Arms

Single shot, today's default, 10 reference seconds, native backend. BASE (nothing offered), PICK6, PLACEBO (the same picker over the
second 50). PICK6 is repeated on a quarter of the tasks in reverse order with another hash seed.

## Rule, fixed before the run

Score = extra right - 2 x extra wrong, paired per task against BASE. p = one-sided paired sign test over the tasks that change
between right and not right. PICK6 is the only candidate, so one look: p < 0.05.

| score | p < 0.05 | above PLACEBO's score | verdict |
|---|---|---|---|
| above 0 | yes | yes | **CONFIRMED** |
| above 0 | no | either | **PROMISING** |
| above 0 | yes | no | **NOT ABOVE PLACEBO** |
| 0 or below | | | **NO GAIN** |

No verdict if a check fails: a row for every task without an error, the repeated rows equal, BASE offered nothing.

Reported without a threshold: the score of each family, how many of the 8 are above 0, F0-F3 against F4-F7, and an exact
sign-flip test with families as units. That last one matters: tasks of one family share concepts, so the task-level p
is too optimistic. Four authors wrote two families each, but the record does not say which two, so there is no split by
author.

## If CONFIRMED: what a default needs

PICK6 becomes a **candidate for the default**. Nothing is switched by this run. A default needs, in its own frozen gate:

1. **Wall time.** PICK6 against BASE at real seconds, median of three runs per arm. The operators run in Python, and TEXTBOOK-1's
   runs with a picker took over twice as long as BASE for the same work budget. If it loses at real seconds, it first
   needs faster operators. This run's times are descriptive: two runs share the machine.
2. **The old configuration.** `REI_LEGACY_DEFAULTS=1` reproduces it, row for row, and one switch turns the textbook off.
3. **Gate 0.** Same rows across worker counts, hash seeds, task order and resumed runs; lifelong mode decided separately,
   because this evidence is single shot only.
4. **The textbook moves** from the experiment's folder into REI, unchanged and labeled as taught.

**The sm55 note.** TEXTBOOK-1's record stays as it is: sm55 -1 (0 newly right, 1 lost, of 55 tasks) blocks a default. This rule
for lifting it was written after seeing that number and before this run. The block is lifted only if

- PICK6 is CONFIRMED here,
- dev83, sm55 and F0-F7 together, so everything outside dev592, score above 0, and
- none of the three, nor all together, shows harm at p < 0.05 (the same sign test, the other way).

The third condition is weak for sm55: with one changed task it cannot fail. The first two carry the decision, and F0-F7 outweighs
the others by size. Lifting the block means "no sign of harm", not "it helps on text and mixed tasks".

## Run

[verda_textbook2.sh](verda_textbook2.sh), 8 to 32 vCPU. From TEXTBOOK-1's times: about 25 minutes on 8 vCPU of an EPYC 9655, about 15 on
16, about 10 on 32; smoke about 4. Raw rows, which hold programs, stay in a private folder that the script deletes.
