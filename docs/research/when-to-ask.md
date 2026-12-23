# When to ask: how REI can know that she needs a lesson, and which one (2026-12-22)

Owner request: "'REI asks for a lesson' still needs a better signal." Brief: `rei-build/briefs/when-to-ask.md`.
Development evidence throughout. Code was read at pinned commits, with papers treated as claims; nothing external was
run or loaded. Code-level notes by three research subagents are in [`when-to-ask/notes/`](when-to-ask/notes/). I
checked their load-bearing claims in the source myself, marked "(checked)". Labels: **[code]**, **[paper]**,
**[inference]**.

---

## 1. The answer, for the owner

REI cannot yet tell by herself which failures a lesson would fix.
- I tested eight signals she can compute from her own search and from the visible examples, on the 409 failures that
  ORACLE-2 scored.
- I trained on three task families and tested on the fourth. None beat "ask after every failure", which is already
  right 73 % of the time.
- The literature says this is the normal outcome: every published "should I ask for help" or "will the solver succeed"
  predictor works inside one distribution and loses most of its accuracy on a new one.

So the yes/no question is the wrong place to spend effort, and the evidence supports the brief's reframing. Ask after
any failure that survives one cheap retry, and put the work into four other things:
1. **Which failure first.** A lesson opens more than its own task: each family's concepts open 273 failures. So ask
   first about the failure whose lesson would open the most others, keep some asks random, and come back to old ones
   in time.
2. **What to ask for.** She cannot name a missing concept, but she can describe it: the part of the task that none of
   her own programs explains, written as a small set of input/output examples for the missing piece. Most of the
   machinery for that already exists in REI.
3. **When not to ask.** How many of the 109 failures that a concept does not open would more search have opened? We do
   not know: no larger-budget run exists. It is the cheapest number to get and should decide whether a retry comes first.
4. **Did it help.** After every lesson, re-solve the tasks that prompted it and a fixed sample of tasks she already
   solved. Keep a count of which kind of lesson takes. Change the kind of lesson after two that do not take. A lesson
   can also hurt, by making wrong short programs fit first.

One more finding: on every failure REI has already proved that no program up to level 2 in her current vocabulary fits.
That certificate is free, but it does not separate "missing concept" from "needs a longer composition". A real proof
that a concept is missing exists in principle (unrealizability proofs), but in published tools it rarely fires on tasks
that need something new.

---

## 2. What we know from REI's own records

- **ORACLE-2** ([RESULT](../../experiments/ORACLE-2/RESULT.md)): dev592, work 10 s. Today 183 tasks are solved.
  With each task's own concepts 483 are solved, with its family's 455, with unrelated concepts 182. Of 409 failures the
  task's own concepts open 300 (73.3 %) and unrelated ones open 1.
- **FAILURE-PROFILER** (`claude/failure-profiler-freeze` 74fa69d): the stop reason is "ran out of budget" on every
  failure, so agreement with ORACLE-2 is 109 / 409 with kappa 0.00. Visible-signature clusters do not separate the two
  lists (73.3 % vs 74.1 % opened). 74.9 % of candidates repeat a behaviour. Partial matches are rare: 0 visible cases
  at the median.
- **ASK-1 pre-test** ([RESULT](../../experiments/ASK1-PRETEST/RESULT.md)): examples alone taught 4 of 12 hard concepts
  at 600 reference s.

---

## 3. The evidence, by line of work

### 3.1 Impasses in cognitive architectures (Soar, repair theory, explanation-based learning)

- **Soar** [code, `SoarGroup/Soar` @6956c19]:
  - Impasses are created in `Core/SoarKernel/src/decision_process/decide.cpp`: `create_new_impasse` at line 1896, and
    the no-change impasse in `decide_context_slot` near line 2940 (checked).
  - Tie, conflict and constraint-failure are detected in `run_preference_semantics` (l.1131 ff.).
  - Chunking compiles what a subgoal derived (`explanation_based_chunking/ebc_build.cpp:751`).
- **What it gives REI** [inference]:
  - A no-change impasse (nothing applies) and a tie (too many options, no preference) are different reasons to stop,
    and only the first means "something is missing".
  - REI, under a work budget, is always in a tie: options remain when the budget ends. That is why "why the search
    stopped" carried no signal.
  - Chunking caches what was derived; it cannot choose a lesson.
