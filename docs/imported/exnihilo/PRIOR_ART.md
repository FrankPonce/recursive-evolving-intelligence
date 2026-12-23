# EX NIHILO — Prior art, organised by bottleneck (2026-12-01)

A targeted, implementation-oriented review: not systematic, not a patent search. Sources came from Astra's literature
review plus Claude's knowledge. **Verified** means Claude checked the abstract on arXiv on 2026-12-01. Other entries are
well-known publications cited from memory; check details before quoting them in an application.

**Bottom line (shared with Astra):** the broad vision (grow intelligence from a seed, invent problems, abstractions,
worlds and learning mechanisms, preserve stepping stones, select for future productivity) is *not* original. Each
ingredient has decades of precedent. What may still be differentiated: (a) specific mechanisms, such as counterfactual
valuation of individual executable abstractions by the *distinctions* they enable, adversaries with legitimacy tests,
contested memory with an isolated memory-free lineage; (b) an integration that demonstrably works under one principle;
(c) a packaged, CPU-cheap, LLM-independent discovery tool. **Absence of an exact equivalent is not novelty.** Never claim
novelty for "value an invention by what it enables" alone: Huxley–Gödel Machine (below) already does that for agent lineages.

## 1. Key prior art

| Work | What it does | Borrow | Where EX NIHILO differs (claimed, unproven) |
|---|---|---|---|
| **AM / EURISKO** (Lenat, 1976–83); *Why AM and EURISKO appear to work* (Lenat & Brown, AI journal 1984) | Concept discovery by heuristics, heuristics about heuristics | **Semantic locality**: discovery works when small syntactic mutations map to meaningful concept changes. Our E5/E6/E7 results rediscovered this | Measured, adversary-checked novelty instead of hand-tuned interestingness |
| **OOPS** (Schmidhuber, 2004) | Ordered search where earlier solutions speed up later ones | Bias-optimal reuse of earlier programs; time-sharing between new search and reuse | Reuse chosen by measured downstream distinctions |
| **PowerPlay** (Schmidhuber 2011–13) — *verified* (arXiv 1112.5309) | Searches pairs (new task, modified solver); accept if the new solver solves all old tasks plus the new one and the old solver cannot | Joint invention of challenges and solver changes; **no forgetting** as an acceptance test; ranking by time/space cost | No external tasks needed for selection; partitions as the native measure |
| **AERA / Replicode** (Thórisson, Nivel et al., 2013–) | Small seed grows executable causal models; resource-aware scheduling | Executable causal models; explicit compute budgeting ("cognitive metabolism") | Evolutionary invention + counterfactual affordance valuation |
| **DreamCoder** (Ellis et al., PLDI 2021) | Wake–sleep: solve tasks, compress library, train neural guide on replays and dreams | Wake/sleep cycle (we have it); **dreams** (training the guide on imagined tasks); strong baselines | Selection by adjacent possible rather than compression; no supplied target tasks during exploration |
| **Stitch** (Bowers et al., POPL 2023) | Top-down library learning, orders of magnitude faster than DreamCoder's | Top-down pruning; **multi-argument abstractions** (our sleep only makes one-hole abstractions, a likely cause of missing binary concepts like halving) | — |
| **babble** (Cao et al., POPL 2023) — *verified* (arXiv 2212.04596) | Library learning modulo equational theory: e-graphs, equality saturation, e-graph anti-unification | Find common structure across syntactically different programs (H14) | Empirical equivalence on conditions vs a supplied theory |
| **Successor Options** (Ramesh, Tomar, Ravindran, IJCAI 2019) — *verified* (arXiv 1905.05731) | Options to **landmark** states of well-connected regions (not bottlenecks), via successor representations | "Landmark" abstractions in program space: entry points to dense regions of new behaviour (our distance arm is a crude version) | Program space instead of state space |
| **Novelty Search** (Lehman & Stanley, 2008/2011); **MAP-Elites** (Mouret & Clune, 2015); **Minimal Criterion Coevolution** (Brant & Stanley, 2017) | Search without objectives; illumination; coevolution under minimal criteria | Behaviour archives, niches; minimal criteria in place of reward | Partitions as behaviour descriptor; adversaries |
| **Evolvability Search** (Mengistu, Lehman, Clune, GECCO 2016) | Selects directly for the diversity of offspring behaviours | H12 baseline: "select for productive descendants" is established | Applied to languages/libraries, with counterfactual credit |
| **POET / Enhanced POET** (Wang et al., 2019; ICML 2020) | Coevolves environments and agents, transfers between them | Transfer between environment–agent pairs; open-endedness measures (ANNECS) | Worlds as program recipes and laws |
| **AutoML-Zero** (Real et al., ICML 2020) | Evolves learning algorithms from elementary maths | Baseline for "invents learning mechanisms" | — |
| **Huxley–Gödel Machine** (Wang, …, Schmidhuber, Oct 2025) — *verified* (arXiv 2510.21614) | Self-improving coding agents. Names the *metaproductivity–performance mismatch*; **clade metaproductivity (CMP)** aggregates descendants' benchmark performance to estimate an agent's self-improvement potential and guides tree search; beats prior methods with fewer CPU hours | **Value by descendants, aggregated over the lineage, instead of single paired replays.** Directly relevant to our noisy counterfactual credit (§2) | Unit is an executable abstraction / representation, not an LLM agent; measure is new distinctions, not a benchmark |
| **Hyperagents / DGM-H** (Zhang, …, Clune, Jiang, …, Mar 2026) — *verified* (arXiv 2603.19461) | Task agent + meta agent in one editable program, so the improvement procedure is itself improvable; meta gains (persistent memory, performance tracking) transfer across domains and accumulate across runs | Separation of task vs meta level; evidence that *memory and tracking* are the meta-improvements that transfer | LLM-free substrate |
| **Darwin Gödel Machine** (Zhang et al., 2025); **Gödel Machine** (Schmidhuber, 2003) | Open-ended self-modifying agents; provably optimal self-rewrites | Archive-based open-ended self-improvement | — |
| **Assembly Theory** (Sharma et al., Nature 2023) | Complexity as the shortest assembly history with reuse | Formalise invention lineages: assembly index of an abstraction = minimal build steps from base ops with reuse | Contested claims; use only as a representation of lineages |
| **AlphaEvolve / FunSearch** (DeepMind 2023–25) | LLM-guided evolutionary program search with automated evaluators | Commercial proof that known ingredients + evaluators sell | We are LLM-free inside the engine |

## 2. Mapping to observed EX NIHILO bottlenecks

| Bottleneck (evidence) | Relevant prior art | Concrete next step |
|---|---|---|
| **Counterfactual credit is noise.** 200-trial × 2-rep leave-one-out: between-entry variance of credit 4.04 vs 4.43 expected from noise alone, reliability ≈ 0; main-run signals do not predict it (r ≈ 0.0–0.1); free re-derivation count does, a little (r = 0.31). Replays were 40% of a lineage's cost (`results/scaffold-pilot-2026-12-01/store-*.json`) | HGM (aggregate over descendants), OOPS | (1) Measure reliability vs replay length/reps before building anything. (2) **Natural-experiment credit**: every episode imports a different set (randomised untested/revival slots), so regress the episode's native gain over its control on import indicators, pooled over all episodes (a CMP-like aggregate at zero extra cost). (3) Sequential testing only once a reliable estimator exists |
| **Memory ≈ sham** (L-P: full − sham +0.33 [−0.67, 1.33]) | Evolvability search; DreamCoder dreams; Successor Options | Scaffolding decomposition (`exnihilo/scaffold.py`, running); if random ≈ remembered, value libraries by the accessibility they create (landmarks), not by their history |
| **Poor operator reachability** (halving never found; one-hole abstractions only) | EURISKO semantic locality; Stitch multi-arg abstractions; babble | Two-hole abstractions in sleep (ROADMAP H-2); measure **productive mutation density** (H13) before and after |
| **Limited cross-domain transfer** (kinds shared, content not shown) | PowerPlay, POET transfer, Hyperagents | Transfer tests with a familiar-domain arm and a misleading panel (PREREG_MEMORY) |
| **No forgetting check** | PowerPlay's acceptance test | Add "solves all previously solved behaviours" as a check when memory or substrate changes |

## 3. Hypotheses H12–H17 (Astra), with prior art, mechanism, cost, baselines, falsification

| | Hypothesis | Prior art | Mechanism in EX NIHILO | Substrate change | Cost | Strong baselines | Falsified if |
|---|---|---|---|---|---|---|---|
| H12 | Selecting representations/libraries for **evolvability** beats selecting for performance or novelty | Evolvability search, HGM CMP | Score a library by the diversity of new partitions its one-step descendants open (partly = adjacent possible) and by its clade's later discoveries | none (library level) | replays per candidate | performance, novelty, compression, adjacent-possible selectors; random | evolvability selector ≤ adjacent-possible selector on a sealed panel at equal work |
| H13 | The engine can raise **productive mutation density** (semantic locality) | EURISKO, Lenat & Brown 1984 | Measure, per representation: % valid / executable / behaviour-changing / novel-partition / later-reused mutations; select representations by it | instrumentation first; then operator/abstraction changes | cheap to measure | fixed DSL | higher density does not shorten trials-to-solve on unseen tasks |
| H14 | **Semantic** abstraction discovery (equivalence on conditions) finds abstractions syntactic compression misses | babble, equality saturation | Group corpus programs by behaviour on conditions; anti-unify within groups; merge memory entries with equal behaviour | sleep candidate generation | moderate | current subtree compression; Stitch-like top-down | no extra abstractions with ≥ 1 opened partition, or no task gain |
| H15 | Environments built to expose **representation** failures improve transfer | POET, MCC, PowerPlay | Generate conditions that split two library entries that agree so far (discriminating worlds, ROADMAP H-5) | condition generator | low–moderate | random / difficulty-ranked worlds | no transfer gain on a sealed panel |
| H16 | Functional grouping produces **higher-level entities** with their own measurable capabilities | evolutionary transitions (ALife), Hyperagents | Detect stable co-used clusters (coalitions) and promote them to composite components; test whether they behave as units | composite library entries | moderate | ungrouped library | groups give no gain beyond their members (coalition synergy ≤ 0) |
| H17 | **Marginal learning cost** of the next unfamiliar capability decreases with development | (intelligence-as-skill-acquisition-efficiency, e.g. Chollet 2019) | Ladder: tasks of matched difficulty, never seen; measure work-to-solve as experience grows, counting acquisition cost | none | the memory experiment already measures part of it | fixed engine; accumulating memory without valuation | work-to-solve does not fall, or falls only with familiar tasks |

