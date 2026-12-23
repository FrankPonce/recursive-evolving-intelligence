# OUROBOROS v0: does an acquired improvement causally enable the next one? (design draft, 2026-12-02; not frozen)

**Question (Astra).** PROP-1A established one direction on fresh generator families: Cosmos → Genesis. Witnesses
acquired by Cosmos make Genesis solve 70 % more tasks. OUROBOROS v0 asks for the other direction and the loop:
- does Genesis, *equipped with those acquired mechanisms*, make the next round of mechanism discovery better?
- do the mechanisms found that way produce a further, independently measured improvement?

**What does not count:**
- accumulation (more witnesses because more discovery ran)
- repeated search
- extra compute

The improvement must be *caused by* the earlier acquired mechanisms, shown by removing them.

## The cycle with current machinery

| step | what happens | exists |
|---|---|---|
| Cycle 1 | Cosmos discovers witnesses **W1** by plain forward enumeration (v2 archive); Genesis admits them through EX-0 | yes (PROP-1A; `exnihilo/witnesses.py`, `Genesis.admit_witness`) |
| Cycle 2 | Cosmos discovers witnesses **W2** for a *new* operator catalog **C2** (unfamiliar operators or compositions). The **synthesis engine used for discovery** is Genesis's reasoning (`Genesis.reason`, policy `bidirectional`), equipped with W1 | PROP-1B is building the transfer mechanism |
| Cycle 3 | Genesis admits W2; the gain is measured on independent tasks that need C2 operators | needs C2 tasks |

Witness discovery is itself program synthesis from examples: (y → argument) pairs. That is why a Genesis made better
by W1 can plausibly make discovery better. W1 applies whenever a witness for a C2 operator needs to invert or
decompose structures W1 already handles; for example, a C2 operator that wraps `add` or `d_cons`.

## Arms (identical starting checkpoint; matched total compute = discovery + admission + evaluation)

| arm | cycle-2 discovery engine | evaluation organism |
|---|---|---|
| **FB** (feedback) | Genesis + W1, bidirectional | Genesis + W1 + W2_FB |
| **F** (frozen cognition) | plain forward enumeration (cycle-1 machinery) | Genesis + W1 + W2_F |
| **N** (repeated acquisition, no feedback) | plain forward, with the extra compute FB spends (table building, backward search) | Genesis + W1 + W2_N |
| **R** (removal intervention) | Genesis, bidirectional, **W1 removed** (same engine, no acquired witnesses) | Genesis + W1 + W2_R |
| **S** (sham) | Genesis, bidirectional, **sham W1** (matched slots and sizes) | Genesis + W1 + W2_S |

**Every evaluation organism carries W1,** so cycle-3 differences come from the W2 sets alone. The separate direct
effect of W1 on cycle-3 tasks is reported, but it is not the endpoint.

## Endpoints (to be preregistered)
- **Primary, the loop:** cycle-3 valid solves on fresh, independent task families that use C2 operators, as
  per-family **FB − F** with a bootstrap CI.
- **Causal attribution** (all required for a positive verdict): FB − R > 0 and FB − S > 0. FB − N > 0 separates
  feedback from "more discovery".
- **Discovery-level, secondary:**
  - the number of certified W2 witnesses
  - discovery cost (candidates, CPU)
  - **dependency traces:** which W2 discoveries used a W1 witness on the derivation path. `Backward` returns witness
    ids per solution, so this is measurable directly.
- **Downstream utility per W2 witness:** `Genesis.feedback` and the utility records.

## What would count as success
A positive FB − F with FB − R and FB − S also positive. In words: discovering with acquired knowledge yields
mechanisms that make Genesis better, and the benefit disappears when that knowledge is removed or replaced by sham
knowledge.

That is the smallest credible **causal developmental feedback**: an acquired improvement that enables a subsequent
improvement. It is not yet recursive self-improvement over many cycles, and it is not invention of the deductive
architecture itself (both the forms and the engine are ours).

## Open design decisions (resolve before freezing)
1. **C2 operators.** Independently specified, not designed around W1 or around our witness forms. PROP-1B's operator
   set is the starting point. Independently authored operators are better (as with the sealed external test).
2. **How FB discovers.** Either discovery calls `Genesis.reason` directly on witness-synthesis tasks, or PROP-1B's
   mechanism, if it is more specific. Prefer the general route (`Genesis.reason`), so the feedback runs through the
   organism and not through a hand-built pipeline.
3. **Budgets.** Deterministic candidate and operation budgets for discovery. Wall-clock time for evaluation, with the
   PREREG_PROP1A machine diagnostics.
4. **Families.** CA2 seeds 1–63 are spent or development data. Cycle-3 tasks need a task generator over C2 operators,
   which is new; development seeds first, fresh seeds for the confirmation.

## Dependencies and order
- PROP-1B pilot (running in its own session): does W1 change discovery for unfamiliar operators at all? If PROP-1B
  shows no effect at the discovery level, OUROBOROS v0 has no mechanism to test. The next step would then be to
  change the coupling, for example witnesses that help *decompose* a C2 witness-synthesis task, rather than to run
  v0 anyway.
- Persistent integration: done (2026-12-02). W1 lives in Genesis's state, and witness paths are attributed.
- Sealed external PROP-1A test (its own session): independent of v0, and reported separately.
