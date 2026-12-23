# Literature review: development, curricula and self-improvement for REI (2026-12-20)

**Purpose.** The advisor asked for a systematic review before any irreversible architectural commitment (strategy note
relayed 2026-12-20). This is a structured review of five areas, each with key claims, what plausibly transfers to REI
and what does not, followed by a map onto REI's own results and a ranked list of preregistrable experiments.

**Citation discipline.** Every work below was checked on 2026-12-20 against a primary record: the arXiv API (title,
authors, date, comment), Crossref (DOI), or OpenAlex (title, authors, venue, abstract). Claims about a work paraphrase
its abstract unless stated otherwise. Works already in `docs/paper/refs.bib` are marked (bib). Statements labelled
**[general knowledge]** were not checked against a source and need checking before reuse.

**What REI is, for the "transfers / does not transfer" columns.** A deterministic symbolic program searcher with no
neural model and no gradient training; fixed work budgets in reference seconds; a growing library of named
abstractions; contextual procedural memory; tasks in graded families (L0-L3 plus controls).

## 1. Curriculum and ordering effects

| work | key claim (from the abstract) | record |
|---|---|---|
| Bengio, Louradour, Collobert, Weston, *Curriculum learning*, ICML 2009 | Presenting examples in a meaningful order, gradually more concepts and more complex ones, can improve generalization; hypothesized as a continuation method for non-convex training | doi 10.1145/1553374.1553380 |
| Zaremba and Sutskever, *Learning to Execute*, 2014 | LSTMs learned to evaluate short programs only with curriculum learning; conventional curriculum learning proved ineffective, and a new variant improved performance in all conditions | arXiv 1410.4615 |
| Kumar, Packer and Koller, *Self-Paced Learning for Latent Variable Models*, NeurIPS 2010 | Training data should be presented in an order of easiness; since easiness is not given, each iteration jointly selects easy samples and learns parameters | OpenAlex W2132984949 (no DOI) |
| Matiisen, Oliver, Cohen and Schulman, *Teacher-Student Curriculum Learning*, 2017 | A teacher chooses subtasks where the student's learning curve is steepest, and revisits tasks whose performance degrades (forgetting) | arXiv 1707.00183 |
| Hacohen and Weinshall, *On the Power of Curriculum Learning in Training Deep Networks*, ICML 2019 | Analyzes curriculum (non-uniform mini-batch sampling by difficulty) for CNNs, with difficulty scored by transfer or by self-tutoring | arXiv 1904.03626 |

- **Transfers to REI.** The ordering question itself: REI's curriculum is fixed easy-to-hard (L0 to L2 while
  learning). Zaremba and Sutskever's finding that a naive easy-to-hard curriculum can fail while a modified one helps is
  a direct warning against assuming that REI's order is right. Teacher-student "steepest progress" selection and
  self-paced "easy first by the learner's own measure" are both definable for REI with its own signals (solve, work
  spent, exhaustion), with no gradients.
- **Does not transfer.** The proposed mechanisms (continuation of a non-convex loss, mini-batch scheduling) are about
  gradient training. REI has no loss surface; any effect of order in REI comes from what is in the library and memory
  when a task is attempted.

## 2. Open-ended and co-evolutionary development