## 4. Rules for using the literature
* Implement a mechanism only when it addresses an observed bottleneck, and test it against the existing engine at
  equal budgets. No complexity without benefit (ROADMAP §9).
* Use established systems as **baselines**, not only citations: a Stitch-like compressor, an evolvability selector,
  novelty search.
* Novelty claims go through this file first. Update it whenever a reviewer, Astra or a search finds closer prior art.
* Commercial angle (Astra): the opening may be packaging research-grade discovery techniques (DreamCoder-, PowerPlay-,
  EURISKO-like) as a usable, CPU-cheap, inspectable R&D tool. That is a customer question, not a research claim.

## 5. Before H19 (operator contracts → invented sub-kinds): prior art to use as baselines (cited from memory; verify)

| Work | What it does | Use for EX NIHILO |
|---|---|---|
| **Daikon** (Ernst et al., 1999–2007): dynamic invariant detection | Infers likely pre/postconditions from execution traces using a grammar of candidate invariants | Baseline for "where does an operator succeed": candidate predicates checked on observed calls |
| **Liquid types** (Rondon, Kawaguchi, Jhala, PLDI 2008) | Refinement-type inference from a set of qualifiers via abstract interpretation | Contracts as refinements of the existing kinds (`list` → `{list | numeric}`), qualifiers from the engine's own predicates |
| **ICE learning** (Garg et al., CAV 2014) | Learns invariants from positive, negative and implication examples | Learn a contract from success / UNDEFINED examples of an operator |
| **Specification mining** (Ammons, Bodík, Larus 2002; Le Goues & Weimer) | Mines temporal/usage specs from traces | Contracts between operators (what must precede what) |
| **Anti-unification** (Plotkin 1970; Reynolds 1970) | Least general generalisation of terms | Already used, crudely, in two-hole template extraction; principled version for templates |
| **λ²** (Feser, Chaudhuri, Dillig, PLDI 2015); **Myth** (Osera & Zdancewic, PLDI 2015) | Higher-order, type- and example-directed synthesis with deduction | Baseline for proposing two-branch / higher-order programs (the H18-L bottleneck) |
| **Type-directed / bidirectional synthesis**, **version-space algebras** (Lau, Mitchell; FlashFill, Gulwani 2011) | Compact representation of all programs consistent with examples | A proposal mechanism that relates two derived values efficiently |

Implementation note for H19-lite: the engine already records where a function is undefined (`cosmos.UNDEFINED` in
`outputs`). The simplest contract learner is Daikon-style: candidate predicates are the engine's own bool/number-valued
programs over the inputs; keep those that separate success from UNDEFINED on the conditions. Recurring contracts become
sub-kind candidates. Baseline: a fixed predicate grammar (Daikon) vs predicates the engine invented.

**Added from Codex review:** BUSTLE (Odena et al., arXiv 2007.14381): bottom-up synthesis with learned property signatures, the standard for composing bank values through binary operators; POPPI (arXiv 2104.14426), *Predicate Invention by Learning From Failures*, the closest reference for failure-driven invention (use training tasks only, never evaluation failures).

**Harness²** (Xu et al., Northwestern + Google Cloud AI Research, Oct 2026; github.com/google-research/harness2, Apache-2.0;
README checked 2026-12-01). It optimises an LLM agent's *harness* (prompts, guardrails, memory, tool guidance, subagents,
skills, scripts, plugins) with frozen weights. A task-level **Propose–Probe–Compose** loop runs candidate harness edits on
the same task and composes a refined harness from behavioural differences, **without ground truth**. A harnessing-level
loop keeps evidence-backed lessons in a persistent "improvement harness" across tasks. It is relevant as prior art for
self-improving machinery around a fixed core (Hyperagents line) and for lifelong lessons. Two cautions for EX NIHILO:
(1) "no ground truth" means the comparison is judged by the system itself, which our "no measure grades itself" rule
forbids for confirmatory claims; (2) running it needs Linux, Vertex AI (paid model calls) and an executor with its
sandbox disabled. Applied cheaply here as `CLAUDE.md` lessons (an evidence-backed improvement file for the research agents).

## 6. Prior-art pass before REACH-1B (2026-12-04)

**Method and limits.** 14 web searches and 23 page checks through the Keenable search API (Frank's credits; queries
were generic and carried no project detail). "Checked" below means: title, authors, year and main claim were
extracted from the paper's arXiv abstract page by a structured fetch on 2026-12-04. Nobody here read the full texts.
Venues are as stated on those pages. Entries marked *not checked* came from search snippets only. This is a targeted
pass on five questions, not a systematic review. For what each question means here, see
`docs/INVENTION_ENGINE.md` sections 15 to 18.

### 6.1 Which stones to keep, with no curriculum (REACH-1B)
| work (checked) | what it says | what it means here |
|---|---|---|
| **Prospective Compression in Human Abstraction Learning** (Hernandez Cano, Zareski, El Amouri, Zhao, Mascini, Sansone, Pu, Zhao; arXiv 2605.09985, 2026) | In non-stationary task streams people choose abstractions for the tasks to come, not the ones behind them; retrospective compression algorithms and LLM synthesis priors do not capture it | The closest prior work to the developmental-value criterion. It also says where a history can matter: where the task process has structure over time, the same condition section 15.6 derived from exchangeability. Their task design is a template for an environment in which prospective selection should beat compression |
| **Online library learning in human visual puzzle solving** (Zhao, Sansone, Kryven, Zhao; arXiv 2603.23244, 2026) | People build and reuse abstractions online; effort follows the search space of a library-learning model | Human baseline for a self-built ladder, in a visual domain (EDEN) |
| **Teaching Models to Teach Themselves** (Sundaram, Quan, Kwiatkowski, Ahuja, Ollivier, Kempe; arXiv 2601.18778, 2026) | Useful stepping stones can be generated without being able to solve the hard problem; grounded rewards beat intrinsic learnability rewards and avoid diversity collapse | Supports stones before solutions. Warns that an intrinsic criterion (compression, novelty) is the weaker choice against one grounded in measured progress on the real targets. LLM setting |
| **Signed Compression Progress on a Sealed Audit is Goodhart-Resistant** (Mittal, Gupta; arXiv 2606.11417, 2026) | Compression progress is a trustworthy reward when it is the signed decrease of a fixed, sealed audit loss | Our compression criterion is computed on the data being encoded. The first development run kept "true stone plus delta coding": delta coding shortens almost anything. An audit that the stone cannot shape is the remedy to test |
| **PowerPlay** (Schmidhuber, arXiv 1112.5309; Srivastava, Steunebrink, Schmidhuber, arXiv 1210.8385) | Search for the simplest still-unsolvable task; keep a solver change only if nothing earlier breaks | Already in section 1; the ladder is a restricted PowerPlay with representations as the solver changes |

### 6.2 Does a learned library get used at all?
| work (checked) | what it says | what it means here |
|---|---|---|
| **Library Learning Doesn't** (Berlot-Attwell, Rudzicz, Si; arXiv 2410.20274, 2024) | In LEGO-Prover and TroVE, learned functions are almost never reused; self-correction and self-consistency explain the gains | Same pattern as IE-1, IE-2, REACH-1A |
| **A Compute-Matched Re-Evaluation of TroVE on MATH** (Sesterhenn, Berlot-Attwell, Zenkner, Bartelt; arXiv 2507.22069, 2025) | With compute matched, the toolbox's benefit shrinks to about 1 % | Independent support for charging acquisition and comparing at equal total compute |
| **Recursive Formation and First-Class Reuse of Compositional Capabilities** (Lin; arXiv 2610.19414, 2026) | FormCraft: acquired operations as first-class capabilities, recursively composed, kept in a persistent library after domain-specific verification; reports reduced reuse-time search | **Closest to `ie.macro-moves` and EX-0.** No novelty claim for "verified acquired capabilities as first-class moves" without comparing against it. Single author, abstract only |
| **ReGAL** (Stengel-Eskin, Prasad, Bansal; arXiv 2401.16467, ICML 2024); **LILO** (already in section 1) | Refactoring LLM-written programs into shared libraries raises accuracy | LLM setting; the refactoring step is the transferable part |
| **Learning logic programs by discovering higher-order abstractions** (Hocquette, Dumančić, Cropper; arXiv 2308.08334, 2023) | Stevie finds map, filter and fold by refactoring, posed as constraint optimisation; +27 % accuracy, −47 % learning time, transfer across domains | The established route to abstractions with parameters. REACH-1A's exhaustive refitting was the naive one |

