# TEXTBOOK-3: result

**Verdict under the frozen rule (PLAN.md, `c4f5f29`): PICK6 STAYS THE CANDIDATE. LAST is above BASE but not above PICK6, and is kept as the faster option.** Every check passed, no warning from F, no Rust work on the operators.

**But LAST ran with a defect of mine, found after the run.** It refused every program that used one of REI's extended operators, although COMPOSE-1 had found and checked it. LAST's numbers below are what
the faulty build scored, not what the idea is worth. The verdict stands as recorded. The corrected version is measured in the default gate.

**Taught knowledge, development evidence.** Run once on 2026-12-23 after a smoke run (job tb3): Verda, AMD EPYC 9655, 8 vCPU, 19 minutes. Tables: `results/verdict.md`.

## The numbers

Score = extra right - 2 x extra wrong. Work budget 10 s.

| | right / wrong | score against BASE | newly right | lost | median wall s | whole run, wall s |
|---|---|---|---|---|---|---|
| **The 724:** BASE | 259 / 10 | | | | 0.62 | 482 |
| PICK6 | 302 / 13 | **+37** | 52 | 9 | 1.59 | 1118 |
| LAST, faulty | 282 / 10 | +23 | 23 | 0 | 0.91 | 608 |
| **F0-F7, reused:** BASE | 312 / 16 | | | | 0.64 | 845 |
| PICK6 | 355 / 29 | +17 | 51 | 8 | 1.70 | 1956 |
| LAST, faulty | 340 / 17 | +26 | 28 | 0 | 0.97 | 1064 |

LAST against PICK6: -14 on the 724, +9 on F. Both gains over BASE have p < 0.0001 over tasks.

LAST lost no BASE answer on 1,908 tasks. The defect does not explain that: it only removes programs of the textbook's turn, which starts after BASE's stages have found nothing. My estimate before the run was
+22 to +38 on the 724 and +12 to +25 on F.

## The defect

COMPOSE-1 searches with operators that exist only inside a context REI opens for it, such as "all but the first", "all but the last" and maps with the position. LAST checked the program it got back outside that
context. There it could not run, so it was dropped and the turn ended without an answer.

- **In the rows:** none of LAST's 23 textbook answers on the 724 uses an extended operator. Of PICK6's 38 new answers from COMPOSE-1, 24 need none, and LAST has 23 of those. The other 14 need one, and LAST has 0.
- **How often:** 204 of LAST's 449 turns ended after only the first half of COMPOSE-1's time with no answer, which is what a found and refused program looks like. PICK6 is wrong on none of these 204 tasks.
- **Checked on made-up tasks:** with the one-line correction, "all but the first" before or after a function goes from not found to found.
- **Why my tests missed it:** the test program used only an ordinary operator. The new tests use extended ones, and the record now counts refused programs, which must be 0.

**What a corrected LAST may score on the 724: up to about +37.** That is a projection from PICK6's rows. How many wrong answers it adds, above all on F, is unknown.

## The 29 tasks PICK6 wins over LAST

LAST answered none of them, so none is a wrong answer of LAST.

| PICK6's stage | tasks |
|---|---|
| COMPOSE-1 | 15 |
| CONST-1 | 6 |
| macfac-v1 | 4 |
| DEDUCE | 2 |
| decompose-v1 | 1 |
| conceptgraph-v1 | 1 |

**A longer COMPOSE-1 turn would not catch most of them.** Only 2 of the 15 COMPOSE-1 tasks ran out of time; 14 of the 15 need an extended operator, so the defect accounts for them. The other 14 tasks come from stages
that LAST does not run with the functions, and more COMPOSE-1 time does not replace those stages. In all, 28 of the 29 programs use an extended operator. Both arms had been offered the same functions.

In the other direction LAST wins 9 tasks over PICK6. All are BASE answers: PICK6 had no answer on 7 and a wrong one on 2.

## Wrong answers

PICK6 adds 3 on the 724 and 13 on F; faulty LAST adds 0 and 1. Answers of PICK6 on F with a function, where BASE has none, right / wrong (exploratory):

| property | | |
|---|---|---|
| functions in the program | one: 36 / 3 | more: 15 / 8 |
| size of the program | up to 6: 35 / 2 | above 6: 16 / 9 |
| output values shown per program node | 3 or more: 46 / 7 | under 3: 5 / 4 |

Large programs with several functions carry most of the wrong answers. **No guard follows from it.** Refusing one of these groups would have gained 1 to 3 points on F, but on the 724 the same groups are almost all right
(size above 6: 15 / 1; more than one function: 19 / 1), so a guard would have cost 11 points or more there on the first two. F is also used up for testing one.

## Time

On 121 tasks, one run at a time, LAST took 11.5 s more than BASE (52.8 s): the picker 9.0 s, the functions 0.5 s, the hand-over at most 0.3 s, the rest 1.7 s. Functions and hand-over are 7 % of it, far below the
third the rule asks for. For PICK6 they are 30 % of 65.9 s. **The picker is LAST's largest cost,** so it would come first if time matters. The corrected LAST will take somewhat longer than these numbers, because
found programs then go through the check of alternatives.

## Limits

- Same brief and same vendor for the textbook and the tasks. F was reused and can only warn.
- LAST against PICK6 compares a faulty build with a sound one. It says nothing about first against last as an idea.
