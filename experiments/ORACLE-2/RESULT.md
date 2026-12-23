# ORACLE-2 result: BUILD (frozen rule)

**Verdict: BUILD.** On today's default REI, the task's own concepts alone turn 300 of the 409 dev592 tasks she fails
(73.3 %) into hidden-valid solves. A placebo with the same number of other families' concepts turns 1.

**D is an upper bound on perfect teaching.** It gives REI the exact reference concepts as opaque operators. It is **not**
evidence that REI can name what she lacks, nor that she can learn these concepts from lessons.

**Material:** development only (the dev592 families S0–S3, written by same-vendor model subagents).

**Run:** frozen commit ced97ab (`claude/oracle2`, main ddfa933 + ORACLE-2), launched once on Verda by the main session.
- Machine: AMD EPYC 7B12, 8 workers pinned one per physical core.
- Budget: work 10 reference s, native3, today's default single-shot profile (arm NEW+ALL+M2r+W2: COVER-4, MH2V, TEACH).
- Integrity: 0 errors; unit gate passed; synthetic controls passed under python and native3 and agree across backends.

**Records:** `results/` holds the verdict, the hashes of the staged files, the environment, the unit log, both
backends' control results, each arm's summary and config, and `split_counts.json`. Per-task rows, logs and the staged
family and io files are not in git.

**Not staged:** ORACLE-1's ten families were not staged, so this run covers dev592 only.

## Verdict under the frozen rule (`PLAN.md`)

U = the tasks A leaves hidden-unsolved.

| arm | hidden-valid of 592 | wrong fits | on U (409) | losses vs A |
|---|---|---|---|---|
| A current | 183 | 2 | – | – |
| **D** own concepts | **483** | **11** | **300 (73.3 %)** | **0** |
| B family concepts | 455 | 12 | 273 (66.7 %) | 1 |
| P placebo (D's count, other families) | 182 | 2 | 1 | 2 |

| rule line | value | outcome |
|---|---|---|
| D solves ≥ 30 % of U | 300 / 409 = 73.3 % | PASS |
| (D − P) on U ≥ 20 % of U | 299 = 73.1 % | PASS |
| D's wrong fits − A's ≤ 2 % of tasks (11.84) | 11 − 2 = 9 | PASS |
| unit gate and controls | passed, backends agree | PASS |

**Not DROP** (D is far above 15 % of U). **BUILD.**

## Readings

- **The gain is the concepts, not extra operators.** P (as many concepts as D, from other families, each behaviourally
  distinct from the task's own) solves 182 against A's 183 and recovers 1 of U.
- **Wrong fits rise 2 → 11** in D, and to 12 in B. With the right pieces, REI fits more tasks on their visible cases,
  and a few of those fits do not generalize. This is within the frozen allowance (9 of a permitted 11.84), but a
  lesson-based mechanism should expect it.
- **B is below D** (273 against 300 on U). The family's other concepts dilute search, as with every bigger vocabulary
  in this line (LIB-1, P6).
- **D loses no task A solves.** B loses 1 and P loses 2.
- **How D solves** (D's summary): compose1 309, bidir 97, const1 43, deduce 17, the rest a handful. The injected
  concepts are mostly composed by COMPOSE, REI's composition stage.
- **The A arm reproduces today's scoreboard** (dev592 183 / 2 at work 10 s), a sanity check.
- **Today's REI against ORACLE-1** (2026-12-18, different families): ORACLE-1's D solved 72 % of its 198 L3 tasks
  (from A's 20 %). Here D solves 73 % of all failures across all levels.

## What a lesson could teach from

All counts come from the existing rows, custodian-side. No concept, task or program content was printed.
- **The 24 concepts of the U tasks** (4 families × 6):
  - all 24 have a task in their family that uses that concept alone;
  - **A solves the alone task for 12** of them and fails it for the other 12.
- **The 300 U tasks D solves** (`split_counts.json`), by the kind of concepts they use:

  | split | tasks |
  |---|---|
  | only concepts whose alone task A already solves ("keep what REI can already learn") | 43 |
  | only concepts whose alone task A fails ("needs easier lessons or more search") | 83 |
  | mixed | 174 |

- **The same split by number of concepts per task:**

  | concepts per task | only A-learnable | only A-unsolved | mixed |
  |---|---|---|---|
  | 1 | 11 | 47 | – |
  | 2 | 24 | 30 | 78 |
  | 3 | 8 | 6 | 89 |
  | 4 | – | – | 7 |

- **The 109 U tasks D does not solve:**
  - 37 have **no resolvable concepts** (their family record lists none and their code calls none), so D injects
    nothing for them;
  - 9 are only A-learnable, 7 only A-unsolved and 56 mixed;
  - most of the unsolved mixed ones use 4 concepts (38).

**Reading for "REI asks for a lesson":**
- At most 43 of the 300 recoverable tasks need only concepts REI already solves on their own. Keeping what she can
  already learn is the smaller part of the headroom.
- 257 of the 300 need at least one concept whose alone task she fails today: 83 entirely, 174 partly. For those, a
  lesson has to supply easier examples, more search, or both.
- All of this is under the upper-bound caveat above.

## Limits

- Development material only, one run, one budget (work 10 s), one machine type.
- dev592 only; ORACLE-1's families were not staged.
- The concepts are exact and opaque. REI's own reconstruction of a concept from lessons could be larger, slower or
  wrong.
- "Alone task solved by A" is measured on the same dev592 run, not after any teaching.