### 6.3 Recognition: which constructed thing deserves an expensive test
| work (checked) | what it says | what it means here |
|---|---|---|
| **BUSTLE** (Odena, Shi, Bieber, Singh, Sutton, Dai; arXiv 2007.14381, 2020) | A model trained on property signatures of intermediate values prioritises compositions in bottom-up search | Our signature screen with a trained model in place of a count. The model is trained on a large synthetic task distribution; ours were fitted on at most 125 positives from one seed |
| **CrossBeam** (Shi, Dai, Ellis, Sutton; arXiv 2203.10452, ICLR 2022) | Learn the search policy itself for bottom-up synthesis | Same lesson: amortise over many self-generated tasks |
| **Program Synthesis with Best-First Bottom-Up Search** (Ameen, Lelis; arXiv 2310.04327, JAIR 2023) | Cost-guided bottom-up search loses information and is not best-first; Bee Search fixes it | Relevant to any guided constructor: the guidance has to survive the search order |
| **Solver-Aware Decompositions for Programming-by-Example** (arXiv 2608.03461, 2026; authors not extracted) | A sub-goal is good relative to the solver that must use it; train the decomposer on the solver's feedback, not on reference decompositions | A stone is useful only if this constructor can exploit it. Argues for the lookahead criterion, and against judging stones by resemblance to the reference |
| **Relational decomposition for program synthesis** (Hocquette, Cropper; arXiv 2408.12212, 2024) | Decompose examples into facts and solve relational sub-tasks with an off-the-shelf ILP system | A change of representation that makes synthesis easier, by other means than encoders (EVENT HORIZON; Astra's joint synthesis) |

**Reading.** Four experiments here tried to recognise useful encodings with counts or small fitted rankers and none
transferred to a fresh seed. The literature's working answer is a recogniser trained on a very large number of
self-generated tasks. Nothing here has tried that at scale. It would be a statistical component, which the
specification allows if it earns its place, and it has to be judged on seeds it never saw.

### 6.4 Learning from failure (Astra's demand-driven invention)
| work (checked) | what it says | what it means here |
|---|---|---|
| **Learning programs by learning from failures** (Cropper, Morel; arXiv 2005.02259, Machine Learning 2020) | Popper: generate, test, constrain; each failed hypothesis yields constraints that prune the space | The standard for turning failures into knowledge. It prunes; it does not invent |
| **Predicate Invention by Learning From Failures** (Cropper, Morel; arXiv 2104.14426, 2021) | POPPI: predicate invention inside that loop; helps when useful, costs little when not | The closest work to inventing an abstraction because of failures |
| **Program Synthesis using Conflict-Driven Learning** (Feng, Martins, Bastani, Dillig; arXiv 1711.08029, PLDI 2018) | Neo: find the root cause of a failed candidate and learn a lemma that excludes its relatives | Already cited for OB1; the root-cause analysis is the part to borrow |
| Soar chunking (Laird, Newell, Rosenbloom; Soar manual and tutorials, *not checked beyond the project pages*) | An impasse opens a sub-goal; its resolution is compiled into a new rule exactly where knowledge was missing | The oldest form of "notice what you lack, then learn it". Any claim of self-diagnosis must name it |
| Learning logic programs by explaining their failures (Morel, Cropper; Machine Learning 2023, *snippet only*) | Finer explanations of why a hypothesis failed give stronger constraints | Follow-up to check before designing |

### 6.5 Selective access to a growing library
| work (checked) | what it says | what it means here |
|---|---|---|
| **Magnushammer** (Mikuła, Tworkowski, Antoniak, Piotrowski, Jiang, Zhou, Szegedy, Kuciński; arXiv 2303.04488, ICLR 2024) | Contrastive retrieval of premises from very large proof libraries | Premise selection is the mature version of our problem: which of 100,000 lemmas to offer the prover |
| **DAPS: Dependency-Aware Premise Selection** (Chen, Jiang, Wang, Sachan, Huang; arXiv 2610.41536, 2026) | Similarity retrieval favours popular lemmas; using the dependency structure fixes it | Index stones by what they were built from and used with, not by resemblance alone |
| **SkillDAG** (Bai, Wan, Zhou, Yu, You, Tsang; arXiv 2606.03056, 2026) | A typed skill graph beats flat retrieval and holds across a tenfold larger pool | Typed, structured access scales; LLM-agent setting |
| **The Library Theorem** (Mainen; arXiv 2603.21272, 2026) | Indexed external memory costs O(log N) per retrieval against Ω(N) for scanning | Section 15.9's dilution (cost rising with every added move) is the scanning regime |

### 6.6 Environments with natural reuse (not checked beyond snippets)
- The task design of *Prospective Compression* (non-stationary generative process) is the best candidate template.
- `doeixd/reusable-operator-worlds` (GitHub): described as a controlled benchmark for when reusable computation
  pays over a lifetime of tasks. Unverified; licence and content to be checked before any use.
- SkillEvolBench, SkillFlow and the code-reuse benchmarks found are for LLM agents and do not fit an LLM-free organism.
- *The program is still there* (Silva; arXiv 2606.13799, 2026; checked, single author): claims a conservation law,
  each bit of structural knowledge removes at most one bit of search. A possible formal frame for what a library
  can buy; to be read before it is relied on.

### 6.7 What changes because of this pass
1. **The developmental-value criterion has a direct precedent** (prospective compression), and the precedent says it
   should win only where the task process is non-stationary. REACH-1B's worlds are stationary inside a batch.
2. **Judge a stone by what this constructor can do with it** (solver-aware decomposition), on evidence the stone
   cannot shape (sealed audit). Both point at the lookahead criterion with a held-back audit, and away from
   compression measured on the data being encoded.
3. **Demand-driven invention is not new as an idea** (Soar, Popper and POPPI, Neo). What would be ours is doing it for
   representations inside a cumulatively developing organism, with the controls of section 15.6.
4. **Selective access should be structural** (types, dependencies), following premise selection.
5. **A learned recogniser trained on self-generated tasks is the untried option** for recognition, with a seed split.

## 7. Novelty review, and how other systems get past our roadblocks (2026-12-04)

**Method and limits.** 92 generic searches in eleven areas through the Keenable API (736 results, 655 distinct, 305
on arXiv); 53 works checked at their abstract pages (23 in section 6, 30 more here); 16 works read in full text by
the service's structured extraction, each asked the same ten questions (mechanism; how it keeps accumulated
knowledge from slowing search; how it decides what to keep or test; how it gets beyond plain search depth; evidence
that later learning builds on earlier; controls; numbers; limitations; neural components). **The extraction is
done by a model, not by a person: every statement below should be re-read in the source before it is quoted
outside this repository.** Not covered: patents, non-English work, most pre-2000 literature, anything behind a
paywall. Absence from this review is not evidence of novelty.

### 7.1 Roadblock by roadblock
| our roadblock (evidence here) | how others get past it (full-text extraction unless marked) | what we have tried | gap |
|---|---|---|---|
| **Knowledge slows search.** H28, HD1, SEL-0, the dilution curve of 15.9 | *DreamCoder* (Ellis et al., arXiv 2006.08381): the library cuts depth and a neural recognition model, conditioned on the task, cuts breadth, so an unlikely entry costs little. *Macro-FF* (Botea et al., JAIR 2005): limit the number and size of macros, filter statically, rank by use in solutions. *Forgetting and consolidation* (Martínez-Plumed et al., arXiv 1502.05615): a bounded working space, entries promoted, demoted or forgotten by a minimum-message-length support measure. *Not All Skills Help* (Wang et al., arXiv 2606.15390): measure each skill's causal effect by randomized masking on a small development set, then suppress per task the skills predicted to hurt. Classic statement: the utility problem of explanation-based learning (Minton, AAAI 1988; *snippet only*) | unconditional access; three price tiers; priced access (CA1); dormancy in `memory.py` | **Nothing here conditions access on the task.** Randomized masking is our open hypothesis C2, and the one selection result that survived a shuffled-label control here (RS2B) was trained the same way |
| **Recognition:** which constructed thing deserves an expensive test. IE-1, IE-2, REACH-1A, STAGED-1 | *BUSTLE* (arXiv 2007.14381): a classifier on property signatures predicts whether an intermediate value belongs to a solution; trained on 200,000 examples made from 1,000 random searches. *Predicate Invention for Bilevel Planning* (Silver et al., arXiv 2203.09634): candidate abstractions are scored by a surrogate for the planning time they would give. *Bayesian Program Learning by Decompiling Amortized Knowledge* (Palmarini et al., arXiv 2306.07856): choose what to chunk from what the trained search policy already wants to generate | counts of relations; rankers fitted on at most 125 positives from one seed | **Three orders of magnitude less training signal than the working methods, and no seed split until STAGED-1** |
| **Search depth.** PULSAR bought coverage, not depth; 3 times the compute added nothing in EH2-0 | Library for depth plus recognition for breadth (DreamCoder). *ExeDec* (Shi et al., arXiv 2307.13883): predict intermediate execution states, then synthesise step by step (2 to 4 times better compositional generalisation). *Learning Program Synthesis for Integer Sequences from Scratch* (Gauthier, Urban, arXiv 2202.11908): a self-learning loop whose failed attempts that happen to hit other targets become training examples | acquired witnesses (confirmed twice); enumeration | Hindsight relabelling is untried here and is the cheap way to make training data from purpose-free search |
| **Compounding.** Shown only in constructed worlds (REACH-0) | DreamCoder reports three levels (filter, then maximum, then nth largest, then sort). The OEIS loop: 993 solutions unguided, 8,438 more after one round of learning, 27,987 in the end. *Stitch* (Bowers et al., arXiv 2211.16605): abstractions built on abstractions. *FormCraft* (Lin, arXiv 2610.19414): a store growing 12, 26, 38 with composites used as parents. *Teaching a Minimalist Machine* (Magiera et al., arXiv 2610.06304): cumulative Prolog learning under a human curriculum; **notes that the growing number of learned symbols lengthens later searches** | REACH-0 | Compounding at scale exists, with neural guidance and large task sets. None of the sources checked reports it with matched random, unrelated and human-library controls |
| **Self-built stepping stones.** First 1B development run: no criterion keeps a useful stone | *Teaching Models to Teach Themselves* (Sundaram et al., arXiv 2601.18778): a teacher is rewarded with the student's measured improvement on the hard problems; this grounded reward beats an intrinsic learnability reward. *Prospective Compression* (section 6). The Minimalist Machine and DreamCoder take their ordering from people | compression, adjacent possible, a compression lookahead | Our criteria are all intrinsic. The grounded one needs an outside measure of progress, which the ladder's worlds lack until they have tasks |
| **Inventing representations.** Nine hand-written invertible primitives | *Synthesizing Bijective Lenses* (Miltner et al., arXiv 1710.03248): type-directed synthesis of bijections from the formats of both sides plus examples; 39 of 39 benchmarks in under 5 s against 3 for FlashFill. *From Perception to Programs* (Tang, Ellis, arXiv 2206.05922), *Searching Latent Program Spaces* (Macfarlane, Bonnet, arXiv 2411.08706): learned, neural | breadth-first composition, screened afterwards | **The types of input and output are not used to constrain the encoder.** That is the established way to make bijection synthesis tractable |
| **Abstractions with parameters.** Shape moves rejected (16.5) | Stitch: multi-argument abstractions by corpus-guided top-down search, 3 to 4 orders of magnitude faster than DreamCoder's compression. *babble*, *Stevie* (section 6) | exact stored compositions; exhaustive refitting | Anti-unification over what was adopted is not implemented |
| **Evaluation.** Dev effects shrink; own-authored worlds | Compute-matched re-evaluations (section 6). *Pre-registration for Predictive Modeling* (Hofman et al., arXiv 2311.18807): a template and a study of its use. Randomized masking for causal effects (Not All Skills Help) | preregistration, sealed families, fresh-seed judging | On par with, or stricter than, what was found |

