# ISO-2 pre-registration: procedure search under iso-compute

Roadmap item P0b. Written and committed before the reporting run; the runner is `run.py` in this folder, frozen at the
commit that adds this file. Label of any result: **development**, one author (PREREG section 7).

## 1. Question

ISO-1 (`experiments/ISO-1/RESULT.md`) found headroom in the ISO v1 procedure language by its pre-registered rule, but
all of it came from dropping the `keep 0.05` pruning step. V10-FIXED-NOKEEP (`antiunify; search 16 1.0`) was the best
or joint-best procedure; no composition operator improved on FIXED. ISO-2 asks:

1. **Can search over ISO v1 find a procedure that beats V10** on held-out laws, at the same compute?
2. **Does REI's experience-informed generator (EXPERIENCE) beat blind search (RANDOM) and evolution (EVOLUTION)** at a
   matched number of evaluations? Pilot 1 (engine docs section 49.1) found no experiential advantage, but its arms
   could win by searching less. ISO-2 closes that loophole.

## 2. Material and engine (unchanged from ISO-1)

- LIST2 laws from `engine/results/law-mine2-2026-12-06/LIST2.json`, split as in ISO-1: `headroom51.material` gives
  acquisition (300) and search-validation (100), seeds 5101/5102. **Held-out** is laws[400:] after the 5101 shuffle
  (1,502 laws), used only for judging.
