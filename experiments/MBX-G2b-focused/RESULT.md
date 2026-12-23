# MBX-G2b focused comparison (2026-12-19; DEVELOPMENT, synthetic world v2 only)

**What this is.** This is the bounded comparison Astra's third Gate 2 review asked for (items 1-5). It involves no REI
solver, no sealed or spent material, and no claim about REI's reasoning. The synthetic world tests mechanisms; it is
not the research objective. Earlier results (`experiments/MBX-G2-diagnostics`) are preserved unchanged.

**Design** (`run.py`):
- **Arms:** M0-RAW, M3-RAW, M3-ADV, M3-CTR (contrastive plasticity, development-only), dense-CTR, kNN and LinUCB, with
  matched ε = 0.2 exploration and identical feedback.
- **Equal tuning budget:** 4 configurations per arm × 2 tuning seeds. The prior weight α ∈ {1, 4} crosses an
  arm-specific knob: η ∈ {0.05, 0.2} for the learners, k ∈ {1, 5} for kNN, the bonus ∈ {0.1, 1} for LinUCB. The
  chosen configuration has the lowest greedy regret on a separate tuning evaluation set; ties go to less work.
- **Evaluation of the chosen configurations:**
  - 5 fresh seeds per real-feedback scenario: online stationary; matched delay (real outcomes in blocks of 50,
    unpermuted); reversal; context rule;
  - 3 seeds per action-independent null: constant positive, constant negative, online randomized, block permutation;
  - stationary jobs also evaluate unseen-structure memories and six candidate-pool perturbations of 48 tasks.
- **Scale:** 280 jobs plus a 40-job LinUCB re-run (below), 5 local workers. Times are indicative only.
- **Files:** raw records in `results/tune.jsonl`, `results/eval.jsonl`, `results/chosen.json`; tables in
  `results/summary.md`.

**Correction during the run (LinUCB).** In exams, the LinUCB baseline at first kept its upper-confidence bonus. That
bonus is exploration, and exams are greedy. It drove LinUCB toward unfamiliar candidates when the pool grew (regret
0.51 under `grow`). The bonus is now off in exams (`baselines/linucb.py`; test `LinUCBExamTest`), and LinUCB was
re-tuned and re-evaluated. Its original rows are kept in `results/linucb_bonus_in_exam.jsonl`, with the matching
summary in `results/summary_linucb_bonus_in_exam.md`.

ACT's reference point: greedy 1/6, regret 0.51.

## 1. Stationary real feedback (online; mean of 5 seeds)

| arm (chosen config) | greedy | regret | noprior | noprior after 100 events | unseen greedy | utility updates | work k-units / decision |
|---|---|---|---|---|---|---|---|
| M0-RAW (α 4, η 0.2) | 0.86 | 0.074 | 0.93 | 0.80 | 0.81 | 300 | 227 |
| **M3-RAW** (α 4, η 0.2) | 0.91 | 0.040 | 0.94 | 0.83 | 0.95 | 300 | 245 |
| M3-ADV (α 4, η 0.2) | 0.78 | 0.120 | 0.80 | 0.82 | 0.82 | 300 | 245 |
| M3-CTR (α 4, η 0.2) | 0.48 | 0.293 | 0.44 | 0.33 | 0.45 | 64 | 245 |
| dense-CTR (α 4, η 0.05) | 0.37 | 0.386 | 0.57 | 0.36 | 0.36 | 64 | 30 |
| kNN (α 4, k 5) | 0.93 | 0.044 | 0.93 | 0.88 | 0.88 | 300 | 217 |
| **LinUCB** (α 4, bonus 1) | **0.99** | **0.004** | **1.00** | **0.92** | **0.97** | 300 | 531 |

- **Decision quality:** LinUCB is best, by a clear margin. M3-RAW and kNN are level within seed noise (sd 0.06-0.08);
  M0-RAW is lower.
