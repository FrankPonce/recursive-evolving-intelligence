# Proposal: MBX II, a continually learning cognitive controller for REI (2026-12-19; design only, NOT implemented)

**Status.** Astra reviewed the design at `fa664ab` and approved the architecture, with the amendments recorded in
§0 below. Gate 2 (an isolated reference learner and its tests, `rei/mbx/`) is now being implemented. It is not
connected to the living solver. None of the experiments has run. The design follows the owner's specification "MBX
II: A Continually Learning Cognitive Controller for REI" (2026-12-19). Where this document adds to that specification
or departs from it, it says so.

**Companion documents:**
- [`mbx-ii-feature-schema.md`](mbx-ii-feature-schema.md): the versioned 256-dimension observation registry (draft v0);
- [`mbx-ii-learning-contract.md`](mbx-ii-learning-contract.md): observation types, information restrictions, numerics,
  update rules, API, exam and checkpoint semantics, budget charging, mandatory tests;
- [`mbx-ii-experiment-roadmap.md`](mbx-ii-experiment-roadmap.md): gates 0-8 with every experiment's question, arms,
  prerequisites and decision rule;
- [`mbx-s0-strategy-headroom.md`](mbx-s0-strategy-headroom.md): the MBX-S0 strategy-headroom diagnostic (draft),
  which runs independently of A0.

**Gate 0 still holds.** No confirmatory MBX result can be produced until the CTX-1b budget-accounting and
process-history defects are fixed. That fix belongs to the main session's work in `rei/work.py`. Design and isolated
unit tests may proceed in parallel. The living lineage (`lineage/rei/`) is not touched without a separate, approved
adoption decision.

## 0. Amendments after Astra's review (2026-12-19)

The following decisions supersede earlier text wherever they conflict.

1. **A0 data access.**
   - The custodian runs the diagnostic branches and the hidden evaluator on spent CTX-1b material.
   - Within-session reconstruction by deterministic replay is approved.
   - There are two reconstruction paths: *historical*, under the original frozen backend, to understand the recorded
     trajectory; and *corrected*, under the validated accounting backend, for A0's comparisons.
   - If the accounting fixes change the trajectory, corrected ACT need not reproduce the historical result. A new
     diagnostic baseline is established under the corrected configuration.
   - Every branch starts from the same verified pre-task state (vocabulary, store, witness statistics, eligible pool).
   - Program hashes, fingerprints, work counters and provenance are preserved. States from different accounting
     versions are never mixed without an explicit label.
2. **Analyst-side reference solutions** are approved on spent and development material only. Reference programs,
   author concepts and intermediate values may be used by the independent diagnostic analyst. They never enter MBX
   observations, weights, online rewards, retrieval candidates, REI's acquired knowledge or ordinary reasoning.
   Expressibility findings are classified as:
   - a proven limitation;
   - a bounded-search failure (a finite search that finds no representation proves nothing);
   - a reference-decomposition mismatch;
   - unknown.
3. **ORACLE-1** does not establish that activation among existing memories has no headroom.
   - Its −2 selection gap used the first finite-behavior-matching entry per author concept and did not exhaust
     alternative decompositions.
   - With the true concepts supplied, selective access added +44 L3 solves.
   - The acquisition bottleneck remains a major hypothesis. MBX as a whole is **not** contingent on A0: if activation
     headroom is small because knowledge is missing, the work proceeds to MBX-S0 and acquisition.
   - Correction: condition D solved 3 of 31 non-chain L3 tasks, not zero.
4. **A0 labels and criteria.**
   - Single-slot interventions are scored as **paired task-level differences against ACT's own fourth memory**, with
     the anchors fixed. Replacements are beneficial, harmful or neutral. Observed participation (direct or transitive)
     is recorded separately and is not causal necessity.
   - The primary feature-sufficiency diagnostics are within-task ranking, pairwise accuracy, beneficial-replacement
     recall and activation regret. Global AUROC is supplementary.
   - Losses from replacing ACT's fourth memory are reported next to the optimistic headroom. The denominator is the
     set of tasks where the decision binds, and the stratified sampling is accounted for before any extrapolation.
   - The +8 / +12 / four-family / concentration thresholds are development hypotheses, finalized before A0 outcomes
     are seen. Oracle headroom and deployable learned performance are kept separate.