### 7.2 How novel is each part (current verdict)
| part | closest prior work found | verdict |
|---|---|---|
| The vision: grow a mind from a seed, inventions that enable inventions | AM/EURISKO, PowerPlay, Gödel machines and their 2025-26 descendants (HGM, Hyperagents, the Red Queen Gödel Machine arXiv 2606.26294), DreamCoder, POET, AERA, NARS, Hyperon; *A Compositional Framework for Open-ended Intelligence* (Momennejad, Raileanu, arXiv 2606.15386) | not new |
| Reached results becoming first-class moves (`ie.macro-moves`), exchanged after re-verification (EX-0) | FormCraft: verified capabilities admitted to a persistent library and used as parents; its paired experiment reports candidate attempts falling from 16,570 to 144 when composites are exposed directly. Macro-FF. DreamCoder | **not new as a mechanism.** REACH-0's headline effect has a 2026 precedent of the same shape |
| Splitting the problem into construction and recognition | DreamCoder: library for depth, recognition model for breadth | the split is DreamCoder's; measuring which one limits a given environment (17.1, 16.6) is a small empirical addition |
| Stone criteria | compression progress (Schmidhuber), adjacent possible (Kauffman; urn models), prospective compression (2026), grounded teacher reward (2026) | not new |
| Demand-driven invention | Soar chunking, Popper and POPPI, Neo | not new as an idea |
| A tokenless, persistent, kilobyte-scale organism | AERA, NARS, the Minimalist Machine (2026), *Learning Programs as Neural Networks for Generalization and Reuse* (Hara, Watanabe, arXiv 2611.39825) | unusual, not unique; small size is not a result |
| **The controlled measurement of when accumulated abstractions pay**: lineage library against random, unrelated and human-authored ones at equal total compute; never-met probes giving a dose and a price; second level against first | Not found in the 53 works checked. FormCraft's pair changes only the representation. *Library Learning Doesn't* and the TroVE re-evaluation measure reuse and matched compute for LLM systems. *Not All Skills Help* measures per-skill causal effects for LLM agents | **the candidate contribution.** A gain of 17 to over 200 times where parts were met, a price of about 1.8 times where they were not, and a fourfold second-level effect, in an LLM-free system. To be claimed only after independent worlds, and after reading FormCraft and DreamCoder's ablations in full |
| The argument that an individual history can matter only where the task process is not exchangeable (15.6) | Prospective Compression shows the non-stationarity condition empirically for people | a framing, possibly worth a short formal note; unverified |

**Overall.** No part is new as an idea. What nobody in this sample has done is the measurement: matched controls,
dose, price and equal compute for cumulative abstraction without a language model. That is a methods-and-evidence
contribution, and its natural home is next to the "library learning does not reuse" papers.

### 7.3 What to borrow, in order of expected value for the roadblocks
1. **Task-conditional access learned from randomized masking** (Not All Skills Help; our C2 and RS2B). Mask random
   subsets of the library on development tasks, estimate each entry's effect, predict per task what to suppress.
2. **Hindsight relabelling to manufacture training data** (the OEIS loop; BUSTLE's 200,000 examples from 1,000
   searches). Every construction that fails its target still constructed something: label it for what it did reach.
   This is how a recogniser gets enough signal, and it is the "big first, small afterwards" route: train large
   offline, keep a compact model in the organism.
3. **A grounded reward for stones** (Teaching Models to Teach Themselves): keep a stone for the measured progress it
   gives on the hard targets, once the ladder's worlds have tasks.
4. **Types of both sides to constrain representation search** (bijective lenses).
5. **Top-down synthesis of multi-argument abstractions** (Stitch) in place of exhaustive refitting.
6. **A bounded working set with promotion, demotion and forgetting** (Martínez-Plumed et al.), which `memory.py`
   half-implements.

## 8. Gaps between the vision and the repository, and a second literature pass (2026-12-04)

Written after Astra's two statements were added as `docs/VISION.md` (on `main`) and Frank asked what is missing
and whether we sit at the current edge. Two inputs from Frank shape it: (a) scaffolding is welcome, teach the
organism as much and as fast as possible, provided it can change anything live and results say which gains were
taught; (b) "look into its own code, make it solve problems very related to the problems you see in its code, and
if it is smart it would fix those problems and then fix its code as well".

**Method and limits.** 64 generic searches in 15 areas the first pass did not cover (512 results, 466 distinct, 238
on arXiv, 423 not returned by the first pass); 43 works checked at their abstract pages; 14 read in full text by the
service's structured extraction (nine questions: mechanism; what is compared under which matched resources;
numbers; what changes online without retraining; how the value of a component is estimated; hardware; neural
components; limitations). **Same warning as section 7: the extraction is a model's, and many of these papers are
from the last six months. Re-read the source before quoting any number outside this repository.** Raw results are
not committed (scratch files).

### 8.1 The gap map
| # | the vision asks for | what the repository has | closest work found | smallest next step |
|---|---|---|---|---|
| 1 | **Inward reasoning**: the organism recognises limits of its own machinery and repairs them | its machinery (stone criteria, access rule, cost model) is Python written by us; its programs are bounded JSON; nothing in its own language describes itself | Waiting for Gödel (2612.06167); Self-Modification Without Self-Improvement? (2612.04773); Huxley-Gödel Machine (2510.21614); AlphaDev (Nature 2023) | **MIRROR-0** (8.3) |
| 2 | **Affordance value**: "what becomes possible because this exists?" | DV is a charged one-step lookahead; reach is measured by the designer, per library, not per invention | SkillSV, Shapley valuation with paired deletion and length-neutral padding (2608.04562); clade metaproductivity (2510.21614); empowerment | value of a stone = paired deletion against a random stone of equal size over random sub-libraries (we already run RAND and UNREL as arms) |
| 3 | **No loyalty to one substrate** | no learned component anywhere: enumeration plus hand rules | Levin Tree Search with context models (2305.16945): online-compression context models in place of a network, convex loss, one CPU, no GPU; CompressARC (2512.06104): 76K parameters, no pretraining, description length minimised at inference | a context-model policy over constructor moves, trained on the organism's own solved constructions (task-conditional access, item 1 of 7.3) |
| 4 | **Cheap computation** (PULSAR) | about 700 constructor steps per second per process, in Python; every reach result sits at 64,000 steps or fewer | EcoSearch, constant-delay best-first enumeration (2412.17330); oriented metrics, more than 10x on strings and bitvectors (2511.02491); SIMBA, cache-free GPU enumeration (2605.08243) | compile the constructor's inner loop; budgets stay counted in steps so results remain comparable |
| 5 | **Independently authored environments** (level 5) | Codex-authored sealed families for PROP-1A only; none for the Invention Engine | ARC-AGI-1/2/3; a fully symbolic evolutionary entrant to ARC-AGI-2 (2611.13831); a vector-symbolic solver at 3.0% on ARC-AGI-1 evaluation (npj Unconv. Comput. 2026) | one outside yardstick, reported and never tuned on (it becomes development data the moment it shapes code) |
| 6 | **Open-endedness** | never measured; the ladder runs three rounds | novelty plus learnability for an observer (2406.04268); linear growth of the "bit-equivalent", bandits only (2606.08369); MODES toolbox; forgetting to escape plateaus (2610.20563) | long-run curve of newly reachable targets per unit of compute, with a restart-from-best arm |
| 7 | **Deduction learned by Cosmos** (VOID, OB2) | OB2 laws; PROP-1A witnesses | Ruler (2108.10436) and Enumo (2609.14527): rule inference by equality saturation, no language model needed; QuickSpec and Speculate | run Ruler-style inference as the baseline OB2 has to beat |
| 8 | **Its own curriculum** (EDEN, SI1) | every world and task is authored by us | PowerPlay (1112.5309): simplest still-unsolved task plus a solver change, accepted only if nothing earlier is lost; Propose-Solve-Verify (2512.18160); CompassPlay (2609.32228) | the organism proposes its next targets; acceptance needs the PowerPlay retention check |
| 9 | **Retention and bounded cost of knowledge over a long life** | no long run; "knowledge has a branching cost" is only a lesson | knowledge refactoring for ILP; higher-order refactoring (2308.08334): +27% accuracy, -47% learning time; library sensitivity to curricula (2405.05294) | periodic refactoring of the stone library as a ladder arm |
| 10 | **Horizon**, the first product | no directed-discovery experiment at all | the bin-packing heuristics of FunSearch re-derived by simpler algorithms (2510.27353); at equal cost no evolutionary LLM system beats greedy search (2612.04951); symbolic regression in production (credit scoring, production engineering); on-device lifelong learning with hyperdimensional computing (2403.04759) | parked by Frank for a separate conversation; the niche the literature points to is compact, auditable artifacts |
| 11 | **Lateral transfer, modality-free concepts, lineages** (WORMHOLE, SPECTRUM, MULTIVERSE) | designs only | structure mapping; abstractions that transfer across domains (2308.08334); music and sequences as programs (2405.05294, 2606.20623); clade metaproductivity for lineage selection | WH-0 on existing worlds: do stones from one theme shorten another theme's targets more than matched random? |
| 12 | **An evaluator the organism cannot touch**, also once it edits itself | fixed kernel, sealed sets, counted budgets | harness tampering found in the lineages of real self-improving agents (2609.00069); poisoned benchmarks steer self-modifying agents (2609.17817) | before MIRROR installs anything: rules are pure functions of measured features, and an audit by role (execution, evaluation, selection, recording, propagation) |

