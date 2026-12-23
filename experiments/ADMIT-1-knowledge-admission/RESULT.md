# ADMIT-1 result: not adopted. Admission halves the lifelong damage; procedural memory transfers best; the activation test was degenerate

Run 2026-12-18 under `PLAN.md` (frozen at `185a7a9`), once.
- **Verda smoke test** first, with the same archive and commands at 1 s and 2 tasks per level: complete outputs,
  0 errors, $0.06.
- **Full run** on two CPU.16V.64G on-demand machines: Part 1 took 84 min on one, Part 2 took 47 min on the other.
  0 errors; both machines deleted; the watchdog confirmed.
- **Verda spend for the day: $0.82** ($434.93 → $434.11).
- **Outputs:** `results/pool.json`, `frozen.json`, `continual.json`.

## Part 2: continual learning (decision part); R0 → R1 → R2 → R3; L1-L3 hidden-valid solves

| arm | R0 | R1 | R2 | R3 | − FRESH on R1-R3 | controls (4 families) | admitted concepts at end (quarantine) |
|---|---|---|---|---|---|---|---|
| FRESH (new REI per family) | 37 | 15 | 10 | 3 | — | 15 | — |
| C-A (keep everything active, REI before ADMIT-1) | 37 | 5 | 6 | 1 | **−16** (−10, −4, −2) | 13 | library 67 |
| **C-D** (full design: admit + probation + relevant activation) | 23 | 8 | 10 | 3 | **−7** (−7, 0, 0) | 17 | 14 (39) |
| C-G (random size-matched activation) | 23 | 8 | 10 | 3 | −7 | 17 | 14 (39) |
| C-H (admission alone, all concepts active) | 23 | 8 | 10 | 3 | −7 | 17 | 14 (39) |

**Decision rule:**

| condition | result | required | outcome |
|---|---|---|---|
| (1) positive lifelong transfer | −7 | > 0 | **fails** |
| (2) better than keeping everything (C-D − C-A) | +9 | ≥ +3 | passes |
| (3) better than random activation (C-D − C-G) | 0 | ≥ +2 | **fails** |
| (4) controls | 17 | ≥ 13 | passes |

**The full design is not adopted.**

**Why C-D, C-G and C-H are identical: a design flaw in the frozen plan.** At most 14 concepts were admitted, while
the activation size was `topk` = 24. "Relevant", "random" and "all" therefore offered exactly the same concepts, and
the size-matched control was degenerate. Part 2 says **nothing** about intelligent activation; it measures admission
with probation alone. This should have been caught before freezing: the plan never checked that activation would
bind at the expected concept counts.

**What Part 2 does show:**
1. **Admission with probation roughly halves the lifelong damage of keeping everything** (−7 vs −16 against fresh;
   +9 over C-A) and protects unrelated tasks (controls 17 vs 13; fresh 15).
2. **Probation costs learning within a family.** On R0, the first family, the admit arms reach 23 against 37: new
   entries must wait for probation before they can be used, and within-family reuse is where the library helps most.
   That cost is the largest single loss in the run.
3. **The lifecycle works mechanically:** 14 concepts were promoted through demonstrated use, and 39 candidates went
   to quarantine, revivable.

## Part 1: frozen-pool diagnostic (one identical pool of 87 solved experiences from Q0-Q3, replayed chronologically; learning off)

| arm | held-in L3 (Q0-Q3) | transfer L1-L3 (R0-R3) | controls (8 families) | knowledge | reasoning s |
|---|---|---|---|---|---|
| F-A all/all | **14** | 16 | 26 | library 80 | 7,769 |
| F-B episodic only (≈ fresh) | 0 | 21 | 26 | — | 4,228 |
| **F-C procedural memory only** | 1 | **23** | **28** | memory | 4,955 |
| F-D admit (signals) | 13 | 16 | 26 | 76 concepts | 7,243 |
| F-E admit + canonicalize | 13 | 16 | 26 | 76 | 6,940 |
| F-F admit + relevant (24 of 76) | 9 | 17 | 25 | 76 | 4,452 |
| F-G admit + random (24 of 76) | 8 | 18 | 23 | 76 | 4,372 |

**Readings:**
- **Storage tier is the biggest effect.**
  - On *new* families, an active library learned elsewhere costs **5-7 solves** against no library (16-18 vs 21).
  - Keeping the same experiences as **procedural memory only** gives the **best transfer: +2 over fresh, with the best
    controls**.
  - On the *same* families' compositions (held-in L3), the active library is what helps (14 vs 0-1).
  - So an active library is valuable *in context* and harmful *out of context*. Retrieval memory transfers without
    the harm.
- **Signal-based admission barely filters.** 76 of 80 entries passed (the novelty gate is weak), so D ≈ A.
  Canonicalization changed nothing.
- **Relevant activation is no better than random of the same size.** Held-in 9 vs 8, transfer 17 vs 18. Both cut
  reasoning time by about 40 % but lose held-in compositions. The current relevance score does not identify
  applicable concepts. This agrees with the registry (CA1, SEL-0).

## Reading for the design

1. **Keep long-term knowledge as procedural memory (retrieval), not as active operators.** This is the one
   configuration with positive transfer (Part 1, F-C).
2. **Make the active library contextual:** active within the curriculum or context where it was learned, with no
   probation delay inside that context. Outside it, entries fall back to procedural memory or quarantine unless
   retrieval brings them in. This targets both of Part 2's costs: the R0 loss from probation, and the cross-family
   damage.
3. **The activation selector is not yet better than random.** Learned applicability (contracts, per-step priors;
   MBX against kNN and LinUCB later) remains open. Future plans must verify, **before freezing**, that activation
   binds at the expected concept counts.

All of this is a proposal for the next experiment; nothing is adopted.

## Dependency audit and qualifications (2026-12-18; advisor's review at `4bf94fe`)

`audit/depaudit.py` replays `results/pool.json` per arm, exactly as `run.py --part frozen` does, and counts what each
arm can actually use.
- 44 of the 87 pool programs call named library operators; there are 30 distinct names.
- Semantic memory only accepts a program it can type-check and execute, so an arm without those operators silently
  rejects such programs.

| arm | memories imported from the pool | named dependencies missing | library names | imported memories executable (all names / offered names) |
|---|---|---|---|---|
| F-A (all) | 77 | 0 | 80 | 77 / 77 |
| F-D, F-E, F-F, F-G (admit, signals) | 65 | 1 | 76 | 65 / 65 |
| **F-C (procedural only)** | **33** | **30** | 0 | 33 / 33 |
| F-B (episodic only) | 0 | — | 0 | — |

**Consequences:**
- **The arms did not receive identical usable knowledge.** F-C, the "best transfer" arm, held **33** of the pool's
  programs, against 77 for F-A. It lost every program that depended on a named operator.
- So F-C's +2 over fresh may reflect **less** memory (less interference, or only the simple programs survive), not an
  advantage of procedural memory as such. **The Part 1 reading "procedural memory transfers best" is withdrawn as a
  conclusion.** It is now a hypothesis for a dependency-complete re-test.
- The admit arms lost 12 memories against F-A, and had 1 missing dependency, because their consolidation built a
  slightly different library.

**Further qualifications:**
- **Probation** shows *use in a later solution*, not counterfactual utility: the solution might also have been found
  without the entry.
- **The Part 1 differences are small and descriptive,** on development material.
- **Dependency closure.** In these runs no admitted entry depended on a quarantined one, so closure did not undermine
  quarantine. The next design must count transitive dependencies in the working-vocabulary size, and keep
  execution-available operators separate from enumeration-available ones.
