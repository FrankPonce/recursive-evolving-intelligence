# C. Mushroom-body models: route following, changing reward, neuromorphic hardware

Research note, 2026-12-22. Scope: where computational models of the insect mushroom body (MB) actually beat
something, on (1) visual route following by familiarity, (2) associative learning with delayed or changing reward,
(3) neuromorphic and low-power implementations. Skeptical reading; exact conditions over headlines.

Tags: **[code]** = I read it in the source file (file:line@commit; line numbers marked "~" are approximate because the
web reader counted them); **[paper]** = stated in the paper (I read the paper text or abstract, not reproduced it);
**[inference]** = my own reading. Nothing was downloaded, installed or run. Quotes are avoided; all wording is mine.

Method limits, stated up front:
- Several full texts were blocked (Nature, eNeuro, eLife HTML, PMC bot check, Science Robotics PDF over 10 MB).
  Where that happened I used the bioRxiv version, Europe PMC full-text XML, or the abstract, and say so.
- The Ardin et al. 2016 code is a Dryad tarball (MB_ant.tar.gz, 17.9 MB) and the Zhu et al. 2023 SpiNNaker code is a
  Zenodo zip (MB-spinnaker-main.zip, 9.9 kB). Both need a download to read, so **I did not read them**.
- No paper I found compares an MB model against LinUCB, Thompson sampling or UCB. Searched three ways; none surfaced.

---

## Part 1. Visual route following by familiarity

### 1.1 Baddeley, Graham, Husbands, Philippides 2012 (PLoS Comput Biol 8:e1002336), Infomax familiarity

Not an MB model; it is the reference "familiarity" baseline that later MB papers compare against.

- Task [paper]: simulated ant world of black triangular tussocks seen as silhouettes against the sky, plus 50 distant
  trees for a panorama; tussock densities 0.05 and 0.75 per m^2. Agent scans, steps 10 cm toward the most familiar
  direction, with Gaussian heading noise.
- Input [paper]: downsampled panorama; the image-difference comparison uses 90 x 17 = 1530 pixels.
- Learner [paper]: two-layer Infomax net, novelty units = number of inputs (they note about 200 also works), natural
  gradient, learning rate 0.01, **one pass**: each view seen once in order, then discarded.
- Training [paper]: about 12 m routes with 520 views including the learning walk; multi-route test with three 10 m
  routes. Perfect-memory routes had 700-980 views (figure caption says views every 1 cm, text says every 4 cm:
  internal inconsistency in the paper).
- Baseline [paper]: Perfect Memory (store every view, sum-squared pixel difference, full 360 degree scan). 8 of 9
  returns succeeded; the one failure was aliasing near a dominant tussock.
- Results [paper]: Infomax succeeded on all three training routes after one run (authors partly credit luck); in the
  dense world one run gave 1 of 4 successful returns, two runs 4/4, four runs 3/4, eight runs 4/4. With three routes,
  route 3 returns were pulled onto route 2.
- Memory claim [paper]: Infomax memory size is fixed by the weight matrix, while stored-view methods grow with route
  length. [inference] This is the only real "win" over Perfect Memory here: constant memory. Accuracy is not better;
  in clutter it is worse and needs repetitions.
- Code [code]: the Brains-on-Board C++ implementation (not the original MATLAB) is in
  `bob_robotics/include/navigation/infomax.h@8f20a38`: weight update in `trainUY()` ~L156-160; familiarity is the sum
  of absolute net outputs in `test()` ~L96-99; hidden units default to the number of pixels ~L81; per-test cost is one
  (hidden x pixels) matrix-vector product ~L204-207. `DefaultLearningRate` is 0.97 ~L56, far from the paper's 0.01.
  [inference] Possibly a different scaling of the update; I did not trace it, so treat it as an open discrepancy.

### 1.2 Ardin, Peng, Mangan, Lagogiannis, Webb 2016 (PLoS Comput Biol 12:e1004683), spiking MB route memory

- Task [paper]: simulated *Cataglyphis velox* field site rebuilt from mapped tussocks (about 2 per m^2), flat ground,
  uniform sky. 15 routes of about 8 m; about 80 training views per route (one every 10 cm).
- Input [paper]: 19 x 74 view inverted, CLAHE-equalized, downsampled to **10 x 36 = 360 pixels**, normalized.
- MB [paper]: 360 visual PNs -> **20,000 KCs**, each KC samples 10 random PNs; about 1 % (about 200) KCs active per
  image; a single output neuron (EN). Learning is one-shot anti-Hebbian STDP gated by a global reward: one pairing
  drives the active KCs' weights to near zero. Familiar = few or no EN spikes.
