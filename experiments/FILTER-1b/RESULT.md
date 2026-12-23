# FILTER-1b: result (2026-12-22)

## Verdict under the frozen rule (PLAN.md, `replay.py`): FILTER NO GO, REJOIN NO GO

The verdict is the same on all 724 tasks and without the 21 tasks seen in local smokes.

| FILTER needs (A or B) and C | needed | all 724 | without the 21 | outcome |
|---|---|---|---|---|
| A. one more level decided at the same work, failed searches | >= 25 % | **40.1 %** of 3181 | 39.9 % of 3143 | passes |
| B. less work for the same levels, geometric mean | >= 5 times | **2.05** | 2.04 | fails |
| C. true ingredients lost in last levels | 0 | 0 of 7198 | 0 of 7033 | passes |
| C. calls lost in the solutions of solved tasks | 0 | **18** of 357 | 18 | fails |

| REJOIN needs both | needed | all 724 | without the 21 | outcome |
|---|---|---|---|---|
| tasks without an answer today, fitted and hidden-valid | >= 5 | 5 (6 fitted) | 5 (6 fitted) | passes |
| solved tasks lost | 0 | **2** | 2 | fails |

Reach signal (reported, not part of the GO; mark 5): 10 tasks without a valid answer reached with a hidden-valid program.

**Run.** Verda, freeze `9a199fa`, AMD EPYC 9655, 16 workers, work budget 10 s per task, 6 minutes, unit gate OK, 724 rows.
Launched by the main session. A first launch was stopped after 24 minutes: the script exports `OMP_NUM_THREADS=1` and then calls
`nproc`, which obeys it and gave 1 worker. No verdict or row of that launch was read or fetched. The relaunch used the same frozen
files with an `nproc` wrapper on PATH outside them. Development material. Aggregates: `results/run1/verdict.md`.

## Readings of the run

- **Where the work goes.** Enumeration is 59.3 % of all work and its last level 72.2 % of that. 46.4 % of enumeration is in last levels
  that a lookup may replace. The lookup costs 4.2 %, which leaves 25.0 % of all work saved (at the lookup's plain price).
- **A by stage:** bidir 95.9 %, macfac 97.7 %, conceptgraph 36.9 %, and 0 % in compose1, decompose and the rest, where a later stage
  reads the level's values. On replaceable searches alone, B is 3.36 (7.80 at the lookup's plain price), so B also fails there.
- **Growth.** A last level holds 17.3 times the candidates of the level before it (median), and a search runs 18.9 % of it (median).
- **Operator cards (deferring arm).** They defer 143 of 7342 true ingredients and allow 90.5 % of the combinations. The gain in work to the first true
  ingredient is a factor of 0.95 (slightly worse than today); the exact lookup's is 9.19.
- **REJOIN.** 8 fits in 604 stages; the joins cost 12.8 % of the continuation's work (median).

## After the result: the 18 lost calls

Everything in this section was done after the verdict was known. It changes no verdict. Nothing was repaired or rerun.

**Cause: a defect in the check, not in the lookup. It explains 18 of 18.** `Lookup.memo` remembers, per operator, example and argument
values, whether the result equals *the target*. `replay()` builds a new `Lookup` for each target. `pieces()`, the solution check, builds one
`Lookup` and uses it for every call of the solution, although each call has its own target. For `d_tail(d_tail(x))` it first asks which
`d_tail` call gives the outer values, and remembers "no" for `d_tail(x)`. It then asks for `d_tail(x)` itself and reads back that "no".
In every lost case the same operator had been asked before in the same solution. The frozen unit test of `pieces()` has no repeated
operator, so it could not see this.

**Ablation** (`diagnose_lost.py`): the frozen `pieces()` as it is, and with the memo emptied before each call. The solver is not run; each task
gets a plain enumerator over its inputs, finished to level 2, with the learned operators of its solution installed.

| calls | in the run | one memo, as frozen | memo emptied per call |
|---|---|---|---|
| 18 | lost | lost (18) | **found (18)** |
| 325 | found | found (325) | found (325) |
| 14 | found | not testable at level 2 | not testable at level 2 |

The same sharing could in principle have produced a false "found"; none of the 325 is one. `tests/test_filter1b_diagnosis.py` shows
the effect on three shapes from the run (`d_tail` twice, `d_init` twice, `reverse` around `d_scan` of `reverse`) and on a bare `Lookup` with two targets.

**What it touches.** `pieces()` is the only place where one `Lookup` serves more than one target. A, B, the 7198 last-level ingredients and the reach
signal do not use it. With no call lost, C would have passed, and FILTER would have been GO through A alone. That is a statement about the
defect, not a verdict: the frozen verdict stands.

## After the result: 14 wrong answers here, 9 on the scoreboard

The answers are the same; the counting differs. This table counts "answered and not hidden-valid". The scoreboard counts "answered and
a hidden case fails". Five answered tasks, all in dev83 (LiveCodeBench), have no hidden cases: the scoreboard leaves them unjudged, this
table calls them not valid. 14 - 5 = 9, and in dev83 11 - 5 = 6. These five tasks also count as failed searches in A and B (17 of 3181).
Without them A is 40.2 % and B 2.06, so nothing changes.

## After the result: the 2 tasks REJOIN lost

Today bidir answers both (`S0-A-L1-02`, `S0-B-L2-05`) late in its continued enumeration, and the replay stopped that enumeration at about 75 % (4972 of 6656 and 4868 of 6528 candidates) to pay for the joins
and to hold back work for the last one. The answer lay in the part that was cut, and the joins found nothing in its place; no wrong answer was involved.

## After the result: what FILTER could gain

**The switch** would be: in bidir (after its backward pass), macfac and conceptgraph, stop enumerating at the last level, compare that whole level with the
target by lookup, and spend what is left on half of the level plus a lookup one level deeper. Default off. It is not built.

- **At most 10 of the 724**, 7 in dev592 and 3 in dev83 (243 valid today). None is among the smoke tasks. No unanswered task got a wrong answer.
- **9 rather than 10** is the better reading: `list_functions/c002` already has a wrong answer from deduce, an earlier stage, so the lookup's
  answer would have to replace it.
- **It is an upper estimate.** The reach signal charges the lookup once, not three times as A and B do. Four tasks were found by looking up the last level itself
  (step A). The other six needed the deeper lookup (step B); its cost was not recorded, so whether they survive the triple price is unknown.
- **Not measured:** whether the lookup, which meets fitting programs in another order, would change an answer in the 243 solved tasks.
- **Narrow:** 8 of the 10 answers have `d_take` or `d_drop` at the root.

**Overlap with REJOIN's 5:** one task, `S2-B-L2-15`. Together they reach 14 different tasks. REJOIN also loses 2 solved tasks.

## Limits

- A replay on recorded searches, not a build: prices are the work-rate model, and savings are assumed to be spendable where they arise.
- Development tasks only; nothing here is a held-out estimate.
