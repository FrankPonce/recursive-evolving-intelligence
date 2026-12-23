# BUILDERS-AT-STEPS: ceiling test (no solver change)

**Question.** If her body builders were tried between a value she has already computed and a goal derived from the answer, how many of dev592's failures could open, and does a real
search order find those pairs in time? Design approved by the main session on 2026-12-22, with the six settlements written in below.

**A limit first.** A builder needs a target, so its step must end at the answer or at something worked out from the answer. A path is: *values searched forward, one builder, inverses
back to the answer*. Two builders are possible only where the answer splits into parts.

## What today's stages already do

| | (a) starts at forward values | (b) aims at inverses of the answer | builder there |
|---|---|---|---|
| deduce | yes: up to 3 structural operators (`rei/deduce.py:239-259`) | reversed answer only (`:239`) | yes; induction only up to 1 operator (`:248`) |
| const | input, or 1 structural operator (`rei/const1.py:593-608`) | no | yes |
| decompose | yes: up to 400 forward programs (`engine/exnihilo/decompose.py:153-168`) | no, only head, last and totals of a list (`:104`) | yes: map and filter bodies |
| compose1 | yes, its pool | yes: rest of a split, one more inverse (`rei/compose1.py:196-208`) | no, table lookup |
| bidir | yes, its pool | yes, 3 inverses deep | no, table lookup (`engine/exnihilo/backward.py:194, 237`) |
| NEURO-C2 | yes, its pool (`rei/neuro_c2.py:446`) | no | it chooses arguments, not bodies |

**New, and the only paths that count:** any builder at an inverse goal or at the rest of a split; induction and const at the answer (or its reverse) from a value more than one
structural operator away from the input. A task covered only by a path today's stages already allow is reported apart, even if it is unsolved today.

## Denominator

dev592 under today's default (rows of `rei-build/sw1`, the check of PEER-METER's switch): 592 tasks, 184 right, 2 wrong, **406 with no program**. The 406 are the denominator. The 2 wrong
fits are failures too, but a stage at the end never sees them. `prepare.py` stops unless it counts exactly (592, 184, 2, 406); both runners stop unless they get 406 tasks.

## Definitions (as in `steps.py`)

- **Computed forward today:** the values of the programs in bidir's own table at the moment bidir ends without a program, inside the real default solve at 10 reference seconds, plus the
  input. The table holds the smallest program per behavior on the visible cases. Lists of integers are possible starting values; numbers serve only as known parts of a split. **This
  table decides the 40**; the count with every program of level 2 or less computed is reported beside it and decides nothing.
- **Goal:** a value, or a set of values, from which the answer can be rebuilt exactly.
  - *answer*: the answer or its reverse.
  - *inverse* (`steps.inverse_goals`, depth 3): at most 3 of her certified inverses in a row: reverse; first and rest; last and rest; the one item of a one-item list; the two items of a two-item list.
  - *rest* (`steps.rest_goals`): one split of the answer itself, no inverse before or after it; what is left when one part is a value she has, in compose1's six forms: rest after a prefix, rest before a suffix, answer minus known, answer plus known, known minus answer,
    answer divided by known. Prefix and suffix need both parts nonempty in at least one case.
- **A builder solves the step** (measurement 1): one of induction, const, deduce (without its induction), compose, decompose-v1 or NEURO-C2, alone, given only the step's visible pairs
  (value, goal), returns a program within the allowance that is right on ALL visible and ALL hidden cases of the step.
  Right on the hidden cases means the step's own value (the goal worked out from the hidden answer). As every part of the goal must be right there, the final answer is right too. Allowances 0.1, 0.3 and 1 reference second. **0.3 or less decides**;
  0.1 and 1 are reported beside it.
- **Budgets** are charged work units (accounting v8, 1e11 units = 1 reference second), never wall time.

## Measurement 1: the ceiling (`ceiling.py`, reads references, custodian only)

The author's code runs on the cases, concepts first in label order. **Recorded** is the value of every subexpression that is a name being read, a call, an arithmetic operation, a
subscript or slice, a list, a list comprehension or a conditional expression, if it is an integer or a list of integers (a tuple of integers counts as a list; true and false do not count).
A place counts only if it has a value equally often in every visible case, at most 4 times; its 1st, 2nd, ... values are separate. So values inside loops count only for loops of at most 4
equal rounds. **"Among" means** identical on all visible cases, order and type included. A task is **covered** if, for some goal, every part is either a value she has (right on the hidden cases too) or a value the author computes that a builder makes from a starting value; the
starting value must be the input or one the author computes too. No order in the author's code is
required: the starting value need not come before the goal's value, or lead to it, in the author's program; the builder's success on the hidden cases is the test. If a goal needs two parts
built, both must be, each by a new step.

