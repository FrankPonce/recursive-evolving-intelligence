# LIFE-1 result: negative transfer. REI's ever-growing library makes later curricula worse

Run 2026-12-18 under `PLAN.md` (commit `4041fa6`), once, with fixed code (0 soft errors).
- Lifelong arm: a temporary lineage (`D:/automata-eval/ab1/life1/rei`). Output: `results/life1.json`.
- Fresh baseline: `rei:recursive` in the corrected DEV-1/DEV-2 runs.

| curriculum (in study order) | lifelong L1-L3 | fresh L1-L3 | difference | library size after |
|---|---|---|---|---|
| G0 (first; identical by design) | 25 | 25 | 0 | 30 |
| J0 | 13 | 18 | −5 | 66 |
| J1 | 26 | 26 | 0 | 102 |
| J2 | 2 | 5 | −3 | 138 |
| K0 | 10 | 15 | −5 | 174 |
| K1 | 9 | 15 | −6 | 204 |
| K2 | 11 | 13 | −2 | 229 |

**Reading (rule fixed in PLAN.md): negative transfer.** Lifelong was below fresh in 5 of 6 later curricula, the sum
is −21, and it was above fresh in none. Most of the loss is at L2 (J0 4 vs 8, K0 3 vs 6, K1 1 vs 6). L0 and controls
barely move.

Wall time per curriculum doubled, from about 280 s to 570-630 s, because every entry is offered as a step and a macro
to every task.

**What it means for REI.** Keeping everything and offering everything is not lifelong learning. REI needs relevance
(offering a task only the entries likely to matter) and forgetting or demotion (entries that are never used). The
memory bug that confounded her first real study session (`lineage/rei/` 0001-0007) is not the explanation: the effect
holds with it fixed.
