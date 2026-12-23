# G. New (2025-2026) mushroom-body work on reward learning, reversal, navigation and connectome models

Scope: seven assigned papers plus a short sweep (3 web queries) for 2025-2026 work the list missed. Full text was read
for every assigned paper except where noted; for papers with code I record the repository but did not run anything.
Tags: [paper] = stated in the paper; [code] = read in the repository; [inference] = my judgment.

Prior picture being tested: MB route models lose on accuracy to perfect memory and Infomax and are slower; capacity
around 350 views; MB reward models fit fly data but had never been compared with standard RL or bandit baselines at
equal budget; no energy measured at equal accuracy.

Headline: the sweep found the first direct comparison of an MB learning rule with tabular Q-learning and a delta rule
(Zudov 2026, Research Square, item 8). The MB rule ties on an easy two-armed bandit and loses on four arms, large mazes
and tic-tac-toe. MB-PAC (item 1) is the only reversal paper, and it compares only against deep actor-critic and neural
agents, not tabular/RW/bandit learners. It reports early reversal gains followed by later deficits. No paper measures
energy at equal accuracy.

---

## 1. Zhou and Liu, "Mushroom-body-inspired sparse local readouts support rapid reassociation in odor-guided reinforcement learning"

- **Venue/review:** Scientific Reports, Article in Press, accepted 16 Nov 2026, published 2 Dec 2026. Peer reviewed.
  The text reads as heavily revised after review: the abstract and discussion hedge almost every claim [paper].
- **Model:** a slow A2C actor-critic (two 256-unit ReLU layers) plus a fast pathway: 128 PN to 2048 KC fixed random
  projection (fan-in 7, top 5% = 102 KCs, L1-normalized). Its KC-to-action weights are written locally by an
  eligibility trace times a clipped one-step TD error from the slow critic. Weights are retained with decay rho and
  clipped to [-1, 1]. Fast output is added to the slow logits [paper].
- **Tasks and sizes [paper]:**
  - Four-odor reversal: one-hot cues, 16 decisions/episode, 3 phases of 1,200 episodes each (A, full reversal B,
    half reversal C), 10 seeds.
  - Continuous-odor stress reversal: 16 to 512 odors, 128-d input (each odor activates 20% of dims), noise, mixtures,
    concentration jitter. Half the valences reverse every ceil(12n/24)-ish episodes (every 64 episodes at n=128).
    30 seeds.
  - Stochastic-reward reversal: 128 odors, one reversal, 512 post-switch episodes, reward-flip probability 0-25%
    with expected reward preserved, 30 seeds.
  - Navigation: 9x9 grid or 7x7x7 cube, two odor sources, valence reversal or source relocation. 7,680 (2D) or
    10,240 (3D) training transitions; 16-20 post-switch evaluation episodes; 10 seeds.
  - Electronic-nose drift calibration: UCI gas drift dataset, 4 target batches, 1/3/5 labels per gas.
- **Switch boundaries are given to the model:** programmed switches clear the fast weights and eligibility. Unknown
  change points are explicitly untested [paper]. [inference] This is a large advantage. A reset-on-known-switch
  trick would also help any baseline, but the baselines here do not get it (the slow actor-critic has no
  resettable fast state).
- **Baselines [paper]:** Slow actor-critic (three ReLU layers, more gradient-trained parameters than MB-PAC's slow
  path); Dense KC (no top-k); No dopamine-inspired plasticity (fast write off). For navigation only: Feedforward,
  stateful LSTM, and episodic key-value memory (capacity 256/128, k=8 nearest). **No tabular Q-learning, no
  Rescorla-Wagner or delta rule, no two-learning-rate learner, no bandit algorithm (UCB, Thompson, LinUCB), no
  sliding-window or change-detection learner.**
- **Tuning [paper]:** External navigation agents had learning rates selected on disjoint validation seeds. MB-PAC
  kept its fixed rate. The paper does not state that the reversal baselines were tuned per task. MB-PAC's many
  constants (eta, rho, s_A, w_max, alpha, gating coefficients) were fixed with no reported sweep. Parameter counts
  "differ across these comparisons" (stated). Compute was not equalized or reported.
