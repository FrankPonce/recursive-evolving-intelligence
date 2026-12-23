# ADR 0003: core abstraction and learning before more language work

Date: 2026-12-17. Status: accepted (owner, in chat). Amends the "Priorities (adopted 2026-12-17)" table in
`docs/roadmap.md`.

## Context

- The adopted priority table, taken from an external advisor, put semantic grounding (A1) at P0. Three pre-registered
  A1 experiments followed.
  - A1-2's candidate expansion with a two-verifier gate is a real gain: on four independent sets, +2 to +7 correct with
    at most +1 wrong action.
  - But the grounding stack stays narrow (one calendar world) and data-starved. It also competes with LLMs on their
    home ground.
- REI's distinctive strength is its core: it induces programs from examples, verifies them, keeps them and builds on
  them. Two results show it:
  - E1: accumulation reaches deep tasks that blind search can't.
  - CA2: a library compressed from REI's own solutions solved 15 points more of an independently authored family.
- What decides whether REI is "smart" in the vision's sense is unproven:
  - whether abstractions transfer to problems written by others (Stage III; G2 did not transfer);
  - whether learning compounds over time (Stage VII; the ISO line was negative);
  - CA2 covered one family, with shared concepts, in a single learning step.
- The owner asked why we work on words rather than logic and abstractions first. The owner also stated that REI
  **must learn from interactions**: improving with use is the point.

## Decision

1. **Track A's next item is AB-1:** cumulative abstraction on independently authored task families. It comes before
   further A1 work and before A5.
2. **Learning from interaction is a core requirement, not an option.** Every mechanism REI keeps must be able to grow
   from REI's own experience, with interaction (ask, confirm, remember) as one source. For language this means the
   ask-and-remember loop (GROUND-2, PERSIST-1) comes before more one-shot grounding work. For abstraction it means
   libraries that grow round after round from REI's own solutions, as AB-1 tests.
3. **The name states the goal: Recursive Evolving Intelligence.** The owner restated it on 2026-12-17. AB-1
   operationalizes it as a recursive loop:
   1. solve with the current library;
   2. compress the solutions into new abstractions, which may be built from earlier ones;
   3. solve again with the grown library.

   AB-1 measures two things:
   - **evolving:** whether solved tasks keep rising over rounds against a no-library learner and a one-step
     (CA2-style) library;
   - **recursive:** whether later abstractions are built from earlier ones (library depth above 1), and whether the
     gain carries to families REI has never trained on.
4. **A1's current state is frozen as the language front end** (E = BABEL-X + EXPAND-strict). It is resumed after AB-1,
   starting with interaction learning (A1-4), not more offline training data.

## Consequences

- The roadmap's priority table gets a new row ordering:
  1. A0, the baseline;
  2. **AB-1, cumulative abstraction and transfer**;
  3. A1-4, interaction learning for language;
  4. A5, the runtime;
  5. A2 and A6;
  6. the rest.
- **Test material.** AB-1's task families are written blind by Sonnet subagents, the owner's preference. Authors write
  Python reference functions, not REI's DSL, so they cannot shape tasks around REI's primitives.
