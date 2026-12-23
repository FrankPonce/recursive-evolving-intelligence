# L3: asking for help, predicting hardness, metacognition, partial progress

Research notes for WHEN-TO-ASK (REI, 2026-12-22). Reading only: no external code was run or cloned, and nothing was
downloaded except PDFs the fetch tool cached for text reading. Code was read through GitHub raw views at the commits
named below. "[claim]" marks an author's statement, "[code]" something read in the code, and "[inference]" my own
reading for REI. Line numbers marked "~" are approximate: the fetch tool reports them from its own count and I did not
verify them character by character.

**REI's starting point** (from `docs/research/when-to-ask/PLAN-offline-check.md` and `offline_check.json`, this
branch): 409 failures, 300 opened by the task's own concepts (base rate 0.733). Out-of-family pooled AUROC for the eight
visible signals: near miss 0.41, unusual repetition 0.47, compose1 ended early 0.48, depth reached 0.50, structure 0.42,
own record on signature 0.55, kind change 0.50, logistic combination 0.53. None meets the 0.65 bar. Earlier signals
that failed: the stop reason (always budget) and failure clusters (73.3 % vs 74.1 %).

---

## 1. Asking for help in robotics and RL

### 1.1 KnowNo (Ren et al., CoRL 2023, "Robots That Ask For Help")

