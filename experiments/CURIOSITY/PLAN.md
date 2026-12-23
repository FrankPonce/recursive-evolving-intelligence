# CURIOSITY: does choosing what to study by learning progress beat random or fixed order?

Owner approved trying it, 2026-12-22. Brief: `rei-build/briefs/curiosity.md`.

Branch `claude/curiosity` is built on ONE REI's freeze 0645233 (main ee8d0e9 plus `rei/onerei.py` and its experiment).
CURIOSITY practices through ONE REI's learner, which is not on main yet.

**Status:**
- **Section 2 (the first check)** is frozen with its runner, summary, tests and Verda script in the commit that adds
  this line.
- **Section 1 (the full design)** is a proposal. It is not built and not frozen until ONE REI's verdict and the check
  are in.

**Order (brief):**
- If ONE REI's learning ON does not beat OFF, choosing what to study cannot matter yet, and only the check runs.
- If the check stops, the selector is not built.

## 1. The full design (proposal)

**Question.** With the same total study work, does REI solve more unfamiliar exam tasks when she picks what to study
by learning progress?

- **Topics** are REI's own groups, from visible cases only (`rei/curiosity.topic`): input kind, output kind, length
  relation (and whether the length difference is constant), element relation (permutation, subset, new elements), and
  sorted outputs. No concept label, family id, task id or hidden case reaches the selector.
- **Graded signal per try** (`rei/curiosity.grade`): 1 for a visible fit; otherwise the best mean similarity any of
  her learned entries reaches on the visible cases (`partial`: share of aligned positions that agree). Both are
  recorded per try and charged (the entry executions run under the work meter).
  - Work spent on solved tries is recorded beside it: does a solved topic get cheaper?
- **Score per topic = progress × usefulness:**
  - progress = |mean grade of the topic's last 3 tries − of its previous 3|;
  - usefulness = share of her currently unsolved practice tasks whose topic key equals the topic's, or differs in one
    field;
  - 20 % seeded random picks;
  - a topic with no progress after 6 tries rests, and may return after 2 consolidations that added entries.
- **Loop:** pick a topic; try its next task (work 10 s); learn from visible fits; consolidate with ONE REI's rule after
  every 8 tries; retry resting failures when the library changed.
- **Arms, at equal study work with the selector's own work charged:**
  - CURIOUS (the score);
  - RANDOM (the same topics, uniform);
  - FIXED (generator order);
  - NOVELTY (least-tried topic).
- **Material:**
  - practice from the TEACH generator at seeds not used before, excluding anything that reproduces a dev task's visible
    outputs (TEACH's filter);
  - an exam from the same generator at a separate seed, with no shared program with practice (the overlap check from
    SMALL-GUIDE's replay). The exam needs a program-level filter: two tasks from the same family can still share a
    program.
- **How the exam is sealed from the selector:** the selector reads only practice rows. The exam runs after study, with
  learning off, in a separate step, and its rows are never read by the selector code.
- **Primary measure:** exam hidden-valid, CURIOUS − RANDOM, summed over seeds. Wrong fits capped. The number of seeds
  and the effect size are fixed after the check, from the variance between seeds measured there.
- **Descriptive:** work per newly acquired entry over time (does each concept get cheaper?), what she chose, and
  per-topic curves.

**Known evidence weighing against it** (development-track proposal section 3; lit review section 4):
- adaptive selection has shown little headroom in REI: a per-task oracle schedule (119) did not beat the best fixed
  one (134); arm C4 was never run;
- self-chosen study did not help (M4A, DREAM-2, STUDY-1's arm B −5);
- failure fragments were not reused (FAIL-0);
- no visible signal predicted which failures a lesson fixes (when-to-ask);
- a growing library hurt without relevance and forgetting (LIFE-1 −21, LIFE-2 −8).

This is why the check comes first.

## 2. The first check (frozen): does the graded signal move at all?

**Run (`check.py`, `verda_curiosity_check.sh`):**
- **Shards:** two independent shards, TEACH generator seeds 2 and 3, 3 tasks per family. Dev-visible matches are
  excluded. Only topics with at least 3 tasks are kept (about 13–14 topics and about 160 tasks per shard).
- **Practiced or rested:** each topic is one or the other by a fixed sha256 rule on its key (about half each).
- **Rounds:** in each shard one REI with ONE REI's learner (learning on, bounded offer, whole solutions plus
  consolidation) tries every task of every topic once per round, 4 rounds, work 10 s per solve, every solve in its own
  exam.
- **Learning:** she learns only from practiced topics (their visible fits) and consolidates after each round. Rested
  topics are tried and measured, never learned from. They are the control for movement caused by library growth
  rather than practice.

**Signal:**
- per try, grade = 1 for a visible fit, else min(partial, 0.99);
- per topic and round, G_r = the mean grade over its tasks;
- **a topic moves** if |G_r − G_(r−1)| ≥ 0.05 for some r ≥ 2;
- **its graded part moves** if, over its tasks unsolved in both rounds, the mean |partial_r − partial_(r−1)| ≥ 0.05:
  movement that new solves do not explain.

**Frozen stop rule** (`check_summary.py`), pooled over both shards:
- **GO** (the selector may be built) only if at least **25 %** of practiced topics move **and** at least **10 %** of
  practiced topics move in the graded part.
- Otherwise **STOP CURIOSITY at the check** and report that the signal does not move.
- **Why 25 %:** a selector ranks topics by progress. If three quarters of them never move, progress is a tie for most
  topics, and the selector is effectively random.
- **Why 0.05:** one task's grade changing by about 0.15–0.2 in a topic of 3 or 4.
- **Why 10 % on the graded part:** the brief asks for a graded signal, not only solved / unsolved. If only solve flips
  move it, a binary signal would do, and the partial component adds nothing.

**Reported regardless:**
- rested topics' movement, with a warning if they move as much as practiced ones (then the signal tracks library
  growth, not practice);
- solves and grades per topic per round;
- entries added per consolidation;
- the signal's cost as partial units over solve units;
- hidden-valid (descriptive, never used).

**Expected in advance:** the graded part will move where learned entries are related to a topic's tasks, but partial
similarity also rises as the library grows (a maximum over more entries), so rested topics may move too. I expect GO
on the 25 % line, with a warning likely. If it stops, the full design is not built.

**Cost:** about 640 solves per shard over two parallel processes; under 30 minutes on Turin 16V; about 0.5
machine-hours with the smoke run.
