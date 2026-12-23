# CURRICULUM-2b: learned procedures offered only when relevant, under a cap: result (2026-12-22)

**Verdict under the frozen rule (`PLAN.md`, section 5): harm check FAIL, benefit check FAIL.** The repair stays off. Development
evidence; the 48 problems were written by a same-vendor subagent of the builder's side.

| check | condition | needed | got | |
|---|---|---|---|---|
| both | no solve errors (integrity) | 0 | 1 | **missed** |
| harm | BASE equals the scoreboard, three sets | 182/2, 25/6, 36/1 | the same | met |
| harm | nothing learned changes nothing | 724 of 724 | 724 of 724 | met |
| harm | LESSONS, solves lost per set | at most 3 | 0, 0, 0 | met |
| harm | LESSONS, score per set | at least -2 | +2, +1, 0 | met |
| harm | PLACEBO, solves lost and score per set | at most 3; at least -2 | 0 lost, score 0 on each | met |
| benefit | REPAIR - BASE, 48 problems | at least +5 | +4 (10 right, 6 wrong against 4 and 5) | **missed** |
| benefit | REPAIR - TODAY, 14 compositions | at least -2 | -5 (1 right, 3 wrong against 4 and 2) | **missed** |

Run once at `457af02` on Verda (AMD EPYC 9655, 8 workers, 14 min), accounting v8, work 10 reference s, single-shot in every row.
Aggregates: `results/summary.json`.

**The error is a fault of the new stage.** On invented problem p-036 (arm REPAIR) the stage crashed with a `TypeError` and the solve was lost.
The integrity rule makes that a FAIL of both checks, and it stands. Only a new frozen run of the repaired code could show whether the harm
check passes without the fault.

## What the run shows (descriptive)

| 724 tasks | right | wrong | gained | lost |
|---|---|---|---|---|
| BASE | 243 | 9 | | |
| LESSONS (12 procedures) | 246 | 9 | 3 | 0 |
| PLACEBO (11 procedures) | 243 | 9 | 0 | 0 |

| 48 invented problems, right | BASE | TODAY | REPAIR |
|---|---|---|---|
| direct (11) | 1 | 7 | 6 |
| direct with a twist (11) | 0 | 0 | 0 |
| compositions (14) | 0 | 4 | 1 |
| unrelated (12) | 3 | 3 | 3 |
| all (wrong answers) | 4 (5) | 14 (5) | 10 (6) |

- The old use of procedures lost 28 dev592 solves (under the lifelong profile). This one lost none on 724 tasks.
- Two of the 3 gains use window-totals, one middle-and-mean.
- The stage found something relevant in 18 of 480 development solves with the lessons, and in 5 of 41 on the invented problems.
  frequency-table, which alone lost 8 of 8 tried tasks before, was never found relevant.
- Wall time on the 48 problems: BASE 54 s, REPAIR 47 s, TODAY 458 s.

## Two faults of the stage, both the builder's (fixed after the run, `rei/relevant.py`)

1. **The crash.** weighted-places returns pairs. The stage gave them to deduce, which cannot read lists of rows and raises. REI's plan catches
   that error around deduce; the stage did not. The solve now goes on without that step.
2. **Missing types.** The plan strips a task to its cases. The stage kept the declared types for its scan but passed the stripped task to the
   composition of calls, which then guessed types from the cases and could not take apart a task with several arguments. It
   gave up after 0.44 s with nothing found, whatever the cap. Development tasks declare no types, so this did not affect the harm check.

The tests missed both. Each now has a planted case that fails on the old code and passes on the new
(`tests/test_curriculum2b.py`). No verdict changes: the check has not been rerun, and the 48 problems are now seen.

## Why the three compositions were lost

TODAY solves p-018, p-037 and p-038; REPAIR does not. Rerun locally with the faults fixed and the caps varied:

| problem | as run | types fixed, caps as frozen (0.5 / 1.0 s) | what it needs |
|---|---|---|---|
| p-018 | nothing found at any cap up to 4 s | solved, stage work 0.98 s | the types only |
| p-037 | nothing found at any cap up to 4 s | not solved | types, and 0.71 s of stage work |
| p-038 | not solved | not solved | types, and 1.54 s of stage work |

