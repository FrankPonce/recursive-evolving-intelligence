# CTX-1 result: the preregistered rule passes for LOCAL+MEM+ACT, but most of the gain over FRESH is shared by every lifelong arm

> **Annotation after CARRY-1 (2026-12-19; `experiments/CARRY-1-carryover/RESULT.md`).** The record and frozen rule
> below stand unchanged. Under strict per-task exams with 3 replicates, the LOCAL − FRESH carry-over does not
> reproduce: lifelong minus fresh is +0.33 (SE 1.33). This run's FRESH (18 over sessions 2-7) lies 9 below every
> corrected replicate (27-31), while LOCAL (28) is within them (28-30). The deficit sits in two FRESH jobs, S0B and S3A,
> which most likely ran slower: REI's budgets are wall-clock, and CARRY-1 measured a 1.7× session-to-session speed
> difference on this machine type with 14 workers. Comparisons against FRESH (+10, +11) are therefore not evidence of
> transfer. The lifelong-arm comparisons (P − LOCAL +1; +3 returning, +5 cold, −2 new) are single runs within that
> noise. CTX-1 gives no evidence yet for or against contextual memory; CTX-1b, with matched and measured speed, decides.

Run 2026-12-18/19 under `PLAN.md` (frozen at `132b4a7`), once.
- **Verda smoke test** first, with the same archive at 1 s and 2 tasks per level: 14 jobs, 704 attempts, 0 errors,
  0 rejections, complete outputs, $0.07.
- **Full run:** one CPU.16V.64G on-demand machine (FIN-02), 14 workers, 10 s per task, r = 4.
  - 121 min; 14 jobs; 5,392 attempts; 0 errors; 0 soft errors; 0 fuel failures.
  - The machine was deleted; the watchdog confirmed.
- **Verda spend:**
  - full run $0.43 ($434.06 → $433.63), from 23:50 on 2026-12-18 to 01:51;
  - smoke test $0.07, on 2026-12-18 ($0.89 that day in all).
- **Outputs:** `results/ctx1.json` (sha256 `df3993938be76c03…`) and `results/ctx1-verda-smoke.json`.

## Results: L1-L3 hidden-valid solves per session

Stream: S0A, S1A, S2A, **S0B**, S3A, **S1B**, **S2B** (bold = returning context).

| arm | S0A | S1A | S2A | S0B | S3A | S1B | S2B | total | − FRESH (sessions 2-7) | +/− sessions | new contexts | returning (recurrence) | cold-start recurrence | controls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FRESH | 8 | 1 | 5 | 5 | 3 | 1 | 3 | 26 | — | — | — | — | — | 21 |
| ALL | 8 | 4 | 2 | 9 | 5 | 3 | 3 | 34 | +8 | 4 / 1 | +2 | +6 | +7 | 22 |
| MEM | 8 | 2 | 3 | 8 | 3 | 2 | 2 | 28 | +2 | 3 / 2 | −1 | +3 | +4 | 23 |
| LOCAL | 8 | 2 | 6 | 8 | 8 | 1 | 3 | 36 | +10 | 4 / 0 | +7 | +3 | +4 | 22 |
| RESTORE | 8 | 1 | 6 | 8 | 8 | 1 | 4 | 36 | +10 | 4 / 0 | +6 | +4 | +7 | 22 |
| LOCAL+MEM | 8 | 1 | 6 | 8 | 8 | 1 | 3 | 35 | +9 | 3 / 0 | +6 | +3 | +4 | 21 |
| **LOCAL+MEM+ACT** (primary) | 9 | 2 | 5 | 9 | 7 | 3 | 3 | 38 | **+11** | 4 / 0 | +5 | +6 | +9 | 21 |
| LOCAL+MEM+RAND | 7 | 2 | 4 | 9 | 6 | 1 | 2 | 31 | +6 | 3 / 2 | +3 | +3 | +3 | 20 |

**How to read the columns:**
- **New contexts:** S1A, S2A, S3A.
- **Returning:** S0B, S1B, S2B, scored against a fresh REI on the identical B tasks.
- **Cold-start:** L1-L3 on returning contexts before any learning. FRESH's cold-start total is 8.