- **Results (accuracy / reassociation) [paper]:**
  - Four-odor: MB-PAC gains 3.2-3.5 accuracy points over the first 300 episodes after full reversal (Holm-supported).
    Over the remaining 900 it is clearly worse: 0.697 vs 0.839 for the slow actor-critic. Whole Phase B: 0.643 vs
    0.741. It also had the lowest mean at the end of Phase C. **Net: an early gain followed by a larger later loss.**
  - Continuous stress: the slow actor-critic is better at 16 and 32 odors (by 3.27 and 3.66 return units, supported).
    There is no supported difference at 64-512 odors. MB-PAC beats its own ablations at all loads.
  - Stochastic reward: MB-PAC beats the slow actor-critic at all five non-zero flip rates (+17 to +32 cumulative
    reward over 512 episodes, Holm-supported). There is no difference at zero noise.
  - Navigation: the original "wins" came with unequal teaching access. MB-PAC alone received ground-truth
    target-action and cue-valence labels. In the fair A/B re-run, no MB-PAC advantage passed correction, and
    Feedforward beat MB-PAC on relocation (by 1.5-1.6 successes in the first five episodes).
  - E-nose: Macro-F1 0.811, second of seven behind a fine-tuned MLP (-0.019). Corrected tests across 4 batches
    distinguish nothing.
- **Memory/energy:** not measured.
- **Code:** github.com/junyizhou15/mb-pac-public (MIT, CPU-only, figure-organized) [code: README read only]. Run
  data are on Zenodo, restricted during review.
- **Judgment: weak-to-moderate as evidence for an MB advantage. Strong as evidence that the advantage is narrow.**
  The authors' own statistics show early-window gains offset by later costs. The one clean win (stochastic reward vs
  a deep actor-critic without a fast learner) is against a weak comparator for this question. [inference] A tabular
  or per-odor delta-rule learner with a well-chosen learning rate, given the same known switch reset, would very
  likely relearn 128 discrete odors within a few exposures each. The paper does not test this. It does **not** close
  the "no standard RL baseline at equal budget" gap.

## 2. Asis, "Specific, cumulative and reversible odour learning in a whole-brain connectome model of Drosophila" (arXiv 2611.09930)

- **Venue/review:** arXiv preprint, single independent author, not peer reviewed [paper].
- **Model:** FlyWire v783 whole-brain LIF (139,248 neurons, Shiu et al. parameters, synapse floor 5). Only the
  18,674 KC-to-MBON synapses are plastic. Two rules: depression-only (dopamine x KC rate) with recovery lambda=0.01,
  and a timing rule (dopamine before odor potentiates). Authored components include negated AL local neuron weights,
  PN-to-KC gain x8, and punishment injected by driving 12 PPL1 DANs at 100 Hz [paper].
- **Tasks/sizes:** 3 odors (single glomerulus channels DC2, D, DA1), 30 training trials. **5 "seeds" that are noise
  replicates of one brain** [paper]. Closed-loop NeuroMechFly v2 relearning test with 4 cycles.
- **Baselines:** none against other learners. Controls are lesion (rule off), shuffled KC, and reversed pairing
  [paper].
- **Results [paper]:**
  - Specific learning: the paired-odor avoidance index rose by 11.05 +/- 0.20 Hz vs 1.43 (unpaired) and 0.56
    (never paired).
  - A second odor was learned at 85.5% of naive strength. The first memory kept 88%.
  - The timing rule unlearned and relearned in 4/4 cycles; the depression-only rule got stuck after one.
  - Aversive learning only: reward could not be tested because sugar input does not recruit PAM DANs at this floor.
  - Results are sensitive to the floor: at floor 1 the shifts are 2.1-2.7x larger and the effect moves to the
    other MBON class.
  - eta was not swept. Only the relearning test was preregistered.
- **Code:** github.com/AllMites/neuroplasticfly v0.1 (MIT). The closed-loop relearning pipeline is not released, so
  the reversal result cannot be checked [paper].
- **Judgment: weak** for any engineering claim (n=1 brain, 3 odors, no baselines). Useful as an honest
  biology/feasibility demonstration. Its main lesson matches the earlier picture: reversal needs a potentiation or
  recovery term, because depression alone gets stuck.

## 3. Staples, "Insect-inspired modular architectures as inductive biases for reinforcement learning" (arXiv 2604.22081)

- **Venue/review:** arXiv preprint, single author, about 4 pages, not reviewed.
- **Task:** 2D continuous predator/food/obstacle navigation, 10-d observation, 2-d action, PPO, 75 updates x 16
  environments x 256 steps (about 307k steps), 6 seeds [paper].
