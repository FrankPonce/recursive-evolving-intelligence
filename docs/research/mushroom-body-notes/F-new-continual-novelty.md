# F. New (2025-2026) fly-inspired work on continual learning, few-shot learning and novelty: an evidence review

Scope: seven assigned papers plus a short sweep of my own. I read the full text of each paper through the fetch tool. Two
12,000-character chunks hit HTTP 429 errors: for paper 1 I refetched the missing chunk, and for paper 2 one chunk
(around the figure-3 area) stayed unread. Tags: [paper] = what the paper states or reports, [code] = something I saw
in a repository, [inference] = my own judgment. Quotes are kept under 15 words.

Earlier picture under test (from the previous reviews in this folder):
- FlyModel's "no forgetting" holds by construction: per-class output rows are written once, giving a prototype
  classifier on a sparse expansion of frozen pretrained features. Its baselines were weak. Nearest class mean (NCM),
  streaming LDA (SLDA), kNN and RanPAC-style ridge regression on random features were never compared.
- Fly-CL came within about 2 points of RanPAC and trained faster.
- Fly novelty filters beat Bloom-type filters, but were never compared with exact nearest neighbor, and they lost on
  two real anomaly datasets.

---

## 1. FlyPrompt (arXiv 2602.01976, ICLR 2026)

- **Venue and review status:** ICLR 2026 conference paper, so peer-reviewed. The OpenReview forum exists; I did not
  read the reviews. arXiv v3 is dated 24 March 2026. [paper]
- **Task and protocol:** "general continual learning" on Si-Blurry streams [paper]:
  - one pass (1 epoch, 3 online iterations per batch, batch size 64);
  - five sessions, 50% disjoint classes and 10% blurry samples, so label sets overlap across sessions;
  - no task identity at test time, and no replay buffer for FlyPrompt or the prompt baselines;
  - metrics are anytime accuracy (A_auc, evaluated every 1,000 batches) and final accuracy (A_last).
- **Datasets:** CIFAR-100 (100 classes, 60K images), ImageNet-R (200 classes, 30K) and CUB-200 (200 classes, 12K).
  Five seeds each. [paper]
- **Input features:** a frozen pretrained ViT-B/16 (d = 768) [paper]:
  - checkpoints Sup-21K, Sup-21K/1K, iBOT-21K/1K, DINO-1K and MoCo v3-1K;
  - the backbone is shared by all methods, so it cancels out of comparisons, but nothing here learns from scratch.
- **Mechanism** [paper]:
  - (a) REAR, the "random expanded analytic router": h is multiplied by a fixed Gaussian R (768 x M, M = 10,000)
    and passed through ReLU. The router accumulates a Gram matrix G (M x M) and per-expert sums Q, then solves
    ridge regression in closed form once, (G + lambda I)^-1 Q, to choose one of T = 5 task-wise prompt experts.
  - (b) TE2: each expert has an online head plus two EMA heads (decay 0.9 and 0.99), combined by elementwise max
    of the softmax outputs.
  - The "sparse" code is plain ReLU of a dense Gaussian projection. There is no k-winners-take-all, so roughly half
    the units are active. That is RanPAC's random-feature layer, not a fly-style 5% code. [paper + inference]
- **Baselines** [paper]:
  - Seq-FT and linear probing;
  - L2P, DualPrompt, CODA-P, MVP and MISA;
  - offline methods adapted to the stream: S-Prompt++, HiDe (Prompt, LoRA, Adapter), NoRGa and SD-LoRA.
    Some were given an "intentionally favorable" test-time rule: a prediction counts as correct if any activated
    prompt is right;
  - three streaming variants of RanPAC (Tab. 13);
  - routing alternatives on the same random features (Tab. 17): cosine to expert prototypes (an NCM-style router),
    Gaussian naive Bayes, an MLP and K-means.
  - Not included: plain NCM, SLDA or kNN classifiers on the frozen features. RanPAC appears only in
    adapted forms.
