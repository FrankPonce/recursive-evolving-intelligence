# GENESIS — specification draft (2026-12-01; proposals and environment specs before architecture)

Status: **specification, not implementation.** It records what Frank, Astra, Codex and Claude agreed, and what is still a
hypothesis. Evidence references point to `docs/RESULTS.md`.

## 1. Three roles
| | Question | What it is | Exists today |
|---|---|---|---|
| **Cosmos** | What can become possible? | Exploration, invention, experimental worlds, capability discovery | Yes (cosmos.py, laboratory, realdata, imagination) |
| **Genesis** | What can become thinkable? | Portable developmental cognition: learns, reasons, keeps executable mechanisms | Seeds only (memory.py store, enumerator + libraries) |
| **EX NIHILO** | Does invention improve cognition, and cognition invention? | The full loop between the two | Not yet |
Cosmos does not need Genesis to discover things. Genesis is one of the most ambitious things Cosmos could invent.

## 2. Native medium of thought
**Executable relationships between abstract structures.** A Genesis state holds executable programs and abstractions
(including ones that take other computations as arguments), relations and constraints over structures, and the
provenance and evidence for each. No tokens, no mandatory tensors. Numbers are allowed where useful; neural-like
structures are allowed *if they earn their place*; no architecture is privileged, including our own enumerator.

## 3. Interface (modality-independent)
* **Input:** structured observations: values (JSON structures), relations (`[[a, b], ...]` with a relation id), examples
  (input → output), constraints, interventions with observed effects (causal environments), and feedback.
* **Output:** executable artefacts: programs, abstractions, plans (action sequences), predictions, measurements, and
  derivations that can be checked.
* **Adapters** translate modalities into this interface. They are human-written at first; inventing adapters is a later
  research target (H24). Natural language enters only through an external adapter (an LLM may translate a question into
  relations and back), never in the native runtime. English fluency is not an early goal.

## 4. Developmental environments (procedurally generated, independently verifiable)
| Environment | Example | Concepts it should exercise |
|---|---|---|
| List functions (BIG-bench `list_functions`, 250) | "replace each element M with 2M − 10" | composition, per-element mapping, filtering, aggregation |
| Relational / deductive (CLUTRR-like, language stripped) | `taller(A,B), taller(B,C) → shortest?` | transitivity, composition of relations, hierarchy |
| Spatial (ARC-like small grids) | reflect, rotate, recolour by rule | symmetry, invariants, reversibility |
| Pattern induction (number and structure sequences) | 1, 2, 3, 4, 3, 2, 1 | recurrence, symmetry, growth |
| Constraint satisfaction (small Sudoku, graph colouring) | complete a 4×4 grid | constraints, search, consistency |
| Planning (grid worlds, state transitions) | reach a goal state with actions | sequencing, decomposition |
| Causal (interventions on hidden mechanisms; `instruments.py` lineage) | which knob changes which reading | intervention, causal structure |
Each starts tiny and is generated with known solutions and fresh held-out instances. Benchmarks later: ARC-AGI-1/2,
CLUTRR, Raven-style matrices, ARC-AGI-3 for interaction.

## 5. Key hypothesis: cross-representational concept transfer (CT1)
Can an executable relationship acquired in one representation (symmetry in sequences) make learning faster in another
(symmetry in grids, or palindromic structure in relations), **without being told the two are related**? Candidate
concepts: symmetry, transitivity, recurrence, equivalence, hierarchy, conservation, reversibility. Design: train on
domain A, test on domain B at equal budget against no experience, sham experience, and experience on an unrelated
concept; fresh private test instances; costs charged. A positive result is the evidence that would separate Genesis from a
puzzle solver.

## 6. Measured constraints so far (why the language comes first)
* LF (RESULTS): the base language expresses **6 / 250** list functions. Ten generic structure primitives (A1) raise
  that to **32 / 250**. Adding constants, arithmetic and conditionals (A2, A3) does **not** raise it further at a 10 s budget,
  because each primitive costs search depth (completed levels fall from 3 to 2).
* **Per-element (45) and conditional (41) functions stay at 0 in every substrate.** They need computations passed to other
  computations (`map`, `filter`, `fold`): higher-order abstraction is the next substrate step, followed by library
  learning to buy depth.
* Plain bottom-up enumeration is the strongest search baseline (BC); remembered abstractions gave one depth shortcut (LE).

## 7. Three kinds of progress (never conflate)
1. **We add machinery** (primitives, higher-order operators): a better human-designed architecture.
2. **Genesis learns abstractions** (libraries that make later tasks cheaper): acquired knowledge.
3. **Genesis improves how it learns** (better curricula, evaluators, construction rules): cognitive development.
Only (3) shows the intelligence's own learning machinery improving. Teaching by LLMs (demonstrations, contrastive
examples, decompositions) is allowed during development, but its contribution must be accounted for separately and
cannot be claimed as autonomous invention.

## 8. Separate scorecards (guard against becoming a puzzle solver)
* **Cognitive scorecard:** coverage and learnability per environment, marginal learning cost of the next unfamiliar
  task (H17), cross-representation transfer (CT1), state size, runtime cost.
* **Invention scorecard:** new distinctions and capabilities found without a task, representations and worlds invented,
  inventions that enable later inventions (H-3/H12), retrospective applications (realdata, imagination).
* A gain on one scorecard is never reported as progress on the other.

## 9. Order of work (gated; SI1 gates still apply)
1. Computational literacy: higher-order primitives (map/filter/fold over first-class abstractions), measured on LF coverage and
   search cost; then teaching vs self-invented curricula (SI1) on LF with fresh private tasks.
2. Non-programming environments (section 4), starting with relational/deductive and spatial.
3. CT1 cross-representational transfer.
4. Autonomous education (self-invented challenges, discriminating challenges).
5. The Cosmos–Genesis loop.
Nothing here requires natural language, neural networks or LLM inference inside the native runtime.