- Metric [paper]: errors per route, counted each time the agent strays more than 20 cm (then reset to the route).
- Results [paper], mean errors per ~8 m route (SD): random 18.7 (3.6), **Perfect Memory 1.1 (0.9)**, **Infomax 1.5
  (0.8)**, **MB 2.6 (1.5)**. Bayes factor 28:1 that MB differs from Perfect Memory; 2.8:1 that Infomax beats MB.
- Capacity [paper]: analytic estimate about 375 random patterns at N = 20,000, p = 0.01 for a 1/100 error rate;
  spiking simulation over 350 patterns. They map this to roughly 37.5 m of route at 10 cm spacing. With 1,200 real
  route images stored, stored views still gave about zero EN spikes on average, but responses were noisy.
- Cost claim [paper]: MB uses at least 5 times fewer weights than Infomax (20,000 KC->EN plastic weights plus fixed
  sparse PN->KC wiring vs 360 x 360 dense) and only the immediate output, no per-direction comparison against all
  stored views as Perfect Memory needs. No energy, time or byte figures.
- **Equal-budget check [inference]:** the comparison is not budget-matched. Perfect Memory gets unbounded storage
  (80 views x 360 px x 15 routes = 432,000 values), Infomax 129,600 weights, MB 20,000 plastic binary-ish weights plus
  200,000 fixed connections. Nobody ran Perfect Memory or Infomax at MB's byte budget, nor an MB with more KCs. The
  honest reading: MB is **worse in accuracy** (about 2.4 times the errors of Perfect Memory) and **cheaper in
  plastic memory**, with no measured runtime or energy.
- Code: Dryad doi:10.5061/dryad.pf66v, single tarball. **Not read.** A third-party Python re-implementation by
  Gkanias exists: `evgkanias/compmodels@20dbdd6` `agent/mb.py`. [code] The agent scans 61 directions over -60..+60
  degrees (~L149-151) and turns toward the argmin of EN output plus a small turning bias (~L172-176); training replays
  stored routes with `_net.update = True` (~L73). `img2pn()` (~L205) keeps channel index 0 of an RGB reshape while
  the reader described it as "green"; [inference] index 0 is red in RGB order, so either the comment/intent or the
  channel order differs. Minor, unverified.

### 1.3 Müller, Nawrot, Menzel, Landgraf 2018 (Biol Cybern 112:113-126), honeybee flight

Full text unreadable here (PDF compressed; Springer redirect); abstract only via Europe PMC.

- [paper] Ardin-style spiking MB moved to a flying-bee visual world; three environments of decreasing object density;
  added a context input (foraging vs homing) so the same views can map to different routes.
- [paper] Agents navigated without panoramic cues; context let them separate partly overlapping routes. Performance
  **dropped in visually rich worlds** (overlapping KC codes) and in very sparse worlds, where long features like
  roads and field edges misled them. Authors call it sufficient for simple route following only.
- No baseline other than variants of itself is visible in what I could read. [inference] Counts as evidence of
  failure modes (aliasing in clutter), not of a win.

### 1.4 Le Möel & Wystrach 2020 (PLoS Comput Biol, e1007631), opponent familiarity

- Task [paper]: homing in two 3D reconstructions (Canberra *Myrmecia* habitat, about 65 m across; cluttered Seville
  *Cataglyphis* site). Input: blue channel, 72 x 27 px at 5 degrees per pixel. 20 cm steps.
- Memory [paper]: two banks. Attractive: 25 learning-walk views facing the nest (2 m spiral) plus route views.
  Repulsive: 25 views facing away. Drive = attractive familiarity minus repulsive familiarity.
- Result [paper]: attractive-only homing works only in a narrow parameter band and never from 16 m or more; opponent
  version homes from up to 16 m with a 2 m learning walk, tolerates +/-20 degree motor noise, 10 views per bank,
  10 degree pixels, and learning-view heading noise up to +/-90 degrees. It needs **one view per step, no scanning**.
- [paper] The MB is described conceptually (two MBONs of opposite valence); the simulations do not specify KC counts.
  [inference] From what I read, familiarity is computed as an image comparison against the banks, not a simulated
  KC layer, so this is a result about the **opponent readout**, which an MB could implement, not a test of MB coding.
- Baseline fairness [paper]: authors note the attractive-only baseline needed careful tuning; no Perfect Memory
  scanning baseline was run at equal cost. Success = ending within 1 m of the nest; medians over 10 agents, boxplots
  over 300 runs.

### 1.5 Sun, Yue, Mangan 2020 (eLife), Insect Navigation Toolkit (MB for visual homing)

