# CURRICULUM-1 phase 1: result (development)

**Setup.** Frozen preregistration `PREREG.md` (57cc78a; tooling c0ac7b1), run on Verda (AMD Turin, 18.7 min).
- 16 spent dev families, 8 arms, plus 16 C0 determinism replicates.
- v7 work units, native3, 10 reference s per task.
- Material hashes were committed before any result was read (main e4590f9) and are appended to PREREG §11. P0-P2 match
  the freeze record.
- Outputs: `results/phase1/` (summary.json, summary.md, run.json, material.sha256).
- Label: **development** (spent material).
- Block B has 477 tasks (P1 has 19 L3 tasks).

**Integrity: all zero.** Exam state changes, errors, over-allowance accepts, learning work above W_L, native fallbacks:
0. Determinism: 16 / 16 pairs identical. No family was excluded from any contrast. The consolidation guard
(≤ 1.25 × C0) held for every arm.

## R0: learning helps later learning (PASS)

| | C0 (easy → hard) | N (no persistent learning) | C0 − N |
|---|---|---|---|
| B-online hidden-valid (primary) | **107** / 477 | 8 / 477 | **+99** |
| B-frozen hidden-valid (secondary) | 85 / 477 | 5 / 477 | +80 |
| B second half (tasks 16-30) | 43 | 2 | +41 |

- **Family level (primary inference):**
  - 14 families positive, 2 zero, 0 negative;
  - exact paired permutation p = **6 × 10⁻⁵**;
  - bootstrap 95 % interval of the total [+60, +141];
  - the decision holds in every leave-one-family-out analysis (+82 to +99).
- R0 requires ≥ +10 and p ≤ 0.05; both are met by a wide margin.
- **Reading:** the learning phase substantially helps later learning. It holds both with learning continuing during B
  (online) and from the learning phase alone with no acquisition during B (frozen).
  - Work units per B solve: C0 3.7e12 vs N 5.7e13. C0's solves are about 15× cheaper.

## R1: order matters, in C0's favor

| arm (learning order) | B hidden-valid | X − C0 | family + / 0 / − | permutation p (X better, descriptive) | B-frozen X − C0 |
|---|---|---|---|---|---|
| **C0** easy → hard | **107** | | | | |
| C0R (C0 + retries) | 112 | +5 | 1 / 14 / 1 | 0.50 | +8 |
| C1 hard → easy | 86 | **−21** | 6 / 2 / 8 | 0.94 | −22 |
| C3 interleaved | 83 | **−24** | 1 / 5 / 10 | 0.99 | −25 |
| C2a random | 94 | −13 | 5 / 5 / 6 | 0.91 | −15 |
| C2b random | 88 | −19 | 4 / 5 / 7 | 0.93 | −20 |
| C2c random | 108 | +1 | 5 / 5 / 6 | 0.50 | −5 |

- **Random-order spread:** RS = max − min over C2a-c = 108 − 88 = **20**.
- **Frozen rule.** Phase 1 is order-insensitive only if |X − C0| ≤ max(6, RS) = 20 for every X in {C1, C3, C2a-c}, and
  C0R − C0 < +6. C1 (−21) and C3 (−24) both exceed 20, so **phase 1 is order-sensitive**. Under clause (a), "order
  matters", and phase 2 is triggered.
- **Direction.** Every alternative order does worse than or the same as easy-to-hard. No order beats C0 (family-level
  p ≥ 0.50 for every "X better than C0" contrast). Hard-first (C1) and interleaved (C3) are clearly worse:
  - C3's bootstrap interval of X − C0 is [−47, −5];
  - C1's is [−50, +2].
- **Fixed-order adoption:** neither C1 nor C3 is adopted; both are negative.
- **Retries (C0R):** +5, below the +6 of clause (c). 186 retries used the leftover learning allowance; 15 of them fit.
- **Controls** (exam): 53-59 in every arm. C0 − N = −5 and C1/C3 − C0 = +4 / +2. These are differences on
  near-unsolvable material, as expected, with no harm pattern.
- **Wrong generalizations in B:** 14-18 in every learning arm, 8 in N.
- Libraries at the end range from 357 entries (C1) to 471 (C0R).

## What this does and does not show

- **Forward transfer.** On this material, easy-to-hard is the best fixed order. Presenting hard problems first (C1) or
  interleaving levels (C3) makes REI learn later problems worse.
  - **The owner's question, "do harder problems first help?", is answered in the negative for forward transfer here.**
- **Backward transfer** (do harder experiences improve later performance on easier problems?) is **not measured**:
  these families have no disjoint easier material. It is preregistered as **CURRICULUM-1b**.
- **No general claim about ordering.** Three random orders give only a rough order-induced spread. Per PREREG §6.3, a
  general claim needs at least 20 additional seeded random orders in a separately preregistered follow-up on other
  material.
- **Concept acquisition was not measured:** no author files were staged. An empty value means "not measured", not
  zero.
- **Phase 2** (C4 adaptive by learning progress, C5 hard-then-prerequisites, both against C0) is triggered by the
  frozen R1 rule. Its draft preregistration is `PREREG-PHASE2.md` (not frozen). Phase 1 found no order better than C0,
  so phase 2 tests whether an adaptive policy can beat the strong easy-to-hard baseline, not whether ordering helps at
  all.
