# REI roadmap (revised 2026-12-17)

The plan follows `docs/VISION.md` section 24: **consolidate, build a reproducible baseline, then work on the most
fundamental bottlenecks**. There are two tracks:
- **Track A** (new, first priority) covers the baseline and the bottlenecks for Stages I-III.
- **Track B** is the self-improvement line (Stage VII; MIRROR / OUROBOROS provenance). It turns the external advisor's
  notes of 2026-12-16 (`docs/advisor-review.md`) into a plan, merged with EX NIHILO's plan of record (engine docs §47,
  §53, §55, §64). ISO-2 finished on 2026-12-17: no arm beat V10.

Every item that produces a result is pre-registered in `experiments/<ID>/PREREG.md` and committed before its single
reporting run; negative results are recorded in `docs/results-ledger.md`. Each item says whether it **exists** in a
source roadmap, **extends** one, or is **new**.

**Freeze rule (Track B only).** The learner used for REI-A vs REI-B is not grown before its freeze. Track A may add
components outside that frozen configuration.

**Compute rule.** Local first (20 threads, at most 5 workers). Paid compute (Verda on-demand only, never spot) needs
the owner's approval and a written cost estimate for each run. Controllers are `rei_verda_run.py` plus the deletion
watchdog. CSC needs a separate decision by the owner.

# Priorities (adopted 2026-12-17; reordered by ADR 0003 the same day: AB-1 first, and learning from interaction is a core requirement)

The priority table the owner relayed on 2026-12-17, mapped to work items. Items marked *new* have no design yet;
each gets a pre-registration before any result.