- **Results (Sup-21K, A_auc / A_last)** [paper]:
  - Headline: FlyPrompt reaches 83.24 / 86.76 on CIFAR-100, 56.58 / 55.27 on ImageNet-R and 70.64 / 73.40 on
    CUB-200. The best prompt baseline, MISA, reaches 80.35 / 80.75 on CIFAR-100.
  - The "up to 11-12%" gains in the abstract are against the weakest baseline for each backbone and dataset, not
    the strongest.
  - **RanPAC\*** (fine-tuned during session 1 while collecting features; Tab. 13) is close on final accuracy:
    - A_last 86.52 vs 86.76 on CIFAR-100, 54.71 vs 55.27 on ImageNet-R and 72.30 vs 73.40 on CUB-200;
    - A_auc gaps are 5.4, 3.4 and 1.0 points.
    - On final accuracy, a ridge classifier on random features ties FlyPrompt within one standard deviation.
      [paper + inference]
  - **Ablation (Tab. 3, CIFAR-100):**
    - Removing REAR while keeping prompt experts and EMA heads gives 82.17 / 83.75, against 83.24 / 86.76 for the
      full model. That is +1.1 A_auc (std about 2.1) and +3.0 A_last.
    - On ImageNet-R the same comparison is +0.7 / +1.6.
    - So the fly-motivated random-expansion router adds about 1-3 points, partly within seed noise.
  - **Routing alternatives (Tab. 17):** the NCM-style prototype router reaches A_last 83.80 and Gaussian naive Bayes
    85.51, against 86.76 for ridge. On CUB-200: prototype 66.66, naive Bayes 69.63, ridge 73.40.
    - Ridge wins consistently.
    - The win comes from the ridge/LDA-like decorrelation, not from fly-specific sparsity. Naive Bayes, which is
      close to SLDA, is the nearest competitor. [inference]
- **Cost** [paper]:
  - The paper reports 0.83% more parameters than MISA and 4.96 s per batch (MISA 4.78).
  - Its own complexity appendix says the router stores G at O(M^2). With M = 10^4 that is 10^8 entries, about
    400 MB in float32, and the inverse costs O(M^3).
  - This statistics memory is not counted as "parameters", so "minimal overhead" is misleading on memory.
    [paper + inference]
- **Code:** github.com/THU-NeuroML/FlyGCL, MIT license, 5 commits; task directories visible (visual_recognition,
  etc.). I did not read the router at file level. [code]
- **Replication:** none by independent groups; the follow-up (paper 2) is from the same lab.
- **Evidence:**
  - *Accuracy:* moderate that the full system beats prompt-based continual methods in this one-pass blurry setting.
    Weak that the fly-inspired part matters: about 1-3 points, and a ridge-on-random-features classifier
    (RanPAC\*) matches its final accuracy.
  - *No forgetting:* BWT is +4.35, but the comparison set lacks forgetting-free closed-form classifiers on frozen
    features.
  - *Memory:* under-reported.

## 2. Brain-Inspired Hierarchical Modularity for General Continual Learning (FlyGCL; arXiv 2609.25146)

- **Venue and review status:** arXiv preprint dated 21 September 2026, in journal format. It is an extension of
  FlyPrompt by the same Tsinghua group, as stated in its own appendix E. Unreviewed. [paper]
- **Task and protocol** [paper]:
  - same idea (random-expansion router over expert modules plus temporal/ensemble heads), now covering prompts,
    adapters, LoRA, video modules and VLA policy adapters;
  - online, overlapping and recurring streams; no replay "unless a method intrinsically requires" it;
  - benchmarks: CIFAR-100, ImageNet-R and CUB-200 (reproducing FlyPrompt); vision-language; EgoExoLearn and
    EgoExo-Fitness video; LIBERO-Spatial, -Object, -Goal and -Long manipulation; plus a synthetic fly olfactory
    model; three runs per setting.
- **Input features:** pretrained foundation backbones, frozen as a "stable substrate". [paper]
- **Baselines** [paper]:
  - vision: as in FlyPrompt;
  - LIBERO: SeqFT, SeqLoRA, PackNet, EWC, LwF, L2P+, DualPrompt+, with experience replay (ER) drawn as a reference
    line;
  - I found no RanPAC, NCM, SLDA or kNN in the text I read. One chunk was not retrieved, so this is
    "not found", not "absent".
