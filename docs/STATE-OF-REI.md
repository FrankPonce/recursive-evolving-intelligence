# The state of REI (updated 2026-12-17)

REI is an experimental cognitive architecture (`docs/VISION.md`, the canonical vision). It is persistent and
heterogeneous, and it develops: its cognition is meant to run on composable, executable representations, not on
autoregressive language generation. This document says what exists today, by function, and labels every claim it
relies on. The full inventory with provenance is `docs/inventory/SYSTEMS.md`.

**Where the parts come from.** Two implementation lineages, plus Automata's research on REI mechanisms:
- **EX NIHILO** (`engine/`, Python standard library only): a persistent learner with a canonical, hash-verified
  lineage (`engine/lineage/rei`, checkpoints 0-14). It acquires executable programs, abstractions, witnesses and
  procedures under a trusted kernel and budgets.
- **REI II** (`lineages/rei2/`): a Kotlin core plus Python research inside Automata. It contributes the parser,
  planner, verifier and memory store, small neural grounding (BABEL) and on-device persistence.
- **Automata's REI research** (`docs/imported/automata/`):
  - CONSTELLATION's typed knowledge graphs with verified paths, and validated procedural recall (E3a)
  - the LIQUID CORTEX controller study
  - the REI Phase II audit

**Labels.** *Independent*: sealed and pre-registered, or scored on material written by someone who never saw the
development data (an external person, model or dataset), run once. *Development*: material the implementer wrote,
generated or tuned on, or a result not pre-registered. *Untested*: designed or built, no result yet. "LLM-authored"
marks independent material whose author was a language model.

## 1. What REI has today, by function (decision record: ADR 0001, revised by ADR 0002)

Names such as PULSAR or GENESIS are provenance tags only (SYSTEMS.md section 1).

| function (VISION §6) | what exists | strongest evidence | stage reached (VISION §23) |
|---|---|---|---|
| perception / language | REI II's parser, BABEL verifier | independent but weak: BABEL 10-22 of 71 held-out requests | Stage I partly; **Stage II is the bottleneck** (unseen paraphrase) |
| associative activation | MAC/FAC two-stage retrieval | development: about 1/70 of the activation cost at nearly equal solves | building block |
| semantic memory | typed knowledge graphs with verified paths (Automata CONSTELLATION); MEMORY-1 design | pre-registered transfer to a public multi-hop set (G4), answered through a small LM | building block |
| procedural memory | acquired programs and library (engine); validated procedural recall (E3a) | independent: CA2, PROP-1A; development: E3a −44.8 % expansions | Stage III within generators; transfer shrinks on independent material |
| reasoning | typed program synthesis, backward witnesses, decomposition, representation (oracle) | independent: E1, E2, E5, PROP-1A; G2 / COMP-1 / SC-1 did not transfer | Stage I-III, narrow domains |
| cognitive control | budgets, MS1; LIQUID CORTEX | LIQUID CORTEX Phase 1 negative | not reached |
| verification | trusted kernel, re-execution, EX-0, confidence flags | EXT-2 evidence guard 35 / 37 precise (independent) | building block |
| learning / self-improvement | procedure search (REI-A / REI-B line) | pilot 1 negative; ISO-1 headroom only from dropping `keep`; ISO-2: search finds nothing beyond V10 | Stage VII not reached |
| persistence | lineage checkpoints; PERSIST-1 | development | building block |
| environments | EDEN | instrument not passed | not reached |