| arm | mean W_search | mean W_exec | recalled (applied directly) | solutions using an activated memory | store | rejected | reasoning s | retrieval s |
|---|---|---|---|---|---|---|---|---|
| ALL | 26.8 | 26.8 | 37 | 0 | 64 | 9 | 7189 | 27.1 |
| MEM | 0.0 | 0.0 | 37 | 0 | 59 | 7 | 5783 | 25.6 |
| LOCAL | 8.12 | 8.12 | 0 | 0 | 67 | 6 | 6450 | 4.5 |
| RESTORE | 13.38 | 13.38 | 0 | 0 | 66 | 6 | 6898 | 4.7 |
| LOCAL+MEM | 8.21 | 8.21 | 38 | 0 | 67 | 5 | 6447 | 29.6 |
| LOCAL+MEM+ACT | 9.63 | 12.66 | 38 | 49 | 66 | 9 | 6671 | 30.8 |
| LOCAL+MEM+RAND | 10.63 | 12.22 | 37 | 18 | 60 | 6 | 6953 | 27.3 |

**Rejections:** every one is "not executable in REI context": a macfac-v1 program that uses operators existing only
in macfac's own substrate. There were 0 missing dependencies and 0 fuel failures.

**Manipulation check (full run):** ACT and RAND activated different memory sets on **669 of 673** tasks.

## Decision rule (frozen)

P = LOCAL+MEM+ACT. Sums are over sessions 2-7.

| condition | result | required | outcome |
|---|---|---|---|
| (1) positive lifelong transfer: Σ(P − FRESH) | +11; 4 positive, 0 negative | > 0, more positive than negative | passes |
| (2) recurrence: Σ over S0B, S1B, S2B of (P − FRESH) | +6 | > 0 | passes |
| (3) better than keeping everything: Σ(P − ALL) | +3 (29 vs 26) | ≥ +3 | passes, **exactly at the threshold** |
| (4) controls | 21 | ≥ 19 (FRESH 21 − 2) | passes |
| attribution: Σ(P − LOCAL+MEM+RAND) | +5 (29 vs 24) | ≥ +2 for relevance to be credited | passes |

**As preregistered: LOCAL+MEM+ACT passes and is adopted for new forks.** The living lineage changes only after a
separate commit, and REI's code default is unchanged. The interpretation below limits what this pass shows, and I
recommend not changing the living lineage until the diagnostic in "Next" has run.

## Interpretation: what the pass does and does not show

**1. Most of the gain over FRESH is common to every lifelong arm.**
- LOCAL has no cross-session knowledge by design: a fresh vocabulary per session and recall limited to the current
  session. Yet it is **+10** over FRESH, against P's +11.
- On cold starts, LOCAL's vocabulary is empty and it has no access to the earlier session's memories, yet it is still
  **+4** over FRESH.
- Something outside the contextual-memory design therefore carries over in every lifelong arm. Two candidates:
  - **(a) Engine backward-witness statistics.** Their solution paths set the ordering prior of witness search. They
    accumulate in every lifelong REI, while FRESH starts each session from scratch.
  - **(b) Process warm-up.** Each lifelong arm runs in one long-lived process, while each FRESH session is a new
    process. Warmer caches mean more search within the same 10 s.
- The extra solves are spread across components: bidir +5, but also deduce and the concept graph. That suggests (b)
  plays a part, not only (a). This run cannot separate the two.
- **The FRESH comparison in conditions (1) and (2) is confounded,** and its size cannot be credited to contextual
  memory.
- **(b) measured after the run** (2026-12-19). The engine keeps process-wide caches outside REI's state: macfac
  feature vectors for the 1,887 preloaded memory variants (about 0.5 s to build) and enumerator value pools. A new
  process builds them inside its first tasks' wall-clock budgets.
  - Every `run.py` job is a new process. Lifelong arms paid this once, in S0A, which the sums exclude. FRESH paid it in
    every session, at that session's first tasks, which for returning contexts are the cold-start tasks.
  - Same 29 exam tasks, same REI state:

    | budget | live process | new process |
    |---|---|---|
    | 1 s (two repetitions) | 3-4 | 1 |
    | 10 s (one repetition) | 7 | 6 |

  - At 10 s the effect is small. It plausibly accounts for part of the cold-start gap, but not for most of LOCAL's +10,
    which leaves (a) as the main candidate.
  - `rei.solver.warm_process()` now warms every worker before timed work in `run_fast.py`.