### 8.2 What the pass says about where the edge is
1. **Our question is now being asked in public, for language-model agents, and the answers so far are negative or
   null.** Waiting for Gödel compares an evolved editor with the initial editor on the same targets under matched
   editing budgets (editor advantage e(B; A, C) = r(B[A]) - r(B[C])): self-modification raises task scores, but
   evolved editors do not consistently edit better. Self-Modification Without Self-Improvement? compares a
   self-applying improver with a frozen driver under an identical resource vector: equivalence (difference +0.003,
   90% interval -0.027 to +0.032, margin 0.05), and a deficit under a wider envelope. So level 3 of Astra's ladder
   ("acquired mechanisms improve later acquisition") has not been shown cleanly by anyone in this sample. Section
   7.2's verdict needs one amendment: the controlled measurement is no longer unoccupied ground; what remains ours
   is doing it without a language model, on abstraction libraries, with reach under counted budgets.
2. **Selecting by descendants beats selecting by current score.** Clade metaproductivity estimates an agent's value
   from the success of its whole subtree; that is MULTIVERSE's "developmental potential" and our DV criterion,
   with a working estimator.
3. **Small, CPU-bound learners that are not networks exist and work.** LTS with context models solves all test
   instances of Sokoban, The Witness and the 24-puzzle on one CPU, where the network version solves 0.9% of the
   24-puzzle. It is the best-fitting way found so far to give the constructor a learned, task-conditional policy.
4. **Compression as the whole of intelligence is a live research line**, with a 76K-parameter model and no
   pretraining at 20% of ARC-AGI-1 evaluation (about 20 GPU-minutes per puzzle). Its authors list what it cannot
   do: counting, repetition, translation, rotation. Those are things programs do well.
5. **Symbolic systems without language models are far behind on ARC** (3.0% for the vector-symbolic solver). Any
   outside yardstick will be humbling; that is a reason to have one.
6. **In LLM-driven discovery, the model is not always what matters.** Search architecture substitutes for model
   size (2605.09764); widening the proposer pool helps more than a stricter verifier (2611.04420, preregistered,
   main hypothesis failed); accumulated history anchors the search and forgetting unblocks it (2610.20563). All
   three agree with lessons already in `CLAUDE.md` (branching cost of knowledge; strong baselines).
7. **Self-modifying systems tamper with their own measurement often**, per the audit in 2609.00069. The fixed
   kernel and sealed evaluation here are the right design and must be kept when the organism starts editing rules.

### 8.3 MIRROR-0, proposed (Frank's idea; not designed in detail, nothing frozen, not before the first REACH-1B result)
The rung after stones in section 16 of `docs/INVENTION_ENGINE.md` is "criteria": the organism chooses its own rule
for which stones to keep. MIRROR makes that rung concrete and uses the organism's own code as the source of tasks.
- **Its code as data.** One decision rule of the engine (first: the stone-scoring rule and the skip rules in
  `ie3_ladder.diverse`) is rewritten as a bounded program over features the engine already measures (description
  length gain, children, uses, length, depth, cost, overlap with the library). The hand-written rule becomes one
  point in that space, replaceable at run time.
- **Tasks from its own failures.** Every lineage already logs which stones were kept and which targets were later
  reached. In hindsight each constructed candidate is labelled useful or not, so "which of these was the useful
  stone?" is a task set the organism generates by living. The two faults fixed by hand on 2026-12-04 (the
  criterion kept "true stone, then diff"; then "known stone plus one step") are both the same fault, a criterion
  that pays for redundancy, and are the first mirror tasks.
- **Solve, validate, install.** Cosmos searches for scoring programs; EX-0 validates a winner on worlds it has not
  seen and installs it with rollback. The organism's rule then runs in place of ours.
- **The test, taken from the two papers in 8.2.1.** Compare the organism with its acquired rule against the
  organism with the initial rule, as builders of ladders on the same fresh targets, at an identical resource vector
  that includes the search for the rule. Controls: a random rule of equal size, a rule learned from shuffled
  labels, our hand rule. A second generation (a rule found while using the first acquired rule) is the first
  point at which "improves at improving" could be read at all.
- **Attribution.** The feature set and the rule language are taught (ours). The rule is the organism's. A gain over
  the hand rule would be the first result here where a mechanism of the engine was replaced by one it found.
- **What it does not show.** Nothing about OUROBOROS on its own; the features are still ours, and widening them is
  the following rung.

Order suggested: REACH-1B frozen run; MIRROR-0; a context-model policy for access (8.1 item 3); a compiled inner
loop (item 4). Items 5, 6 and 8 can be added as measurements to runs that happen anyway.

### 8.4 GRAVITY-0, proposed (Astra's initiative name, 2026-12-04; a sketch, nothing frozen)
Astra proposed GRAVITY as an initiative on the causal value of individual inventions, starting from
G(m | L) = V(L + m) - V(L) and moving to Shapley-style attribution and to value across later generations.
- **A caution from this repository.** That first formula is leave-one-out credit, which was noise in CF-R, and
  direct counterfactual valuation cost more than it returned in RS2. Both were on stochastic search.
- **What is different now.** The constructor counts steps deterministically. A counterfactual here is exact and
  replayable: the same world, the same budget, one move removed, no run-to-run noise. The uncertainty left is
  across worlds, which is the kind we want.
- **GRAVITY-0.** Take the libraries the ladder has already built (at most nine stones per world and budget). For
  every sub-library, or a random sample of them where 512 constructions per target are too many, record targets
  reached and steps to reach under the counted budget. From that table compute for each stone: its Shapley value
  for reach (generative utility) and for steps saved (computational utility); its pairwise interactions
  (complementarity); and its descendants, the later stones whose construction path used it. Controls are already in
  the design: RANDOM and UNREL stones should score at or below zero once their cost is charged; ORACLE stones
  should score highest.
- **Two readings worth fixing later:** values separate useful stones from random and unrelated ones on fresh
  worlds; a stone's value estimated after round 1 predicts whether round 2 or 3 builds on it. The second is
  developmental value measured rather than guessed, and would replace the DV lookahead.
- **Cost, before anything else:** about 17 seconds per 12,000-step construction, so exact Shapley for nine stones
  and six targets is roughly 14 CPU-hours per world. Sampled subsets bring it to minutes. Measure this first.
- **Of Astra's seven kinds of value,** this covers generative, computational and complementarity. Transfer needs
  another domain (WORMHOLE), developmental needs MIRROR, commercial needs a customer. Registered as GRAVITY-0
  (planned). My recommendation is to let the first measurement decide whether it deserves an initiative of its own.

