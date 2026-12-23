# TEXTBOOK-DEFAULT: the default gate (FROZEN 2026-12-23, before any run)

**Question:** may the textbook be on by default, single shot and in lifelong learning, and in which place?

Taught knowledge, development evidence. The commit that adds this file is the freeze. The branch ships with the default **off**; after a pass, one line in `rei/defaults.py` turns it on.

## What is new since TEXTBOOK-3

- **The textbook is part of REI now:** `rei/textbook.py`, with the unedited book in `rei/knowledge/`. The experiment harness stays as it was.
- **Two places.** `first` is TEXTBOOK-1's arm PICK6; tests on made-up tasks require the same answers, stages and work units. `last` is TEXTBOOK-3's arm LAST **with its defect corrected**: the tb3 build refused every program with an
  extended operator (`../TEXTBOOK-3/RESULT.md`). So `last` has never been measured, and tb3's "LAST lost nothing" holds for the faulty build only.
- **Answers can be kept.** A program that leaves a solve calls the functions by their own names. She can store it, make a library entry of it, run it later and compile it. That is needed for lifelong learning.
- **Switches:** `REI_TEXTBOOK=0` turns it off everywhere, `first` or `last` turns it on everywhere, `REI_LEGACY_DEFAULTS=1` never has it.

## Arms

| arm | tree |
|---|---|
| today | main `59f072c`, untouched |
| first | the freeze commit with the default set to `first` in both modes |
| last | the same with `last` |

No arm uses an environment switch: what is measured is what would ship.

## Parts

| part | what runs | minutes on 8 vCPU, estimate |
|---|---|---|
| single | the 724 at work 10 s, all arms; Gate 0 for `first` and `last` (reverse order, other worker counts, other hash seeds, cut in halves); `REI_TEXTBOOK=0` and `REI_LEGACY_DEFAULTS=1` against main; F0-F7, all arms | 40 |
| life-today, life-first, life-last | ONE REI on the 8 streams (6,400 solves) at work 10 s; two streams repeated with another hash seed (in life-today: with `REI_TEXTBOOK=0` instead) | 40, 90, 55 |
| wall-1, wall-2, wall-3 | the 724 at 10 real seconds, the three arms one after another, in a different order in each part | 75 each |
| unit-first, unit-last | every unit suite, one process per module, with the default on | 45 each, uncertain |

The nine parts are independent and may run on nine machines. The three wall parts need the same machine type. `SMOKE=1` first, about 10 minutes per machine.

## Rule

Score = extra right - 2 x extra wrong, against today. p: one-sided paired sign test over tasks.

**1. Which place is the candidate.** TEXTBOOK-3's rule 2, applied again because its LAST was faulty: if `last` scores above `first` directly on the 724, `last` is the candidate and `first` the fallback. Otherwise `first` is the
candidate and `last` the fallback.

**2. The candidate becomes the single-shot default** if all of these hold:
- a. on the 724 at work 10 s its score is above 0 with p < 0.05
- b. Gate 0: every repeated row is equal; the off switch and the legacy switch give main's rows exactly
- c. no unit module fails that passes in today's main
- d. at 10 real seconds, the median over three runs of right answers is not below today's

**3. The fallback** is used only if the candidate fails d alone. It must then pass a to d itself.

**4. Lifelong:** the place chosen for single shot also becomes the lifelong default if its score over the 8 streams is above 0. Otherwise the textbook is the default for single shot only. The paired sign-flip test over the 8 streams is reported.

**5. F0-F7** are reused and can only warn: a score not above 0 is reported next to the verdict.

Wrong answers at 10 real seconds and the wall time are reported and do not decide. No change after the run and no second variant.

**This differs from the main session's order in one point.** The order named PICK6 (`first`) as the candidate and LAST as the fallback. Rule 1 lets the 724 decide again, because the frozen verdict compared `first` with a faulty build. If
the main session prefers the original order, that has to be said before the launch.

## Known limits

- The 724 chose PICK6 before, so rule 2a repeats a known result for `first`. It checks that the shipped form keeps it. It is new for `last`.
- If the textbook ends up on for single shot only, that exact pair has had no unit run of its own: both halves were covered (the textbook on in the unit parts, off in main).
- If ONE-MEM is adopted first, the lifelong part has to be repeated on the new lifelong default.

**My estimate, before the run:** 724: `first` +37 as before, `last` +25 to +37, so `first` more likely stays the candidate. Lifelong: open, since kept programs may help or crowd the offer. Ten real seconds: `first` spends its extra time in
the picker and the functions, and REI gets three times or more the work of the 10 s work budget there, so I expect it to pass. Wrong answers may rise there.
