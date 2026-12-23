# CURRICULUM-2: lessons that show the steps: result (2026-12-22)

**Verdict under the frozen rule (`PLAN.md`, section 6): FAIL.** Two of the five conditions held. Development evidence; same-vendor
authors. Nothing is admitted to the educated profile.

| condition | needed | got | |
|---|---|---|---|
| TAUGHT - BASE, 80 problems | at least +10 | +3 (18 against 15) | missed |
| TAUGHT - PLACEBO, 80 problems | at least +8 | +8 (18 against 10) | met |
| wrong fits, TAUGHT - BASE | at most +3 | -2 (4 against 6) | met |
| controls, BASE - TAUGHT | at most 1 of 16 | 2 (5 against 3) | missed |
| dev592, BASE - TAUGHT | at most 3 | 23 (131 against 108: 5 gained, 28 lost) | missed |

Integrity: all sets complete, no solve errors, every compiled program agreed with the kernel, and BASE with the stages installed and nothing
learned equaled BASE on 592 of 592 dev592 tasks, in outcome and in charged work. Run once at `6d3349c` on Verda (AMD EPYC 9654,
8 workers, 35 min), accounting v8, work 10 reference s per problem. Aggregates: `results/full/summary.json`. The test problems were run
but have not been read by the builder, and neither have their rows.

**The +8 over PLACEBO is mostly harm to PLACEBO, not help to TAUGHT.** Carrying unrelated procedures left PLACEBO 5 below BASE's 15
solves (net). Against BASE, TAUGHT gained 7 problems and lost 4.

## A setup fact the plan got wrong

`run.py` built every arm with `solver.Rei()` and no mode, so all arms ran the **lifelong** profile. The plan called BASE "today's
default" without saying which. The scoreboard of record on dev592 (182 right, 2 wrong) is the **single-shot** profile. BASE has
131 right and 7 wrong: it misses 54 of the scoreboard's solves and has 3 others. The missing ones came by compose1 (25), deduce
(16), const1 (11), and two other routes (1 each). The builder and the main session both missed this before the run.

The comparison inside the run stands, since all arms had the same profile. It says nothing direct about lessons on top of the single-shot
profile.

## All four arms

| | BASE | TAUGHT | PLACEBO | EXAMPLES |
|---|---|---|---|---|
| right on every hidden case, of 80 | 15 | 18 | 10 | 16 |
| direct, of 32 | 7 | 7 | 4 | 8 |
| **compositions, of 32** | **3** | **8** | **3** | **3** |
| controls, of 16 | 5 | 3 | 3 | 5 |
| wrong fits | 6 | 4 | 3 | 4 |
| right without the 7 problems that name window-totals, of 73 | 15 | 16 | 10 | 16 |
| solved within 1 reference s | 9 | 10 | 2 | 9 |
| lessons acquired, of 16 (from steps + by search) | - | 10 + 2 | 11 + 0 | 0 + 6 |
| exact on 300 of 300 fresh inputs | - | 9 | 6 | 4 |
| learning cost, reference s | 0 | 5,002 | 7,372 | 287 |

**Compositions (descriptive; no threshold, does not change the verdict).** TAUGHT solved 8 of 32, each other arm 3. Against
PLACEBO that is 6 gained and 1 lost. Five of the 32 name window-totals, which repeats CS-1; without them it is 6 against 3. These are
small counts from one run.

**Lessons.** Not acquired: find-value, run-lengths, group-totals, fewest-coins. Acquired but not exact on fresh inputs: best-block (266 of
300), binary-search (270), insert-sorted (183).

## Why dev592 fell

`diagnosis/replay_dev592.py` solved the 28 lost tasks and every fifth of the 91 whose cost doubled (19) again, one process, on dev592 only. All
47 reproduced the run's cost and route for both arms. Counts: `diagnosis/dev592.json`.

| the 28 losses | tasks |
|---|---|
| a wrong answer given early by the composition stage; BASE was right by deduce (2) or bidir (2) | 4 |
| out of work: procedures widening ordinary search are enough alone; the pre-stages alone are not | 17 |
| out of work: either one alone is enough | 7 |
| **could have been solved by a procedure or a composition of them** (composition stage alone, whole 10 s) | **0** |

- **Main cause: ordinary search got wider.** It accounts for all 24 losses that ran out of work. The type filter let the same six procedures
  into every one of the 47 tasks, because all six take a list of whole numbers.
- **One procedure dominates: frequency-table.** On eight of the losses, tried one procedure at a time without pre-stages, it alone lost all 8.
  None of the other five lost any alone. Median extra work alone: max-with-position 1.5 s, running-totals 1.3, best-block 1.2,
  middle-and-mean 0.5, remove-duplicates 0.03. Why frequency-table is so dear was not examined; it is the only one of
  the six that returns a list of pairs.
- **All 4 wrong answers were remove-duplicates**: it fitted the visible cases and was offered before BASE's correct program was looked for.
- **It is the carrying, not the lessons' content.** With the placebo procedures loaded, the same 24 tasks are lost.
- The composition stage alone is not the only way to use a procedure, so "0" is a bound on that search, not a proof.

**The 91 doubled costs.** The pre-stages spend their composition share in full, 2.0 s, whenever they find nothing. That explains all
of the extra work on tasks deduce solves (53 of the 91). The 36 that BASE solves by bidir pay the same 2.0 s plus widening (0.2 to 1.6 s in the
sample). The last 2 were answered by the composition stage itself, at a higher cost.

**Gains.** All 5 on dev592 came from the composition stage: window-totals 4, remove-duplicates 1.

**Wall time.** At equal charged work, TAUGHT's dev592 solves took 3,002 worker seconds against BASE's 293. The plan expected native code's
ignorance of learned procedures to cost only wall time; it does, about ten times here.

## Why direct problems gained nothing (7 against 7)

From the frozen format alone (two direct problems per title, confirmed by the checker):

| the 32 direct problems | |
|---|---|
| title never acquired (4 lessons) | 8 |
| title acquired but wrong on some fresh inputs (3 lessons) | 6 |
| title acquired exactly (9 lessons) | 18 |

Missing lessons are therefore not the whole reason: TAUGHT solved 7 direct problems in all, so **at least 11 of the 18 with an exact procedure were
missed**. Which ones, and why, is unknown without reading problems or rows. One possibility: the format asks authors to vary a direct
problem (another output, a fixed argument, a twist in the condition), and a procedure called as one closed operator cannot be changed inside.
This was not checked.

## Limits

- One run, one lesson set, one test set, authors of the same vendor. The diagnosis is after the fact and on development tasks.
- PLACEBO was not run on all of dev592; its effect there is known only for the 47 replayed tasks.
- The four losses against BASE on the 80 problems were not diagnosed.
- **Removing the harm would not have been enough.** TAUGHT gained 7 problems over BASE; with no losses at all, +7 is still short of +10.

Next step: `REPAIR-PROPOSAL.md` (not built, not approved).

## Note added 2026-12-22 (after CURRICULUM-2b)

"Exact on fresh inputs" means exact near each lesson's own values. `fresh.py` passed two of CURRICULUM-2b's invented procedures on 300 of 300
that are wrong elsewhere (negative items; some larger numbers). The 9 exact lessons here may include such cases; this has not been checked.
