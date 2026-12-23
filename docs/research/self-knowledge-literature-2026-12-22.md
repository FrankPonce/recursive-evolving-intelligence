# Self-knowledge of a changing learner: literature review for SELF-1

2026-12-22. Web only. No code was run on project data. "Read in part" means I opened the paper and read main sections; where marked (T), a tool extracted the answers from the full page and I did not read every passage myself. No paper was read in full, end to end.

## 1. Verdict on novelty

**The separate ideas are not new. The combination appears open.** Confidence: high for the first statement, moderate for the second. The search was wide but not systematic, and a missing search hit is not proof of absence.

Already done:

- **The outside observer as control.** Memory research did this in 1986. Group item difficulty predicted a person's later performance better than the person's own feeling of knowing (mean gamma +.38 against +.28). Among items of similar difficulty the order reversed (+.34 against +.08) [1]. That second analysis is the ancestor of the idea "credit only what is not task difficulty."
- **Self against another model trained on the same data,** and **changing the model, then checking whether its self-prediction moves** [2].
- **Near-identical siblings as the control,** including models that differ only in random seed. Result: no self-advantage [3].
- **Scoring only where two models disagree.** A self-advantage appears for facts but not for math [4].
- **Adding knowledge, then testing self-report** [5]. **Sequential checkpoints whose self-ratings are compared** [6].
- **Predicting which individual tasks flip between two versions of a model** [7]. This is close to our main measure, though it is not framed as self-knowledge.
- **A symbolic learner with a stored library, an explicit model of its own competence, and deletion of library items.** Case-based reasoning did this in 1995 [8] and later predicted the benefit of cases not yet acquired [9]. This is the nearest ancestor in kind of system. A Cambridge reader may know it, and the brief does not mention it.

What I did not find: one study that (a) forks a persistent learner by controlled teaching, removal and restoration, (b) scores predicted against actual per-task differences between forks, (c) includes success, cost and which knowledge is missing, and (d) uses observers matched for information and compute. I also found no program-synthesis system with library learning that forecasts its own success this way.

**Safe claim:** "a controlled test, with ground truth, of whether a learner's competence estimates follow changes in its own knowledge." **Unsafe claims:** first test of self-knowledge; first use of forks; first outside-observer control; introspection.

### The strongest finding against the design

**Beating a task-only observer does not show self-knowledge.** It shows that the predictor uses state. REI is fully inspectable, so an outsider who reads the library can run the same small model and get the same answer. Recent work asks for more than the brief does: an advantage over a third party with equal or lower compute [10], and evidence that success does not come from cues available without internal access. Even privileged access is argued to be insufficient for introspection in the strong sense [11].

Two honest ways out: call the result *state-tracking competence estimation*, or add the matched observers in section 4 and claim only what survives them. I recommend the first as the headline and the second as a test.

## 2. Closest works

