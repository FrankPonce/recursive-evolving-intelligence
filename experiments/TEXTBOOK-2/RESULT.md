# TEXTBOOK-2: result

**Verdict under the frozen rule (PLAN.md, `fede920`): PICK6 CONFIRMED.** Every check passed. It is now a candidate for the default;
nothing is switched on.
**Taught knowledge, development evidence:** REI was given these functions, and F0-F7 were spent before.

Run once on 2026-12-23, after a smoke run: Verda, AMD EPYC Turin, 8 vCPU, 19 minutes. 1,184 tasks of CTX-1b's F0-F7, single shot,
10 reference seconds. Score = extra right - 2 x extra wrong against BASE.

| arm | right / wrong | score | newly right | lost | p | families above 0 |
|---|---|---|---|---|---|---|
| BASE | 312 / 16 | | | | | |
| **PICK6** | **355 / 29** | **+17** | 51 | 8 | < 0.0001 | 6 of 8 |
| PLACEBO | 317 / 26 | -15 | 19 | 14 | 0.24 | 2 of 8 |

p is the one-sided paired sign test over tasks. PICK6 by family, F0 to F7: +5, +1, +1, -1, +1, +10, +2, -2.

## What speaks against it

- **Wrong answers rose from 16 to 29.** Without the 13 extra, the score would have been +43.
- **With families as units the gain is not significant:** p = 0.098, exact sign-flip test. Tasks of a family share concepts, so
  the task-level p overstates the certainty. F5 alone brings 10 of the 17 points.
- **Same brief and same vendor as dev592.** This shows new families of the same kind, not another kind of task.
- **It is slower:** median 2.99 s of wall time per task against 1.13 s, 3,338 s against 1,315 s in all. Two runs shared the machine,
  so this is descriptive.
- **The gain is less than half of dev592's** (+17 on 1,184 tasks, +37 on 592).

## Where the wrong answers are (from the flags, after the verdict)

| BASE's answer | PICK6's answer | tasks |
|---|---|---|
| none | right | 51 |
| none | wrong | **11** |
| right | wrong | **3** |
| right | none | 5 |
| wrong | none | 1 |

- Where BASE has no answer, 62 programs of PICK6 fit the examples, and 82 % of them are right. All use a textbook function.
- PLACEBO turns 7 unanswered tasks and 4 right ones into wrong answers. Its 26 wrong answers show that more operators bring chance fits by
  themselves.
- If BASE's answer had always won, PICK6 would have 363 right / 27 wrong, score +29. This ignores the time BASE's answer costs.

## The sm55 note

TEXTBOOK-1's -1 on sm55 no longer blocks a default, by the rule written before this run: PICK6 is confirmed, dev83, sm55 and F
together score +17, and none shows harm at p < 0.05. This means "no sign of harm", not "it helps on text and mixed tasks".

## Next

The plan for fewer wrong answers, speed and the default gate: [TEXTBOOK-3](../TEXTBOOK-3/PLAN-DRAFT.md). Aggregates: [results/](results/). The
stripped rows (ids and flags) stay outside the repository.