- Paper: https://arxiv.org/abs/2307.01928. Code: google-research monorepo, folder `language_model_uncertainty/`
  (https://github.com/google-research/google-research/tree/master/language_model_uncertainty), three notebooks. I read
  `KnowNo_MobileManipulation.ipynb` on `master` (raw view, 2026-12-22; the monorepo moves fast, so pin a commit before
  citing it in a record).
- **Signal and calibration [code]** (cells in order, the notebook has no line numbers):
  - The LLM is shown a scenario plus up to five generated options A to E, one of which is "an option not listed here"
    (E). Softmax over the five option-token log-probs with temperature 5 (`temperature_scaling(top_logprobs,
    temperature=5)`).
  - Nonconformity score on each calibration scenario: `1 - max softmax over the acceptable options`.
  - `q_level = np.ceil((num_calibration_data + 1) * (1 - epsilon)) / num_calibration_data`;
    `qhat = np.quantile(non_conformity_score, q_level, method='higher')`. With `target_success = 0.8`, N = 200
    calibration scenarios, 100 test scenarios.
  - Prediction set: every option whose softmax is `>= 1 - qhat`.
  - **Ask decision**: `flag_help = len(prediction_set) != 1 or data['add_mc_prefix'] in prediction_set`, that is, ask if
    the set is not a single option **or** if it contains the "none of these" option.
  - Printed test results in the notebook: coverage target 0.8, empirical coverage 0.77, help rate 0.83, success 0.77.
    (These are the notebook's run, not the paper's headline table.)
- **Fairness**: calibration and test scenarios come from one generated pool of 300 (indices 0-199 vs 200-299), so the
  exchangeability that the guarantee needs holds by construction. Nothing is tested across scenario families.
- **For REI [inference]**: the useful part is the *form* of the decision, not the LLM. REI could score her candidate
  explanations for a failure: each owned concept (or owned composition) that might apply, plus an explicit "something I
  do not own" option. The ask rule is KnowNo's: ask when "not owned" is in the conformal set, or when the set is empty
  or too large; do not ask when the set is a single owned concept (try it, or search more around it). The set also
  answers "which lesson": the lesson request names what the set could not settle. Calibration needs labeled failures
  that are exchangeable with the test ones. Section 5 proposes how REI makes them herself. The coverage guarantee will
  not survive a shift between task families, which is exactly REI's evaluation (leave one family out).

### 1.2 YRC-Bench (Danesh, Nguyen, Trinh, Plaut 2025): when to yield control to an expert

- Paper: https://arxiv.org/abs/2502.09583 (HTML v3). Code: https://github.com/modanesh/YRC-Bench, commit
  `9fc3a15f842148e7736b1d3a9f78844853736aa9` (2025-12-25).
- **Signals [code]**: `YRC/policies/threshold.py`, class `ThresholdPolicy`. `_compute_score` supports `max_logit`,
  `max_prob`, `margin`, `neg_entropy`, `neg_energy` on the novice's action logits; `act` asks when
  `score < threshold`. OOD alternative: Deep SVDD (`YRC/policies/ood.py`). Threshold choice:
  `YRC/algorithms/threshold.py`, `ThresholdAlgorithm.train` (~l.12-65): candidate thresholds are percentiles of the
  scores collected in training rollouts, each is evaluated, and the best mean reward is kept.
- **Validation without the expert [claim]**: a *simulated validator*. A weakened novice (fewer training epochs or
  demonstrations) plays the novice, the full novice plays the expert, and the training distribution plays the test
  distribution. Thresholds are chosen on that simulation.
- **Findings [claim]**, 19 environments (Procgen, MiniGrid, CLIPort): no method is consistently best; uncertainty and
  OOD methods are brittle under distribution shift and in several environments a Random baseline (ask with a fixed
  tuned probability) beats them; the simulated validator helps in 14 of 19 environments; swapping the *proposer* for an
  RL oracle helps in 10 of 19, swapping the *validator* for an oracle helps little. Gaps to the oracle are shown only in
  figures.
- **Fairness**: evaluated on test environments that differ from training, the honest setting. That is why the numbers
  are sobering.
- **For REI [inference]**: two lessons. (a) Confidence scores computed from the solver's own state did not transfer to
  shifted tasks even with a trained neural novice; REI's flat AUROCs are the expected result, not a bug. (b) The
  simulated validator is the transferable idea: *make a weaker copy of yourself and watch how it fails*. For REI the
  weaker copy is REI with one owned concept removed (section 5).

### 1.3 Ask4Help (Singh et al., NeurIPS 2022) and learned ask policies

- Paper: https://arxiv.org/abs/2211.09960. Code: https://github.com/allenai/ask4help (not read).
- [claim, abstract]: object navigation success 52 % to 86 % with 13 % expert help; rearrangement 7 % to 90.4 % with
  39 % help; the ask policy is trained without changing the agent. What the policy observes and its reward are not
  stated in the abstract and I did not verify them.
- Nguyen, Bisk, Daumé (ICML 2022, arXiv 2110.08258) learn *when and what* to ask (state, goal or subgoal) with
  hierarchical RL. Code location not verified.
- **For REI [inference]**: an RL-trained ask policy needs many episodes with the teacher in the loop. REI has hundreds
  of failures per run, and the lesson oracle is offline-only. Useful only as a framing: the decision is cost-sensitive
  (cost of a lesson vs cost of more search vs cost of failing), and "what to ask" can be a type (a concept, a subgoal,
  an example) rather than one fixed query.

---

## 2. Predicting solver running time or success

### 2.1 Empirical hardness models (Hutter, Xu, Hoos, Leyton-Brown, "Algorithm Runtime Prediction: Methods & Evaluation", AIJ 2014)

- Paper: https://arxiv.org/abs/1211.0906 (read through ar5iv and the PDF text).
- **Model [claim]**: random forests are the best family overall; in Table 2 RF is best in every SAT row.
- **Features [claim]**: SAT, MIP and TSP feature sets grouped by cost (trivial, cheap, moderate, expensive). *Probing
  features* "are computed by briefly running an existing algorithm for the given problem on the given instance and
  extracting characteristics from that algorithm's trajectory" (SAT local-search probing: 2 s each of SAPS and GSAT;
  MIP: 5-s CPLEX runs; TSP: 2-s Concorde runs). Earlier work found probing with one solver type predicts another.
  For all SAT benchmarks, "at most moderately expensive" features were statistically indistinguishable from the full
  set. Earlier work and this paper report that often fewer than five to ten features suffice.
- **Accuracy [claim, Table 2, RMSE of log10 runtime, RF]**: Minisat 2.0 on COMPETITION 0.47 (a factor under 3 on
  average), HAND 0.51, RAND 0.37, INDU 0.52, IBM 0.19, SWV 0.08.
- **Fairness**: 10-fold cross-validation *within each instance distribution*. Generalization to new instances of the
  same distribution and to new solver configurations is tested; generalization to a new distribution is not. Tree
  methods did best on the most heterogeneous sets (BIGMIX).
- **For REI [inference]**: the features that carried the most beyond static instance descriptors were probing
  features, statistics from a short run of a real solver. REI's eight signals are mostly *end-of-run* summaries of one
  run. The analog to try is trajectory statistics (2.2). The within-distribution evaluation means these accuracies say
  nothing about REI's leave-one-family-out setting.