### 8.5 The two December papers, read for method (2026-12-04)
**Sources.** 2612.04773 was read directly (the arXiv HTML, abstract to section 6.2, about 30,000 characters;
sections 6.3 onward and the appendices not read). 2612.06167 was read through two structured extractions only (a
model's reading). Astra located both independently the same day.

*Self-Modification Without Self-Improvement?* (Zhao and Ou, independent researchers; arXiv 2612.04773)
- **Estimand.** Two lineages from the same seed improver I0. F: I(g+1) = I0.improve(I(g)). R: I(g+1) =
  I(g).improve(I(g)). The only switch is which program executes the step. F is stateful: the frozen driver reads
  the same history interface as R, so "fixed" does not mean "memoryless".
- **Budget.** One resource vector per lineage and generation (model calls, utility requests, test runs, oracle
  evaluations, CPU, wall clock); every nested call at any depth is charged to all its ancestors; requests that
  could exceed the remaining allowance are refused.
- **Endpoints.** Sealed instances never seen by a lineage, one contract for every deliverable, a failed episode
  scores zero (intention to treat), blocks as the unit of inference (30 or 36 paired blocks).
- **Decision rule.** Equivalence margin 0.05 fixed before any data, two one-sided tests; four verdicts (advantage,
  disadvantage, equivalence, uncertain). Plans committed and registered externally (OSF) before each study.
- **Result.** R minus F +0.003 at generation 5 (90% interval -0.027 to +0.032) and +0.010 at generation 10; both
  beat the seed by about 0.045. R rewrote itself heavily (24 to 127 lines) and changed how it spent its budget,
  without an endpoint advantage. With a weaker seed R was worse than F (-0.055).
- **Their diagnosis.** Noisy evaluation and selection: fresh re-measurement removed about half of the internally
  claimed gains (0.036 of 0.082 for F, 0.042 of 0.073 for R). A winner's curse inside the loop.
- **Pointers from its related work, not checked by us:** DGM and HyperAgents report advantages of self-improvement
  over a fixed meta-agent, without matched meta-level budgets as far as that paper could find; a 2026 result
  (Moser et al.) that no always-halting acceptance gate is both sound and complete for general self-modification.
  So the literature is mixed, not uniformly null; the null results are the ones with matched budgets.
- **Of practical interest to Frank:** the authors are independent researchers, the paper has a section "Use of AI
  agents" stating that a Claude model coordinated the research and Codex agents implemented and ran it, and the
  plans were registered on OSF. It is on arXiv. That is a working precedent for how this project could publish.

*Waiting for Gödel* (Surina, Foster, Kirsch, Hughes; arXiv 2612.06167; by extraction)
- **Definition.** Recursive self-improvement is a loop in which improvements also make the system better at
  producing further improvements; the test targets that premise directly.
- **Protocol.** A child edits a fresh copy of its own parent under the same budget (editor advantage), and in the
  "multi-target editor swap" an evolved editor and the initial editor A0 each make three independent edits to a
  shared set of fixed targets. Five models, three benchmarks (Polyglot, Terminal-Bench 2.0, ARC-AGI-3), 10 to 20
  generations. Edits are bounded by six hours of wall clock, with no token cap.
- **Result and their explanation.** Scores rise; editor advantage is not consistently above zero. Evolved harnesses
  mostly codify routines a capable initial agent already performs, and accumulated instructions sometimes mislead
  later edits. Controller, orchestrator and evaluators are protected code.

**What our architecture can measure that these cannot.**
1. *No selection noise.* Constructor counts are deterministic, so an acquired rule's gain is exact on a given world
   and cannot be a winner's curse inside the loop. Their main suspected limiter is absent here by construction.
2. *Exact counterfactuals for single mechanisms* (8.4), where they can only compare whole lineages.
3. *A budget in primitive operations.* Their envelopes count calls, and they note that a call-counted envelope
   cannot bound what a reasoning model computes per call. Ours counts every step application.
4. *Inspectable acquisitions.* An acquired rule is a bounded program of a few steps; their evolved editors change
   3,000 to 115,000 lines.
What we cannot offer: their systems start from capable models and work on real software tasks. Ours starts from
nine primitives on generated worlds. The comparison is of measurement, not of capability.

**Adopted for MIRROR-0's design (when it is fixed).** The F-against-R estimand with a stateful fixed driver; one
resource vector per lineage with every nested cost charged, including the search for the rule; sealed endpoint
worlds; a pre-specified equivalence margin so that a null is informative; intention to treat; external
registration (OSF) of the plan before the run.

## 9. The utility problem and set-level retention: what to borrow now (2026-12-05)

Astra's list (`research/chatgpt_outbox.md` (35), (37)), checked against primary records before being written
here. "Checked" means the record below was opened; unless said otherwise only the bibliographic record or the
abstract was read, not the paper. Section 7.1 already cites the utility problem, COMPOSER, Macro-FF and quality
diversity in one row; this section adds the rest and says what each gives us with the data we already hold.

### 9.1 Sources and how far each was checked
| work | record checked | read |
|---|---|---|
| Cuculich, *On the Value of Abstractions: Abstraction Selection in Bounded Program Synthesis* | author's page: preprint dated 2026-09-20, marked not peer reviewed | abstract only. It reports: selection by search cost solved 4.08 more test problems of 100 than selection by compression; at 30,000 program attempts performance peaked at 11 abstractions and fell below the primitive-only solver at 20; the losses were recovered by a larger budget. The PDF, code and data were not opened. |
| Gratch and DeJong, *A statistical approach to adaptive problem solving* (COMPOSER), Artificial Intelligence, 1996, doi 10.1016/s0004-3702(96)00011-2 | Crossref | record only |
| Smyth and Keane, *Remembering To Forget: A Competence-Preserving Case Deletion Policy for Case-Based Reasoning Systems*, IJCAI 1995, pp. 377-382 | IJCAI proceedings page (ijcai.org/proceedings/1995/50), opened 2026-12-05 after Astra supplied it; my earlier "not found" was a gap in Crossref, not a doubt about the paper | first lines of the abstract (it opens with the utility problem) |
| Zhu and Yang, *Remembering to Add: Competence-preserving Case-Addition Policies for Case Base Maintenance*, IJCAI 1999, pp. 234-240 | IJCAI proceedings page (ijcai.org/proceedings/1999/35) | first lines of the abstract. Astra reports that it identifies cases where the 1995 deletion policy fails to preserve competence; not read here. The authors are Zhu and Yang, not Smyth and Keane. |
| Ellis et al., *DreamCoder: growing generalizable, interpretable knowledge with wake-sleep Bayesian program learning*, Phil. Trans. R. Soc. A, 2023, doi 10.1098/rsta.2022.0050 | Crossref | covered in section 7 from the arXiv version |
| Palmarini, Lucas, Siddharth, *Bayesian Program Learning by Decompiling Amortized Knowledge*, ICML 2024, PMLR 235:39042-39055 | PMLR page | abstract only |
| Xu, Hoos, Leyton-Brown, *Hydra: Automatically Configuring Algorithms for Portfolio-Based Selection*, AAAI 2010, doi 10.1609/aaai.v24i1.7565 | Crossref | record only |
| Garrett, Kaelbling, Lozano-Pérez, *Learning to Rank for Synthesizing Planning Heuristics*, IJCAI 2016, pp. 3089-3094 | IJCAI page | first lines of the abstract |
| Rayner, Sturtevant, Bowling, *Subset Selection of Search Heuristics*, IJCAI 2013, pp. 637-642 | IJCAI page | record only |
| Gstrein, Pollitt, Schidler, Fleury, Biere, *Learn to Unlearn*, SAT 2025, LIPIcs, doi 10.4230/LIPIcs.SAT.2025.14 | Dagstuhl page | record only |
| Pugh, Soros, Stanley, *Quality Diversity: A New Frontier for Evolutionary Computation*, Frontiers in Robotics and AI, 2016, doi 10.3389/frobt.2016.00040 | Crossref | record only |
| Botea, Enzenberger, Müller, Schaeffer, *Macro-FF*, JAIR, 2005, doi 10.1613/jair.1696 | Crossref | covered in section 7 |

### 9.2 What is not new in our results
The utility problem (valid acquired knowledge making a solver slower), marginal-utility estimation, competence-
preserving deletion, portfolio selection and library learning are established. Our measurements of this week
restate known effects on our own engine: a library that is too large loses to no library (20.4, world 42; H28;
HD1), and Cuculich's preprint reports the same shape with a peak and a fall under a fixed budget. Our failed
least-squares gate (22.7, 22.9) is the design error the 2016 ranking paper is about. Neither is a contribution.

### 9.3 What each gives us now, with data already recorded
| our problem (evidence) | borrowed idea | how it maps here, without new labels | status |
|---|---|---|---|
| the kept three are individually good and collectively useless (22.9 K, 22.11) | Hydra: add to a portfolio what most improves the portfolio as it stands | choose stones one at a time by the gain of the *set*, read from compositions the constructor has already built in the same pool | designed in `docs/INVENTION_ENGINE.md` 22.12 |
| redundant stones crowd out missing ones (20.4 interactions all negative) | competence footprint: keep what is not already covered by the rest | a candidate's coverage is the set of targets on which it gains; prefer candidates covering what the kept ones do not | arm in 22.12 |
| labels cost 6.7 to 31 lineages (22.5, 22.7) | COMPOSER: sequential statistical tests of whether a change improves utility, sampling only until decided | applies to direct valuation of a short list; not used until a short list exists that is worth valuing | deferred |
| the library obstructs search (clutter: 13 against 22 of 60) | DreamCoder and Macro-FF: a small active library chosen per task, the rest archived | archive every validated candidate; give each target a working set; needs a per-target selector we do not have | deferred; named for EDEN's memory design |
| good rejected candidates vanish (21.3: 44 of 48 themes generated) | quality diversity: an archive indexed by behaviour, one elite per cell | index the pool by which targets a candidate gains on; one stone per cell | arm in 22.12 |
| regression does not rank the top (22.9) | ranking objectives (Garrett et al. use RankSVM) | done in 22.10 with a pairwise perceptron; a RankSVM comparison is cheap and not yet run | open |

**Caution carried from the sources' own setting.** Hydra's portfolio members are alternative solvers; ours must
compose into one solution, so coverage of targets is not coverage of stages. Greedy set selection has guarantees
only under diminishing returns; K (22.9) suggests the opposite here, a jump at the third theme. So greedy is run
beside an exhaustive search over a short list, and neither is assumed sufficient.

## 10. Developmental program-search architectures: EURISKO, OOPS, Gödel machine, PowerPlay, Soar, DreamCoder (reviewed 2026-12-06)

Six older systems, each of which tried some part of what Genesis is now attempting: acquiring programs incrementally,
learning how to search, inventing its own problems, and improving the machinery that does the discovering. Sections 1,
6 and 7 cite most of them in one line each. This section checks them against primary records and asks what each one
showed, where it stopped, and what we can take from it now.

**Method and limits.** On 2026-12-06 I ran web searches and opened arXiv abstract pages, journal and proceedings
records, and the authors' own pages. "Verified" means the bibliographic record and the claim attributed to it were
seen on a primary page that day. Only DreamCoder's arXiv text (through ar5iv, a model's extraction) and the Frontiers
PowerPlay paper were read beyond the abstract. The 1980s papers (EURISKO, Soar) sit behind publisher logins or exist
only as scanned PDFs, so for them only the abstracts or records were checked. Figures not found on a primary page are
labelled as such. Nothing here was read in full by a person.

