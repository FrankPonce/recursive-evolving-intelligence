# EX NIHILO — Roadmap


> **Current priorities (2026-12-02), superseding the ordering below where they differ:**
> - **Immediate:** OUROBOROS (the organism discovers improvements to how it computes), PULSAR (make computation
>   faster, every optimization also a mechanism the organism can study), VOID (sound elimination of hypothesis
>   families).
> - **High:** EVENT HORIZON (representation selection), SPECTRUM.
> - **Exploratory:** QUASAR, MULTIVERSE.
>
> The near-term milestone is the first causal bidirectional cycle, possibly via PULSAR + OUROBOROS: Cosmos finds an
> optimization, Genesis adopts it, and the faster Genesis speeds up Cosmos's next discovery. See docs/MOONSHOTS.md
> and docs/OUROBOROS_ENV.md.

## 0. Plan of record (2026-12-01): ten developmental milestones (Astra; evidence gates, not a feature list)
Philosophy: **reproduce → integrate → generalize → automate → transcend.** Established mechanisms are welcome as
**scaffolding, not permanent architecture**. Status per hypothesis lives in `docs/STATUS.md` (generated from the registry).

**Architectural replaceability.** Only the protected kernel is fixed: execution isolation, fuel/resource limits, the
validation boundary and core semantics (`cosmos` kernel, `search`). Everything above it (inherited mechanisms such as
DreamCoder-style learning, enumeration policy, recognition, rewriting, curricula; then acquired mechanisms) must stay
eligible for evaluation, modification, recombination, replacement and autonomous discovery. No architecture (symbolic,
neural, evolutionary, relational) is privileged permanently; human-like cognition is not an objective.
**Lineage diversity (against tunnel vision).** Later, compare at matched resources: minimal Genesis (smallest seed),
established Genesis (proven library learning), hybrid Genesis (compact neural recognition allowed), alternative Genesis
(independently designed relational/constraint representations). Measure path dependence: do strong starting mechanisms
accelerate or constrain development?
**Contribution labels** (registry field `contribution`): `reproduced` (established mechanism working here), `integration`
(engineering combination), `original` (previously unknown mechanism, validated). Only `original` supports novelty claims.

| M | Milestone | Status (evidence) | Exit criteria |
|---|---|---|---|
| M1 | Functional bounded substrate | **met** (kernel, typed enumerator, fuel, semantic vs novelty pruning separated) | expand only when an experiment shows a concrete expressivity limit |
| M2 | Cumulative learning | **partly met**: CA2 dev +11.2/40 (6/6 seeds); **sealed independent confirmation +15 pp [+4, +15 of 60], 9/0** | ≥ 2 independent families; break-even after a measured number of tasks with acquisition charged; negative transfer within a preregistered tolerance (misleading tasks: 3 → 0 unprotected); provenance of every capability |
| M3 | Persistent Genesis | **first implementation** (`exnihilo/genesis.py`: learn / reason / hypotheses / experiment, save/load, state hash, tests) | reloaded checkpoint preserves behaviour, keeps learning, retains earlier competences within a measured tolerance |
| M4 | Autonomous education | next research step | self-generated curriculum (random / frontier / targeted dreaming; PowerPlay-style challenge selection) beats external and random curricula at equal total compute, unlocks previously unsolved tasks over rounds, improves on externally authored tasks, no drift to trivial challenges |
| M5 | Endogenous reasoning mechanisms | preliminary (inverse laws: DL1 not supported; racing recogniser) | Ruler-style law discovery (proven vs empirical laws) that prunes search; MS1-A/B/C: a discovered controller beats a strong hand-written adaptive scheduler by ≥ 10 % relative, interval > 0, on ≥ 2 independent families |
| M6 | Causal bidirectional exchange | initial interaction (experiment C: +6/24, classic active learning) | beneficial Cosmos→Genesis and Genesis→Cosmos transfers (≥ 10 % net each), the second enabling a further discovery, beating independent, random-exchange and shared-library controls; no LLM or manual step inside the cycle |
| M7 | Repeated cycles | unresolved | 3–5 complete cycles with cumulative gains on fresh tasks and positive end-to-end compute benefit; lineages selected by developmental productivity (Huxley–Gödel-style) compared with selection by current performance |
| M8 | Representational autonomy | unresolved (CT1 specified) | an acquired representation not supplied by us that preserves task information, cuts learning/reasoning cost, transfers to another family, net of acquisition and conversion cost |
| M9 | Endogenous universes (W1 conditions, W2 laws, W3 representations/interactions, W4 world construction) | W1–W2 partial (laboratory, derived worlds) | a generated world whose capabilities improve performance OUTSIDE it vs matched random worlds and fixed-environment exploration, across 2–3 environment families |
| M10 | Grounded open-ended invention | vision | external knowledge assimilated into verified executable structure; validated real-world inventions |