**What follows from this** (also VISION §21's own negative list):
1. Every gain the sources measured on their own material shrank on independently authored material: G2, COMP-1,
   SC-1 → SC-2, memory, and BABEL's 3× dev overstatement.
2. The strongest positive results are efficiency results (MAC/FAC, E3a, EXT-1's CPU per solve, PULSAR) and a few
   independent acquisition results (CA2, PROP-1A). VISION's warning that efficiency is not intelligence applies.
3. The weakest link for Stages I-II is grounding: turning unseen language into REI's representations. For Stages
   III-IV it is transfer of acquired procedures and abstractions to independently authored problems.

**The core.** The learner and its lineage (`engine/`) remain REI's core substrate for acquisition, verification and
persistence. It is the one part that runs here, reproduces (R0) and has independent results about learning. It is no
longer treated as the whole of REI. Memory, retrieval, grounding and control are first-class areas with their own
experiments, drawing on REI II and Automata's REI research.

## 2. What EX NIHILO's REI has shown

Sources: `docs/imported/exnihilo/STATUS.md` (generated registry), `RESULTS.md`, `INVENTION_ENGINE.md` (sections cited
as §n). Numbers were checked against those files on 2026-12-16.

| id | claim | label | evidence |
|---|---|---|---|
| E1 | Accumulation (portfolio + compression + adjacent possible) reaches deep tasks blind search cannot | **independent** (sealed, 50 seeds) | +1.02 deep tasks [0.74, 1.30] vs random; but plain enumeration wins at equal wall-clock (BC1, development), and the panel was written by the same agent |
| E2 | Distinctions keep growing (Heaps' law) | **independent** (sealed) | exponent about 0.45 vs 0.17 for blind search |
| E5 | Representation drives real-data discovery (PowerCons) | **independent** (sealed) | 5/5 seeds; one dataset |
| CA2 | A library learned from easy tasks raises related held-out solves | **independent** (sealed family, independently authored) | +15 pp [+4, +15 of 60], 9 wins / 0 losses; the compression mechanism is prior art (DreamCoder/Stitch) |
| PROP-1A | Witness functions COSMOS acquires autonomously, deployed through a generic backward engine, raise GENESIS's valid solves | **independent** (sealed external family, LLM-authored) | 46 -> 99 of 166 valid (2.15x); witness forms and the certification domain are human-specified; one external author |
| GP1 | A Genesis cognitive state is portable (7-29 KB checkpoints; reloaded offline it retains 35/35 and learns 11/12 new) | development | one lineage, same generator |
| R1-rep (G2) | A contextual grammar fitted on REI's own solutions raises hidden-valid solves | development (replicated) | 70 -> 108 of 160 (G0 -> G2, §52.5); within-distribution only |
| G3 | Task-conditioned recognition | development, **uninformative** | Rule et al. 14 vs 16 for uniform (§52.8); judging material lacked headroom |
| EH1-0 / EH-R | Oracle coordinates make related tasks much easier | development (oracle) | 114 of 120 with the oracle representation vs 80 with a task macro and **110 with family macros**, plain 26 (§EVENT_HORIZON); choosing the representation is unsolved |
| EXT-2 | Canonical REI vs a 4B local LLM on untouched external tasks | **independent** (LLM-authored material) | REI 31.7 % vs qwen3:4b 44.2 % vs plain search 11.7 % of 120; REI's tools were engineered, not developed |
| Pilot 1 (§49.1) | Searching over REI's acquisition procedures improves them | development, **negative** | every optimiser won only by searching less; coverage equal (0.91-0.92), held-out 1,776-1,794 of 2,000 vs FIXED 1,787; no experiential advantage |
| OURO-0 | Second-generation mechanisms acquired through feedback | development, **negative** | B - D = 0 (no feedback-specific headroom) |
| H28 | Externally designed seeds speed up an enumerating learner | **independent, failed** | more knowledge made search slower |
| RS1 | Affordance-cell exploration beats strong baselines | **independent, failed** | on independently authored worlds |
| E0-a (EDEN) | The EDEN instrument has headroom (gate G1) | development, **not passed** | part B usable in 1 of 12 worlds (8 needed); redesign deferred |
| M2 (§62.2) | Teaching lessons helps on human-authored tasks | development, below the bar | T - max(D, T-irrelevant) = +2 (+3 required) |
| CUMULUS / Σ2 (§72-73) | A structured synthesizer over a new substrate; cumulative acquisition | development, **in flight** | oracle library 5/10 -> 7/10 vs none 0/10 on a headroom check; tests at the imported commit were not re-run by the source session (they pass here, section 4) |

**The decisive gap (engine docs §64, 2026-12-07):** "every working gain is taught or externally engineered... No
autonomously acquired mechanism has been shown." The first-paper hypothesis, that REI can acquire improvements to its
own learning machinery that reduce the cost of reaching a capability on unfamiliar problems (REI-A vs REI-B), is
**untested**.

## 3. What REI II has shown

Sources: `lineages/rei2/docs/rei-ii/SESSION-STATE.md`, `lineages/rei2/research/rei2/*/README.md`.

| item | label | evidence |
|---|---|---|
| Frozen request parser on CLINC (half B held out by position) | **independent** (external dataset half the implementer never designed on) | 74/83 targets, 2 wrong routes; a 1.7B local LLM zero-shot 46/83 with 513 wrong activations |
| BABEL-2 verifier on held-out v1 (80 requests written by Gemini) | **independent** (LLM-authored) | 10/71 correct, 2/80 wrong; the implementer-written dev set had overstated helpfulness about 3x (24/50) |
| BABEL-4 X: verifier retrained on 249 DeepSeek-written requests | **independent** (LLM-authored; v1 aggregates were seen beforehand, so partly spent) | 22/71 correct, 3/80 wrong, against NEURO-1's 24/71 with 16/80 wrong; retrieval generates the gold reading for 33/71 at best |
| PERSIST-1: learned wordings and corrections survive app restarts on the phone | engineering check (passed on device) | not a learning result |
| MEMORY-1, CORE-2, TRANSFER-3, LEARN-2 | development | implementer-written fixtures; TRANSFER-3b showed unverified reuse ships 94/400 wrong answers |
| GEN-1 (share of custodian-held requests from never-coded task classes completed correctly) | **untested** | items not yet written by the owner |

REI II's strongest lesson is methodological and is adopted here: **implementer-written development data overstated
performance about 3x against independent wording** (BABEL, 2026-12-15).

## 3b. What Automata's REI research has shown (imported 2026-12-17; `docs/imported/automata/`)

| item | label | evidence |
|---|---|---|
| CONSTELLATION G1: verified graph knowledge in a 700-character budget | development (implementer-written tasks) | passed for R25 (350M) and LFM3 |
| CONSTELLATION G4: transfer to 2WikiMultiHopQA dev | **independent** (public dataset, pre-registered at `939f5b3` before the data was on the PC) | R25 with verified paths and a composed answer 282/400 vs flat 90; LFM3 123/200 vs 42. The answer is verbalized by a small LM, so this is evidence for the knowledge structure, not for tokenless reasoning |
| E3a: validated procedural recall | development (synthetic capability graph, deterministic planner) | 64,380 → 35,546 expansions (−44.8 %), 234 solved in every arm; naive macros +32 % |
| LIQUID CORTEX Phase 1 | pre-registered; the evaluation set was written by two independent authors | **negative**: recurrent controllers do not beat a stateless MLP on state-dependent events; carried state hurts across authors; label ceiling 0.884 |
| REI Phase II audit (2026-12-12) | audit | checked the leads against the files; its corrections are adopted in `docs/inventory/SYSTEMS.md` section 3 |

## 4. Verified in this repository

- Engine tests: 425 tests at the imported commit `18a1510`. Status after import: see `docs/results-ledger.md` row R0.
- `experiments/R0-repro-pilot1`: pilot 1's quiet re-judge, seed 1, re-run from a fresh checkout on checkpoint 0011.
  Validation coverage, held-out count and candidate count match exactly for EXPERIENCE, EVOLUTION and FIXED.

## 5. Direction (revised 2026-12-17 to follow VISION §24)

1. **Reproducible baseline** across the functions above, where implementations exist (VISION §24, fourth step):
   - grounding on held-out requests
   - retrieval
   - multi-hop knowledge
   - procedural acquisition and reuse
   - generalization
   - cost

   Existing benchmarks are preserved with their limitations.
2. **The bottlenecks first:** grounding of unseen language (Stage II), and transfer of acquired procedures to
   independently authored problems (Stage III).
3. **The self-improvement line continues** as one experiment among several, not as the plan of record:
   - pilot 1, ISO-1 and ISO-2 (done)
   - then the freeze, and REI-A vs REI-B

   ISO-1 found headroom only from dropping `keep`; ISO-2 found nothing beyond that by its pre-registered rule, so
   language v2 comes before the freeze.

Details: `docs/roadmap.md`.
