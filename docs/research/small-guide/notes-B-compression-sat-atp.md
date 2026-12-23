# SMALL-GUIDE notes B: compression as prediction, SAT/CDCL heuristics, learned guidance in theorem provers (2026-12-22)

Scope: fields outside program synthesis where a SMALL or CHEAP learner sits inside a search loop and is called
millions of times. For each: how it works in code, what the evidence says (with fairness), cost, and what carries over to
REI's bottom-up enumerator. Labels as in CONTEXT.md: [code] read at a pinned commit, [paper] authors' claim, [inference]
mine. All external code was read only (shallow clones in `D:/Repos/arena/small-guide/`); nothing was built or run.

Pinned commits:

| repo | commit |
|---|---|
| hxim/paq8px | `397df34707fc33a6522038c611ed306484616ea4` |
| byronknoll/cmix | `e290217bbf893359f1a779aeca6b5548d109f0ed` |
| niklasso/minisat | `37dc6c67e2af26379d88ce349eb9c4c6160e8543` |
| curtisbright/maplesat (fork of MapleSAT with CHB/LRB switches) | `be7e6e1f1e987461aa9a7c089d3debd802541b70` |
| arminbiere/kissat | `33c079a734580d31b0b11ed1552e7579b00ffe95` |
| eprover/eprover (master; contains no ENIGMA code) | `7cc6c926e0109f39be9b8f889c05ef499a8687fd` |
| ai4reason/eprover, branch `devel` (ENIGMA with LightGBM/XGBoost) | `65490f2699b6aba7f8fbd72e847062d61d8e9ad4` |
| ai4reason/eprover, branch `ENIGMA` (2017, LIBLINEAR) | `d585ccb6b04a36f090e3aacf96062bccda27c93a` |
| vprover/vampire | `45d31d75c12f7054a194b3bfd95bf173a171c824` |
| isabelle-prover/mirror-isabelle, `src/HOL/Tools/Sledgehammer/sledgehammer_mash.ML` (raw file) | `3bdd56a7df7df38d6efea8e84b9269a251381caa` |
| zsoltzombori/plcop | `72b157f574c6025763408d47de45ea82fb8f080a` |

