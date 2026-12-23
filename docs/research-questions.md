# Research questions

Three levels, kept apart as in the engine docs §64 (2026-12-07). Status is recorded so that hypotheses, results and
objectives are never conflated.

| level | question | status |
|---|---|---|
| Ambition (EX NIHILO) | Can an artificial cognitive system sustain cumulative expansion of its effective invention space through self-generated experimentation, without humans continually specifying new objectives, representations or domains? | long-term objective; not tested |
| Program (REI) | Can an artificial cognitive organism acquire existing knowledge, independently invent computational mechanisms, and incorporate them into its own architecture to achieve sustained development? | in progress; invention not shown |
| First paper (testable) | Can a persistent computational intelligence autonomously acquire improvements to its own learning machinery that progressively reduce the computational cost of reaching a specified capability level on unfamiliar problems, compared with fixed-machinery (REI-A) and conventional-optimization controls? | **untested** (roadmap P1) |

The external advisor's suggested question (2026-12-16), "Can a persistent, resource-bounded neuro-symbolic organism
compound its problem-solving efficiency over time by autonomously inventing new representations and rewriting its own
acquisition procedures under strict, zero-trust verification?", is a restatement of the first-paper question with
representation invention added (roadmap P5); it is recorded here, not substituted.

## Publication threshold for a positive answer (§64)

An improvement to REI's learning machinery that she acquired herself must: (1) show a causal benefit under ablation;
(2) transfer to independently authored problems; (3) generalize across meaningfully different task families; (4)
survive matched lifecycle budgets; (5) improve subsequent acquisition, not only task performance; (6) survive an
independent rerun.

## Sub-questions on the current path

- ISO-1: once compute is outside the genome, does the procedure language have any headroom to find?
- ISO-2: does experience-informed proposal beat random and evolutionary proposal at matched evaluations?
- Which structural observables (P2) predict which acquisition strategy wins on a task?
- Can REI choose representations (P5) that close part of the oracle gap of EH1-0/EH2-0?
- **Measurement (2026-12-19, after CARRY-1):** can REI's results be made independent of machine speed? Under wall-clock
  budgets, a 1.7× session-to-session speed difference decided every contrast in CARRY-1. Plans: `experiments/BENCH-CAL`
  (calibrated, pinned, probed runs) and deterministic work budgets (`docs/research/rei-native-pulsar2-proposal.md`,
  phase B). Exposure of earlier results: `docs/audit/wallclock-exposure.md`.
- **PROP-1A in the current pipeline (recorded 2026-12-19; not yet investigated):** backward-witness propagation was one
  of REI's strongest validated mechanisms (imported PROP-1A: 359 → 611 of 800). Here it contributes few solutions:
  0-4 recorded paths per session. At 10 s, witnesses are applied about 3,800 times per task, about 1 % are accepted,
  and the depth-3 search exhausts its candidates at about 20 % of its budget. A high rejection rate is not bad in
  itself for deductive search; the concern is that the search runs out of candidates without producing solutions.
  Before any witness-selection study or MBX, find out which of these it is:
  - witness coverage of the newer operators;
  - depth limits;
  - too few forward-generated values for the backward goals to meet;
  - poor compatibility between learned abstractions and backward reasoning.
- **Learning cascades (recorded 2026-12-19):** how much downstream capability does one acquired concept unlock, and is
  it concentrated in a few concepts? Plan: `experiments/CASCADE-1` (counterfactual forks; knockout scan).

## Paper research questions (manuscript `docs/paper/`)

These are the questions of the first manuscript. They sit below the three levels above: answering them does not answer
the first-paper question, which stays untested, and its publication threshold (above) is unchanged.

### Version 1 (approved by the advisor, 2026-12-20), kept verbatim

| | question |
|---|---|
| Q1 | When does recursive abstraction acquisition improve capability? |
| Q2 | When does accumulated knowledge cause interference? |
| Q3 | Do failures arise from acquisition, retrieval, representation or computational limits? |
| Q4 | How does resource accounting change experimental conclusions? |

They were written when REI was a persistent symbolic program synthesizer with no learned components.

### Version 2 (advisor proposal relayed by the owner, 2026-12-21), current

Six questions under three themes (acquiring, using and improving knowledge). RQ1-RQ4 continue Q1-Q4 and are the
manuscript's central questions. RQ5 and RQ6 are exploratory: the manuscript reports first evidence or none, and makes
no central claim on them.

| theme | | question | status in the manuscript | evidence so far |
|---|---|---|---|---|
| acquiring | RQ1 | When, and under what conditions, does recursively acquired knowledge improve subsequent learning and reasoning? (continues Q1) | central | AB-2, CURRICULUM-1, STORE-1, TEACH; TYPED-SYNTH (negative) |
| using | RQ2 | How can a persistent learner manage accumulated knowledge to improve transfer while limiting interference and computational cost? (continues Q2) | central | LIFE-1/2, STUDY-1, ADMIT-1, CTX-1b, LIB-BOUND; P6 vocabulary, VOCAB-P7 (negative) |
| using | RQ3 | What limits successful reasoning, and which symbolic, neural and hybrid mechanisms overcome those limits? (continues Q3) | central | ORACLE-1, LANG-2b, CAP-1, CONST-1, COMPOSE-1b, NEURO-C2, MH2V, MULTIHYP; NEURO-A, MULTIHYP-2 (negative) |
| improving | RQ4 | How do computational budgets, execution efficiency and resource accounting affect measured capability and learning? (continues Q4) | central | CARRY-1, BENCH-CAL, WORK-1, native core, GATE-0, PARALLEL-B/C, SCHEDULER |
| acquiring | RQ5 | Can a persistent synthesis-based learner acquire executable world models through self-directed experimentation and transfer them to unfamiliar situations? | exploratory; first development results | EDEN-0 RULE-1 and RULE-2 (transfer across layouts of one family); EDEN-1 concept transfer between two hand-designed mechanisms (16.5 vs 28 interactions); EDEN-3D visual lesson fragile (confirmation at chance) |
| improving | RQ6 | Can a learner improve the efficiency and effectiveness of its own reasoning through experience, learned control and the automatization of familiar procedures? | exploratory; mechanisms only | META1V2 learned computation selection (in the default, development gain 243 to 244, developer-designed); reflexes and DREAM-2 off; DREAM-1; no evidence of self-acquired improvement |

Two distinctions carry over from the levels above:

- Improvements implemented by developers (every mechanism in the current defaults) are not autonomous improvement of
  learning machinery. RQ6 can be answered positively only by improvements REI acquires herself, judged by the
  six-part threshold above.
- Evidence is labeled development, sealed (blind-authored by same-vendor model subagents), external (a published
  benchmark) or independently replicated. So far there is no external or independently replicated result.
