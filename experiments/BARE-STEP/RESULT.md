# BARE-STEP result

**Verdict: first scoring INVALID; corrected scoring of the same rows, SEPARATE THE PART** (D = 7 concepts, 6 needed). Development diagnostic, 2026-12-22.
The verdict's name promises more than the data support: **cutting parts out of her right answers would not recover the lost concepts** (see "What it means").

Freeze `dd533dc`; run from `4db0dbe` (scorer crash on a cut list fixed before any reporting run); corrected scorer `d114847`. One Verda run, EPYC 9655, 8 workers, work 10 s, native3, work budgets v8.
414 tasks, 23 concepts (one hard concept dropped by the material rule), all rows present, no row errors. Material and custody: mbx (same vendor). dream1 saw totals only.

## Two scorings of the same rows

| | first (`score.py`) | corrected (`score_corrected.py`) |
|---|---|---|
| verdict | **INVALID** | **SEPARATE THE PART** |
| re-run disagrees with the solver's hidden check (limit 2 %) | 36 of 171 | 0 of 171 |
| concepts acquired bare (B) | 9 | 11 |
| concepts solved wrapped (S) | 9 | 9 |
| concepts acquired wrapped (A) | 2 | 4 |
| D = B - A | 7 | 7 |
| lost before solving (B - S) / after solving (S - A) | 0 / 7 | 2 / 5 |
| length (B - SI) / hiding (SI - SN) | -2 / 2 | 0 / 2 |

The first scorer re-ran programs without `e_scan0`, an operator of the stages that found them (`NOTES-after-freeze.md`). There was no new solve, and the rule, thresholds, measures and 2 % check are
unchanged. The correction was written after the first totals were known. By then mbx had already counted that adding `e_scan0` makes all 36 agree, so passing the 2 % check was expected.

## Totals (corrected)

| group | arm | tasks | right | wrong | no answer | acquired |
|---|---|---|---|---|---|---|
| easy (12 concepts) | bare | 36 | 34 | 2 | 0 | 34 |
| easy | one step, nothing hidden | 72 | 50 | 4 | 18 | 35 |
| easy | one step, something hidden | 108 | 71 | 7 | 30 | 54 |
| hard (11 concepts) | bare | 33 | 0 | 0 | 33 | 0 |
| hard | one step, nothing hidden | 66 | 0 | 0 | 66 | 0 |
| hard | one step, something hidden | 99 | 3 | 0 | 96 | 0 |

Paired by concept, acquired bare against wrapped: higher for 9, equal for 14, lower for 0.

## What it means

- **One extra step costs a lot in the easy half.** Right answers fall from 34 of 36 to 121 of 180 (94 % to 67 %), and acquired from 34 of 36 to 89 of 180 (94 % to 49 %).
- **Hiding the output hardly matters.** Easy tasks are right in 50 of 72 (69 %) when nothing is hidden and 71 of 108 (66 %) when something is. The concept count differs by 2, the summed shares by
  0.11 (8.33 against 8.22). The loss comes with one more node and a different-looking target, not with hidden information.
- **Which loss is larger depends on the measure.** By the frozen count (share of one half or more) it is 5 concepts after solving and 2 before. By summed shares it is the other way:
  11.33 - 8.27 = 3.06 before and 8.27 - 5.93 = 2.34 after. The verdict stands as frozen, but the split between its last three rows is not robust.
- **A separator that cuts programs apart cannot win back the loss after solving.** "Acquired" already counts an answer if *any* piece of it gives the concept, chosen with the reference. So the 32 of
  121 right easy answers that are not acquired contain no such piece: she solved the task another way. The plan's next step for this verdict, "getting the concept out of a right answer", overlooked this;
  that is a fault of the plan (dream1). What a separator could work on is the 89 right answers that do contain the concept. Whether REI can pick the piece without the reference was not measured.
- **The hard half is untouched.** None of 33 bare tasks was solved. Finding the concept remains the obstacle there, as the plan expected, and neither separation nor undoing a step would help at this budget.

## Limits

- One run, 23 concepts from one development set, at most 12 of which could move; steps chosen by dream1. No interval is given, and D passes its threshold by one concept.
- Some right answers may be simpler than concept plus step (differences of "add 1" need no "add 1"). The material rule limits this only on the visible cases' outputs, not on programs.
- "Acquired" is about one solve. Nothing here shows that she would store or reuse the concept.

Files: `results/summary.json` (first), `results/summary_corrected.json`, `results/env.txt`, `results/data_sha256.txt`, `results/run.log` (first scoring only). Tasks, rows, programs and the key stay with the custodian.
