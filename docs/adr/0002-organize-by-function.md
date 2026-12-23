# ADR 0002: the owner's vision is canonical; REI is organized by function, not by project name

- Status: accepted, 2026-12-17
- Revises: ADR 0001. Its capability decisions stand; its framing and priorities change.

## Context

ADR 0001 merged the two lineages capability by capability. It framed REI as "the GENESIS organism plus an
interface", and it put the REI-A vs REI-B self-improvement experiment first.

On 2026-12-17 the owner provided the foundational vision (`docs/VISION.md`) and said that names such as COSMOS and
GENESIS are not essential. The vision describes REI as a cognitive architecture with these functions:
- perception
- associative activation
- working memory
- several kinds of long-term memory
- control
- several kinds of reasoning
- verification
- learning
- expression

Computational efficiency is a first-class objective in it. Its section 24 asks for consolidation, a capability and
provenance inventory, a reproducible baseline and work on the fundamental bottlenecks before major architectural
changes.

The second inventory pass (`docs/inventory/SYSTEMS.md`) found REI research the first pass had missed:
- Automata's CONSTELLATION: typed graphs, an independent transfer result (G4), procedural recall E3a
- the LIQUID CORTEX controller study (negative)
- the REI Phase II audit
- QUASAR Q1

## Decision

1. `docs/VISION.md` is the canonical vision, kept verbatim. Imported EX NIHILO vision texts are history.
2. REI is organized and reported **by function**: the areas of VISION §6, and Stages I-VII of VISION §23. Project names
   are provenance tags. No package is created for a name (VISION §25).
3. The EX NIHILO learner and lineage (`engine/`) stay the core substrate for acquisition, verification and persistence.
   They are not the whole of REI. Memory, retrieval, grounding and control are first-class areas, drawing on REI II
   and Automata's REI research.
4. Priorities follow VISION §24. Track A (baseline and bottlenecks: grounding, procedural transfer, knowledge
   structure, control baseline) comes first. The self-improvement line (Track B: ISO-1, ISO-2, freeze, REI-A vs REI-B)
   continues as one experiment among several.
5. Decisions per mechanism (port / experiment / interface / exclude) are recorded in `docs/inventory/SYSTEMS.md`
   section 2. Notable ones:
   - **port:** MAC/FAC retrieval; typed graphs with verified paths; validated procedural recall with revalidation
   - **experiment, not core:** G2, COMP-1, SC-1 chaining
   - **exclude:** QUASAR's quantum-inspired mechanisms
   - **baseline to beat:** a stateless controller, not a recurrent one (LIQUID CORTEX)

## Consequences

- STATE-OF-REI section 1 and the roadmap are rewritten by function. ADR 0001's capability table remains valid as the
  merge record.
- Historical numbers are cited only as SYSTEMS.md section 3 verified them. Two of VISION §21's figures are not
  supported as stated: MAC/FAC's 22 % CPU saving, and active semantic memory's 12-20 %.
- The next new work item is A0, the baseline suite. ISO-2 finishes and is recorded as already pre-registered.
