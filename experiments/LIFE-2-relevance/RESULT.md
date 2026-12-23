# LIFE-2 result: relevance recovers most of the lifelong loss (+44), but not enough to pass (−8 vs fresh). Not adopted

Run 2026-12-18 under `PLAN.md` (commit `8cb6c88`), once, with 0 soft errors.
- Outputs are in `results/`: `fresh.json` (`ablate.py`: fresh `rei:named`, fresh `rei:relevant`), `life-named.json`
  and `life-relevant.json` (`run.py`; temporary lineages in `D:/automata-eval/ab1/life2/`).
- The two lifelong arms were relaunched once: the first launch never started (its folder did not exist yet), and no
  data was produced.

## L1-L3 hidden-valid solves per curriculum (in study order)

| curriculum | fresh `rei:named` | lifelong `named` | lifelong `relevant` | active / total library (relevant arm) |
|---|---|---|---|---|
| G0 (first; identical) | 33 | 33 | 33 | 30 / 30 |
| J0 | 20 | 23 | **30** | 54 / 66 |
| J1 | 37 | 10 | 23 | 61 / 102 |
| J2 | 2 | 4 | 2 | 71 / 138 |
| K0 | 15 | 1 | 9 | 54 / 157 |
| K1 | 15 | 5 | 15 | 58 / 176 |
| K2 | 13 | 7 | 15 | 77 / 205 |
| **sum, 6 later** | **102** | **50** | **94** | |

## Decision rule (PLAN.md)

1. **Transfer repaired: fails.**
   - Lifelong `relevant` − fresh `rei:named` = **−8**; the rule required ≥ −3.
   - Lifelong `relevant` − lifelong `named` = **+44**; the rule required ≥ +6, so this part passes.
   - Both were required.
2. **No harm when fresh: passes.** Fresh `rei:relevant` − `rei:named` over all 7 = 0 (1 win, 1 loss). Controls −3,
   descriptive.
3. **`relevance=True` is not made the default.** REI's living lineage keeps studying without it.

## Descriptive

- **Named abstractions make negative transfer much worse.**
  - Lifelong `named` − fresh = **−52** over the 6 later curricula. LIFE-1 found −21 with inlined entries.
  - Named entries are full operators that the enumerator expands at every level, so a 200-entry library is a
    200-operator language.
  - Per-task selection is therefore not optional for named abstractions in a lifelong setting.
- **Relevance recovers most of that loss (+44)**, and it is uneven across curricula:
  - **positive transfer on J0 (+10 over fresh)** and K2 (+2);
  - parity on K1 and J2;
  - still −14 on J1 and −6 on K0.
- **Forgetting archived between 12 and 128 entries.** The active set stayed at 54-77, against a cap of 24 offered per
  task.
- Wall time per curriculum was lower with relevance on most curricula (e.g. K0 752 s vs 958 s).

## Reading

The first heuristic (top 24 by similarity, one-step reachability, recency and use; archive after 3 unused rounds)
removes most of the harm. It does not make lifelong REI at least as good as a fresh start. As the evidence review
predicted, the selection signal is the weak link. The next design waits for ORACLE-1, which measures how much
selection and acquisition actually matter.