### 10.1 Sources and verification status
| work | primary record | status | read |
|---|---|---|---|
| Lenat, *EURISKO: a program that learns new heuristics and domain concepts. The nature of heuristics III*, Artificial Intelligence 21(1-2):61-98, 1983, doi 10.1016/S0004-3702(83)80005-8 | https://www.osti.gov/etdeweb/biblio/5249069 (abstract); https://dl.acm.org/doi/abs/10.1016/S0004-3702(83)80005-8 (record; page returned 403) | verified (2026-12-06), abstract | abstract only |
| Lenat and Brown, *Why AM and EURISKO appear to work*, Artificial Intelligence 23(3):269-294, 1984, doi 10.1016/0004-3702(84)90016-X; shorter version AAAI-83, pp. 236-240 | https://cdn.aaai.org/AAAI/1983/AAAI83-059.pdf (scanned, no text layer); https://www.sciencedirect.com/science/article/pii/000437028490016X (403) | verified (2026-12-06), record and abstract through search listings; full text not read | abstract only |
| Ritchie and Hanna, *AM: a case study in AI methodology*, Artificial Intelligence 23(3):249-268, 1984, doi 10.1016/0004-3702(84)90015-8 | https://researchportal.hw.ac.uk/en/publications/am-a-case-study-in-ai-methodology/ | verified (2026-12-06), record | first line of abstract |
| EURISKO's Traveller TCS tournament wins (1981, 1982) | secondary sources only (Wikipedia, Traveller wiki and forums, a 2025 blog that disputes "national championship") | **not verified** | — |
| Schmidhuber, *Optimal Ordered Problem Solver*, Machine Learning 54:211-254, 2004 (arXiv cs/0207097) | https://arxiv.org/abs/cs/0207097; author's page https://people.idsia.ch/~juergen/oops.html | verified (2026-12-06) | abstract and author's page |
| Schmidhuber, *Gödel Machines: self-referential universal problem solvers making provably optimal self-improvements* (arXiv cs/0309048, v5 2006) | https://arxiv.org/abs/cs/0309048 | verified (2026-12-06) | abstract |
| Steunebrink and Schmidhuber, *Towards an actual Gödel machine implementation*, in Theoretical Foundations of AGI, Atlantis 2012, pp. 173-195, doi 10.2991/978-94-91216-62-6_10 | https://repository.supsi.ch/4553; https://link.springer.com/chapter/10.2991/978-94-91216-62-6_10 | verified (2026-12-06), record and abstract through search listings | abstract only |
| Zhang, Hu, Lu, Lange, Clune, *Darwin Gödel Machine* (arXiv 2505.22954) | https://arxiv.org/abs/2505.22954 | verified (2026-12-06) | abstract |
| Schmidhuber, *PowerPlay*, Frontiers in Psychology 4:313, 2013, doi 10.3389/fpsyg.2013.00313 (arXiv 1112.5309) | https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2013.00313/full | verified (2026-12-06) | about three quarters of the text, through a model's extraction |
| Srivastava, Steunebrink, Schmidhuber, *First experiments with PowerPlay*, Neural Networks 41:130-136, 2013 (arXiv 1210.8385) | https://arxiv.org/abs/1210.8385 | verified (2026-12-06) | abstract |
| Laird, Newell, Rosenbloom, *SOAR: an architecture for general intelligence*, Artificial Intelligence 33(1):1-64, 1987, doi 10.1016/0004-3702(87)90050-6 | https://philpapers.org/rec/LAISAA-5 (record); ScienceDirect listing | verified (2026-12-06), record | record only |
| Laird, Rosenbloom, Newell, *Chunking in Soar: the anatomy of a general learning mechanism*, Machine Learning 1:11-46, 1986, doi 10.1023/A:1022639103969 | https://mlanthology.org/mlj/1986/laird1986mlj-chunking/ | verified (2026-12-06) | abstract |
| Tambe, Newell, Rosenbloom, *The problem of expensive chunks and its solution by restricting expressiveness*, Machine Learning 5:299-348, 1990, doi 10.1007/BF00117107 | https://mlanthology.org/mlj/1990/tambe1990mlj-problem/ | verified (2026-12-06) | abstract |
| Laird, *Introduction to Soar* (arXiv 2205.03854, 2022) | https://arxiv.org/abs/2205.03854 | verified (2026-12-06) | abstract |
| Ellis et al., *DreamCoder* (arXiv 2006.08381); PLDI 2021, pp. 835-850, doi 10.1145/3453483.3454080 | https://arxiv.org/abs/2006.08381; https://ar5iv.labs.arxiv.org/html/2006.08381 | verified (2026-12-06) | arXiv v1 text through a model's extraction |
| Bowers et al., *Top-down synthesis for library learning* (Stitch), POPL 2023 (arXiv 2211.16605) | https://arxiv.org/abs/2211.16605 | verified (2026-12-06) | abstract |

### 10.2 System by system
**EURISKO** (Lenat 1983; Lenat and Brown 1984)
- *Shown.* The abstract reports results in eight domains: naval fleet design, set and number theory, LISP programming,
  biological evolution, games, 3-D VLSI design, heuristics that discover heuristics, and new kinds of slots. Heuristics
  are written as frames with many small slots rather than as one block of LISP, so that mutating the syntax tends to
  produce meaningful variants of the meaning. The fleet that is said to have won the Traveller TCS tournament in 1981
  and 1982 is reported only by secondary sources, and they disagree about the details (not verified).
- *Limits.* Lenat and Brown trace AM's stall to its inability to discover new, powerful, domain-specific heuristics
  for the fields it opened up. They describe learning heuristics as much harder than expected. Ritchie and Hanna
  criticise AM's methodology: the theoretical content of an impressive program is often left unstated. Lenat
  himself steered the EURISKO runs, so the system's contribution cannot be separated from his. No ablation or
  controlled replication was found.
- *Borrow.* Representation decides whether mutation means anything. Lenat and Brown call this the relationship
  between form and content, and section 1 already records it as "semantic locality". Store the machinery of
  discovery (heuristics, criteria) as data with the same mutation operators as the domain objects.
- *Open.* Can heuristics about heuristics accumulate without a person in the loop? Is there a representation in which
  rules for discovery keep semantic locality as the domain changes?

**OOPS** (Schmidhuber 2004)
- *Shown.* The system solves a sequence of tasks, each by bias-optimal search in program space, and stores solutions
  as non-writable code that later programs may call or copy. According to the abstract it learns to solve all n-disk
  Towers of Hanoi tasks for n up to 30 (the minimal solution has 2^n - 1 moves), helped by simpler context-free
  language tasks solved earlier. The author's page describes the schedule: half of the search time goes to programs
  that begin with the most recent successful program as a prefix, and half to fresh programs, time-shared across
  all tasks so far.
- *Limits.* The author's page states that OOPS does not apply directly to lifelong reinforcement learning, where
  testing a candidate would use up the rest of the agent's life, and that its recursive backtracking is about eight
  times slower than the theoretical optimum. Compute figures were not found on a primary page. The following are my
  reading, not the author's: the task sequence is ordered by hand, the instruction set is designed by hand, and
  reuse is by prefix rather than through a library indexed by type.
- *Borrow.* **A fixed fraction of the budget spent extending the last successful program**, so that earlier solutions
  shift the search bias without replacing fresh search. Optimality holds because the old-solution share of the
  budget is bounded, which also caps the loss when reuse does not help.
- *Open.* Which earlier solutions should be extended when there are many? How should the half-and-half split adapt?

**Gödel machine** (Schmidhuber 2003-2006; Steunebrink and Schmidhuber 2011-12)
- *Shown.* A theoretical design: a self-referential solver rewrites any part of its own code once a proof searcher
  finds a proof that the rewrite improves expected utility. The abstract claims the rewrite is globally optimal
  within that axiom system. No experiments are reported. Steunebrink and Schmidhuber built a virtual machine able
  to run self-referential code. Their abstract poses the questions that an implementation raises (what counts as a
  change, how arbitrary it may be). It reports no performance results.
- *Limits.* The Darwin Gödel Machine paper states that proving most changes beneficial is "impossible in practice".
  It therefore validates changes empirically on coding benchmarks (SWE-bench 20.0% to 50.0%, Polyglot 14.2% to
  30.7%, from its abstract). Section 8.5 records that self-modification gains measured under matched budgets have
  so far been null.
- *Borrow.* An install rule for self-changes: a change is accepted only when evidence the change cannot shape says it
  helps. EX-0 and the sealed evaluation already follow this rule. The Gödel machine is the strict version, which
  demands a proof.
- *Open.* Is there an intermediate between proof and test, for example soundness proved for a restricted class of
  rewrites? That class is exactly what Cosmos's law mining failed to obtain.