- **Results (headline: "gains exceeding 50 percentage points over replay-free alternatives")** [paper]:
  - LIBERO-Spatial and LIBERO-Object, A_last / A_auc: FlyGCL 83.1 / 81.6 and 86.1 / 86.0.
  - The strongest replay-free baselines are very weak, roughly 2-50%.
  - The **replay reference ER** reaches A_auc 82.5 and A_last 71.5 on Spatial, and A_auc 91.2 and A_last 89.5 on
    Object. So replay beats FlyGCL on 2 of 4 numbers and roughly ties a third. [paper, Fig. 6]
- **My reading of the LIBERO setup** [inference]:
  - LIBERO tasks carry distinct language instructions, and a router on instruction-conditioned features can
    identify the task almost perfectly.
  - That turns the problem into near task-incremental learning with per-task adapters.
  - This explains the large margin over replay-free methods that share one set of weights. It is not evidence that
    fly-style expansion matters.
- **Vision:** largely restates FlyPrompt. MoE (routing) and EL (ensembling) ablations each "reduce performance",
  with numbers in the supplementary tables, which I did not read in full. [paper]
- **Code:** same FlyGCL repository; the directories match the domains. [code]
- **Evidence:** weak to moderate.
  - The breadth is new, but the key baseline for LIBERO (replay) is drawn only as a reference line and wins or ties
    on most numbers.
  - The "50 points" compares against methods that do not get task routing.
  - Closed-form or prototype classifier baselines are not visible.

## 3. Spi-Fly: "Few-shot, continual learning for spiking neuromorphic olfaction" (Neuromorph. Comput. Eng. 6, 034013, 2026)

- **Venue and review status:** IOP journal, peer-reviewed, open access, published 24 August 2026 (Rising Stars
  collection). Authors at OIST. [paper]
- **Model:** a three-layer LIF spiking network [paper]:
  - inputs are sparse random excitatory projections into 1,000 "KC" units, with recurrent inhibition leaving about
    5% active;
  - only the KC-to-output weights learn, through a local associative rule with decay;
  - weights only increase. The precursor is FlyModel.
- **Data** [paper]:
  - (a) the Vergara gas-sensor dataset after drift sanitization: 72 sensors, 10 odors, 200 recordings, split into
    120 train / 40 validation / **40 test**;
  - (b) a synthetic Drosophila OR-Orco receptor model: 5 receptors, 18 alcohol odors.
- **Protocol** [paper]:
  - few-shot: accuracy after 1 vs 10 epochs (12 or 15 presentations per epoch);
  - class-incremental: pairs of classes in sequence, tested on all classes seen so far;
  - 10 seeds, median and quartiles; grid search over learning rate, inhibition, regularizer and EWC lambda.
- **Accuracy (Table 1, test %)** [paper]:

  | method | gas, 1 epoch | gas, 10 epochs | synthetic, 1 epoch | synthetic, 10 epochs |
  |---|---|---|---|---|
  | Spi-Fly | 88.8 | 82.5 | 58.9 | 58.9 |
  | BPTT spiking net | 56.3 | 95.0 | 49.5 | 83.9 |
  | EPL net | 51.3 | n/a | 2.2 | n/a |
  | SVM (offline) | 90.0 | | 88.3 | |
  | Gaussian NB (offline) | 76.3 | | **93.9** | |

  - Spi-Fly wins only at 1 epoch against BPTT.
  - It loses by about 25 points to BPTT after 10 epochs on synthetic data.
  - It loses by **35 points to Gaussian naive Bayes** on synthetic data.
  - Gaussian NB keeps per-class means and variances. It is inherently class-incremental and forgetting-free, but
    it was run only as an "offline" reference and not in the continual comparison. [paper + inference]
  - With 40 test items, one item is 2.5 points.
- **Continual learning:** in the class-incremental setup, Spi-Fly shows "no significant loss" relative to full
  training, while BPTT and EWC+BPTT drop to near chance.
  - This is the by-construction result again: each update touches only the current class's output row.
  - The continual baselines are only BPTT and EWC. There is no NCM, kNN, SLDA, streaming Gaussian NB or replay.
  - [paper; inference on the by-construction point]
