# Can a persistent program-synthesis organism acquire improvements to its own learning machinery? Design and preliminary record of the REI-A/REI-B experiment

**Status: draft skeleton, 2026-12-07. Not for submission.** The central experiment has not been run. No mechanism
that REI acquired herself has been shown to improve her learning machinery. Every working gain reported below was
taught or engineered by the developers, or holds only within the distribution it was fitted on. The abstract,
results and discussion are placeholders.

**Authors:** to be decided (see the provenance note in section 9).

**How to read the sources.** "IE §n" is section n of `docs/INVENTION_ENGINE.md` on branch `explore/invention-engine`
(commit 0b1b28d). Every `results/...` directory named here is on that branch, not on `main`. "PRIOR_ART §10" is
`docs/PRIOR_ART.md` on the same branch. EXT-1 is the draft preregistration `research/prereg_ext1_draft.md` on that
branch. Nothing in `research/sealed/` was read for this draft.

---

## Abstract (placeholder)

*To be written after REI-A/REI-B has run.* It will state the central hypothesis (section 1.2), the substrate
(section 3), the comparison and its controls (section 4.3), and whether the result passed each of the six
publication criteria (section 4.4). It will report negative findings as plainly as positive ones.

---

## 1. Introduction

### 1.1 Three questions, kept apart
The programme behind this paper asks questions at three levels (IE §64). They differ in scope and in status, and
this paper addresses only the third.

| level | question | status (2026-12-07) |
|---|---|---|
| EX NIHILO, the overarching ambition | Can an artificial cognitive system sustain cumulative expansion of its effective invention space through self-generated experimentation, without humans continually specifying new objectives, representations or domains of application? | long-term objective; not tested |
| REI, the developmental question | Can an artificial cognitive organism acquire existing scientific knowledge, independently invent computational mechanisms, and incorporate those discoveries into its own architecture to achieve sustained cognitive development? | research programme; parts in progress (curriculum IE §62–63, memory IE §61); invention not shown |
| This paper, the central hypothesis (IE §55) | Can a persistent computational intelligence autonomously acquire improvements to its own learning machinery that progressively reduce the computational cost of reaching a specified capability level on unfamiliar problems, compared with fixed-machinery and conventional-optimisation controls? | testable; **untested** |

The first two questions motivate the work. A result on the third would not answer either of them. A positive result
would show one bounded thing: that, in one substrate and at matched lifecycle cost, a lineage allowed to change parts
of its learning machinery became cheaper at reaching a fixed capability than an identical lineage that was not.

### 1.2 The hypothesis, operationally
The hypothesis (IE §55) is measured two ways:
1. the cost to reach a fixed capability level, and
2. the capability reached at a fixed lifecycle budget.

**All costs count:** acquisition, experimentation, failed attempts, validation, retention and execution. A lineage
that does not reach the level within budget is recorded as such, never dropped. The quality clause exists because of
pilot 1 (section 5.5): at fixed quality, the cheapest "improvement" was to search less.

"Learning machinery" means how the organism searches, decomposes, allocates effort, retains knowledge and decides
when to acquire (IE §47). It is distinct from ordinary knowledge (representations, transformations, programs), which
both arms of the experiment may acquire. "Recursive self-improvement" is not claimed because a mechanism improves
ordinary task performance (IE §64).

### 1.3 Why a controlled test is needed
Earlier systems already show that earlier acquisitions can make later discovery faster. OOPS reuses earlier programs
on harder tasks, and DreamCoder's libraries and recognition model speed up later synthesis (PRIOR_ART §10.5,
clarification). So "later acquisition got cheaper" is not new. What we have not found in the records we read is a
comparison against plain search at equal *lifecycle* compute (acquisition included), with frozen, matched-compute and
unrelated-knowledge controls, in which the improved component is part of the learning machinery and was acquired by
the system itself. That precise difference is the contribution this paper would make if the experiment succeeds.

### 1.4 What exists now
REI is one persistent individual, a lineage of write-once checkpoints with provenance on everything she holds (IE
§32). She reasons with several program-search peers over a bounded JSON program language, acquires program
transformations with a taught algorithm and her own search, stores acquisition procedures as programs she can run
and vary, and has an active semantic memory (section 3). Of the developmental stages listed in IE §47, acquisition
and retention are partly shown; reflection, experimentation, transfer, self-improvement and compounding are not.

### 1.5 Planned contributions (conditional)
1. A substrate and protocol in which "taught", "acquired" and "transferred" are enforced by code, so that credit for
   any gain can be assigned (section 3.2).
2. The REI-A/REI-B design with matched lifecycle accounting, a prior headroom check, and six publication criteria
   fixed before the run (sections 4.3, 4.4).
3. The result, positive or negative.
4. A record of negative and null preliminary results that constrain what the experiment can show (section 5).

---

## 2. Related work

All citations below were checked against a primary record. Section 10 gives the record and the date of each check.

### 2.1 Library learning and program synthesis
**DreamCoder** (Ellis et al., PLDI 2021; arXiv 2006.08381) alternates a wake phase, in which a neural recognition
model guides search, with a sleep phase that refactors solutions into library abstractions and trains the guide on
replayed and "dreamed" tasks sampled from the library (PRIOR_ART §10.2). It is the closest precedent for REI's
recognition (section 3.7) and its library macros. The authors report that each domain needs 100 to 200 training tasks
chosen by people and name self-generated problems as a step they did not take (PRIOR_ART §10.2, read through a
model's extraction of the arXiv text). DreamCoder improves its library and guide, which are knowledge in our sense;
its learning procedure is fixed.

**Stitch** (Bowers et al., POPL 2023; arXiv 2211.16605) learns multi-argument abstractions by top-down search and
reports library learning 3 to 4 orders of magnitude faster than DreamCoder's, with 2 orders of magnitude less memory
(abstract). REI uses `stitch_core` as a taught mechanism for multi-hole abstractions in construction (IE §59).

**Ruler** (Nandi et al., OOPSLA 2021; arXiv 2108.10436) infers rewrite rules by equality saturation and reports
rulesets 5.8 times smaller, synthesised 25 times faster, than a CVC4-based tool (abstract). Cosmos's law miner, the
source of the material REI acquires transformations from, is a reproduction of Ruler's method, not a new mechanism
(PRIOR_ART §10.5; IE §51).

**Anti-unification** (least general generalisation; Plotkin 1970) is the conventional way to generalise rewrite
pairs, and PRIOR_ART §10.5 names it as the strong baseline for REI's searched transformations. REI uses it as a taught
acquisition peer (IE §44).

**Inductive logic programming.** Popper (Cropper and Morel, arXiv 2005.02259) learns logic programs from failures.
Hocquette and Cropper (arXiv 2408.12212; IJCAI 2025) decompose list-function examples into per-element facts and
report 52 % of Rule et al.'s list functions at 60 minutes per task under leave-one-out cross-validation (IE §36.3, read
from the IJCAI page). Our own run of upstream Popper with a generic element-wise encoding solved 0 of 50 development
tasks on whole outputs (IE §38.1); that measures our encoding at least as much as Popper.