**By cause: the missing types stopped p-018 and p-037, and would have stopped p-038, which also has several arguments; for p-037 and p-038 the cap
is a second cause. The order caused none.** The relevance rule rejected nothing here, because the composition of calls is not filtered by it. It did
decide the cap: it opened for p-018 (1.0 s) and not for the other two (0.5 s).

TODAY's fourth extra solve is p-045, a direct problem. There the order is the cause: const1 gives a wrong answer before the stage is reached.

## Why direct problems are missed

Every cause is backed by a program (`diagnosis/causes.py`, `causes.json`): with every procedure exact it is right on all 31 cases. The one exception
is p-044, right on 30, where the last case passes the kernel's number limit.

All 29 problems with a taught title that REPAIR misses:

| main cause | direct | twist | composition | all |
|---|---|---|---|---|
| the change is inside the procedure: no use of the call was found that gives the target, a changed body does | 0 | 8 | 0 | 8 |
| a call with steps around it, or a call on every item, that the stage does not try | 3 | 3 | 5 | 11 |
| the procedure the problem needs was learned wrong | 1 | 0 | 5 | 6 |
| the faults and the cap above | 0 | 0 | 3 | 3 |
| a wrong answer came first | 1 | 0 | 0 | 1 |
| **all** | **5** | **11** | **13** | **29** |

- **Twists: the hypothesis holds for 8 of 11.** Six of the 8 need one place changed in the learned body (divide by 3 instead of 2, add instead of
  multiply, one more bound, one step fewer). stair-ways needs two; floor-root one rule used in three places. REI cannot edit a stored procedure.
  That no call could do it is argued, not proven.
- **Direct problems: it does not hold.** Three of the 5 need a small step after the call: add 1, remainder by 10, or a largest item with 0 for an empty
  list. The stage's after-steps have no arithmetic and no default.
- **Three of the 11 procedures were learned wrong**, and each passes every worked case of its lesson:

| procedure | what is wrong | right on |
|---|---|---|
| alternating-gap | two rules: it keeps items with absolute value below 7 and ignores its second argument; it negates only place 1, not every odd place | 122 of 300 fresh inputs |
| evens-then-odds | uses -1 to mark the end of a list; the lesson shows no item below 1 | 300 of 300 without negative items, 19 of 300 with them |
| floor-root | one halving rule in its search is wrong | 893 of the whole numbers 0 to 1000 |

  They are the only cause of 6 of the 29 misses and a further cause in 4 more (p-009, p-011, p-015, p-044). floor-root also makes the stage's one new
  wrong answer (p-023), whose program is otherwise right.
- **The freshness check overstates exactness.** It draws inputs near the lesson's own values and passed evens-then-odds and floor-root on 300 of 300. So
  CURRICULUM-2's "9 lessons exact" means exact near the worked cases, and some of its 18 direct problems "on exactly learned lessons" may have failed for
  this reason. Those problems stay unread, so this is not checked.

For CURRICULUM-2's 11 missed direct problems this offers three explanations: a missing step after the call, a rule learned wrong, an earlier wrong
answer. It does not show their shares there.

## Limits

- 48 problems, one author, invented lessons, now seen. There was no placebo arm on them.
- The local reruns above used the seen problems. They sort causes and are not evidence for a pass.
- The next step is in `NEXT-STEP.md`. A next version needs its own plan, fresh problems and frozen bars.

## Annotation (2026-12-23): the hidden-helper fault

This is annotation only. The verdict and every number above are unchanged.

- **The fault:** this experiment solved with learned procedures hidden from ordinary search (rei/relevant.py
  `installed()`, `taught.HIDDEN`). Under that setting, a kept library entry (a list piece) that calls a learned procedure
  stops running, because its helper is hidden. sm0 found this; LESSONS-3 measured it.
- **What it means here:** where the run kept such pieces, results that depend on them may be understated, and a
  negative result may be more negative than the mechanism deserves. How much is not known: whether any kept piece here
  called a procedure is not recorded.
- **Since 2026-12-23**, rei/taught.py keeps such helpers visible by default (`taught.HELPERS`; see
  experiments/LESSONS-3/RESULT.md). The behavior is identical whenever no library entry calls a procedure.
  `REI_TAUGHT_HELPERS=0` restores the behavior this run had, for exact replays.
