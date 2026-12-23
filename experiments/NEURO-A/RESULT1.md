# NEURO-A screen run 1: KEEP OFF by one wrong fit (Verda Turin 16V, commit f6f491c, 2026-12-21)

Raw outputs: `results/run1/` (full), `results/run1-smoke/`. Frozen rule: PREREG.md (primary arm NA). The owner decides on
the +10 / +1 trade-off under the specialist-acceptance philosophy. Defaults are unchanged until that answer.

## Rule (work 10 s, v8, native3)
| set | B hidden-valid / wrong | NA (primary) | NAs | NAe |
|---|---|---|---|---|
| dev592 | 175 / 2 | **180** / 3 | 176 / 2 | 180 / 3 |
| dev83 | 20 / 10 | **25** / 10 | 23 / 11 | 25 / 10 |
| SM55 | 12 / 0 | 12 / 0 | 12 / 0 | 12 / 0 |
| total | 207 / 12 | **217 / 13** | 211 / 13 | 217 / 13 |

- Rule 1 (no set lower): pass. Rule 2 (strictly more solves): pass, +10.
- Rule 3 (wrong fits not above B): **fails, 13 vs 12**.
- Rule 4 (unit gate): pass. Rule 5 (determinism replicate): identical. 0 errors.
- Wall 10 s on dev83 (reported only): B 30 / 12, NA 28 / 11.

## Where the gains and losses come from (row fields)
| set, arm | wins (via) | losses | new wrong fits | wrong removed |
|---|---|---|---|---|
| dev592 NA | 6 (compose1 2, bidir 4) | 1: exhausted | 1 (bidir) | 0 |
| dev83 NA | 7 (compose1 6, bidir 1) | 2: 1 ended unexhausted, 1 wrong fit instead | 2 (bidir) | 2 |
| dev83 NAs | 4 (compose1 1, bidir 3) | 1: wrong fit instead | 1 (bidir) | 0 |
| wall dev83 NA | 3 (compose1) | 5: 3 ended unexhausted, 2 wrong fit instead | 2 (compose1 1, bidir 1) | 3 |

NAe has the same outcomes as NA on every set: every win came through stages where expand behaves like tiers.

**The new wrong fits are all bidir first fits of shallow programs that overfit the visible cases.** The cost tiers
changed which fitting program bidir meets first:
- dev592 `S2B:S2-B-L3-14`: B found nothing. NA found
  `d_cons(max(x) - max(init(init(x))), d_cons(max(x) - max(init(init(x))), [0]))` (bidir; no literal constant,
  only digit d_k0).
- dev83 `humanevalplus/HumanEval/69`: B found nothing. NA found `(2 - min(x)) - head(delta(x))` (bidir; digit d_k2).
- dev83 `mbppplus/760`: B found the correct palindrome test `equal(x, reverse(x))` (bidir). NA found
  `d_even(head(delta(x)))` first (bidir). This is also one of the two dev83 losses.

**Losses: displacement, and one truncation.**
- dev592 `S1A:S1-A-L1-12`: B solved it via conceptgraph at 99.6 % of the allowance with
  `e_scan0(d_max, h_map(add(x, x), x))`. NA exhausted the allowance. Concept-graph's own cheap tiers plus NEURO-A's
  delay pushed the program past the budget.
- dev83 `list_functions/c179`: B solved it early via compose1 (0.56 of 10 s) with
  `concat(every2(tail(nsort(x))), reverse(every2(nsort(x))))`. NA **ended unexhausted at 90 %** without a fit. The
  delayed operators lifted the program above a stage's level cap, so it became unreachable in that stage. Cost tiers
  are only "nothing removed" for stages that run without a level cap.

## Wall regression: cause and fix
Virtual seconds per wall second, from row `units` / `wall_s` at work 10 s:

| set | B | NA | NAs | NAe |
|---|---|---|---|---|
| dev592 | 10.62 | 7.67 | 7.84 | 4.39 |
| dev83 | 8.84 | 7.43 | 7.66 | 4.41 |
| SM55 | 9.39 | 8.55 | 8.79 | 4.85 |

Exhausted tasks on dev592 take 0.94 s of wall on average under B, and 1.19 s under both NA and NAs (+27 %).

- **Cause: the forced Python bidir.** NEURO-A sets `solver.BIDIR_ENUMERATOR = None` (option `bidir=True`) because
  `rei_native.Enumerator`, bidir's native forward enumerator, takes no operator costs.
- The evidence rules out the alternatives:
  - **Not the cost-tier search shape:** NAs, which restricts nothing and only reorders, slows down exactly as much
    as NA.
  - **Not REI-best native fallbacks:** native REI-best searches are unchanged (2,106 vs 2,062 on dev592; NAe, which
    forces Python REI-best, shows 0 and drops to 4.4).
  - **Not inference:** about 1 ms per task is 0.6 s over 592 tasks, against roughly 150 s of extra wall.
- Under a wall budget, bidir's 20 % share therefore enumerates fewer candidates, so wall 10 s loses tasks while work
  10 s gains them.
- **Fix (not built):** give `rei_native.Enumerator` the same `op_cost` table the native REI-best `Search` already takes
  (`configure(op_cost=...)`).
  - Python side: `rei/native_enum.py` passes `e.op_cost` and keeps the exact charges, plus a harness equivalence case
    with non-unit costs.
  - Then drop the `BIDIR_ENUMERATOR = None` patch in op_plugin.
  - Expected: wall throughput back to B's. This is the native session's area; about one Rust function's generator
    loop (`lvl - cost`) plus the binding.

## Wrong fits: options for a run 2 (not built)
- **(a) Cap tiers per stage level cap.** A delayed operator must stay reachable inside the stage's max_level; for
  example, tier costs 1 / 2 / 2, or no delay in stages whose cap is low. This addresses the c179 truncation.
- **(b) No delay in bidir.** Bidir's first fit is accepted immediately, and every new wrong fit came from it. But 5
  of NA's 13 wins also came via bidir, so this trades wins for wrong fits.
- **(c) Keep bidir's delay, add a cheap guard.** A bidir first fit whose operators are all low-probability under the
  model could be passed on to the next stage instead of accepted. This is the most targeted option, but it needs its
  own rule and generated-data calibration.

## Proposed work counter: `guide_infer` (accounting v9 migration, main session)
- **What is charged:** the counter counts multiply-adds of the guidance model, charged once per ranked task at
  ranking time, under the solve's allowance:
  `count = nnz(features) x H1 + H1_active x H2 + H2_active x n_out`, plus the feature pass's element visits
  (`sum over visible cases of len(input) + len(output)`, times 8 passes).
  - Both parts are deterministic functions of the task and the model, independent of the implementation (Python,
    numpy or native), like the existing counters.
  - At about 30k multiply-adds per task, the charge is roughly 1 ms on the reference machine, 0.01 % of a 10 s
    allowance.
- **Rate:** calibrated with WORK-1's NNLS procedure on rome-7b12 together with the other rates. Provisional:
  3.3e-8 s per count, from the laptop's 0.97 ms per task over about 30k counts.
- **Where:** `op_plugin`'s `_solve_in_mode` wrapper calls `work.active().charge('guide_infer', count)` before search,
  with `'guide_infer'` added to `COUNTERS` and `RATES` and the version bumped.
- **Byte-identical when off:** a test checks that solves without NEURO-A charge nothing.
- The same counter serves NEURO-B / NEURO-C model evaluations, with a count per scored value.
