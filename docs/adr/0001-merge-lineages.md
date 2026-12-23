# ADR 0001: REI merges the best of both lineages, capability by capability

- Status: accepted (2026-12-16)
- Context: the owner asked to "look at both and take what's good" rather than pick one engine (relayed 2026-12-16).
- Inputs: `docs/STATE-OF-REI.md` (labelled evidence), `docs/results-ledger.md`, the imported sources.

## Decision rule

For each capability, keep the component with the stronger evidence, by this order: independent result > replicated
development result > single development result > tests only > design only. Where both lineages contribute something
the other lacks, keep both and record the division of labor. The **organism** (what develops and is evaluated for
REI-A/REI-B) stays inside the EX NIHILO constraints: inspectable, executable, replaceable parts grown from its own
experience; no pretrained language model at its core (owner, 2026-12-03/04). Pretrained neural parts are allowed at
the **interface**.

## Decisions

| capability | EX NIHILO (engine/) | REI II (lineages/rei2/) | decision | evidence that decided it |
|---|---|---|---|---|
| Program synthesis, search and library learning | typed enumerator, PULSAR, G2 grammar, Stitch/OOPS, Σ2 synthesizer | PLAN-1 grammar/lexicon learner (closed vocabulary) | **EX NIHILO** | E1, CA2 independent; G2 replicated (70 -> 108); PLAN-1 development only |
| Procedure learning (REI-B's substrate), MIRROR | `procedures.py`, pilot 1, MIRROR-0 | META-1 proposal (learned metacognitive control), not built | **EX NIHILO**; META-1 recorded as a design input for P2 | pilot 1 (negative but run), R0 reproduction |
| Representation (EVENT HORIZON) | EH1-0, EH2-0 oracle ceilings, IE/REACH | concept hierarchy (CONCEPT, development) | **EX NIHILO** | oracle headroom measured; acquisition unsolved in both |
| Backward reasoning, witness synthesis (VOID, PROP) | PROP-0/1A, SHARE-0, GenericBackward | none | **EX NIHILO** | PROP-1A independent (46 -> 99 of 166) |
| Experiment choice, hypothesis discrimination | GENESIS `experiment`, EI1, Σ2 theta discriminating inputs | REASON-1 (induction, counterfactual), BELIEF-2 clarifying questions | **both**: EX NIHILO's inside the organism; REI II's belief and clarification policies for the interface | all development; REI II counterfactual result holds by construction |
| Declarative memory and truth maintenance | `memory.py`, `semantic_memory.py` (program knowledge; L1/L2 development, M2 below bar) | MEMORY-1 store: typed assertions, revocation, dependency-aware retraction, forgetting, durable jobs; M4/M4b retrieval benchmark | **both**: EX NIHILO for acquired programs; **REI II's MEMORY-1 design for facts about the world** (EDEN observations, user facts). Rule adopted: exact and graph routes are authoritative; lexical/semantic routes may only propose candidates that are verified against typed predicates | M4: only exact and graph routes had zero false links and abstained correctly; semantic recall fell 0.93 -> 0.35 from 1k to 100k (development, frozen harness) |
| Planning and verification | trusted kernel, fuel limits, validation boundary, EX-0 re-execution and rollback, strict-v1 | VERIFY-1 independent verifier, META-1 shared WorkBudget, bounded MoveSolver | **EX NIHILO's kernel is authoritative**; REI II's rules adopted: a verifier records its actual result; incomplete is never reported as infeasible; one budget enforced with fake-clock tests. The calendar planner itself is product-domain and stays reference | kernel: 425 tests; REI II: domain tests (376) and TRANSFER-3b (unverified reuse shipped 94/400 wrong) |
| Persistence | lineage: write-once, hash-verified checkpoints, provenance, partition guards (GP1, development) | PERSIST-1: on-device Room store, exact snapshot/restore, forget (passed on a phone) | **both**: lineage is the canonical store; PERSIST-1 is the pattern for a device deployment adapter later | GP1 portable 7-29 KB checkpoints; PERSIST-1 device check |
| Language interface | LOGOS proposal only | parser (CLINC half B 74/83, 2 wrong), BABEL 0-4, NEURO-1 | **REI II** | the only independent results on understanding requests; BABEL-4 X 22/71 correct with 3/80 wrong on Gemini-written held-out |
| Learned grounding (neural) | none in the core (by decision) | MiniLM encoder, fine-tuned verifier | **REI II, interface only**; never inside the organism | owner's constraint; BABEL evidence |
| Evaluation harness and methodology | pre-registration, sealed families with hashes, isolated evaluators, adversaries, headroom checks, frozen runners | custodian protocol (aggregates and opaque ids only), author separation, Wilson intervals, GEN-1 runner | **both**, merged in `docs/methodology.md` | BABEL's 3x dev overstatement (custodian protocol caught it); EX NIHILO's retracted pilots (sealed tests caught them) |
| Assistant features (opportunities, calendar, campus) | none | product code | **excluded** (product) | n/a |

## Consequences

- The engine stays `engine/` (verbatim); REI II stays `lineages/rei2/` (verbatim). Merged work happens in `rei/` as new
  code that cites both.
- New roadmap items created by this ADR (`docs/roadmap.md`, "Merge items"): M-1 a Python port of MEMORY-1's
  truth-maintenance store as REI's declarative memory (with its acceptance tests M01-M12 ported first); M-2 the
  BABEL interface attached to the organism through typed goals (after P1); M-3 REI II's budget/verifier rules checked
  against the engine's interpreter (a test-only task).
- No merge item enters the pre-freeze architecture: the freeze (P1) is about the learning machinery. Memory and
  interface merges change what REI can perceive and store, so they would confound REI-A vs REI-B; they come after it
  or in a separately labelled lineage.