**Program synthesis from trained networks.** MIPS (Michaud et al., arXiv 2402.05110) converts a trained RNN into a
finite-state machine and recovers Python code by symbolic regression; it solves 32 of 62 algorithmic tasks, 13 of
them not solved by GPT-4 (abstract). It is relevant to a planned, separate track in which REI queries a small locally
trained network and tries to recover a matching program (IE §62, XENOGENESIS-0). That track is not part of this
paper's experiment.

**Benchmark.** Rule et al.'s 250 list functions come from Joshua Rule's MIT PhD thesis (2020) and are distributed as
the BIG-bench task `list_functions` (Srivastava et al., arXiv 2206.04615). They are EXT-1's material (section 4.2).

### 2.2 Self-improving and self-referential systems
**OOPS** (Schmidhuber, Machine Learning 54, 2004; arXiv cs/0207097) solves a task sequence by bias-optimal search and
stores solutions as frozen code that later programs may call; half the search time goes to extending the most recent
success. The abstract reports Towers of Hanoi solved for up to 30 disks with help from earlier tasks (PRIOR_ART
§10.2). REI's OOPS factor in F1 implements this time-sharing (IE §59).

**The Gödel machine** (Schmidhuber, arXiv cs/0309048) is a theoretical design that rewrites any part of its own code
once a proof searcher proves the rewrite beneficial. No experiments are reported in the abstract (PRIOR_ART §10.2).

**The Darwin Gödel Machine** (Zhang, Hu, Lu, Lange and Clune; arXiv 2505.22954) replaces proof with empirical
validation: a foundation model proposes new versions of coding agents drawn from an archive, and each change is
validated on coding benchmarks. It reports SWE-bench rising from 20.0 % to 50.0 % and Polyglot from 14.2 % to 30.7 %,
and outperforming baselines without self-improvement or open-ended exploration (abstract).

**Hyperagents** (Zhang et al., arXiv 2603.19461) put the task agent and the meta agent into one editable program, so
that the modification procedure is itself modifiable. The abstract reports that DGM-Hyperagents improve over time
across diverse domains, outperform baselines without self-improvement or open-ended exploration, and that meta-level
improvements (persistent memory, performance tracking) transfer across domains and accumulate across runs. This is
the closest prior work to REI-B's aim. The differences we can state from the abstracts: the proposals come from a
foundation model, and the substrate is agent code. REI has no language model inside its runtime (AGENTS.md §4), its
modifiable machinery is bounded JSON data, and our design charges every acquisition and validation cost to the
lineage. We have not checked how either paper accounts for compute, and claim no difference there.

**PowerPlay** (Schmidhuber, arXiv 1112.5309; Frontiers in Psychology 2013) searches over pairs of a new task and a
solver modification, accepting a pair when the new solver solves the new task and every earlier one and the old
solver does not. First experiments (Srivastava, Steunebrink and Schmidhuber, arXiv 1210.8385) report developmental
stages and frequent reuse of earlier skills; PRIOR_ART §10.2 found no quantitative comparison with plain search in the
records read. PowerPlay's retention test is a model for REI-B's acceptance rule.

### 2.3 Open-endedness and LLM-driven discovery
**POET** (Wang, Lehman, Clune and Stanley; arXiv 1901.01753) co-generates environments and agents and lets solutions
transfer between them; **Enhanced POET** (Wang et al., ICML 2020, PMLR 119; arXiv 2003.08536) adds a domain-general
novelty measure and a measure of continued open-ended innovation. They motivate generating fresh material per
generation and measuring open-endedness, which the EX NIHILO ambition needs and this paper does not test.

**AlphaEvolve** (Novikov et al., arXiv 2506.13131) orchestrates LLMs that edit code under automated evaluators, and
reports, among other results, a procedure multiplying two 4×4 complex-valued matrices with 48 scalar multiplications
(abstract). **Voyager** (Wang et al., arXiv 2305.16291) is a GPT-4-driven Minecraft agent with an automatic
curriculum and a growing library of executable skills (abstract). Both show that evaluator-checked program search and
executable skill libraries work at scale with a language model as the proposer. REI's design deliberately excludes
that proposer from the runtime, which makes it a weaker searcher and makes credit for what it acquires easier to
assign.

### 2.4 Where this paper stands
None of the ideas REI uses is new: libraries, recognition, bias-optimal reuse, anti-unification, rewrite inference,
empirical validation of self-changes. PRIOR_ART §10.5 records the same verdict. What would be new is a controlled
measurement, at matched lifecycle compute and against fixed-machinery and conventional-optimisation controls, of
whether machinery changes the system acquired itself make later acquisition cheaper on material it has not seen.

---

## 3. Architecture

This section describes what exists on `explore/invention-engine` at 0b1b28d. Planned components are marked as such.