- **Energy and memory claims** [paper]:
  - **No energy was measured.** There is no hardware run, and no joules or synaptic-operation counts appear.
  - Table 1 gives asymptotic memory O(N) vs O(T*N) for BPTT, and computation O(N) vs O(T*N^2).
  - Fig. 6 gives an "off-chip memory footprint" estimated with PyTorch, about 5 orders of magnitude below BPTT and
    EWC.
  - That compares a local rule with backpropagation through time. It does not compare at equal accuracy, and it
    does not compare with a CPU prototype/NCM classifier, which would also need only O(classes x features).
  - Low-bit robustness is simulated by quantizing after each update, not run on a chip.
  - The press coverage ("energy-efficient") goes beyond the paper's evidence. [inference]
- **Code and data:** Zenodo 10.5281/zenodo.18786636. Not inspected. [paper]
- **Evidence:** weak as a demonstration of fly-specific advantage.
  - It shows fast one-epoch learning and structural no-forgetting on two tiny datasets.
  - It loses badly to a simple Gaussian classifier on one of them.
  - Energy claims are unmeasured, with no units, no hardware and no equal-accuracy CPU baseline.

## 4. CALM: Continual Associative Learning Model via Sparse Distributed Memory (MDPI Technologies 13(12):587, 2025; preprints.org 202511.0430)

- **Venue and review status:** MDPI journal, peer-reviewed by MDPI standards, published 13 December 2025. Authors
  Nechesov and Ruponen. Its own text says it presents a conceptual framework "rather than a fully implemented
  system". [paper]
- **Content** [paper]:
  - a design that couples Kanerva sparse distributed memory (SDM, binary addresses, Hamming radius) with dual
    transformer modules (fast "System 1" and slow "System 2");
  - the only experiments are "SDMPreMark": a sweep of 1,470 synthetic configurations (memory locations 500-8K,
    dimensions, radius) measuring match ratio on random binary vectors;
  - it also proposes a future "CALMark" benchmark.
- **Missing:** no continual-learning task, no language benchmark, no baseline of any kind, and no comparison with
  exact nearest neighbor or a key-value store. [paper]
- **Code:** github.com/toxom/CALM (FastAPI SDM backend). Not inspected. [paper/web]
- **Related follow-up** (arXiv 2607.02967, independent single author): rank-order N-of-M codes for SDM [paper]:
  - +13.4 points over standard SDM at saturation in a small configuration, and +0.8 at the published default;
  - an encoding-only advantage of 0.1-0.4 points on GloVe;
  - sentence embeddings reach a ceiling (>0.999 recall at T = 20 patterns).
  - Stores are tiny (20-30 patterns), and there is no exact-NN baseline, which would be perfect at that size.
    [inference]
- **Evidence:** none for continual learning (a conceptual paper); weak for the follow-up.

## 5. Distillation-Guided Structural Transfer for Continual Learning Beyond SDM (SSD; arXiv 2512.15267)

- **Venue and review status:** arXiv preprint, December 2025. Unreviewed as far as I can see. [paper]
- **Task and protocol** [paper]:
  - class-incremental Split CIFAR-10 (5 x 2 classes), Split CIFAR-100 (50 x 2) and Split MNIST (5 tasks);
  - appendix runs on Split Tiny-ImageNet (10 tasks, 200 classes) and ImageNet-ResNet embeddings;
  - **2,000 epochs per task**; no replay; no task labels.
- **Input features:** a **frozen ConvMixer** producing 256-d embeddings, with the student SDMLP pretrained on
  ImageNet32 embeddings. The SDMLP (Bricken et al.) uses Top-K activation, L2-normalized weights and inputs,
  no bias and non-negative weights. Widths 1K or 10K, with K = 1 or 10. [paper]
- **Method:** after each task, select the most frequently active Top-n neurons and distill their hidden activations
  plus output logits from the previous model (KL divergence, T = 8). This is LwF-style self-distillation restricted
  to frequently used units. [paper]
- **Baselines:** SDMLP, EWC, SI. The appendix adds LwF and iCaRL, which stay below 8.5% on Tiny-ImageNet.
  No NCM, kNN or SLDA on the same frozen ConvMixer features, and no replay. [paper]
- **Results (10K neurons, mean of 5 runs, no error bars)** [paper]:
  - Split CIFAR-10: SDMLP 0.71, SSD 0.81, SSD+EWC 0.87.
  - Split CIFAR-100: 0.32 → 0.43 (0.52 with EWC).
  - MNIST: 0.53 → 0.57 (0.86 with EWC).
  - BWT on CIFAR-10: -0.183 → -0.123.
