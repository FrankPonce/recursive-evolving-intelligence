# DEV-1 result: `Rei` becomes REI's default solver; the library's added value inside it is small

## CORRECTED RESULT (2026-12-18; supersedes the readings below; see ERRATUM.md)

The original run lost REI-best's stage mid-stream in 265 rows because of a memory bug. The affected arms were re-run
once with the fix (`results/dev1-corrected-J0-J2-G0.json`, sha256 `8f44e0e1…1202`). There were 0 soft errors. The AB-2
arms are unaffected and keep their original rows.

**J0 + J1 + J2:**

| arm | L1 | L2 | L3 | **L1-L3** | controls |
|---|---|---|---|---|---|
| `ab2:recursive` (unchanged) | 19 | 21 | 4 | 44 | 11 |
| `reibest` | 14 | 10 | 2 | 26 | 9 |
| `rei:none` | 22 | 20 | 7 | **49** | 15 |
| `rei:recursive` | 23 | 21 | 5 | **49** | 15 |

**G0, L1/L2/L3:**
- `reibest` 8/3/1 (the audit's 7/0/0 was depressed by the same bug);
- `rei:none` 12/5/2;
- `rei:recursive` 12/9/4.

**Decision rule, re-applied:**
1. **Still passes, more strongly.** `rei:recursive` 49 ≥ 44 − 3: `Rei` stays the default solver, and beats AB-2's
   configuration by +5.
2. **Fails on J.** `rei:recursive` − `rei:none` at L2-L3 = −1 (J0 +1, J1 −2, J2 0); with G0, descriptive, +5. With
   REI-best's memory working, memory composition (conceptgraph-v1: 34 solves in `rei:none`) covers what the library
   adds on this material. On fresh K0-K2 (DEV-2, corrected) the library adds +11 with 0 losses, so it stays in the
   default; its value depends on the material.

The paragraphs below are the original, bug-affected reading, kept for the record.


Run 2026-12-17 under the plan committed at `d048be7` (`PLAN.md`), once, 1,851 s, 5 workers, 10 s per task.
**Development only, not confirmatory.**
- Output: `results/dev1-J0-J2-G0.json`, sha256 `4b4577ba…5f7c`. The rows hold task ids, arms, the solving component
  and hidden-case verdicts only.
- Material: J0-J2 in `D:/automata-eval/ab1/dev2/` (hashes in `PLAN.md`); G0 is reported apart and is excluded from the
  decision.

## Hidden-valid solves (J0 + J1 + J2; 221 tasks: L0 36, L1 36, L2 60, L3 59, controls 30)

| arm | L0 | L1 | L2 | L3 | **L1-L3** | controls |
|---|---|---|---|---|---|---|
| `ab2:none` | 30 | 15 | 6 | 0 | 21 | 11 |
| `ab2:recursive` (AB-2's configuration) | 30 | 19 | 21 | 4 | **44** | 11 |
| `reibest` (REI-best alone) | 26 | 13 | 10 | 2 | 25 | 9 |
| `rei:none` | 30 | 22 | 19 | 2 | 43 | 12 |
| **`rei:recursive`** (`Rei`'s default) | 30 | 23 | 20 | 3 | **46** | 12 |

**Per family, L1-L3:**

| family | `ab2:recursive` | `rei:recursive` | `rei:none` |
|---|---|---|---|
| J0 | 17 | 18 | 16 |
| J1 | 24 | 24 | 22 |
| J2 | 3 | 4 | 5 |

**G0 (tuned-on consistency check).** L1/L2/L3:
- `ab2:recursive` 10/14/8 (AB-2 recorded 10/14/7);
- `reibest` 8/0/0 (the audit recorded 7/0/0);
- `rei:none` 12/1/1;
- `rei:recursive` 12/7/2.

Both earlier measurements reproduce within one task. G0 still favors AB-2.

## Decision rule (PLAN.md; J0-J2 only)

1. **`rei:recursive` L1-L3 = 46 against `ab2:recursive` 44, so the rule (≥ 44 − 3) passes. `Rei` becomes REI's
   default solver** (`rei/solver.py`); the loop and AB-3 use it.
2. **Passes, weakly.** `rei:recursive` − `rei:none` on L2-L3 = +2 on J (+1, +2 and −1 by family: two positive, one
   negative). Including G0 (descriptive) it is +9 (12 wins, 3 losses; bootstrap 95 % [2, 17]).

## What the run shows (descriptive)

- **Merging works where each part was weak.**
  - Without any library, `Rei` solves almost as much as AB-2 with its library (43 vs 44), and twice as much as either
    part alone: `ab2:none` 21, `reibest` 25.
  - `rei:none` − `ab2:none` = +23 (24 wins, 1 loss); `rei:none` − `reibest` = +24 (26 wins, 2 losses), counted over
    all four families.
- **REI-best's memory already does part of the library's job.**
  - In `rei:none`, conceptgraph-v1 composes earlier remembered solutions and accounts for 17 of 21 L2-L3 solves.
  - With the library, bidir with library macros takes over: 17 of 23, while conceptgraph drops to 5.
  - The two learning mechanisms overlap, so the library's increment inside `Rei` is small (+2). Inside AB-2, where
    nothing else learns, it is +19.
- **Still complementary.** The union of `rei:recursive` and `ab2:recursive` solves 51 at L1-L3, against 46 and 44.
- **Time share is a lever.**
  - `Rei` gives library-using components 50 % of the budget (deduce 20 %, bidir 30 %). AB-2's `full` gives them
    100 %.
  - On G0, where AB-2's library dominates, `Rei` reaches 7 at L2 against 14.
  - This is the obvious next development lever, but it was not tested here.
- **Recursion holds in `Rei`.** Of the entries added in rounds 1-2, 34 of 70 are built on earlier entries across J0-J2
  (AB-2: 31 of 61).
- **Limits.**
  - L3 is still nearly unsolved (J: 3 of 59 for `Rei`, 4 for AB-2), and J2 is hard for every arm.
  - There are 8 wrong generalizations (across all levels) for `rei:recursive` and 10 for `ab2:recursive`: these programs fit the
    visible cases but fail the hidden ones.
