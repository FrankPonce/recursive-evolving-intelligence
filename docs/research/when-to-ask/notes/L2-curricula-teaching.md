# L2: Curricula, active learning and machine teaching, knowledge tracing. What they offer REI's "when to ask, which lesson"

Line of work 2 of the when-to-ask research. Written 2026-12-22. Reading only: code was read as text through the GitHub API
at the pinned commits below. Nothing was cloned, run or downloaded. "Authors' claim" means the paper says so and I did not
check it further. "Inference" means my reading for REI, not supported by any experiment.

REI's situation, restated so the translations are checkable: a deterministic enumerator. With a fixed library and budget,
the same task always gives the same result. So "practice" without a library change gives no new information. About 73 % of
failed tasks are opened when the task's own missing concepts are supplied (oracle, offline only). The failure profiler's
visible-only labels did not separate concept-missing failures from the rest (73.3 % against 74.1 %, HANDOFF). The ASK-1
pre-test acquired 4 of 12 hard concepts from examples alone (`experiments/ASK1-PRETEST/RESULT.md`). Lessons that do not
take are therefore common, not a corner case.

## Pinned code read

| repo | commit | files |
|---|---|---|
| flowersteam/teachDeepRL (ALP-GMM, CoRL 2019) | 747cda2b903f57859e64e1c9225afcfa1bf07bbd | `teachDRL/teachers/algos/alp_gmm.py` |
| facebookresearch/level-replay (PLR, ICML 2021) | ccecf452ee3342217ece964aaf10c2831625f9b3 | `level_replay/level_sampler.py`, `README.md` |
| flowersteam/MAGELLAN (ICML 2025) | 37fda3efbe429520f21af7a489841aa72bcd98cb | `magellan/goal_sampler.py` |
| jennyzzt/omni (OMNI, 2023) | f1e7a921c6b13eb64cf6588dbb53a6d0b0da898f | `train.py`, `envs/env_tr_lp.py`, `envs/env_tr_omni.py` |
| modAL-python/modAL | bba6f6fd00dbb862b1e09259b78caf6cffa2e755 | `modAL/disagreement.py`, `modAL/uncertainty.py` |
| CAHLR/pyBKT | 4906ea66cc5af74eebb633bf08c36f70da36f9cd | `source-py/pyBKT/fit/predict_onestep.py`, `source-py/pyBKT/models/Model.py` |

(The repository named in the brief, `flowersteam/teachDRL`, returns 404. The code lives at `flowersteam/teachDeepRL`.)

---

## 1. Learning progress and automatic curricula

### 1a. ALP-GMM (Portelas, Colas, Hofmann, Oudeyer, CoRL 2019, [arXiv 1910.07224](https://arxiv.org/abs/1910.07224))

**Signal, exactly** (`alp_gmm.py:20-37`): for each new episode on task parameter vector `task` with reward `r`, find the
nearest previously tried task in parameter space (k-d tree, `nn_y`, line 26), take its stored reward `r_prev`, and set
`ALP = |r - r_prev|` (lines 32-33). ALP is 0 until more than 5 episodes are stored (line 22).

**Selection**: every `fit_rate` = 250 episodes (line 61), fit GMMs with 2 to 10 components (line 53) on the last 250
`(task, ALP)` vectors, keep the best by AIC (lines 105-129). To sample: pick a Gaussian with probability proportional to its
mean ALP (`proportional_choice`, lines 146-151), then sample a task from it (line 154). 20 % of tasks are uniform random
(`random_task_ratio`, line 65, used at line 139), and the first 250 are all random (line 62).

**Why absolute**: forgetting (reward going down) also counts as progress worth revisiting. Tasks too hard (always 0) and
mastered (always max) both give ALP near 0 and are starved.

**Measured on**: parameterized BipedalWalker. The abstract states no numbers and does not name the baselines (checked at
the arXiv page). Robustness to a share of unlearnable tasks is a stated design goal.