| work | key claim | record |
|---|---|---|
| Wang, Lehman, Clune and Stanley, *POET*, 2019 | Co-generates environments and agents, with solutions transferring between them (bib) | arXiv 1901.01753 |
| Wang et al., *Enhanced POET*, ICML 2020 | Adds a domain-general novelty measure for new challenges and an efficient goal-switching heuristic; with external innovations, the most open-ended demonstration to date (by the authors' account) | arXiv 2003.08536 |
| Zhang, Lehman, Stanley and Clune, *OMNI*, 2023 | Learning progress alone leaves many learnable but uninteresting tasks; foundation models serve as a model of interestingness, and this outperforms uniform sampling or learning progress alone | arXiv 2306.01711 |
| Campero et al., *AMIGo*, ICLR 2021 | A goal-generating teacher proposes adversarially motivated intrinsic goals, constructively adversarial, to train a goal-conditioned student without extrinsic reward | arXiv 2006.12122 |

- **Transfers.** Goal switching (solutions to one challenge tried on another) maps onto REI's activation of memories
  in new contexts. "Learnable but not trivial" task generation (AMIGo's teacher, OMNI's filter) is the right shape for
  a REI task generator, if REI ever generates its own tasks. POET-style transfer is what CTX-1b measured descriptively.
- **Does not transfer.** OMNI's interestingness model is a foundation model, excluded from REI's runtime by design.
  AMIGo and POET train neural policies with reinforcement learning. REI also does not generate its own tasks today, so
  open-endedness in these papers' sense is not yet testable in REI.

## 3. Abstraction learning and learned search in program synthesis

| work | key claim | record |
|---|---|---|
| Ellis et al., *DreamCoder*, PLDI 2021 | Wake-sleep library learning with a learned recognition model (bib) | doi 10.1145/3453483.3454080 |
| Bowers et al., *Stitch*, POPL 2023 | Corpus-guided top-down abstraction search, orders of magnitude faster than DreamCoder's (bib) | doi 10.1145/3571234 |
| Shi, Dai, Ellis and Sutton, *CrossBeam*, ICLR 2022 | A neural model learns a policy for combining previously explored programs in bottom-up search, trained on its own searches; explores much smaller portions of the program space | arXiv 2203.10452 |
| Wong, Ellis, Tenenbaum and Andreas, *LAPS*, ICML 2021 | Natural-language annotations guide joint learning of libraries and neural search models; inside DreamCoder, better libraries and search on three domains, even without language at test time | arXiv 2106.11053 |
| Cropper, *Forgetting to Learn Logic Programs* (Forgetgol), AAAI 2020 | Adding learned programs to background knowledge grows the hypothesis space; forgetting reduces it and sample complexity; selective forgetting beats remembering or forgetting everything over more than 10,000 tasks (bib) | arXiv 1911.06643 |

- **Negative transfer in library learning.** Forgetgol is the clearest verified statement that a growing library can
  hurt a symbolic learner. I did not find, in this pass, another verified study that measures negative transfer from
  library growth directly; this is a gap to close before submission, not evidence that none exists.
- **Transfers.** Libraries that widen search (Forgetgol) match REI's LIFE-1. CrossBeam's "learn from your own search
  traces which partial programs to combine" is a direction REI could take symbolically (statistics over its own
  traces), and it matches the composition limitation (24 zip-shaped tasks expressible but not found).
- **Does not transfer.** The recognition models (DreamCoder), learned search policies (CrossBeam) and language guidance
  (LAPS) are neural. REI's analogue would have to be a count-based or symbolic policy.

## 4. Intrinsic motivation by learning progress

| work | key claim | record |
|---|---|---|
| Oudeyer, Kaplan and Hafner, *Intrinsic Motivation Systems for Autonomous Mental Development*, IEEE TEC 2007 | Intelligent Adaptive Curiosity (IAC) pushes a robot toward situations that maximize its learning progress, neither too predictable nor too unpredictable; activity complexity increases autonomously | doi 10.1109/TEVC.2006.890271 |
| Baranes and Oudeyer, *R-IAC*, IEEE TAMD 2009 | Recasts IAC as active learning suited to spaces with large unlearnable subspaces; R-IAC performs far better than IAC where only a small subspace is learnable and nontrivial | doi 10.1109/TAMD.2009.2037513 |
| Gaven et al., *MAGELLAN*, 2025 | Language-model agents learn to predict their own competence and learning progress online, generalizing across related goals; the only method in their study to master a large, evolving goal space | arXiv 2502.07709 |

- **Transfers.** The principle (spend effort where progress is fastest, avoid both the trivial and the unlearnable)
  is directly applicable to REI's allocation of learning compute across tasks. R-IAC's point about large unlearnable
  regions matches REI's situation: most L3 tasks are out of reach, and the cascade-DEV result shows extra compute
  helps where it is spent.
- **Does not transfer.** MAGELLAN's competence predictor is a language model; REI would need a symbolic estimator
  (per-family solve and exhaustion statistics). IAC's region splitting assumes a continuous sensorimotor space.

## 5. Cognitive architectures and abstract-reasoning benchmarks

