# TEXTBOOK-COUNT result: NOT DEAD (frozen rule)

**Verdict: NOT DEAD.** 11 of dev592's 24 concepts are equal to, or one step from, a function among the textbook's first 50 (6 needed). **4 of the 11 are among the 12 concepts she cannot find alone and are not already hers** (below 3 the
pass would have been mostly about things she already has).

**Material:** development only. Families, textbook and counting tool come from the same model vendor.

**Run:** once, 2026-12-23, with the tool of 346ac56 unmodified. That commit was made before mbx had the textbook's hash. Local, one process, 6 seconds, no solver, no errors. Textbook SHA-256
`d3d19578f4eb4ea808f5fa75f405c58c84b254a81c4e9d59670735cd92dbf3ee` (100 functions, 29 with k); the tool checked it. mbx did not read the textbook. Nothing in the rule had to change. All counts: `results/count.json`.

## Counts

Each cell: all 24 (the 12 she solves alone / the 12 she does not).

| | first 50 | all 100 |
|---|---|---|
| equal | 8 (4 / 4) | 8 (4 / 4) |
| one step, not equal | 3 (2 / 1) | 5 (4 / 1) |
| **equal or one step** | **11 (6 / 5)** | 13 (8 / 5) |
| of these already hers | 4 (3 / 1) | 6 (5 / 1) |
| of these not already hers | 7 (3 / 4) | 7 (3 / 4) |

| without the textbook | concepts |
|---|---|
| already hers (equal to or one step from a base function or a taught entry) | 7 (6 / 1) |
| chance control: up to two steps, no textbook function | 3 (3 / 0) |

## Readings (descriptive)

- **The coverage comes from the functions, mostly not from the extra step.** 8 of the 11 are equal outright. Up to two steps without a textbook reach 3 concepts, none of them among the 12 she does not solve alone.
- **The second 50 functions add nothing new here.** They reach 2 more concepts, both already hers and both solved alone.
- **The matches hold up.** All 11 (and all 13) also agree on 400 further inputs and on 6 lists of 0 to 2 numbers.
- The 11 concepts have 10 distinct behaviors; the 24 have 21.
- With element steps allowed as steps, 14 (9 / 5) are reached, 8 (4 / 4) of them not already hers. The control then reaches 5 (5 / 0).

## Limits

- **Coverage is not solving.** The count says the functions exist in the textbook. It does not say she would pick the right one among 100, nor how many tasks would follow. A task needs all its concepts, and 7 of the 12 she does not solve
  alone stay uncovered.
- 24 concepts from 4 families are few, and one author style may lie behind both sides.
- "Not already hers" means not within one step of her base functions or taught entries. She solves 3 of these 7 alone anyway, by search.
- N1's text also proposes this count on sealed families. It was not made; that is the owner's decision.