- [code] `XuelongSun/InsectNavigationToolkitModelling@470c7d7` `source/insect_brain_model.py`:
  `MushroomBodyModel` L11-95; defaults `num_pn=81, num_kc=4000, num_en=1` (L13); KC output is a hard threshold, binary
  (L27); EN output is rectified KC x weight sum, weights initialized to ones (L57, L38); learning subtracts the rate
  from active KCs' weights, floored at 0 (L77-78).
- Paper/code discrepancies [code]: the class says 10 PNs per KC (L19, used by `generate_w_pn2kc` L43-48) but the
  constructor calls a module-level generator whose per-PN fan-out is 10-20 (L37); the docstring table (L69-74) lists
  a weight increase the code never applies; `num_stimuli = 80` (L20) vs `num_pn = 81`.
- [code] `source/visual_homing.py@470c7d7`: the MB input is Zernike-moment amplitudes, not pixels (~L59-62; coefficient
  count formula ~L29-32); training truncates the stimulus to the coefficient count (~L38) but homing does not.
  Steering uses the **step-to-step change** in MB output (~L68), clipped to non-negative and capped at 3 (~L44).
- [inference] Feature cost is hidden: a rotation-invariant Zernike transform does much of the work before the MB.
  Any "MB homing works" claim from this code is a claim about Zernike features + a 4,000-KC novelty detector.

### 1.6 Zhu, Mangan, Webb 2020 (Living Machines, LNCS 12413) and 2023 (Science Robotics 8:eadg3679)

2020 preprint (bioRxiv 2020.10.27.356535), read [paper]:
- Input: DAVIS 346 event camera resampled to **16 x 10 px x 1 ms**, 210 PNs (as reported). 10,000 KCs, each wired to
  5-10 PNs, split in two lobes with all-to-all KC-KC axonal connections; one MBON; APL global inhibition.
- Learning: modified STDP strengthens **KC-KC inhibition** between KCs that fire close in time; the inhibition acts on
  the KC->MBON output, so a replayed sequence drives the MBON less (familiar).
- Data: one 4 m route in a 5 x 3 m arena, segments of 0.4-2 m, robot at 0.2 m/s.
- Results: learned vs unlearned segments separable at noise of 2 % or less, **not separable at 5 % or more**; a 2.0 m
  segment already made learned and novel hard to separate (capacity limit). Off-route displacements of 2-12 cm and
  rotations from 10 degrees raised novelty.
- Baselines: **none** (no SeqSLAM, no Perfect Memory, no MB without KC-KC).