- **Tuning:** hyperparameters (alpha, lambda, T, n) were tuned on Split CIFAR-10 validation data and reported
  as gains on the same benchmark. The ablation table differences are under 3 points with no variance shown. [paper]
- **What is missing** [inference]:
  - With frozen pretrained 256-d features, an NCM or SLDA classifier is forgetting-free by construction and is the
    obvious bar.
  - Its absence makes the 0.81 uninterpretable. In comparable literature, NCM on frozen ImageNet features typically
    exceeds 80% on Split CIFAR-10, but that is not measured here.
  - iCaRL below 8.5% on Tiny-ImageNet suggests weak baseline implementations.
- **Code:** none found.
- **Evidence:** weak.

## 6. The Fly That Stopped: Mushroom-Body-Inspired Habituation as a Reward-Free Scheduling Prior for Autonomous Penetration Testing (arXiv 2609.29126)

- **Venue and review status:** arXiv cs.CR preprint, 24 September 2026, single independent author. It reports an
  "internal AI-assisted review protocol" (separate builder and reviewer sessions). Not externally reviewed.
  Pre-registered internally, with a frozen commit (b3f7bf6b1bc1) cited. [paper]
- **Task:** choose the next (tool, URL) action for a security scanner within a 60-step budget on local benchmark
  labs (XBEN targets, OWASP Juice Shop). The primary metric is the **duplicate-action ratio**: exact (tool, URL)
  repeats divided by steps. [paper]
- **Mechanism (mb_static)** [paper]:
  - 30 scan-state inputs are projected to 8,192 KC-like units (6 inputs each, weights of plus or minus 1), keeping
    up to 164 active (about 2%);
  - a **fixed, untrained** Gaussian readout gives a family score Q_f;
  - **decaying habituation counters** (x0.9 per step) are keyed by (URL structural class, tool family, outcome),
    with a bounded penalty 1 - exp(-0.7(H_error + 0.5 H_clean));
  - **plus an exact-novelty term** 0.5 N_f, the fraction of untried (tool, URL) pairs in the family;
  - **plus an untried-first rule** inside the family;
  - lateral inhibition and 5% exploration.
- **Baseline and confounds** [paper]:
  - The confirmatory baseline is the production static priority queue ("pq"). It ranks by coverage obligation,
    static priority and ID, and it **lacks the explicit untried-first preference** that MB has.
  - The author states plainly that this is a comparison of complete policies, "not a one-factor habituation
    ablation".
  - A visited-set or counter-only ablation "would be required" and was not run.
- **What was missing:**
  - No simple visit-count, UCB or visited-set baseline in the confirmatory chain.
  - LinUCB appears only in the four earlier campaigns, measured on evidence yield, where MB-static, MB-plastic and
    LinUCB **tied in all 15 matched cells** of each pairing once tool-failure loops were removed.
  - Compute cost was equal by design (same 60-step budget); wall-clock time was not reported.
  - [paper]
- **Results** [paper]:
  - Pilot: 9 of 9 non-tied seed pairs fell, but XBEN seeds were identical, so target-level p = 0.125.
  - Confirmatory-1: 7 of 9 targets tied, so the run was inconclusive under its own gate.
  - Confirmatory-2 used 8 of 10 screened "budget-hold" targets: 6 of 6 non-tied pairs fell (exact one-sided
    Wilcoxon p = 0.0156) and 2 tied. Duplicates went from 51 to 18 at best; ratios 0.85 → 0.30, 0.53 → 0.00 and so on.
  - Flag capture (actually finding the vulnerability) was **zero in all three 75-cell campaigns**.
  - The author says the result is not a vulnerability-discovery gain.
- **Connectome track** [paper]:
  - MaleCNS mushroom body plus central complex: 13,498 neurons and 501K edges.
  - Five local-plasticity rules gave **no action selectivity**.
  - Readout plasticity gave qualified positives, but no run met the frozen criterion (best 46% of threshold).
  - Real topology did not separate from shuffled or random wiring (p = 0.28-0.95).