### 3.1 Substrate
- **Programs are bounded JSON data** (AGENTS.md §4), for example `[e_scan0, [d_max, X], X]` for the running maximum
  (IE §57). They are run only by the trusted evaluator (`cosmos.execute`) under kernel bounds: nesting depth at most 9
  (`cosmos.MAX_DEPTH`), numbers bounded by 1e12, operator arity at most 3, 256 nodes of fuel per evaluation and 4,096
  for nested evaluation (IE §57, §63).
- **No external code, network access or language model** runs inside the runtime (AGENTS.md §4).
- **Operator sets are versioned and default off.** The original operator files are pinned by preregistrations, so
  every extension is a new context installed by new runners: strict runtime type checks and preallocation bounds
  (`strict-v1`, IE §37); operators over rows with type-based pruning (IE §34.1–34.4); bounded folds and scans (IE §45);
  division and two-number fold state (IE §63).
- **Execution profiles** separate deterministic work from measured resources. Searches are sized by candidate counts,
  not seconds, so that what a procedure does cannot depend on machine load (IE §49, §54).

### 3.2 REI's lineage
REI is a Genesis organism state plus a section `state['rei']` (IE §32; `exnihilo/lineage.py`).
- **Store:** write-once checkpoints `lineage/rei/checkpoints/NNNN-<hash>.json`, a `HEAD`, and an append-only
  `history.jsonl`. An append-only episodic store holds every experience with a hash chain verified against the
  checkpoint; nothing is silently dropped (IE §35.1).
- **Provenance is enforced by code.** Every vocabulary entry is `acquired` (made by REI from her own experience),
  `taught` (supplied by the developers) or `transferred` (acquired elsewhere, for example by Cosmos or an
  experimental lineage). Nothing is relabelled. Architecture upgrades are recorded migrations that keep the old
  checkpoint. Experiences and acquisitions must name a partition, and `judging` or `sealed` raise, so judging
  material cannot enter the lineage (IE §32).
- **Forks** for experiments start from a recorded checkpoint hash; nothing returns except through an explicit
  consolidation that states its provenance (IE §32). REI-A and REI-B will be two such forks (section 4.3).
- **History so far** (IE §32.2, §32.4, §46.1, §56): checkpoint 0 was the starting Genesis with an empty acquired
  vocabulary. In task sessions on development material, REI acquired a polynomial-style coordinate basis herself
  (`acq1`), replaced it from her own accumulated memory with a better one (`acq2`) after a process restart, and used
  it. A grid session solved 0 of 20 tasks, which her acquisition does not apply to. Later migrations taught her
  first-class programs, anti-unification, progressive evaluation and folds (checkpoint 10); an acquisition session
  produced five program transformations (checkpoint 11); recognition was taught (checkpoint 12) and a recognition
  prior transferred (checkpoint 13). These are engineering records, not comparisons: the sessions saw different tasks.

### 3.3 Reasoning peers
REI reasons through one interface, `exnihilo/reasoning.py` (IE §40). A *peer* is a taught, versioned mechanism with
one call, `run(genesis, task, seconds) -> Attempt`. The interface itself checks whether a found program fits every
visible case, and records costs (wall, CPU, peak memory) and partial progress. `solve(...)` runs peers in the order
and time shares of a plan; `mode='compete'` keeps every fitting program and returns the simplest (IE §42).

| peer | what it does | source |
|---|---|---|
| `scheduled-v1` | Genesis's scheduled reasoner: forward enumeration builds a table of reached behaviours; acquired inverse "witnesses" turn target outputs into subgoals up to depth 3 and look them up (meet in the middle) | IE §40, §41 |
| `typed-v1` | forward search with row operators, type-based pruning and strict checks, with attempt traces | IE §34.4, §40 |
| `scheduled-typed-v1` | the scheduled loop with the typed forward enumerator | IE §41 |
| `contextual-v1` | forward search with a learned contextual operator-cost table (section 3.7) | IE §56 |
| `scheduled-lib-v1` | the scheduled loop plus REI's library as one-hole macros, her operator costs and folds | IE §60 |
| `semantic-v1` | recall and composition of remembered executables (section 3.8) | IE §61 |

**Attempt traces** (IE §35.2) record, per candidate, which visible cases it gets right (a fit mask), keep the first
program per distinct mask, and classify failures. A mask is evidence for construction, never a substitute for
correctness; exact fit on every visible case remains the only acceptance.

### 3.4 First-class programs
Programs can be values inside programs (IE §43; `exnihilo/programs.py`). A program value is a tagged record wrapping
the ordinary JSON program. Operators the enumerator can compose like any other inspect a program (size, root
operator, arguments), construct one (wrap in a named operator of the table, compose, substitute) and check or run one
(type check, evaluate through the trusted evaluator, agree on a finite list of inputs, never called equivalence).
Nested evaluation is limited to depth 2 and a shared budget of 4,096 nodes. Registering a constructed program is not
an operator: the runner registers it only after validation, with provenance.

### 3.5 Acquisition mechanisms
- **Representation acquisition** (IE §29.2): a coordinate basis for integer vectors is chosen by a two-part code over
  REI's own observations, with out-of-span observations charged as exceptions, and a cheap gate that skips the
  expensive search when elimination finds no proper subspace. Taught; the bases it produces are REI's.
