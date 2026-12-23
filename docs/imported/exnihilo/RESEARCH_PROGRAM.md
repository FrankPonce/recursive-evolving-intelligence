# EX NIHILO research programme (2026-12-01; consolidation of Astra's direction, mapped to existing evidence)

**Positioning.** An independent computational-invention research lab with an explicit commercialisation programme: a
technology venture whose advantage is meant to come from original research. The aim is to find **one genuinely new
principle of computational development**, not to assemble fifty established techniques. Borrow established machinery
(enumeration, library learning, evolutionary search, constraint solving) freely; claim novelty only for demonstrated
mechanisms.

**Overarching question.** Can computational systems autonomously expand the practical space of their own future
discoveries through acquiring and causally valuing executable abstractions?

**Current status of every hypothesis: `docs/STATUS.md` (generated from `research/hypotheses.json`). Structure: `docs/STRUCTURE.md`.**

**Where this fits.** Canonical documents (audit 2026-12-01; no duplicates created): vision `VISION_V5.md` + `docs/GENESIS.md`
§1; this programme; `docs/ROADMAP.md` (order of work); scorecards in GENESIS.md §8, COSMOS.md §2, EX_NIHILO_LOOP.md §1;
`docs/RESULTS.md` (evidence incl. negatives); `docs/FUNDING.md` (product angles, programmes, deadlines);
`docs/CONTRIBUTIONS.md` (human and AI contribution ledger). Tracks: `docs/GENESIS.md`, `docs/COSMOS.md`, `docs/EX_NIHILO_LOOP.md`.

## 1. Five pillars and where every hypothesis lives
| Pillar | Question | Hypotheses / experiments (ids preserved) | Evidence so far |
|---|---|---|---|
| I Genesis: developmental intelligence | Can a compact system acquire increasingly powerful, transferable reasoning mechanisms? | L1, L2, S1, LA1, C1, C2 (credit), BC1, BC2, LE1, SI1, H28 (v1 done, v2 next), CT1, logic curriculum | L1/L2 dev-positive; S1 no; C1 refuted; BC1 refuted; LE1 weak; H28-v1 floor effect |
| II Cosmos: open-ended invention | Does purpose-free exploration produce capabilities with value before their use is known? | E1, E2, E5, HD1 (+ retrospective objectives), instruments, transplantation, retrospective applications | E1/E2/E5 confirmed (E1 vs random only); HD1 not supported (enumeration wins); experiment C +6/24 |
| III Endogenous representation | Can the system invent vocabularies, types and construction mechanisms that improve its own future capability? | H18, H18b, H19, LF1, HO1, adjacent-possible sleep, library learning | H18 no; LF1/HO1 show the language is the bottleneck (gains = our design, not learning) |
| IV Co-development (EX NIHILO loop) | Do inventions improve cognition and vice versa? | EX-0 protocol, EX1 (A–F), gates G1–G2, C1–C2, I1–I2 | no gate met; EX-0 can start |
| V Real-world knowledge assimilation | Can external knowledge become executable, verified structure that improves learning? | perception layer, mathematics (Lean Mathlib as candidate), teacher withdrawal, real-world challenge pilots | not started (E5 and realdata are the only real-data evidence) |

Engineering prerequisites (not contributions): closures, indices, checkpoints, caches, higher-order operators, numeric sort
(found by Opus in H28), incremental sleep corpus.

## 2. The seven research questions (Astra), with the precise open mechanism
| RQ | Question | Closest prior art | Open mechanism / falsifier | Pillar |
|---|---|---|---|---|
| RQ1 | Representations that evolve toward discoverability | DreamCoder, Stitch, babble, E5/LF here | the engine changes its own vocabulary and then solves *unseen* families faster at equal compute (all costs charged) | III |
| RQ2 | Purpose-free accumulation of technological option value | Arthur & Polak 2006, Lenski et al. 2003, novelty search, Evolvability Search 2016 | HD1 + retrospective objectives beat random, novelty, compression and enumeration archives | II |
| RQ3 | Self-invented challenges make better learners | PowerPlay, POET, OMNI, automatic curricula | SI1: affordance-based challenge selection beats random/external/difficulty curricula on transfer | I |
| RQ4 | Is useful knowledge collective? | library learning, Shapley-style attribution, CF-R/LA here | V(A∪B|L) > V(A|L)+V(B|L) at library level; a selector exploiting it beats independent selection | I/III |
| RQ5 | Concept transfer without shared representation | analogy, transfer learning | CT1 with adapters that do not encode the correspondence | I |
| RQ6 | Cross-architecture bootstrapping from frontier models | distillation (different: weights), H28 here | teacher-supplied executable knowledge that the learner then extends without the teacher (H28-v2) | I/V |
| RQ7 | Self-improving cognition–invention loop | Gödel-machine family (HGM), AlphaEvolve (LLM-guided evolution) | EX1 E > A, D in both directions; synergy beyond B+C | IV |