**2. Comparing lifelong arms with each other reduces the confound but does not remove it.**
- Correction (Astra, 2026-12-19): different knowledge policies produce different successful solution paths, and therefore different witness priors.
- Witness learning can interact with the contextual architecture itself, so the arm-to-arm differences below are not clean attributions either.
- **P − LOCAL** (what persistent memory plus relevant activation adds):

  | | P − LOCAL |
  |---|---|
  | sessions 2-7 | **+1** |
  | returning contexts | **+3** |
  | cold starts | **+5** (17 vs 12) |
  | new contexts | **−2** |

- Read this way, contextual memory helps **when a context returns** (recurrence and cold start), which is what it
  was designed for. It neither helps nor clearly harms new contexts.
- The numbers are small: one run, six later sessions, and wall-clock budgets.
- **Noise floor, measured after the run** (2026-12-19, the fast-runner equivalence test):
  - setup: two identical sequential runs on tuned-on development material (G0, J0, G0 again) at **1 s** per task;
  - 4.8 % of attempts flipped between the runs;
  - arm totals differed by up to 5 (MEM 22 vs 27, RESTORE 53 vs 57), Σ|Δ| = 15 over 10 jobs.
  - The noise at 10 s is not measured. It is probably smaller, since fewer tasks sit at the edge of the budget.
  - Until it is measured, **differences of a few tasks between CTX-1 arms (P − ALL +3, P − LOCAL +1/+3/+5) are not
    distinguishable from run-to-run noise.** Condition (3) passing exactly at its threshold is the most fragile.
- **P − LOCAL+MEM** (activation added to direct recall): +2 overall, +3 recurrence, +5 cold.
  - Activated memories appear in **49** of P's solutions, against 18 for RAND.
  - Direct recall is applied equally in both (38 vs 37).
  - Without activation, memory adds nothing over LOCAL (LOCAL+MEM −1 vs LOCAL).
  - Activation is the mechanism that makes memory useful.
- **Relevant vs random activation: +5,** and 669 of 673 activated sets differed. Unlike ADMIT-1's degenerate
  control, this one bound. RAND (+6 vs FRESH) is worse than not activating at all (LOCAL +10): random memories are
  noise in the search space.
- **The identity oracle (RESTORE vs LOCAL):** 0 overall, +1 recurrence, +3 cold. Restoring a context's vocabulary
  helps the cold start a little.
- **ALL:**
  - largest search space (W_search 26.8, about 3 times P's);
  - most reasoning time;
  - worst on new contexts (+2; S2A 2 vs FRESH 5).
  - The negative transfer of keeping everything active, seen in LIFE-1, LIFE-2 and ADMIT-1, recurs. It is masked here
    by the shared carry-over.
- **MEM** (memory only, no library at all) is the weakest lifelong arm (+2). The within-context library matters.

**3. Disclosed protocol caveat, found after the run (2026-12-19).**
- During learning-off phases (cold start, L3 and controls), the engine's backward-witness statistics still updated.
  A solved exam task could reorder witness search for later tasks.
- This affects every arm the same way, FRESH included, within a session. It has been present in every earlier
  experiment.
- In lifelong arms the updates also carry into later sessions, so this is one channel of the confound in point 1.
- `Rei.exam()` now makes learning-off strict (`tests/test_solver.py::ExamTest`). Future runners use it.

## Next

1. **CARRY-1, a factorial carry-over and strategic-learning diagnostic** (Astra, 2026-12-19), before any change to
   the living lineage:
   - design: LOCAL × {cold, warm process} × {witness statistics reset, preserved across sessions};
   - strictly per-task exams;
   - state fingerprints;
   - repeated runs for the 10 s noise floor.
   - Astra's reading: the witness carry-over may be acquired strategic knowledge (learning *how* to search), not only a
     nuisance.
   - It is recorded separately. This result and its frozen rule stand as they are.
2. **If the contextual effect on returning contexts holds** (P − LOCAL > 0 on recurrence and cold start, on fresh
   material), **CTX-2:** infer context boundaries instead of being told them.
3. **Runner:** a faster runner for later experiments.
   - What it changes: learning-off phases run in parallel from snapshots, under `Rei.exam()`, with warmed workers.
   - It is adopted only after an equivalence test against sequential execution, measured against the run-to-run noise
     floor.
   - Its first version failed that test because of cold processes, which is how (b) was found.
