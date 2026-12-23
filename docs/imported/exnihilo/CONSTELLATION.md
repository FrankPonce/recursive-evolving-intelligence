# PROJECT CONSTELLATION: heterogeneous computational substrates and their composition (design, 2026-12-02)

Proposed by Astra. This file is a specification and a set of diagnostics; nothing is implemented yet.

**Central question.** Can an intelligence composed of fundamentally different computational substrates acquire
capabilities that no single substrate could acquire as efficiently? The distinctive focus is **composition and
interoperability**, not benchmarking alternative algorithms in isolation.

| initiative | its question (boundaries kept distinct) |
|---|---|
| PULSAR | how can computation become cheaper? |
| VOID | how can unnecessary computation be eliminated? |
| EVENT HORIZON | how can problems become easier through new representations? |
| QUASAR | can discoveries in alternative computational universes transfer? |
| SPECTRUM | which heterogeneous cognitive mechanisms (and modalities) can the organism acquire? |
| **CONSTELLATION** | can fundamentally different substrates cooperate inside one developing intelligence? |
| MULTIVERSE | how do different architectures evolve? |
| OUROBOROS | can intelligence and invention recursively improve each other? |

## Order of work (Astra's Priority 0–5)

0. **Finish PULSAR first.** No substantial new experiment runs on infrastructure already shown to be acceleratable.
   Use the `reference` or `accelerated` profile once merged.
1. **Substrates, in tiers.** Prioritize by architectural relevance; no measured advantage exists yet.
   - **Tier I (now):**
     - **version-space algebra:** represent families of compatible programs collectively. This addresses the 65 %
       OE duplicates measured in OB2-0 (VOID / Genesis).
     - **propagator networks:** multidirectional relations instead of directional functions (VOID).
     - **interaction nets:** sharing and local graph reduction (PULSAR).
     - **differential computation:** update only affected state; Cosmos sleep is a known quadratic cost (PULSAR M5).
   - **Tier II:** higher-order chemical computation, reversible computation, hyperdimensional computing, cellular
     automata.
   - **Tier III,** only when a concrete bottleneck justifies it: memcomputing, reservoir, oscillator, membrane and
     analog computation.
2. **Headroom diagnostic per substrate,** before building anything. It must state:
   - the concrete Genesis or Cosmos limitation the substrate addresses
   - its unusual computational property, and whether that property survives a classical software implementation
   - construction, execution, translation and maintenance costs
   - an oracle or cheap measurement of possible gain, against a strong conventional baseline

   QUASAR Q1 is the template: MPS lost to BDD by 267–1000× on construction, and the classical baselines it built are
   now registered capabilities.
3. **Interoperability.** Extend `research/capabilities.json` and EX-0 to relational, graph-based, constraint-based
   and incremental representations, not only unary functions. Translation between substrates must preserve semantics
   and resource contracts, verified independently.
4. **Composition.**
   - Test whether combinations beat their components at matched total resources.
   - The baseline is a strong conventional hybrid system.
   - Measure task performance, acquisition cost, memory, retained competencies, compositional generalization and
     transfer.
5. **Endogenous architecture discovery.** Eventually Cosmos and Genesis decide when to build, select, combine, modify
   or replace substrates. No fixed human pipeline is prescribed.

## First diagnostic candidates (cheap, oracle first)

- **VSA-0 (version-space / e-class headroom).**
  - Re-run the OB2-0 enumeration traces, but count behaviours per *equivalence class of programs* rather than per
    program.
  - Estimate how many generated candidates a collective representation (one e-class per behaviour, with all
    syntactic variants as members) would never need to materialize.
  - Compare with OB2's unary-chain laws (~11 % of executions) and the 65 % duplicate ceiling.
  - Prior work: FlashMeta/PROSE version spaces, egg (equality saturation), Ruler.
- **DIFF-0 (differential Cosmos sleep).** Measure the share of sleep-phase work that recomputes unchanged
  structures. Coordinate with PULSAR M5 and do not duplicate it.
- **PROP-0 (propagators).** On CA2 tasks, measure how often backward constraints from the target outputs (lengths,
  element sets, kinds) could fix sub-program properties before enumeration. This is AB1's oracle restated as
  constraint propagation.

## Update after PULSAR (2026-12-02): what VSA-0 can and cannot add

**Forward collective representation is already largely in place.** Bottom-up enumeration with observational
equivalence (OE) keeps one representative per behaviour, i.e. one equivalence class per behaviour on the task's
inputs. PULSAR M1 now evaluates each new candidate from its children's cached class values. A forward e-graph or
version space built bottom-up over the same inputs would therefore evaluate the same e-nodes (op × child-class
tuples) and save little:
- It would merge only classes that are *universally* equivalent. OE already merges everything that is equivalent
  on the task inputs, which is a coarser and more aggressive merge.
- It would avoid the ~65 % duplicate executions only by predicting merges before evaluation, which is OB2's law
  route.

**The headroom that remains is goal-directed (backward).** Version-space algebra pays off in FlashMeta/PROSE through
*witness functions*: they propagate the target output backwards and restrict which children can possibly produce
it, before any forward enumeration. AB1-0's oracle (~60× fewer candidates when only solution behaviours are kept)
measures exactly that ceiling.

**So the Tier I diagnostic order becomes:**
1. **PROP-0 / witness headroom.** For each operator, ask whether a cheap inverse (witness) can derive necessary
   properties of a child from the target outputs (lengths, element multisets, kinds, value ranges). Measure on CA2
   traces what fraction of the AB1 ceiling such sound witnesses capture before execution.
2. **VSA-0, reduced to its distinctive part:** cross-task sharing of e-classes, i.e. one version space reused across
   tasks with the same inputs, versus per-task re-enumeration.
3. **DIFF-0:** as planned, coordinated with PULSAR M5.



- Paradigms are starting materials, not destinations.
- Keep a trusted, bounded, independently verifiable kernel.
- Register every mechanism, including negative ones, in `research/capabilities.json`.
- Reproduce before building.
- An adopted existing technique is integration, not a contribution.

The aspiration is ambitious and speculative: organisms whose way of reasoning emerges from their developmental
history, so that two lineages from the same seed end up reasoning differently. That is where CONSTELLATION, MULTIVERSE
and OUROBOROS converge.