- **Model:** modular policy with a ring-initialized heading RNN, an MB-like TopK-32-of-512 sparse memory, a GRU
  command center, 4 local controllers and a softmax arbiter. 476k parameters vs MLP 438k and GRU 464k (matched)
  [paper].
- **Results:** final return -2,799 +/- 964 (modular) vs -3,778 +/- 628 (GRU) vs -4,728 +/- 773 (MLP) [paper].
  [inference] With 6 seeds and these spreads, modular vs GRU is not clearly separated. No test is reported, no
  learning-rate tuning per architecture, no ablation of the MB memory, and no reward/reversal component.
- **Code:** none found.
- **Judgment: weak.** It does not bear on MB reward learning: the "MB" is a TopK layer inside a PPO network trained
  end to end.

## 4. Gattaux, Serres, Ruffier, Wystrach, "Visual Homing in Outdoor Robots Using Mushroom Body Circuits and Learning Walks" (arXiv 2507.09725)

- **Venue/review:** arXiv 2025, conference-format paper (venue not stated in the text I read).
- **Task:** visual homing on a 25 cm car robot (Raspberry Pi 4) [paper].
  - Input: 32x32 Sobel-filtered fisheye thumbnails (750 PN).
  - MB: 5,000 KC with 1% kWTA, and 5 binary MBONs (left/right x 2 hemispheres plus a nest MBON).
  - Learning: depression from 1 to 0 on novel views, labeled by the sign of path integration (GPS-RTK) [paper].
- **Sizes:** simulation used 673 positions x 36 headings = 24,228 images. Outdoors, learning walks stored
  1,234 + 1,401 views (Exp 1) and 740 views (Exp 2); 12 release points, up to 12-18 m [paper].
- **Baselines:** none. There is no perfect-memory, snapshot, Infomax or non-MB comparison [paper].
- **Results:** simulated angular error 19.8 +/- 21.4 deg at N=5,000 (9 Hz), improving to 10.0 +/- 10.2 deg at
  N=50,000 (1.7 Hz). Outdoors, all trials returned to and searched near the nest (mean search distance
  2.4 +/- 1.8 m). Memory footprint under 9 kB [paper].
- **Memory/energy:** about 9 kB weights and 8 Hz on a Pi 4. Power was not measured [paper].
- **Code:** not given in the text read; a demonstration video exists.
- **Judgment: weak-moderate** as a feasibility demonstration (real outdoor robot, small memory). **No accuracy
  comparison**, so it does not change "MB loses to perfect memory". Note: about 2,600 views were stored without
  reported saturation, but only as binary familiarity over left/right banks. That is not a capacity test.

## 5. Lu and Webb, "Insect-inspired Visual Point-goal Navigation" (arXiv 2601.16806 v4, July 2026)

- **Venue/review:** arXiv preprint (v4), not stated as published.
- **Task:** Habitat point-goal navigation, Gibson 4+ scenes, 100 episodes; also iGibson. Integrated MB+CX model:
  - The CX steers to the goal using odometry (path integration).
  - The MB learns repulsive views before collisions and attractive views after escapes, with STM/ITM/LTM
    consolidation.
  - About 64,000 learnable parameters, no pretraining. Online learning of at most about 500 frames in the first
    trial; up to 20 trials per episode [paper].
- **Baselines [paper]:** seven published models (DD-PPO end-to-end RL, VO+RL, SLAM), with **numbers copied from the
  literature** under different conditions:
  - Their model receives collision signals and exact odometry at test time; V1/V2 had noisy vision and no test-time
    odometry.
  - Their model gets multiple trials per episode.
  - Ablations: A1 odometry only; A2 odometry plus collision reflex (no vision, no learning).
- **Results [paper]:** first-trial SR 0.84, SPL 0.48. It beats or matches S1, S2, V1 and E1 and loses to V2, E2 and E3
  (the near-perfect DD-PPO agents). **The non-learning ablation A2 is already "comparable to S2, V1, E1"**. MB learning
  adds +0.18 SR over A2 and less than 0.01 SPL on first trials. Repeated trials improve SPL. The "OL" condition
  cherry-picks the best checkpoint (stated by the authors).
- **Memory/compute:** 64k parameters vs millions for the deep models. Compute is described qualitatively; no
  energy figures.
