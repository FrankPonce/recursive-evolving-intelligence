# FAILURE-PROFILER: result (2026-12-22)

**Run:** Verda, AMD EPYC 9655, freeze `2a61703` (based on audit-candidate `a1f43ba`), exit 0, 6.7 minutes. Launched by
the main session; balance 407.92 -> 407.77 USD. Development material (dev592, written by same-vendor model subagents);
diagnostic, no default changes. Aggregates in `results/run1/` (`profile.json`, `labels.jsonl` with task ids and labels
only, `planted.json`, `identity.json`, `agreement.json`, `clusters_by_oracle.json`, `env.txt`, `data_sha256.txt`,
`unit.log`, `run.log`, `profile.log`). Traces and rows (they contain task cases) are not committed.

## Verdict under the frozen reading (PLAN.md, "Outside check")

**Stop reasons do not tell REI that she lacks a concept.** The visible-only C6 label was the same on every failed task
("search ran out"; "space ended" on none of 410), so as a predictor of ORACLE-2's outcome it is constant: it is right for
the 109 tasks that stay unsolved with their own concepts and wrong for the 300 that become solvable. Agreement 109 / 409
(26.6 %), Cohen's kappa 0.00, precision of "space ended" undefined (never predicted). By the frozen rule the label is
**not useful for finding missing abstractions**. ASK-1 needs another signal for when to ask. The thresholds are not
retuned.

## Integrity

| count | value |
|---|---|
| unit gate on Verda | 35 tests OK |
| planted check (native3, work 10 s) | 0 misses of 15 expected labels; control solved |
| native identity, first 64 dev592 tasks, OFF vs DETAILED | 0 of 64 rows differ (every compared field) |
| wall, DETAILED / OFF on those 64 (one run each, descriptive) | 91.1 / 85.5 s = 1.07; 12.4 KB of trace per task |
| dev592 rows / hidden-valid / wrong fits | 592 / 182 / 2 (ORACLE-2 arm A on ddfa933: 183 / 2) |
| failed | 410 (408 with no program, 2 wrong fits); all traced |
| overlap with ORACLE-2's 409 | 409 of 409 listed tasks failed here; 1 task failed here is not listed |
| truncated episodes, statistics errors | 0, 0 |
| libraries recorded | 1 (single shot: the taught store, unchanged across tasks) |

## Ranked table (developer report; the REI view is identical on every row)

Tasks = the cause applies (the most a perfect fix of it alone could recover; never summed across causes). Only = it is
the only cause present. Primary = first present cause in the frozen order. Coverage: share of the failed tasks' charged
work spent in stages that report the measurement (work) or share of failed tasks with the needed record (task).

| cause | tasks | only | primary | unknown | coverage |
|---|---|---|---|---|---|
| C2 search ran out (work-bound) | 410 | 0 | 0 | 0 | work 0.90 |
| C8 cost misprediction | 410 | 0 | 345 | 0 | work 0.39 |
| C7 repeated structure | 383 | 0 | 0 | 0 | task 1.00 |
| C3 useful partial solution | 40 | 0 | 39 | 0 | work 0.50 |
| C1 duplicate candidates | 29 | 0 | 24 | 0 | work 0.70 |
| C5 correct candidate discarded | 2 | 0 | 2 | 0 | task 1.00 |
| C4 relevant knowledge not activated | 0 | 0 | 0 | 0 | task 1.00 |
| C6 missing operator or abstraction ("space ended") | 0 | 0 | 0 | 0 | work 0.90 |
| no cause present (unknown) | 0 | | 0 | | |

**The labels hardly discriminate.** C2 and C8 hold on every failure, C7 on 383, and no cause is ever the only one. As
upper bounds, "a perfect fix of C2 or C8 could recover all 410" says nothing. The informative content is in the
measurements below, not in the label counts.

- C8 is present everywhere because two stages overran their allotment on almost every failure (next section), not
  because of capped stages with allowance left: the unspent share of the allowance is 3.9 % at the median (q90 6.5 %).
- C4 is 0: in single shot the library is the taught store, and no entry alone fits any failed task's visible cases (nor
  all its cases; 0 offered entries fit either). C4 is meant for lifelong runs (One REI), where the library is REI's own.
