# TEXTBOOK-1: result

**Verdict under the frozen rule (PLAN.md, `7f348be`): PICK6 GOES FORWARD, ALL50 shows NO GAIN.** Every check passed.
**Taught knowledge, development evidence:** REI was given these functions, it did not discover them.

Run once on 2026-12-23, after a smoke run: Verda, AMD EPYC 9655, 8 vCPU, 24 minutes. The 724 development tasks, single shot, 10
reference seconds. Score = extra right - 2 x extra wrong against BASE.

| arm | right / wrong | score | dev592 | dev83 | sm55 | newly right | lost | p |
|---|---|---|---|---|---|---|---|---|
| BASE | 259 / 10 | | | | | | | |
| **PICK6** | **302 / 13** | **+37** | +37 | +1 | -1 | 52 | 9 | < 0.0001 |
| ALL50 | 266 / 14 | -1 | +11 | -10 | -2 | 27 | 20 | 0.19 |
| PLACEBO | 255 / 13 | -10 | -5 | -5 | 0 | 5 | 9 | 0.91 |
| CEILING, dev592 only | 242 / 3 | +45 | +45 | | | 48 | 3 | < 0.0001 |

p is the one-sided paired sign test; each candidate needed p < 0.025. All 52 newly right answers of PICK6 use a textbook function.
PICK6's **-1 on sm55 blocks a default**, under the rule, but not further work.

Choosing is what pays: the same 50 functions without a picker gain nothing.

## Limits

- **The gain is on dev592, about none elsewhere:** +37 there, +1 on dev83 and -1 on sm55.
- **Within dev592 it is concentrated:** two of the four families bring 36 of its net 41 extra right answers (+2, +23, +13, +3).
  Tasks of a family share concepts, so the task-level p overstates the certainty. TEXTBOOK-2 asks whether other families gain too.
- **Same vendor on both sides:** the authors of dev592 and of the textbook are models of one vendor. The textbook's author worked blind.
- **PLACEBO controls for cost and clutter, not for relevance.** The count had already shown that the second 50 cover almost nothing
  new, so beating them says only that offering useless functions does not help.
- Hard tasks stay hard: of dev592's 160 level-3 tasks PICK6 solves 1, BASE none, CEILING 4.
- Work budget only. At real seconds the picker's arms are slower: 543 s for PICK6 against 210 s for BASE on this machine, partly
  because other runs shared it.

## Descriptive, read from the rows after the verdict

**What PICK6 lost and got wrong**

| | count | reading |
|---|---|---|
| lost, no answer | 7 | cost: the picker's charge plus more operators to search |
| lost, wrong answer instead | 2 | a program with a textbook function fits the visible cases and fails the hidden ones |
| extra wrong, of which 2 are the losses above | 3 | all three use a textbook function; none comes from the cost |

The picker costs 1.0 s of the 10 s at the median, 1.8 s at most. In 1 of the 7 lost without an answer, BASE's time plus the
picker's charge exceeds 10 s, so the charge alone explains it. In the other 6 the sum stays below 10 s. There, either the shorter stage
limits or the extra operators are to blame, and **the rows cannot separate the two**; that needs a run that charges the picker and
offers nothing. PLACEBO, with half the charge and other functions, fails 6 of the same 7.

**PICK6 against CEILING on dev592.** 33 tasks are newly right in both, 14 only in PICK6, 15 only in CEILING. So choosing among all
50 also finds uses the custodian's list does not have, and misses some that it has.

| dev592 level | tasks | BASE | PICK6 | CEILING |
|---|---|---|---|---|
| controls | 80 | 51 | 62 | 51 |
| L0 | 96 | 96 | 96 | 96 |
| L1 | 96 | 40 | 55 | 58 |
| L2 | 160 | 10 | 24 | 33 |
| L3 | 160 | 0 | 1 | 4 |

Eleven of PICK6's net 41 are on controls, where CEILING gains none.

**By coverage.** Counted by the custodian from the rows; the builder saw only these totals. The 395 dev592 tasks that BASE does not
solve, right / wrong:

| tasks | number | BASE | PICK6 | ALL50 | PLACEBO | CEILING |
|---|---|---|---|---|---|---|
| every concept covered by the first 50 or already hers | 84 | 0 / 3 | 29 / 3 | 16 / 2 | 0 / 3 | 42 / 2 |
| of these, at least one concept not hers | 51 | 0 / 1 | 28 / 1 | 15 / 1 | 0 / 1 | 38 / 1 |
| some concept covered, but not all | 189 | 0 / 0 | 4 / 0 | 0 / 0 | 0 / 0 | 6 / 0 |
| no concept covered | 122 | 0 / 0 | 14 / 0 | 9 / 0 | 2 / 0 | 0 / 0 |

- PICK6 solves 29 of the 84 and CEILING 42. **The other 42 stay unsolved even with the custodian's functions**, so on those a better
  picker alone is not enough.
- Where a needed concept is new to her, PICK6 gets 28 of 51 and CEILING 38. PLACEBO gets none.
- 14 of PICK6's 47 newly right answers are on tasks without any covered concept, so the coverage count does not explain them.

## Next

TEXTBOOK-2 (`fede920`) repeats PICK6 unchanged on CTX-1b's F0-F7. Aggregates of this run: [results/](results/). The rows hold programs
and are not committed.