- **Judgment: moderate** for "cheap and competitive with mid-tier deep baselines on Habitat". **Weak** for "the MB is
  what makes it work": most of the success comes from odometry plus a collision reflex, and the comparisons use
  mismatched information and literature numbers.

## 6. "Learning by forgetting: A computational model of insect brain" (bioRxiv 2026.04.21.719789 v1)

- **Venue/review:** bioRxiv preprint, not reviewed.
- **Model:** MBON alpha'3 novelty compartment as a budgeted kernel perceptron (budget B=20 kernels). Three pruning
  rules: oldest-under-threshold, Forgetron (weight shrinkage, phi about 0.64-0.77), and Forgetron+LRU. No reward
  signal [paper].
- **Task:** synthetic stream from a 40-state Markov chain of Gaussian clusters, 2,000 samples, 9 switching rates.
  Metric: cumulative mistakes [paper].
- **Baselines:** only its own variants (with and without shrinkage). LRU beats Forgetron in 57-94% of 550 paired
  trials, depending on switch rate [paper]. There is no nearest-neighbor, sliding-window or online-kNN baseline at
  equal budget.
- **Judgment: weak.** It restates known budgeted-perceptron theory (Dekel et al. Forgetron) with an MB label. It
  supports "bounded memory plus a forgetting rate has an optimum" only on synthetic data.

## 7. Hines, Nordstrom, Barron, "A neuromorphic model of the insect visual system for natural image processing" (arXiv 2602.06405)

- **Venue/review:** arXiv preprint.
- **Model:** an insect-optic-lobe-like front end producing a sparse 1,024-d "KC" code (adaptive kWTA). Trained
  self-supervised (NT-Xent) on Tiny ImageNet for 20 epochs; ANN and SNN versions [paper].
- **Tasks:** 17-category flower set (linear probe about 76.6% after 3 epochs vs about 40% raw), and a simple outdoor
  localization task (Recall@K) [paper].
- **Baselines:** raw pixels and SAD on downsampled images. It reports about a 10% recall gain over SAD [paper]. There
  is no standard contrastive CNN, no NetVLAD or other place-recognition method, and no random-projection-plus-kWTA
  control.
- **Code:** github.com/AdamDHines/ApiaViz [paper].
- **Judgment: weak** for MB claims. There is no MB learning; it is a sparse visual encoder beating a pixel baseline.

---

## Sweep: substantive 2025-2026 items missed by the list

### 8. Zudov, "What a Drosophila mushroom-body connectome model can and cannot learn in a simulator: a benchmark against Q-learning and small neural networks" (Research Square preprint rs-11933368, posted 2 Dec 2026)

**This is the closest thing yet to the equal-budget baseline comparison that was missing.**
- **Venue/review:** preprint, not reviewed. Single author, unusually careful about stating its own limits [paper].
- **System:** the open-source FlyWire MB simulator (6,289 neurons; github.com/onnxaa/fly-brain at commit
  0ef5d84), mode "mb", hops=1. Inputs go to 685 ALPN slots (302 live). Code is the top 5% of KCs. Output is mean
  approach-MBON minus mean avoid-MBON. Native DAN-gated KC-to-MBON update with binary reward/punish gates and no
  eligibility trace [paper].
- **Baselines (same observations and training examples, hyperparameters tuned on disjoint seeds 1000-1004) [paper]:**
  - Bandit: sample-average Q-learning, and a delta rule with lr 0.1.
  - Mazes: tabular Q-learning (alpha 0.1, gamma 0.95), and a DQN-style MLP.
  - Tic-tac-toe: tabular afterstate Q, and an MLP.
  - Number comparison and addition: logistic/LMS, and an MLP.
  - It also includes ridge readouts on the frozen KC code and a degree-preserving shuffled ALPN-to-KC wiring
    (3 shuffles).
  - Mismatches are stated explicitly: baselines received numeric shaped reward and the MB received binary
    feedback; a binary-feedback rerun of the baselines was added.