| work | key claim | record |
|---|---|---|
| Laird, Rosenbloom and Newell, *Chunking in Soar*, Machine Learning 1986 | Chunking acquires rules from goal-based experience, including search-control knowledge and macro-operators (bib) | doi 10.1007/BF00116249 |
| Anderson et al., *An Integrated Theory of the Mind* (ACT-R), Psychological Review 2004 | Modules place chunks in buffers read by a production system; subsymbolic processes guide rule selection, and much of learning tunes them (bib) | doi 10.1037/0033-295X.111.4.1036 |
| Hammer, Lofthouse and Wang, *The OpenNARS Implementation of the Non-Axiomatic Reasoning System*, AGI 2016 (LNCS) | Implementation of NARS, a reasoning system designed to work with insufficient knowledge and resources **[general knowledge for the description]** | doi 10.1007/978-3-319-41649-6_16 |
| Goertzel et al., *OpenCog Hyperon*, 2023 | A from-the-ground-up redesign of the OpenCog AGI framework | arXiv 2310.18318 |
| Nivel, Thórisson et al., *Bounded Recursive Self-Improvement* (AERA), 2013 | A system that models itself and its environment as experience accumulates, starting from a small seed, with value-driven scheduling of many reasoning threads | arXiv 1312.6764 |
| Franklin, Madl, D'Mello and Snaider, *LIDA*, IEEE TAMD 2014 | An architecture for attention, action selection and learning, grounded in cognitive science | doi 10.1109/TAMD.2013.2277589 |
| Rosenbloom, Demski and Ustun, *The Sigma Cognitive Architecture and System*, JAGI 2016 | Combines cognitive architectures and graphical models toward grand unification, generic cognition, functional elegance and efficiency | doi 10.1515/jagi-2016-0001 |

- **Transfers.** Soar's chunking is the closest classical analogue of REI's consolidation (learn reusable structure
  from successful problem solving). AERA's "bounded recursive self-improvement from a seed" is the closest statement of
  REI's long-term aim, and its emphasis on scheduling under resource bounds matches REI's work budgets. NARS's design
  premise (insufficient knowledge and resources) matches REI's fixed allowances.
- **Does not transfer, or untested.** None of these architectures reports the kind of controlled, budget-matched
  learning experiment REI runs, so they offer mechanisms, not evidence about REI's questions. ACT-R's and LIDA's
  grounding in human data has no counterpart in REI.

**Benchmarks usable for comparison with language models (all checked):**
- ARC (Chollet, arXiv 1911.01547) and ARC-AGI-2 (Chollet et al., arXiv 2505.11831): grids; need a grid extension in REI.
- ConceptARC (Moskvichev, Odouard and Mitchell, TMLR 2023, arXiv 2305.07141): ARC tasks organized by concept, for
  in-depth evaluation of whether a system grasped the concept; useful because REI's families are also concept-based.
- 1D-ARC-style evaluation (Xu et al., TMLR, arXiv 2305.18354): GPT-4 solved 13 of 50 of the simplest ARC tasks with
  textual grid encodings; object-based representations helped. One-dimensional variants are closer to REI's list format.
- List functions (Rule, MIT thesis 2020, hdl 1721.1/129232; BIG-bench, arXiv 2206.04615): direct format fit
  (`docs/research/external-benchmark-proposal.md`).

## 6. Map onto REI's results

| REI result (record) | what it says | closest literature | reading |
|---|---|---|---|
| STUDY-1 (`experiments/STUDY-1-studying-mode/RESULT.md`) | Revisiting unresolved tasks with larger budgets: −3 at L3; more inline time −5 | R-IAC (avoid unlearnable regions); TSCL (practice where progress is steepest) | Studying spent effort on tasks that were not near REI's frontier; the literature predicts this failure for effort aimed at unlearnable items |
| LIFE-1 (`experiments/LIFE-1-lifelong-transfer/RESULT.md`) | Ever-growing library: lifelong below fresh in 5 of 6 curricula, −21 | Forgetgol | Same mechanism as Forgetgol's motivation; LIFE-2's relevance plus forgetting did not meet its threshold, where Forgetgol reports a benefit at far larger scale |
| CARRY-1 (`experiments/CARRY-1-carryover/RESULT.md`) | No detectable beneficial carry-over; one early solve unlocked three later ones | curriculum (order decides what is available when) | Cascades make REI order-sensitive: a curriculum effect is plausible but unmeasured |
| AB-1 (`experiments/AB-1-recursive-abstraction/RESULT.md`) | Recursive abstraction compounds where it starts, in half the families | curriculum; self-paced learning | The loop needs early footholds; ordering or easier entry tasks could change where it starts |
| CTX-1b (`experiments/CTX-1b-context/RESULT.md`) | Not adopted; descriptive +13 on returning contexts, uneven | POET goal switching; ACT-R-style activation | Transfer of solutions across contexts helps sometimes; selection was not separated from random |
| MBX-S0 and cascade-DEV (`docs/status/2026-12-20-overnight.md`; MBX branch) | Per-task oracle schedule 119 below FIXED7 134 hidden-valid learning fits; compute dominates schedule choice | learning progress (allocate compute where progress is) | Allocation by schedule choice is weak; allocation of *amount* of compute across tasks is the untested lever |
| CAPABILITY-0 and STORE-GAP (MBX branch `fc5ea97`, `41d4e1d`) | Programs built with REI-best-only operators cannot be stored or consolidated; 5 distinct lost programs; exact translation available for the pair-row operators | Soar chunking (what is learned must be usable everywhere) | A plumbing gap, not a learning-theory question; fix before measuring development effects |
| LANG-2b I1 smoke (MBX branch `41d4e1d`, `experiments/LANG-2b/README.md`) | Body induction: 8 of 12 vs 3 of 12 (B0) on synthetic single-concept tasks at 1×; I1 at 1× beat B0 at 4× | CrossBeam (learn to construct from parts); learning from failure | The first positive signal for construction; synthetic and written for the smoke, so a mechanism check, not evidence |

