# Learning-capability matrix: the forms of learning REI is meant to have (2026-12-18)

Requested by the advisor (Astra) after ORACLE-1, to keep the broader vision in view: program synthesis is REI's
laboratory and foundation, not her purpose. The categories follow the EX NIHILO / REI II discussions and are an
engineering framework, not a strict taxonomy.

Evidence labels follow `docs/methodology.md`: independent / development / untested.

| column | meaning |
|---|---|
| implemented | code exists |
| demonstrated | a recorded experiment shows the *learning*, not merely the mechanism |
| in `Rei` | active in REI's single entry point (`rei/solver.py`, `rei/life.py`) |

The higher-order structure:
- **First-order:** she learns to solve a problem.
- **Second-order:** she learns a concept for a class of problems.
- **Meta-learning:** she learns a better way to acquire concepts.
- **Recursive self-improvement:** acquired improvements improve the improvement process.

REI has evidence for the first, preliminary evidence for the second, and narrow historical evidence (PROP-1A/1B) for
the third.

## Form by form

### 1. Procedural ("knowing how")

| | |
|---|---|
| mechanisms | engine search, decompose-v1, deduce, witnesses, library, named operators |
| demonstrated | **independent:** CA2 (+9 of 60), PROP-1A (46 → 99 of 166), AB-2 loop (+31 of 160, sealed). Development: DEV-1/3 |
| in `Rei` | yes |
| gap | parameterized skills (multi-hole is dormant); adapting procedures |

### 2. Declarative / semantic ("knowing what")

| | |
|---|---|
| mechanisms | Automata CONSTELLATION typed knowledge graphs with verified paths; REI II `belief`, `concept`, `reason`, `memory` (in `lineages/rei2`) |
| demonstrated | **independent:** G4 multi-hop 282/400 vs 90 flat (the answer is verbalized by a small LM) |
| in `Rei` | **no.** Not connected to `Rei` |
| gap | facts and relations as first-class knowledge that procedures can use; belief revision inside REI's lineage |

### 3. Episodic

| | |
|---|---|
| mechanisms | lineage `episodes.jsonl` (hash-chained), `Rei.observe`, in-stream semantic memory |
| demonstrated | **no.** It is recorded, but no experiment shows episodes improving later reasoning |
| in `Rei` | records only |
| gap | learning from failures; episodes → concepts and strategies |

### 4. Abstraction / concept

| | |
|---|---|
| mechanisms | recursive library (subtree compression), named abstractions; multi-hole and scaffolding imported but dormant; Σ2/CUMULUS separate |
| demonstrated | **independent:** AB-2 recursion (86 % of round-2 entries are built on earlier ones). Development: DEV-3 (L3 +4). **ORACLE-1: acquisition is the bottleneck** (+59 with true concepts) |
| in `Rei` | yes (compression only) |
| gap | **current priority:** concept induction, parameterization, canonicalization, multiple candidate explanations |

### 5. Associative / contextual (relevance)

| | |
|---|---|
| mechanisms | MAC/FAC, concept graph, contextual grammar (G2), LIFE-2 relevance (not adopted); MBX dormant |
| demonstrated | development: G2 70 → 108 within distribution; LIFE-2 +44 of a −52 loss. Registry: similarity alone is neutral (CA1) |
| in `Rei` | MAC/FAC and concept graph yes; library relevance off |
| gap | learned applicability (contracts, per-step priors); MBX vs kNN / LinUCB baselines |

### 6. Compositional

| | |
|---|---|
| mechanisms | enumerator over named operators, deduce chains, bidirectional search |
| demonstrated | **independent:** AB-2 (L1-3 7 → 55 of 208). ORACLE-1: chains 139/167 with oracle concepts |
| in `Rei` | yes |
| gap | **non-chain composition: 3/31 even with oracles** (branching, shared intermediates, joins) |

### 7. Strategic (learning how to reason)

| | |
|---|---|
| mechanisms | portfolio and time shares, SEL-1, P1b (dormant), recognition priors |
| demonstrated | development: DEV-2 adaptive shares **negative** (solve-count credit); SEL-1 partial; P1b 47 vs 44 at small budgets |
| in `Rei` | fixed shares |
| gap | marginal credit, counterfactual ablation credit (advisor); META-1 (learned search strategies) |

### 8. Causal / counterfactual

| | |
|---|---|
| mechanisms | none in REI (COSMOS law discovery historical, RS1 failed) |
| demonstrated | untested |
| in `Rei` | no |
| gap | long term |

### 9. Metacognitive

| | |
|---|---|
| mechanisms | REI II GROUND-2 asks when unsure; EXT-2 evidence guard; confidence flags |
| demonstrated | **independent:** EXT-2 guard 35 of 37 precise. REI does not diagnose her own gaps |
| in `Rei` | no |
| gap | epistemic gap detection (expressibility vs search vs ambiguity), as ORACLE-1 does externally |

### 10. Meta-learning / recursive self-improvement

| | |
|---|---|
| mechanisms | PROP-1A/1B (COSMOS acquires witnesses that improve GENESIS); OUROBOROS (prepared, never run); procedure search (ISO line) |
| demonstrated | **independent:** PROP-1A (narrow). Negative: pilot 1, ISO-2, OURO-0 |
| in `Rei` | witnesses only (static set) |
| gap | improvements to learning machinery that measurably improve later learning |

### 11. Linguistic

| | |
|---|---|
| mechanisms | REI II parser, BABEL-X + EXPAND-strict (A1) |
| demonstrated | **independent:** A1-2 33/71 correct, 7/80 wrong |
| in `Rei` | no (separate front end) |
| gap | language grounded in REI's own concepts; other languages |

### 12. Interactive / social

| | |
|---|---|
| mechanisms | REI II LEARN-2, PERSIST-1 (on device); ADR 0003 makes learning from interaction a core requirement |
| demonstrated | engineering check only; A1-4 (ask, confirm, remember) not started |
| in `Rei` | no |
| gap | teaching and correction that update REI's lineage |

## What this says about where REI is

- **Shared state.** The program-synthesis core (forms 1, 4, 5, 6, 7) now shares one persistent state: `lineage/rei/`.
  Declarative, linguistic and interactive learning still live in REI II code that is not connected to it.
- **Representation.** The architectural goal is for these to work over the *same* persistent cognitive state.
  Experiences become episodes; episodes become concepts and skills; failures reveal gaps; gaps motivate experiments.
  New mechanisms should therefore be designed so they could serve more than one form of learning. For example:
  - a concept representation that is both executable (procedural) and describable by properties (declarative and
    contractual);
  - episodes that feed both concept induction and strategy learning.
- **Domains.** The integer-list curricula are the laboratory. Transfer to genuinely different domains (knowledge
  graphs, other symbolic domains, language) must eventually be measured.
- **Sources.** Before building any mechanism, check `imported/`, `engine/` and `lineages/rei2/` for an existing
  version. The first case is multi-hole abstractions (`imported/exnihilo-multihole`): port them, do not reinvent them.
