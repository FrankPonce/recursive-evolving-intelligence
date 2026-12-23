# Capability and provenance inventory (second pass, 2026-12-17)

This is the inventory `docs/VISION.md` section 24 asks for. It is organized by **function** (the architecture areas of
VISION section 6), not by project name. Names such as PULSAR or CONSTELLATION appear only as provenance tags: where an
idea came from and how to find it in the sources.

Sources (all read-only; commits are the ones inspected):
- **EX NIHILO**, one git repository at `<home>\source\repos\ex nihilo`. The `exn-*` and
  `exnihilo-instruments` folders are worktrees of it.
  - `main` `24e73b5`, including the generated research map in `architecture/RESEARCH_MAP.md` on `docs/state-2026-12`.
  - `explore/invention-engine` `18a1510`.
  - `claude/exciting-vaughan-47d7b4` `7257cec`, the QUASAR Q1 branch.
- **Automata**, `<home>\source\repos\automata`.
  - `main` `198eb53`: CONSTELLATION and the REI Phase II audit.
  - `claude/liquid-cortex-4b2208` `98fce61`: LIQUID CORTEX.
  - `claude/rei2-start` `d872660`: REI II, imported in the first pass. The newer-looking
    `docs/rei-memory-architecture` and `automata-v2` branches carry the same REI II documents, apart from one session
    file.
- Imported verbatim here: `docs/imported/automata/` and `docs/imported/exnihilo/from-other-branches/QUASAR*`
  (PROVENANCE.json).

Labels as in `docs/methodology.md`: independent / development / untested. "Decision" says what REI does with each
mechanism: **port** (into the REI core), **experiment** (kept as research, not core), **interface** (outside the core,
behind an interface), or **exclude**.

## 1. Named systems: what each actually was

