# CURIOSITY first check: result (PLAN.md section 2, frozen in a5c16ab)

**Verdict under the frozen stop rule: GO.**
- 19 of 21 practiced topics moved, and 19 of 21 moved in the graded part. The thresholds were 25 % and 10 %.
- The signal cost 0.18 % of solve work.

**But the limits below mean the GO says much less than its numbers suggest.** The four-arm runner is not built: it
waits for the full curriculum result, and ONE REI failed its own rule (RESULT on `claude/one-rei`).

**Run:**
- commit a5c16ab (archive: claude/curiosity, on ONE REI's freeze 0645233);
- launched once by the main session on Verda, AMD EPYC 7B12, 25 minutes, after a smoke run;
- two shards, TEACH generator seeds 2 and 3, 3 tasks per family. 39 and 43 generated tasks were excluded as
  dev-visible matches, leaving 120 and 115 tasks in 13 and 11 topics;
- 4 rounds, work 10 s per solve, ONE REI's learner;
- 940 tries: 386 visible fits, 297 hidden-valid (descriptive).

Aggregates are in `results/curiosity-check/`: the summary, environment, check log and configuration. No rows, no task
inputs. Development material only.

| group | topics | moving (\|ΔG\| ≥ 0.05 once) | graded part moving |
|---|---|---|---|
| practiced | 21 | 19 (90.5 %) | 19 (90.5 %) |
| rested | 3 | 0 | 0 |

## Limits, stated plainly

1. **The movement is almost all one mechanical step.** In round 1 REI has no learned entries yet, so the partial
   signal of every unsolved task is 0 by construction: all 141 unsolved round-1 tries scored 0.
   - After the first consolidation, any stored entry scores above 0 on most list tasks, so almost every topic with
     unsolved tasks "moves" between rounds 1 and 2, whether or not it became more solvable.
   - **Leaving out that step**, only **3 of 21** practiced topics move by ≥ 0.05 between rounds 2 and 3 or 3 and 4
     (14 %, below the 25 % line): shard 2 list|list|<|sub|srt, and shard 3 list|list|mixed|new and its sorted
     variant.
   - The check's design should have started from a non-empty library, or measured only later rounds. That is a flaw
     in my check, recorded here, not corrected after the fact.
2. **The rested control is weak.** Both list → int topics sit at grade 0.0 in every round: 0 of 6 solved in each
   shard, and list → list entries can never be "similar" to an integer output. The third rested topic is already at
   1.0. None of the three could have moved, so "0 of 3" is no evidence that practice, rather than library growth,
   caused the rise.
3. **Solved counts hardly change.** Only 4 of the 21 practiced topics change their solved count at all:

   | shard | topic | solved per round |
   |---|---|---|
   | 2 | list\|list\|<\|new | 3, 4, 4, 4 |
   | 2 | list\|list\|=\|perm | 10, 9, 10, 10 |
   | 2 | list\|list\|mixed\|new | 7, 7, 8, 8 |
   | 3 | list\|list\|mixed\|new | 7, 9, 9, 9 |

   The grade rises largely without new solves. The partial signal, the best similarity of any stored entry, tracks how
   much the library has grown at least as much as how close REI is to solving the topic.

Consolidations added 30, 24, 13 and 12 entries in shard 2 (79 in all) and 24, 21, 13 and 12 in shard 3 (70 in all).

## What it means

- The frozen rule's GO is recorded as it stands.
- The check shows that a graded signal moves when REI's library grows. It does not show that the signal tracks
  progress toward solving a topic.
- A selector ranking topics by this signal would mostly rank them by how much the latest consolidation happened to
  add.
- Before any four-arm run, the signal needs to change, with its own written check. The proposal is in the main
  session's design note: progress measured on held-out tasks of each topic, rested topics that start mid-range, and
  topics stuck at 0 treated as candidates for a lesson.