- **Sample efficiency** (no-prior accuracy after 100 events): LinUCB 0.92 ≈ kNN 0.88 > M3 0.83 ≈ M0 0.80.
- **Generalization to unseen structure:** LinUCB 0.97 ≈ M3-RAW 0.95 > kNN 0.88 > M0 0.81.
- **Deployment cost** (work per decision): LinUCB is 2.2× M3. M3, M0 and kNN are similar. The dense learner is cheap.
- **Difficulty** (`results/summary.md` §7): on the hardest type (drop, P(success | useful) 0.45), M3-RAW reaches only
  0.68 ± 0.34, against kNN's 0.95 and LinUCB's 0.99. M3's mean readout learns least on the least informative type.

## 2. Matched-delay control

Feeding real outcomes after each block of 50 decisions, as the permutation null does, learns as well as online
feedback for every arm. For example: M3-RAW greedy 0.90 delayed vs 0.91 online; LinUCB 0.98 vs 0.99; M3-ADV 0.89 vs
0.78. So the permutation null's chance-level results reflect the absence of information, not the delay. The null is
valid, but it is not the only reference (§5).

## 3. Rule changes

| arm | reversal: greedy | context: greedy | context: noprior, regime 0 | regime 1 (rule differs) |
|---|---|---|---|---|
| M0-RAW | 0.62 | 0.73 | 0.91 | 0.78 |
| M3-RAW | 0.49 | 0.79 | 0.87 | 0.68 |
| M3-ADV | 0.56 | 0.78 | 0.87 | 0.74 |
| M3-CTR | 0.29 | 0.41 | 0.46 | 0.37 |
| dense-CTR | 0.28 | 0.29 | 0.50 | 0.31 |
| kNN | **0.73** | **0.88** | 0.90 | **0.86** |
| LinUCB | 0.70 | 0.77 | 0.88 | 0.68 |

- **Rapid adaptation favors kNN.** It is best after reversal and on the context rule, as in the original MBX
  benchmark. M3-RAW adapts *worst* among the delta learners after reversal (0.49). Its sharper, more stable codes keep
  the old association, and a single timescale at η 0.2 does not unlearn it within 150 events.
- **Context dependence under M3's centering.** In the regime where the rule differs, M3-RAW's learned ranking falls to
  0.68, against M0's 0.78 and kNN's 0.86. It stays far above chance, but centering removes the explicit task and
  context features, and the relational features carry only part of the context. This is the loss Astra anticipated.
  An explicit task-action interaction ablation is justified (§6).

## 4. Candidate-pool stability (48 tasks; same trained learner; `results/summary.md` §5)

| perturbation | M3-RAW: regret / same greedy / code overlap of the same memory | M0-RAW: regret / same greedy | kNN: regret / same greedy | LinUCB: regret / same greedy |
|---|---|---|---|---|
| none (stationary) | 0.040 | 0.074 | 0.044 | 0.004 |
| add irrelevant | 0.059 / 0.92 / 0.86 | 0.095 / 0.94 | 0.085 / 0.91 | 0.032 / 0.94 |
| remove unrelated | 0.054 / 0.96 / 0.84 | 0.071 / 0.95 | 0.041 / 0.97 | 0.005 / 1.00 |
| near-duplicate of the useful memory | 0.027 / 0.70 / 0.89 | 0.046 / 0.64 | 0.022 / 0.46 | 0.005 / 0.41 |
| reorder | 0.037 / 0.94 / 0.97 | 0.061 / 0.83 | 0.060 / 0.93 | 0.002 / 0.99 |
| shrink to 4 eligible | 0.026 / 0.92 / 0.76 | 0.046 / 0.90 | 0.032 / 0.95 | 0.006 / 1.00 |
| grow by 3 | 0.066 / 0.88 / 0.82 | 0.115 / 0.85 | 0.159 / 0.81 | 0.057 / 0.90 |