### 2.2 Predicting run length from the start of a run (Horvitz, Ruan, Gomes, Kautz, Selman, Chickering, UAI 2001)

- Paper: https://arxiv.org/abs/1301.2279 (PDF text read).
- **Signal [claim]**: features of the solver's state recorded over an *observation horizon* of the first 1000 choice
  points, summarized as initial, final, average, minimum and maximum values, first and second derivatives, and the
  number of sign changes. Target: run shorter than the median run of the data set. Model: Bayesian network / decision
  tree with a structure prior tuned on a 70/30 holdout.
- **Accuracy [claim]**:
  - one instance, 4000 randomized training runs and 1000 test runs (CSP-QWH-Single): 0.963 vs 0.489 marginal;
  - ten further single instances: mean 0.812 (sd 0.101) vs 0.497 (sd 0.025);
  - *different instances* from one generator (CSP-QWH-Multi): 0.715 vs 0.539; Satz-QWH-Multi 0.715 vs 0.526;
  - conditioning on time already spent (runs past 5,000 / 8,000 / 11,000 choice points): 0.779 / 0.799 / 0.850, against
    0.793 for the unconditioned model on that set.
- **Fairness**: held-out test runs, but always from the same instance or the same generator. Accuracy falls from about
  0.96 to about 0.72 when moving from runs of one instance to different instances of one generator.
- **For REI [inference]**: two usable ideas. (a) Dynamic features: derivatives and sign changes of REI's per-level
  counts (new behaviours per level, observational-equivalence rejection share, best per-element match per level,
  candidates per level), not just the end value. (b) A *cascade conditioned on work spent*: the question "will more
  search finish this?" is better answered for runs that have already gone long. Expect the cross-family drop seen
  here (0.96 to 0.72) to be larger for REI, whose families differ by construction.

### 2.3 Algorithm selection (AutoFolio; ASlib)

- Code: https://github.com/automl/AutoFolio, commit `92146adc271344688bf433aa313316cf66eabb10` (2023-10-04).
- **[code]** `autofolio/autofolio.py`: folds come from the ASlib scenario's `cv.arff` (`run_cv` ~l.500,
  `run_fold` ~l.560 calls `scenario.get_split(indx=fold)`); `_outer_cv` (~l.162-265) hard-codes 10 outer and 10 inner
  folds. Feature groups are tuned as hyperparameters (`get_cs`, ~l.340). Presolving schedules (aspeed) only for runtime
  scenarios.
- **[code]** `autofolio/selector/pairwise_classification.py`: one classifier per algorithm pair, label
  `y = y_i < y_j`, sample weight `np.abs(y_i - y_j)` (~l.75-76), so instances where the choice matters most weigh most;
  prediction is a vote count with `argmax` (~l.104-117).
- **Fairness**: ASlib CV folds are per scenario. I did not verify whether `cv.arff` folds are random or grouped by
  instance family (the split code lives in the ASlib package).
- **For REI [inference]**: the decision after a failure is a selection among actions: *search more*, *recompose owned
  concepts*, *ask for a lesson*. The cost-weighted pairwise form fits that: train "ask vs search more" with weight equal
  to the cost difference between them on that task, so tasks where either choice works barely count. It needs per-task
  outcomes for each action, which is the missing data (2.4).

### 2.4 Survival analysis and "would more search do it?"

- Hutter et al. 2014 (Section 9, [claim]) model censored runs (timeouts) with survival-analysis techniques in random
  forests. Horvitz et al. 2001 (Section 6) and Kautz et al. (AAAI 2002, "Dynamic restart policies", not read) use
  run-length predictions to set restart cutoffs.
- **For REI [inference]**: "when not to ask because more search would do it" is a hazard question. From REI's own
  solved tasks, the distribution of work at solution gives, for a failure at budget B, the conditional probability of a
  solve in (B, kB] given none by B. Conditioning on the trajectory features of 2.2 turns this into a per-task
  estimate. This needs runs at a larger budget (the offline plan already notes no such run exists). It is the one
  "when not to ask" signal with a direct operational meaning.

### 2.5 Program synthesis specifically