**Formal direction (RQ4/RQ2).** Developmental utility of a group A given library L on task distribution D:
V(A|L) = E_t[C(t,L) − C(t,L∪A)] − C_acq(A), with C under a fixed cap and a defined treatment of unsolved tasks;
complementarity if V(A∪B|L) > V(A|L) + V(B|L). Deeper: does adding A change the *rate* at which later useful libraries are
found? The mathematics is not new; the contribution would be a tractable estimator and evidence of when it works. Measured
so far: adding entries can make V negative through branching cost (H28-v1, HD1 retrospective smoke tests, A2 vs A1).

## 3. Two operating modes, one archive
**Directed invention** (a company challenge or research question; validated against incumbents) and **open-ended
invention** (capabilities before applications) feed the same persistent invention archive (EX-0 format). Real-world
pilots must be compared with an ordinary LLM research/coding agent with identical tools and compute, or our engine's
contribution is unknown.

## 4. Perception and knowledge assimilation (pillar V; proposal)
Browsing and learning are separate: external information → extraction (definitions, equations, algorithms) → executable
formalisation → independent verification (execution, counterexamples, proof checking) → Genesis/Cosmos. Retrieved content
is **untrusted data, never instructions to the engine**; an isolated research browser with read-only permissions (no
credentials, purchases, personal data or external actions). External LLMs may translate in the product; their
contributions are measured separately; the native cognitive runtime stays free of mandatory LLM inference. Formal
mathematics (Lean Mathlib) is a candidate educational substrate; respect each resource's licence and access terms.

## 5. Using frontier models beyond implementation (proposals)
1. **Progressive teacher withdrawal:** hand curricula, representations, mechanisms and hypotheses from Astra/Opus to
   Genesis/Cosmos step by step; measure what remains possible as assistance is removed.
2. **Architecture competition** after H28: independently designed compact architectures (functional, relational, graph,
   constraint, generative, hybrid) under matched resources.
3. **Developmental universe design** by isolated models; later, Cosmos-generated universes replace them.
4. **Blind interpretation:** isolated reviewers get raw evidence and protocols without the narrative or preferred
   hypotheses (the `--context blind` and sandbox machinery already exists).
5. **Independent human review/reproduction** (REPLICATION.md): agreement between AIs is not independence.

## 6. Commercial maturity (separate from scientific claims)
V1 Discover (directed discovery for a company challenge; may use LLMs; Cosmos as discovery component) → V2 Invent
(cumulative archive, retrospective applications) → V3 Genesis (compact offline adaptive deployments, if the learning
research succeeds) → V4 the full loop (long-term ambition). Competition at V1 includes AlphaEvolve-style systems; the
intended differentiation is persistent accumulation of executable capabilities with demonstrated improvement across
unrelated projects, which is not yet shown. Research findings, commercial IP and customer data are kept separate.

## 7. Priorities (Astra, 2026-12-01)
1 H28-v1 done → H28-v2; 2 HD1; 3 common substrate; 4 EX-0; 5 minimal web research adapter; 6 real-world challenge pilot;
7 mathematical knowledge assimilation; 8 directional transfers and EX1. In parallel: funding (EF 2026-12-14, Astera
2027-01-07; Emergent Ventures written by Frank only) and independent researcher outreach.

Nothing here claims commercial viability, broad intelligence, metamodel transformation or recursive improvement.

## 8. Backlog after CA1/CA2 (Astra, 2026-12-01) and the agreed order
Principle (Astra): *as Genesis develops, its intelligence should increasingly consist of mechanisms that reduce the
difficulty of future thinking, not mechanisms that perform more kinds of computation.* Measured so far: learned operator
prices alone (+5 on related tasks) are such a mechanism; libraries are bets on the task distribution.

