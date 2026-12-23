# RULE-CHECK: closing record (2026-12-22). CLOSED, nothing built

**Verdict.** Step 2 is **dead** under its frozen rule: 5 questions expose 74.5 % (broad) and 76.2 % (attack) of 178 wrong programs, and 80 % was needed. Step 1 was a measurement without
a pass rule. It points the same way: comparing REI's own fitting rules often shows that a stored rule is doubtful, but almost never offers the right one (1 of 14). No follow-up build.

**Question.** A lesson's worked cases can leave several rules standing, and REI stores the best ranked. Can she find out that it is wrong, by comparing it with its rivals (step 1) or by
asking the teacher a few questions (step 2)?

## Step 1: do the rival rules reveal the error?

Run once at `fcadeff` on Verda (EPYC 9655), 68 minutes for the measurement; [group totals](results/step1.json). 43 lessons: 11 invented (CURRICULUM-2b), CURRICULUM-2's 16 and its 16
placebo lessons. 32 were learned from their steps and measured; 2 were learned by search and 9 not at all. After the stored rule, the same search went on and kept other rules that fit
every worked case. A rule counts as right if it agrees with the teacher on all of up to 400 generated inputs. Questions: the smallest input on which two standing rules differ, at most 5.

| | same limits | wider | deeper |
|---|---|---|---|
| **wrong stored rules exposed (of 14)** | 11 | 12 | 11 |
| ... by the first question | 6 | 4 | 4 |
| **a right rival existed (of 14)** | 1 | 1 | 1 |
| repaired (of 14) | 1 | 1 | 1 |
| right stored rules questioned needlessly (of 18) | 10 | 15 | 9 |
| ... questions spent on them | 32 | 54 | 35 |
| extra search, reference seconds in all (32 lessons) | 865 | 5,536 | 6,965 |

By group, wrong rules exposed: invented 2 / 3 / 3 of 3, CURRICULUM-2 lessons 3 / 3 / 2 of 5, placebo 6 / 6 / 6 of 6. The one repair is in the invented group.

**Readings**
- Doubt is cheap, repair is not: the right rule was missing from what the search can hold, also with more rules and more candidates. Extra search work bought at most one more exposure.
- Questions never dropped a right rule (0 of 18, every setting), but half or more of the right rules cost questions.
- The rivals find the error about as often as random inputs do. Five of the generated inputs picked at random would expose 11.6 of the 14 on average (3: 10.9, 20: 13.1), without
  computing any rival; the rival questions were 2.7 to 3.3 per wrong rule. This was computed after the run from the share of inputs each wrong rule gets right; it decides nothing.

## Step 2: which questions expose a wrong rule?

Run once at `6a31c6b`; [plan](STEP2-PLAN.md), [result](STEP2-RESULT.md), [counts](results/step2.json). 736 TEACH programs, 178 wrong and 558 right.

| 5 questions, mean of 10 seeds | near | broad | attack |
|---|---|---|---|
| wrong programs exposed | 54.2 % | 74.5 % | 76.2 % |
| right programs rejected needlessly | 0.5 % | 6.2 % | 5.8 % |

Neither arm reaches 80 %: dead. The attack gains 1.7 points over broad (10 needed): dropped. Descriptive only: 20 broad questions expose 97.0 % and reject 8.2 % needlessly, a lead that
would need new material to confirm.

## Limits

- 14 wrong rules is a small number: one lesson moves step 1's shares by 7 points, and the differences between settings are within that.
- Development evidence. Same-vendor subagents wrote the lessons; step 2's tasks are generated integer-list tasks.
- "Right" means right on generated inputs of the declared type. Conditions a lesson states only in words are not known to the generator, so some errors, mainly in step 2, lie on inputs the
  lesson never meant.
- Exposing an error is not repairing it. Neither step tested learning again from the teacher's answers.
- Custody: the CURRICULUM-2 and placebo groups are reported as totals only; the author of this record has not read those lessons.

## Code

No change to REI. Step 1 needed a hook in `rei/patterns.py` that lets a finished lesson search go on. It was measurement-only and is not part of this merge: `standing.py` and
`verda_rule_check.sh` run only at `fcadeff`, where the hook and its test are. `attack.py` needs no hook.
