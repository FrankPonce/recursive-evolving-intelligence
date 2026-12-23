# DEV-2 result: time allocation is not the bottleneck; the library holds on fresh material (+10)

## CORRECTED RESULT (2026-12-18; supersedes the readings below; see ../DEV-1-solver-ablation/ERRATUM.md)

The original run lost REI-best's stage mid-stream in 263 rows (memory bug). All arms were re-run once with the fix
(`results/dev2-corrected-K0-K2.json`, sha256 `553c1244…f5f8`); there were 0 soft errors.

**K0 + K1 + K2:**

| arm | L1 | L2 | L3 | **L1-L3** | controls |
|---|---|---|---|---|---|
| `rei:none` | 21 | 9 | 2 | 32 | 19 |
| `rei:recursive` (`fixed`) | 21 | 19 | 3 | **43** | 20 |
| `rei:libshare` | 21 | 19 | 3 | 43 | 17 |
| `rei:adaptive` | 21 | 18 | 2 | 41 | 17 |

**Decision rule, re-applied:**
1. **`fixed` stays.** `libshare` ties (no task differs). `adaptive` is −2 (0 wins, 2 losses), and its credit again
   shifted budget to deduce (final shares 0.43-0.59).
2. **The library replicates.** `rei:recursive` − `rei:none` at L2-L3 = **+11** (11 wins, 0 losses; [5, 18]; K0 +1,
   K1 +4, K2 +6). The control cost seen originally disappears with the fix (20 against 19).

The readings below are the original, bug-affected ones, kept for the record.


Run 2026-12-17 under the plan committed at `b44a1c3` (`PLAN.md`), once, 1,359 s, 5 workers, 10 s per task.
**Development only, not confirmatory.**
- Output: `results/dev2-K0-K2.json`, sha256 `2172b946…8aef`. The rows hold task ids, the solving component and
  verdicts only.

**Material.** K0-K2 in `D:/automata-eval/ab1/dev3/`, 74 tasks each, nothing dropped:

| family | source sha256 | I/O sha256 |
|---|---|---|
| K0 | `fe8dcb8b…7388` | `6af312fb…724d` |
| K1 | `fcc85446…0ed6` | `a8c5013e…1a73` |
| K2 | `851adf01…361d` | `ee453d9e…8529` |

## Hidden-valid solves (K0 + K1 + K2: L1 36, L2 60, L3 60, controls 30)

| arm | L0 | L1 | L2 | L3 | **L1-L3** | controls |
|---|---|---|---|---|---|---|
| `rei:none` | 32 | 21 | 8 | 2 | 31 | 18 |
| `rei:recursive` (`fixed`) | 32 | 21 | 18 | 2 | **41** | 15 |
| `rei:libshare` | 32 | 21 | 18 | 2 | 41 | 16 |
| `rei:adaptive` | 32 | 21 | 17 | 1 | 39 | 16 |

## Decision rule

1. **`fixed` stays REI's default policy.**
   - `libshare` ties `fixed` (0 wins, 0 losses).
   - `adaptive` is −2 (0 wins, 2 losses).
   - Neither reaches the +3 adoption bar.
2. **The library stays in the default, and the replication is stronger than DEV-1.** `rei:recursive` − `rei:none`
   at L2-L3 = **+10** (12 wins, 2 losses; bootstrap 95 % [3, 17]). By family: K0 −1, K1 +5, K2 +6. In DEV-1 on J0-J2
   it was +2.

## What the run shows (descriptive)

- **The time share is not what limits the library.**
  - Doubling bidir's share (`libshare`) changed no single task.
  - When the library helps, it helps quickly. When it does not, more time does not rescue it.
  - DEV-1's small increment on J0-J2 is therefore better explained by the overlap with REI-best's memory, and by J
    being material where memory composition already worked (conceptgraph solved 17 of `rei:none`'s 21 L2-L3 tasks
    there). On K, conceptgraph solves less, and the library's value shows.
- **Why the learned policy lost: its credit signal was wrong.**
  - Crediting a component for every task it solves rewards deduce, which solves the many easy L0/L1 tasks within
    milliseconds.
  - So `adaptive` moved budget toward deduce. Final deduce shares were 0.45, 0.59 and 0.55, while bidir's fell to
    0.25-0.34. Yet bidir with library macros is what solves L2.
  - A useful self-allocation needs *marginal* credit: what a component solved that the others would not have, per
    second spent. Counting solves is not enough. This is a design lesson for AB-3's "search that improves itself".
- **The library has a small cost off-curriculum.** Controls fall from 18 to 15 for `fixed`, and to 16 for the other
  two. With the library, unrelated tasks lose a little search time to macros. Wrong generalizations: 6 without the
  library, 7 with.
- **Where solves come from** (all levels; the 'solved via' table):
  - deduce: 53-57;
  - bidir: 13 without the library, 26-31 with it;
  - REI-best peers: 15 without the library, 4 with it.
- **L3 is still almost untouched:** 1-2 of 60 on every arm. It is the open problem. Neither more time nor the current
  library reaches four-concept compositions.