- I found no paper that trains a model to predict whether an enumerative or SyGuS synthesizer will succeed on a task.
  Parsert et al. (AAAI 2024) list runtime prediction as future work.
- **Grammar filtering, GRT (Morton, Hallahan, Shum, Piskac, Santolucito, AAAI 2020; arXiv 2002.02884)** [claim]:
  predicts which grammar terminals are critical from the PBE examples (characters as integers, padded to 20, MLP), and
  estimates time saved by removing a terminal as the *average over the training set* (not learned per problem). It
  removes two terminals and falls back to the full grammar. CVC4 total time on 64 SyGuS 2019 PBE-Strings benchmarks fell
  from 1304.87 s to 683.09 s (47.65 %); faster on 32, equal on 31. No held-out split or classifier accuracy is
  reported, and the criticality-only variant was slower than CVC4 on 53 of 62. Code URL not given.
  **For REI**: the inverse of the question (which owned pieces are irrelevant, not which are missing). Weak evidence.
- **Unrealizability (Hu, Breck, Cyphert, D'Antoni, Reps: Nope, CAV 2019, arXiv 1905.05800; Nay, PLDI 2020, arXiv
  2004.00878)** [claim]: proving that *no* program in the grammar fits a finite example set. Nay solves equations whose
  solution over-approximates the outputs any term can produce on the examples; if none matches the target, the
  problem is unrealizable. The over-approximation makes the proof sound: it never wrongly says "unrealizable". Nay
  proves 70 of 132 benchmarks, Nope 59 of 132. Code not located.
  **For REI [inference]**: this is the only line that gives a *certificate* that a concept is missing, not a
  statistic. A cheap version over REI's visible cases: an abstract interpretation of the owned library over simple
  properties of values (kind, length relation to inputs, elements drawn from input or not, sortedness, sign,
  min/max preserved, character classes for text) computed as a fixpoint over compositions. If the target's property
  vector is unreachable, REI *knows* she needs a lesson, and the unreachable property says *which kind* of lesson
  (for example "the output contains values not in any input, and no owned operator creates values"). If it is
  reachable, the failure is at least possibly a search failure. Precision depends on the abstraction; it may rarely fire.
  That is measurable offline against the oracle labels.

---

## 3. Metacognition and selective prediction

### 3.1 Selective classification with a risk guarantee (Geifman and El-Yaniv, NeurIPS 2017)

- Code: https://github.com/geifmany/selective_deep_learning, `risk_control.py` (commit not pinned; 14 commits).
  [code] class `risk_control`: `calculate_bound(delta, m, erm)` (~l.11-30) inverts the binomial CDF by bisection;
  `bound(rstar, delta, kappa, residuals)` (~l.32-86) sorts by confidence, bisects over the acceptance index with
  `deltahat = delta / ceil(log2(m))`, and keeps the largest accepted set whose risk bound is `<= rstar`.
- **For REI [inference]**: the tool to set an ask threshold with a stated bound, for example "at most 15 % of
  lessons asked for are wasted, with 95 % confidence", once a score exists. It does not create a signal. The same
  exchangeability caveat applies.

### 3.2 Calibration of code models (Spiess et al., ICSE 2025, arXiv 2402.02047)

- [claim] Function synthesis, HumanEval, GPT-3.5: raw total-probability confidence has Brier 0.62 and skill score
  -1.70; after Platt scaling Brier 0.20, skill +0.15, ECE 0.09. Reflective and verbalized confidence "do not improve
  significantly over intrinsic measures". Platt scaling needs about 64+ labeled points for positive skill. Fitted by
  5-fold CV within a data set.
- **Transfer [claim]**: within a domain with similar base rates it held (skill 0.14 to 0.12); across domains it failed
  (skill 0.12 to -1.28, ECE 0.08 to 0.54). Program repair: no measure gained skill after scaling.
- **For REI [inference]**: a second independent warning that calibration fitted on one family need not hold on
  another. REI's leave-one-family-out protocol is right and should stay.

### 3.3 Prediction sets of partial programs (Khakhar, Mell, Bastani, ICML 2023, arXiv 2302.08703)

- [claim] PAC prediction sets for code models, represented as programs with some subtrees replaced by holes; the
  correct program is in the set with high probability. Numbers and code not read.
