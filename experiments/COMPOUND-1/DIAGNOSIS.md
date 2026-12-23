# COMPOUND-1: why tasks went wrong or unanswered (arm SAME)

From the committed rows only (`results/cp1/rows.jsonl`), 2026-12-23, after the result. No new run, no program or task opened, no fix proposed for adoption. Descriptive.

**Short answer: two different causes.**
- **The 20 wrong answers: too little evidence, not the offer.** She accepts a program that fits the 8 visible cases, and those cases do not rule out a wrong one.
- **The 22 unanswered tasks: the offer explains 8, the search 13,** and one turns into a wrong answer once the pieces are offered.

## The 20 wrong answers

An answer counts as wrong if it fits all 8 visible cases and fails some of the 32 hidden ones.

| the same 20 tasks in another arm | wrong | right | no answer |
|---|---|---|---|
| PERFECT: the pieces she needs and holds are offered first | **20** | 0 | 0 |
| HANDED: A given exactly, B learned with it | 15 | 3 | 2 |
| NOTHING: no pieces at all | 7 | 0 | 13 |

- **Not the offer.** Offering the needed pieces first corrects none of the 20. Of the 11 with every concept acquired, 8 already had every needed piece offered.
- **Mostly not a bad earlier piece.** With A given exactly, 10 of those 11 are still wrong.
- **Not the time.** All 20 came before the 10 s were used up, with 1.8 to 9.4 s left (7.2 s in the middle).
- **Pieces make wrong fits easier to reach too.** 15 of the 20 call a kept piece, and 13 of the 20 have no answer without pieces. The other 7 are wrong even with nothing held.
- **The share of wrong answers does not fall with better pieces:** 33 % of the answers in SAME, 31 % in PERFECT, 31 % in HANDED.
- They come from 12 domains; D55 has 4, D08 and D41 have 3 each.

## The 22 unanswered tasks with every concept acquired

All 22 used the full 10 s.

| concepts in the task | tasks | all needed offered in SAME | right in PERFECT | wrong | still no answer |
|---|---|---|---|---|---|
| 2 | 16 | 3 | 6 | 1 | 9 |
| 3 | 6 | 0 | 2 | 0 | 4 |
| **all** | **22** | **3** | **8** | **1** | **13** |

- **Offer, 8 of 22.** 19 of the 22 lacked a needed piece among the 6 places; 14 lacked exactly one. With the needed pieces offered, 8 become right, 7 of them within 3 s.
- **A likely reason, from the code and not from the rows:** the picker judges a piece on the task's own input, or after one cheap step. A piece needed second, on the result of another piece, can look useless there. No task with 3 concepts had all three offered.
- **Search, 13 of 22.** Even with every needed piece offered, 10 s are not enough. The rows cannot say whether more time would help or whether the search cannot build these shapes at all.

## All 71 tasks with every concept acquired

| | right | wrong | no answer |
|---|---|---|---|
| SAME | 38 | 11 | 22 |
| PERFECT | 46 | 12 | 13 |

**A better picker alone is worth at most +8 right here, and it brings 1 more wrong answer on these tasks** (2 over all 250). The wrong answers cost more: 20 wrong cost 40 points, as many as all 40 right answers earn.

## What the rows cannot tell

- How badly a wrong answer fails: one hidden case or all 32.
- Whether a second, different program also fitted the visible cases. If one often did, she could notice the doubt herself, by asking for one more case or by not answering. The time is there. **This is the next thing worth measuring,** for right and wrong answers alike, since any such check could also cost right answers.
- Whether more visible cases would have led to the right program or to no answer.
