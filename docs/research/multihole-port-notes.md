# Multi-hole abstractions: what Ex Nihilo built, what it found, and how to port it (2026-12-18)

Source: `imported/exnihilo-multihole/` (verbatim; `explore/multihole` at `8874e9a`, branched from `2928828` on
2026-12-01).

## What it is

- **Kernel changes** (the branch's own `exnihilo/cosmos.py`):
  - abstractions may take parameters: hole leaves `['hole1']`…`['hole7']`, plus an `input_kinds` arity;
  - `infer`, `execute` and `compact` bind holes to the extra call arguments;
  - a strict "expanded-redundancy" adversary.
- **`binary_templates`** ("anti-unification-lite"): for each recurring subtree q of the solution corpus, replace one
  proper subterm r (size ≤ 6) with `hole1`. A template that recurs with ≥ 2 different fillers becomes a candidate
  two-argument operator T(input, hole1).
- **`binary_sleep`:** chooses one template per sleep. The selector is affordance (new distinctions opened when the
  hole is filled), compression ((occurrences − 1) · (size − 2)), or random (an expressivity control).
- It lives in **Cosmos's discovery loop** (`step`/`sleep` over worlds), not in Genesis or `Rei`'s solver.

## What it found (its own commit message and `results/multihole-pilot-2026-12-01/analysis.json`; development, 20 seeds)

**Negative.**
- Invented two-hole abstractions did not help: interaction tasks 0 vs 0; deep panels affordance ±0, compression
  −0.25.
- Templates were "mostly pair-packaging".
- **Hand-supplied generic binary primitives helped: +1.25 [0.85, 1.65].**
- Diagnosis: "compression can only abstract what search already proposes; two-branch programs are almost never
  proposed."

This agrees with ORACLE-1: non-chain compositions are 3 of 31 solved even with oracle concepts.

## Implications for REI

1. **Port, do not reinvent.**
   - Port `binary_templates`' anti-unification and the hole semantics, with provenance.
   - REI's pinned kernel cannot take the forked `cosmos.py`.
   - A REI-side port: a parameterized named operator `d_l<hash>(list, k)` whose body is the template with its hole
     filled at call time. The kernel stays unchanged.
2. **Where parameters should help in REI** is different from the pilot's target. REI's concepts often differ only in
   constants (thresholds, offsets, moduli). One parameterized entry `filter(x > θ)` can replace several
   constant-specific entries and transfer to unseen constants. The pilot never tested this, because it targeted
   two-branch interaction.
3. **The pilot's lesson applies to non-chain shapes.** Abstraction cannot invent what search never proposes.
   Branching and joining programs need a search mechanism (indexed joins, Duet/Escher-style) or generic two-argument
   primitives *before* abstraction can compress them.
4. **The test for a port** (ABS-1, to be pre-registered):
   - concept coverage (LANG-1's `in_library`);
   - held-out semantic generalization;
   - library size;
   - downstream L2/L3 solves;
   - against simple canonicalization and compression baselines at matched compute (advisor).