**For REI**: the GMM over a continuous task parameter space does not transfer: REI's tasks are discrete programs with no
parameter vector. What transfers is the ALP idea at the level of a **cluster of failures** and a **library version**:
`LP(cluster, lesson) = |solve rate on cluster after lesson - solve rate before|`. Because REI is deterministic, this is
exact on the tasks re-run, not a noisy estimate (inference). The 20 % random share is the part worth keeping: it keeps
the estimates honest for clusters the priority would otherwise never touch again (see LOOK-VALUE 2 below).

### 1b. Prioritized Level Replay (Jiang, Grefenstette, Rocktäschel, ICML 2021, [arXiv 2010.03934](https://arxiv.org/abs/2010.03934))

**Signal** (`level_sampler.py`): a score per level (task seed), updated after each episode on it as an exponential moving
average, `score = (1-alpha)*old + alpha*new`, `alpha` = 1.0 by default (lines 16, 78). The score functions available:

- `value_l1`: mean `|returns - value_preds|` over the episode (lines 120-126), the one the README uses
  (`README.md:51-54`: `value_l1`, `rank` transform, temperature 0.1, staleness coefficient 0.1);
- `gae` (signed, lines 112-118), `one_step_td_error` (128-135);
- uncertainty-style: `policy_entropy` (96-101), `least_confidence` (103-105), `min_margin` (107-110).

**Selection**: `rank` transform, weight `1 / rank^(1/T)` (lines 295-299); unseen levels get weight 0 in replay (line 264).
**Staleness**: every level's staleness grows by 1 each draw and resets when drawn (lines 202-205); the final weight mixes
`(1-c)*score_weights + c*staleness_weights` (line 278). New levels are drawn with probability `nu` = 0.5 once a share
`rho` = 0.2 have been seen (lines 247-254).

**Measured on**: Procgen. Authors' claim: combined with the previous leading method, over 76 % improvement in test return
relative to standard RL baselines (abstract). The comparison is against uniform level sampling at equal environment steps,
which is fair for that question.

**For REI**: the useful parts are (a) the **rank** transform, which makes the priority insensitive to the scale of
whatever score is used, (b) **staleness**, a cheap guarantee that every failure cluster is asked about again eventually,
and (c) the idea that the score should measure *how much the learner's own prediction was wrong on this task*. The REI
analogue of a value error is the gap between what her search expected (a predicted cost or a predicted solve, if she has
one) and what happened, or the size of her best near-miss (inference). PLR's score is per individual level; REI could use
it per task directly, since tasks are few and re-runnable.

### 1c. MAGELLAN (Gaven et al., ICML 2025, [arXiv 2502.07709](https://arxiv.org/abs/2502.07709), [PMLR](https://proceedings.mlr.press/v267/gaven25a.html))

**Signal** (`goal_sampler.py:286-303`): an LLM head predicts success probability per goal. Competence now `C_t(g)` and
competence from a delayed copy of the estimator weights `C_{t-N}(g)` are both computed with a sigmoid (lines 291, 295).
`LP = |C_t(g) - C_{t-N}(g)|` (line 298), with values under 0.01 set to 0 (line 301). Goals are sampled proportionally to
LP, with an epsilon-uniform share decaying exponentially (lines 257-270).

The baseline `OnlineGoalSampler` in the same file (lines 97-108) is the plain version that needs no predictor: per goal,
keep a buffer of recent outcomes, `LP = |mean(second half) - mean(first half)|`. This is the version REI can afford.

**Measured on**: Little-Zoo, text environment. From the paper's HTML (checked): goal spaces of 25k to 100k goals sampled
from about 19.5 million, about 80 % impossible. Authors' claim: MAGELLAN is the only method without expert-defined
grouping to reach at least 90 % success in all categories within 500k episodes; mean error of predicted competence on
held-out goals 0.11 ± 0.06 against 0.53 ± 0.06 for Online-ALP and 0.09 ± 0.03 for the expert-grouped EK-Online-ALP; 8
seeds. Expert grouping learned faster. Fair as a comparison of goal samplers at equal episodes.