| priority | research problem | work items | state |
|---|---|---|---|
| (first) | Baseline suite | A0 | **started 2026-12-17**: `benchmarks/BASELINE.md`; B1-B3 reproduced here, B4-B8 imported, B9-B10 missing |
| P0 | Repository consolidation | this repository; `docs/inventory/SYSTEMS.md`; PROVENANCE | **done** (two inventory passes, 689 files verbatim, VISION §21 checked) |
| **next** | **Recursive cumulative abstraction and transfer** (ADR 0003) | AB-1 done; **AB-2 done** (loop confirmed on fresh families; paused at owner's request); next: AB-3, search that improves itself | AB-2 (2026-12-17): with better search, the recursive loop compounds on 4 fresh sealed families: +31 of 160 (31 wins, 0 losses), all families positive. Levels 1-3 solved went from 7 to 55 of 208. Level-1 reach alone fell short by 1 (+5, +6 required) |
| P0 | Semantic grounding | A1 (A1-1 to A1-3 done; E is the front end); A1-4, interaction learning, next after AB-1 | +2 to +7 correct over BABEL-X on four independent sets; about as helpful as NEURO-1 with a third to a sixth of its wrong actions |
| P0 | Independent cognitive runtime | A5 *(new)* | not started; Stage I |
| P1 | MAC/FAC and selective activation | A0 (retrieval baseline), A3 (port with ablation) | development evidence only (cost, not solves) |
| P1 | Verified procedural acquisition | A2 | E3a development; transfer untested |
| P1 | Compositional generalization | A6 *(new)*; GEN-1 | untested |
| P2 | Heterogeneous mechanism composition | A7 *(new)*; EX NIHILO CONSTELLATION design | design only |
| P2 | Adaptive cognitive control | A4 | LIQUID CORTEX negative; stateless baseline first |
| P3 | Cumulative abstraction discovery | Track B P3-P5 (micro-operators, meta-compression, representation lenses); CA2 line | CA2 confirmed on generator-shared concepts only |
| P3 | Metacognition | A8 *(new)*; MIRROR | not started |
| Long-term | Recursive improvement | Track B: ISO-1 (done), ISO-2 (done: no arm beats V10), language v2 before the freeze, REI-A vs REI-B | narrow corner tested; no acquired improvement shown |

A0 (the baseline suite) comes before the P0-P1 mechanism work, because every item above is judged against it.
ISO-2 was already pre-registered and paid for when these priorities arrived. It is now finished and recorded, and
Track B waits until the P0-P1 items have results.

# Track A: baseline and bottlenecks (VISION §24, Stages I-III)

## A0. Baseline suite (new)
- **What:** one reproducible harness that scores what REI can do today, per function, on frozen material with
  documented limitations:
  - **grounding:** BABEL held-out v1 by custodian reference, never copied; CLINC half B
  - **knowledge:** CONSTELLATION G4 items, if the licence allows; otherwise referenced
  - **retrieval:** the SC development tasks: MAC/FAC vs full scan vs none
  - **procedural acquisition and reuse:** E3a; CA2
  - **generalization:** EXT-1, EXT-2
  - **cost:** CPU, activations and expansions alongside every score
- **Why first:** VISION §24 requires a baseline before architectural changes, and today's numbers are scattered across
  two repositories with different harnesses.
- **Output:** `benchmarks/BASELINE.md` plus one runner per area. Imported results are reproduced where the code runs
  here (as R0 did), and are otherwise labelled imported.

## A1. Grounding of unseen language (new; Stage II bottleneck)
- **Question:** can REI map independently written requests to its own representations without an LLM in the loop?
  BABEL reached 10-22 of 71 on held-out wording; GEN-1 (custodian-held, never-coded task classes) is untested.
- **First step:** a headroom and error analysis on BABEL held-out v1 (aggregates only, custodian protocol). Then
  pre-register one grounding mechanism against the frozen baseline, scored on GEN-1 once the owner has written its
  items.
- **A1-1 done (2026-12-17):** `experiments/A1-babel-v2/RESULT.md`. BABEL-X's helpfulness gain replicated on a fresh
  set, held-out v2 (written by Sonnet): +13 correct of 71 over Y. P1 failed on its safety clause: 5 wrong actions out
  of 80 against a limit of 4. Y stays the safe baseline.
  - Next: a retrieval mechanism (26 of 71 requests get no gold candidate) plus a safety gate for X's extra actions.
  - Then held-out v3 from another vendor. Test sets are written by Sonnet subagents or other external authors, never
    by the implementer.
- **A1-2 done (2026-12-17):** `experiments/A1-2-retrieval-gate/RESULT.md`. On fresh v3, EXPAND-strict raises correct
  actions from 28 to 33 of 71 with no new wrong actions, and raises gold among candidates from 42 to 59. It is now A1's
  helpful configuration. The safe variant failed, so Y stays the safe baseline.
  - Next: cut X's own base wrong actions (7 of 80 on v3, 2 of them must-not-act) with a must-not-act detector or a
    better verifier.
  - The test sets so far are Sonnet-authored. Another vendor or a person is still the stronger test.
- **A1-3 done (2026-12-17):** `experiments/A1-3-cue-gate/RESULT.md`. More external training wording (X2) did not
  pass on fresh v4 (+1 correct, +3 required), but looked better on Gemini's v1 (28/1 against 24/4; spent). E stays.
  - E's gain over X replicates on v4 (+7 correct, +1 wrong). Across v1-v4 the gain is +2 to +7, with at most +1 wrong
    action per set.
  - **Open:**
    1. X's own wrong actions (3-7 per 80): needs a new verifier objective, not gates;
    2. other languages;
    3. non-Sonnet test sets.
  - **Next:** A5 (independent runtime) with E as its grounding front end.

## A2. Transfer of acquired procedures (extends E3a and E3b; Stage III)
- **Question:** does validated procedural recall still cut search and keep correctness on procedures and requests
  written by a different author, at 0 unsafe actions?
- **Builds on:** E3a (−44.8 %, development) and REI-PHASE2's plan B. Retrieval arms: exact, MAC/FAC and none, with
  revalidation before reuse.

## A3. Knowledge structure in REI's core (extends CONSTELLATION; Stages I-II)
- **Question:** do typed graphs with verified paths help REI's own reasoning? G4 showed they help a small LM.
- **Method:** port the store and verification into REI, then run a causal ablation (GRAVITY-style): remove the
  graph and measure the drop on held-out multi-hop items answered **without** an LM.

## A4. Control baseline (from LIQUID CORTEX's negative)
- The baseline to beat is deterministic signals plus a small stateless model. No recurrent controller enters the
  core unless LIQUID-GEN-style tests on multi-author material show an advantage.

## A5. Independent cognitive runtime (new; P0, Stage I)
- **What:** one end-to-end REI runtime with no general-purpose LLM in the loop: perceive → activate → reason →
  verify → express, with working memory and persistence. It assembles the existing parts: REI II's parser, the
  engine's kernel and search, the typed knowledge store, procedural recall, and template expression.
- **Test:** frozen structured problems answered end to end, with every LLM call counted; the target is 0. The
  problems are of the VISION §3 kind: scheduling, constraints, lookups, small planning. An LLM-agent comparator is
  reported, labelled as a comparator.

## A6. Compositional generalization (new; P1, Stage II)
- **What:** held-out splits that need **novel combinations** of known concepts and procedures: held-out families,
  not held-out instances. Built on GEN-1 (custodian-held, never-coded task classes) and EXT-style independently
  authored problems.

## A7. Heterogeneous mechanism composition (new; P2)
- **What:** a common interface for mechanisms: applicability, inputs and outputs, cost, confidence, limits (VISION §5).
  REI selects and composes exact, statistical and learned mechanisms through it. Starts from EX NIHILO's
  CONSTELLATION design (Tier I diagnostics VSA-0, DIFF-0, PROP-0).

## A8. Metacognition (new; P3)
- **What:** a self-model built from measured properties: per-mechanism success, cost and failure conditions, from
  REI's own run records. Tested by whether using it to choose strategies beats a fixed choice on held-out problems.

# Track B: self-improvement line (Long-term priority; Stage VII; advisor items)

## P0. ISO-1: iso-compute budgets and anytime AUC, with a headroom check (done)

- **Status:** exists in part, extended. Pilot 2 with fixed budgets was planned in §51-§54 and never run; §64 requires a
  headroom check before REI-A/REI-B. **New** (advisor, change 1): the budget leaves the genome (`search k share`, worst
  case share at most 1, the evaluator sets N) and fitness becomes the anytime AUC over N in {15k, 60k, 240k, 960k}.
- **Built:** `rei/isocompute.py` (ISO language v1, a wrapper over the engine's unchanged interpreter), 8 tests.
- **Pre-registered:** `experiments/ISO-1/PREREG.md`. Decisive reading R1b: does any composed procedure beat the best
  simple procedure by at least max(0.03, 2 SD) AUC on LIST2 or MIXED?
- **Next:** if yes, ISO-2 (P0b). If no, the procedure language is the bottleneck: do P2 and P3 before the freeze.
- **Result (2026-12-17, `experiments/ISO-1/RESULT.md`):** R1b holds on both materials (+0.118 LIST2, +0.126 MIXED), so
  the next step is ISO-2. The headroom is from dropping `keep 0.05` (V10 = FIXED without keep); no composition operator
  beat FIXED. ISO-2 must therefore use V10 as its baseline. R3 found no selection headroom (0.0013), which weakens P2's
  case on these families.

## P0b. ISO-2: procedure search under iso-compute (pre-registered)

- **Status:** extends §49 (pilot 1's five arms: FIXED, ANTICIPATED, RANDOM, EVOLUTION, EXPERIENCE).
- Same arms, ISO language, AUC fitness, matched *evaluation counts* rather than CPU, fresh validation split, judged on
  LIST2 held-out laws. Reading: EXPERIENCE beats RANDOM and EVOLUTION on held-out AUC beyond seed spread.
- **Pre-registered (2026-12-17):** `experiments/ISO-2/PREREG.md`. RANDOM, EVOLUTION and EXPERIENCE, 2 replicates × 30
  evaluations each, judged on the 1,502 held-out LIST2 laws. Decisive: does an arm beat V10-FIXED-NOKEEP (R1), and
  does EXPERIENCE beat both others (R2)? ANTICIPATED is dropped, since ISO-1's variants already cover it.
- **Result (2026-12-17):** see `experiments/ISO-2/RESULT.md`.
  - R1: no arm beats V10. The arms' held-out AUC leads are +0.023 to +0.033; the thresholds are 0.059-0.065, set
    mostly by V10's spread over seeds.
  - R2: no experiential advantage.
  - R5: ISO v1's searchable headroom is exhausted by dropping `keep`. Language v2 (P2/P3) comes before the freeze,
    and V10 is REI-A's fixed procedure.
  - Exploratory: the arms converged on `antiunify; search 64 1.0`, which leads V10 on all three seeds (+0.011 to
    +0.081) at about 2.5 times the CPU. Worth its own paired, many-seed pre-registration before anyone relies on it.
  - Cost: about $1.25 on Verda on-demand.

## P1. The freeze, then REI-A vs REI-B (the advisor's priority)

- **Status:** exists (§47 release criterion; §53 freeze manifest; §55 order: G3 -> Stitch -> OOPS -> eight-cell
  factorial -> freeze -> REI-A/REI-B; §64 publication threshold).
- Where §55's list stands: G3 done (uninformative, no further pre-freeze work); Stitch and OOPS in construction and the
  factorial F1 ran (F1 null on human-authored tasks); accessible attempt traces: partly built (`exnihilo/traces.py`);
  CUMULUS/Σ2 (§72-73) is new architecture started after §55 and is **in flight**. The owner decides whether Σ2 enters
  the freeze or waits for REI v2.
- **To do:** write the freeze manifest (mechanisms with versions and commits, checkpoint hash, proposal generators,
  evaluation rules, budgets) as `docs/FREEZE-MANIFEST.md`; pre-register REI-A/REI-B with ISO fitness, matched lifecycle
  compute, several generations, unfamiliar material per generation (fresh COSMOS mining and an independently authored
  family), and §64's six publication criteria. Cost it for local runs first.

## P2. Structural trace diagnostics as observables

- **Status:** extends §53 (the four observables pool, explained, gain, budget) and §55 item 5 (accessible attempt
  traces). **New** (advisor, change 2): `witness_coverage`, `residual_structure` (MDL ratio of unexplained residuals),
  `frontier_bottleneck` (depth vs breadth rejections), `hypothesis_entropy` (top-k disagreement on visible cases).
- **Before building:** check each is computable from what a run can see (no validation or held-out material, §53),
  measure its cost, and fix a test that it predicts which variant wins per task (ISO-1's R3 measures whether per-family
  selection has headroom at all; if R3 is negative, P2 waits).
- **Pre-freeze or post-freeze:** pre-freeze only if ISO-1 R2 says the language has no headroom.

## P3. Typed micro-operators instead of black-box macros

- **Status:** **new** as a procedure-language change (advisor, change 3); the parts exist as engine mechanisms: forward
  enumeration with priors (G2/G3, `guidance.py`), backward witnesses (VOID/PROP, `backward.py`), Stitch extraction,
  anti-unification over residuals (`antiunify.py`), discriminating inputs (GENESIS `experiment`, EI1; Σ2's theta
  discriminating inputs §73.2), lifted views (EVENT HORIZON).
- **Plan:** ISO language v2 exposes `enum_forward(prior)`, `backward_witness(depth)`, `lift_view(lens)`,
  `stitch_extract(source)`, `antiunify_residuals`, `propose_discriminating_input` as typed steps with shares.
  Recommendation: run REI-A/REI-B v1 on the ISO v1 language if ISO-1 shows headroom, and keep v2 for the second
  developmental experiment, so the freeze is not delayed by a redesign.

## P4. MIRROR meta-compression of successful procedures

- **Status:** extends MIRROR-0 (registered, planned: a decision rule rewritten as a bounded program) and Stitch
  (§59). **New:** run anti-unification/Stitch over the ASTs of procedures that won, and promote recurring sub-strategies
  to named macros in REI-B's grammar.
- **Depends on** REI-B producing a population of winning procedures (P1). Reading: does a promoted macro reduce the
  number of evaluations REI-B needs to reach a given AUC on unseen material?

## P5. EVENT HORIZON: representation discovery through certified lenses

- **Status:** extends EH2-A (acquisition of encoders/decoders from structural encoders; blocked on a budget design
  question since 2026-12-04), IE-0/IE-2 (signature gains, relations), REACH. **New:** score candidate lenses by
  ΔMDL of visible inputs and outputs and by invariant exposure before solving, with round-trip certification
  `from_view(to_view(x)) = x` mined by COSMOS offline (EX-0 contract).
- **Headroom is known:** oracle coordinates 114/120 vs task macros 80 (family macros 110, EH1-0), EH2-0 oracle 82 of 88
  vs raw 9. Reading: an acquired-lens arm closes a fixed share of the oracle gap against random preserving lenses at
  matched compute, on environments authored by someone else (Codex or another model).

## P6. Wake-sleep recognition for out-of-distribution transfer

- **Status:** exists in part. G3-net (a small task-conditioned network) is registered (§51.1 amendments), NX-0 is
  specified (`from-main/NEURAL_TRANSFER.md`), dreams were tested in M4A (negative under the protected portfolio).
  **New framing** (advisor, change 6): train recognition on REI's own dream tasks to map problem structure to
  primitives; judge on Rule et al. and a new independently authored family, where G2/G3 were neutral (14 vs 16).
- **Constraint (owner, 2026-12-04):** a learned recognizer is allowed if it is grown from REI's own experience, small,
  replaceable and labelled; no pretrained language model as the core.

## P7. COSMOS <-> EDEN co-evolution

- **Status:** extends EDEN (E0-a gate G1 **not passed**: part B usable in 1 of 12 worlds; redesign deferred 2026-12-05)
  and M9 (endogenous universes). **New:** COSMOS generates EDEN worlds at the edge of REI's competence (POET-style).
- **Depends on** a usable EDEN instrument (re-run E0-a with part B redesigned) and on P1. Last in order.

## Also open (from the sources; not advisor items)

- **REI II / language interface:** BABEL arm F (a small grammar-constrained generative parser) is proposed in
  `lineages/rei2/research/rei2/babel/README.md`; any claim needs held-out v2 from a new author. GEN-1 items are an
  owner action. These continue in the Automata worktree until REI has an interface to attach them to.
- **Paper 1:** draft skeleton at `docs/imported/exnihilo/from-other-branches/PAPER1_DRAFT.md` (results and discussion
  are placeholders until P1 runs).
- **EXT-2 round 2:** the rematch with a local LLM on fresh external material after the freeze (§68-§70).

## Merge items (from `docs/adr/0001-merge-lineages.md`; after P1, or in a separately labelled lineage)

- **M-1. Declarative memory with truth maintenance.** New. Port REI II's MEMORY-1 store design (typed assertions,
  revocation, dependency-aware retraction, forgetting) to Python as REI's memory of world facts; port the acceptance
  tests M01-M12 first. Retrieval rule from M4/M4b: exact and graph routes authoritative; lexical/semantic routes only
  propose, and proposals are verified against typed predicates.
- **M-2. BABEL as REI's interface.** Extends REI II's BABEL and EX NIHILO's LOGOS idea: requests compiled to typed
  goals that the organism solves. Needs BABEL held-out v2 from a new author before any claim.
- **M-3. Budget and verifier rules.** A test-only task: check that the engine's interpreter never reports an
  incomplete search as infeasible and that verifiers record actual results (REI II's VERIFY-1/META-1 rules).