- **For REI [inference]**: matches the "which lesson" question: the hole is where knowledge is missing. REI's
  bidirectional stage already produces partial programs with a residual spec (2.5 and 4.3).

### 3.4 Feeling of knowing (Reder and Ritter 1992, JEP:LMC 18(3):435-451)

- [claim] An early feeling of knowing was predicted by how often the *parts* of a problem had been seen, not by
  whether the answer was known (cue familiarity). The feeling is fast and is used to choose between retrieving and
  computing.
- **For REI [inference]**: a familiarity signal (how often REI has seen this visible signature or its parts) is cheap
  but measures familiarity, not ability. REI's "own record on signature" (AUROC 0.55) behaves like that. Useful only as
  a fast prior for "retrieve vs search", not for "ask".

---

## 4. Partial-progress signals in program synthesis

### 4.1 Probe (Barke, Peleg, Polikarpova, OOPSLA 2020)

- Already read at code level in `docs/research/how-others-scale-search/notes-C-search-pruning.md` (commit `4d1d43d`):
  a partial solution is a program whose exact set of passed examples is new, fit = passed / total
  (`ProbEnumerator.changeLevel` l.114-137); rule probabilities are raised from partial solutions and the search restarts.
- It is a guidance signal, not a "missing piece" detector. The earlier REI profiler found the best whole-example
  partial match is 0 visible cases at the median, so the whole-example signal is mostly absent on REI's failures.

### 4.2 REx (Tang, Hu, Zhou, Zhong, Zheng, Si, Ellis, NeurIPS 2024) and SOAR (Pourcel, Colas, Oudeyer, ICML 2025)

- REx code: https://github.com/haotang1995/REx, commit `371e879da5b1fff0d32a695ad37dcac50f74721b`,
  `acr/scheduler/rex.py` l.27-28 [code]: each program is a bandit arm with
  `alpha = smoothing + constant * heuristic_reward`, `beta = smoothing + constant * (1 - heuristic_reward)`; after each
  refinement `alpha += reward`, `beta += 1 - reward`. The heuristic on ARC is the fraction of training examples passed.
  (The current code updates from observed rewards and does not keep a separate refinement count, unlike the paper's
  formula as I recall it.)