- **Results [paper]:**
  - **Two-armed bandit** (0.3/0.7, 300 trials, epsilon 0.1, forced floor of 10 pulls): cumulative pseudo-regret 9.44
    for both the connectome and Q-learning, 9.44 for the tuned delta rule (tie). Below 8 forced pulls the
    connectome is worse.
  - **Four-armed bandit:** regret 55-89 (close arms) and 24-58 (spread arms) for the connectome vs 16-26 and 14-31 for
    Q-learning. The connectome is worse in all 12 paired comparisons per grouping (CI excludes zero in 8-10 of 12).
    It picked the best arm in the last 50 trials in 0.03-0.21 of seeds vs 0.83 for Q-learning.
  - **Mazes:** within 0.02 of Q-learning at 72 states. At 113 states it is 0.08-0.26 below. At 316 states it collapses
    (error gate minus binary Q-learning = -0.96).
  - **Tic-tac-toe:** clearly worse (paired -0.10 to -0.40). Against a minimax opponent it draws 0.008 of games vs
    0.79-0.95 for Q-learning and the MLP.
  - **Number comparison** (knob coding): close to the MLP.
  - **Addition:** a ridge readout on the same KC code reaches 0.995 (one digit) vs much lower native-rule accuracy.
    Fitted readouts "consistently outperformed native plasticity".
  - **Real vs shuffled wiring:** advantage is task-dependent and not consistent.
- **No reversal/nonstationary task** was run (the bandit is stationary; "reversed" means arm order only) [paper].
- **Memory/energy:** not measured.
- **Code/data:** github.com/Nnnnest/my_fly_experiment, tag v2.3-release (MIT). Zenodo 10.5281/zenodo.23492904 (code)
  and 10.5281/zenodo.23501883 (8,075 run records) [paper].
- **Judgment: moderate** (tuned baselines, disjoint tuning seeds, 10 seeds, paired CIs, public run records; but one
  simulator configuration, toy tasks, unreviewed). **Direction: the native MB rule is at best equal to trivial
  learners on easy tasks and worse as tasks grow.** The representation (KC code) carries more information than the
  native rule extracts.

### 9. Hetlearn: "Small circuit principles for learning in large worlds" (bioRxiv 2025.11.13.688216 v2; eLife reviewed preprint 112618, Oct 2026)

- **Review:** eLife assessment rates it "important" but the evidence "incomplete". Reviewers ask for the
  hyperparameter space to be bounded and the biology justified [paper].
- **Idea:** an MB-inspired ensemble of 3 delta-rule sub-learners with different fixed learning rates, weighted by
  recent error, plus fast/slow engrams with competition. This is close to the "two-learning-rate delta rule" baseline
  we care about, framed as the MB mechanism [paper].
- **Baselines:** an augmented Kalman filter (autocovariance least squares) and the Piray-Daw particle-filter
  volatility learner. Hetlearn has lower mean-squared prediction error for the first 100-500 trials and beats the
  Piray learner overall with 3 vs 10 sub-learners [paper]. I did not find a comparison against the best single
  fixed learning rate [inference: not verified in full text].
- **Judgment: moderate** for "multi-timescale delta rules beat Bayesian volatility learners in low-data,
  model-misspecified regimes". This is a property of the learning-rate ensemble, not of sparse KC coding.
  [inference] It strengthens the case that the useful MB "reward" ingredient is cheap multi-timescale delta learning,
  which is itself a standard baseline.

### 10. de Croon group, "Efficient robot navigation inspired by honeybee learning flights" (Nature 653, 1039-1046, May 2026)

- **Review:** peer reviewed (Nature).
- **Method:** a 42.3 kB attention network trained during a learning flight to map omnidirectional images to path
  integration home vectors (not an MB). It cancels path integration drift on a small drone [paper].
- **Baselines:** single snapshot; "perfect memory" (147 stored views, k=3 best matches). Bee-Nav is "substantially
  more efficient and more accurate" than both. **An MB-inspired approach was also compared and did not reach Bee-Nav's
  performance** (Supplementary Section 12; numbers not read) [paper].
- **Results:** 100% homing within the learned area across 800 simulated runs in 10 forests, generalizing to about
  2.5x the learned radius. Real drone: 48/48 flights within 0.5 m indoors, and 100% success for 30-110 m outdoor
  flights [paper].
- **Judgment: strong (peer reviewed, real robot, baselines)**. For our question it is **negative for MB**: in the
  best-evidenced 2026 insect-navigation system, a tiny trained regressor beats both perfect memory and an MB model.

### Also seen, not analyzed in depth
- Gattaux et al., Nature Communications 2025, "Route-centric ant-inspired memories enable panoramic route-following
  in a car-like robot". This was likely covered by the earlier route review (the "robot study"); not re-read.