- **Program transformations by search** (IE §43.1–43.6): from Cosmos's certified behaviour-preserving laws (pairs of
  a longer and a shorter program), Genesis searches over the program operators for transformations that map longer to
  shorter. *Progressive evaluation* screens candidates on a small sample of laws before scoring them on all training
  laws; without it the needed depth (4 to 5 operators) was not reached (IE §43.2). Every application is validated: the
  rewrite must be smaller, agree with the original on 16 probe lists, and both must be defined on at least 8 of them
  (IE §43.1, amended by §43.3 to check the law's domain).
- **Anti-unification** (IE §44; `exnihilo/antiunify.py`): first-order least general generalisation over the law
  pairs after replacing operator names with variables consistently, so that, for example, `V0(V1(V2(X))) → V0(X)`
  covers every law of that shape. Taught; the patterns it produces from transferred laws are acquired knowledge,
  recorded with the mechanism.

### 3.6 Acquisition procedures as programs
The first part of REI's machinery made modifiable is the acquisition procedure (IE §48, §53; `exnihilo/procedures.py`).
A procedure is JSON data: a sequence of at most 8 steps (16 after expansion) over a state of candidate transformations,
a case pool and a cost account, run by a trusted interpreter under a CPU budget.
- **Steps:** `antiunify`; `search k secs` (search on a sample of k cases, sized by candidates); `residual` (restrict
  the pool to unexplained cases); `rescore`; `keep share`; `reset`.
- **Control** (IE §53): `if` over four observables available during the run (`pool`, `explained`, `gain`,
  `budget`), with thresholds on a fixed grid, and `repeat` up to 3, nesting depth at most 2. No observable names a
  family or is computed from validation or held-out material.
- **Proposal generators** are taught: mutation, recombination, enumeration of short sequences, structural
  abstraction, and experience-informed edits driven by per-step yield (prune, reinvest, extend). The evidence they
  select on is REI's own (IE §48, §49).
- **Budgets are separated from semantics** (IE §54): a reserved finalisation lets `rescore` and `keep` always run,
  and every run reports whether its budget bound.
- **Novelty classes** (IE §48) are fixed before any search, so that "a procedure nobody anticipated" can be checked:
  procedures predicted by Claude and Astra are recorded in advance, and a best procedure is classed after normalisation
  as identical, an unanticipated parameter choice, an unanticipated composition, or a functionally distinct strategy.

### 3.7 Recognition
A learned prior biases enumeration (IE §52, §52.1; `exnihilo/guidance.py`).
- **G1** sets unigram operator costs in three frequency tiers (DreamCoder-lite).
- **G2** sets the cost of an operator by its parent operator and argument slot, fitted from (parent, slot, child root)
  counts in a corpus of programs that fit visible cases. No operator becomes unreachable. With an empty table the
  enumerator reproduces the base order exactly.
- **G3-count** (IE §52.6) selects among a portfolio of priors per task by nearest neighbours on task features, with
  fallback to uniform search. After review it is an optional selector, off by default (IE §52.8).
- **In REI:** the mechanism is taught (checkpoint 12) and one prior, `rec1`, is transferred from an experimental
  corpus with its scope recorded as "within-distribution gain, no shown transfer" (IE §56). Whether it enters REI's
  plan is not presupposed.

### 3.8 Active semantic memory
`exnihilo/semantic_memory.py` (IE §61, §62). A remembered executable is stored only if it type-checks and reproduces
all given cases (at least 2). For a new task, memories are scored by behavioural similarity of their outputs on the
visible inputs (also after one unary preprocessing step), weighted 0.8 against a smoothed usefulness rate of 0.2. The
top 8 are applied directly and offered to the enumerator as one-hole macros. Retention keeps at most a fixed number
active, ranked by usefulness, recency and size; nothing is deleted, archived entries can be reactivated, and taught
entries are protected. This runs on forks and educational lineages, never on the canonical lineage.

### 3.9 Who made what
| item | provenance | source |
|---|---|---|
| kernel, operators, all reasoning peers, acquisition algorithms, procedure interpreter and generators, recognition mechanism, semantic memory, validation rules | taught (developers) | IE §32–63 |
| Cosmos's certified laws used as acquisition material | transferred (Cosmos, OB2) | IE §43.1, §46 |
| bases `acq1`, `acq2`; the decision to replace `acq1` | acquired | IE §32.2 |
| transformations `tf1`–`tf3` (by anti-unification), `tf4`–`tf5` (by REI's search) | acquired, with mechanism named | IE §46.1 |
| recognition prior `rec1` | transferred | IE §56 |
| any improvement to the learning machinery | **none yet** | IE §64 |

### 3.10 Known limits of the substrate
Fold steps (in v1, two-number state at most) and higher-order bodies see only the element, with no closures; there is
no general bounded recursion; conditionals are monomorphic; there are no tuples, sets or graphs as values; nesting
depth is capped at 9, which forced Kadane's algorithm into a lagged form (IE §57, §63). Teaching dynamic programming
or graph search therefore needs substrate upgrades, which are architecture changes, not lessons (IE §57). An
enumerator defect (the last argument of a binary or ternary call is never the bare input) was found by the
architecture study; a corrected subclass exists, default off (IE §61).

---

## 4. Methodology

### 4.1 Two scoreboards, never merged (IE §58)
1. **External competence:** human-authored problems against strong baselines, including small language models and
   Claude with Python. Its first instrument is EXT-1.
2. **Autonomous development:** REI-A against REI-B. This is the paper's central experiment. Scoreboard 1 does not
   replace it.

A commercial gate is attached to scoreboard 1: if REI beats no small language model on any meaningful dimension
(accuracy, lifecycle cost, memory, reliability, improvement with experience), the architecture is reconsidered, not
extended (IE §58).

### 4.2 EXT-1: external competence (draft preregistration)
- **Material:** Rule et al.'s 250 list functions, pinned at BIG-bench commit ead5298, sanitized so that no runner reads
  the task description (IE §36, §36.2). 50 development tasks were split from 200 evaluation tasks before any use
  (seed 20261205). The development tasks are split again into 15 for calibration (headroom, spread, budgets; never
  selection) and 35 for configuration selection (seed 5801). The 200 evaluation tasks get **one run after the freeze**;
  their outcomes are never fitness feedback.
- **Protocol:** 8 visible examples given; a task is solved when the returned program reproduces all 24 hidden
  examples. No system sees descriptions, hidden examples or other tasks' outcomes.
- **Systems:** plain enumeration; Popper with our encoding; the strongest feasible conventional synthesis baseline
  (to be fixed before the freeze); small language models of about 0.5–1B, 3–4B and 7–8B parameters with a Python tool
  loop and identical attempt limits; Claude with Python; REI's best frozen configuration. Model downloads and the API
  budget need Frank's permission.
- **Costs reported:** accuracy; CPU, GPU and wall time; peak memory; for REI, acquisition cost, stored knowledge and
  amortised cost per later task; for language models, tokens and dollars. Lifecycle cost is compared, not only
  inference.
- **Readings (to be fixed with the freeze):** competitive with system X if REI ≥ X − 6 of 200; an advantage if
  REI ≥ X + 10 with a paired McNemar test at p < 0.05; an efficiency advantage if lifecycle cost per hidden-valid solve
  is lower at a competitive solve count.
- **Known limits:** BIG-bench is public, so language models may have seen these functions; no claim of relative
  generalisation rests on their results. The development tasks have shaped REI's architecture (IE §34–52) and are
  development data.
- **Configuration:** the F1 factorial selected plain forward search plus OOPS (section 5.3). EXT-1's text says the
  factorial sits on the typed, folds and backward base, while F1 ran on the plain forward base (IE §59, known limit).
  This must be reconciled before the freeze.

### 4.3 REI-A against REI-B (IE §47, §55, §64)
**Fixed so far.**
- Two forks of one REI checkpoint, with the same architecture, knowledge and total compute.
  - **REI-A** may acquire ordinary knowledge (representations, transformations, programs); its reasoning and learning
    machinery is fixed.
  - **REI-B** may also acquire improvements to its machinery. Each is proposed by REI-B, frozen, and judged by the
    trusted evaluator on experiences REI-B has not used.
- Several generations of independent experiences, with **no developer upgrades during the experiment**.
- Measured generation by generation, on material neither lineage has seen, at matched lifecycle compute: what each
  lineage solves and what it acquires; the cost to reach a fixed capability level; the capability reached at a fixed
  budget (IE §55). All costs count, and a lineage that misses the level is recorded.
- **The freeze** (IE §53, §55): after the remaining pre-freeze items, a hashed manifest records the mechanisms with
  versions and commits, REI's starting checkpoint, the proposal generators, and the evaluation rules, budgets and
  computational constraints. After it, improvements come only from REI's permitted learning processes. Other tracks
  (teaching, language, studying other architectures, externally engineered changes) stay out of the experiment
  (IE §64).
- **The first modifiable component** is the acquisition procedure (section 3.6).

**Controls named in the record.** Fixed machinery (REI-A); conventional optimisation of the same component at the same
budget, with random proposal and a conventional evolutionary search as in pilot 1 (IE §49); the same extra compute
given to the fixed machinery (as NONE+C in IE §29 and G0-2x in IE §52.1); unrelated knowledge of matched size (as
SHUFFLED in IE §30 and the random-program control of IE §62.1). The final arm list is **not yet fixed**.

**Headroom check before the run** (IE §64). On separate calibration material, an *oracle-selected* methodological
change (the best of a fixed set of procedure or recall variants, chosen with hindsight) must materially improve
performance. If it does not, the experiment would test a substrate ceiling, not autonomous development, and is
redesigned first. This rule follows from three cases where judging material lacked headroom (pilot 1, G3, ID1; CLAUDE.md
lessons).

**Open before the design is frozen.** The source of fresh, varied material for each generation (Cosmos's
purpose-free exploration and independently authored families, IE §47); the number of generations and the budgets; the
capability level; the threshold for "materially improve" in the headroom check; the replication plan.

### 4.4 Publication criteria (IE §64)
A positive result requires an improvement to REI's learning machinery that she acquired independently, and that:
1. shows a causal benefit under ablation;
2. transfers to independently authored problems;
3. generalises across meaningfully different task families;
4. survives matched lifecycle budgets;
5. improves *subsequent acquisition*, not only isolated task performance;
6. survives an independent rerun.

A result that meets some criteria and not others will be reported with the failed criteria named.

### 4.5 Measurement discipline (from the record)
- Designs and readings are fixed and committed before runners are written; amendments made before any result are
  labelled as such (for example IE §38, §62.1).
- Conditions are compared inside one run on shared material; cross-run absolute levels are not compared at short
  budgets (CLAUDE.md lessons).
- Searches are sized by candidate counts. Measured CPU for identical work rose up to 2.5-fold with 20 concurrent
  copies (IE §53.1, §49.2), so concurrency is fixed in each design and runs where a budget binds are reported apart
  (IE §54).
- Headroom is measured on calibration material, never by inspecting the judging set (IE §52.8).
- Screens are shaped on one seed and judged on another; a positive development pilot earns only a replication
  (IE §49; CLAUDE.md lessons).
- Visible-only fits (programs that fit the 8 visible examples and fail hidden ones) are reported as overfits.

---

## 5. Preliminary results, negatives included

All are development evidence. None tests the central hypothesis.

| result | what was found | verdict | source |
|---|---|---|---|
| transformation acquisition | REI's five acquired transformations simplify 1,781 of 2,000 held-out laws | positive, instance generalisation only; mechanisms taught | IE §43.5–46.1 |
| G2 recognition | +39 % and +54 % hidden-valid solves over uniform search on two seed sets | positive within the generator's distribution | IE §52.2–52.7 |
| G2 transfer | 14 against 16 on human-authored tasks | no transfer (neutral) | IE §52.4 |
| G3 selection | passes by the letter on material without headroom | uninformative; not a safe default | IE §52.8 |
| F1 factorial | recognition, Stitch and OOPS change nothing on human-authored tasks | null | IE §59.1 |
| M1 memory | memory does not help along a human-authored stream | null; negative transfer at the line | IE §61.1 |
| procedure search, pilot 1 | optimisers win only by searching less; experience-informed proposal not shown to help | no headroom; negligible margin | IE §49.1–49.2 |

### 5.1 Acquisition of program transformations
*Sources: IE §43.2–43.6, §44.1, §46.1; `results/transform-acquire-*-2026-12-06`, `results/rei-acquire1-2026-12-06`.*

Material: 400 training laws and 2,000 held-out laws drawn from Cosmos's 5,231 certified unary-chain laws, plus 500
unfamiliar random programs. Every arm validates each application (section 3.5).

| arm | held-out laws simplified (of 2,000) | unfamiliar simplified / confirmed on 32 fresh probes | knowledge stored |
|---|---|---|---|
| lookup of the same 400 laws | 97 | 13 / 7 | 28,294 B |
| search alone (REI, `tf4`–`tf5`) | 1,614 | 47 / 46 | 161 B |
| anti-unification alone (REI, `tf1`–`tf3`) | 1,464 | 49 / 49 | 148 B |
| **both, in REI's own session** | **1,781** | **56 / 55** | 309 B |
| lookup of all 5,231 laws (reference, not matched) | 2,000 | 153 / 53 | 368,148 B |

Counts for REI's arms are from her session's evaluation (IE §46.1); they equal the experimental arms of IE §43.5 and
§44.1, from which the storage sizes are taken.

- The first attempt, searching on all 400 laws, acquired nothing: the needed transformation is 4 to 5 operators deep
  and search reached 3 (IE §43.2). Progressive evaluation reached it, and every one of 18 sample portfolios acquired
  the main transformation (IE §43.6).
- Anti-unification found the main pattern in under 0.01 s; search took 120 s and fired more widely, because
  anti-unification keeps distinct operators distinct. Together they beat both (IE §44.1).
- **Limits.** This is instance generalisation: 77 % of held-out laws share their outer two operators with some
  training law (IE §43.2). The laws are Cosmos's; the program operators, validation and both acquisition mechanisms
  are taught. Agreement is on finite probes, not proof. No later acquisition has been shown to benefit from these
  transformations.

### 5.2 Learned recognition: within-distribution gain, no transfer
*Sources: IE §52.1–52.8; `results/guidance-r1-2026-12-06`, `results/guidance-r1-rep-2026-12-06`,
`results/guidance-r1-strict-2026-12-06`, `results/guidance-r1-rule-2026-12-06`, `results/guidance-g3-2026-12-06`.*

Grammars fitted on programs that fit the visible cases of 240 generated experience tasks; judged on 160 tasks from
other seeds, 200,000 candidates per task.

| arm (hidden-valid of 160) | R1 | R1-rep | R1 under strict-v1 |
|---|---|---|---|
| memory alone (corpus lookup) | 51 | 54 | – |
| G0 uniform | 76 | 70 | 76 |
| G1 unigram tiers | 74 | 70 | 74 |
| **G2 contextual** | **106** | **108** | **106** |
| G0 with twice the candidates | 76 | 71 | 76 |

- G2 beat G1 by 32 and 38 (the reading required 8), was worse in no judging family, and beat a doubling of compute.
  Against uniform search it is +39 % (R1) and +54 % (R1-rep). The result is identical under strict operators.
- **Leakage.** The generator repeats motifs across seeds: about a third of the judging tasks are solved by corpus
  lookup alone. G2 gains nothing on those; its whole gain is on tasks whose smallest found solution is a new
  composition of familiar links or uses a link absent from the corpus (+30 in R1, +38 in R1-rep). That classification
  depends on the solutions found, so it is diagnostic (IE §52.3).
- **No transfer.** Fitted on the same corpus and judged on Rule et al.'s 50 human-authored development tasks: G0 16,
  G1 13, G2 14 (IE §52.4). The learned prior is the generator's.
- **G3** (task-conditioned selection over four priors) passed its readings by the letter, but one source was at
  ceiling, the withheld source was solved identically by every option, and one source was missing. On human-authored
  tasks the selector chose a harmful prior confidently 3 times and rarely abstained. It is not a safe default
  (IE §52.8).

### 5.3 F1: no taught mechanism helps on human-authored tasks
*Sources: IE §59–59.1; `results/f1-calibration-2026-12-06`, `results/f1-development-2026-12-06`.*

An 8-cell factorial of recognition (R), Stitch abstractions (S) and OOPS reuse (O) on plain forward search, strict-v1,
200,000 candidates per task, knowledge from a 108-program generated corpus.

| cell | BASE | R | S | O | RS | RO | SO | RSO |
|---|---|---|---|---|---|---|---|---|
| development solves (of 35) | 11 | 11 | 11 | 10 | 9 | 11 | 10 | 10 |
| development CPU s | 559 | 648 | 555 | 404 | 823 | 602 | 421 | 794 |

Main effects: R −0.25, S −0.75, O −0.25 solves (the reading required +3); O saves about 91 CPU s. **No mechanism has an
effect.** The runner's first summary wrongly reported S +4.75 because the label `BASE` contains the letter S; effects
were recomputed from the saved rows. Diagnosis, not tested: the mechanisms are only as good as the knowledge they work
from, and the corpus's motifs are not what these functions need. REI's base search solves about a third of these
tasks and the taught mechanisms do not move that.

### 5.4 M1: memory does not help along a task stream
*Sources: IE §61–61.1; `results/m1-calibration-2026-12-07`, `results/m1-development-2026-12-07`.*

| arm | A (no memory) | A+ (corrected enumerator) | B (retain only) | C (random recall) | D (behavioural recall) | D+ |
|---|---|---|---|---|---|---|
| development solves (of 35) | 11 | 11 | 11 | 10 | 9 | 9 |
| development CPU s | 354 | 318 | 350 | 326 | 313 | 284 |

Memory does not help (D − max(A, C) = −2; +3 was required). D solved 3 tasks by direct recall and 6 by composing
memories at 12 % less CPU, lost 2 tasks plain search solves, and produced one visible-only fit: recall over-fits when
a memory merely agrees on the visible examples. The enumerator fix changed no solve and saved 10 % CPU. Negative
transfer is at the line (D = A − 2; the flag was for more than 2). M2, a teaching experiment, was running at the time
of writing and has no result here (IE §64).

### 5.5 Procedure search, pilot 1: no headroom
*Sources: IE §49–49.2, §51.1; `results/procedure-search1-2026-12-06`,
`results/procedure-search1-rejudge-quiet-2026-12-06`, `results/headroom51-2026-12-06`.*

Five arms of about 3,000 CPU s each searched over acquisition procedures (section 3.6) on 300 laws, selected on 100
validation laws with fitness = share simplified − 0.0005 × CPU s, and were judged on 2,000 held-out laws.

| arm | best procedure (normalised) | mean re-run fitness (quiet re-judge) | held-out of 2,000 |
|---|---|---|---|
| FIXED (REI's procedure) | `antiunify; search 16 120; keep 0.05` | 0.836 | 1,787 |
| ANTICIPATED (best of 5 predictions) | `search 16 20; residual; antiunify; keep 0.05` | 0.896 | 1,776 |
| RANDOM | `search 16 10; antiunify; residual; keep 0.02` | 0.908 | 1,787 |
| EVOLUTION | `search 16 5; antiunify` | 0.909 | 1,787 |
| EXPERIENCE | `antiunify; residual; search 16 5; reset; residual` | 0.917 | 1,794 |

- **Every optimiser beat FIXED only by searching less.** Coverage was the same (0.91–0.92); anti-unification alone
  covers about 90 % of this material.
- EXPERIENCE passed its reading by one validation law and about 4 CPU s, and its best came from the fallback
  mutation, not from an experience-informed generator. Its held-out margin (+7) is the size of a load-dependent
  effect found in the re-judge: when the budget binds, a procedure's final filtering step can be skipped. **No
  experiential advantage is claimed.**
- Residual-first acquisition (Astra's favourite, procedure B, and Claude's second prediction, A) lost about 100
  held-out laws against Claude's first prediction (1,681 against 1,781): a finding about acquisition order that no one
  predicted. No functionally distinct strategy was found.
- The held-out column is from the first judge, run under load. In the quiet re-judge FIXED's final `keep` step ran and
  it simplified 1,781 (IE §49.2).
- Break-even of optimisation against its savings: about 21 acquisition sessions; REI has run one.
- Fresh law families mined for pilot 2 have headroom in only one family of four (and in a mixture dominated by it),
  and the best procedure differs by family (IE §51.1).

### 5.6 Other records relevant to the design
- **Representation acquisition without a hand** (IE §29.1, §29.3; `results/eh-lifecycle-dev1-2026-12-05`,
  `results/eh-lifecycle2-dev1-2026-12-05`): on one generated family, a lineage that acquired, checked and registered
  its own basis beat no acquisition, six times the search compute, and equal allocation (41 against 8 of 160;
  76 against 8 with robust acquisition), and spent 1.0 CPU s per stream where there was nothing to acquire. It reached
  about 60 % of a hand-transferred basis. Development material, one family; the unit is the stream of 16 orders of 20
  tasks.
- **External baseline levels on the 50 development tasks** (IE §36.1, §38.1, §40.1, §41.1, §45.1): forward search
  14–16, Genesis's scheduled reasoner 17–18 with 3 overfits, the union of two peers 19–20, folds 15 → 17, Popper with
  our encoding 0 on whole outputs. These are not comparable to published figures until protocols are matched.

---

## 6. Threats to validity

**Construct validity**
- *Knowledge against machinery.* The boundary between what REI-A may acquire and what only REI-B may acquire must be
  defined in code before the run. A learned prior or a library can act like machinery; if the boundary is drawn
  loosely, REI-A's gains blur the contrast.
- *"Autonomously acquired."* The proposal generators, the interpreter, the observables and the validation rules are
  taught. A REI-B improvement is a selection among proposals generated by taught operators. The novelty classes of
  section 3.6 make this graded and checkable, but the paper cannot claim invention of the generators themselves.
- *Finite agreement.* Transformations are validated on probes, not proved; Cosmos's laws are sound only on their
  stated domain (IE §43.3).

**Internal validity**
- *Machine load.* CPU for identical work varies up to 2.5-fold with concurrency, and a binding budget changed what a
  procedure did (IE §49.2, §53.1). Fitness that prices CPU is load-dependent unless concurrency is fixed.
- *Measurement errors already found:* the F1 label bug (IE §59.1), a mixed measure in IE §43.2 corrected in §43.3,
  an M2 control that controlled for nothing (IE §62.1), and the enumerator defect (section 3.10). Each was caught
  before or after a run by review. Others may remain; criterion 6 (independent rerun) exists for this reason.
- *Researcher degrees of freedom.* Designs and readings are committed before runners, but amendments before results
  occur, and the people who design the experiment also design the substrate.

**External validity**
- *Development material reused.* Rule et al.'s 50 development tasks have shaped the architecture since IE §34; every
  number on them is diagnostic. The 200 evaluation tasks are untouched.
- *Generator leakage.* Generated families repeat motifs across seeds (IE §52.2); within-distribution gains do not
  transfer (IE §52.4, §59.1).
- *Headroom.* Three comparisons were run on material without headroom (pilot 1, G3; ID1 earlier). The headroom check
  of section 4.3 addresses this for REI-A/REI-B only if its calibration material resembles the judging material.
- *Substrate ceiling.* Kernel limits (depth 9, no closures or general recursion, scalar or two-number fold state)
  bound what any machinery improvement can reach (section 3.10). A null result may reflect the substrate, not the
  hypothesis.
- *Benchmark exposure.* BIG-bench is public; language-model baselines in EXT-1 may have seen the functions.

**Statistical conclusion validity**
- Development effects shrink: 12–20-seed pilots have disagreed in sign (CLAUDE.md lessons). Several results above rest
  on one seed or one run. Streams of task orders are not independent tasks (IE §29.1).
- Fixed thresholds (for example +3 of 35) are coarse on small sets; differences of 1 to 2 tasks are within run-to-run
  variation at short budgets (IE §39.1, §40.1).

**Attribution**
- The research process uses language models (Claude, and Astra, a ChatGPT collaborator) for design, review and code.
  None runs inside REI's runtime, and their contributions are recorded, but "autonomous" in this paper refers to the
  runtime only (section 9).

---

## 7. Results (placeholder)

*To be written after the freeze and the run.*
- 7.1 Headroom check on calibration material.
- 7.2 REI-A against REI-B: cost to reach the capability level, by generation.
- 7.3 Capability at a fixed lifecycle budget.
- 7.4 Controls: conventional optimisation, matched extra compute, unrelated knowledge.
- 7.5 Ablation of each acquired machinery change (criterion 1).
- 7.6 Transfer to independently authored problems and to other families (criteria 2, 3).
- 7.7 Effect on subsequent acquisition (criterion 5).
- 7.8 Independent rerun (criterion 6).
- 7.9 EXT-1 (scoreboard 1), reported separately.

## 8. Discussion (placeholder)

*To be written after the results.* It will state which publication criteria were met, what the result does not show
for the REI and EX NIHILO questions (section 1.1), and what a null result would imply about the substrate.

---

## 9. Provenance and AI-use note (to be settled with the authors)
REI's runtime contains no language model. The research process does: Claude (Anthropic) took part in writing the
code and the design text of the sources cited here, and drafted this document; Astra (a ChatGPT collaborator) reviewed designs
and proposed several of them (outbox references in IE). Where a design, prediction or correction came from either, the
source section says so. Authorship, contribution statements and the venue's AI-use policy are to be decided by Frank
before any submission.

---

## 10. References and verification

Checked on 2026-12-07 against the arXiv API record (title, authors, date, journal reference and DOI fields), unless
stated. "Venue not checked" means the arXiv record names none and none was looked up.

| work | record | venue | status |
|---|---|---|---|
| K. Ellis, C. Wong, M. Nye et al. *DreamCoder: bootstrapping inductive program synthesis with wake-sleep library learning* (arXiv title: *DreamCoder: Growing generalizable, interpretable knowledge with wake-sleep Bayesian program learning*) | arXiv 2006.08381; doi 10.1145/3453483.3454080 | PLDI 2021, pp. 835–850 | verified; venue checked 2026-12-06 (sibling citation check) |
| M. Bowers, T. X. Olausson, L. Wong et al. *Top-Down Synthesis for Library Learning* | arXiv 2211.16605; doi 10.1145/3571234 | PACMPL 7(POPL), Art. 41, 2023 | verified |
| C. Nandi, M. Willsey, A. Zhu et al. *Rewrite Rule Inference Using Equality Saturation* (Ruler) | arXiv 2108.10436; doi 10.1145/3485496 | PACMPL 5(OOPSLA), 2021 | verified (venue on Crossref) |
| G. D. Plotkin. *A note on inductive generalization.* Machine Intelligence 5, 1970 | – | – | **not verified on a primary page**; cited from general knowledge, to be checked |
| A. Cropper, R. Morel. *Learning programs by learning from failures* (Popper) | arXiv 2005.02259 | Machine Learning (arXiv comment: accepted) | verified; journal issue not checked |
| C. Hocquette, A. Cropper. *Relational decomposition for program synthesis* | arXiv 2408.12212; doi 10.24963/ijcai.2025/504 | IJCAI 2025 | verified (arXiv); IJCAI page read 2026-12-05 (IE §36.3) |
| E. J. Michaud, I. Liao, V. Lad et al. *Opening the AI black box: program synthesis via mechanistic interpretability* (MIPS) | arXiv 2402.05110 | venue not checked | verified |
| J. S. Rule. *The child as hacker: building more human-like models of learning.* PhD thesis, MIT, 2020 | hdl 1721.1/129232 | – | verified 2026-12-06 (sibling citation check) |
| A. Srivastava et al. *Beyond the Imitation Game* (BIG-bench) | arXiv 2206.04615 | TMLR | verified 2026-12-06 (sibling citation check); task pinned at commit ead5298 (IE §36) |
| J. Schmidhuber. *Optimal Ordered Problem Solver* | arXiv cs/0207097 | Machine Learning 54:211–254, 2004 | verified |
| J. Schmidhuber. *Gödel Machines: Self-Referential Universal Problem Solvers Making Provably Optimal Self-Improvements* | arXiv cs/0309048 (v5) | variants in LNCS 3394 and 3697 (2005) and *Artificial General Intelligence* (Springer, 2006), per the arXiv record | verified |
| J. Zhang, S. Hu, C. Lu, R. Lange, J. Clune. *Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents* | arXiv 2505.22954 | venue not checked | verified |
| J. Zhang, B. Zhao, W. Yang, J. Foerster, J. Clune, M. Jiang et al. *Hyperagents* | arXiv 2603.19461 | venue not checked | verified |
| J. Schmidhuber. *POWERPLAY: Training an Increasingly General Problem Solver by Continually Searching for the Simplest Still Unsolvable Problem* | arXiv 1112.5309; doi 10.3389/fpsyg.2013.00313 | Frontiers in Psychology 4:313, 2013 | verified (arXiv); journal record per PRIOR_ART §10.1 |
| R. K. Srivastava, B. R. Steunebrink, J. Schmidhuber. *First Experiments with PowerPlay* | arXiv 1210.8385 | Neural Networks 41:130–136, 2013 (per PRIOR_ART §10.1) | verified (arXiv) |
| R. Wang, J. Lehman, J. Clune, K. O. Stanley. *Paired Open-Ended Trailblazer (POET): Endlessly Generating Increasingly Complex and Diverse Learning Environments and Their Solutions* | arXiv 1901.01753 | venue not checked | verified |
| R. Wang, J. Lehman, A. Rawal et al. *Enhanced POET: Open-Ended Reinforcement Learning through Unbounded Invention of Learning Challenges and their Solutions* | arXiv 2003.08536 | ICML 2020, PMLR 119 | verified (venue on the PMLR page) |
| A. Novikov, N. Vũ, M. Eisenberger et al. *AlphaEvolve: A coding agent for scientific and algorithmic discovery* | arXiv 2506.13131 | white paper; venue not checked | verified |
| G. Wang, Y. Xie, Y. Jiang et al. *Voyager: An Open-Ended Embodied Agent with Large Language Models* | arXiv 2305.16291 | venue not checked | verified |

**Internal sources.** `docs/INVENTION_ENGINE.md` §29–64, `docs/PRIOR_ART.md` §10, `research/prereg_ext1_draft.md`
(branch `explore/invention-engine`, commit 0b1b28d); `docs/RESULTS.md`; `AGENTS.md`; `CLAUDE.md` (lessons).
