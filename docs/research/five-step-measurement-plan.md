# Following one set of concepts through all five steps: measurement plan

2026-12-22, from main `68c6715`. A plan, not a build and not frozen. It answers conclusion 5 of `acquisition-attempts-review.md`. Development material only.

**Recommendation: do not book the Verda run yet.** Saved ONE REI rows already give most of the chain. One custodian script on those rows comes first, and its
result decides whether the run is worth it.

## What the saved rows already show (new counts, no solve)

ONE REI, learning on, dev592, 10 s of work. Each row follows REI's own answers to the 96 single-concept (L1) tasks:

| step | left | lost here |
|---|---|---|
| L1 tasks | 96 | |
| found: a program fits the visible cases | 34 | **62** |
| chosen: that program is right on the hidden cases | 33 | 1 |
| stored: the whole answer is a library entry | 25 | **8** |
| offered at least once on an L2 or L3 task | 24 | 1 |
| used in a right L2 or L3 answer | 4 | **20** (all 4 are in family S1) |

- **Finding loses most.** Choosing loses almost nothing here: neither of the default run's 2 wrong answers had a second kept rival.
- **Storing has a specific fault.** All 8 lost answers, and 35 more at L0, use number constants (`c_4`, `c_50`, ...) that exist only while a search stage runs.
  `_whole_entries` (`rei/onerei.py:67-81`) then gets "unknown operator" and drops them without a record. Replaying that check reproduced the error on all 43.
  This concerns the ONE REI loop. I did not check the lifelong default.
- **The 20 unused entries are not yet 20 failures.** These rows do not say which later tasks needed which concept. That is the main gap.

## Material

**dev592, families S0 to S3:** 24 concepts, 96 L1 tasks, 320 L2 and L3 tasks. It is the only development set I found with a task-to-concept map, today's results, and an
exact-concept arm (ORACLE-2). The map is in protected files, so the custodian runs the join and returns counts only. dev83 has no such map. The STEPPING-STONES material is on hold.

Limit: only 32 failed L2 and L3 tasks that ORACLE-2 opened use nothing but concepts REI solves alone. Storing, offering and using can be judged on about that many tasks.

## Which field gives each count

| step | exists today | missing |
|---|---|---|
| Found | row `fit`, `hidden_kernel`; `STRATEGY_FINISHED` stop reason and size reached | nothing |
| Chosen | `HYPOTHESIS_CREATED`, `HYPOTHESIS_GROUPED`, row `mh_oracle` | **`mh_oracle` undercounts:** it says "no right candidate" for 19 of 23 right answers that call a library entry, and for 0 of 131 that do not. It needs a fix. Traced programs are cut at 400 characters |
| Stored | `library_names` and `library_new` in `MEMORY_RETRIEVED`; ONE REI consolidation rows | why a program was refused; ONE REI's `learn` emits no event |
| Offered | row `onerei.offered`; `offered_names`; counts of eligible, grouped and cut entries | **names** of the eligible and cut entries |
| Used | row `onerei.used`; `lib_tried` per stage | nothing |
| Needed | none | the concept each task needs, and whether an entry equals it: custodian only |

## Step 1: custodian script, no solve

Reuse ORACLE-2's concept map (`split_counts.py`) and ORACLE-1's matcher (`oracle.py:74-86`: same outputs as the concept on the values the task applies it to). For each failed
L2 or L3 task and each concept it needs, report the first step that broke: not found, wrong one chosen, not stored, not eligible, cut, or offered but unused. Eligible and cut
can be recomputed by running the entries on visible inputs. A task counts under its earliest broken step. Output: counts by step and level.

**Gate:** continue to step 2 only if at least 10 failed tasks have every needed concept found and right. With fewer, finding is the answer and the run would add little.

## Step 2: one Verda run, under an hour

Add the missing records above first (recording only, no change to solving, checked by the existing on/off identity test). Then, at 10 s of work, native3:

| arm | what changes | isolates |
|---|---|---|
| A | ONE REI as it is, traced, all 592 tasks | the full chain |
| B | L2 and L3 only: offer exactly REI's own entries that match the needed concepts | offering |
| C | B, plus the exact concept wherever she found it but did not store it | storing |
| D | all needed concepts exact: **reuse ORACLE-2's rows, no run** | using, together with C |

Time: ONE REI took about 8 minutes for this arm on 4 parallel families. B and C are 640 solves at about 3 s each, about 4 minutes on 8 workers. With tracing (about 10 % slower),
smoke, build and the identity test, I estimate 40 minutes. Only A's result must equal the saved ONE REI rows; if it does not, stop.

## What each outcome would decide

Thresholds are fixed here, before any result: +8 is a quarter of the 32 tasks. "Complete" means every needed concept was found and right.

| outcome | build decision |
|---|---|
| Step 1 finds fewer than 10 complete failed tasks | work on **finding** (nodes 1a to 1d); no work on storing, offering or using |
| B solves at least 8 more than A | build **offering**: rank or price entries. This reopens node 2 |
| C solves at least 8 more than B | build **storing**: keep whole answers with their constants |
| On complete tasks, D solves at least 8 more than C | build **using** (node 3): her own entries do not serve as well as exact ones, so compare their form and generality |
| Right rivals existed for at least 8 wrong L1 answers | build **choosing**. Unlikely: there was 1 wrong L1 answer here |
| None reaches its threshold | the loss is spread out; stay on finding |

If several pass, take the earliest step first, because later steps depend on it.

**Limits.** One development set, written by same-vendor models, and already used to design ONE REI. B and C use the concept map, so they are diagnostics and never scores. Entries offered
from L0 answers can also help, and this chain does not credit them.

## Open points from section 4 of the review

| point | status |
|---|---|
| Where ONE REI lost the learnable tasks | half settled by the table above; step 1 finishes it |
| Was the right rival built | for today's default, no rival was kept for either wrong answer. ASK1-PRETEST's 12 wrong fits still need the custodian |
| Does 6 times the work acquire hard concepts | not run: joining the 10 opened tasks to H12 and E12 needs the concept map. Add it to step 1 |
| How many wrong fits a held-back check would catch (TEACH's 178) | not run: it executes programs, so it is more than a count over flags |
| CURRICULUM-1 and CURRICULUM-2 points | not run: custodian files |

## Separate from this plan

Two faults are worth main's decision, whatever happens here. Neither is fixed.

1. ONE REI drops right answers that contain stage-only constants: 43 of its L0 and L1 answers. Any ONE-REI-2 build inherits this unless it handles constants.
2. `mh_oracle` (`experiments/EXT-3/bench_mode.py:379-387`) is wrong for programs that call library entries. The likely cause is that it runs them after their names are removed; I did not
   confirm that. The failure profiler and the CANDIDATES-P1 summaries read this field. I did not check whether their conclusions change.

## Added 2026-12-22: one run with WHY-MISSED

sm0's WHY-MISSED (`claude/why-missed`, draft plan 65fd68f) names the first missed step of each failed task and can carry this measurement, on these conditions:

- **One arm must run with learning on** (ONE REI ON). Its draft uses the default single shot, where nothing is kept between tasks, so storing and offering would not be measured.
- **It needs five more fields:** a right answer earlier on a single-concept task for this concept; a wrong one there; why an owned entry was not offered (not eligible, cut or demoted);
  why a right answer was not stored; and whether the returned program calls the entry.
- **Its "produced" flag cannot see inside const1 and deduce.** All 43 unstored answers came from those two stages (28 and 15), so an earlier right answer must also count as found.

The gate stays: at least 10 failed tasks with every needed concept found and right. The tool's flags can supply that count. Arms B and C are not built.
