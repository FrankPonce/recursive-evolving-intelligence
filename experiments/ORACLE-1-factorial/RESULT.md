# ORACLE-1 result: knowledge ACCESS is the bottleneck, and above all ACQUISITION

Run 2026-12-18 under `PLAN.md` (commit `9170426`), once, 10 s per task, 3 families at a time, 0 errors.
- Outputs: `results/<family>.json`, one per family, holding task ids, conditions, verdicts and shapes.
- **Deviation:** the plan said "9 families" but listed 10 (G0, J0-J2, K0-K2, M0-M2). All 10 were run and all 10 are
  reported.

## Hidden-valid solves (10 families; L2 = 200 tasks, L3 = 198 tasks, of which 167 are chains)

| condition | L2 | L3 | L3 % |
|---|---|---|---|
| A, current REI | 78 | 39 | 20 % |
| B, + true concepts (all offered) | 163 | 98 | 49 % |
| C, only her own matching entries | 90 | 37 | 19 % |
| **D, only the task's true concepts** | **185** | **142** | **72 %** |

**Gaps at L3:**
- acquisition B − A = **+59**;
- selection C − A = −2;
- interaction D − B − C + A = **+46**.

## Pre-registered reading

D = 142 of 198 = 72 %, which is ≥ 70 %, so **knowledge access is the dominant bottleneck**. With the right pieces,
REI's current search composes 3-4-concept chains within 10 s.

Since B − A (+59) > C − A (−2), the **next work is acquisition**.

## Descriptive

- **Her own library rarely holds the true concepts.**
  - Only 55 of 198 L3 tasks have every concept they use matched by one of her entries, and those are concentrated in
    G0, J1 and M1. Five families have 0.
  - So selecting among her own entries (C) cannot help. There is nothing right to select.
- **Once the knowledge is right, selection matters a lot.**
  - D − B = +44 at L3. The same true concepts, offered alone rather than among 6 concepts plus 14-30 learned entries,
    gave 44 more solves.
  - This is the interaction term, consistent with LIFE-1/LIFE-2's bloat.
- **Non-chain shapes are unsolved in every condition.** Concatenation (17), element-wise sum (9) and other (5) make
  31 L3 tasks. Even D solves 3 of them. They need a dedicated mechanism (indexed joins).
- **How D's solutions were found:** bidir (the enumerator over named operators) 105, macfac memory 35. With the right
  pieces, the plain enumerator is enough.
- **Wrong generalizations at L3:** 8 (A), 11 (B), 10 (C), 13 (D).

## What it means

REI's L3 problem is mainly that **the concepts she abstracts are not the concepts the curriculum is built from**.
- Her library entries are fragments and variants of her solutions: count × size-scored subtrees. They are not clean,
  general concepts.
- The next mechanism should improve what she abstracts and how cleanly:
  - concept identification across L1 tasks (two tasks share each concept);
  - anti-unification / parameterized entries;
  - canonicalization;
  - an expressibility audit for concepts her primitives cannot reach.
- After that: per-task selection (worth +44 once the pieces are right) and joins for non-chain shapes.

This confirms the advisor's suggestion that a cheap diagnostic would prevent optimizing the wrong component. Selection
alone, the LIFE-2 direction, could not have fixed L3.

## Review addendum (2026-12-18; advisor review at `297d2d7`, numbers re-verified from `results/`)

**Paired L3 comparisons against A:**

| comparison | wins | losses | net |
|---|---|---|---|
| B vs A | 59 | 0 | +59 |
| C vs A | 6 | 8 | −2 |
| D vs A | 108 | 5 | +103 |

D by shape: **chains 139 of 167 (83 %), non-chains 3 of 31 (10 %)**.

**Correction.** "Search is adequate" holds for sequential chains only. Branching and combining compositions
(concatenation, element-wise sum, other) are not handled even with oracle knowledge, so compositional search is
**not** solved in general.

**Limitations of this diagnostic:**
1. **Condition C keeps only the first matching entry per concept.** Alternative implementations are discarded.
2. **Matching is checked on the finite values a concept was applied to**, not semantic equivalence.
3. **The dependencies of selected entries are installed too** (`closure`), which can re-add distractors.
4. **A different decomposition** could solve a task without the author's concepts. C's −2 therefore does not prove
   that selection among existing knowledge has no headroom.
5. **L2 tasks were already met during the learning phase.**
6. **All families are development material.**
7. **B and D supply opaque single operators**, which bypasses representational limits. They are upper bounds on
   "perfect acquisition", not evidence for any learning mechanism.

**For the next work:** the evaluator's information (concept identities, L1 pairings, intermediate values, reference
code) is diagnostic only. It must never be given to the learner.