Order (each a discriminating experiment; prior art reviewed before novelty claims):
* **A. Bootstrapping by dreaming** (next). Diagnosis of the stall (dc-lite seed 1): the learned library captured variants of
  about half of the 8 hidden concepts; training tasks built on uncaptured concepts stay unsolved, so rounds 2–3 add nothing.
  Compare replay, generative dreaming (tasks sampled from the current library/grammar) and frontier dreaming (tasks just
  beyond current ability), at equal END-TO-END budget (acquisition charged). Outcome: newly solved training tasks per round
  and held-out related gains.
* **C. Experimental imagination** (cheap, first Genesis–Cosmos interaction). Genesis keeps all programs consistent with
  the visible cases (OE over visible + candidate inputs, so distinct hypotheses are not collapsed); Cosmos invents a
  distinguishing input; an oracle answers. Versus random queries at equal query and compute budget; outcome: hidden-case
  accuracy per query. Prior art: active learning, distinguishing inputs in synthesis (e.g. FlashFill-style disambiguation).
* **B. Laws vs macros.** Note: observational equivalence already prunes every law that holds *on the example inputs*
  (`reverse(reverse(x))` is never kept beside `x`). Laws can only add value by avoiding execution of candidates, by
  generalising beyond the examples, or in search without OE. Test that narrower claim (prior art: Ruler, equality saturation).
* Backlog: representational transformations; bidirectional reasoning / inverse semantics; negative knowledge (soft
  priorities only unless verified); counterfactual, discriminative and compositional dreaming; metareasoning over
  retrieve/search/reformulate/query/stop (the racing recogniser is a primitive instance; compare with an adaptive scheduler
  that can revise its decision); emergent specialisation across lineages; developmental inventions (judged by the change
  in later learning curves).

Cautions recorded (Astra, from reading the code): related tasks are built to favour reuse (positive control, not breadth);
unrelated tasks may share substructures by chance; acquisition costs are outside the per-task budget (no end-to-end claim
yet); partial-example matching need not predict solvability; the 65/35 portfolio cannot guarantee zero harm in general
(it loses tasks that need more than 65 % of the budget).

## 9. Three levels of acquisition, and MS1 (Astra, 2026-12-01)
Keep three claims apart: (1) **acquired knowledge** (executable abstractions: shown on related tasks, CA2, 6/6 seeds);
(2) **acquired reasoning knowledge** (laws a fixed reasoning mechanism exploits: inverse laws are discovered and used,
DC; whether laws learned from new knowledge *cause* further learning is under a shared-checkpoint control);
(3) **acquired cognitive mechanisms** (a new *way* of reasoning is discovered, e.g. "construct inverses and search
backwards"). Backward search is currently supplied by us (level 2 at most).
**MS1 — metacognitive synthesis (proposed, after current controls).** Synthesize bounded controllers that decide how
programs are searched for: a tiny controller language over actions {forward slice, backward slice with known laws,
retrieve library, switch grammar, stop}, conditioned on cheap task/search-state features. Baselines at equal total compute
including controller acquisition: plain enumeration, fixed portfolio, racing recogniser, a hand-written adaptive scheduler.
Developmental test: do acquired controllers make discovering better controllers cheaper? Prior art: hyper-heuristics,
algorithm selection/configuration, metareasoning; no novelty claim for the architecture.
**Experiment C v2** is coded (`--family threshold`: hidden predicates whose neighbours differ only on rare values; OE
keeps them distinct via coverage lists); runs after the controls. **Recognition baselines:** frequency grammar and rules
(CPU), small statistical classifier (CPU), compact neural model (GPU, optional PyTorch outside the native runtime; to be
installed only with Frank's explicit approval when that experiment starts).

## 10. Persistent Genesis: archive vs active vs dormant (Astra, 2026-12-01)
`genesis.py` refits an 8-entry active library from its whole solved corpus, so newer frequent patterns can displace older
useful abstractions (a candidate explanation for seed-dependent M4 behaviour). Separate permanent archive, active
vocabulary and dormant-but-recoverable knowledge by reusing `memory.py` (dormancy, revival, family caps), not a new system.