**For REI**: the lesson is that LP needs either many re-attempts per goal or a predictor that generalizes across goals.
REI has neither for free. The failure profiler already showed that her visible-only features do not predict which
failures need a concept, so a MAGELLAN-style competence predictor is not a short step (inference from the profiler result).
The expert-grouped variant being the strongest is an argument for asking per **family or cluster** (which REI has, e.g.
the 24 ASK-1 concepts, the CURRICULUM-2 families), not per task.

### 1d. OMNI (Zhang, Lehman, Stanley, Clune, 2023, [arXiv 2306.01711](https://arxiv.org/abs/2306.01711))

**LP signal** (`train.py:227-241`): periodic evaluation of every task gives success rate `raw_tsr`; normalize against a
random agent, `norm_tsr = max(raw - random, 0) / (1 - random)` (line 230); a fast EMA `p_fast` and a slow EMA of the fast
one, `p_slow`, both with `ema_alpha` = 0.1 (lines 232-234); a reweighting `(1-θ)p / (p + θ(1-2p))` that boosts low success
rates (lines 237-238); `LP = |p_fast' - p_slow'|` (line 241). Sampling: z-score, sigmoid, normalize, only over tasks with
LP > 0 or nonzero success (`env_tr_lp.py:29-40`).

**"Interestingness"** (`env_tr_omni.py:50-70`): going down tasks from highest success, each task done well marks as
"boring" every task the model of interestingness says is not interesting given it; boring tasks get weight 0.001
(line 66). The model is a foundation model queried offline.

**Measured on**: Crafter and others; the abstract states no numbers (checked).

**For REI**: OMNI's point is that LP alone wastes effort on learnable but redundant variants. REI's version would not need
an external model: a failure whose visible examples are close to a task she already solves (by her own similarity or by
her best near-miss matching most examples) is more likely a budget or search-order failure than a missing concept, and is
a weaker reason to ask (inference, testable offline against the oracle labels). The reweighting toward low success rates
is a design choice, not something REI needs.

### 1e. PAIRED and robust PLR

PAIRED (Dennis et al., NeurIPS 2020) scores a generated environment by regret, the return of an antagonist minus the
protagonist's. Robust PLR uses positive value loss. Both need a second agent or a task generator; I did not read their code.
**Useless for asking** in REI, except as a reminder that "the learner fails here but some reachable learner succeeds"
(regret) is exactly the 73 % oracle fact, which REI cannot observe at ask time.

---

## 2. Active learning, query by committee, machine teaching

### 2a. Query criteria in code (modAL)

- Least confidence: `1 - max_c P(c|x)` (`uncertainty.py:26`, `classifier_uncertainty` line 82).
- Margin: difference of the top two probabilities (lines 43-46, 107-110).
- Entropy of the predictive distribution (line 60, 130).
- Committee **vote entropy**: each committee member votes a class, `p_vote[c] = votes for c / n_learners`, return the
  entropy (`disagreement.py:32-45`).
- Consensus entropy (lines 48-69) and **max KL disagreement**: max over members of KL(member || consensus)
  (lines 89-99).
- Selection is argmax with random tie-breaking (`shuffled_argmax`, e.g. line 127).

**For REI**: REI has no calibrated class probabilities, so the single-model criteria do not apply directly. Query by
committee does: the **committee is her set of near-miss programs** (candidates that fit most visible examples, or the
top-k by her own ranking). On fresh inputs she generates, the committee's vote entropy over outputs measures whether the
failure is ambiguity (several candidates fit, they disagree; more examples would decide) or absence (no candidate fits
the examples at all; a concept is missing). Inference: these two causes call for different requests, "give me another
example" against "give me a lesson", and only the second is ASK-1's subject.

### 2b. Question selection for program synthesis (Ji, Liang, Xiong, Zhang, Hu, PLDI 2020, [ACM](https://dl.acm.org/doi/10.1145/3385412.3386025))

SampleSy samples programs from a version space and picks the input whose answers split the remaining programs best,
approximating a strategy from optimal decision trees; EpsSy trades a bounded error for fewer rounds (abstract, checked).
Follow-up LearnSy (OOPSLA 2023). I did not read the artifact code.

