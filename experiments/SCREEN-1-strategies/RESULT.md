# SCREEN-1 result: studying uses deduce, bidir and decompose-v1; decompose-v2 is not included

Run 2026-12-18 under `PLAN.md` (commit `9d3c274`), once, 300 jobs (60 concepts × 5 strategies), 0 errors.
- Output: `results/screen1.json`. The rows hold flags and sizes only; the authors' code stays outside the repository.

| strategy | correct (raw) at 10 / 30 / 120 s | correct and only by this strategy | `wide`-correct among raw-correct | fit but raw-wrong | conditional (of 3) | CPU s |
|---|---|---|---|---|---|---|
| deduce | 26 / 34 / **35** | **9** | 35 | 5 | 0 | 1,802 |
| bidir | 20 / 23 / 24 | **3** | 20 | 2 | 0 | 6,014 |
| decompose-v1 | 26 / 30 / 33 | **2** | 33 | 2 | 0 | 2,440 |
| decompose-v2 + fix | 19 / 21 / 24 | 0 | 24 | 3 | 1 | 2,054 |
| decompose-v2-nd + fix | 20 / 22 / 25 | 1 | 24 | 2 | 2 | 2,057 |

Union of all strategies: **47 of 60** concepts correct at ≤ 120 s.

## Rule (PLAN.md)

- **Included in studying:**
  - **deduce** (most correct at 120 s; 9 unique);
  - **bidir** (3 unique);
  - **decompose-v1** (2 unique).
- **Not included:** decompose-v2 + fix (0 unique) and decompose-v2-nd + fix (1 unique).
- **Best single strategy** (STUDY-1 arm C): **deduce**.

## Descriptive

- **decompose-v2 is the only strategy that solved tagged conditional concepts** (2 of 3, without COGITO; 1 with it).
  But it duplicates the others elsewhere and adds just 1 unique concept.
  - The "conditional" tag is narrow: it matches `if … else` in the source only. Clamps written with min/max are not
    tagged.
  - So the conditional evidence is thin, in both directions.
- **COGITO deliberation did not help** (v2-nd ≥ v2 everywhere).
- **Extra time helps deduce most** (26 → 35 from 10 to 120 s). The other strategies gain only 3-7.
- **Generalization beyond the training range.** bidir's raw-correct programs are the least robust (20 of 24 correct
  in the wide range); the others are 33-35 of 33-35.
- The best strategy at 10 s already finds 26 concepts. Studying's ceiling from more time is modest per strategy;
  combining strategies is where the headroom is (47).
