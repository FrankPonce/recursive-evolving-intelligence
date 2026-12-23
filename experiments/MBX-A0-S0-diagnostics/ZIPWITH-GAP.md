# RETRACTED as a language gap: element-wise combination of two lists IS expressible in REI (2026-12-20; LABELLED DIAGNOSTIC)

> **Correction (later the same day; supersedes this note's conclusion).**
>
> - **What exists.** REI-best's stage installs the typed row operators (`exnihilo/typed.py`). With them,
>   `e_mapn(body([u, v]), zip(a, b))` combines two lists element by element, and the engine's own docstring says so
>   ("Pairs already exist (pair, zip, typed.e_map / e_mapn over pairs)").
> - **The verification.** `verify_programs.py --check` verifies `e_mapn(add(d_head, d_last), zip(xs, reverse xs))` on
>   hidden cases.
> - **Why EXPR-1 got it wrong.** It installed only the base solver context (`language()` + `ab_ctx()`), without
>   REI-best's operators.
> - **What changes.** The 24 F tasks below are therefore **expressible in REI's current language**. Their failure is a
>   **search / composition failure** (two-branch programs combined by `e_mapn ∘ zip` are not proposed), not a language
>   gap. No zipWith addition is needed or proposed.
>
> The rest of this note is kept for the record.


**For Astra.**
- Finding: an analyst-side probe (EXPR-1) shows that 24 of the 98 F tasks no intervention solved become expressible
  only when an element-wise combinator ("zipWith") is added; development: 5 of 16.
- Implication: adding one is a **language change**. It needs its own preregistered experiment and must not be added
  quietly or folded into ACQUIRE-1.

## Evidence

- **What REI's language has.** In the solver's full context (`language()` + `ab_ctx()`), the two-list combinators are
  only:
  - `concat`;
  - `zip`, which returns a list of pairs;
  - `intersect`.

  The higher-order operators do not reach across two lists: `h_map` maps numbers to numbers, `h_filter` filters
  numbers, and `e_mapi`, `e_mapw`, `e_filteri`, `e_filterw`, `e_fix`, `e_scan2` and `e_scan2h` each work over a single
  list. So `[a + b for a, b in zip(f(xs), g(xs))]` has no counterpart in REI's language, however much it searches.
- **The probe** (`expressibility.py`, custodian run from c2f1b0f):
  - Setup: the task's own reference concepts are injected as operators, exactly as in the analyst diagnostic.
  - Exhaustive search over two spaces: chains of length ≤ 3, and two-branch terms v(B(a, b)) with arms of length ≤ 2.
    Chains are deduplicated on visible and hidden inputs together, so no hidden-valid variant is lost.
  - In REI's current language: no hidden-valid program for these 24 tasks.
  - With a probe-only zipWith in place of B: a hidden-valid program for each of them. The successful ops were add 14,
    subtract 6, max 3, min 2 and absolute difference 2.
  - All 24 have zip-shaped references with an element body (22 arithmetic).
  - Same pattern in development: 5 tasks, with min 3, max 2 and add 1.
- **Not shown:**
  - that REI would find such programs if the combinator existed. The probe proves existence, not reachability by
    search;
  - that the gain outweighs the cost: a new binary higher-order operator widens every search;
  - the remaining 26 zip-shaped F tasks that were not found. Many use integer constants, which the probe's vocabulary
    lacks.

## Why it must be its own experiment

- **It changes what REI can express, for every task, not only for knowledge acquisition.** Its effect on unrelated
  tasks (the branching cost) is the main risk and must be measured.
- **The native2 backend has to support it with exact parity.** The Rust kernel and enumerators are a parallel
  session's domain (`native/`). An operator that exists only in Python would change the accounting and determinism
  guarantees (Gate 0).
- **F informed the finding,** so F cannot evaluate it. CTX-2's sealed G families include themes where element-wise
  combination is natural (interleaving, self-combination). They must stay untouched by its design.

## Outline of a separate preregistered experiment (LANG-2, a name for discussion)

- **Change:** one REI-side binary higher-order operator, `zipwith(op, a, b)` with op from the existing number→number
  body grammar (as `h_map`'s), length = the shorter list.
  - The pinned kernel stays unchanged (REI-side installation, as the existing extras).
  - Exact native counterpart before any timed run.
- **Development screen:** fresh development streams, P (LOCAL+MEM+ACT) vs P + zipwith, same accounting and seeds.
  - Primary: hidden-valid exam solves.
  - Guard: solves on tasks with no element-wise structure (by reference audit, custodian-side), which must not fall
    by more than 1 per stream.
  - Report the change in charged units per task.
- **Confirmatory:** sealed material never used to design it, with the family rule and thresholds fixed before
  opening.
- **Relation to ACQUIRE-1:** an independent arm.
  - ACQUIRE-1 addresses the 99 knowledge-recoverable F tasks; the zipWith gap covers 24 of the 98 unresolved.
  - The two can be combined only after each is validated alone.