- **M3's codes depend on the pool as expected.** The same memory keeps 76-97 % of its cells across pools (M0: 99 %),
  and its predictions move more (mean |Δq| 0.01-0.06 vs M0's ≤ 0.01).
- **M3's decisions and regret stay stable.** Regret stays at 0.026-0.066 against 0.040 unperturbed, and M3 has lower
  regret than M0 under every perturbation.
- **Near-duplicates** change choices for every arm, but harmlessly: the duplicate is equally useful, so regret is low.
- **kNN is the most fragile when the pool grows** (regret 0.159).

## 5. Action-independent feedback: visitation and reward-sign bias (3 seeds each)

No-prior accuracy for the planted memory (chance 0.167):

| arm | REAL | constant + | constant − | online randomized | permutation |
|---|---|---|---|---|---|
| M0-RAW | 0.93 | 0.28 | 0.15 | 0.34 | 0.10 |
| M3-RAW | 0.94 | 0.18 | 0.18 | 0.31 | 0.25 |
| M3-ADV | 0.80 | 0.23 | 0.21 | 0.13 | 0.13 |
| M3-CTR | 0.44 | 0.08 | 0.07 | 0.31 | 0.38 |
| dense-CTR | 0.57 | 0.08 | 0.27 | 0.39 | 0.24 |
| kNN | 0.93 | **0.17 (exact ties)** | **0.17** | 0.20 | 0.15 |
| LinUCB | 1.00 | 0.26 | 0.09 | 0.17 | 0.19 |

- **The visitation × reward-sign artifact depends on the estimator.**
  - kNN is immune by construction: every prediction is a mean of observed targets, so constant rewards give exact
    ties.
  - M0's mean readout shows the sign-dependent drift most strongly (0.28 vs 0.15).
  - M3's centering largely removes the constant-reward asymmetry (0.18 / 0.18).
  - LinUCB's greedy mean also drifts with the reward sign (0.26 vs 0.09). Ridge regression on a constant target leans
    toward frequently seen feature directions; the exam bonus had masked this.
- **Contrastive plasticity behaves as derived under constant rewards.** No preference for the planted memory forms
  (0.08 / 0.07). But its operator preferences are noisy under every feedback type (win-rate spread 0.79-0.89,
  `results/summary.md` §6), because few large updates produce a random walk. Under the online randomized and
  permutation nulls its no-prior accuracy is 0.31 and 0.38, with large seed spread. Elimination of information-free
  preferences cannot be claimed from 3 seeds.
- **Separating utility from visitation and difficulty.** In every arm, real feedback's advantage over the nulls is
  large. Each estimator's information-free bias is now measured separately (constant, randomized, permutation), and
  difficulty is reported per task type (§1).

## 6. Conclusions (development; nothing frozen; nothing claimed about REI)

1. **No arm is superior across the board on this world.** Per the review's rule, the baselines' strengths are kept as
   findings:
   - **LinUCB** is the strongest stationary learner and generalizes well, at 2.2× the work;
   - **kNN** adapts fastest and handles the context rule best;
   - **M3-RAW** is competitive (level with kNN on stationary decisions, close to LinUCB on unseen structure), stable
     under pool changes, and cheaper than LinUCB. But it adapts slowly after reversal and loses some context
     dependence.

   If real material showed the same pattern, A1's parsimony rule would favor LinUCB or kNN over MBX.
2. **Contrastive plasticity** removes the constant-reward bias it was designed to remove. It is not competitive at this
   budget: it learns from about 20 % of decisions (64 vs 300 updates), and its rankings are noisy. The dense
   contrastive learner behaves similarly, so the limit is the rule's sample efficiency, not the sparse encoding. Worth
   revisiting with more exploration or longer trajectories, or with a separately derived policy-aware estimator.
3. **ADV does not beat RAW here** (online 0.78 vs 0.91; delayed 0.89 vs 0.90).
4. **Next mechanism work** (later, each after individual contributions are established on real material):
   - an M3 + explicit task-action interaction ablation for context dependence;
   - a fast episodic (kNN-like) compartment cooperating with a slow sparse one, for adaptation. kNN's advantage there
     is a reason to combine mechanisms, not to hide the baseline.
5. **Synthetic work stops here** until A0 and S0 (on the shared harness, after Gate 0) measure real headroom. If A0
   shows insufficient activation headroom, S0 and acquisition take priority over rescuing A1 by tuning.
