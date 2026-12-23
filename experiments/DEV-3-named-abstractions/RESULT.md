# DEV-3 result: named abstractions pass. REI's library entries are now operators she calls by name

Run 2026-12-18 under `PLAN.md` (commit `c36c873`), once, 1,027 s, 5 workers, 10 s per task.
**Development only, not confirmatory.**
- Output: `results/dev3-M0-M2.json`, sha256 `9995c887…4a2a`.
- Material: fresh M0-M2 (hashes in `PLAN.md`).

## Hidden-valid solves (M0 + M1 + M2: L1 36, L2 60, L3 60, controls 30)

| arm | L0 | L1 | L2 | L3 | L1-L3 | controls |
|---|---|---|---|---|---|---|
| `rei:none` | 31 | 25 | 14 | 7 | 46 | 8 |
| `rei:recursive` (inline library) | 31 | 23 | 21 | 7 | 51 | 8 |
| **`rei:named`** | 31 | 23 | 22 | **11** | **56** | 6 |

## Decision rule

1. **L3: passes.** `rei:named` − `rei:recursive` = **+4** (4 wins, 0 losses; bootstrap 95 % [1, 8]; M0 0, M1 +2, M2 +2).
2. **No damage: passes.** At L1-L3 the difference is +5 (5 wins, 0 losses; [1, 10]).
3. **`abstraction='named'` is REI's default** from this commit (`rei/solver.py`), and it is recorded in her living
   lineage as a taught mechanism.

## Descriptive

- **Library increment over no library (L2-L3).** Named: +12 (17 wins, 5 losses). Inline: +7 (12 wins, 5 losses).
  - On M2 both lose against no library (−2 and −4). There REI-best's memory composition alone does well: `rei:none`
    reaches 6 at L3, more than either library arm.
  - So the library still sometimes crowds out memory, and that is the relevance problem LIFE-1 found.
- **Controls** cost 2: 6 against 8 (0 wins, 2 losses).
- **Recursion.** Of the named entries added in rounds 1-2, 35 of 53 call earlier entries by name.
- **Wrong generalizations:** 4 in every arm.
- **L3 is still low:** 11 of 60 at best.
  - The diagnosis's other bottleneck remains: concepts that never become library entries (14 of 24 on J/K).
  - Concatenation and element-wise-sum shapes (about 20 % of L3) have no dedicated mechanism.
- **G0 smoke (tuned-on):** L3 went from 4 to 10.