- **Repair theory and Rosie** are frames only. That Rosie asks an instructor at an impasse is unconfirmed (notes L1).

### 3.2 Proving that something is missing (unrealizability, abstraction pruning)

- **Nay** (Hu et al., PLDI 2020, [arXiv 2004.00878](https://arxiv.org/abs/2004.00878)) [paper]:
  - It over-approximates every output vector the grammar can produce on the examples, by a fixpoint per nonterminal.
  - If the target is outside that set, no program fits.
  - naySL proved 70 of 132 benchmarks (1.97 s on average). Cost grows with 2^|examples| and the number of
    nonterminals; only problems needing at most 4 examples were solved.
  - Code not found.
- **Blaze** (POPL 2018) [paper]: "if L(A) = ∅ then return null" is a proof of absence. But all tools, Blaze included,
  timed out on the 18 benchmarks whose program cannot be written in the DSL. In practice the proof did not fire where it
  mattered.
- **What it gives REI** [inference]:
  - An abstract reachability check over simple visible properties is possible: length relations, whether output values
    come from the inputs, sortedness and permutation, sign, parity and range. It would never give a false "missing", and
    the property that fails is a description of the gap.
  - The risk is silence. Most of REI's missing concepts are expressible, only deep (LANG-1 found 2 of 60 outside the
    language), and an over-approximation is reachable for most deep-but-expressible targets.
  - REI already holds a weaker, exact certificate: bidir completed level 2 on all 409 failures (offline check, section 4).

### 3.3 Learning from failures and unsolved tasks

- **DreamCoder** [code, `dreamcoder-ec` cb0e63f]: unsolved tasks add nothing to compression. They are only re-batched,
  optionally the lowest-entropy ones first by the recognition model (`dreamcoder/taskBatcher.py`,
  `UnsolvedEntropyTaskBatcher`; checked). Its "supervision" path is exactly REI's oracle, with nothing deciding when to
  use it.
- **Stitch** [code 350804b] compresses solved programs only.
- **LILO** [code 7812c49, no license, described only] clusters unsolved tasks by language embedding and asks an LLM
  for one function per cluster. That is failure clustering, which already failed for REI, plus language REI lacks.
- **Popper** [code @1048be9] turns each failed hypothesis into a constraint and searches for minimal failing
  sub-programs (`popper/loop.py:155, 180-186`). The REI analogue is the smallest failing subterm of a near-miss, to
  sharpen a description.
- **What it gives REI**: nothing for *whether*. Two ideas for *which*, both from notes L1, my combination and
  untested:
  - **Derived specs from her own pool.** If a pool value v (one of her own subprograms' outputs on the visible inputs)
    makes the map v_i -> y_i a function across the examples, that map is an input/output specification for one missing
    piece.
  - **Grouping by spec.** Group failures whose derived specs are jointly consistent. This groups tasks by what the
    missing piece must do, not by how they look, which is what clusters did and why they failed.

### 3.4 Learning progress, automatic curricula and replay priority

- **Prioritized Level Replay** [code, `facebookresearch/level-replay` @ccecf45; checked]:
  - It scores each level and samples by rank, weight = 1 / rank^(1/T) (`level_replay/level_sampler.py:295-299`).
  - Staleness grows for levels not chosen (`:202-205`). The README uses rank, T = 0.1, staleness 0.1.
- **ALP-GMM** [code, `flowersteam/teachDeepRL` @747cda2]: a random share of 0.2 of tasks (`alp_gmm.py:65, 139`).
- **MAGELLAN** [code @37fda3e]: competence-prediction error on held-out goals 0.11 with goal grouping, 0.53 without
  (paper, 8 seeds). About 80 % of goals are impossible.
- **What it gives REI** [inference]:
  - The ordering rule for *which failure first*: rank failures by expected lessons' reach, sample by rank with
    staleness, keep about 20 % random.
  - "Learning progress" for REI exists only across library changes, because her re-runs are deterministic: the change
    in solve rate of a group after a lesson.
  - Learned progress predictors need features that generalize across tasks, which the offline check says REI's visible
    features do not.

### 3.5 Active learning, value of information, machine teaching

- **Query by committee** [code, `modAL` @bba6f6f]: vote entropy (`modAL/disagreement.py:32-45`).
- **SampleSy** (PLDI 2020) chooses the next question for a synthesizer by disagreement among candidates.
- **What it gives REI** [inference]: it separates two cases before asking.
  - Several programs fit the visible cases but disagree on new inputs: ask for an *example*, not a lesson.
  - Nothing fits: ask for a *lesson*.
  
  REI's MH2 already finds disagreeing hypotheses (`HYPOTHESES_DISAGREE`).
- **Machine teaching** helps the teacher, not the asker, with one exception. **Interposition** (Garcia-Piqueras and
  Hernández-Orallo, ECML PKDD 2021, paper): for a learner that enumerates simplest programs first, as REI does,
  earlier concepts can make a later concept harder to teach, because short wrong programs fit first. Lesson order
  matters, and solved tasks must be re-checked after each lesson.

### 3.6 Knowledge tracing and help-seeking in tutoring systems

- **pyBKT** [code, `CAHLR/pyBKT` @4906ea6]: a separate learn rate per kind of instruction
  (`source-py/pyBKT/fit/predict_onestep.py:51-53, 70-72`). The authors report that the strategy with the highest learn
  rate agreed with pre/post-test gains in 10 of 11 experiments (paper).
- **Beck and Gong** (AIED 2013, paper): students who have not mastered a skill after 10 tries rarely do.
- **Aleven's help-seeking model** (paper): do not ask before a real attempt; do not avoid asking altogether.
- **What it gives REI** [inference]: the bookkeeping for *did it help*. Keep a take rate per lesson kind and concept
  family, switch the kind after repeated no-takes, and park the group until staleness brings it back. The hidden-state
  models themselves need many noisy learners; REI is one deterministic learner.

### 3.7 Asking for help with calibration (robotics, RL)

- **KnowNo** (Ren et al. 2023) [code, a `google-research` notebook, master, not pinned]:
  - Conformal threshold `qhat = quantile(1 - p_true, ceil((N+1)(1-eps))/N)`.
  - Ask when the prediction set is not a singleton or contains "none of these".
  - Notebook run: coverage 0.77 against a 0.8 target, help rate 0.83.
- **YRC-Bench** [code @9fc3a15] trains ask thresholds on a *simulated* helper; the authors say it helped in 14 of 19
  environments. In several environments random asking beat the uncertainty methods.
- **What it gives REI** [inference]:
  - The calibration machinery needs labelled data from the same distribution.
  - REI can make her own labels: remove a concept she owns from a task she solved, and the resulting failure is labelled
    "missing, and it is this one" (section 5, design 4).
  - Always compare with random asking at the same rate.

### 3.8 Predicting solver success and running time (empirical hardness, algorithm selection)

- **Horvitz et al.** (UAI 2001, [arXiv 1301.2279](https://arxiv.org/abs/1301.2279)), from early run statistics [paper]:
  accuracy 0.963 on runs of one instance, 0.715 across instances of the same generator (marginal 0.539).
- **Hutter et al.** (2014, [arXiv 1211.0906](https://arxiv.org/abs/1211.0906)) [paper]: random forests are best, and
  short "probing" runs carry the most information. Results are under 10-fold cross-validation *within* each
  distribution.
- **What it gives REI** [inference]: a "would more search do it?" model needs a larger-budget run for labels (section 5,
  design 2). Cross-family accuracy should be expected to drop.

### 3.9 Metacognition and selective prediction

- **Spiess et al.** (ICSE 2025, paper): Platt scaling's skill fell from 0.12 to -1.28 when moved to another domain, and
  it needs about 64 or more labelled points. Verbalized confidence gave no gain.
- **Feeling of knowing** (Reder and Ritter 1992): it measures familiarity, not ability. REI's "own record on the
  signature" (offline AUROC 0.55) behaves this way.

### 3.10 Partial-progress signals

- **ExeDec** keeps the *remaining output* after each executed step (`spec_decomposition/end_to_end_predict.py:714-728`,
  from the previous review).
- **REx** [code, `haotang1995/REx` @371e879; checked]: a Beta prior from the pass rate, alpha = s + C·h and
  beta = s + C·(1 - h) (`acr/scheduler/rex.py:27-28`), updated after each refinement.
- **What it gives REI** [inference]:
  - The *unexplained remainder* of the best partial program is a description of the lesson, without naming it.
  - A near miss expanded many times without success points to a missing piece rather than a search gap. This is a
    hypothesis only; the raw near-miss signal pointed the wrong way out of family.

**Useless for this question, and why** (details in the notes):
- logit, entropy and energy thresholds: REI has no action distribution;
- static instance features: within-distribution only;
- verbalized confidence;
- RL ask policies: they need many episodes with a teacher in the loop;
- ALP-GMM's mixture and MAGELLAN's learned predictor: they need features that generalize;
- PAIRED and adversarial task generators;
- deep knowledge tracing;
- Stitch and LILO for failures;
- exact unrealizability machinery (SMT, semi-linear sets): too heavy; only the idea transfers.

---

## 4. The offline check (plan committed first: `when-to-ask/PLAN-offline-check.md`, 62ceaaf)

- **Data.** The FAILURE-PROFILER rows and traces (freeze 2a61703), scored against ORACLE-2's opened / not-opened labels
  for the 409 listed failures.
- **Folds.** Leave one task family out (S0 to S3); direction and weights are fitted on three families.
- **Measures.** Precision at the top 50; the base rate is 0.733 for "opened" and 0.267 for "not opened".
- **Execution.** Script `when-to-ask/offline_check.py`; aggregates in `when-to-ask/offline_check.json` (981c04d). One
  local process, counts only.

| signal (visible only) | AUROC pooled | S0 | S1 | S2 | S3 | P@50 opened | P@50 not opened | lead? |
|---|---|---|---|---|---|---|---|---|
| near miss (best fraction of cases matched) | 0.411 | 0.38 | 0.44 | 0.49 | 0.58 | 0.58 | 0.26 | no |
| unusual repetition | 0.471 | 0.50 | 0.37 | 0.53 | 0.51 | 0.64 | 0.22 | no |
| compose1 ended early | 0.477 | 0.50 | 0.45 | 0.49 | 0.52 | 0.76 | 0.26 | no |
| depth reached (bidir) | 0.500 | constant | | | | 0.68 | 0.16 | no |
| structure (relations in signature) | 0.419 | 0.35 | 0.40 | 0.43 | 0.43 | 0.44 | 0.16 | no |
| own record on the signature | 0.546 | 0.58 | 0.45 | 0.56 | 0.59 | **0.88** | **0.48** | no (AUROC < 0.65; S1 < 0.5) |
| kind change | 0.500 | constant | | | | 0.68 | 0.16 | no |
| combination (logistic, 1-7) | 0.527 | 0.55 | 0.52 | 0.65 | 0.67 | 0.66 | 0.44 | no |

**Verdict under the frozen bar: no signal is a lead**, neither for "whether to ask" nor for "when not to ask".

Descriptive notes, after the fact:
- Two signals are constant. bidir completed exactly level 2 on all 409 failures, and every failure is list-to-list.
- Several signals score below 0.5 out of family. The direction learned on three families reverses on the fourth, the
  same pattern the literature reports for within-distribution predictors.
- "Own record on the signature" has a strong top 50 as ranked out of family (0.88 opened, 0.48 not opened at the
  other end) but no overall ranking power, and it fails on S1. These rows were seen before, so this is not even a lead.

**Arguing against the reframing.** The data does not argue against it.
- A yes/no gate can add at most 27 points over always asking, and nothing visible comes close.
- The reframing would be wrong if lessons were nearly free: then always asking, in any order, is optimal. The cost of a
  lesson (teacher time, the 600 s a lesson needs) is what makes order and content matter.

---

## 5. Designs, ranked (at most four; none is built yet)

**1. Ask after every failure, ordered by the lesson's expected reach (which failure first).**
- **Rule.** Rank failures by an estimate of how many other failures their lesson would open, sample by rank with
  staleness (PLR) and a 20 % random share (ALP-GMM). Two candidate visible estimates of reach:
  - (a) how many of her failures share the failure's derived spec (design 3);
  - (b) as a stopgap, how many share its visible signature.
- **First test (custodian, offline, minutes; no run).** With ORACLE-2's concept-to-task mapping, the custodian
  computes for each failure t the failures opened by t's concepts. Then simulate 20 lessons in three orders: REI's
  visible ranking, random, and the best possible.
- **Go** if REI's order opens at least 1.25 times as many failures as random after 20 lessons, in at least 3 of 4
  families.
- **Cost.** A custodian script, minutes.

**2. A retry before asking, and its size (when not to ask).**
- **First test (Verda, CPU).** Re-run the 409 failures at work 60 s, and 600 s on a random 50.
- **This is a measurement, with a decision fixed now.** If at least 10 % of the 409 open at 60 s, ASK-1 inserts one
  budget-up retry before any ask. Otherwise it asks directly.
- The same rows give labels for a "would more search do it?" model (Hutter-style probing features), to be checked
  across families.
- **Cost.** About 409 × 60 s plus 50 × 600 s, about 15 h of work: about 1 hour on 16 workers, under $3.

**3. Describe the missing piece as a derived spec from her own pool (what to ask for).**
- **Mechanism.** For a failure, search her pool (bidir and compose1 values on the visible inputs) for values v that make
  v_i -> y_i functional, and for the unexplained remainder of the best partial program (ExeDec's remaining output).
  Each gives a small input/output spec for the missing piece. COMPOSE-1's complement lookup and LANG-2b's derived local
  problems already compute most of this.
- **First test.** A Verda run computes derived specs for the 409 failures (counts only). The custodian then checks
  whether one of the task's own concepts satisfies one of its derived specs.
- **Go** if such a matching spec exists for at least 30 % of the opened failures, and the share of not-opened failures with a
  derived spec is at most half the share of opened ones.
- **Cost.** About a day of implementation (an observation-only stage), a run under $1, and a custodian check in minutes.

**4. Self-labels by leaving a concept out (calibration without the oracle).**
- **Mechanism.** On tasks she solves, remove the library entry or operator her solution used and re-run. The failures
  that follow are labelled "missing, and it is this one". Design 2's retry run labels "search failure". These labels
  train and calibrate designs 1 to 3 and a KnowNo-style ask threshold.
- **First test.** Fit the eight signals of section 4 (and design 3's spec features) on self-labels only, then score them
  against ORACLE-2's labels on the real failures, out of family.
- **Go** if pooled AUROC is at least 0.65 and precision at the top 50 is at least 0.85. If not, simulated gaps do not
  look like real ones, and design 4 stops.
- **Cost.** 182 solved tasks × the concepts each uses, re-run at work 10 s, about 1 to 2 hours of work. Under $2.

**Not proposed.**
- An abstract reachability proof as a gate: right in principle, but likely silent on REI's deep, expressible concepts.
  It could later describe the gap (the failing property) inside design 3.
- Any learned yes/no detector before design 4 supplies labels from the same distribution.

---

## 6. What ASK-1's plan should change

1. **Drop the "is a concept missing?" gate.** No visible signal beats asking after every failure. Ask after any failure
   that survives the retry decided by design 2.
2. **Score ASK-1 on failures opened per lesson and per unit of lesson cost**, not on detection accuracy. Report a random
   ask order at the same number of lessons as the control.
3. **Order the asks** by expected reach with staleness and about 20 % random (design 1). Until design 1's test, a random
   order is the honest default.
4. **Put a description in the request.** Send the task's visible cases and, when design 3 finds one, the derived spec or
   the unexplained remainder.
5. **Check that the lesson took.**
   - After each lesson, re-solve its trigger tasks (the new concept must appear in the program) and a fixed regression
     sample of solved tasks; this covers interposition and the utility problem.
   - Keep a take rate per lesson kind and concept family.
   - After two lessons of one kind that do not take, switch the kind. The pre-test suggests worked intermediate steps
     after examples alone. Then park the group until staleness returns it.
6. **Keep "ask for an example" separate from "ask for a lesson".** When MH2 holds disagreeing fits, ask for a
   disambiguating example first (SampleSy).

---

## 7. Limits

- **Development data.** dev592 was written by same-vendor model subagents; the offline rows were looked at before.
- **Few folds.** Four families give four folds; per-family AUROCs on about 100 tasks each are noisy.
- **Paper only.** Nay, Nope, Blaze, Rosie, Beck and Gong, Spiess et al. and Horvitz et al. KnowNo's code is a
  notebook on master, not pinned. Some line numbers in notes L3 are approximate (marked there).
- **Custodian data needed.** Designs 1 and 3 need the custodian's concept-to-task mapping for scoring; REI's signals
  never read it.
- **Not checked.** "Which lesson first" and "when more search would do" could not be checked on existing data. They are
  designs 1 and 2.
