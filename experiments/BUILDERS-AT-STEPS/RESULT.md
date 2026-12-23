# BUILDERS-AT-STEPS result: gate 1 failed, the idea is dead

Development evidence. Frozen runner `7d52253`, reviewed for custody and run once by the custodian (mbx) on 2026-12-22: one local
worker, native backend built from that commit, about 37 minutes. Totals only (`results/`). Measurement 2 was not run by the custodian.

## Verdict under the frozen rule

**Gate 1 FAILED: 20 of 406 failed dev592 tasks are covered at 0.3 s; 40 were needed.** All 406 were measured and none was lost to an
error. Both gates had to pass, so measurement 2 cannot change the outcome.

## Descriptive readings

| covered, of 406 | |
|---|---|
| at 0.1 / **0.3** / 1 reference second per builder | 18 / **20** / 22 |
| at 0.3 s, starting from every program of level 2 or less | 20 |
| only by a path today's stages already allow, at 0.3 s | 5 |

- **More builder time or more starting values does not reach 40:** neither row above does.
- **Goals of the 20:** the answer itself (or its reverse) 9, the rest of a split 7, an inverse 4. **Builders:** const 11, induction 4,
  compose 3, decompose 2. These name the first path found, not every path.
- **Where it stops.** In 224 of the 406 the author computes a list that REI also has, beyond the input. In 150 the author computes a
  new goal. A builder joins the two in 20.

## The 17 extra misses (reported apart, decide nothing)

| | covered at 0.3 s | at 1 s | by a path allowed today |
|---|---|---|---|
| 9 short F misses | 4 (all the rest of a split) | 4 | 1 |
| 8 pre-test misses | 0 | 0 | 0 |

They were fed to the unchanged frozen code in memory by `extra_misses.py` (`add2686`, committed before it read anything), not through
the plan's EXTRA.jsonl, so that no new copy of protected code was written.

## Limits

- This is the ceiling for the author's own path. Paths the author did not take are not counted.
- The tasks, concepts and references were written by same-vendor model sessions.

## Correction (2026-12-22, after lang-str's check; verdict and all numbers unchanged)

1. **"Where it stops" is misleading.** The counts 224, 150 and 20 are not steps of one funnel, and the 20 are not a subset of the
   other two: a covered path may start at the input, and may end at the answer itself. Of the 20, 9 are credited to the answer and
   11 to a new goal (4 inverse, 7 rest). Only the first path found is credited, so some of the 9 may also have a path through a new
   goal. Read the 150 only against those 11.
2. **The level 2 row** counts tasks covered from today's values **or** from every program of level 2 or less: level 2 is tried only
   for tasks not already covered. It added none.
