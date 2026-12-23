# OUROBOROS introspection environment (design, 2026-12-02)

Astra's amendment: OUROBOROS must not be limited to predicting which candidates succeed from historical traces, which
was OB1's narrow form. Cosmos should observe, experiment with, and propose bounded modifications to **how Genesis
computes**:

- costs
- equivalences
- representation choices
- reusable intermediate computations
- execution schedules
- search-space structure
- mechanism composition

PULSAR makes computation faster by hand. This environment is where the organism can rediscover, modify and surpass
those optimizations. Every manual PULSAR optimization is recorded as a reference mechanism here.

## 1. The environment Cosmos sees: a "Genesis world"

A Cosmos world (`exnihilo/worlds.py` style) whose **state is a Genesis configuration** and whose **actions are bounded
mechanism edits**.

| part | content |
|---|---|
| observation | an execution profile of a fixed probe workload: candidates generated, executed and deduplicated per level; time per operator; cache hit rates; repeated sub-computations (same subtree × same inputs); OE collisions; deferral/release statistics; memory; solutions and their levels |
| configuration (state) | a JSON mechanism stack: rewrite rules (equivalences), evaluation strategy (re-run tree vs reuse children's outputs), caches, operator order and level schedule, pruning or guidance predicates, representation transforms (EH encodings), macro/library set |
| actions | add, remove or modify ONE mechanism from a typed menu, each a bounded JSON artifact (EX-0 kinds: law, predicate, strategy, representation, transformation) |
| outcome | the probe workload re-run on an isolated fork; vector of throughput, time to first valid solution, valid solves, memory, plus a semantic-equivalence verdict |

**Isolation.** Every experiment runs on a fork with its own budget. The trusted kernel is fixed: reference
interpreter, evaluator, hidden cases and budget enforcement. No host code is executed. Native or accelerated kernels
come only from PULSAR's reviewed set, never from Cosmos.

## 2. Validation ladder (EX-0)

1. **Semantic check** against the reference interpreter. Equivalence rules are exhaustive over a stated bounded domain,
   and the certificate carries its bounds. Evaluation-strategy changes must produce identical behaviour sets on the
   probe workload.
2. **Performance check** on a held-out workload (fresh concept families), with repeated paired timing. The repeated
   plain runs in OB1 show the noise is about ±1 task at 10 s.
3. **Receiver re-execution** by Genesis (EX-0 `admit`, with a receiver validator) and dependent rollback.
4. **Costs charged:** probe runs, forks, validation, and amortization over the stated deployment horizon.

## 3. First experiment (OB2-0, cheapest causal step)

Can Cosmos *rediscover* one known high-value optimization from observations alone? The likely candidate, to be
confirmed by PULSAR's profile, is reusing children's cached outputs instead of re-executing whole candidate trees,
since the bottom-up enumerator already holds every child's outputs.

- **Arms:**
  - (a) Cosmos explores the typed action menu, guided by profile observations
  - (b) random edits from the same menu, same budget
  - (c) no edits
  - (d) PULSAR's hand-made version, as the ceiling
- **Endpoint:** the speedup found per unit of exploration budget, with semantic equivalence required.
- **Next step:** if Cosmos finds the mechanism, Genesis adopts it and is measured on fresh tasks. Then the reverse
  direction: does the faster Genesis let Cosmos run more experiments per budget and find the *next* mechanism sooner?
  That is the first measurable bidirectional link.

## 4. Mechanisms already known to be candidates (seeded from our own results)

| mechanism | source | state |
|---|---|---|
| deferred frontier with exact catch-up | OB1 engine (`examples/ob1_engine.py`) | reusable component, tested; value of guidance pending corrected OB1 |
| observational equivalence (OE) | core | baseline |
| cheaper-level relocation | core + OB1 engine | baseline |
| sound pruning from solution behaviours | AB1-0 | oracle ceiling only (~60× candidates) |
| coordinate encodings at the leaves | EH1-0 | oracle; selection unsolved |
| learned value predictors | RS2-B | dev; same-generator only |
| compositional evaluation from cached child outputs (PULSAR M1) and the other PULSAR records (M2–M7) | `exnihilo/pulsar.py`, docs/PULSAR.md §4 | hand-made ceiling: enumerator ×3.4 CPU (M1 alone) to ×6.5 (M1+M2+M3+M3b), identical behaviour sets |

## 5. Prior work to reproduce before claiming anything

- **Superoptimization:** STOKE, Massalin.
- **Equality saturation:** egg.
- **Partial evaluation:** Futamura projections.
- **Learned search guidance in bottom-up synthesis:** BUSTLE (Odena et al. 2021; flagged by Codex).
- **Program-synthesis self-improvement:** DreamCoder.
- **Lineage selection by descendant productivity:** Huxley–Gödel Machine.

Rule (Astra): before building a mechanism from scratch, look for a strong existing implementation:

1. check licence, portability and cost
2. reproduce the smallest demo
3. benchmark it against the current engine
4. expose it as a replaceable mechanism

Adopting an existing mechanism is engineering integration, not a research contribution.