| name | origin | what it is in the sources | state there |
|---|---|---|---|
| GENESIS / COSMOS | EX NIHILO | GENESIS is the persistent learner (typed search, library, checkpoints). COSMOS is goal-free exploration that keeps capabilities by what they enable. | implemented; REI's lineage is a GENESIS lineage |
| EX-0 | EX NIHILO | exchange contract: the receiver re-executes every invention and can roll it back | implemented (`engine/exnihilo/exchange.py`) |
| PULSAR | EX NIHILO `docs/PULSAR.md` | how much faster the existing machinery can run **without changing what it computes**: flagged fast paths that reproduce the reference exactly | merged into main 2026-12-02: enumeration ×4.62, wake ×5.40; fixed 10 s on fresh families 61 → 103 valid (PULSAR-FT, development) |
| PULSAR Mobile | Automata `ca57a6e` | on-device LLM runtime (llama.cpp, LFM3) for the app | product engineering, not REI cognition |
| VOID (formerly ABYSS) | EX NIHILO | which hypothesis families need no evaluation; backward reasoning with witnesses | PROP-1A confirmed (independent); AB1-0 oracle ceiling ~60× fewer candidates (development) |
| EVENT HORIZON | EX NIHILO `docs/EVENT_HORIZON.md` | high-risk track: representation invention, f = D∘g∘E with a cheaper g, plus deductive elimination | EH1-0: oracle coordinates 114/120 vs 80 as macros (110 with family macros); choosing the representation unsolved (development, oracle) |
| QUASAR | EX NIHILO `claude/exciting-vaughan-47d7b4` `docs/QUASAR.md` | which computational paradigm suits which problem; Q1 tested quantum-inspired / tensor-network mechanisms (simulated) against classical ones | Q1: **no headroom at equal compute**; tensor networks lost to BDD / banded DP / SA, the classical mechanisms were registered as capabilities (development, toy scale) |
| CONSTELLATION (EX NIHILO) | EX NIHILO `docs/CONSTELLATION.md` | heterogeneous substrates (version-space algebra, propagators, interaction nets, differential computation) composed in one intelligence | design only; diagnostics VSA-0 / DIFF-0 / PROP-0 |
| CONSTELLATION (Automata) | Automata `docs/research/CONSTELLATION.md` | external structure instead of more parameters: four typed graphs, verified paths, a composer, procedural acquisition (E3a) | G1 passed; **G4 transfers to a public dataset** (2WikiMultiHopQA: a 350M model with verified paths + composed answer 282/400 vs flat 90; pre-registered); E3a 44.8 % fewer planner expansions |
| SPECTRUM | EX NIHILO | multimodal development through executable generators; cross-representational transfer (CT1) | spec only |
| WORMHOLE | EX NIHILO | sideways reasoning: analogy, transfer and blending between domains without designer-supplied mappings | design only (WH-0 planned) |
| EDEN | EX NIHILO `explore/eden*` | a persistent developmental world for one organism | instrument E0-a **not passed** (part B usable in 1 of 12 worlds) |
| OUROBOROS | EX NIHILO | the improvement loop: Cosmos improves how Genesis computes, Genesis adopts it, and the improved Genesis helps find the next | Cosmos → Genesis direction confirmed via PROP-1A; OB1 and OURO-0 negative |
| MIRROR | EX NIHILO (registered 2026-12-04) | the organism inspects its decisions and failures, constructs a replacement mechanism, has it validated and installs it | proposed; REI-B (procedures) is the planned first test; ISO-1 / ISO-2 here |
| GRAVITY | EX NIHILO (proposed 2026-12-04) | causal value of one invention (counterfactual / Shapley-style) | GRAVITY-0 recorded as supported, development (branch work per main HANDOFF) |
| MULTIVERSE | EX NIHILO `docs/MOONSHOTS.md` | divergent lineages selected by developmental potential | **idea only; no code, no document, no branch** |
| LIQUID CORTEX | Automata `claude/liquid-cortex-4b2208` | stateful controllers (CfC / LTC / NCP, ~20K parameters) that decide context, memory and tool use per event | Phase 1 **negative**: no liquid advantage; recurrence does not beat a stateless MLP; carried state hurts across authors |
| BABEL, MEMORY-1, PERSIST-1, GEN-1 | Automata REI II | language-to-symbol grounding, truth-maintenance memory, on-device persistence, held-out generalization test | see STATE-OF-REI section 3 |
| CUMULUS / Σ2 | EX NIHILO | typed subgoal decomposition, shared resumable goal graph, cumulative acquisition | design + oracle headroom only |

## 2. Inventory by function