- **My reading** [inference]:
  - The duplicate reduction is almost certainly explained by the exact-novelty and untried-first terms, which a
    plain visited set provides.
  - Nothing isolates habituation, let alone its sparse-expansion encoder. The author does not attribute the result
    to the encoder.
  - The paper is honest and narrow, and its most useful content is the negative findings:
    - adaptive "advantages" disappeared after reward-accounting corrections;
    - the connectome topology gave no benefit.
- **Code:** a frozen commit hash is cited; no public repository was found.
- **Evidence:** weak for habituation as a scheduling prior beyond a visited set. Moderate for the negative findings,
  which are carefully pre-registered but internally reviewed and small (n = 8 targets, one seed).

## 7. Optimal degrees of pure and mixed selectivity in a multimodal network model with sensory asymmetries (arXiv 2612.05311)

- **Venue and review status:** arXiv cond-mat.dis-nn preprint, 3 December 2026 (Pehlevan group, Harvard).
  Unreviewed. [paper]
- **Content:** analytic theory plus simulations. Two input modalities with unequal load (number of patterns) and
  unequal noise are randomly and nonlinearly expanded and read out by a Hebbian classifier. The paper compares two
  layouts [paper]:
  - partitioning the expansion layer into pure and mixed cells;
  - full mixing with a tunable weighting angle.
- **Findings** [paper]:
  - Readout interference is approximately the sum over modalities of (effective weight)^2 divided by load, so the
    optimal weights match the loads.
  - Full equal mixing is optimal only for symmetric modalities.
  - Under load asymmetry, pure cells for the richer modality appear above a critical load ratio, and sparse coding
    raises that ratio.
  - A fully mixed layer with free weighting matches or beats every partition.
  - Noise asymmetry is compensated poorly by both layouts.
  - When both asymmetries are strong, **sparse coding stops being optimal**.
  - Maximal dimensionality and minimal error coincide only in the symmetric case.
- **Relevance:** no continual, few-shot or novelty claims and no ML baselines; it is a theory of random-expansion
  design.
  - Practical implication when fusing feature sources in an expansion code: weight each source by its load and
    reliability rather than mixing equally.
  - Do not assume sparser is always better.
  - [inference]
- **Evidence:** strong within its model, as analytic results confirmed by simulation. Its relevance to applied
  systems is untested.

---

## 8. Additional sweep (3 web queries)

**FlyHash for LLM agent memory (arXiv 2611.05791, November 2026, preprint; code github.com/mohanji/flyhash-agent-memory, Zenodo)** [paper]:
- Under a matched-bit protocol, FlyHash beats SimHash on mAP@R across 4 datasets and 10 seeds.
- The authors report a comparison pitfall in the earlier literature and correct it.
- Systems results: at equal bits, FlyHash codes are larger and slower to compare than SimHash codes.
- **HNSW (an exact-quality approximate-nearest-neighbor index) dominates both hash methods at ordinary scale.**
- The advantage survives non-circular agent-memory relevance labels.
- Evidence: moderate. This directly confirms the earlier picture: the fly code wins against weak hashing baselines
  and loses to standard nearest-neighbor search.

**A Connectome Test of the Fly Hashing Algorithm (arXiv 2610.09114, preprint, single author)** [paper]:
- Reproduces the 2017 FlyHash advantage over k Gaussian projections at short codes (3.1x AP@200 on MNIST at k = 4).
- That advantage is per active cell, not per operation: Gaussian projections given the same arithmetic retrieve
  better on every dataset tested.
- Real connectome wiring (four connectomes) gives no consistent advantage over degree-preserving rewiring
  (median -1.6%).
- Evidence: moderate (careful replication, unreviewed).

**Other items not read in depth:**
- RASP (arXiv 2611.03513, sparse-plasticity LoRA): only loosely fly-related.
- A blog post reporting that a scaled fly-inspired system "forgot almost everything": not a paper.
- Fly-CL (ICLR 2026): already in the earlier picture.

---

## 9. Cross-cutting findings

1. **No paper in this set compares with NCM, SLDA or kNN on the same frozen features** [paper].
   - The nearest cases are FlyPrompt's prototype and naive-Bayes routers and Spi-Fly's offline Gaussian NB.
   - In both, the simple Gaussian or second-order classifier is close (FlyPrompt, 1-3 points) or far better
     (Spi-Fly synthetic data, +35).