**New or not** is a test on (goal, builder, starting value): new if the goal is *inverse* or *rest*, or if the builder is induction or const and the starting value is neither the input nor
the result of one structural operator on it (operators: today's deduce list). Everything else is already allowed today. A task with both kinds of path counts as covered; only tasks with no
new path go to the "today's stages allow" count.

This is the ceiling for the author's own path. Paths the author did not take are not in it; measurement 2 can find those.

## Measurement 2: a real order (`order.py`, no reference)

For each of the 406 tasks: rerun today's default (it must again find no program), then at bidir's end spend at most 5 reference seconds as follows.

1. **Goals.** All goals above; a goal is kept if exactly one part is missing from the table. Of several goals with the same missing value, only the first is kept, by: size (inverses used,
   plus sizes of the known programs; for a rest, size of the known program plus 1), then name, then text.
2. **Order.** Total size = goal size + size of the starting value's program, smallest first. Ties: goal size, goal name, goal text, then the starting program's text.
3. **Free checks.** 'answer' goals are skipped from values within one structural operator (today's reach). The pair passes only if one holds: the goal is a number and equal values never
   need different numbers; same lengths in every case; shorter by 1 in every case, or by 2 in every case; the goal keeps some items in order and no item value is both kept and dropped.
4. **Builders on a pair**, together at most 0.1 reference seconds: const's solved forms, deduce's map and filter bodies (not at 'answer' goals), induction (list goals only).
5. **Stop** at the first program that fits the visible cases; it ends the task. It is right if the whole path is right on all hidden cases, otherwise wrong.

Charged: everything the builders spend, 1 witness operation per goal formed and per pair seen. Not charged: rebuilding the table bidir already holds. Reported: right, wrong and net at 1.2,
2 and 5 s; pairs seen, tried and cut; kinds of goal.

## Decision, fixed before the run

- **Gate 1:** at least **40** of the 406 covered at 0.3 s.
- **Gate 2:** at least **20** net (right minus 2 x wrong) at 5 s in the real order.
- **Both must pass; otherwise the idea is dead.** A lost task (an error, or one the measurement did not reach) is not dropped silently: a gate that the lost tasks could change reads
  NOT DECIDED (gate 1: each could be covered; gate 2: each could be +1 or -2).
- The counts at 1.2 and 2 s are descriptive. Failures leave a median of 1.22 s today, so 5 s must come out of stages that solve tasks: any build plan must name the stage that gives up
  its work, and the usual 724 rule decides adoption. Passing here adopts nothing.
- The 9 F misses and 8 pre-test misses run through measurement 1 with `--extra`, are reported apart and decide nothing.
- No tuning after the first real run.

## Integrity and custody

- Every process asserts the full language, her own components and her active inverses before each task.
- Tests on made-up tasks (`made_up.py`, `tests/test_builders_at_steps.py`): two tasks with a known path are found by both measurements, one with no path is found by neither, one whose
  reference fails counts as an error. `ceiling.py --check` runs both runners as separate processes, also on broken inputs, and fails if a secret word planted in labels, ids, code or error
  messages reaches anything printed or written.
- Totals only: no ids, names, code, programs, values or per-task rows. Errors are reported by built-in type name alone.
- The failed tasks are written outside the repository by `prepare.py`; `failed_blind.jsonl` holds cases only (no id, no level, no list of the concepts used), and `order.py` refuses
  anything else. mbx runs `prepare.py` and measurement 1; the author of this plan opens no family file, F file or pre-test file and has not run the runners on real tasks.

## Commands

From the repository root. mbx, locally, one worker (`OUT` is a folder outside the repository):

    python experiments/BUILDERS-AT-STEPS/ceiling.py --check
    python -I experiments/BUILDERS-AT-STEPS/prepare.py IO_DIR ROWS_DIR OUT
    python experiments/BUILDERS-AT-STEPS/ceiling.py OUT/part1.json --tasks OUT/failed_ids.jsonl --families FAMILIES_DIR --part 1/8      (then 2/8 to 8/8)
    python experiments/BUILDERS-AT-STEPS/ceiling.py OUT/ceiling.json --add OUT/part1.json ... OUT/part8.json
    python experiments/BUILDERS-AT-STEPS/ceiling.py OUT/extra.json --tasks EXTRA.jsonl --extra       (rows {cases, hidden, source}; source: one self-contained function)

Main session, on Verda, smoke first:

    SMOKE=1 bash experiments/BUILDERS-AT-STEPS/verda_order.sh
    BAS_TASKS=/path/failed_blind.jsonl BAS_SHA=<as prepare.py printed it> bash experiments/BUILDERS-AT-STEPS/verda_order.sh

Measurement 2 is about 25 reference seconds per task, 2.8 reference hours in all, divided by the cores. Measurement 1: three made-up tasks
rich in author values, none with a path, took 32 s each on the owner's laptop, so expect up to about 3.5 hours for the 406 with one worker, about 27 minutes a part (an estimate, not measured
on real tasks). It needs no input and can run in the background; each part writes its own file at its end, so a stop costs at most one part.