| function (VISION §6) | mechanism (provenance tag) | where | evidence | limitations | decision |
|---|---|---|---|---|---|
| perception / language | frozen request parser (REI II) | `lineages/rei2` | CLINC half B 74/83, 2 wrong routes (independent) | lexicon written by the implementer | interface |
| perception / language | BABEL language-to-symbol verifier (REI II) | `lineages/rei2` | held-out v1 10/71 correct, 2/80 wrong; retrained 22/71, 3/80 (independent, LLM-authored) | the dev set overstated helpfulness about 3×; unseen paraphrase is the bottleneck | experiment (Stage II priority) |
| associative activation | MAC/FAC two-stage retrieval (semantic cognition; CONSTELLATION) | EX NIHILO `docs/SEMANTIC_COGNITION.md` §6 | 361,905 → 5,142 task-time activations, about 1/70 (development); E3a: same solves and expansions as exact recall | a cost result, not a solve result (12 vs full-scan 13 of 40); more false recalls than exact recall in E3a (138 vs 106) | port (retrieval layer) |
| associative activation | concept graph and bounded chaining (SC-1) | EX NIHILO `docs/SEMANTIC_COGNITION.md` | KG 15 vs plain 11 of 40, p = 0.125 (development) | external test SC-2 **not supported** (floor) | experiment |
| semantic memory | typed knowledge graphs with verified paths (CONSTELLATION, Automata) | Automata `research/constellation` | G4 on 2WikiMultiHopQA, pre-registered: verified paths raise a 350M model far above flat retrieval | public QA set, not REI's own reasoning; the answer is verbalized by an LLM | port the store and verification; the LM stays an interface |
| semantic memory | MEMORY-1 truth-maintenance store (REI II) | `lineages/rei2` | development fixtures only | no independent result | port (design) |
| procedural memory | validated procedural recall (E3a, CONSTELLATION) | Automata `research/constellation/e3a_procedures.py`, `docs/imported/automata/main/e3a.json` | 64,380 → 35,546 expansions (−44.8 %), 234 solved in all arms (development, synthetic capability graph) | deterministic planner (3.5 ms), so the saving matters only where planning is expensive; naive macros +32 % expansions | port (with revalidation before reuse) |
| procedural memory | acquired programs, library, witnesses (GENESIS lineage) | `engine/` | E1, E2, E5, CA2, PROP-1A (independent) | gains shrink on independently authored material | port (core) |
| reasoning / program synthesis | typed enumeration, contextual grammar G2 | `engine/` | 108 vs 70 of 160 within its generator (development, replicated); **14 vs 16 of 50 on Rule et al.'s human tasks** | no transfer | experiment |
| reasoning / decomposition | COMP-1 decomposition; CUMULUS | EX NIHILO | DEC 156 vs ST 137, p = 0.0019 on its own vocabulary; 24 vs 24 on Kimi-written tasks | no transfer; CUMULUS oracle-only | experiment |
| reasoning / backward | witness functions, backward engine (VOID, PROP-1A) | `engine/` | 46 → 99 of 166 on a sealed external family (independent) | witness forms and domain human-specified | port |
| reasoning / representation | representation invention (EVENT HORIZON) | `engine/` | oracle 114/120 (development) | selecting the representation unsolved | experiment |
| reasoning / paradigms | quantum-inspired and tensor-network mechanisms (QUASAR Q1) | `docs/imported/exnihilo/from-other-branches/QUASAR.md` | no headroom at equal compute (development) | toy scale | exclude (classical mechanisms kept as capabilities) |
| cognitive control | LIQUID CORTEX controllers | `docs/imported/automata/liquid-cortex/` | Phase 1 H0 FAIL: recurrent −0.025 [−0.065, +0.014] vs stateless MLP (pre-registered) | templated single-author training data; LIQUID-GEN pre-registered, not run | experiment (deterministic signals plus a small stateless model are the baseline to beat) |
| cognitive control / budgets | MS1 metacognitive controller; thinking budgets (D2) | EX NIHILO; Automata research desk | MS1A mixed (development) | — | experiment |
| efficiency | PULSAR fast paths | `engine/exnihilo/pulsar.py` | ×4.62 enumeration, exact reproduction (development) | speed, not capability | port (already in the engine) |
| verification | trusted kernel, re-execution, EX-0 | `engine/` | engineering | — | port |
| verification | VERIFY-1, confidence flags | REI II; EXT-2 | EXT-2 evidence guard 35 right / 2 wrong among confident answers (independent) | — | port (design) |
| learning / self-improvement | procedure search (MIRROR / REI-B) | `engine/exnihilo/procedures.py`, `experiments/ISO-*` | pilot 1 negative; ISO-1: headroom only from dropping `keep`; ISO-2 running | narrow corner of Stage VII | experiment |
| persistence | lineage checkpoints; PERSIST-1 | `engine/lineage/rei`; REI II | GP1 7-29 KB, reload retains 35/35 (development); PERSIST-1 device check | — | port |
| environments | EDEN | EX NIHILO `explore/eden*` | E0-a not passed | — | experiment, deferred |

## 3. VISION section 21 numbers, checked against the sources