2. **Where a closed-form ridge classifier on random features (RanPAC) was run, it matched the fly-branded system on
   final accuracy** (FlyPrompt Tab. 13, within about 1 point). This repeats the Fly-CL vs RanPAC pattern.
3. **"No forgetting" is still by construction** [inference]:
   - Spi-Fly writes per-class rows.
   - FlyPrompt and FlyGCL freeze backbones and use per-task experts with accumulated statistics.
   - Wins are reported against gradient-trained shared-weight baselines (BPTT, EWC, LwF, SeqFT), which forget by
     design.
4. **The fly-specific ingredients contribute little where they are isolated** [paper]:
   - random-expansion routing adds about 1-3 points (FlyPrompt);
   - true k-WTA sparsity is absent from FlyPrompt;
   - real connectome wiring gives no benefit (pentest paper, connectome hashing paper);
   - sparse coding is not always optimal (paper 7).
5. **Energy claims remain unmeasured** [paper]: Spi-Fly gives big-O memory and a PyTorch memory estimate, with no
   hardware, no joules, and no equal-accuracy CPU baseline.
6. **Habituation for scheduling a search is not shown to beat a visited set** [paper + inference]: in the one test of
   it, the measured effect is confounded with an explicit untried-first rule, and the bandit baseline tied on the
   outcome that mattered.

## 10. Does this paper change the "truly effective / not effective / unproven" picture?

| paper | evidence | changes the picture? | how |
|---|---|---|---|
| 1 FlyPrompt (ICLR 2026) | moderate (system), weak (fly part) | slightly, toward "not specifically fly" | The full system beats prompt continual-learning methods in one-pass blurry streams. The fly-style router adds about 1-3 points, and a ridge classifier on random features (RanPAC\*) ties final accuracy. The win is from ridge/second-order statistics (closed-form learning), not sparsity. The O(M^2) router memory (about 400 MB) is under-reported. |
| 2 FlyGCL (preprint) | weak to moderate | no | Broader domains. The LIBERO "+50 points" is against replay-free shared-weight methods; replay ties or beats it on most numbers. Routing to per-task adapters explains the margin. No RanPAC/NCM visible. |
| 3 Spi-Fly (NCE 2026) | weak | no; reinforces "no forgetting by construction" and "energy unproven" | Fast one-epoch learning on tiny datasets (40 test items). Loses by 35 points to Gaussian NB on synthetic data. Energy not measured. Only BPTT/EWC as continual baselines. |
| 4 CALM (MDPI 2025) | none (conceptual) | no | Synthetic SDM parameter sweeps only. No task, no baseline. The follow-up uses tiny stores with no exact-NN baseline. |
| 5 SSD beyond SDM (preprint) | weak | no | 2,000 epochs per task on frozen ConvMixer features; baselines EWC/SI only; tuned on its test benchmark; no NCM/SLDA on the same features. |
| 6 The Fly That Stopped (preprint) | weak (habituation), moderate (negatives) | adds a negative and an "unproven" | Duplicate reduction is confounded with an untried-first visited-set rule; no visit-count/UCB baseline in the confirmatory chain; bandit tied on yield; zero vulnerabilities found. Connectome topology gave no benefit. |
| 7 Pure vs mixed selectivity (preprint) | strong within the model | refines design guidance | Weight sources by load and noise; sparse coding is not always optimal. Theory only, no applied test. |
| FlyHash for agent memory (sweep) | moderate | confirms "not effective vs nearest neighbor" | Beats SimHash at matched bits; HNSW dominates both; codes larger and slower than SimHash at equal bits. |
| Connectome test of FlyHash (sweep) | moderate | confirms | The advantage is per active unit, not per operation; real wiring is no better than random. |

**Overall:** none of the 2025-2026 papers moves a fly-inspired mechanism into "truly effective" against the right
baselines. The pattern from the earlier picture holds and is strengthened:
- the fly systems beat gradient-trained or hashing strawmen;
- they tie closed-form ridge on random features;
- they lose to, or were never compared with, NCM, SLDA, Gaussian NB, nearest-neighbor indexes and visited sets.

The parts that work (random features plus closed-form ridge, per-class or per-task frozen statistics, and exact
visited-set novelty) are standard methods that do not need the fly framing. [inference]