| # | Work | What they did | How SELF-1 differs | Read |
|---|---|---|---|---|
| 1 | Nelson, Leonesio, Landwehr, Narens 1986, [A comparison of three predictors](https://sites.socsci.uci.edu/~lnarens/1986/NelsonLeonesioLandwehrNarens_JEP-LMC1_1986.pdf) | 168 students; own feeling of knowing against group feeling of knowing and group difficulty | Same control logic. They did not change what each person knew | In part |
| 2 | Binder et al. 2024, [Looking Inward](https://arxiv.org/abs/2410.13787) | Self-prediction beat cross-prediction (Llama 70B: 48.5% against 31.8%). After further tuning, GPT-4o matched its new behavior 35.4% and its old behavior 21.7%. No advantage on some tasks; failure on long outputs | They predict properties of behavior, not competence; no removal or restoration; the changed model is compared with its own past, not with an observer of the change | In part |
| 3 | Song, Hu, Mahowald 2025, [Language Models Fail to Introspect](https://arxiv.org/abs/2503.07513) | 21 models; asks whether self-prediction exceeds what model similarity predicts; seed variants included | Their sibling control is stricter than ours. No controlled teaching | In part |
| 4 | Ashuach et al. 2026, [Masked by Consensus](https://arxiv.org/abs/2604.12373) | Probes on own against other models' states. No reliable gap overall; a gap on disagreements for facts, none for math | Different models, not forks; correlational. The null on reasoning-like tasks is a warning for us | In part (T) |
| 5 | Park et al. 2026, [Fine-Tuning Language Models to Know What They Know](https://arxiv.org/abs/2602.02605) | Taught fictional facts: accuracy 1.45% to 51.64%, but self-report sensitivity stayed flat (0.23 to 0.20) until separate metacognitive training raised it to 0.65 | Closest "add knowledge" test. One small model; no per-item fork contrast; no removal | In part (T) |
| 6 | Vaugrante, Weckauff, Hagendorff 2026, [Emergently Misaligned Models Show Behavioral Self-Awareness](https://arxiv.org/abs/2602.14777) | Base, misaligned, realigned; self-rated harm moved in the right direction in 35 of 36 transitions | Closest "change and restore" design, but one global trait, not per-task competence | In part (T) |
| 7 | Sheng, Lu 2026, [No Universal Signal Predicts Sample-Level LLM Regression](https://arxiv.org/abs/2608.13607) | Predicts tasks solved by the old version and lost by the new one; no signal wins everywhere | Uncontrolled version updates; losses only; no knowledge intervention | In part (T) |
| 8 | Smyth, Keane 1995, [Remembering to Forget](https://www.ijcai.org/Proceedings/95-1/Papers/050.pdf) | A competence model guides deletion. Competence stayed at 100%, against 80% and 86% under utility and random deletion | The model manages the library; it is not scored as a per-task forecast against observers. One small domain | In part |
| 12 | Yang et al. 2026, [Capability Self-Assessment](https://arxiv.org/abs/2606.00251) | Trains a solve-or-delegate choice, re-measures ability afterward, uses an independent model as a difficulty control | Ability is held constant on purpose; the authors say the aggregate swap test does not establish query-level specificity | In part (T) |
| 13 | Blandfort, Pawar 2026, [Strangers to Themselves](https://arxiv.org/abs/2609.09899) | Average behavior of other models predicts a model (+0.53) better than its own self-report (+0.04) or item-informed self-prediction (+0.24) | Behavior rates, not forks. Best published list of controls | In part (T) |

Other relevant work:

- Atkinson, Plunkett, Bau 2026, [Identifying Introspection From the Inside](https://arxiv.org/abs/2610.07186) (read in part). Two checkpoints of one run perform similarly (0.82 and 0.92), but accurate self-report appears late (0.25 against 0.83). Knowledge and self-knowledge can separate.
- Xiao et al. 2025, [Generalized Correctness Models](https://arxiv.org/abs/2509.24988) (in part, T). Little or no privileged knowledge of own correctness; history across models was the better source.
- Barkan, Black, Sourbut 2025, [Do LLMs Know What They Are Capable Of?](https://arxiv.org/abs/2512.24661) (in part, T). Some models gained profit after feedback mainly by accepting fewer tasks, not by telling good tasks from bad.
- Wang 2026, [Mirror](https://arxiv.org/abs/2604.19809) (in part, T). Showing models their own scores did not reduce confident failures (0.600 to 0.605); an outside routing rule did (0.143).
- Gu et al. 2026, [Unlearners Can Lie](https://arxiv.org/abs/2605.08765) (in part, T). After unlearning, stated ignorance is unreliable. The comparison is with the original model, not with one never taught.
- Fan et al. 2025, [Meta-Cognitive Knowledge Editing](https://arxiv.org/abs/2509.05714) (search excerpt only). A benchmark for awareness of edits in multimodal models. Check before claiming anything about editing.
- Welfare and consciousness: Perez and Long 2023, [Evaluating AI Systems for Moral Status Using Self-Reports](https://arxiv.org/abs/2311.08576) (search excerpt only) proposes training on checkable self-questions, and warns that training can change what is measured.
- Sandbagging: I found work on hidden abilities and how to elicit them, such as [password-locked models](https://arxiv.org/abs/2405.19550) (excerpt only), but no test of a model forecasting its own loss of an ability.

## 3. The neighboring fields

**Metacognition measures.** Nelson and Narens (1990) separate monitoring from control; the brief's questions 1 and 3 match that split (original not opened). Meta-d' asks how well confidence separates right from wrong answers, given task performance. Rahnev 2025 ([Nature Communications](https://www.nature.com/articles/s41467-025-56117-0); I read the abstract and parts of the author's 2024 manuscript) tested 17 measures: none is perfect, many depend strongly on task performance, split-half reliability needs roughly 100 trials or more, and test-retest reliability is often low. This matters here because forks differ in performance by design, so a raw AUC can move without any change in self-knowledge. Meta-d' also assumes a signal-detection model that does not naturally describe a deterministic searcher. Do not make it the main measure.

**Metareasoning.** Russell and Wefald (1991; seen only through later papers) value a computation by the improvement in the final decision minus its cost. [Hay et al. 2012](https://arxiv.org/abs/1408.2048) (excerpt only) is cited for the known weakness of one-step estimates: they can stop too early when several steps are needed together. "More budget" and "a lesson" are both of that kind.

**Performance prediction and deferral. Who conditions on the agent's changing state?**

| Family | Conditions on own changing state? |
|---|---|
| [SATzilla](https://arxiv.org/abs/1111.2249), [runtime prediction (Hutter et al.)](https://arxiv.org/abs/1211.0906) (excerpts) | Task features, and algorithm settings in the second; solvers do not learn |
| Online algorithm selection (Degroote slides, excerpt) | The predictor updates; the solvers are fixed |
| [Practice Makes Perfect](https://arxiv.org/abs/2402.15025) (excerpt) | Yes: success rate per skill over time, plus a forecast after practice; the skill set is fixed |
| [Parameter-based value functions](https://arxiv.org/abs/2006.09226) (excerpt) | Yes, directly on policy weights, but as a separate critic |
| [Deferral under expert drift](https://arxiv.org/abs/2611.26440) (in part, T) | Yes, through recent hits and misses; in simulation, skill depends on time and not on the case |
| Case-base competence [8, 9] | Yes, on library content |

So "a predictor that conditions on a changing agent" is also not new.

**Learning progress.** Oudeyer, Kaplan and Hafner 2007, Schmidhuber's compression progress, and [Baranes and Oudeyer 2013](http://www.pyoudeyer.com/RAS-SAGG-RIAC-2012.pdf) set the base (excerpts only). The nearest recent work is Gaven et al. 2025, [MAGELLAN](https://arxiv.org/abs/2502.07709) (in part, T), with Colas and Oudeyer among the authors. It learns competence per goal and takes the absolute difference between current and older **estimator** weights. That is a difference between two versions of the predictor, not a check against forked learners. Documented failures:

- Comparing with only the nearest old score reports false progress on tasks not visited recently ([Self-Paced ALP](https://arxiv.org/abs/2306.05769), excerpt).
- Counting gains alone hides forgetting ([Minecraft curriculum](https://arxiv.org/abs/2106.14876), excerpt).
- My inference, not a cited result: absolute progress computed from few trials is pushed upward by noise.

People also underpredict how much future study will change them ([Kornell and Bjork 2009](https://bjorklab.psych.ucla.edu/wp-content/uploads/sites/13/2016/07/Kornell_Bjork_2009_JEP-G.pdf), excerpt), so "would a lesson help?" should be scored separately from "can I do this now?"

## 4. Concrete changes to the design

**A. Fix the main measure first.** Scoring only tasks where forks differ has two defects.

1. *A constant can win.* The brief reports 28 lost and 5 gained for TAUGHT. A predictor that always says "BASE is better" gets 28 of 33 (85%) with no knowledge of any task. Beating 85% at one-sided p < .05 on 33 tasks takes 32 or 33 correct. Against a coin flip it would take only 22, which would be a false success.
2. *Selecting on the outcome hides false alarms.* A predictor that forecasts change everywhere pays nothing.

Replace it with the **predicted difference between forks against the actual difference, over all tasks**: squared error of the difference as the primary score, and direction on differing tasks as secondary. The add-on must beat a baseline of *task plus fork average*. Only the task-by-fork interaction deserves credit. This is the same problem as predicting individual treatment effects; that field has calibration and discrimination methods and known criticisms of matched-pair scores ([Hoogland et al. 2024](https://arxiv.org/abs/2209.06101), excerpt only).

**B. Add observers.** Keep base rate and task only, then add:

- task plus fork average;
- **informed outsider:** the task plus the list of lessons taught, with no access to the library;
- **history outsider:** the task plus past outcomes of that fork;
- **swapped state:** the self-model given the other fork's state. Accuracy must fall, and predictions should move toward the other fork's outcomes;
- **cheap probe:** run the solver for a small share of the budget and extrapolate, charged at the same cost.

If the informed outsider ties the self-model, REI's internal state adds nothing beyond her syllabus. Report that as the result.

**C. Separate acquisition from teaching.** Lessons can fail to be acquired. Tasks whose lesson was taught but not acquired are the sharpest test: the informed outsider expects success, while a real self-model should not. This may be the design's best original contribution, because inspection supplies the truth.

**D. Balance the forks.** Teach half the skills to fork A and the other half to fork B, then reverse the assignment. This removes most of the fork-average advantage and makes gains and losses similar in number. Use many small forks instead of one pair: the fork and the skill family, not only the task, are units of replication. Hold out whole skill families and whole forks when training predictors.

**E. Measure flips that have nothing to do with knowledge.** An irrelevant lesson can reorder search and flip outcomes. Report the flip rate under a placebo lesson as the floor. Published work compares such flips with sampling noise (4.5% observed against 5.4% expected in [12]). Exact replays may be possible here, which would be a real advantage, but replay is not a substitute for a placebo.

**F. Make restoration exact, and keep "removed" apart from "hidden."** Restoring a checkpoint should return both outcomes and predictions to their earlier values. If all state is an input, this is close to a software check, not evidence of self-knowledge. Test instead for stale records: remove a skill but leave the success history intact. A predictor living on its past record will stay confident.

**G. Scores.** Primary: Brier score of the difference. Also report calibration, ranking within each fork, log error of cost with capped runs treated as censored, and false movement on tasks that did not change. For "which knowledge is missing," compare with single-item ablation, and note where two skills are needed together, since single ablations miss that.

**H. Decision test.** Fix the number of attempts, or draw the full curve of solved tasks against work, so that merely attempting less cannot look like better judgment [Barkan et al.]. Include an oracle to show the possible gain. Charge the predictor's own cost. State in advance that better prediction may not improve decisions, as Mirror found.

**I. Stop rule for the offline pre-test.** Existing saved arms can estimate flip rates and test the pipeline. If the 28 and 5 split is typical, they cannot support the main claim. ASK-RETRY's budget arms change resources, not knowledge, and should not be pooled with knowledge forks.

**J. Wording.** Avoid "knows herself," "introspection" and "privileged access" in results. Put the case-based reasoning ancestry and the 1986 study in the first page of related work.

## 5. What supports the design

- Exact state, removal and restoration are hard to obtain in large models. The unlearning study above has no never-taught reference model; SELF-1 can have one.
- Predicting does not have to change the solver. In language models, training self-prediction can move the target [13].
- A negative result would be informative: Park et al. and Atkinson et al. both show ability arriving without matching self-report.

## 6. Not verified

- Smyth and McKenna 1998, the formal competence model for case bases: original not found. A correlation near 0.9 with measured competence is only my recollection. Do not cite it.
- Vesonder and Voss 1985, and Jameson et al. 1993, on learners against observers: known only through later papers. Worth obtaining, since they are the classic learner-observer studies.
- [9] Leake and Wilson 2011, [How Many Cases Do You Need?](https://homes.luddy.indiana.edu/leake/papers/p-11-03.pdf): introduction and methods read, results not checked. The year is inferred from the file name.
- [10] Song, Lederman, Hu, Mahowald 2025, [Privileged Self-Access Matters](https://arxiv.org/abs/2508.14802): introduction read. [11] Singh, Linzen, Ravfogel 2026, [Can LLMs Introspect? A Reality Check](https://arxiv.org/abs/2605.26242): read in part.
- Most 2026 items are recent; several are preprints without confirmed peer review.
- Items marked (T) should be checked in the original before any number enters the proposal.