5. **Utility target.**
   - RAW: reward = visible_success − 0.1 · normalized_work.
   - ADV: reward − V(task), where V uses task-only features and its prediction made *before* updating on the current
     outcome.
   - CF (development-only diagnostic): reward(candidate) − reward(ACT's fourth) from matched counterfactual branches.
     It is never given silently to MBX alone.
   - The online target is chosen by within-task selection quality and frozen before confirmation.
   - The use head is kept. It is **auxiliary in A1** (it does not influence selection), and it is ablated if it ever
     does.
6. **Feature registry.** Approved as a start, with these refinements (registry v0.2):
   - useful-intermediate features are relational evidence, not proof of usefulness;
   - "anchor category overlap" is renamed so it does not claim complementarity;
   - structural complementarity and redundancy features are tested on recall outputs;
   - degenerate features caused by executable-shortlist filtering are reported;
   - partial definition, empty lists, bool vs integer and degenerate affine relations are handled explicitly;
   - deterministic Q12 conversion of the float similarity and one-step scores is specified, and the historical ACT
     ranking is unchanged;
   - operator categories are audited against the installed language;
   - each feature's range, denominator, missingness and arithmetic is frozen;
   - leave-family-out evaluation never trains on trajectories containing the held-out family's observations.
7. **Sample size.**
   - Longer recurring-context trajectories with interleaved distractors and multiple returns are preferred. The
     number of learned slots is never raised just to get labels.
   - Development measures eligible decisions, exploration coverage, participation events, reward informativeness,
     learning curves and overhead.
   - A1 confirmation investigates **12-16 independent families**. Five seed combinations are acceptable.
     Counterbalanced orders and repeated seeds are not new families.
8. **Budget migration.**
   - After Gate 0, the main session adds the MBX counters as a separate, versioned accounting migration, and confirms
     unchanged behavior with MBX disabled.
   - Counters are calibrated, never zero-cost. Online learning costs are recorded for full-trajectory comparisons.
   - Overhead is never hidden, and < 2 % stays a target.
   - Optimizations: share task-only projection contributions across candidates; batch; cache pure structural
     features; deterministic top-k.
9. **Gate 2 begins now, isolated:**
   - typed schemas, exact fixed-point arithmetic, a versioned RNG;
   - the sparse encoder and both heads, RAW and ADV learning;
   - synthetic-feedback tests, checkpoint and state isolation;
   - baseline interfaces.

   Rules: MBX is not active in the living solver. Fallback decisions are distinguished from executed learned
   decisions, and no update is made for an action that was not executed. Every learning event, including unsuccessful
   learning solves, is resolved exactly once. Exams are read-only.
10. **MBX-S0 is drafted now**, independently of A0 ([`mbx-s0-strategy-headroom.md`](mbx-s0-strategy-headroom.md)).
    Only one learned compartment is enabled at a time.
11. **Priorities are unchanged.** The native Complete/Factorial migration and the fixed-wall-time evaluations
    continue: MBX improves the allocation of computation, and native code increases the amount available. There is
    no confirmatory MBX experiment before Gate 0, and no lineage adoption without a separate decision.

### 0b. Second review (Astra, Gate 2 implementation at 8e9402a)

- **Status.** The isolated implementation is approved as a reference prototype, and is not integrated into the living
  solver.
- **Follow-ups done:**
  - representation interference (encoders M1-M3);
  - the α/η screen;
  - support-dependent priors;
  - a stronger synthetic world with independent streams, fixed evaluation sets, multiple seeds, randomized-reward,
    zero-mean and permutation nulls, tie handling, no-prior evaluation, balanced rules and positions, reversal,
    context rules, unequal difficulty, unseen structure and noise;
  - the implementation discrepancies.
- **Results** (development): `experiments/MBX-G2-diagnostics/RESULT.md`.
- **A0 stays the gate** before real learned-activation experiments. A0 and S0 run on the main session's shared harness
  (`rei/intervene.py`), with the custodian controlling spent material and hidden scoring. They come after the
  corrected accounting is validated (Gate 0).
- **S0 amendments** are in `mbx-s0-strategy-headroom.md`.
- **Unchanged:** subsequent research follows measured headroom; there is no claim that MBX improves REI's intelligence
  until symbolic reasoning experiments support it.

### 0c. Third review (Astra, Gate 2 follow-up at 85143da)

- **Status.** The implementation fixes are approved. M3 is the leading experimental encoder, M0 the reference, and all
  simpler baselines are kept.
- **Follow-ups done:**
  - M3 pool-stability tests;
  - contrastive plasticity (sparse and dense, development-only, on uniform-exploration draws only);
  - constant-reward nulls and a matched-delay control;
  - a bounded seven-arm comparison with equal tuning;
  - top-k documented as a calibrated proxy.
- **Results:** `experiments/MBX-G2b-focused/RESULT.md`. No arm dominates; LinUCB and kNN keep their advantages, as
  required.
- **A0 and S0** proceed once Gate 0 passes, on the shared harness, without waiting for further synthetic work.

### 0d. A0 and static S0 results (2026-12-20; `experiments/MBX-A0-S0-diagnostics/RESULT.md`)

- **A0.**
  - Development: no selection headroom.
  - Spent F: 8 of 235 binding opportunities. These are mostly control tasks, sit deep in CTX's ranking, and are not
    predictable from the registry features.
  - **MBX-A1 is deferred**, without synthetic rescue. The implementation, encoders, learning rules and baselines are
    preserved.
- **Static S0:** modest headroom (F 7, development 4). DECOMPOSE reproduces FIXED-4×'s gains at one allowance, and some
  gains are on learning tasks. The S0 cascade, now running, decides whether strategy allocation during acquisition
  becomes the first real MBX compartment.
- **Unexplained limit:** most ACT-unsolved tasks are explained neither by selection nor by 4× search. The analyst-side
  diagnostic will split them into missing knowledge, compositional search, parameterization and representation.

## Summary

REI reasons symbolically. Its knowledge is explicit, executable and checked against evidence. What it lacks is
*acquired cognitive control*: learned judgments about which knowledge, strategies and study targets deserve its
limited computation. MBX II is a persistent associative learner, inspired by the mushroom body, that learns those
judgments from REI's own experiences. It never replaces the symbolic engine and never holds executable knowledge.
It returns bounded, inspectable decisions that the symbolic runtime validates and executes.

CTX-1b motivates the first decision MBX II takes on: knowledge activation.
- Relevance-based activation (LOCAL+MEM+ACT) was the only intervention that changed outcomes: 13.25 vs 9.25 L1-L3
  solves per stream, +43.2 % descriptively.
- On returning contexts it gained +13 (7 wins / 0 losses), and P − RAND was +11.
- It failed its frozen adoption rule (4 of 8 families positive, minimum 5) and two integrity counts.
- **It is not validated lifelong transfer.** The gain was concentrated: F1 carried 8 of the 13.

The hypothesis it motivates is that **activation based on learned downstream usefulness may outperform activation
based on immediate behavioral similarity.**

ORACLE-1 is the counterweight. On ten development families, its L3 acquisition gap was +59: REI's library held
every needed concept for only 55 of 198 L3 tasks. Its −2 selection gap does not show that activation has no
headroom (§0.3): it used the first behavior-matching entry per concept, and once the true concepts were supplied,
selective access added +44. So the first step is not a learner but a diagnostic. **MBX-A0** measures whether better selection of *already stored* memories can recover solves, and where
the misses come from: retrieval, ranking, combination, search, acquisition or expressibility. Only if the headroom is
material and spread over several families does **MBX-A1** follow. A1 is conservative: the three top-ranked memories
stay anchored, and MBX chooses only the fourth activation slot.

---

## 1. Architectural boundaries

| substrate | responsible for | MBX's relation to it |
|---|---|---|
| **symbolic** (`engine/`, `rei/solver.py`, `rei/deduce.py`, native core) | synthesis, typing, candidate generation, execution, verification on visible evidence, witnesses, concept acquisition, dependencies, budgets and fuel | MBX cannot override any validity check; its decisions are executed only after the runtime validates them |
| **persistent knowledge** (`rei/context.py` store and vocabularies, engine memory, library) | episodic experiences, dependency-complete procedural programs, recursive abstractions, context-local vocabularies | MBX never copies programs into weights; weights encode *predictions about* knowledge |
| **adaptive** (`rei/mbx/`, new) | encoding observations, the sparse code, scoring candidate cognitive actions, learning from available feedback, persistent adaptive state | returns candidate ids from an eligible pool; cannot create ids, edit operator tables, expose private dependencies or call the evaluator |

There are three forms of acquired capability, and they stay separate:
- **executable** knowledge (what REI discovered);
- **associative** knowledge (when those discoveries help: MBX-A, V);
- **strategic** knowledge (how to investigate and learn: MBX-S, L).

---

## 2. Audit

### 2.1 MBX v0/v1 and other negative results

| artifact | path | finding |
|---|---|---|
| MBX v0 (`MBX`) | `imported/automata-mbx/research/mbx/mbx.py` | 384 → 4096 seeded projection, fan-in 12, top-128 WTA, delta rule on the chosen action `W[a] += η(r − r̂)z`, overlap novelty. Float32 numpy; `argpartition` ties are not a cross-language contract |
| MBX v1 (`MBXDual`) | same | an episodic compartment (stored codes with labels) beside the reward-learned one; the more confident one answers |
| controls (`KNN`, `LinUCB`, `LexicalLibrary`) | same | cosine kNN; *disjoint* LinUCB per action (Sherman-Morrison); TF-IDF |
| benchmark | `.../bench.py`, `families.py`, `gen_requests.py`, `data/requests.json` | 20 procedure families in 5 phases; **requests written by DeepSeek V4.1 Flash, embedded with all-MiniLM-L6-v2**; a demonstration of the correct procedure on every miss (supervised) |
| result | `imported/automata-mbx/docs/benchmarks/mbx-v0.md`, `results/v0.json` | **negative**: final accuracy LinUCB 0.897 > v0 0.878 > v1 0.837 > kNN 0.820; after one example kNN 0.563 vs v0 0.154; forgetting kNN 0.130 vs v0 0.217; LinUCB 20× the memory; never tested on search |
| source reading (read-only) | Automata `docs/research/leads-2026-12-09.md` §MBX, `docs/ROADMAP.md`, `docs/research/literature-2026-12.md` §3-4 | corrected reading: v0 beat kNN on final accuracy; "MBX may return as an index over thousands of acquired procedures". The listed 2026 preprints (FlyPrompt, FlyGCL and others) were **not verified** and are not cited here |
| FlyHash retrieval (rei2 M4) | `lineages/rei2/research/rei2/memory/README.md`, `bench.py` | random sparse expansion + WTA over MiniLM vectors **loses to dense cosine at 1k, 10k and 100k** and is slower in Python |
| rei2 decisions | `lineages/rei2/docs/rei-ii/RESEARCH-DECISIONS.md` §"Mushroom-body memory", `RED-TEAM.md` §3 | "defer as the default"; "reopen only for a measured retrieval problem"; compare at equal storage *including feature-extraction cost* |
| REI deferrals | `docs/research/knowledge-admission-proposal.md` §5, `library-relevance-and-forgetting.md` §5, `contextual-library-proposal.md` §1, `reasoning-studying-consolidation.md`, `experiments/AB-2-search-reach/PREREG.md`, `CARRY-1-carryover/RESULT.md`, `ADMIT-1-knowledge-admission/RESULT.md` | MBX is always "one arm against kNN and LinUCB, later"; its negative "stands until it beats these baselines" |
| inventory | `docs/inventory/CAPABILITY-MATRIX.md`, `LEARNING-MATRIX.md`, `imported/README.md`, `PROVENANCE.md` | dormant; ablate before adoption |

### 2.2 REI evidence that bears on MBX-A

| result | ledger reading | what it implies for MBX II |
|---|---|---|
| **CTX-1b** (`experiments/CTX-1b-context/RESULT.md` + erratum) | ACT is the only arm that changed outcomes (13.25 vs 9.25 per stream). LOCAL, FRESH and LOCAL+MEM are identical per session. RAND has the same aggregate but different per-stream outcomes (7/12/8/10 vs LOCAL 7/11/10/9). Solutions using an activated memory: **ACT 118, RAND 23** (primary replicates). Not adopted; 4/40 determinism pairs differ in counters; 90 overshoots | activation matters and relevance matters, but the signal is sparse (about 30 activated-memory uses per stream across *all four* slots) and concentrated in one family |
| **ORACLE-1** (`experiments/ORACLE-1-factorial/RESULT.md`) | L3 acquisition gap +59, selection gap −2, interaction +46. Library held all needed concepts for 55/198 L3 tasks. Of 31 non-chain L3 tasks, condition D solved 3 | acquisition is a major bottleneck. The −2 does not rule out activation headroom (first matching entry per concept, decompositions not exhausted; +44 from selective access once the right concepts exist). A0's taxonomy must include acquisition and expressibility, and MBX is not contingent on A0 (§0.3) |
| **LIFE-2** (ledger) | top-24 relevance + forgetting: relevant − lifelong-without +44, but still −8 vs fresh | hand-crafted relevance (`Rei.select`) helps against bloat; it is a natural fixed baseline (HEUR+) |
| **ADMIT-1** (`RESULT.md` §3) | "the activation selector is not yet better than random"; the activation control was **degenerate** (14 concepts < top-k 24) | A1 must verify before the freeze that its decision binds (pool > 4) and report a manipulation check |
| **STUDY-1** (ledger) | studying negative (D − A = −3); more inline time −5 | more computation is not automatically more knowledge, which matters for MBX-L and for counterfactual training probes |
| **AB-2** (ledger) | recursive library +31 of 160 at L2-L3 | REI's core loop works when knowledge compounds; MBX aims at the decisions inside that loop |

### 2.3 Code paths audited

| path | role for MBX-A |
|---|---|
| `rei/context.py` `recall` | runs every in-scope memory on the visible inputs, scores `semantic_memory.similarity`, and returns `(exact, ranked, stats)`. **The outputs o_mj are computed and then discarded**; MBX needs them (extend the return, §6) |
| `rei/context.py` `activation_set` | `'act'`: `ranked[:r]`; `'rand'`: a seeded sample from the scope. The single replacement point for MBX-A |
| `rei/context.py` `activated` | installs each activated memory as one `('list',) → 'list'` operator (`cosmos.OPS`); dependencies stay private (W_search vs W_exec) |
| `rei/context.py` `store` | dependency-complete storage; a memory used through activation becomes a private dependency of the new memory (the hook for delayed credit, later) |
| `rei/solver.py` `Rei._solve_ctx` | recall → exact-fit short-circuit → activation → `_solve` with the remaining allowance |
| `rei/solver.py` `Rei.learn` (CTX branch) | called only for solved learning tasks. **Unsolved learning attempts produce no call**, so MBX needs a runner-level outcome event |
| `rei/solver.py` `Rei.exam` | restores witness statistics only. The experiment fingerprint (`experiments/CARRY-1-carryover/run.py` `fingerprint`) has 5 components; MBX adds a 6th |
| `rei/solver.py` `Rei.select` | LIFE-2 relevance: similarity, `macfac` cosine, `one_step`, recency, log uses (a baseline and a feature source) |
| `engine/exnihilo/semantic_memory.py` `activate(selective=True)` | 0.8 × similarity + 0.2 × usefulness: a historical-utility precedent |
| `engine/exnihilo/macfac.py` `features` | relational predicates over (input, output) pairs (length, element, order, position, arithmetic): a feature source |
| `rei/work.py` | the virtual clock; `rei.context` clock reads are charged as `retrieval`. **No counter fits controller operations**; one is added by migration (§8) |
| `rei/native_exec.py`, `rei/native_enum.py` | an activated memory is a Python closure, so the native evaluator runs it through the Python fallback. That matches ACT/RAND's higher overshoot counts (25 and 28 vs 6) in CTX-1b. A memory's execution cost is a real feature, and activation has a price |

### 2.4 Reusable components

The previous architecture is not assumed superior.

| component | decision |
|---|---|
| seeded sparse projection, top-k code, delta rule restricted to active cells (`MBX.encode`, `MBX.update`) | **reuse the structure, rewrite the code**: signed connections, integer arithmetic, explicit tie-breaking, a versioned RNG (learning contract) |
| episodic compartment (`MBXDual`) | **reuse the idea later** (A2: fast compartment) |
| overlap novelty (`MBX.predict`) | **reuse later** (MBX-N) |
| kNN and LinUCB (`KNN`, `LinUCB`) | **reuse the logic**: kNN over the *same* 256 features; LinUCB as a *shared-parameter* model over (task, memory) features, because a growing set of memories rules out per-action models |
| metrics: learning curve, forgetting, accuracy after 1/3/5 examples, novelty AUROC, bytes, latency (`bench.py` `run`) | **reuse the definitions** in A1/A2 reporting |
| MiniLM encoder, DeepSeek generator, TF-IDF | **not reused** (language inputs) |
| `semantic_memory.similarity`, `macfac.features`, `Rei.one_step`, `Rei.select` | **reuse** as the prior, feature sources and the HEUR+ baseline |

### 2.5 Why v0's negative does not decide MBX II, and what it constrains

v0 classified *language embeddings* under *supervised* demonstrations into a *fixed* action set with *immediate*
reward and *no budget*. MBX II scores (task, memory) pairs built from *symbolic* observations, under *bandit*
feedback, over a *growing* store, inside a *shared work allowance*. Neither negative (v0, rei2 M4) tested sparse
conjunctions of discrete relational predicates.

The negatives do constrain the design:
- kNN learned fastest from one example, so kNN on identical features is required (B3);
- LinUCB had the best accuracy, so it is required and charged its real cost (B4);
- FlyHash lost to dense cosine, so a dense linear learner without expansion is required (B5). If B5 or LinUCB wins,
  that conclusion is kept and the better mechanism is adopted (Gate 5);
- v0 forgot more than kNN, so fast/slow compartments get their own experiment (A2) rather than being assumed to help.

---

## 3. Literature review

Tags: **[demonstrated]** an experimental finding in animals; **[debated]** reported, with open or conflicting
evidence; **[engineering]** a computational adaptation, not a biological claim. Full references are in §15. Every
cited source was checked against Crossref, PubMed, arXiv or the publisher page on 2026-12-19.

### 3.1 The insect mushroom body

- **Sparse expansion.** Each Drosophila Kenyon cell (KC) receives a small, apparently random combination of
  glomerular inputs [demonstrated] (Caron et al. 2013). KC odor responses are far sparser than their inputs: few
  inputs per KC (about 10 in Turner et al. 2008's estimate), fast EPSP decay and high thresholds [demonstrated]
  (Turner, Bazhenov & Laurent 2008). Theory finds that the anatomical sparse in-degree maximizes the dimension of the
  expanded representation (Litwin-Kumar et al. 2017). Random expansion also amplifies noise, more so for sparser
  codes, which limits its benefit on low-dimensional inputs (Babadi & Sompolinsky 2014). That caveat matters for a
  256-dimension observation.
- **Inhibition and sparseness.** The GABAergic APL neuron and KCs form a feedback loop. Disrupting it makes KC codes
  denser and more correlated and impairs discrimination of similar odors [demonstrated] (Lin et al. 2014; APL's role
  in learning: Liu & Davis 2009). In the locust, a non-spiking giant interneuron with graded release normalizes MB
  activity across input strengths [demonstrated] (Papadopoulou et al. 2011). APL inhibition scales with input (Prisco
  et al. 2021), recruits locally or globally depending on stimulus strength (Inada, Tsuchimoto & Kazama 2017), and is
  spatially localized (Amin et al. 2020). **No source shows a literal fixed-k winner selection.** k-WTA is an
  engineering simplification (FlyHash's), and the specification says the same.
- **Compartments and valence.** Twenty DAN types and 21 MBON types tile the lobes into 15 compartments [demonstrated]
  (Aso et al. 2014a). MBON activation drives attraction or repulsion by cell type, and the ensemble encodes valence and
  biases action selection [demonstrated] (Aso et al. 2014b). Pairing odor with DAN activation induces long-term,
  odor-specific, order-dependent depression at KC→MBON synapses, confined to compartments [demonstrated] (Hige et al.
  2015). Dopamine modulates KC output compartment by compartment, encoding context and internal state [demonstrated]
  (Cohn, Morantte & Ruta 2015). Review: Modi, Shuai & Turner 2020.
- **Prediction error.** Primate dopamine neurons signal reward-prediction errors [demonstrated in primates] (Schultz,
  Dayan & Montague 1997). In flies, reactivated memories are extinguished or reconsolidated according to whether the
  prediction was accurate [demonstrated] (Felsenberg et al. 2017). Extinction writes a parallel opposing memory
  [demonstrated] (Felsenberg et al. 2018). Larval DANs receive extensive MBON feedback [demonstrated, larva]
  (Eschbach et al. 2020). **A Schultz-style scalar RPE in adult fly DANs is [debated].** The case rests on models
  (Bennett, Philippides & Nowotny 2021; Springer & Nawrot 2021) and behavioral arguments (Zhao et al. 2021). Fly DAN
  signals are heterogeneous, and RPE appears at most as a population mode (Jiang & Litwin-Kumar 2021). Review:
  Felsenberg 2021.
- **Timing and eligibility.** Odor-dopamine order writes or reverses associations through DopR1 (depression) and
  DopR2 (potentiation) [demonstrated] (Handler et al. 2019). One DAN type can write, weaken or invert a memory
  depending on timing (Aso & Rubin 2016). Three-factor rules with decaying eligibility traces solve delayed credit
  computationally (Izhikevich 2007; review: Gerstner et al. 2018).
- **Fast and slow memory.** DAN types differ in training requirements, decay, capacity and flexibility, so they act as
  parallel memory systems [demonstrated] (Aso & Rubin 2016). Long-term memory requires the vertical lobes, while
  short-term memory does not [demonstrated] (Pascual & Préat 2001). Cascade synapses with interacting fast and slow
  variables extend memory capacity (Benna & Fusi 2016). Complementary learning systems theory frames a fast and a slow
  system (Kumaran, Hassabis & McClelland 2016).

### 3.2 Computational implementations

- **FlyHash and relatives.** Sparse random expansion plus WTA as locality-sensitive hashing (Dasgupta, Stevens &
  Navlakha 2017). A Bloom-filter variant for novelty (Dasgupta et al. 2018). Learned rather than random sparse codes
  (BioHash, Ryali et al. 2020). Plasticity restricted to active KCs and the associated output reduces catastrophic
  forgetting (Shen, Dasgupta & Navlakha 2023), which is the closest prior art to MBX's local update.
- **Continual learning.** Catastrophic interference (McCloskey & Cohen 1989; French 1999). Importance-weighted
  protection: EWC (Kirkpatrick et al. 2017) and synaptic intelligence (Zenke, Poole & Ganguli 2017). MBX's
  alternatives are sparse, local plasticity and separate timescales, not weight-importance penalties.
- **Contextual bandits.** LinUCB (Li et al. 2010), its regret analysis (Chu et al. 2011), linear Thompson sampling
  (Agrawal & Goyal 2013). These are B4's family.
- **Episodic control.** Fast tabular or semi-tabular episodic value estimates learn faster than slow parametric
  learners (Blundell et al. 2016; Pritzel et al. 2017). This is B3's family, and the motivation for a fast compartment
  (A2).
- **Algorithm selection.** Per-instance selection from features (Rice 1976), with SATzilla's empirical hardness
  models (Xu et al. 2008); survey: Kotthoff 2016. This is MBX-S's family.

### 3.3 Program synthesis and library learning

- **Library learning with learned search guidance:** DreamCoder's wake-sleep loop (Ellis et al. 2021); LAPS (Wong et
  al. 2021); Stitch (Bowers et al. 2023); babble (Cao et al. 2023); LILO (Grand et al. 2024, which uses LLMs and is
  therefore excluded as a mechanism here).
- **Learned guidance over symbolic search:** DeepCoder predicts which DSL functions appear (Balog et al. 2017); BUSTLE
  reprioritizes bottom-up search using property signatures (Odena et al. 2021); CrossBeam learns how to combine
  explored programs (Shi et al. 2022).
- **Skill-acquisition efficiency as the measure of intelligence:** Chollet 2019.
- **How MBX differs.** These systems guide *which primitives or compositions* to try, mostly with dense neural
  networks trained offline on many tasks. MBX-A decides *which acquired, dependency-complete memories* become
  searchable for one task. It learns online from sparse, bandit-like feedback under a deterministic work budget, with
  no backpropagation and no language model. DeepCoder's "predict which functions appear" is the nearest analogue to
  MBX's use head. BUSTLE's property signatures are the nearest analogue to the relationship features. No novelty
  claim is made without a direct comparison.

### 3.4 What MBX II borrows, and how strongly

| biological mechanism | evidence | MBX II adaptation | stage |
|---|---|---|---|
| sparse, random-like convergence onto many KCs | [demonstrated] | fixed signed projection 256 → 4096, 12 inputs per cell | A1 |
| feedback inhibition keeps codes sparse and decorrelated | [demonstrated], graded, not k-WTA | top-128 positive cells, ties by index (primary); adaptive-threshold variant (ablation) | A1 |
| local, DAN-gated plasticity at KC→MBON synapses of active KCs | [demonstrated] | update only active cells of the head being trained | A1 |
| separate compartments with separate teaching signals | [demonstrated] | separate heads (use, utility; later strategy, novelty, study, value) over one code | A1 (two heads), later more |
| prediction-error-driven updating | [demonstrated] in primates; [debated] in flies | δ = r − q | A1 |
| MBON valence (approach/avoid) | [demonstrated] | optional approach/avoid head pair | later ablation |
| compartments with different learning and decay rates | [demonstrated] | fast/slow weights, support-gated slow updates | A2 |
| timing-dependent plasticity, eligibility | [demonstrated] (timing); traces [engineering] | decaying credit through memory dependencies | A3 |
| MBON → DAN feedback, re-evaluation | [demonstrated] | teacher-student interaction between compartments | later, separately justified |

---

## 4. Architecture vision: one shared sparse code, compartmentalized learning

```
learner-facing observations (visible cases, program structure, REI's own statistics; no hidden fields, no embeddings)
        │  feature registry v0: x ∈ Q12^256  (mbx-ii-feature-schema.md)
        ▼
fixed signed projection (4096 cells × 12 inputs) ──► top-128 positive cells ──► sparse code K
        │                     (shared; never relearned in A1)
        ├── MBX-A  activation      heads: use, utility                  active from A1
        ├── MBX-S  strategy        head: schedule utility               reserved (gated)
        ├── MBX-C  context         prototypes over codes                reserved
        ├── MBX-N  novelty         support / overlap statistics         reserved
        ├── MBX-L  study           head: downstream study utility       reserved
        └── MBX-V  valuation       heads: durable value (shadow only)   reserved
```

- **Inactive compartments have no effect on behavior.** They are reserved interfaces only.
- **No cross-compartment feedback** during single-compartment experiments. Later interactions go through a typed event
  bus, where each event declares origin, destination, evidence, allowed update, work cost and persistence (learning
  contract §9).
- **Action-conditioned scoring.** MBX scores (observation, action) pairs, so a memory discovered later is evaluated
  with the existing weights and needs no new output neuron.

---

## 5. MBX-A0: activation-headroom diagnostic

**Question.** For a fixed REI state and task, the diagnostic asks:
- Does useful stored knowledge exist?
- Is it executable?
- Is it in the recall shortlist?
- Does activating it change the outcome under the same work allowance?
- Or does the task stay unsolved under every tested activation?

The answers separate retrieval and ranking failures from search, acquisition and expressibility failures.

### 5.1 Material and sample

- **Material.** Spent CTX-1b material (F0-F7 checkpoints and streams) and older development tasks (S0-S3 dev streams;
  ORACLE-1's development families). The next fresh confirmatory families are not used.
- **Frozen diagnostic sample**, fixed by a seeded draw *before any intervention outcome is seen*. It is stratified by:
  - phase (cold start, L3, controls);
  - context type (returning, new);
  - historical ACT outcome (ACT solved; ACT failed);
  - family.

  Previously unsolved tasks get at least half the sample, so the diagnostic is not limited to successes.
  Proposed size: 240 tasks (about 30 per family on F0-F7) plus 60 development tasks for the smoke and the
  feature-sufficiency check.
- **Access.** CTX-1b checkpoints and hidden cases sit under `D:\automata-eval\` with the custodian. The runner reads
  them under the custodian's procedure. This proposal opened nothing there.

### 5.2 Frozen-state branching

For each sampled task:
1. Restore the exact pre-task checkpoint (the CTX-1b runner pickles the `Rei` object per session; within a session,
   pre-task states are reconstructed by replaying the session deterministically up to the task, which is verified by
   fingerprint).
2. Freeze vocabulary, store and the eligible candidate pool.
3. Run each intervention in its own `Rei.exam()` from the same state. No branch learns, mutates the parent, or sees
   another branch's search (no shared memo affects charges; caches are cleared or proven transparent).
4. Compare visible fit, hidden validity (scored by the custodian's evaluator), charged work per counter, and the
   solution's dependencies (which activated memories its program calls).

### 5.3 Candidate universe and intervention schedule (fixed per task in advance)

**Shortlist.** The top 24 executable memories by CTX's existing ranking, or all of them when fewer exist. Activation
cardinality is 4, or the pool size when smaller.

| intervention | sets | allowance units |
|---|---|---|
| ACT | top 4 (must reproduce the historical row exactly: consistency check) | 1 |
| NONE | ∅ | 1 |
| RANDOM | 8 prespecified seeded 4-sets from the shortlist | 8 |
| SLOT-4 | top 3 + each of zero-indexed ranks 4..23 in place of rank 3, ACT's own fourth (up to 20); **this is A1's exact decision space** | ≤ 20 |
| PAIR | top 2 + each pair from the 3 best SLOT-4 replacements by visible outcome (evaluator-side, adaptive; labeled optimistic) | 3 |
| OUTSIDE | 4 sets of top 3 + one memory sampled from outside the shortlist (larger-store headroom) | 4 |
| ACT×4 | ACT at 4 × the allowance (supplementary search-reach probe; not counted in headroom) | 4 |

That is at most 41 allowance units per task (410 reference s at 10 s). For 300 tasks this comes to about
34 CPU hours. At 8 pinned workers per CPU.16V.64G and CTX-1b's price (about $0.14 per machine hour) that is roughly
$1, plus the smoke. One instance type and CPU model are used.

**Matched budgets.** Every branch pays the same recall charge, then receives the same remaining allowance under the
fixed deterministic accounting. Choosing the best branch after scoring is free *for the analysis only*. The result
is labeled an **optimistic ceiling over the tested sets**. It is neither a deployable policy nor a global oracle.

### 5.4 Measures and failure taxonomy

Per task (hidden-valid primary; visible-fit secondary), with counts per family, phase and context type:

- `headroom_vs_ACT`: solved by some tested 4-set, not by ACT;
- `headroom_vs_NONE`: solved by some tested set, not by NONE;
- `slot4_headroom`: solved by some SLOT-4 set, not by ACT (A1's ceiling);
- `loss_vs_NONE`: solved by NONE, not by ACT (activation that hurt).

Each unsolved-by-ACT task is classified by the first rule that applies:

| class | rule |
|---|---|
| **retrieval failure** | only an OUTSIDE set solves (the useful memory lies outside the shortlist) |
| **ranking failure** | a SLOT-4 or RANDOM set solves with a single useful memory from shortlist ranks 4..23 |
| **combination failure** | only PAIR or RANDOM sets with two or more non-top-4 memories solve, and no single replacement does |
| **search failure** | no tested set solves, but ACT×4 does (the reach was short) |
| **acquisition failure** | no tested set solves, and an *independent* analyst-side check shows that no stored memory (or composition within kernel limits) expresses a needed concept. Development material only (open question 2) |
| **expressibility failure** | the needed transformation is outside the current language or the activation signature (for example ORACLE-1's non-chain shapes: concatenation, element-wise joins), by an analyst-side shape check |
| **unknown** | none of the above can be established |

Unsolved tasks are never defaulted to "acquisition". Expressibility and acquisition findings carry a sub-label
(§0.2): proven limitation, bounded-search failure, reference-decomposition mismatch, or unknown.

**Paired single-slot labels (§0.4).** For each SLOT-4 replacement a, d(t, a) = outcome(top 3 + a) − outcome(ACT).
This is +1 beneficial, −1 harmful or 0 neutral, on hidden validity, with visible fit and work reported alongside.
Participation (a's operator appears directly or transitively in the accepted program) is a separate label and is
never read as causal necessity. **Losses** (harmful replacements, and ACT solves that NONE also solves) are reported
next to headroom. The denominator is the set of tasks where the slot decision binds (at least 5 eligible
candidates). Population estimates reweight by the sampling strata, which are reported.

**Descriptive outputs:**
- for each useful memory: its CTX rank, similarity score, age, origin family, route and execution cost;
- the distribution of the first useful rank;
- loss cases (activation that displaced a solve).

**Feature sufficiency** (offline, development tasks only, leave-one-family-out; never trained on trajectories
that contain the held-out family's observations):
- Train a logistic-regression ranker and a kNN ranker on the paired labels d(t, a), using the feature registry
  computed from the same recall outputs.
- **Primary measures** (within task):
  - ranking quality over the candidates (NDCG);
  - pairwise accuracy on beneficial vs neutral or harmful pairs;
  - beneficial-replacement recall at 1;
  - activation regret against the best tested replacement.
- Each is compared with CTX's own ranking. Global AUROC is supplementary.
- This tests whether usefulness is *predictable from observable features at all* before any learner is built.

### 5.5 Advancement gate (proposal; frozen in A0's PREREG)

Proceed to A1 at scale (Gate 3) only if all of these hold. The thresholds are development hypotheses (§0.4),
finalized before outcomes are seen:
1. **Materiality:** net slot-4 headroom (beneficial minus harmful paired replacements, best per task) ≥ 8
   hidden-valid tasks among binding tasks in the diagnostic sample, and `headroom_vs_ACT` ≥ 12.
2. **Breadth:** slot-4 headroom > 0 in at least 4 families, with no single family contributing more than 50 %.
3. **Predictability:** the best leave-one-family-out ranker beats CTX's ranking on within-task beneficial-replacement
   recall at 1 and on pairwise accuracy. The margins are fixed at A0's freeze.
4. **Integrity:** every count is 0 (corrected-backend ACT baseline consistency, determinism, exam state, budget
   violations). Under the corrected backend, ACT need not reproduce the historical row (§0.1).

Otherwise the next work follows the taxonomy. Combination failures point to sequential full-set selection, after
single-slot work. Search failures point to MBX-S0 or speed. Acquisition and expressibility failures point to
knowledge acquisition and representation (studying, multi-hole abstractions, indexed joins), and to MBX-S0 and
strategy-guided acquisition. A0 failing to advance redirects MBX; it does not end it (§0.3).

---

## 6. MBX-A1: learned contextual activation (single learned slot)

Full numerics, API and tests are in the [learning contract](mbx-ii-learning-contract.md). In outline:

### 6.1 Integration and scope

The pipeline is `recall()` → shortlist → `activation_set()` → `activated()` → symbolic solve. MBX-A1 changes only
the activation decision. Admission, dependency storage, recall scope, exact-fit recall, consolidation, the search
algorithms and the number of slots (4) all stay unchanged. W_search and W_exec stay separate.

- `recall` gains an optional structured return: per-candidate behavioral scores, outputs, execution success and
  charged cost, all of which it already computes. The default return is unchanged.
- An exact-fit recall uses the existing pathway. It makes no activation decision and produces no activation reward.
- With 4 or fewer eligible candidates, all are activated and no learning decision is recorded. That includes the
  forced exactly-4 case.

### 6.2 Three anchors and one learned slot

ACT's top 3 are kept. MBX chooses the fourth from shortlist ranks 3..N−1 (zero-indexed; N ≤ 24):

```
baseline_score(a) = 1 − rank(a)/(N − 1)                (N = 1: 1)
learned_score(a)  = q_util(x(t, a))   if support(t, a) ≥ s_min, else 0
score(a)          = baseline_score(a) + α · learned_score(a),   α = 0.5
```

With zero weights (or no support) the greedy choice is rank 3, which is ACT's own fourth memory. **Zero-weight MBX
reproduces ACT outside exploration**, and a test asserts it.

### 6.3 Representation

- **Input.** The draft registry: 256 dimensions in Q12, covering task, memory, relationship, reasoning/context and
  validity features ([feature schema](mbx-ii-feature-schema.md)).
- **Projection.** 4096 cells, each with 12 distinct inputs and fixed signs ±1, generated once from a versioned
  SplitMix64 stream and stored with its checksum:

  h_j = Σ_i sign_{j,i} · x[idx_{j,i}]

- **Code.** K = the top 128 positive h_j, ties broken by ascending cell index. If fewer than 128 are positive, fewer
  are kept. If none is positive, or the observation is invalid, MBX abstains and the baseline order is used.
- **Diagnostics before any performance claim:** the active-count distribution, cell utilization, overlap for similar
  vs dissimilar observations, collisions, sensitivity to irrelevant perturbations, repeat stability, and encoding
  work.

### 6.4 Heads, targets, updates (single timescale)

- Prediction: q_h(x) = clamp(Σ_{j∈K} w_h[j] / |K|, −1, 1), with the bias fixed at 0 and the weights initialized
  to 0.
- **Use head:** target u = 1 if the accepted visible-valid program calls the learned-slot memory, directly or through
  a dependency, and 0 after a normal, adequately executed attempt. The target is unavailable after infrastructure
  errors.
- **Utility head:** RAW reward = success − 0.1 · min(1, charged work / allowance). This is about +0.98 for an early
  solve and −0.10 for an exhausted failure. Variants (§0.5): ADV, where the target is reward − V(task) from a
  task-only value head predicted before its own update; and CF, a development diagnostic that uses matched-branch
  differences against ACT's fourth memory. The online target is frozen before confirmation.
- **Use head:** auxiliary in A1. It is learned and reported, but it does not affect selection.
- **Update** (each head with its own target, only for the selected learned-slot action, only on active cells):
  δ = r − q, then w[j] ← clip(w[j] + η·δ, −2, 2) with η = 0.05. Each update moves the unclipped prediction by η·δ,
  independently of |K|.
- **Support:** n[j] counts updates per cell. support(t, a) is the mean of n[j] over K. s_min is set in development,
  then frozen.

### 6.5 Exploration and logging

- ε-greedy during learning only, ε = 0.20, uniform over the M fourth-slot candidates. P(greedy) = 1 − ε + ε/M and
  P(other) = ε/M.
- Each decision logs the candidate pool, greedy and selected actions, the exploration flag, propensity, observation
  digest and predicted values.
- The RNG is a per-REI versioned stream in the checkpoint.
- In exams: no exploration, no updates, no RNG advance, fully deterministic decisions.

### 6.6 What A1 deliberately leaves out

- delayed credit (eligibility traces, A3);
- fast/slow compartments (A2);
- multiple learned slots and sequential full-set selection;
- teacher-student interaction;
- cross-compartment links.

Each is a separate, ablated step.

**Two additions to the specification**, both since adopted (§0.5, §0.7):
- **Utility-head confound.** Reward depends mostly on the *task* (difficulty), not on the fourth memory. Ranking
  compares candidates for the same task, so a purely task-level component would cancel. Through a shared sparse code,
  though, it adds noise to every candidate's score. Hence the ADV variant.
- **Label volume.** CTX-1b had about 30 activated-memory uses per stream across all four slots. The fourth slot alone
  will see far fewer. A1's development screen must report learning events per head per session, and a learning curve
  that responds to reward on controlled synthetic feedback (Gate 2), before any stream experiment.

---

## 7. Comparison plan

The common conditions:
- CTX vocabulary `local`, recall scope `all`, 4 slots, the same top-24 shortlist and three anchors;
- identical recall and recall charge, solver, deterministic allowance, streams and session protocol;
- identical observations and feedback for every learned selector, with no extra training experiences for MBX.

| arm | fourth-slot choice | learns? |
|---|---|---|
| **B0** historical ACT | rank 3 (top-four activation) | no |
| **B1** matched random slot | uniform over ranks 3..N−1 | no |
| **B2** historical utility | smoothed per-memory (uses + 1)/(activations + 2) with the baseline prior; unseen memories at the prior | counts |
| **B3** episodic kNN | Jaccard/L1 over the same 256 features; mean reward of the 5 nearest earlier (observation, action) events; bounded store | memorizes |
| **B4** LinUCB | shared linear model on the same 256 features; UCB bonus; memory and computation charged | yes |
| **B5** dense associative learner | the same heads and update rule, linear on x (no expansion) | yes |
| **B6** (addition) HEUR+ | LIFE-2's `Rei.select` score as a fixed ranker | no |
| CTX RAND | the original policy, reported as a historical baseline (its pool differs) | no |
| **M1** MBX-A1 | §6 | yes |

- **Matched computation.** All controller operations are charged in the new counters (§8) under the same task
  allowance. B4's d² operations, B3's comparisons and M1's projection are all counted. Each arm reports its controller
  share of the allowance (the target for M1 is < 2 %).
- **Primary comparison** (spec 17.3): M1 against the strongest non-MBX baseline, chosen on development material
  before the freeze. The direct M1 − ACT comparison is reported too.
- **Two tracks:** matched deterministic work, and matched strict wall clock (inference time, total and trajectory
  time, peak RAM).
- **Metrics:**
  - primary: hidden-valid L1-L3 on returning contexts, without double-counting cold-start and learning tasks;
  - secondary: cold-start recurrence, new contexts, negative transfer, controls, learning speed, slot usefulness
    (precision of the learned slot), wrong generalizations, work, time, memory, growth with library size, adaptation
    after context switches, recovery after interference.

---

## 8. Budget integration

- **New versioned counters.** Proposed for `rei/work.py`, by migration, *after* the Gate 0 fixes, by the main
  session; this proposal does not edit `work.py`:
  - `mbx_features`: predicate evaluations and elements scanned;
  - `mbx_project`: signed additions, 12 per cell touched;
  - `mbx_select`: comparisons in top-k selection;
  - `mbx_score`: weight reads per head;
  - `mbx_rank`: candidate comparisons.

  Additional program executions keep using `executions` and `visits_logical`. Rates are calibrated by regression on
  the standard machine, as WORK-1 did. No clock reads are used as a proxy.
- **One shared allowance.** Retrieval, MBX inference, activation and search all draw from the task's allowance. MBX
  never enlarges it. When too little remains: stop optional features, fall back to ACT's choice if enough work is
  left, and otherwise follow the standard solver rules. Nothing found beyond the allowance is returned.
- **Learning cost.** Updates between tasks are recorded under `mbx_learn` and included in full-trajectory computation
  comparisons. They are not charged to task allowances, by analogy with consolidation. Counterfactual or study probes
  would need an explicit matched allowance for every arm.

---

## 9. Ablations of each mechanism

Each ablation changes one thing, on development material, with the charged budget held fixed. Gate 5 runs the
attribution ablations on the A1 result.

| # | mechanism | variant | question | stage |
|---|---|---|---|---|
| X1 | sparse expansion | B5 (linear on x) | does the expansion beat raw features? (the FlyHash lesson) | A1 |
| X2 | competition | dense code (all positive h_j, no top-k) | is it sparsity or projection? | A1 |
| X3 | competition rule | adaptive global threshold (graded, APL-like: the smallest threshold keeping ≤ 128 active) vs top-k | does the exact rule matter? | A1 |
| X4 | sparseness level | k ∈ {32, 128, 512}; fan-in ∈ {6, 12, 24} | sensitivity | A1 |
| X5 | signed connections | all +1 | do inhibitory-like inputs matter? | A1 |
| X6 | prediction error | Hebbian Δw = η·r (no −q) | is error-correction needed? | A1 |
| X7 | locality | update all cells | does locality limit interference? | A1 |
| X8 | heads | rank by use head vs utility head; advantage variant | which target ranks better? | A1 |
| X9 | prior | α → ∞ (learned only) vs α = 0.5 | how much is inherited from similarity? | A1 |
| X10 | exploration | ε = 0 | is exploration needed under bandit feedback? | A1 |
| X11 | support gate | s_min = 0 | does the gate prevent noise-driven overrides? | A1 |
| X12 | sham | rewards permuted within a session | must fall to ACT (else leakage or bug) | A1 |
| X13 | fast/slow | single vs fast+slow; decay variants; context suppression | does the split reduce forgetting and negative transfer? | A2 |
| X14 | consolidation support | slow updates without the 3-distinct-experience support | does support gating protect the slow memory? | A2 |
| X15 | eligibility traces | delayed credit on/off; bounded per-outcome credit | does credit through dependencies help? | A3 |
| X16 | valence pair | approach/avoid heads vs a single head | do opposing compartments help? | later |

---

## 10. Continual adaptation, forgetting, negative transfer and generalization

- **Adaptation:**
  - slot precision and solves per session;
  - sessions needed after a context switch to regain baseline precision;
  - curves against store size.
- **Forgetting:** freeze a copy after contexts X and Y, continue through Z and W, and compare the copy with the
  continued learner on the same returning tasks from the same checkpoints (in exams). Report a forgetting index per
  head (and per compartment in A2).
- **Negative transfer:**
  - new contexts and controls against ACT;
  - a development **distractor stream** (memories similar in output but useless);
  - a **shift test** (weights trained on one family set, run frozen on a disjoint set must not fall below ACT).
- **Generalization:**
  - to memories never seen in training (age 0, by the action-conditioned encoding);
  - across families (leave-one-family-out);
  - across store compositions (different stream orders).
- **Adversarial suite (from the specification):** very large libraries, many similar but useless memories, abrupt
  context changes, contradictory associations, a new useful memory with no history, missing features, costly nested
  abstractions, an exhausted controller budget, no valid opportunity, combination-dependent utility.

---

## 11. New concepts and procedures without architectural retraining

- A memory is described by its program, dependencies, history and its behavior on the current task, never by its
  identity. A memory acquired a moment ago is scored by the existing weights.
- Newly consolidated vocabulary enters through operator-category histograms and structural counts. The registry's
  dimensions are fixed and versioned, and reserved dimensions are never silently repurposed.
- The projection never changes, so new knowledge requires neither re-encoding nor retraining.
- Memory ids are used only for lookup, logging and tie-breaking, never as predictive features.

---

## 12. Integration points in REI's code

| where | function | planned change |
|---|---|---|
| `rei/context.py` | `configure` | `act='mbx'` (and baseline modes); the controller instance in `rei.ctx`, owned by this REI only |
| `rei/context.py` | `recall` | an optional structured candidate return (outputs, per-memory scores, execution success, charged cost); default unchanged |
| `rei/context.py` | `activation_set` | for `'mbx'`: anchors = ranked[:3]; fourth = `controller.choose_activation(...)`; validated against the pool |
| `rei/context.py` | `activated` | unchanged (W_search/W_exec preserved) |
| `rei/context.py` | `set_session` | the boundary event (later: A2 decay, MBX-C) |
| `rei/solver.py` | `Rei._solve_ctx` | build the learner-facing view; record the pending `CognitiveDecision` |
| new runner event | `Rei.mbx_observe(outcome)` | called by the runner after every *learning-phase* solve, solved or not (`Rei.learn` is not called on failures) |
| `rei/solver.py` | `Rei.exam` | freeze the controller; discard pending decisions; the RNG does not advance |
| experiment runners | `fingerprint` | a 6th component: the MBX state hash (weights, support, RNG, history, pending events) |
| `rei/work.py` | `COUNTERS`, `RATES`, `CLOCK_COUNTER` | the `mbx_*` counters (main session, after Gate 0) |
| new `rei/mbx/` | `config`, `types`, `features`, `domains/integer_lists`, `sparse`, `plasticity`, `state`, `controller`, `credit`, `budget`, `telemetry`, `compartments/*`, `baselines/*`, `tests/` | the specification's layout; inactive compartments are interfaces only |
| new `experiments/MBX-A0-headroom/`, `MBX-A1-activation/`, `MBX-A2-timescales/`, `MBX-S1-strategy/` | runners | derived by *copy* from `experiments/CTX-1b-context/run.py`, which stays frozen |
| `rei/study.py` | `enqueue`, study step | later (MBX-L) |
| `native/` | — | later (§14); untouched now |
| `engine/`, `imported/` | — | pinned; only called |

---

## 13. Failure modes

| failure mode | detection or mitigation |
|---|---|
| no selection headroom (ORACLE-1-like) | A0 gate; redirect by taxonomy |
| usefulness not predictable from features | A0 feature-sufficiency check |
| too few learning events for the fourth slot | Gate 2 synthetic-feedback test; events per session reported; longer streams if needed |
| utility head learns task difficulty | ranking is within-task; advantage variant (X8) |
| selection bias under bandit feedback | ε-greedy with recorded propensities; IPS estimates report effective sample size |
| degenerate or colliding codes | §6.3 diagnostics before performance runs |
| learns recency or frequency, not relevance | B2 must be beaten |
| expansion adds nothing | B5 / X1; the better mechanism is adopted (Gate 5) |
| family concentration (CTX-1b) | A0 breadth gate; family-level reporting; more streams |
| hidden leakage | learner-facing view; regression test that injects hidden fields; X12 sham |
| exam mutation | 6th fingerprint component; RNG frozen in exams |
| non-determinism, process-history dependence | integer core, explicit rounding, versioned RNG, no charge-changing caches; cross-process tests with different histories |
| controller overhead eats the gain | free-controller development variant; < 2 % target; Rust port of hot paths |
| a negative weight treated as prohibition | weights only reorder within the pool; the anchors and the symbolic engine are untouched |
| self-confirming loops (later compartments) | no update without an independently observed outcome |

---

## 14. Preregistration proposals and later stages

The A0 and A1 decision rules, A2/A3 and MBX-S1 are specified in the
[experiment roadmap](mbx-ii-experiment-roadmap.md). In brief:

- **A0** decides direction (§5.5).
- **A1** adopts for new forks only if all of these hold:
  - returning L1-L3 improves over the primary baseline in aggregate and in a majority of 12-16 families (§0.7), with
    more positive than negative family effects;
  - the improvement is at least 10 % relative, or at least +4 tasks over the experiment when baseline counts are low;
  - no degradation on new contexts or controls;
  - zero integrity failures;
  - controller share < 2 % or a measured, accepted tradeoff.

  Parsimony: if B2-B5 meet the rule and M1 does not beat them, that baseline is the recommendation and MBX is
  recorded as negative.
- **MBX-S1** (strategy schedules) starts only after A1's interface is validated and the S0 strategy-headroom
  diagnostic ([draft](mbx-s0-strategy-headroom.md)) shows headroom. S0 runs independently of A0.

**Gate 2 status (2026-12-19).** The reference learner is in `rei/mbx/`, isolated from the living solver (tested).
- **Components:**
  - typed schemas and exact Q12 arithmetic;
  - SplitMix64 streams;
  - the 256-feature registry (v0.2);
  - the signed 4096-cell projection with top-128 codes;
  - util, use (auxiliary) and value heads;
  - RAW, ADV and development-only CF targets;
  - ε-greedy with exact propensities;
  - exactly-once resolution and read-only exams;
  - checkpoint and version checks;
  - baselines B0-B5.
- **Tests:** 38 MBX tests (86 in the full suite), all passing.
- **First synthetic finding** (contract §15): within-task ranking is learned perfectly, but at the default α = 1/2
  and η = 0.05 the learned margin (0.08 after 200 events, 0.20 after 600) is too small to override the rank prior.
  Candidate codes within a task overlap about 75 %. α, η and the code overlap are therefore development-screening
  items, not settled defaults.

**Python first, Rust later.** Projection, top-k, sparse scoring, local updates, fixed-point arithmetic and
serialization move to the native core only after validation. Batch interfaces only (no per-cell calls). Exact
differential tests against the Python reference. End-to-end benefit is measured.

**The long-term goal** is a loop: experience → symbolic discovery → acquired executable knowledge → better cognitive
decisions → more discoveries → better future learning. Its test (Gate 8) separates:
1. accumulating knowledge;
2. learning a better fixed policy;
3. learning to acquire knowledge more efficiently;
4. repeated improvements in learning ability.

Only (4), with controls over multiple cycles, supports a recursive-improvement claim.

---

## 15. References

All were checked on 2026-12-19 (Crossref metadata; abstracts from PubMed, arXiv, Crossref or PMLR). Where only
title and venue could be checked, the entry says so. The verification notes live in this session group's shared
notes folder (`mbx-lit-verified.md`).

**Mushroom body: anatomy, coding, inhibition**
- Amin H, Apostolopoulou AA, Suárez-Grimalt R, Vrontou E, Lin AC (2020). Localized inhibition in the Drosophila mushroom body. *eLife* 9:e56954. doi:10.7554/eLife.56954
- Aso Y, Hattori D, Yu Y, et al. (2014a). The neuronal architecture of the mushroom body provides a logic for associative learning. *eLife* 3:e04577. doi:10.7554/eLife.04577
- Aso Y, Sitaraman D, Ichinose T, et al. (2014b). Mushroom body output neurons encode valence and guide memory-based action selection in Drosophila. *eLife* 3:e04580. doi:10.7554/eLife.04580
- Babadi B, Sompolinsky H (2014). Sparseness and expansion in sensory representations. *Neuron* 83(5):1213-1226. doi:10.1016/j.neuron.2014.07.035
- Caron SJC, Ruta V, Abbott LF, Axel R (2013). Random convergence of olfactory inputs in the Drosophila mushroom body. *Nature* 497(7447):113-117. doi:10.1038/nature12063
- Cohn R, Morantte I, Ruta V (2015). Coordinated and compartmentalized neuromodulation shapes sensory processing in Drosophila. *Cell* 163(7):1742-1755. doi:10.1016/j.cell.2015.11.019
- Hige T, Aso Y, Modi MN, Rubin GM, Turner GC (2015). Heterosynaptic plasticity underlies aversive olfactory learning in Drosophila. *Neuron* 88(5):985-998. doi:10.1016/j.neuron.2015.11.003
- Inada K, Tsuchimoto Y, Kazama H (2017). Origins of cell-type-specific olfactory processing in the Drosophila mushroom body circuit. *Neuron* 95(2):357-367.e4. doi:10.1016/j.neuron.2017.06.039
- Lin AC, Bygrave AM, de Calignon A, Lee T, Miesenböck G (2014). Sparse, decorrelated odor coding in the mushroom body enhances learned odor discrimination. *Nat Neurosci* 17(4):559-568. doi:10.1038/nn.3660
- Litwin-Kumar A, Harris KD, Axel R, Sompolinsky H, Abbott LF (2017). Optimal degrees of synaptic connectivity. *Neuron* 93(5):1153-1164.e7. doi:10.1016/j.neuron.2017.01.030
- Liu X, Davis RL (2009). The GABAergic anterior paired lateral neuron suppresses and is suppressed by olfactory learning. *Nat Neurosci* 12(1):53-59. doi:10.1038/nn.2235
- Modi MN, Shuai Y, Turner GC (2020). The Drosophila mushroom body: from architecture to algorithm in a learning circuit. *Annu Rev Neurosci* 43:465-484. doi:10.1146/annurev-neuro-080317-0621333
- Papadopoulou M, Cassenaer S, Nowotny T, Laurent G (2011). Normalization for sparse encoding of odors by a wide-field interneuron. *Science* 332(6030):721-725. doi:10.1126/science.1201835
- Prisco L, Deimel SH, Yeliseyeva H, Fiala A, Tavosanis G (2021). The anterior paired lateral neuron normalizes odour-evoked activity in the Drosophila mushroom body calyx. *eLife* 10:e74172. doi:10.7554/eLife.74172
- Turner GC, Bazhenov M, Laurent G (2008). Olfactory representations by Drosophila mushroom body neurons. *J Neurophysiol* 99(2):734-746. doi:10.1152/jn.01283.2007

**Dopamine, prediction error, timing, memory phases**
- Aso Y, Rubin GM (2016). Dopaminergic neurons write and update memories with cell-type-specific rules. *eLife* 5:e16135. doi:10.7554/eLife.16135
- Benna MK, Fusi S (2016). Computational principles of synaptic memory consolidation. *Nat Neurosci* 19(12):1697-1706. doi:10.1038/nn.4401
- Bennett JEM, Philippides AO, Nowotny T (2021). Learning with reinforcement prediction errors in a model of the Drosophila mushroom body. *Nat Commun* 12:2569. doi:10.1038/s41467-021-22592-4
- Eschbach C, Fushiki A, Winding M, et al. (2020). Recurrent architecture for adaptive regulation of learning in the insect brain. *Nat Neurosci* 23(4):544-555. doi:10.1038/s41593-020-0607-9
- Felsenberg J (2021). Changing memories on the fly: the neural circuits of memory re-evaluation in Drosophila melanogaster. *Curr Opin Neurobiol* 67:190-198. doi:10.1016/j.conb.2020.12.003
- Felsenberg J, Barnstedt O, Cognigni P, Lin S, Waddell S (2017). Re-evaluation of learned information in Drosophila. *Nature* 544(7649):240-244. doi:10.1038/nature21716
- Felsenberg J, Jacob PF, Walker T, et al. (2018). Integration of parallel opposing memories underlies memory extinction. *Cell* 175(3):709-722.e15. doi:10.1016/j.cell.2018.08.021
- Gerstner W, Lehmann M, Liakoni V, Corneil D, Brea J (2018). Eligibility traces and plasticity on behavioral time scales: experimental support of neoHebbian three-factor learning rules. *Front Neural Circuits* 12:53. doi:10.3389/fncir.2018.00053
- Handler A, Graham TGW, Cohn R, et al. (2019). Distinct dopamine receptor pathways underlie the temporal sensitivity of associative learning. *Cell* 178(1):60-75.e19. doi:10.1016/j.cell.2019.05.040
- Izhikevich EM (2007). Solving the distal reward problem through linkage of STDP and dopamine signaling. *Cereb Cortex* 17(10):2443-2452. doi:10.1093/cercor/bhl152
- Jiang L, Litwin-Kumar A (2021). Models of heterogeneous dopamine signaling in an insect learning and memory center. *PLoS Comput Biol* 17(8):e1009205. doi:10.1371/journal.pcbi.1009205
- Kumaran D, Hassabis D, McClelland JL (2016). What learning systems do intelligent agents need? Complementary learning systems theory updated. *Trends Cogn Sci* 20(7):512-534. doi:10.1016/j.tics.2016.05.004
- Pascual A, Préat T (2001). Localization of long-term memory within the Drosophila mushroom body. *Science* 294(5544):1115-1117. doi:10.1126/science.1064200
- Schultz W, Dayan P, Montague PR (1997). A neural substrate of prediction and reward. *Science* 275(5306):1593-1599. doi:10.1126/science.275.5306.1593
- Springer M, Nawrot MP (2021). A mechanistic model for reward prediction and extinction learning in the fruit fly. *eNeuro* 8(3):ENEURO.0549-20.2021. doi:10.1523/ENEURO.0549-20.2021
- Zhao C, Widmer YF, Diegelmann S, Petrovici MA, Sprecher SG, Senn W (2021). Predictive olfactory learning in Drosophila. *Sci Rep* 11:6795. doi:10.1038/s41598-021-85841-y

**Fly-inspired algorithms, continual learning, bandits, episodic control, algorithm selection**
- Agrawal S, Goyal N (2013). Thompson sampling for contextual bandits with linear payoffs. *ICML*, PMLR 28(3):127-135. arXiv:1209.3352
- Blundell C, Uria B, Pritzel A, et al. (2016). Model-free episodic control. arXiv:1606.04460
- Chu W, Li L, Reyzin L, Schapire RE (2011). Contextual bandits with linear payoff functions. *AISTATS*, PMLR 15:208-214 (title and venue verified; abstract not read)
- Dasgupta S, Stevens CF, Navlakha S (2017). A neural algorithm for a fundamental computing problem. *Science* 358(6364):793-796. doi:10.1126/science.aam9868
- Dasgupta S, Sheehan TC, Stevens CF, Navlakha S (2018). A neural data structure for novelty detection. *PNAS* 115(51):13093-13098. doi:10.1073/pnas.1814448115
- French RM (1999). Catastrophic forgetting in connectionist networks. *Trends Cogn Sci* 3(4):128-135. doi:10.1016/S1364-6613(99)01294-2
- Kirkpatrick J, Pascanu R, Rabinowitz N, et al. (2017). Overcoming catastrophic forgetting in neural networks. *PNAS* 114(13):3521-3526. doi:10.1073/pnas.1611835114
- Kotthoff L (2016). Algorithm selection for combinatorial search problems: a survey. In *Data Mining and Constraint Programming*, LNCS, pp. 149-190. doi:10.1007/978-3-319-50137-6_7 (journal version: *AI Magazine* 35(3):48-60, 2014, doi:10.1609/aimag.v35i3.2460)
- Li L, Chu W, Langford J, Schapire RE (2010). A contextual-bandit approach to personalized news article recommendation. *WWW*, pp. 661-670. doi:10.1145/1772690.1772758
- McCloskey M, Cohen NJ (1989). Catastrophic interference in connectionist networks: the sequential learning problem. *Psychology of Learning and Motivation*, pp. 109-165. doi:10.1016/S0079-7421(08)60536-8 (metadata only; volume number not returned by Crossref)
- Pritzel A, Uria B, Srinivasan S, et al. (2017). Neural episodic control. *ICML*, PMLR 70:2827-2836. arXiv:1703.01988
- Rice JR (1976). The algorithm selection problem. *Advances in Computers* 15:65-118. doi:10.1016/S0065-2458(08)60520-3 (metadata only)
- Ryali CK, Hopfield JJ, Grinberg L, Krotov D (2020). Bio-inspired hashing for unsupervised similarity search. *ICML*, PMLR 119:8295-8306. arXiv:2001.04907
- Shen Y, Dasgupta S, Navlakha S (2023). Reducing catastrophic forgetting with associative learning: a lesson from fruit flies. *Neural Comput* 35(11):1797-1819. doi:10.1162/neco_a_01615 (preprint: arXiv:2107.07617)
- Xu L, Hutter F, Hoos HH, Leyton-Brown K (2008). SATzilla: portfolio-based algorithm selection for SAT. *J Artif Intell Res* 32:565-606. doi:10.1613/jair.2490
- Zenke F, Poole B, Ganguli S (2017). Continual learning through synaptic intelligence. *ICML*, PMLR 70:3987-3995. arXiv:1703.04200

**Program synthesis and library learning**
- Balog M, Gaunt AL, Brockschmidt M, Nowozin S, Tarlow D (2017). DeepCoder: learning to write programs. *ICLR*. arXiv:1611.01989
- Bowers M, Olausson TX, Wong L, et al. (2023). Top-down synthesis for library learning. *Proc. ACM Program. Lang.* 7(POPL):1182-1213. doi:10.1145/3571234
- Cao D, Kunkel R, Nandi C, Willsey M, Tatlock Z, Polikarpova N (2023). babble: learning better abstractions with e-graphs and anti-unification. *Proc. ACM Program. Lang.* 7(POPL):396-424. doi:10.1145/3571207
- Chollet F (2019). On the measure of intelligence. arXiv:1911.01547
- Ellis K, Wong C, Nye M, et al. (2021). DreamCoder: bootstrapping inductive program synthesis with wake-sleep library learning. *PLDI*, pp. 835-850. doi:10.1145/3453483.3454080
- Grand G, Wong L, Bowers M, et al. (2024). LILO: learning interpretable libraries by compressing and documenting code. *ICLR*. arXiv:2310.19791 (venue from the arXiv comment)
- Odena A, Shi K, Bieber D, Singh R, Sutton C, Dai H (2021). BUSTLE: bottom-up program synthesis through learning-guided exploration. *ICLR*. arXiv:2007.14381
- Shi K, Dai H, Ellis K, Sutton C (2022). CrossBeam: learning to search in bottom-up program synthesis. *ICLR*. arXiv:2203.10452 (venue from the arXiv comment)
- Wong C, Ellis K, Tenenbaum JB, Andreas J (2021). Leveraging language to learn program abstractions and search heuristics. *ICML*, PMLR 139:11193-11204. arXiv:2106.11053

---

## 16. Open questions for the owner

**Resolved by Astra's review (2026-12-19), §0:** custodian access and replay (1); analyst-side references (2);
utility target (3: RAW, ADV and a development-only CF, chosen before confirmation); longer streams (4, approved);
counter migration (6: after Gate 0, a separate versioned migration); family count (7: investigate 12-16); starting
Gate 2 (8, approved, isolated). Feature definitions (5) are refined in registry v0.2. The original questions are
kept below for the record.

1. **A0 data access.** The CTX-1b checkpoints and hidden cases are under `D:\automata-eval\` (custodian). Who runs
   A0's branches and hidden scoring there? Is within-session pre-task reconstruction by deterministic replay
   acceptable, given that only session-boundary checkpoints exist?
2. **Analyst-side reference solutions.** May A0 use authors' reference solutions on *development* material to
   classify acquisition and expressibility failures, offline and never fed to REI? Without them those classes
   collapse into "unknown".
3. **Utility target.** Keep the specification's raw reward, or add the advantage variant (reward − V(task)) as the
   primary utility target, if development shows that task difficulty dominates the utility head?
4. **Fourth-slot label volume.** If the Gate 2/3 development screen shows too few learning events per stream, are
   longer streams or more sessions acceptable in A1, rather than more learned slots?
5. **Feature registry details.** "Compatibility with currently active knowledge" and "useful intermediate shape" are
   operationalized in the draft schema. Do these definitions match the intent?
6. **Counter migration.** When can the `mbx_*` counters be added to `rei/work.py` relative to the Gate 0 fixes?
7. **Family criterion and power.** "Majority of families" (≥ 5 of 8) repeats CTX-1b's criterion. How many sealed
   families and streams should A1 have (the proposal is 8 families, 8 streams, 5 seed combinations)?
8. **Starting implementation.** Gate 0 allows isolated unit work in parallel. Should Gate 2 (encoder, projection,
   heads, numerics, checkpoint and determinism tests on synthetic feedback) start now, in its own session, while the
   accounting fixes land?