## 7. Ranked preregistrable experiments

Each needs its own frozen plan, fresh sealed material for confirmation, the native backend under validated work
budgets, and the owner's approval for compute.

1. **LANG-2b Stage B (already preregistered, MBX `08db703`): body induction inside trajectories.**
   *Prediction:* I1 raises later hidden-valid L1-L3 solves over B0 at the same allowance on the frozen target set and
   on fresh families, with no loss on controls. *Builds on:* LANG-2b I1 smoke (8/12 vs 3/12, synthetic). *Must beat:*
   B0 at 4× allowance (the smoke's comparison) to show construction rather than compute.
2. **FAIL-LEARN-1: acquisition from failed single-concept tasks.** When a learning task fails, induce a candidate
   concept from partial or visible-fit programs (LANG-2b's local problems, CrossBeam-style reuse of explored parts),
   admit it only if it verifies on held visible cases. *Prediction:* concepts acquired per session rise and later
   L2-L3 solves rise. *Builds on:* acquirability (every unsolved exposure of a missing concept included a failed
   single-concept task). *Must beat:* FIXED7-style extra compute at matched total work (cascade-DEV: compute
   dominates schedule choice).
3. **LP-ALLOC-1: learning-progress allocation of learning compute.** A fixed total learning budget redistributed
   across tasks by a symbolic progress estimate (recent solve or near-solve per family, R-IAC-style avoidance of
   regions with no progress). *Prediction:* more acquired concepts and later solves than uniform allocation at equal
   total work. *Builds on:* cascade-DEV (FIXED7 +34 over FIXED from compute alone). *Must beat:* uniform FIXED7.
4. **CURRICULUM-1: ordering arms on identical task sets.** Arms: easy-to-hard (current), mixed (each session mixes
   levels, after Zaremba and Sutskever's combined strategy), random, and self-paced (REI attempts tasks in order of its
   own estimated easiness). *Prediction:* if cascades matter, order changes L2-L3 solves by more than the replicate
   spread (zero under work budgets), and mixed or self-paced is not worse than easy-to-hard. *Builds on:* CARRY-1
   cascade, AB-1 (compounds only where it starts). *Must beat:* the current easy-to-hard order.
5. **STORE-1: make constructed programs keepable.** Exact translation of pair-row programs to base operators, stage-tagged
   memories for the rest. *Prediction:* lost programs fall from 5 to 0 in replayed trajectories with no change in other
   rows, then a small positive effect on later solves. *Builds on:* STORE-GAP. *Must beat:* the current store (no
   harm on controls). An engineering prerequisite for 1-4.
6. **LIB-BOUND-2: use-based retention against negative transfer.** Keep library entries by recorded use in later
   solutions (Forgetgol-style selective forgetting), with a fixed library size. *Prediction:* lifelong minus fresh at
   or above −3 across curricula. *Builds on:* LIFE-1 (−21), LIFE-2 (−8, failed). *Must beat:* LIFE-2's design.
7. **XDOMAIN-1 pilot: list functions.** REI on the list-functions development split, then the evaluation split once,
   with and without learning on development tasks, beside plain enumeration and a small language model at matched
   compute. *Prediction:* learning on development tasks raises evaluation solves over no learning. *Builds on:* the
   external-benchmark proposal. *Must beat:* plain enumeration at matched work (baselines proposal (a)).

## 8. Gaps in this review

- No verified study of negative transfer from library growth beyond Forgetgol was found in this pass.
- NARS's description rests on general knowledge; its primary papers should be read.
- Curriculum results in symbolic program learning specifically (as opposed to neural training) were not found in this
  pass; REI's CURRICULUM-1 would be a contribution if none exist, and a replication if they do.