2023 Science Robotics [paper, abstract and secondary sources only; the full text exceeded the reader's size limit]:
- Event camera on a ground robot, outdoor routes through vegetation; MB spiking network (MBSNN) with KC-KC sequence
  memory running on **SpiNNaker** in real time.
- Claim: more robust than **SeqSLAM** on repeated runs of the same route and routes with small lateral offsets.
- I could not read the AUC/precision numbers, how SeqSLAM was tuned or what input it got, or any power figure.
  [inference] "Real time on SpiNNaker" is a latency claim, not an energy claim; no SpiNNaker-vs-CPU energy number was
  visible to me. SeqSLAM is a 2012 hand-tuned baseline; no learned VPR (NetVLAD, etc.) baseline is mentioned.
- Code: Zenodo 10.5281/zenodo.8289547 (zip). Not read.

### 1.7 Knight et al. 2019 (ALife) and Husbands et al. 2021: Infomax on a robot

- [paper, secondary] All processing on an NVIDIA Jetson TX1; Infomax vs Perfect Memory from the bob_robotics
  library; Perfect Memory was faster; Infomax had lower median error in 3 of the test cases (could not read which).
  Later papers report both algorithms following the same 60 m outdoor route on board.
- Not an MB and not GeNN. [inference] The relevant lesson: the single-layer familiarity net was the deployable one;
  no claim of beating Perfect Memory in accuracy.
- [code] Perfect Memory baseline: `bob_robotics/include/navigation/perfect_memory.h@8f20a38`. Best match is the
  minimum over all snapshots (`std::min_element` ~L70-76; per-snapshot `minCoeff` ~L218); rotations are done in silico
  into a snapshots x rotations matrix (~L186-193, ~L245-260); cost about snapshots x rotations x pixels, parallel over
  snapshots with TBB (~L156-163). Variants exist for raw pixels and HOG features (`perfect_memory_store_raw.h`,
  `perfect_memory_store_hog.h`).

### 1.8 Jesusanmi, Amin, Domcsek, Knight, Philippides, Nowotny, Graham 2024 (Front Physiol 15:1379977)

The cleanest head-to-head with a spiking MB on a real robot. [paper] throughout.
- Input: 40 x 8 grayscale panorama (320 PNs, one per pixel). **20,000 KCs**, 1 MBON, 1 inhibitory feedback neuron;
  10 PNs per KC indoors (parameter search found 5 best). Simulated in PyGeNN on GPU.
- Simulation: 400 images on a 27 m woodland route (one per about 7 cm); best mean heading error 12 degrees; only about
  15 % of 9,720 parameter configurations reached 20 degrees or less (strong parameter sensitivity).
- Robot (Quanser Q-car, NVIDIA Jetson TX2, same 40 x 8 input and same driving speed for all), mean distance from
  route in m, 5 trials:

  | model | simple route 6.5 m | complex route 7.1 m |
  |---|---|---|
  | Perfect Memory | 0.115 +/- 0.057 | 0.239 +/- 0.04 |
  | Infomax | 0.112 +/- 0.083 | 0.27 +/- 0.037 |
  | spiking MB | 0.144 +/- 0.088 | 0.363 +/- 0.02 |

- MB ran **about 50 times slower** than Infomax and Perfect Memory on the Jetson; this lag caused overshoot and curvy
  paths. **No energy measured** despite low-energy framing. Over-training saturates KC->MBON weights so everything
  looks familiar. Parameters not optimized for the robot routes. No code repository given (dataset on figshare).
- [inference] On an ordinary GPU/CPU-class embedded board a spiking MB loses on accuracy and on speed to both
  standard familiarity baselines, at equal input resolution.

### 1.9 CNN / learned place recognition comparisons

- FlyNet + CANN, Chancán et al. 2020 (IEEE RA-L; arXiv 1910.06840) [paper]: a sparse random fly-hashing layer plus a
  1D continuous attractor network for temporal filtering. Day-to-night AUC 87 % vs Multi-Process Fusion 60 %,
  LoST-X 46 %, SeqSLAM 1 %; 1.5x to 310x faster than those. [inference] This is supervised place classification
  (a 1000-way readout per place is described in secondary text), not familiarity route following; most of the gain
  comes from the attractor's sequence filtering, and the NetVLAD comparison was at the single-frame level. Not a
  test of MB route memory.
- I found **no** study that runs an MB familiarity model against NetVLAD or another CNN VPR method in closed-loop route
  following at matched memory and compute.

---

## Part 2. Associative learning with delayed or changing reward

### 2.1 Bennett, Philippides, Nowotny 2021 (Nat Commun 12:2569), RPEs from MBON->DAN feedback

Full text blocked; read via bioRxiv 776401 (earlier version) and the code.

- [paper] Variants: VS (valence-specific DANs, bounded), VSlambda (adds constant potentiation lambda), VSu (unbounded),
  MV (mixed valence; needs connectivity not yet observed). DANs compute a reinforcement prediction error from
  reward minus MBON feedback, so the circuit implements a **delta rule (Rescorla-Wagner-type)**.
- Tasks [paper/code]: two-alternative and multi-armed forced choice with non-stationary reward schedules; behavioural
  fits to a fly dataset. Preprint: 439 experiments (235 controls, 204 interventions) from 14 studies; correlation of
  model vs measured effect size R = 0.65 (VSlambda) and 0.63 (MV).
- KC code [code] `BrainsOnBoard/paper_RPEs_in_drosophila_mb@7ec52af` `mb_mv_a.m`: **20 KCs for 2 cues** (~L21; 10 per
  cue), block-assigned, non-overlapping-by-construction within `sparseness = 1/no` (~L82, ~L100-104). Default 2 cues
  (~L19), period 100 (~L20).
- DANs [code] same file ~L168-169: positive DAN = rectified (KC->DAN input minus own-valence MBON plus opposite MBON
  plus reward); negative DAN mirrors it with the reward subtracted.
- Plasticity [code] ~L180-190: default rule 'eq8' raises approach weights by learning rate x KC activity x (DAN+ minus
  DAN-) and lowers avoidance weights symmetrically, clipped at 0; 'eq7' adds the constant lambda.
- Choice [code] ~L84-85, ~L143-160: softmax over (go minus nogo) with temperature 0.2 (beta 5).
- Schedules [code] `mb_reward_schedules.m@7ec52af`: 17 options, including reversal blocks (option 1), square-wave
  alternation (4), random walk (3), Ornstein-Uhlenbeck (9), changing variance (11), Bernoulli bandit after Real 1981
  (14), and **random reversals at exponential intervals** (16, ~L222). Options 12 and 13 have test or cue-2 lines
  commented out (~L180, ~L199).
- **Baselines [code+paper]: none.** No Q-learning, Rescorla-Wagner, TD, UCB or Thompson agent anywhere in the repo.
  The only comparator in the preprint is a "perfect plasticity" model that sets the chosen cue's value to the last
  reward; it only marginally loses to VSlambda/MV, and loses more under reward noise.
- Limits [paper]: one time point per trial, so no delays, no eligibility traces, no TD credit assignment; acquisition
  only (no consolidation); VSlambda needs a tuned lambda.
- [inference] With 10 KCs per cue and one-hot cue codes, the model is algebraically a two-channel delta rule with a
  softmax policy. It cannot be "better than Rescorla-Wagner" on a bandit; at best equivalent, plus the cost of the
  extra opponent channel. Its contribution is a **circuit mapping**, not a learning-performance win.

### 2.2 Springer & Nawrot 2021 (eNeuro 8:ENEURO.0549-20.2021), reward prediction and extinction

Full text blocked (403); abstract and dissertation listing only.
- [paper] Minimal **rate** model (not spiking) with MBON->DAN feedback implementing reward prediction. Shows a
  step-like value change after **one CS-US pairing** (single-trial learning). Extinction forms a separate
  reward-like trace in parallel to the aversive one, with slower dynamics; **extinction is never complete**; blocking
  all KCs prevents extinction learning. Reproduces published behavioural and imaging results.
- No standard-RL baseline reported in what I could read. [inference] The interesting property for engineering is
  "extinction as a new parallel trace, not erasure", which a plain delta rule does not do; but no test showed this
  helps on a task benchmark.

### 2.3 Jiang & Litwin-Kumar 2021 (PLoS Comput Biol, e1009205), meta-trained MB with heterogeneous DANs

- Architecture [paper]: 20 MBONs, 20 DANs, 60 feedback neurons, 200-dimensional KC input; KC->MBON dopamine-gated
  plasticity (time constant 5 s); readout of valence from MBONs. Recurrent weights trained by RMSprop (lr 0.001,
  batches of 30, 2000-5000 epochs) to stand in for evolution; then tested with only the plasticity rule active.
- [code] `alitwinkumar/jiang_litwin-kumar_mb_rnn@a16f86a` `definemodel.py`: KC active fraction 0.1, M = 20, D = 20,
  O = 60, S = 200, dt 0.5 s, trial 100 s (parameter block near the top; the reader would not give exact lines).
  `runmodel.py`: Euler update with relu(tanh(...)) per population; MBON input uses the plastic KC->MBON matrix when
  STDP is on; anti-Hebbian STDP clipped at a maximum, low-pass filtered; a squared-hinge cost keeps DAN baseline near
  its initial value. Consistent with the paper.
- Results [paper]: first-order conditioning error 0.0 with recurrence vs 0.42 without (p < 1e-8); without recurrence
  extinction and second-order conditioning fail; non-plastic (weights fixed after training) networks over-generalize
  as the number of odors grows; non-specific potentiation helps continual learning. Reversal tested only as
  generalization.
- Baselines are **ablations of itself**. No LSTM / generic RNN / Q-learning / bandit comparison, no parameter or
  compute counts. [inference] The defensible engineering claim: a fixed, meta-learned recurrent controller plus a
  fast local synaptic rule supports few-shot associative learning across many odors without gradient updates at test
  time. Whether that beats a same-size meta-trained LSTM is untested.

### 2.4 Eschbach et al. 2020 (Nat Neurosci 23:544-555), larval connectome feedback

- [paper, abstract and secondary only] EM reconstruction of the larval MB's modulatory input reveals multilayer
  recurrent feedback onto DANs; a model built on that wiring is used to argue the feedback motifs improve learning
  performance and flexibility. [inference, from memory, not verified here] The modeling used a trained recurrent
  network with ablations of feedback, in the Litwin-Kumar style. No standard-RL baseline that I could confirm.

### 2.5 Gkanias, McCurdy, Nitabach, Webb 2022 (eLife 11:e75611), incentive circuit

- Circuit [paper, Europe PMC XML]: 12 neurons: 6 MBONs (susceptible, restrained, long-term memory; one set per
  valence) and 6 DANs (discharging, charging, forgetting). Dopaminergic plasticity rule (DPR): weight change depends
  on the dopaminergic factor, KC activity and the weight's distance from a resting value, giving depression,
  potentiation, recovery and saturation. Paradigm: pre-training, 5 acquisition trials, 5 forgetting trials
  (extinction, unpaired or reversal); compared to GCaMP imaging of identified neurons (McCurdy data).
- Behaviour fit [paper]: against 92 experiments from Bennett et al., model vs fly effect sizes r = 0.76
  (p = 2.2e-18), vs 0.68 (VSlambda) and 0.65 (MV) for the Bennett models on the same set.
- [code] `InsectRobotics/IncentiveCircuit@1610c80` `src/incentive/models_base.py`: rule dispatch ~L292-300; DPR in
  `dopaminergic()` ~L424-450 (new w = w + eta x D x (KC + w - w_rest)); RPE alternative in
  `reward_prediction_error()` ~L384-421 (new w = w + eta x KC x (D - MBON + w_rest)); weights clipped to [0, 50] ~L303.
  Learning rate is not a free parameter: `eta_w = 1 / max(nb_timesteps - 1, 1)` ~L282 (0.5 with 3 steps per trial).
  **Default 10 KCs** (~L22); sparsity is top-k with tiny tie-breaking noise (~L239-240); PN->KC wiring is fixed
  contiguous blocks (~L89-94).
- Discrepancy [code]: default `nb_active_kcs` = 5 in the signature (~L24) while the docstring says 2.
- `src/incentive/circuit.py@1610c80`: sets 6 MBONs and 6 DANs, sugar/shock as 2 US dimensions, magnitudes 2.0.
- `examples/run_model_comparison.py@1610c80`: the only "comparison" is Pearson correlation of model neurons vs
  recorded neurons, against a random-pairing control (~L70-101), under the reversal protocol (~L41). **No standard RL
  baseline.**
- [inference] Multiple compartments with different effective rates (fast susceptible, slow consolidating LTM) give
  rapid acquisition plus resistance to overwriting, a plausible stability-plasticity mechanism. But with 10 KCs and
  hand-set weights it is a mechanism demonstration fit to fly data, not an evaluated learner.

### 2.6 Wei, Guo, Webb 2024 (PLoS Comput Biol 20:e1012086), gap-junction MB vs Q-learning

- [paper] Dynamic routing model: learned asymmetric conductances between one-hot state nodes; reward state grounded;
  current flow selects actions. Tasks: Taxi-v3 (500 states, 6 actions, modified to have **no step limit and only a
  final reward**), self-built Voronoi world (150 states, 5 actions), larval conditioning (qualitative).
- Results [paper]: Taxi, model about -5 reward and about 20 steps per episode after a few hundred episodes (about
  20,000 steps); Q-learning with 100,000-step cap oscillates near -40,000. Voronoi: model converges by about 250
  episodes; Q-learning near -2,000.
- Fairness [paper/inference]: Q-learning hyperparameters and tuning not reported in the visible text; a reviewer
  noted the model builds a transition model during exploration whereas Q-learning does not. [inference] This is a
  model-based planner vs model-free tabular Q under a deliberately sparse reward. The fair baselines would be
  Dyna-Q, prioritized sweeping, or BFS on the learned graph; none were run. One-hot states, no generalization.

### 2.7 Other

- A Research Square preprint (rs-11933368, about December 2026) benchmarks a FlyWire-connectome MB simulator against
  Q-learning and small neural nets; per its abstract it matches conventional methods only under favourable
  conditions, degrades with task complexity, and other readouts extract more than its own learning rule. Full text
  not readable here. [inference] Consistent with everything above.

**Bottom line for Part 2 [inference]:** I found no MB model evaluated against tuned Q-learning, TD, Rescorla-Wagner,
LinUCB or Thompson sampling on reversal or non-stationary bandits at equal budget. The MB reward models are circuit
implementations of delta-rule learning (Bennett), single-trial learning with parallel extinction traces (Springer,
Gkanias), or meta-learned controllers (Jiang). Their measured "wins" are fits to fly data and wins over their own
ablations.

---

## Part 3. Neuromorphic and low-power implementations

| work | hardware | MB content | measured | fair CPU baseline? |
|---|---|---|---|---|
| Diamond, Nowotny, Schmuker 2016 (Front Neurosci 9:491) [paper] | Spikey, SpiNNaker (SpiNN-3), GeNN on Titan Black GPU, CPU | antennal-lobe-style spiking classifier, plastic PN->AN WTA (not a KC layer) | MNIST subsets 2-10 digits; SpiNNaker about 4 W, GPU about 80 W, above a 51 W workstation baseline; workstation energy dominated SpiNNaker/Spikey totals | Partly: CPU ran the same spiking model; no non-spiking classifier; results trail SVMs and deep nets |
| Jesusanmi et al. 2024 [paper] | Jetson TX2 (PyGeNN on GPU in simulation) | 20,000-KC spiking MB | about 50x slower than Infomax/Perfect Memory; no energy | Yes for speed (same board), and MB lost |
| Zhu, Mangan, Webb 2023 [paper] | SpiNNaker | KC-KC sequence MB | real-time familiarity from events | Not visible to me; no energy figure found |
| GeNN `userproject/mnist_mb_classifier.py@2d0dbe6` [code] | GPU via GeNN | 784 PNs (~L37), 20,000 KCs (~L40), 10 MBONs (~L43), fan-in 20 with replacement (~L69, ~L224), one GGN inhibiting KCs (~L73, ~L241), supervised symmetric STDP on KC->MBON only (~L110), one pass, 20 ms per image (~L46) | No accuracy, speed or energy reported in the file | n/a |
| Nanami et al. 2024 (Front Neurosci) [paper, search summary] | Xilinx Artix-7 FPGA (and Virtex UltraScale+) | connectome-based AL+MB, PQN neurons, olfactory associative learning | Vivado-estimated about 0.36 W (Artix-7), about 4 W (Virtex); ASIC projected 14-20x better | Estimated power, not measured; no CPU energy comparison seen |
| Yanguas-Gil et al. 2019 (IEEE SCC) [paper, abstract/snippets] | Loihi, custom FPGA, memristor crossbar designs | MB-inspired context-dependent learning | FPGA online MNIST training under 20 s at about 1 W total; Loihi power only projected | No |
| Memristor design rules 2019 (APL Mater 7:091102) [paper] | simulated memristor crossbar for KC->output | 5,000-unit sparse expansion | simulation of device requirements | No physical chip |
| Loihi olfaction (Imam & Cleland 2020) | Loihi | olfactory **bulb**, not MB | not MB; excluded | n/a |

[inference] No MB implementation I found reports measured joules per inference or per learning event against a tuned
conventional algorithm on an ordinary CPU at equal accuracy. The one study that measured on the same embedded board
(Jesusanmi 2024) found the spiking MB 50x slower than the conventional familiarity methods. Diamond 2016 found host
communication and workstation overhead often cancel the neuromorphic chip's power advantage, and that a CPU is best
for small models.

---

## Closing table

| claim | verdict | exact conditions |
|---|---|---|
| MB familiarity follows learned routes in simulation | **Truly effective (with caveats)** | Ardin 2016: 360 px input, 20,000 KCs, one-shot learning, 15 routes of ~8 m; 2.6 errors per route vs 1.1 Perfect Memory, 1.5 Infomax. Works, but worse than both baselines [paper] |
| MB needs less plastic memory than stored views | **Effective, narrow** | 20,000 plastic weights vs storing every 360-px view; capacity ~350-375 random patterns before 1 % error [paper]. Not budget-matched against compressed Perfect Memory or small Infomax [inference] |
| MB beats Perfect Memory / Infomax in route accuracy | **Not effective** | Ardin 2016 sim and Jesusanmi 2024 robot (0.144 vs 0.112-0.115 m simple; 0.363 vs 0.239-0.27 m complex) [paper] |
| Spiking MB is faster or more efficient on ordinary hardware | **Not effective** | Jetson TX2, 40 x 8 input: about 50x slower than Infomax/Perfect Memory; no energy measured [paper] |
| Opponent (attractive minus repulsive) familiarity removes scanning | **Effective in simulation** | Le Möel & Wystrach 2020: homing from up to 16 m with 25+25 views, one view per step; tested as image-difference familiarity, not a simulated KC layer [paper/inference] |
| KC-KC sequence memory beats SeqSLAM | **Unproven** | Zhu 2023: outdoor event-camera routes, same route or small lateral offsets; numbers and SeqSLAM tuning unread by me; 2020 version tolerated only ~2 % noise and saturated by ~2 m [paper] |
| MB matches CNN/NetVLAD place recognition | **Unproven** | No closed-loop route comparison found; FlyNet+CANN's day-night AUC win is a supervised place classifier with attractor filtering [paper/inference] |
| Clutter and many overlapping routes | **Not effective** | Müller 2018 (rich worlds), Baddeley 2012 (dense world, route interference), Ardin noisy at 1,200 images [paper] |
| MB DAN feedback computes RPE / delta rule | **Effective as a circuit model** | Bennett 2021: fits fly behaviour R = 0.63-0.65 over 439 experiments; algorithmically a two-channel delta rule with 10 KCs per cue [paper/code] |
| MB reward models beat Q-learning / RW / TD / bandit algorithms on reversal or non-stationary tasks | **Unproven (never tested at equal budget)** | No repo I read contains any standard baseline (Bennett, Gkanias, Jiang) [code]; Wei 2024 beat only untuned model-free Q under step-limit-free sparse reward [paper] |
| Single-trial learning and incomplete extinction as a parallel trace | **Effective as mechanism** | Springer & Nawrot 2021 (rate model), Gkanias 2022 (12-neuron circuit, 10 KCs, r = 0.76 on 92 experiments) [paper/code]; no task-level benefit shown |
| Fast + slow compartments give stability-plasticity | **Unproven as engineering** | Gkanias 2022 LTM consolidation; Jiang 2021 continual learning helped by non-specific potentiation vs own ablations only [paper] |
| Meta-learned MB controller learns new associations without gradients | **Effective vs own ablations** | Jiang 2021: error 0.0 vs 0.42 without recurrence; no LSTM/RNN baseline [paper/code] |
| Neuromorphic MB saves energy vs CPU | **Unproven** | FPGA ~0.36 W estimated (Nanami); SpiNNaker ~4 W vs GPU ~80 W but host overhead dominates (Diamond 2016); no measured joules vs a tuned CPU algorithm at equal accuracy [paper] |

### What I read in code (summary of file:line@commit)

- `BrainsOnBoard/paper_RPEs_in_drosophila_mb@7ec52afb9bd7bb748d94d60dea9f483645a2ce8e`: `mb_mv_a.m` ~L19-21, ~L82-85,
  ~L100-104, ~L143-160, ~L168-169, ~L180-190; `mb_reward_schedules.m` ~L22-222 (options 0-16).
- `InsectRobotics/IncentiveCircuit@1610c80072fe8bb59bd397e7a61f716393a509b9`: `src/incentive/models_base.py` ~L22-24,
  ~L89-94, ~L239-240, ~L282, ~L292-303, ~L384-450; `src/incentive/circuit.py`; `examples/run_model_comparison.py`
  ~L35-41, ~L70-101.
- `alitwinkumar/jiang_litwin-kumar_mb_rnn@a16f86a3e9e476eff6860c3c0e0e1bbe729d7f85`: `definemodel.py`,
  `runmodel.py` (summaries; line numbers not obtained).
- `XuelongSun/InsectNavigationToolkitModelling@470c7d783dc5678e22170f582b09a72b265071cb`:
  `source/insect_brain_model.py` L11-95; `source/visual_homing.py` ~L18-82.
- `BrainsOnBoard/bob_robotics@8f20a38aae822ee0fa6faa40eed5e9861eeef8e3`: `include/navigation/infomax.h`,
  `include/navigation/perfect_memory.h`.
- `evgkanias/compmodels@20dbdd6dfc06119d9a73f2169f535bedcda0d9bf`: `agent/mb.py`.
- `genn-team/genn@2d0dbe6479264831b29bdaa0dcacac37f34bb8e1`: `userproject/mnist_mb_classifier.py`.

### Not read (needs a download)

Ardin 2016 Dryad tarball; Zhu 2023 Zenodo zip; Science Robotics 2023 full text; Müller 2018 full text;
Bennett 2021 final Nature Communications text (used bioRxiv v1); Knight 2019 ALife full text.

### Sources

- Baddeley et al. 2012: https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1002336
- Ardin et al. 2016: https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1004683 ; code https://doi.org/10.5061/dryad.pf66v
- Müller et al. 2018: Europe PMC record PMID 28917001
- Le Möel & Wystrach 2020: https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1007631
- Sun, Yue, Mangan 2020 code: https://github.com/XuelongSun/InsectNavigationToolkitModelling
- Zhu, Mangan, Webb 2020: https://www.biorxiv.org/content/10.1101/2020.10.27.356535v1.full ; 2023: https://eprints.whiterose.ac.uk/id/eprint/222341/ ; https://zenodo.org/records/8289547
- Jesusanmi et al. 2024: https://www.frontiersin.org/journals/physiology/articles/10.3389/fphys.2024.1379977/full
- Knight et al. 2019: https://www.researchgate.net/publication/334616113 ; bob_robotics https://github.com/BrainsOnBoard/bob_robotics
- FlyNet: https://arxiv.org/abs/1910.06840
- Bennett et al.: https://www.biorxiv.org/content/10.1101/776401v1.full ; https://github.com/BrainsOnBoard/paper_RPEs_in_drosophila_mb
- Springer & Nawrot 2021: https://www.eneuro.org/content/8/3/ENEURO.0549-20.2021 (abstract via search)
- Jiang & Litwin-Kumar 2021: https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1009205 ; https://github.com/alitwinkumar/jiang_litwin-kumar_mb_rnn
- Eschbach et al. 2020: https://www.nature.com/articles/s41593-020-0607-9 (abstract only)
- Gkanias et al. 2022: Europe PMC PMC8975552 ; https://github.com/InsectRobotics/IncentiveCircuit
- Wei, Guo, Webb 2024: https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1012086
- Diamond, Nowotny, Schmuker 2016: https://www.frontiersin.org/articles/10.3389/fnins.2015.00491/full
- Nanami et al. 2024: https://pmc.ncbi.nlm.nih.gov/articles/PMC11238178/ ; Yanguas-Gil et al. 2019: https://www.osti.gov/biblio/1641060
- GeNN: https://github.com/genn-team/genn