- REI checkpoint `0011-f92431c6810001ee.json` (pilot 1's), loaded hash-verified, run inside `folds.installed()`.
- ISO v1 language and iso-compute rules from `rei/isocompute.py`, unchanged: a search step carries a share of the
  evaluator's budget N, the worst-case total share is at most 1, and fitness never prices compute.

## 3. Arms

Each arm runs **2 independent replicates** (rep 0, 1). Each replicate makes **30 evaluations**:

- **Initial six**, identical for all three arms within a replicate: V2-FIXED plus five random procedures (seeds
  6100 + 10·rep + i).
- **Then 24 procedures** from the arm's generator. Each generator has its own RNG (seed `ARM_SEED·10 + rep`), and
  already-evaluated procedures are never repeated.

The arms:

| arm | generator |
|---|---|
| RANDOM | fresh random flat procedures (1-8 steps from antiunify, search k share, residual, rescore, keep q, reset) |
| EVOLUTION | pilot 1's: tournament from the top 6, crossover (p = 0.5) then mutation (param / insert / delete / swap) |
| EXPERIENCE | pilot 1's taught generators over the top 3, using step-level yield and CPU of REI's own runs: prune (drop the costliest zero-yield step), reinvest, extend, recombine (productive steps of two), abstract (LCS of three); mutation with p = 0.25 or when none applies |

ISO adaptations, decided here before any search: shares come from the ISO grid and `keep` from pilot 1's grid
{0, 0.02, 0.05, 0.1}.
- **reinvest:** moves the most productive search one grid step up and every other search one step down; the total
  cannot exceed 1.
- **extend:** halves the most productive search's share (to the grid) and adds `residual; search k half` after it.

Step CPU is information for EXPERIENCE's generators only. It never enters fitness.

**Not an arm.** Pilot 1's ANTICIPATED arm (hand-written procedures) is replaced by ISO-1's eleven variants, which
already measured the hand-written procedures under these rules.

## 4. Fitness, selection and judging

- **Search fitness:** anytime AUC, the mean coverage of the 100 search-validation laws over budgets
  N ∈ {15k, 60k, 240k} candidates, at seed 0. The 960k budget is left out of search to cut cost; it costs about 75 %
  of a 4-budget run (ISO-1 data).
- **Each replicate's best:** the highest fitness; ties go to fewer steps, then earlier evaluation.
- **Judging:** each of the 6 bests, plus the baselines V10-FIXED-NOKEEP and V2-FIXED, is re-run at ISO-1's full grid
  N ∈ {15k, 60k, 240k, 960k} with **fresh seeds 1, 2, 3**. Each run is scored by
  - the anytime AUC on the **1,502 held-out laws** (primary), and
  - the anytime AUC on search-validation (descriptive).

  That makes 24 judge runs.
- An arm's judged score is the mean of its 6 values (2 replicates × 3 seeds); its SD over those 6 includes search
  variance. The baselines have 3 values each.
- Errors raise and are reported, not scored silently. Bound runs and work over budget are reported; none is
  expected.

## 5. Readings (computed by `summarise()` in `run.py`, exactly as written there)

- **R1 (decisive):** for each arm, judged held-out AUC minus V10's. The arm **beats V10** if the difference is at
  least max(0.03, 2 × the larger SD of the two).
- **R2 (decisive for the mechanism):** EXPERIENCE minus RANDOM and EXPERIENCE minus EVOLUTION, same threshold.
  **Experiential advantage** only if both hold.
- **R3 (descriptive):** per replicate:
  - did the search evaluate V10 itself;
  - does its best drop `keep` (no keep with q > 0);
  - at which evaluation a no-keep procedure first appeared;
  - at which evaluation the best was found.
- **R4 (descriptive):** generalization gap of each best: search fitness vs. judged validation AUC vs. judged held-out
  AUC.
- **R5 (decision):**
  - If any arm beats V10 (R1), search over ISO v1 finds something beyond the hand baseline. Proceed to the freeze
    (P1) with ISO v1; REI-B's mechanism is EXPERIENCE if R2 holds, otherwise the best arm, and that is recorded as a
    negative for experience.
  - If no arm beats V10, the searchable headroom of ISO v1 is exhausted by dropping `keep`. Design language v2
    (roadmap P2/P3) before the freeze, with V10 as REI-A's fixed procedure.

## 6. Execution and integrity

- **Order:** smoke run (scratch, outside the repository), then commit this file and the runner (the freeze). The
  reporting run follows only after the owner approves the compute.
- **Phases:** 6 search runs (one process each, sequential within a run), then 24 judge runs, then `summarise`.
  Search files are append-only and resumable: an interrupted search is resumed from its file on the same commit, and
  the generator stream is replayed deterministically. Judge runs may be split into shards (`--shard i/n`).
- **Single run.** No re-run after seeing judged results. If interrupted, the partial files are kept and completed on
  the same commit; the interruption is recorded in RESULT.md.
- **Integrity tests:** `tests/test_iso2.py` checks that every generator emits only valid ISO procedures with share at
  most 1, and that the initial six are identical across arms.

## 7. Compute estimate (from ISO-1's measured costs, not the engine's estimates)

- **Search.** A 3-budget evaluation of a 16-wide procedure costs about 300-400 CPU s on Verda's 4-vCPU machines (the
  sum of ISO-1's 15k/60k/240k rows for V2/V10). Wide procedures (k = 64) cost up to about 4 times that. Assuming an
  average of about 600 s: 30 × 6 × 600 ≈ **110,000 CPU s**. Each run is sequential, about 5 h wall, up to about 8 h
  if the search drifts toward wide procedures.
- **Judging.** 24 runs at about 1,500-2,500 CPU s for the search, plus held-out scoring of 1,502 laws at four
  budgets: about **50,000-80,000 CPU s**, roughly 2-3 h wall on 4 machines.
- **Total:** about 160,000-190,000 CPU s, close to ISO-1's 183,000. ISO-1 overran its own estimate 18-fold, so this
  estimate is checked against the smoke run's per-evaluation costs and against the first real search evaluations. If
  those run more than 2 times higher, the run is paused and the owner asked again.
- **Venue:** Verda on-demand only (owner's standing preference). Six 4-vCPU machines for search (or two 8-vCPU
  machines with three runs each), then four machines for judging. Expected cost **$4-8**. This needs the owner's OK
  before launch. Controllers: `rei_verda_run.py`, the network-tolerant copy, plus the fixed deletion watchdog
  (`D:\Repos\rei-build`), with a hard-stop time set at launch.

## 8. Disclosures (what was known before freezing)

- ISO-1's full results on LIST2, including the held-out counts of V0-V10 at 960k. V10 solved the most held-out laws
  (1,066 of 1,502 at seed 0). So the held-out set has been looked at for fixed procedures, though never used to select
  one. ISO-2 also selects only on search-validation.
- EXPERIENCE's `prune` generator removes the costliest zero-yield step. `keep` never produces a rewrite, so prune can
  drop it in one move, and ISO-1 showed that dropping it is what helps. This advantage is part of REI's taught design
  (pilot 1, unchanged in substance), not something added after ISO-1. R3 reports whether each arm found a no-keep
  procedure and when.
- The smoke run (tiny budgets 1k/4k, 8 evaluations per replicate, 150 held-out laws; scratch output) tested the code
  path only. Its numbers are not results and changed nothing in the design.
- One author (Claude) wrote the arms, the adaptations, the readings and the code.