Papers read in full text (PDF text extracted locally): ENIGMA Anonymous (Jakubuv et al., IJCAR 2020,
[arXiv 2002.05406](https://arxiv.org/abs/2002.05406)); NeuroCore (Selsam and Bjorner, SAT 2019,
[arXiv 1903.04671](https://arxiv.org/abs/1903.04671)); LRB (Liang et al., SAT 2016,
[PDF](https://www.ac.tuwien.ac.at/files/pub/Liang2016.pdf)). Abstract or summary level only: rlCoP
([arXiv 1805.07563](https://arxiv.org/abs/1805.07563)), MaSh JAR 2016
([PDF](https://ckaliszyk.github.io/d/16/jbdgckdkju-jar-mash.pdf)), Large Text Compression Benchmark
([LTCB](https://www.mattmahoney.net/dc/text.html)).

---

## 0. Summary (blunt)

1. **The one fair "small beats big inside a search" result with real numbers is ENIGMA Anonymous.** Gradient-boosted
   trees on hashed, symbol-anonymous clause features, evaluated on ONE CPU core at a 10 s real-time limit, beat a graph
   neural network on 57,880 Mizar problems after three learn/prove iterations: 24,347 vs 23,262 solved (baseline 14,966),
   with 40 minutes of CPU training vs 1 day 8 hours on 4 GPUs. The GNN was better at iteration 0 and has higher
   complementarity. [paper, Table 1]
2. **The SAT result that matters most for REI is a negative one for neural guidance.** NeuroCore's gain on SATCOMP-2018
   (+10 % MiniSat, +11 % Glucose) was matched by refocusing the activity scores with uniform RANDOM numbers; the signal
   only mattered on an in-distribution private scheduling set (+20 % vs -2.5 % for random). The GPUs were 20 remote
   cards, queried once per 100 s. [paper, Section 5 ablation]
3. **Within-search online statistics are the cheap winners in SAT.** LRB (an exponential recency-weighted bandit on
   each variable's share of conflicts) solved 1,279 vs VSIDS 1,179 vs CHB 1,235 of 1,975 instances, same base solver,
   same 5,000 s limit. Cost: a few arithmetic operations per assignment. [paper, Table 2; code below]
4. **Context mixing is the cleanest design for combining many weak predictors online**, but the compression setting has
   a label after every bit; REI's search has no label inside a task until it is solved. Mixing is useful to REI only
   across tasks or with proxy labels. On LTCB, the GPU transformer nncp v3.2 compresses enwik9 to 106.6 MB, cmix (CPU,
   hundreds of mixed models plus an LSTM) to 108.0 MB, lpaq9m (a handful of context models and one small mixer) to
   143.9 MB at roughly 280 times less time per byte. [paper/benchmark table]
5. **Premise selection (MaSh) is the closest ATP analogue of NEURO-A** (predict which operators a task needs). Its
   learners are naive Bayes and k-NN over sparse symbol features, updated by appending one row per solved goal, no
   retraining. MaSh beat the hand-written relevance filter MePo (60.3 % vs 48.5 % on one corpus) but lost to MePo for
   E and Vampire on Judgment Day. [paper]

Three candidates for REI (section 5): **B1** an ENIGMA-style value scorer (GBDT on anonymized hashed features, trained on
REI's own solution traces, used in cooperative mode), **B2** a MaSh-style incremental k-NN + naive Bayes operator and
library prior (a retraining-free replacement for NEURO-A's MLP), **B3** an LRB-style per-task operator bandit with a
dense target-relative reward and periodic refocusing (Probe-adjacent; say so).

---

## 1. Compression as prediction: PPM, CTW, context mixing (PAQ8 / lpaq / cmix)

### 1.1 How it works in code

- **The mixer is a gated online logistic regression in the stretch (logit) domain.** paq8px adds each model's
  prediction as a stretched 12-bit value (`Mixer.cpp:238-242` `add`), selects one weight vector per small context
  (`Mixer.cpp:244-247` `set` -> `bitContexts.select`), computes dot products for every selected weight set
  (`Mixer.cpp:100-126` `forward`, two weight sets per pass), feeds the outputs to a middle layer and a single combining
  layer (`Mixer.cpp:212-236` `p`). [code @397df34]
- **Training is one gradient step per bit**, `w += x * err * rate`, skipped when the error is tiny
  (`Mixer.cpp:177-210`; the fixed-point step is `Mixer_Scalar.cpp:38-45` `train`). The rate decays by one unit per bit
  down to a floor (`Mixer.cpp:203-206`). [code]
- **cmix's float mixer is the same thing, plain**: weights chosen by a context hash with a cap of 10,000 weight sets
  (`cmix/src/mixer/mixer.cpp:80-100` `GetContextData`), dot product (`:102-133` `Mix`), update
  `update = decay * lr * (sigmoid(p) - bit)` with a per-context step counter in the decay and a slow weight shrink every
  1,024 steps (`:136-169` `Perceive`). [code @e290217]
- **APM / SSE is a calibration table**: the input probability is stretched, quantized into `steps` buckets per context,
  linearly interpolated between two neighbors, and the nearer bucket is updated toward the bit
  (`paq8px/src/APM.cpp:27-38` `p`, `:15-18` `update`; the count-based adaptive rate is derived in
  `AdaptiveMap.cpp:7-40`). Initialized to the identity (`APM.cpp:7-13`). [code]
- PPM and CTW predict from counts in suffix contexts; CTW averages all context-tree depths with exact Bayesian weights,
  PPM blends by escape. In modern CM they survive as input models to the mixer. [paper, background]

### 1.2 Evidence and fairness

- Large Text Compression Benchmark, enwik9 [benchmark table, read via WebFetch, timings are self-reported on different
  machines, so not CPU-equalized]: nncp v3.2 (transformer, RTX 3090) 106,632,363 bytes at ~242,000 ns/byte, 7.6 GB;
  cmix v21 107,963,380 at ~623,000 ns/byte, 31 GB, CPU; paq8px v206 124,696,410; lpaq9m (drt|lpaq9m) 143,943,759 at
  ~870 ns/byte, 1.5 GB; ppmd J1 183,964,915 at ~880 ns/byte.
- Reading: per unit of CPU, a handful of mixed context models (lpaq) is about 280 times cheaper than cmix and loses
  about 33 % in size; a GPU transformer edges out the largest CPU mixer. Mixing does not beat big models at equal
  quality; it wins on quality per nanosecond. [inference]

### 1.3 Cost

Per prediction: one dot product of N stretched inputs per selected weight set (N = tens to hundreds), one squash, one
table interpolation per APM. lpaq-class: under 1 microsecond per bit including all models. [benchmark table, inference]

### 1.4 Translation to REI, and the catch

- The catch: compression receives the true label after every bit. Inside one REI task the only "true" label (on the
  solution path or not) arrives when the task is solved, which ends the search. Every failed task runs out of budget
  with a median best partial of 0 visible cases. So within-task context mixing needs a proxy label (duplicate or not;
  target-relative property match), and a proxy can mislead. [inference from CONTEXT.md facts]
- What does carry: (a) the mixer as the combiner of REI's existing weak guides (NEURO-A operator prior, NC2 scores,
  BUSTLE bits, LIB-BOUND utility, B2's k-NN prior), learned across tasks with label "operator/value used in the
  solution"; (b) gating the weight set by a tiny context (operator arity and type signature) is what lets one linear
  layer act piecewise; (c) APM to calibrate any score into a cost tier. I fold this into B1 and B2 rather than list it
  as a separate candidate, because across tasks it reduces to online logistic regression, which GUIDE-1 already was.
- I found no prior use of PAQ-style gated mixing for bottom-up program synthesis guidance after searching the
  synthesis papers in `how-others-scale-search.md`, the ENIGMA family and the SAT literature above.

---

## 2. SAT and constraint solving: CDCL heuristics

### 2.1 How it works in code

- **VSIDS (MiniSat)**: every variable met during conflict analysis is bumped (`minisat/core/Solver.cc:317` inside
  `analyze`, `:296-330`); "decay" multiplies the increment instead of all scores (`Solver.h:309` `varDecayActivity`,
  `var_inc *= 1/var_decay`, default decay 0.95 at `Solver.cc:36`), with rescale on overflow (`Solver.h:311-319`).
  Decisions pop the max-activity unassigned variable from a heap, with a small random-decision rate
  (`Solver.cc:249-276` `pickBranchLit`). Phase saving: the last value is stored on backtrack (`Solver.cc:237`) and reused
  (`:275`). Restarts: Luby sequence or geometric, base 100 conflicts (`Solver.cc:822` `luby`, `:865-866`).
  [code @37dc6c6]
- **CHB and LRB (MapleSAT)**: activity is an exponential moving average of a reward, with step size starting at 0.4 and
  decaying by 1e-6 per conflict to 0.06 (`maplesat/core/Solver.cc:35-37`, `:793-794`). LRB's reward is the variable's
  "learning rate": the number of learnt clauses it participated in (conflicted, `:378`; plus "almost conflicted",
  reason-side, `:459`) divided by the number of conflicts while it was assigned, credited on unassignment
  (`:256-266` in `cancelUntil`). Anti-exploration decays the score of a variable that sat unassigned for `age`
  conflicts by 0.95^age before it can be picked (`:312-322`). CHB rewards every newly assigned variable by
  `multiplier / age` since its last conflict (`:774-781`). [code @be7e6e1]
- **Kissat**: two modes alternate on a tick budget (`kissat/src/mode.c:69-212`): "focused" mode decides by a
  move-to-front queue (VMTF: analyzed variables moved to the front, `bump.c:81-91`; `decide.c:9-30`), "stable" mode by
  an EVSIDS score heap (`bump.c:43-50` increment growth by `1/(1-decay)`; `decide.c:32-55`). Phase order: target phase
  (the assignment of the longest conflict-free trail) in stable mode, then saved phase, then initial
  (`decide.c:155-207`). Restarts in focused mode fire when the fast glue (LBD) average exceeds a margin times the slow
  average (`restart.c:14-40`); stable mode uses reluctant doubling (Luby-like). [code @33c079a]

### 2.2 Evidence and fairness

- **LRB vs VSIDS vs CHB**: same MiniSat 2.2 base with Glucose-style LBD deletion, only the heuristic swapped, 1,975
  instances from SAT Competitions 2009-2014, 5,000 s each: LRB 1,279, CHB 1,235, VSIDS 1,179 [paper, Table 2]. Fair
  (equal wall time, same code otherwise). The ERWA ablation: plain ERWA 1,212, + reason-side rate 1,251, + locality
  (anti-exploration) 1,279 [paper, Table 1].
- **NeuroCore**: MiniSat +10 %, Glucose +11 % on SATCOMP-2018 at 5,000 s, Z3 +6 % [paper, abstract]. Fairness: network
  time on 20 remote GPUs was added as wall time; network transfer ignored; queried once per 100 s (later exponential
  backoff), only to reset EVSIDS scores ("periodic refocusing") [paper, Section 4-5]. Decisive ablation: refocusing with
  uniform random logits solved the same number of SATCOMP-2018 problems as the network; only on in-distribution
  scheduling problems did the network matter (+20 % vs -2.5 %) [paper, Section 5 "Ablations"]. Training: 20 GPUs, under
  an hour, on data from Z3 runs [paper].
- NeuroSAT alone (end-to-end assignment prediction) is not a competitive solver; NeuroCore's own Section 1 says a
  per-decision query costs hundreds to thousands of milliseconds even on a local GPU, while CDCL makes thousands of
  decisions per second [paper].

### 2.3 Cost

VSIDS bump: one add plus a heap fix per analyzed variable. LRB: a subtraction, a division and an EMA per unassigned
variable, plus a heap fix. Restarts: two running averages. All are nanoseconds per event. [code]

### 2.4 Translation to REI

- There are no conflicts in bottom-up enumeration. The nearest equivalents are (a) a candidate whose behaviour repeats
  a known one (74.9 % of all candidates) and (b) a candidate that matches the target on some per-element or per-property
  measure. LRB's key idea transfers: score each choice by the RATE at which it produces useful events while it is
  active, smoothed by an EMA with a decaying step, and decay choices that were left unexplored (anti-exploration). This
  is B3.
- NeuroCore's ablation says diversification of the order (any refocus) carried most of the gain out of distribution.
  REI enumerates exhaustively in one fixed generation order within a level, and every failure ends mid-level. So the
  order inside the last partial level decides what is seen, and a cheap reordering, even a randomized one, is a
  baseline any learned guide must beat. [inference]
- Kissat's two modes are a portfolio switched on a work budget. REI already has portfolios; nothing new.
- Phase saving, target phases, LBD restarts: no REI analogue worth building; REI's search has no assignment to save and
  no restart that keeps learned state except Probe's restart with updated costs (already listed as untested in the
  background review).

---

## 3. Automated theorem proving: ENIGMA, MaSh/MePo, Vampire, rlCoP/plCoP

### 3.1 ENIGMA (E prover clause selection)

**How it works in code** (ai4reason/eprover `devel` @65490f2):
- Features are vertical paths (three-symbol chains, `che_enigma.c:205-241` `features_term_collect`, "verticals") and
  horizontal cuts (a symbol with its argument top symbols, same function, "horizontals"; literal level
  `:525-560` `FeaturesClauseExtend`), plus variable and symbol statistics [code; paper Section 3].
- **Anonymization**: with the arity flag every symbol becomes `f<arity>` or `p<arity>`, optionally suffixed with its
  SInE rank `^k`; Skolem symbols are always anonymized (`che_enigma.c:52-97` `fcode_string`). This is how the same
  model applies to a new problem with new symbol names. [code]
- **Hashing**: `sdbm(str) mod base` (`che_enigma.c:109-125`), counts summed on collision (`:127-170`
  `feature_increase`). Paper: base 2^15; about 1 % of feature vectors collide in the anonymous version. [code; paper]
- The conjecture's features are appended once per problem (`che_enigmaweightlgb.c:70-109`), so each prediction is
  goal-conditioned, the analogue of conditioning on the task's examples. [code]
- Prediction: one LightGBM call per generated clause (`che_enigmaweightlgb.c:323`
  `LGBM_BoosterPredictForCSRSingleRow`), turned into a two-level weight: `pred <= 0.5 -> 10, else 1`, plus
  `clause_length * len_mult` (`:333-336`). The learner only splits clauses into "likely useful" and "not"; ties are
  broken by the old symbolic weight. [code]
- Used in cooperative mode: about half of the given clauses chosen by the model, half by the original strategy
  [paper, Section 2]. The 2017 branch did the same with a LIBLINEAR linear model
  (`eprover-enigma/HEURISTICS/che_enigmaweight.c:232` `predict`). [code @d585ccb]

**Evidence** (ENIGMA Anonymous, Table 1; 57,880 Mizar40 problems; evaluated on ONE CPU core; 10 s real time):

| model | train data | train time | solved (S plus M, 10 s) | gain | solved at 5,000 generated clauses | gain |
|---|---|---|---|---|---|---|
| S (no learning) | | | 14,966 | 0 | 10,679 | 0 |
| GBDT D0 (XGBoost d12) | 14M clauses | 2h29m | 20,679 | +38.1 % | 17,917 | +67.8 % |
| GBDT D1 | 29M | 4h33m | 23,280 | +58.2 % | 20,760 | +94.4 % |
| GBDT D2 (LightGBM d30, 1,800 leaves) | 47M | 40 min | 24,347 | +62.7 % | 22,661 | +112.2 % |
| GNN N0 | 14M | 17 h | 20,912 | +39.7 % | 19,755 | +84.9 % |
| GNN N1 | 31M | 1d19h | 23,156 | +54.7 % | 21,737 | +103.5 % |
| GNN N2 | 50M | 1d8h (4 GPUs) | 23,262 | +55.4 % | 22,169 | +107.6 % |

- Fairness: equal real time on equal hardware for evaluation; training hardware differs (LightGBM on 60 CPUs, GNN on
  GPUs). The GNN needed batched, context-based evaluation to be usable at all. The GNN's test accuracy was HIGHER
  (TPR 91 vs 80 %) but it proved less: accuracy is not the target. GBDT and GNN are complementary (the best GNN adds
  2,045 problems to the best GBDT in a greedy cover). The anonymous GBDTs also beat the authors' earlier
  symbol-dependent GBDTs, confounded by a new grid search and new features. [paper]
- The learn/prove loop matters: the gain grew over three iterations for GBDT (38 -> 58 -> 63 %) while the GNN
  stagnated. [paper]

**Cost**: one sparse GBDT prediction per generated clause; the paper says XGBoost speed is comparable to the earlier
linear classifier [paper, Section 3]. No per-call number is printed in the paper; the code logs it in ms when tracing
(`che_enigmaweightlgb.c:339`). Model size: hundreds of trees of depth 12-30. [inference: microseconds per call, far too
slow to call per REI candidate tuple; fine per value]

### 3.2 Premise selection: MaSh and MePo (Isabelle Sledgehammer)

**How it works in code** (`sledgehammer_mash.ML` @3bdd56a):
- **Naive Bayes** (`:354-396`): per fact, `init_val * ln(tfreq)` plus, for each goal feature, `tfidf(f) *
  ln(pos_weight * sf / tfreq)` if the feature co-occurred with the fact's uses, else `tfidf(f) * def_val` (-18); a
  penalty term for the fact's usual features missing from the goal (`tau = 0.2`). The constants are labeled FUDGE.
- **k-NN** (`:399-470`): overlap of goal and each previous goal summed as `(tfidf weight)^6` (`:412-419`); walk
  neighbors in order, recommend the neighbor itself and spread `2.7 * overlap / |deps|` to each fact its proof used
  (`:440-452`), growing k until enough facts are recommended.
- Learning (`:322-352` `learn_facts`) appends counts for a new fact and its dependencies: no retraining, a new fact is
  usable as soon as one proof uses it. Combination "MeSh-style": NB and k-NN merged with 0.5/0.5 weights
  (`:533-536`).
- MePo is the hand-written iterative symbol-overlap relevance filter (not read in code here). [paper]

**Evidence** [paper, JAR 2016, via summary]: MePo alone 48.5 %, with MaSh/MeSh 66.1 % of goals (portfolio); per
corpus MaSh-NB 60.3 % vs MePo 48.5 %; on Judgment Day MaSh lost to MePo for E and Vampire. Fairness: equal prover time
per goal; the learners are trained on the library's earlier proofs (chronological), which is a fair incremental
protocol.

**Cost**: NB is linear in (facts x goal features); k-NN is linear in (previous goals sharing a feature). Both are
milliseconds once per goal, not per inference step. [code, inference]

### 3.3 Vampire clause selection

- Age-weight ratio by a deterministic balance counter (`Saturation/AWPassiveClauseContainers.cpp:153-196`
  `byWeight`, `popSelected`): pick from the weight queue while the balance is positive, otherwise from the age queue.
  The limited-resource strategy simulates future selections to estimate which clauses can never be selected before the
  time limit and discards them (`:236-307` simulation balance). [code @45d31d7]
- Translation: REI enumerates purely by cost (all weight, no age). The interesting part is LRS: estimate which levels
  or operator families cannot be finished in the remaining budget and spend the budget elsewhere. It is a budget
  policy, not a guide. [inference]

### 3.4 rlCoP / plCoP

- MCTS over connection-tableau steps with XGBoost policy and value models trained on sparse feature files
  (`plcop/train_xgboost.py:12-60`), loaded through a C foreign interface (`montecarlo.pl:68-76`), PUCT-style child
  selection (`montecarlo.pl:349-361`, `:407-411`). [code @72b157f]
- Evidence: "over 40 % more problems than a baseline prover within the same number of inferences" [paper, abstract].
  Not fair in CPU time: the comparison counts inferences, and each guided inference pays an XGBoost call. Top-down MCTS
  over a tableau does not map onto REI's bottom-up levels. [inference]

---

## 4. Dead ends for REI, and why

| mechanism | why not |
|---|---|
| Neural branching (NeuroSAT, NeuroCore) | Random refocus matched the network out of distribution; GPU and 100 s query interval; REI's choices are a million times more frequent. |
| Per-candidate GBDT or neural scoring of (operator, argument tuple) | Microseconds per call times millions of tuples per task: kills throughput. Score values (once each) and operators, not tuples. |
| CDCL clause learning as such | REI has no clauses; observational equivalence already plays the nogood role. A per-task "nogood" cache of (operator, argument behaviour class) that never yields new behaviour is conceivable, but REI's dedup already pays the execute to learn it. |
| PPM/CTW priors over program text | This is a bigram or n-gram PCFG (DeepSynth / Eco Search), already covered; their learned priors came out near uniform. |
| Within-task context mixing with a true label | No label exists until the task ends; with proxy labels it becomes B3. |
| rlCoP/plCoP MCTS | Inference-limited comparisons; top-down tableau MCTS does not fit bottom-up enumeration. |
| Restarts, phase saving, LBD, target phases | Nothing to restart or save in exhaustive levels; Probe's restart is the only analogue and is already listed. |
| GNN clause scoring as in ENIGMA-GNN | Lost to GBDT at equal CPU; needed batching and GPUs for training; complementary but not cheaper. |

---

## 5. Candidates for REI (at most three)

REI hooks referenced below: native enumerator `native/rei_native/src/enumerator.rs` (candidate order per level, from
`:243`; behaviour keys and levels `:147-149`, `:507-520`), its Python wrapper `rei/native_enum.py:28`
`NativeEnumerator` (per-operator costs `OP_COST`, per the background review), the Python enumerator
`engine/exnihilo/search.py:59` `_gen`, NC2 in `rei/neuro_c2.py`, LIB-BOUND in `rei/libbound.py`.

### B1. ENIGMA-style value and operator scorer: GBDT on anonymized hashed features from REI's own traces

- **Replaces**: functions 1, 2 and 3 (task-conditioned ranking, cheap, works for a growing vocabulary); trained per 5
  (own searches). Generalization (4) through anonymized features.
- **Mechanism**:
  1. When a value enters the pool, compute a sparse hashed feature vector: operator anonymized as
     `<kind signature><arity><is_library><utility-rank bucket>` (ENIGMA's `f<arity>^<rank>`), vertical paths of
     anonymized operators in its program (depth 3), output kind and length statistics, and target-relative bits
     (BUSTLE-like: equal length, subset of target elements, same sortedness, per-example element matches count).
  2. Append the task's features once (example kinds, lengths, input/output relations): ENIGMA's conjecture block.
  3. One GBDT call per new VALUE (not per tuple) gives p(value is on a solution path).
  4. Use it like ENIGMA: two buckets (useful / not) that add a cost surcharge or reorder argument choices within a
     level, in cooperative mode (half of each level's budget in the normal order, half in the model's order).
  5. Iterate: solve with the guide, harvest new traces, retrain (3 iterations; ENIGMA's gain kept growing).
- **Best evidence**: ENIGMA Anonymous, 10 s real time on one CPU core, 57,880 problems: +62.7 % over the strategy,
  beating a GNN (24,347 vs 23,262) with 40 min CPU training vs about a day on 4 GPUs [paper, Table 1]. Fair in
  evaluation CPU time; unequal in training hardware (in GBDT's disfavor for cost).
- **Cost per decision** [inference]: hashing a value's features: tens of ns per feature, about 50 features; a GBDT of
  ~200 trees of depth ~10 on a sparse row: low microseconds. Paid once per pool value (thousands to tens of thousands
  per task), not per candidate tuple. Must be measured against REI's native candidate rate before any arm.
- **Memory**: model a few MB; per-value score one float.
- **Training data and cost**: positives = values on the final program of each solved task in REI's own runs; negatives
  = values generated in the same search but not on the path (ENIGMA's protocol exactly). With ~4 nodes per solution and
  hundreds to a few thousand solved tasks, positives are 10^3 to 10^4; negatives are plentiful (subsample). LightGBM on
  a laptop: minutes. Dollars: near zero. Note it must be trained with an external library offline (allowed as an
  offline tool), then the trees exported to a small deterministic evaluator in Rust or Python (no runtime dependency).
- **New operator or library entry**: handled by anonymization: a new library entry maps to its signature, arity and
  utility bucket, which the model has seen; the exact identity is invisible, as in ENIGMA. This trades away specific
  knowledge ("this entry is great for sorting tasks") for transfer; B2 supplies the identity-specific part.
- **Plug-in**: value scoring at pool insertion in `enumerator.rs` (where a new behaviour key is accepted, `:507-520`)
  and a per-level secondary order in candidate generation (`:243` onward); cooperative split controlled from
  `rei/native_enum.py`. Training harness: a trace dump of (value features, on-path label) from solved runs.
- **Likeliest reason it fails here**: (1) too few positives, and the solved tasks are the easy ones, so the model
  learns "short, common shapes" (ENIGMA started with 15k proofs and 14M labeled clauses); (2) reordering within a level
  only matters on the last, partial level, while REI's failures may need a level it never reaches, in which case
  ordering cannot help and only pruning (dropping "not useful" values from argument positions) would; pruning breaks
  completeness and needs the cooperative reserve; (3) wall-clock: the NEURO-A precedent was parked partly on wall time.
- **Already tried?** Partly. GUIDE-1 (BUSTLE logistic on property bits) is the same signal with a linear learner and
  without own-trace iteration; NC2 scores argument pointers linearly. B1 differs in learner (trees with feature
  interactions), labels (own solution paths vs generated non-path values in the same search), symbol anonymization for
  the growing vocabulary, the cooperative split, and iteration. If GUIDE-1's features had no signal, B1 inherits that;
  first test the offline AUC of a GBDT vs GUIDE-1's logistic on the same traces before any search arm.

### B2. MaSh-style incremental operator and library prior (k-NN + naive Bayes), a retraining-free NEURO-A

- **Replaces**: functions 1, 3, 4, 5 at the task level (which operators and library entries to make cheap), not per
  candidate.
- **Mechanism**:
  1. Each solved task stores (sparse task features, set of operators and library entries in its solution).
  2. For a new task: tf-idf weighted overlap with every stored task raised to the 6th power, walk neighbors, credit
     their operators with `2.7 * overlap / |ops|` (`sledgehammer_mash.ML:412-452`).
  3. In parallel, sparse naive Bayes per operator over task features (`:354-396`).
  4. Merge both 0.5/0.5 (`:533-536`), calibrate through an APM-style table into OP_COST tiers.
  5. After each solve, append one row. No retraining, no model file.
- **Best evidence**: MaSh-NB 60.3 % vs MePo 48.5 % on one Isabelle corpus; MePo + MaSh/MeSh portfolio 66.1 % vs MePo
  48.5 % [paper, JAR 2016]; but MePo beat MaSh for E and Vampire on Judgment Day. Fair: equal prover time; chronological
  training. Inside REI, NEURO-A (an MLP doing the same prediction) gave +5 at the work budget and was parked on wrong
  fits and wall time (background review).
- **Cost per decision**: once per task: linear in stored tasks sharing a feature (milliseconds for 10^4 tasks).
  Zero per candidate (it only sets OP_COST).
- **Memory**: one sparse row per solved task (hundreds of bytes); inverted index from feature to tasks.
- **Training data and cost**: REI's own solved tasks; zero training cost; new data is used on the next task.
- **New operator or library entry**: usable as soon as one solved task's solution contains it (k-NN spreads credit to
  it through the dependency step). Before that it gets a default prior (MaSh's `def_val` / prior weight analogue,
  `:320`), so new entries are neither starved nor favored. This is function 3 done natively, which an MLP output layer
  cannot do without retraining.
- **Plug-in**: a new module alongside `rei/libbound.py` that produces OP_COST overrides for `NativeEnumerator` and a
  relevance input for LIB-BOUND's gating; the same place NEURO-A's tiers were merged.
- **Likeliest reason it fails**: k-NN on hand-chosen task features fails to generalize to unseen families (function 4),
  which is where REI's failures are; macfac (structure-mapping retrieval) and LIB-BOUND's relevance already exploit
  similarity to solved tasks. Expect at most NEURO-A's +5, cheaper and without retraining.
- **Already tried?** The FUNCTION is NEURO-A's (operator presence from the task) and partly LIB-BOUND's (relevance of
  library entries). The learner and the incremental, vocabulary-growing protocol are new to REI. Honest framing: a
  cheaper, retraining-free replacement for NEURO-A, not a new paradigm.

### B3. LRB-style per-task operator bandit with a dense target-relative reward and periodic refocusing

- **Replaces**: function 1 and 2 within one task (adapts to the task's own search, no training), with function 3 for
  free (any new operator is just another arm).
- **Mechanism**:
  1. Each operator (and each library entry, and optionally each argument-value cluster) keeps an EMA score Q, step size
     0.4 decaying to 0.06 (`maplesat/core/Solver.cc:35-37`, `:793-794`).
  2. After a batch of 64 candidates of operator o (REI's batch unit), reward r = (new behaviours that improve some
     target-relative measure: per-example element matches, length match, prefix match) / (candidates of o tried).
     That is LRB's participation rate with "improves a measure" standing in for "participated in a conflict".
  3. Update `Q = (1 - a) Q + a r`; operators not tried for a while decay by 0.95^age (anti-exploration, `:312-322`).
  4. Within the current partial level, generate candidates in descending Q (the level remains exhaustive if reached).
  5. Every N batches, refocus: re-seed Q from the prior (B2 or NEURO-A) plus a small random term; NeuroCore says the
     refocus itself is a large part of the effect.
- **Best evidence**: LRB vs VSIDS 1,279 vs 1,179 of 1,975 SAT instances at equal 5,000 s, only the heuristic changed
  [paper, Table 2]; NeuroCore's random-refocus ablation [paper]. In synthesis, Probe's per-task update from partial
  solutions: 116 vs 93 of 210 at 10 min (background review, section 2.5). Neither is evidence for REI's domain.
- **Cost per decision**: a few floating-point operations per batch of 64 candidates, plus computing the target-relative
  measure for each new behaviour (a pass over the output vector, already near the cost of the execute). Sorting
  operators per batch: ~60 to a few hundred arms, negligible.
- **Memory**: a few floats per operator.
- **Training data and cost**: none.
- **New operator or library entry**: a new arm with the prior's initial Q.
- **Plug-in**: candidate order in `native/rei_native/src/enumerator.rs` (`:243` "next candidate in Python's generation
  order") with an operator-order hook, mirrored in `engine/exnihilo/search.py:59` `_gen` for the Python path; reward
  computation where behaviours are accepted (`enumerator.rs:507-520`).
- **Likeliest reason it fails**: the reward is the problem. CONTEXT.md: the best partial match on a failed task is 0
  visible cases at the median. A finer measure (per element) may still be flat or may reward operators that copy
  input elements (identity-like) rather than those on the solution path; LRB works in SAT because a conflict is a real,
  frequent, causally meaningful event. Second risk: it changes the generation order, which the native enumerator's
  differential tests pin to Python's; a new order needs its own tests.
- **Already tried?** Probe's per-task update was never tried in REI; B3 is Probe-adjacent (same "learn within the
  task" idea) with three differences: a dense per-element reward instead of whole-example fits, EMA with
  anti-exploration instead of `p := p^(1 - fit)`, and reordering within a level instead of restarting with new costs.
  MBX (mushroom-body sparse bandit) was a bandit too; check its reward and level before running B3, and do not run
  both as if independent.

### First tests, cheapest first [inference]

1. B3 offline: on existing enumeration traces of failed tasks, compute the per-element target-relative measure for
   every accepted behaviour and check whether solution-path operators (on solved tasks) rank above others by that
   measure early in the search. If the AUC is near 0.5, drop B3 before touching the enumerator.
2. B1 offline: dump (value features, on-path) from solved runs; train LightGBM and a logistic baseline on the same
   features (GUIDE-1-equivalent); compare AUC and, more importantly, the rank of on-path values within their level.
   Go to a search arm only if the GBDT is clearly better than the logistic baseline.
3. B2: replay NEURO-A's evaluation protocol with k-NN + NB in place of the MLP; same budget, same tasks; measure
   wall time separately (NEURO-A was parked on wall).