**For REI**: this is the best developed "which question" theory for program synthesis, but its question is an *input*
for the user to label, not a *concept*. Usable as the "ambiguity" branch above. Not an answer to "which lesson".

### 2c. Machine teaching

- Teaching dimension (Goldman and Kearns 1995) counts examples; Zhu 2015 frames teaching as an inverse problem (both from
  memory; not re-checked).
- **Teaching size** (Telle, Hernández-Orallo, Ferri, Machine Learning 108, 2019,
  [doi](https://doi.org/10.1007/s10994-019-05821-2)): for a learner that enumerates programs by simplicity, a teacher can
  pick a witness set ordered by size, and both teacher and learner are computable for universal languages under a time
  bound; authors' claim: witness sets are usually smaller than the programs they identify. This learner model is close to
  REI's own enumerator.
- **Interposition** (Garcia-Piqueras and Hernández-Orallo, ECML PKDD 2021,
  [doi](https://doi.org/10.1007/978-3-030-86486-6_43)): with prior knowledge (earlier concepts as primitives), the teaching
  size of a concept can *increase*, because simpler programs built on what was already learned capture the examples first.
  They give a procedure for an optimal curriculum that avoids it; a 2023 follow-up searches curricula with A*-style
  heuristics (Machine Learning 112).

**For REI**: interposition is a precise name for a way a lesson can fail or harm: after adding concept A, a task's
visible examples are fitted first by a short wrong program using A. Two tests follow (inference): (1) after each lesson,
re-run previously solved tasks and count those that now return a different program that fails a held-out check, or cost
more work; (2) the order of lessons matters, so "which lesson first" should prefer lessons whose concepts are not
building blocks that make short wrong fits more likely. The teacher-side algorithms do not help REI ask, since REI is the
learner; they matter for whoever writes lessons.

---

## 3. Knowledge tracing and help seeking

### 3a. Bayesian Knowledge Tracing and "did the lesson help" (pyBKT)

**Model** (`predict_onestep.py:41-74`): two hidden states, not known / known. The transition matrix is built **per
resource**: column pairs `[1-learn, forget]` and `[learn, 1-forget]` (lines 51-53), and the resource used at step `t`
selects which transition applies (lines 70-72). Predicted correctness is `guess * P(not known) + (1-slip) * P(known)`
(line 36). In `Model.py` the option `multilearn` maps to a `template_id` column (line 43) and the fitted learn and forget
rates are read per resource from the transition matrices (lines 462-463).

**What that buys**: one fitted learn rate per *kind of instruction*. Pardos, Dailey and Heffernan used exactly this to rank
tutorial strategies from log data: authors' claim, the strategy with the highest learn rate agreed with the pre/post-test
learning-gain analysis in 10 of 11 experiments (journal, IJAIED 2011, [ERIC](https://eric.ed.gov/?id=EJ954186); 9 of 11 in
the 2010 conference version).

**For REI**: the HMM is mostly unnecessary, because REI does not guess or slip: at a fixed library and budget her answer
is deterministic (guess = "solved by an alternative composition without the concept", slip = 0). What carries over is the
bookkeeping: a **take rate per lesson kind** (examples only, examples with worked intermediate steps, definition plus
examples, ...) and per concept family, estimated from her own before/after re-runs. That is the "did it help" statistic,
and it is the input to "which lesson first": expected gain = tasks the lesson would open × P(lesson takes | kind,
family) / cost. The pre-test's 4 of 12 for examples-only lessons is the first data point of exactly this table.

### 3b. Deep knowledge tracing

DKT (Piech et al. 2015) reported large gains over BKT; Khajah, Lindsey and Mozer
([arXiv 1604.02416](https://arxiv.org/abs/1604.02416)) found that BKT extended with recency, inter-skill similarity and
individual ability is "indistinguishable" from DKT (abstract; no numbers there). **Useless for REI**: it needs many
learners with many attempts each, and REI is one deterministic learner.

### 3c. Wheel-spinning: when to stop asking about a concept

Beck and Gong (AIED 2013, [Springer](https://link.springer.com/chapter/10.1007/978-3-642-39112-5_44)): mastery is 3 correct
in a row; students who have not mastered a skill after 10 opportunities rarely ever do. From secondary summaries (not
checked in the paper itself): about two thirds master within 10, and further practice adds little; the later detector
paper (Gong and Beck 2015) puts wheel-spinning at about 25 % of student-skill pairs in the Cognitive Tutor.

**For REI**: the shape is the useful part: the chance that one more of the same lesson helps falls quickly after the first
few. A rule like "after k lessons of the same kind on the same concept with no newly solved task, stop or change the lesson
kind" is directly implementable; k should be set from her own take-rate table, not borrowed from students. This matches the
pre-test's advice that examples alone and more budget both stall, and to try worked intermediate steps instead.

### 3d. Learning-curve analysis: when the "concept" is wrong

Learning Factors Analysis and the DataShop work (Cen, Koedinger, Junker 2006; Koedinger, McLaughlin, Stamper, EDM 2012;
Stamper and Koedinger, AIED 2011) diagnose a knowledge component whose error rate does not fall with practice as
mislabeled, and improve the model by splitting it (for example, planning steps against execution steps in geometry; from
the search summary, not read in full).

**For REI**: if a taught concept never appears in the programs of newly solved tasks, or appears only in some
sub-family, the concept as taught is the wrong unit; split it (inference). This gives a second "did not take" signal
besides "no new solves": **the concept entered the library but her search never uses it**, which is cheap to count.

### 3e. Help seeking (Aleven and colleagues)

Aleven et al.'s help-seeking model in the Geometry Cognitive Tutor prescribes: try a step when familiar with it; ask when
unfamiliar or after an error; read help rather than click to the answer. Roll, Aleven, McLaren, Koedinger (Learning and
Instruction 2011, [ERIC](https://eric.ed.gov/?id=EJ908875)): the Help Tutor improved help-seeking behavior in 2 studies
(58 and 67 students), and improved help-seeking transferred to learning new content the following month. The abstract does
not state a gain in geometry learning during the intervention.

**For REI**: two of the model's errors map onto her: **help abuse** (asking before a real attempt; for REI, asking before
her search has spent its budget or tried her library) and **help avoidance** (never asking on a cluster that keeps
failing). The model gives the rules, not the evidence that following them improves learning, so it is a design check
rather than a mechanism.

---

## 4. What this suggests for REI, ranked

These are proposals, not results. Each should first be scored offline against the per-task oracle labels (which concept
opens which failed task), using only what REI could see at ask time.

1. **Rank failures by expected opened tasks per lesson, from her own take-rate table.** Priority of a cluster =
   (number of currently failed tasks in it) × (take rate for that concept family and lesson kind, starting from a prior)
   ÷ (lesson cost). Use PLR's rank transform and staleness (`level_sampler.py:278, 295-299`, README temperature 0.1,
   staleness 0.1) and an ALP-GMM-style random share (`alp_gmm.py:65`, 20 %) so that clusters with a bad early record are
   re-asked. EDEN's LOOK-VALUE 2 already found that a success count needs a rare re-check, or it never revisits a kind
   (99.5 % of seeds without, HANDOFF); the same failure will happen here.
2. **"Did it take" as three counts after every lesson**: (a) the lesson's own examples now solved with the new entry,
   (b) triggering failures now solved *with the entry in the program* (BKT-style learn event per lesson kind), (c)
   previously solved tasks that changed or got slower (interposition). A lesson took if (b) > 0 and (c) = 0.
   "Entered the library but never used" is a separate no-take signal (3d).
3. **Stop rule (wheel-spinning)**: after k same-kind lessons on a concept with no (b), switch lesson kind (worked
   intermediate steps) and then stop asking about that cluster until staleness brings it back.
4. **Separate ambiguity from absence before asking** with committee disagreement among near-miss programs
   (`disagreement.py:32-45` vote entropy): many fitting candidates that disagree on new inputs, ask for an example (or
   just try more held-out checks); no candidate fitting the examples, ask for a lesson. Whether this discriminates the 27 %
   that a concept does not open is the first thing to measure; the profiler's negative result says not to assume it.
5. **Describing the missing concept without naming it**: the request can carry what REI does know: the failing examples,
   the part of the output her best near-miss gets wrong (residual), and the near-misses' disagreement inputs. This is the
   program-synthesis version of a student showing their work; no source above tests it for concepts.

## 5. Lines that turned out useless, and why

- **ALP-GMM's GMM and MAGELLAN's learned competence predictor**: need a continuous task space or a predictor that
  generalizes across goals; REI's visible features did not predict concept need (profiler). Keep only LP per cluster.
- **Learning progress from repeated practice in general**: a deterministic learner re-attempting a task with the same
  library learns nothing new; LP only exists across library versions. All LP methods above assume stochastic repeated
  episodes.
- **PAIRED, robust PLR, environment generators**: need an adversary or task generator; REI does not generate tasks for
  the teacher.
- **Single-model uncertainty sampling** (least confidence, margin, entropy): needs calibrated output probabilities, which
  an enumerator does not have.
- **DKT and the BKT HMM itself**: built for many noisy learners; REI is one deterministic learner. Only the per-resource
  learn-rate bookkeeping is useful.
- **Teacher-side machine teaching algorithms** (optimal witness sets, optimal curricula): useful to the lesson author, not
  to REI's decision to ask. The interposition phenomenon is the exception.
- **Help Tutor evidence**: improves help-seeking behavior; no direct domain-learning gain stated in the abstract, so it
  supports the rules (no asking before trying, no never-asking) but not their value.

## Sources

Code (pinned commits in the table above):
[teachDeepRL alp_gmm.py](https://github.com/flowersteam/teachDeepRL/blob/747cda2b903f57859e64e1c9225afcfa1bf07bbd/teachDRL/teachers/algos/alp_gmm.py),
[level-replay level_sampler.py](https://github.com/facebookresearch/level-replay/blob/ccecf452ee3342217ece964aaf10c2831625f9b3/level_replay/level_sampler.py),
[MAGELLAN goal_sampler.py](https://github.com/flowersteam/MAGELLAN/blob/37fda3efbe429520f21af7a489841aa72bcd98cb/magellan/goal_sampler.py),
[OMNI train.py](https://github.com/jennyzzt/omni/blob/f1e7a921c6b13eb64cf6588dbb53a6d0b0da898f/train.py),
[OMNI env_tr_omni.py](https://github.com/jennyzzt/omni/blob/f1e7a921c6b13eb64cf6588dbb53a6d0b0da898f/envs/env_tr_omni.py),
[modAL disagreement.py](https://github.com/modAL-python/modAL/blob/bba6f6fd00dbb862b1e09259b78caf6cffa2e755/modAL/disagreement.py),
[modAL uncertainty.py](https://github.com/modAL-python/modAL/blob/bba6f6fd00dbb862b1e09259b78caf6cffa2e755/modAL/uncertainty.py),
[pyBKT predict_onestep.py](https://github.com/CAHLR/pyBKT/blob/4906ea66cc5af74eebb633bf08c36f70da36f9cd/source-py/pyBKT/fit/predict_onestep.py).

Papers: [ALP-GMM](https://arxiv.org/abs/1910.07224), [PLR](https://arxiv.org/abs/2010.03934),
[MAGELLAN](https://arxiv.org/abs/2502.07709), [OMNI](https://arxiv.org/abs/2306.01711),
[SampleSy/EpsSy](https://dl.acm.org/doi/10.1145/3385412.3386025), [teaching size](https://doi.org/10.1007/s10994-019-05821-2),
[interposition](https://doi.org/10.1007/978-3-030-86486-6_43), [Pardos et al.](https://eric.ed.gov/?id=EJ954186),
[How deep is KT](https://arxiv.org/abs/1604.02416), [wheel-spinning](https://link.springer.com/chapter/10.1007/978-3-642-39112-5_44),
[Help Tutor](https://eric.ed.gov/?id=EJ908875).