- C5: 2 tasks, both "a behaviour matching every visible case was kept by a stage but no program was returned"; no MH2
  hidden-valid group was lost and no fit was refused by the acceptance guard.

## What did inform (descriptive)

**Most candidates repeat a known behaviour.** Pooled over enumerating stages, 74.9 % of generated candidates repeated a
behaviour already seen (75.0 % on failed tasks). Median new-behaviour share by stage: bidir 0.23, compose1 0.25,
decompose 0.21, macfac 0.26, conceptgraph 0.34. The repetition is uniform, so a fix would act on every task; the per-task
C1 label (29 tasks) understates it.

**Where the work goes and what it buys** (all 592 tasks, solved included; reference seconds):

| stage | runs | spent | allotted | spent / allotted | finds | finds per ref s | runs over 1.5x allotment |
|---|---|---|---|---|---|---|---|
| deduce | 914 | 969.3 | 1226.4 | 0.79 | 343 | 0.354 | 0 |
| bidir | 580 | 957.2 | 1016.9 | 0.94 | 81 | 0.085 | 0 |
| conceptgraph-v1 | 508 | 762.7 | 273.7 | 2.79 | 3 | 0.004 | 508 |
| compose1 | 859 | 581.4 | 877.8 | 0.66 | 324 | 0.557 | 0 |
| macfac-v1 | 575 | 536.1 | 283.0 | 1.89 | 67 | 0.125 | 477 |
| decompose-v1 | 454 | 516.3 | 1075.3 | 0.48 | 5 | 0.010 | 1 |
| const1 | 637 | 6.8 | 426.8 | 0.02 | 96 | 14.2 | 0 |

- **The ASK-1 pre-test lead is confirmed on ordinary tasks:** conceptgraph-v1 spent 2.8 times and macfac-v1 1.9 times
  their allotment, overrunning on every conceptgraph run and 477 of 575 macfac runs. conceptgraph spent 763 of about
  4,330 reference seconds for 3 finds (0 on failed tasks); decompose spent 516 s for 5 finds (0 on failed tasks).
- On failed tasks, every stage ended without a find except 2 each for deduce and bidir, 6 for compose1 and 1 for macfac
  (finds by a stage, on tasks that still ended without a hidden-valid program). compose1 exhausted its space on 309 of its 414 failed runs (the only stage
  that often ends early); deduce and bidir ran to their allowance on 412 and 408.
- **Partial solutions are rare:** the best fraction of visible cases matched by any kept behaviour is 0 at the median
  (q75 0.25, q90 0.5); C3 holds on 40 tasks. Coverage 0.50 of the work: native bidir keeps no behaviour keys.

**Clusters.** 43 visible signatures among the 410 failures; 22 have 3 or more members and hold 383 failures; the
largest has 85 (then 37, 33, 31, 28, 25, 23, 18, 13, 11).

## Clusters against ORACLE-2 (descriptive only, as requested; nothing adopted)

| group | failed | solvable with own concepts | not solvable |
|---|---|---|---|
| in a cluster of 3 or more | 383 | 280 (73.3 % of the 382 listed) | 102 |
| outside clusters | 27 | 20 (74.1 %) | 7 |

Cluster membership does not separate the two lists. A post-hoc check, chosen after seeing the per-cluster table: clusters
where REI solves few tasks of the same signature (solved / (solved + failed) <= 0.10: 12 clusters) hold 188 solvable and
69 not (73.2 %); the other 10 hold 92 and 33 (73.6 %). Same at a 0.25 cut (73.6 % vs 72.6 %). Within single clusters the
split varies widely (cluster 6: 23 of 25 solvable; cluster 20: 0 of 4), but no visible cluster property tried here
predicts it. The cluster key is a coarse relation signature (`rei/relate.py`); a finer visible key could do better, and
only a new frozen test could say so.

## Limits

- Development material by same-vendor model subagents; one run; work budgets (v8), one CPU model.
- The labels' thresholds were set before any dev592 trace was read (two changes disclosed in PLAN.md, both from local
  planted runs). They are not tuned after this result.
- Partial matching does not see native bidir; C2 / C6 do not see specialists, the portfolio or MH2; C4 checks single
  entries only and saw only the taught store.
- The 410 failures are today's (audit-candidate `a1f43ba`, independent exam tasks); ORACLE-2 ran on `ddfa933`.