- FlyPrompt (ICLR 2026, arXiv 2602.01976) and arXiv 2502.01427 (fly olfactory circuit in continual learning): these
  cover continual classification and belong with the novelty/continual file (B), not reward/navigation.
- arXiv 2609.29126, an MB-habituation scheduler for automated security testing: reward-free novelty counters. Not
  read beyond the abstract.

---

## Summary by question

- **Accuracy:** No new paper shows an MB model beating a strong, tuned non-MB baseline at equal information.
  - Zudov: MB ties trivial learners on easy tasks and loses on harder ones.
  - MB-PAC: loses to the slow actor-critic on low-load and late-window accuracy.
  - Bee-Nav (Nature): the MB approach loses to a 42 kB regressor, which also beats perfect memory.
  - Lu and Webb: competitive with mid-tier Habitat models, but mostly through odometry plus a reflex.
- **Fast reassociation / no forgetting:**
  - MB-PAC shows a real but small early-window reversal gain (+3 points) that turns into a deficit, given known switch
    boundaries.
  - MB-PAC is robust to reward noise vs a deep actor-critic.
  - Asis shows specific, mostly non-interfering second-odor learning (88% retention) and timing-rule relearning in one
    simulated brain.
  - None of these compares against a delta rule or Q-learning with reset or two learning rates.
  - Hetlearn suggests the multi-timescale delta rule is the active ingredient.
- **Memory/energy:** footprints only (about 9 kB MB homing, 64k parameters for point-goal, 42.3 kB for Bee-Nav). **No
  energy-at-equal-accuracy measurement anywhere.**

## Does this change the picture?

| Paper | Evidence | Changes the "truly effective / not effective / unproven" picture? |
|---|---|---|
| 1. MB-PAC (Sci Rep 2026) | weak-moderate (reviewed, honest stats, but no tabular/RW/bandit baselines, known switches, unequal navigation labels) | **No upgrade.** MB fast readouts for reversal stay **unproven** against standard RL. Adds a documented early-gain/late-cost trade-off and a win over deep actor-critic under reward noise. |
| 2. Asis connectome (arXiv) | weak (n=1 brain, 3 odors, no baselines) | No. Biology feasibility only; confirms that reversal needs a potentiation or recovery term. |
| 3. Staples modular RL (arXiv) | weak | No. Not an MB reward test; 6 seeds, overlapping spreads. |
| 4. Gattaux homing robot (arXiv 2025) | weak-moderate (real robot, no baselines) | No change to accuracy. Adds a feasibility point: about 9 kB memory, 8 Hz on a Pi 4. Still unproven vs perfect memory or snapshot. |
| 5. Lu and Webb point-goal (arXiv) | moderate for cheapness, weak for MB attribution | Slight. "Cheap and mid-tier competitive" is supported, but the MB adds +0.18 SR over a non-learning reflex and about 0 SPL on first trials. MB contribution unproven. |
| 6. Learning by forgetting (bioRxiv) | weak | No. Synthetic, own variants only. |
| 7. Neuromorphic vision (arXiv) | weak | No. Beats only SAD on pixels; no MB learning. |
| 8. Zudov benchmark (Research Square) | moderate | **Yes, toward "not effective" for the native MB learning rule.** It is the first tuned, equal-observation comparison with Q-learning and a delta rule: tie on an easy 2-armed bandit, worse on 4 arms, large mazes and tic-tac-toe. A ridge readout on the KC code beats the native rule. Reversal is still untested. |
| 9. Hetlearn (eLife RP, "incomplete") | moderate | Shifts credit: the effective "MB" reward ingredient looks like a multi-timescale delta-rule ensemble, which is a standard cheap baseline rather than sparse expansion. |
| 10. Bee-Nav (Nature 2026) | strong | **Yes, toward "not effective" for MB navigation memory:** an MB-inspired method underperforms a 42 kB trained regressor that also beats perfect memory. |

Net: the gap "no MB reward model compared with standard RL baselines at equal budget" is now **partly closed, and
the answer is unfavorable** (Zudov, stationary tasks). The specific gap for **reversal/changing reward against
Q-learning, Rescorla-Wagner, a two-rate delta rule, or Thompson/UCB at equal budget remains open**. MB-PAC does not
fill it. Energy at equal accuracy remains unmeasured everywhere.
