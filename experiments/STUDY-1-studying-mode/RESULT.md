# STUDY-1 result: negative. Studying did not improve later reasoning; what it acquired slightly hurt (−3)

Run 2026-12-18 under `PLAN.md` (frozen at `8634028`; machine deviation recorded at `a963641` before the run), once.
- **Machines:** three Verda CPU.16V.64G on-demand instances, one per family, all 5 arms of a family on one machine.
  Each was deleted after its run; the watchdog confirmed.
- **Wall time:** 18, 28 and 48 minutes.
- **Verda spend:** **$0.33** ($434.93 → $434.60).
- **Errors:** 0.
- **Outputs:** `results/study1-P{0,1,2}.json`.
- **Smoke test:** the runner was smoke-tested locally only, not on Verda. The owner has since made a smoke test in the
  target environment a standing rule.

## Evaluation phase (L3 and controls at 10 s, learning off; P0 + P1 + P2: L3 59, controls 30)

| arm | L3 | controls | learn-phase solves (L0-L2) | concepts acquired (raw / wide) | library | reasoning s | studying s | queue (unresolved / supported / contested) |
|---|---|---|---|---|---|---|---|---|
| A, 10 s | **24** | 11 | 93 | 15 / 15 | 82 | 617 | 0 | — |
| B, compute-matched inline | 19 | 11 | 99 | 13 / 13 | 91 | 3,031 | 0 | — |
| C, study (deduce), learn first fit | 23 | 11 | 93 | 14 / 14 | 87 | 616 | 3,463 | 29 / 7 / 0 |
| D, study (deduce + bidir + dec1), judge, learn supported, dedupe | **21** | 11 | 93 | 15 / 15 | 86 | 619 | 3,836 | 27 / 9 / 0 |
| E, as D, nothing retained | 24 | 11 | 93 | 15 / 15 | 82 | 615 | 3,779 | 27 / 9 / 0 |

**Paired L3:**

| comparison | net | wins | losses | P0 | P1 | P2 |
|---|---|---|---|---|---|---|
| D − A | **−3** | 0 | 3 | −1 | 0 | −2 |
| D − B | +2 | 5 | 3 | | | |
| D − E | **−3** | 0 | 3 | | | |
| C − A | −1 | 0 | 1 | | | |
| D − C | −2 | 1 | 3 | | | |
| B − A | −5 | 1 | 6 | | | |

## Decision rule (frozen)

**D − A ≥ +3: fails (−3).** D − B ≥ +2 is met (+2), but D − E ≥ +2 fails (−3). **Studying mode is not adopted.**
Nothing is tuned on P0-P2.

## What the run shows (descriptive)

- **Studying acquired solutions, not concepts.**
  - Of **36** distinct queued experiences in D (40 study attempts with revisits), studying found solutions for 9
    labelled "supported". 27 remained unresolved. No hypothesis was contested. (Corrected; an earlier version said
    "63", an arithmetic error.)
  - Concept acquisition is unchanged (15 of 18 in A, D and E).
  - The studied solutions were task-specific L2 programs. Adding them to memory and the library (D) cost 3 L3 solves
    against the identical arm without retention (E = A). Crowding again, as in LIFE-1 and LIFE-2.
- **More time per task does not help either.** Compute-matched inline reasoning (B) is −5 against A: 1 win, 6
  losses, with 2 fewer concepts acquired. Longer budgets let the first-fitting program be a different, less general
  one.
- **The studying budget was mostly not the limit.** Studying used 3,463-3,836 s of the 7,200 s allowed. Families that
  REI already solves in the learning phase leave little to study (P1: 6 items). Where studying ran out of items, the
  remaining unresolved ones were beyond 3 × 40 s per strategy.
- **The machinery works:**
  - the study queue (visible cases only), epistemic labels and compute accounting all ran on remote hardware;
  - "contested" never fired, so the probe-based disagreement check is untested in practice here.

## Reading

As implemented here (revisit failed L0-L2 tasks with the screened strategies, keep supported solutions), studying
**did not** make later reasoning better. It slightly hurt, through retained task-specific solutions. The advisor's
hypothesis, "invest once, benefit repeatedly", is not supported by this design.

What a better studying design would need, given these numbers (proposals, not started):
1. **Study to extract concepts,** not to store solutions. Consolidate what was studied into abstractions (and test
   their generality on REI's own probes) before anything enters the library.
2. **Study what transfers:** select experiences whose structure recurs, not all failures.
3. **Keep retained study results out of the reasoning library unless they earn their place**, given the relevance
   problem (LIFE-2).

## Corrections and qualifications (2026-12-18; advisor's review at `a7031b7`, verified against `results/`)

1. **The denominator.** D's queue holds 36 distinct experiences (27 unresolved, 9 "supported", 0 contested), with 40
   study attempts including revisits. C: 36 (29 / 7 / 0), 39 attempts. "63" was wrong and is corrected above.
2. **"Supported" was too generous.** `study.judge` labelled a *single* fitting hypothesis "supported" when nothing
   competed with it. Each strategy returns at most one program, so "contested" could almost never fire. The absence
   of disagreement was treated as evidence. Fixed in `rei/study.py` (`tentative`, below).
3. **Arm B was not compute-matched in realized compute.** The caps matched, but total learning-phase compute was
   B 3,031 s, C 4,079 s, D 4,456 s, E 4,394 s (A 617 s). D used about 47 % more than B. The negative result against A
   stands, but STUDY-1 cannot say whether studying is more or less efficient than longer inline reasoning.
4. **Retention and consolidation are confounded.** D both retains and deduplicates; E does neither. D's −3 is not
   attributable to library crowding alone: semantic-memory interference, dedupe and their interactions are open.
5. **Limited headroom.** The baseline already acquires 15 of 18 concepts, so STUDY-1 had little room to show better
   concept acquisition.

The adoption decision (not adopted) is unchanged.