- SOAR (https://arxiv.org/abs/2507.14172; code https://github.com/flowersteam/SOAR, not read) [claim]: selects programs
  to refine with REx; *hindsight relabeling*: any sampled program is "by definition correct" for the outputs it
  actually produces, so failed programs become training tasks. Binning refinement data by parent accuracy gave 42.88 %
  vs 42.67 % for uniform, a negligible difference. No analysis of whether near misses predict eventual success.
- **For REI [inference]**: REx gives the right *shape* for a near-miss signal: a near miss is evidence that more work
  around it will succeed, but every failed expansion around it lowers that belief. A near miss REI has already expanded
  heavily without success is evidence *for* a missing piece. That could explain why a raw near-miss score points the
  wrong way in REI's data (pooled AUROC 0.41; below 0.5 in 3 of 4 families). This was seen after the fact; it is a
  hypothesis, not a result. SOAR's relabeling is the same move as section 5: REI's own failed programs are correct
  answers to other tasks.

### 4.3 Residual specification: ExeDec and inverse semantics

- ExeDec (Shi et al., ICLR 2024), code `google-deepmind/exedec` commit `ef046ce` (read in notes-C):
  `spec_decomposition/end_to_end_predict.py` keeps the *remaining output* for RobustFill (executed part must be a
  prefix; remaining = `output[len(part):]`, l.714-728). The DeepCoder path never checks that the executed result equals
  the predicted subgoal (l.1252-1257).
- **For REI [inference]**: the residual is the most specific available description of the missing piece. When a
  partial program explains part of the output (a prefix, a subset of elements, the right length but wrong values), the
  unexplained remainder is a spec for a lesson: "I need f such that f(these) = those". REI can measure: does the
  residual on a failed task match the I/O of the concept the oracle says is missing? This would be a "which lesson"
  signal even where "whether" stays near the base rate.

---

## 5. Strongest ideas for REI, ranked

1. **Simulated missing concepts (leave-one-concept-out), from YRC-Bench's simulated validator and SOAR's relabeling.**
   On tasks REI solves, remove the owned concept her solution used and rerun. The failures that follow are failures
   *known* to be caused by a missing concept, with the concept known. Also rerun some failures at a larger budget to get
   failures *known* to be search failures. This gives REI her own labeled data with no oracle, and the right unit for a
   conformal set (section 1.1) or a selective threshold (3.1). Check it against the oracle labels offline. Risk: removed
   owned concepts may not look like truly unseen ones (YRC found the simulated validator useful in 14 of 19 settings,
   not all).
2. **Unrealizability-style certificate over owned concepts (Nay), with the unreachable property as the lesson
   request.** Sound when it fires; answers "whether" and partly "which". Measure how often it fires on the 300 opened
   failures and whether it ever fires on the 109 not opened (it should not, if the abstraction is right and those 109
   really need something else).
3. **Residual spec as the request (ExeDec remaining output, Khakhar holes).** For "which lesson": score whether the
   residual of REI's best partial program matches the missing concept's behaviour on the visible inputs.
4. **Trajectory features and a work-conditioned cascade (Horvitz 2001; Hutter probing)** for "would more search do
   it", with a hazard estimate from REI's own solve-time distribution. Needs a larger-budget run.
5. **KnowNo-style ask rule with an explicit "not owned" option**, calibrated on the data from item 1, threshold set
   with Geifman-El-Yaniv's bound. Ask when "not owned" is in the set; do not ask when one owned concept is the whole set.

Evaluation discipline taken from these sources: evaluate across families (Spiess cross-domain failure; YRC brittleness;
Horvitz 0.96 to 0.72; Hutter within distribution only), report a Random-ask baseline at the same ask rate (YRC), and
weigh tasks by the cost difference of the choice (AutoFolio pairwise weights).

## 6. Lines that turned out useless for REI, and why

- **Logit or softmax confidence thresholds (YRC max-logit, margin, entropy, energy; KnowNo's raw LLM scores)**: REI has
  no model distribution over actions, and where such scores exist they were brittle under shift, sometimes worse than
  random asking (YRC).
- **Static instance features as reported in hardness models**: the published accuracies are within-distribution
  (Hutter 10-fold CV per distribution). REI's static features (structure 0.42, kind change 0.50) already fail out of
  family.
- **Verbalized or reflective confidence (Spiess)**: no gain over intrinsic measures even for LLMs; nothing to adapt.
- **Cue familiarity / feeling of knowing as an ask signal**: it measures familiarity, not ability (Reder and Ritter);
  REI's own-record signal (0.55) fits that.
- **Learned RL ask policies (Ask4Help, Nguyen et al.)**: need many teacher-in-the-loop episodes; REI's lessons are
  scarce and offline.
- **Grammar filtering (GRT)**: answers the reverse question, does not learn per-problem time savings, and reports no
  held-out evaluation.
- **Whole-example near miss (Probe) as a detector**: absent on most REI failures (median 0); a raw near-miss score
  pointed the wrong way in REI's offline check. Only the REx-style "near miss discounted by failed expansions" variant
  is worth a test.

## Sources

- KnowNo: https://arxiv.org/abs/2307.01928; https://github.com/google-research/google-research/tree/master/language_model_uncertainty
- YRC-Bench: https://arxiv.org/abs/2502.09583; https://github.com/modanesh/YRC-Bench (9fc3a15)
- Ask4Help: https://arxiv.org/abs/2211.09960
- Hutter et al. 2014: https://arxiv.org/abs/1211.0906
- Horvitz et al. 2001: https://arxiv.org/abs/1301.2279
- AutoFolio: https://github.com/automl/AutoFolio (92146ad)
- GRT: https://arxiv.org/abs/2002.02884
- Nope / Nay: https://arxiv.org/abs/1905.05800; https://arxiv.org/abs/2004.00878
- Geifman and El-Yaniv code: https://github.com/geifmany/selective_deep_learning
- Spiess et al.: https://arxiv.org/abs/2402.02047
- Khakhar et al.: https://arxiv.org/abs/2302.08703
- Reder and Ritter 1992: https://doi.org/10.1037/0278-7393.18.3.435
- REx: https://github.com/haotang1995/REx (371e879); SOAR: https://arxiv.org/abs/2507.14172
- ExeDec and Probe: `docs/research/how-others-scale-search/notes-C-search-pruning.md` (commits ef046ce, 4d1d43d)