| reported | verdict | source and correct reading |
|---|---|---|
| MAC/FAC: about 98.6 % fewer activation evaluations, 361,905 → 5,142 | **confirmed** | EX NIHILO `docs/SEMANTIC_COGNITION.md` §6, `results/sc-development-2026-12-07` (development, one run, 40 tasks). Task-time activation executions, full scan (SG) vs MAC/FAC (MF). MF solved 12 and SG 13 of 40. MF's one-time encoding cost of 25,092 executions is repaid after about 3 tasks. |
| MAC/FAC: about 22 % less CPU | **not supported as stated** | In the same table MF used 492 CPU s and SG 486: no CPU saving over full-scan memory. Both are about 17 % below plain search (593). The "≈22 % less CPU combined" line comes from Automata `docs/research/leads-2026-12-09.md` §15, which gives no source. The nearest measured figure is EXT-1's (next rows). |
| G2 contextual grammar: 108/160 vs 70/160 | **confirmed, with the caveat** | Replication 108 vs 70 / 71 within the generator (development). On Rule et al.'s human-authored tasks: G0 16, G1 13, G2 14 of 50, i.e. no transfer (REI-PHASE2 §1.2, checked against the engine docs there). |
| Active semantic memory: about 12-20 % lower cost | **no source found** | No figure like this appears in either repository's branches. The memory arms of the SC development run cost 17-18 % less CPU than plain search (486 / 492 vs 593 s), which may be its origin. Treat it as unverified. |
| SC-1 concept chaining: 15/40 vs 11/40 | **confirmed, development only** | KG 15 vs P 11, sign test p = 0.125. KG-path (chains only) also scored 15. The pre-registered external test SC-2 was **not supported** (2 / 0, p = 0.5, every arm at the floor). |
| Procedural recall in Automata: about 44.8 % less planning search | **confirmed** | `docs/imported/automata/main/e3a.json`: 64,380 → 35,546 planner expansions at 234 solved in every arm (development, synthetic capability graph, deterministic planner). The recall arms also log 106 (exact) and 138 (MAC/FAC) false recalls caught by revalidation. |
| EXT-1: about 30 % lower CPU per solution | **confirmed, but not teaching's** | INVENTION_ENGINE §66.2: CPU per solve TG 22.1 s vs P 31.4 s (−30 %). TG solved 61 vs P 60 of 200 (McNemar p = 1.0). The un-taught memory arms DG and TIG are as cheap (22.7 s), because activation executions are cheaper than enumerated candidates. |
| LIQUID CORTEX: 88.4 % all-four-label agreement | **confirmed, but it is a data-quality figure** | Automata `5d672c4`: a blind third-annotator relabel of 60 evaluation streams, κ 0.86-0.98 per label, all-four agreement 0.884, used as the label ceiling. It is not a capability result. The study's Phase 1 verdict was negative (no liquid advantage). |

## 4. Not found or not yet inspected

- **MULTIVERSE:** an idea only. There are no artifacts anywhere.
- **Automata `claude/research-desk-d10430`** (CHIMERA, D-series thinking budgets, 1,709 files) and **`claude/cicada-bf10d0`**
  (speculative decoding, wound down): both are about the product LLM, not REI cognition. Not imported; listed in
  `docs/inventory/SOURCES-REPORT.md`.
- **`docs/rei-memory-architecture` and `automata-v2`:** their REI II documents match the imported `claude/rei2-start`
  copies, apart from `SESSION-STATE.md`. Their product documents (portfolio, positioning, UI) are excluded.
- **Contradictions between older and newer design documents** (VISION §24, first step). The main ones:
  - Ex Nihilo's CONSTELLATION (heterogeneous substrates) and Automata's CONSTELLATION (typed knowledge graphs) are
    different projects under one name.
  - "Short chains explained the gain" (leads 2026-12-09) is contradicted by CONSTELLATION's attribution: typed
    verification carries the gain.
  - The GENESIS / COSMOS framing of earlier REI documents is replaced by the functional organization above.