**Developmental scorecard (multidimensional; no completion percentage):** knowledge utility, learning efficiency,
cognitive efficiency, retention, transfer, inventiveness, developmental potential, autonomous education, architectural
autonomy, grounding, commercial utility. **Developmental advantage** of a mechanism a over H later episodes:
D_H(a) = sum over t of [U_t(+a) - U_t(-a)] - lambda * C_acq(a), with matched lineages (an operational measure, not a theorem).

**Precedents to reproduce selectively:** DreamCoder + Stitch (abstraction, recognition, dreaming), Ruler (rewrite-rule
inference), PowerPlay (joint problem/solver discovery), AutoML-Zero (learning algorithms as evolvable programs), AERA
(seed-based persistent organisation), Enhanced POET (environment-agent co-development), Huxley–Gödel Machine (selection
by descendants' improvement). Each is scaffolding the organism should be able to outgrow.

**Next sequence:** (1) CA2 confirmation (done); (2) dreaming vs external vs random curricula (M2–M4); (3) Genesis
consolidation (first version done; add checkpoint-retention tests); (4) PowerPlay-style challenge selection (M4);
(5) minimal Ruler-style law discovery (M5); (6) MS1-A controllers vs hand-written schedulers (M5); (7) EX-0 on
capability_io / connectors / memory (M6); (8) the two directional transfers separately (M6); (9) first controlled cycle
(candidate: Cosmos discovers search-reducing laws, Genesis learns faster and acquires a discovery-control strategy, Cosmos
imports it and finds further laws faster) (M6–M7); (10) representation and environment co-development (M8–M9).
In parallel: an assisted real-world discovery demonstration (external LLMs allowed for extraction, contributions
separated) and funding. **Rule: no large or cloud run before the harness passes deterministic correctness tests and a
small pilot shows the question is identifiable** (lesson of experiment C).
Compute: laptop for development and pilots; GitHub Actions for replications; Maritime for budgeted parallel runs once
Frank has installed and logged into its CLI; Roihu only with its project manager's approval.

---
*Sections below are earlier plans of this session, kept as history; where they conflict with section 0, section 0 holds.*

## 1. How does EX NIHILO "improve" today? (honest answer)

* **Within a run it accumulates.** The library of abstractions (sleep compression), the self-made condition sets, the
  worlds and the arm statistics grow during a run, and later trials build on earlier discoveries. This accumulation is
  exactly what beat blind search on deep tasks (+1.02 deep tasks vs random, +0.50 vs random6, 50 seeds) and what keeps
  the Heaps exponent of new distinctions at ~0.45 while blind search saturates (0.17).
* **Across runs it does not.** Every experiment calls `new_state()` and starts from an empty library: "zero to hero" each
  time. The improvements between runs so far came from *us* editing the code after reading results, not from the engine.
* The one attempt at learned cross-trial knowledge (a DreamCoder-lite operator model) failed its preregistered test.

That is the single biggest gap between the current engine and the vision. Everything below is ordered by what it unlocks.

## 2. Priority 1 — Lifelong memory and transfer (the experiment that matters most)

**Status (2026-12-01): mechanism built** in `exnihilo/memory.py`, opt-in. Tests are in `tests/test_memory.py`, and a
development pilot is in `examples/lifelong_pilot.py` (see RESULTS.md, "L-P"). Built in: multidimensional value
(exploratory / enabling / instrumental / transfer / coalition), dormancy separated from archival retention, research vs
discovery regimes, a strictly isolated memory-free control lineage, in-run memory-free arms that also hide memory-derived
abstractions and models, coalition counterfactuals vs matched random pairs, re-derivation, diversity caps, competing
selectors, sham memory, and unsafe/raw ablations. **Next: preregister and run the sealed experiment** (`PREREG_MEMORY.md`, draft).

**Original mechanism description:**
1. A persistent **memory store** of abstractions across runs: each entry keeps its program, the partitions it opened, its
   provenance (run, domain, trial), its downstream uses and its causal credit. Content-addressed (hash of the canonical
   program), so duplicates merge.
2. **Warm start**: a new run seeds its bank and library from memory, filtered by kind compatibility; retirement hides
   entries that stop opening new partitions (kept resolvable for replay).
3. **Consolidation between runs** (a "long sleep"): compress across runs, not only within one, choosing abstractions by
   the adjacent possible they open *across domains*.

**Experiment (Astra's A/B/C/D design, preregistered):** instances with 0, 10k, 100k (and 1M on a cluster) trials of prior
experience on *other* domains face the same unseen tasks with the same budget. Measures: trials and work units to solve,
deep-task success, new distinctions per work unit. Ablations: no memory; memory but no consolidation; memory with random
abstractions of equal size (sham); fixed primitives. Count the cost of acquiring experience, not only the savings.
Success = monotone improvement with experience that disappears under the sham/no-memory ablations, across ≥ 3 unrelated
domains (series, text, tables), ≥ 10 seeds, sealed task panels written before development.

## 3. Priority 2 — Causal affordance selection (the differentiator to test head-on)

Claim to test (falsifiable): *selecting discoveries for the further discoveries they causally enable produces better
cumulative capability than selecting for immediate performance or for novelty.*

EX NIHILO already uses a version of this (sleep chooses abstractions by the new partitions they open one step away), but it
has never been isolated. Design: identical engines differing only in the abstraction selector —
(A) random, (B) immediate reward, (C) behavioural novelty, (D) compression/reuse frequency (Stitch-like), (E) adjacent
possible (new partitions one step away), (F) *counterfactual* affordance: replay the next N trials with and without the
abstraction and credit the difference (the original "what becomes possible because this exists" question). Equal work
budgets, sealed panels, ≥ 50 seeds. Earlier causal-ablation attempts were confounded because removing one primitive also
removed its dependants; F must ablate one abstraction at a time with dependants re-derived.

## 4. Priority 3 — Fix the substrate so the engine can invent concepts

Lower-substrate v1 failed for two diagnosed reasons (no constants because of the self-pairing adversary; two-input
operators only received the current program in their first slot). v2 (`examples/lower_substrate_v2.py`) tests the fix.
Next: an **operator-invention** move (sleep abstractions with *two* holes, i.e. new binary operators), and constant
formation as an explicit, tested capability.

## 5. Priority 4 — Better idea representations

* Ideas at the situation level (sense → act loops; Gen 30) instead of technology pairs.
* Next: situations as typed *state transitions of a user* (before → after), learned from project text, so novelty is a new
  partition of user situations — the same native measure the engine uses for programs.
* Field corpora beyond hackathons (patents, papers, app stores, products), each with its own sealed backtest.

## 6. Priority 5 — The cognitive core ("Evolving Abstraction Model")

The long-term vision (shared with the Astra discussion): a model whose native outputs are executable abstractions, which
invents its own representations and learning mechanisms inside EX NIHILO's worlds, and improves the engine that develops
it. Related work to beat, not just cite: DreamCoder, AutoML-Zero, POET/OMNI-EPIC, AERA (Replicode), AI-generating
algorithms (Clune 2019), Gödel machines / Darwin Gödel Machine, Hyperagents (2026), AlphaEvolve. Gates, each preregistered:
transfer across unrelated domains; recursive abstraction (concepts built from concepts improve performance); self-improvement
(invented learning mechanisms beat their predecessors on unseen tasks); representational autonomy; net efficiency
(gains exceed the compute spent acquiring them). Priorities 1–3 are the first rungs of this ladder.

## 7. Applications and commercial path (assessment, not plan of record)

* **Near term, verifiable:** algorithm/mechanism discovery on problems with cheap objective evaluators (scheduling,
  compression, energy telemetry), where a customer can measure the gain without believing the philosophy.
* **Idea machine:** hackathons as public, independently judged experiments; document what the engine produced vs what
  humans/LLMs did. The confirmed evidence today is about imagining buildable, winner-associated combinations, not about
  predicting market success.
* **What makes it investable:** one of (a) a paying customer for a measured improvement, (b) the causal-affordance claim
  confirmed, (c) cross-domain transfer from lifelong memory confirmed. Research-first; publish the methodology.
* **IP hygiene:** keep this private repository as dated background IP before any collaboration; check hackathon IP rules.

## 8. Research hypotheses after lifelong memory (Astra, 2026-12-01; one at a time, each preregistered)

Rule: **do not build these at once.** Each is a falsifiable hypothesis. Each must beat the existing engine (kept as the
baseline) in its own preregistered test, with acquisition cost, negative transfer, sham controls and unseen tasks.
One confirmed improvement is worth more than twenty unvalidated mechanisms (the E3/E4 lesson).

**Architectural frame: developmental machinery vs cognitive state.** The engine (search, sleep, adversaries) *develops*;
the accumulated state (abstractions, representations, search strategies, provenance) is a portable checkpoint
(an "`.exn`" file) that can be exported to a fresh runtime, tested on unfamiliar tasks, and keep developing.
The memory store is a first, partial version: executable abstractions with provenance and value. It does not yet include
search strategies, condition sets or learned representations.
Engineering targets (proposals, not measurements): state < 10 MB, runtime < 512 MB, CPU only, no LLM calls, transfer on 3
domains, net learning-efficiency gain >= 15% after acquisition and maintenance costs.

| # | Hypothesis | Builds on | Status |
|---|---|---|---|
| H-1 | **Portable cognitive checkpoints** (abstractions + strategies + representations + provenance) give a fresh runtime a measurable net advantage on unseen tasks | memory.py | partial (abstractions only); the memory experiment tests the core |
| H-2 | **Self-expanding substrate**: inventing operator schemas (two-hole abstractions), types or construction rules makes deep or unreachable tasks cheaper than a fixed DSL | E5/E7 (reachability dominates) | not started; highest research potential |
| H-3 | **Endogenous affordance topology**: an abstraction's value V(a) = E_t[C(t given L) − C(t given L+a)] − C_acquire(a), including the abstractions it makes discoverable, predicts future discovery better than novelty or compression | causal credit, coalitions | measurable with the memory replays; not isolated |
| H-4 | **Coalitional invention**: hidden-synergy worlds where only complementary stepping stones unlock a capability; coalition credit beats single credit, novelty and compression | memory coalitions | instrumented (targeted vs random pairs); no test world yet |
| H-5 | **Discriminating worlds**: invent environments that separate abstractions that behave identically so far; better transfer than random or difficulty-ranked worlds | laboratory.py, conditions | not started |
| H-6 | **Cognitive specialization ("organs")**: reusable mechanisms that become specialised components when existing machinery is insufficient | — | not started |
| H-7 | **Invented senses**: measurements and perceptual representations invented from raw sensor data that predict outcomes beyond incumbent features (industrial wedge) | instruments.py, realdata.py | partial (E5, instruments pilots) |
| H-8 | **Cognitive compression**: rebuild the accumulated state from fewer primitives while preserving both capabilities and *future* skill-acquisition efficiency | re-derivation | not started |
| H-9 | **Controlled forgetting**: hide abstractions, force re-derivation, let originals and reconstructions compete | memory re-derivation (control lineage) | partial (re-derivation and variants recorded, not tested) |
| H-10 | **Counterfactual cognitive branching**: alternative representational/reasoning mechanisms compete at equal budget; causal downstream discovery selects | selectors compete | not started |
| H-11 | **Learned discovery guidance** (which families transfer, which experiments inform), competing with model-free search | — | only after transfer is confirmed (E3 failed) |

Prior art to beat, not just cite: AERA/Replicode (small seed, executable representations, cumulative learning), DreamCoder
and Stitch (library learning), AutoML-Zero (learning algorithms from elementary ops), POET/OMNI-EPIC (open-ended
environments), quality-diversity, meta-learning, Darwin Gödel Machine. The distinctive proposition, still unproven: *an
invention is valuable by the possibilities its existence creates, applied equally to external inventions and to the
system's own cognitive machinery*.

## 9. After the memory pilot (Astra, 2026-12-01)

**Structural scaffolding** (branch `explore/scaffolding`, `exnihilo/scaffold.py`, `PREREG_SCAFFOLD.md` draft): sham memory
helped almost as much as real memory, so test whether imported abstractions help through sampling, shortcuts,
accessibility, knowledge or valuation. The seven matched library arms include an *inert* control (same count, size and
branching factor; no new function). Possible paper: "Cognitive scaffolding without prior knowledge" (DreamCoder and Stitch
show that learned libraries help; the open question is whether *engineered* structure helps without experience, and why).

**Cheaper counterfactual credit** (first recursive-improvement target): replays were 40% of a lineage's work, yet only
30 of 377 entries were ever tested. Candidates: cheap surrogates from main-run signals, sequential testing (stop decisive
comparisons early), uncertainty-aware prioritization. Success = the same import decisions at lower cost. Later, the engine
itself searches over evaluation procedures for its own discoveries.

**Research process as selection** (Astra): independent contexts propose competing mechanisms for the same problem; a
fresh context attacks them; the strongest are implemented in separate branches at equal budgets; sealed evidence decides.
Agreement between Astra and Claude is not verification. Over time, move pieces of the research loop (choosing experiments,
then representations, then how representations are discovered) into EX NIHILO itself, one at a time and only where
experiments show it does them well. Long-term candidates: cognitive recombination (transplanting mechanisms between
independently developed states), representation competition, cognitive metabolism (explicit costs for memory, execution,
search, maintenance), endogenous intermediate objectives (judged only by external downstream evaluation), and learning
which experiment best discriminates two hypotheses.

**Validation ladder** (zero budget): automated tests → preregistrations (now also timestamped externally on OSF) →
blind evaluation by a peer with private tasks (`REPLICATION.md`, `examples/external_eval.py`) → replication of reported
results → external benchmarks → peer review (OpenReview) → independent commercial pilot. Archive result packages on Zenodo.
Before publishing implementation details, decide on IP (patent or open).

**Standing rule: no increase in architectural complexity without a demonstrated benefit.** Implementation progress is not
scientific progress. Every generation must become more capable, more efficient or more general, or else document why it failed.

## 10. Transformation-level open-endedness and Genesis (Astra, 2026-12-01)

See [OPEN_ENDEDNESS.md](OPEN_ENDEDNESS.md): an audit of every designer-fixed boundary (operators, arity/composition,
types, constants, objectives, evaluators), hypotheses H18–H24 (operator generators, type invention, constraint invention,
cross-universe translation, evaluation-instrument invention, causal capability extraction, new forms of information),
and Genesis (a portable cognitive organism developed inside Cosmos; two tracks: Cosmos asks "what can become possible?",
Genesis asks "what can become thinkable?"). Recommended first step: one small metamodel-level experiment, either two-hole
abstractions (H18-lite) or invented sub-kinds (H19-lite), not all seven hypotheses at once.
