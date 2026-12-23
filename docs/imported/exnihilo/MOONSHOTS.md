# Gravital research initiatives (index, 2026-12-02)

Names follow Astra's astronomical motif. Historical experiment ids stay unchanged: AB1-0 remains AB1-0, even though
ABYSS is now called VOID.

| initiative | question | state | docs / evidence |
|---|---|---|---|
| **OUROBOROS** | can Cosmos discover improvements to how Genesis computes, Genesis adopt them, and the improved Genesis help Cosmos find the next one? | **Cosmos -> Genesis direction CONFIRMED (PROP-1A-C generator families 359 -> 611 of 800; PROP-1A-EXT sealed independent family 46 -> 99 of 166); acquired witnesses are now persistent Genesis capabilities (PI-1). Next: PROP-1B (acquired witnesses in discovery) and OUROBOROS v0 (docs/OUROBOROS_V0.md: does the improved Genesis causally improve the next discoveries?).** Earlier: **OB1 (learned guidance over executed candidates) CLOSED, negative** (corrected run, 2026-12-02). **Reactivated with OB2:** Cosmos discovers computational laws (certified equivalences) that let Genesis skip candidates BEFORE execution; joint with PULSAR and VOID; OB2-0 running | docs/OUROBOROS.md, docs/OUROBOROS_ENV.md, examples/ob2_laws.py |
| **PULSAR** | how much faster can the existing machinery run without changing what it computes? | **merged into main (2026-12-02)**: profiles legacy/reference/accelerated, enumeration x4.62, Genesis wake x5.40, fixed 10 s on fresh families 61 -> 103 valid (0 lost, no extra level) | docs/PULSAR.md, RESULTS PULSAR |
| **VOID** (formerly ABYSS) | which hypothesis families need no evaluation, and what can be reached by reasoning backward? | AB1-0 oracle ceiling ~60x; PROP-0 hand-written witnesses 144 -> 173; **PROP-1A CONFIRMED twice: fresh generator families (359 -> 611 of 800) and a SEALED, independently authored family (46 -> 99 of 166; +31.6 pp/family; B+ 47, SHAM 45)**; next: EX-0 integration, PROP-1B, OUROBOROS v0, independently authored test | docs/RESULTS.md PROP-1A-C, PROP-1A |
| **EVENT HORIZON** | which representations make problems easier? | EH1-0: oracle coordinates 114/120 vs 80 as macros; selection unsolved | docs/EVENT_HORIZON.md |
| **SPECTRUM** | multimodal generation through executable generators | spec only | docs/SPECTRUM.md |
| **QUASAR** | which computational paradigm suits which problem? (computationally agnostic, not quantum-biased) | Q1 done on branch `claude/exciting-vaughan-47d7b4`: tensor-network methods lost to classical BDD/DP/SA under the protocol; the classical mechanisms are registered as capabilities | docs/QUASAR.md (branch) |
| **CONSTELLATION** | can fundamentally different computational substrates cooperate inside one developing intelligence? | designed; Tier I: version-space algebra, propagators, interaction nets, differential computation; after PULSAR integration | docs/CONSTELLATION.md |
| **EDEN** | can a persistent organism develop transferable concepts through experience (first: visual relations -> nonvisual reasoning)? | registered; design only; after PULSAR/VOID/OUROBOROS progress | docs/EDEN.md |
| **WORMHOLE** | can the organism reason sideways: transfer and blend executable structure between unrelated domains without designer-supplied correspondences? | registered; design only (WH-0 serendipity diagnostic, oracle first); after PROP-1 | docs/WORMHOLE.md |
| **MULTIVERSE** | divergent lineages selected by developmental potential | idea only | none yet |

**Priority** (Astra, 2026-12-02):

1. Immediate: OUROBOROS, PULSAR and VOID.
2. High: EVENT HORIZON and SPECTRUM.
3. Exploratory: QUASAR and MULTIVERSE.

**Principles** (Astra):

- Established techniques are starting materials, not destinations.
- Reproduce before building.
- Keep a fixed trusted execution and evaluation kernel, but no fixed cognitive architecture above it.
- Simulated quantum parallelism is not physical quantum advantage.
- Register negative outcomes as carefully as positive ones.

**Organization.** A GitHub organization (`gravital-technologies` or `gravital-labs`) is planned. See
docs/RESTRUCTURE_PLAN.md. Transfer happens only with Frank's explicit authorization, after all work is pushed and
frozen protocols are checked.