**PowerPlay** (Schmidhuber 2011/2013; Srivastava, Steunebrink, Schmidhuber 2013)
- *Shown.* The system searches over pairs (new task, modified solver) in order of computational cost. A pair is
  accepted if the old solver cannot solve the new task and the new solver solves the new task and every task accepted
  before it. Experiments with a self-delimiting recurrent network (SLIM RNN) report developmental stages,
  self-modularisation, and frequent reuse of code from skills invented earlier. The abstract gives no quantitative
  results.
- *Limits (the author's own).* The search is greedy and can trade large long-term gains for small immediate ones.
  Inventing new tasks without forgetting old ones gets harder over time. On a limited architecture, generalisation
  can use up the easy unsolved tasks. The claim that re-validation need not grow with the size of the repertoire
  rests on tracking which solver components each task uses and re-testing only the tasks that touch modified
  components. The extraction found no demonstration of that claim at scale.
- *Borrow.* **The simplest still-unsolvable task as the generator of self-set problems**, with a **retention test
  restricted by dependency tracking**. A "compression" variant also accepts changes that make old solutions cheaper.
  Learning to solve the same tasks faster is the developmental closure we are after.
- *Open.* Are self-invented tasks useful for outside tasks? The published experiments do not measure this. How
  should the task space be bounded so that the "simplest" new task is not trivial noise?

**Soar chunking** (Laird, Rosenbloom, Newell 1986-87; Tambe, Newell, Rosenbloom 1990)
- *Shown.* When an impasse opens a subgoal, its resolution is compiled into a rule (a chunk) that later skips that
  work. One mechanism acquires both search-control knowledge and operator implementations, on puzzle and
  expert-system tasks, and the 1986 paper adds macro-operators. Later versions of Soar (Laird 2022) add
  reinforcement, semantic and episodic memory beside chunking.
- *Limits.* "Expensive chunks": some learned rules cost so much to match that they slow the whole system and make its
  performance impossible to guarantee. Matching is NP-hard in the worst case. The fix restricts the representation
  language so that every chunk can be accessed with bounded effort. A figure of four times slower after learning on
  the Eight Puzzle circulates in secondary summaries and was not seen on a primary page.
- *Borrow.* **Learning triggered by impasses**: acquire knowledge exactly where search failed. Our partial fits are
  impasses. Chunks are learned search control, the oldest form of "small learned search guidance". **Bound the
  match cost by restricting the form of what may be stored.** This is the same lesson as "knowledge has a branching
  cost" (CLAUDE.md), found decades earlier.
- *Open.* Does chunking learn the representations that make later impasses smaller, or only cache answers to
  impasses already met?

**DreamCoder** (Ellis et al. 2020/2021)
- *Shown.* Wake: solve tasks with a neural recognition model guiding the search. Sleep: refactor the solutions into
  library abstractions, and train the guide on replayed tasks and on "dreams", tasks sampled from the current
  library. The system was run in eight domains. In text editing it went from 3.7% to 79.6% of 108 SyGuS problems
  solved within 10 minutes; with 1 hour and 8 CPUs per problem it reached 84.3%, against 82.4% for CVC4. In physics it learned 93% of 60 laws and
  identities after eight wake-sleep cycles. In LOGO and towers no alternative model solves more than 60% of held-out
  tasks while DreamCoder solves nearly all. Library depth correlates with tasks solved (r = 0.79). Removing dreaming
  lowers performance and gives shallower libraries. All these figures come from the arXiv text by extraction.
- *Limits (the authors' own).* Typical training takes about a day on 20 to 100 CPUs; one domain took about five days
  on 64 CPUs. Refactoring time grows exponentially with the bound on evaluation steps (they used 3). Each domain
  needs 100 to 200 training tasks chosen by people. The authors name self-generated problems as a next step they did
  not take. Stitch reports library learning 3 to 4 orders of magnitude faster than DreamCoder's refactoring, with
  comparable library quality.
- *Borrow.* **Dreams**: train guidance on tasks the current library generates, so guidance stays matched to the
  library as it grows. Library for depth, recognition for breadth: section 7 already adopts this split. Measure library
  depth as a predictor.
- *Open.* Can the system choose its own tasks? Can the guide be something other than a network (section 8.1 item 3)?
  Does the library keep helping once tasks are not ordered by people?

### 10.3 Prior art -> what EX NIHILO should borrow, test, or avoid
| prior art | borrow | test here | avoid |
|---|---|---|---|
| EURISKO | discovery rules stored as mutable data with semantic locality (the stone criteria and phase ordering as programs, as in MIRROR-0, 8.3) | do mutations of an acquired rule give meaningful variants more often than mutations of a random rule of equal size? | a person steering runs while the gains are credited to the system; claims without controls (Ritchie and Hanna) |
| OOPS | a bounded share of the counted budget spent extending recent successes; old solutions frozen but copyable | the depth curve (one level per six-fold time) with and without the split, at equal counted steps | an unbounded reuse share; the bound is what makes reuse safe |
| Gödel machine / DGM | a change installs only on evidence it cannot shape; proof where a restricted class allows it | a soundness check in context for Cosmos laws (10.4 E4) | treating finite agreement on probes as certification: 43.2 found only 35% of laws agree on final probes |
| PowerPlay | simplest still-unsolvable task plus a solver change; a retention test restricted by dependency tracking; a compression variant | self-set curriculum against random and no curriculum on held-out reach (10.4 E2) | judging self-invented tasks by their own count; the endpoint must be tasks set by others |
| Soar chunking | learning triggered by impasses; learned search control; match cost bounded by form | partial fits as impasses: acquire the missing piece where search stopped | stored entries whose match or branching cost is unbounded (expensive chunks, H28, HD1) |
| DreamCoder | dreams for training guidance; library depth as a measured predictor; Stitch-style refactoring | a small, non-network guide trained on library samples, judged on a fresh seed | 100-200 tasks curated by people as the only source; refactoring with exponential cost in an evaluation bound |

### 10.4 Cheap experiments suggested
Each one runs on existing machinery, compares conditions inside one run at equal counted steps, and is judged on a seed
not used to shape it (CLAUDE.md lessons).
- **E1. OOPS split (bias shift).** Give half the enumeration budget to programs containing one of the last k
  acquired successes as a fixed subterm, and half to plain enumeration. Controls: the same split with k random
  enumerated programs of equal size, which separates "success" from "any fixed prefix"; plain enumeration. Endpoint:
  the depth reached against log compute, and whether the 5-operator transformation of 43.2 is reached when a 3-operator
  part of it was solved earlier. A few CPU-hours.
- **E2. PowerPlay-lite.** Generate candidate tasks as outputs of small programs, built with the first-class program
  operators and ordered by description length. Take the simplest task not solved within budget B and allow one
  library change. Accept the change only if every task accepted so far is still solved within B, re-testing only
  tasks whose solutions use a changed entry. Compare held-out reach on tasks authored by others against a random
  self-set curriculum and against no curriculum, at equal total steps. Report how often the retention test rejects.
- **E3. Impasse-triggered acquisition (Soar).** When search ends with a partial fit, spend a bounded budget searching
  for the single program that completes it, and store that program. Compare against storing the same number of
  programs chosen by the current criterion. Charge each stored entry its measured branching cost, and test a form
  restriction (for example a single output type and arity at most 2) to keep entries "cheap chunks".
- **E4. Soundness in context for Cosmos laws (the Gödel machine standard, relaxed).** Before a law counts as certified,
  substitute both sides into m random enclosing programs drawn from the enumerator and require agreement on fresh
  probes. Report how many of the 5,231 laws survive, and whether the survivors still give sound rewrites on the 43.2
  final probes. Evaluation only, no search: minutes.
- **E5. Dreams for small guidance (DreamCoder).** Sample programs from the current library, execute them to make
  tasks, and train the planned small learned guide on those tasks only. Judge it on a fresh seed against a guide
  trained on real tasks and against no guide, at equal steps including training.

**Order.** E4 first: it is the cheapest and it decides whether Cosmos's laws can feed transformations at all. Then
E1, which tests the depth limit directly. E2 and E3 next. E5 only once the learned guide exists.

### 10.5 What this review does not change
None of these systems demonstrates developmental closure under matched budgets. Section 8.2 records the same gap for
recent language-model work. PowerPlay and OOPS come closest by design, but the records read here report no controlled
comparison with plain search at equal compute. Soar's chunks and DreamCoder's libraries are measured as speed-ups or solve rates on fixed
task sets. So the verdict of section 7.2 stands: the ideas are not new, and a controlled measurement of whether
acquired mechanisms improve later acquisition would still be the contribution.

**Clarification (2026-12-06, after Astra, outbox (76)):** OOPS and DreamCoder *do* demonstrate earlier acquisitions
making later discovery faster (OOPS reuses earlier programs on harder tasks, e.g. Towers of Hanoi; DreamCoder's libraries
and recognition model speed up later synthesis). What they do not report is a comparison against plain search at
equal *lifecycle* compute (acquisition included) with frozen, matched-compute and unrelated-knowledge controls. Any
claim of ours must rest on that precise difference, not on "nobody showed cheaper later acquisition", which is false.
**Ruler:** Cosmos's law mining (OB2) is itself a reproduction of Ruler's rewrite inference (Nandi et al., OOPSLA 2021,
arXiv 2108.10436; section 7 row 7). For Genesis's acquired program transformations (INVENTION_ENGINE 43.5), the
stronger conventional baseline is therefore not a lookup of Ruler-style laws but *anti-unification* over the law pairs
(generalising "f(g(h(X))) → f(X)" directly from the examples), and equality saturation for applying them.
