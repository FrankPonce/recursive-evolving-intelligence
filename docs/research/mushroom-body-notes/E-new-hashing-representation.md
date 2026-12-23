# E. New (2025-2026) work on fly hashing, expand-and-sparsify representations and sparse-code energy

Date read: 2026-12-22. Scope: seven assigned papers plus one found in my own sweep. Full text was read for every
paper, from the arXiv PDF or HTML. Tags: [paper] = stated in the paper; [code] = seen in the released repository;
[inference] = my reading. Quotes are kept under 15 words. Everything else is my own summary.

**The picture before these papers.** FlyHash beats dense random projection only when cost is counted in active
units. At equal bits, or at equal arithmetic, it ties or loses. No CPU or energy win had been measured. Learned
expansions such as BioHash were the strongest.

**Short answer.** Five of the eight papers test FlyHash or expand-and-sparsify (EaS) codes against a baseline. All
five agree with that picture, and two of them now state it in so many words:

- The connectome paper says the advantage is "per active cell, not per operation".
- The agent-memory repository's own v2 update concedes that SimHash matches or beats FlyHash at equal storage.

No paper measures a CPU or energy win for an EaS code against a matched baseline on the same hardware. The one
measured energy number, 482 nJ per inference on a neuromorphic chip, has no matched baseline. The one solid new
positive result is about **learned** EaS layers, which match dense ReLU layers at 10% activity.

---

## 1. arXiv 2610.09114: "A Connectome Test of the Fly Hashing Algorithm" (single author, 2026-10)

- **Venue:** arXiv only (cs.NE), 7 pages, v1. Not peer reviewed.
- **Task:**
  - Nearest-neighbor retrieval under the 2017 protocol: 10,000 vectors per dataset; 1,000 queries; the true
    neighbors are the top 2% by Euclidean distance; scored by AP@200 and recall@200; 50 trials with the matrices
    and queries redrawn.
  - A 4,000-item odor-mixture benchmark built from DoOR receptor data: 172 odorants on 35 glomeruli, ground truth
    is the 10 nearest items, scored by AP@10.
  - The random matrix is replaced by four electron-microscopy connectomes covering 7 hemispheres. Each has 49 to
    51 glomeruli and 1,761 to 2,406 Kenyon cells, with 5.0 to 6.05 inputs per cell [paper].
- **Inputs:** SIFT (d=128), GloVe (d=300), MNIST (d=784) and odors (d=35). For the connectome runs, inputs are
  reduced by PCA to 49 or 51 dimensions [paper].
- **Baselines and budgets.** This paper is unusually careful about budgets [paper]:
  - k real-valued Gaussian projections, as in 2017;
  - one-bit sign codes at three matches: k bits, matched storage and matched operations;
  - degree-preserving rewired nulls (50 to 2,000 per test);
  - equal-connection controls (even fan-out, even inputs per cell, both even).
  - Operations are counted as projection arithmetic. Winner selection and retrieval are not counted.
- **Results:**
  - **Replication of the 2017 ordering [paper].** At k=4 on MNIST the fly hash leads LSH 3.1x in AP and 1.7x in
    recall. It leads 1.7x on odors. The lead shrinks as k grows, and LSH overtakes it from k of about 8 to 16 on
    odors and GloVe. GloVe is near chance at small k for every method.
  - **Equal arithmetic [paper].** At m=10d the fly hash costs about d^2 additions, against 2kd for LSH: about 98x
    more arithmetic on MNIST at k=4. Give LSH the same arithmetic and it beats the fly hash at every input
    dimension tested (8 to 512) and on 4 of 4 datasets. Example best-k AP with random matrices, fly vs
    equal-arithmetic LSH:
    - SIFT 0.39 vs 0.51
    - GloVe 0.03 vs 0.31
    - MNIST 0.39 vs 0.81
    - odors 0.32 vs 0.45
  - **One-bit codes on odors, MaleCNS (Table II) [paper].** At the primary size k=92:

    | comparison | AP@10 | ratio |
    |---|---|---|
    | fly hash | 0.406 | |
    | k-bit sign code | 0.296 | fly ahead 1.37x |
    | storage-matched sign code (523 bits) | 0.454 | fly behind (0.90x) |
    | operation-matched sign code (102 bits) | 0.305 | fly ahead 1.33x from k=32 on; behind at small k |

  - **Connectome against its rewired null [paper].** Across 168 combinations the median difference is -1.6%
    (interquartile range -3.2% to -0.3%). Measured wiring brings no retrieval advantage.
  - **Even fan-out [paper].** Making fan-out even raises AP by +3.9% to +6.4% across hemispheres. The 2017 random
    construction already has nearly even fan-out.
  - **Novelty detection and FlyNN-style classification [paper].** These are exploratory, with 10 trials.
    Differences from the null are at most about 0.01 in AUC or accuracy.
- **Code:** github.com/ssenge/FlyHash-Connectome. The hash, nulls and budgets are in `flypath/flyhash.py` and the
  2017 replication is in `flypath/replication.py` [code]. The page shows 23 commits but no hash was visible to me.
  I did not read line numbers.
- **Relation to earlier work:** Replicates the earlier picture and sharpens it. The 2017 "beats LSH" claim holds
  only per active cell. Against one-bit codes at matched storage the fly hash loses on odors. The connectome adds
  nothing over random wiring.
- **Wins, by category:**
  - Accuracy: per active unit only.
  - Few-shot or no-forgetting: none tested.
  - Memory or energy: none. Energy is explicitly untested.
- **Evidence: strong for the negative claims; moderate overall.** In its favor: careful budgets, many nulls, a
  partly preregistered null ensemble, open code and stated limits. Against it: a single author, no review, and
  the odor primary size was fixed after first results were seen (disclosed). The datasets are small (10,000
  items), and the baseline is random LSH, not a learned code.

## 2. arXiv 2611.05791: "FlyHash for LLM Agent Memory: An Empirical Validation and a New Application" (2026-11)

- **Venue:** arXiv only (cs.AI), v1, two authors (one independent). Not peer reviewed. The repository says an
  arXiv v2 restates the claims (see below).
- **Task:** Retrieval of stored entries by Hamming ranking, done by brute-force linear scan. There is no index on
  the hash side.
- **Store sizes [paper].** These matter most for us, since an agent's memory store resembles a program library:
  - GloVe: 5,000 records, d=100.
  - MiniLM sentence embeddings: **100 records**, d=384.
  - scikit-learn digits: 1,797 records, d=64.
  - MNIST: a 5,000-record subset, d=784.
  - A synthetic "agent memory" benchmark: 6,000 templated sentences (150 personas x 10 facts x 3-4 paraphrases)
    and 150 queries, each with 3-4 relevant items.
  - Embeddings for the synthetic benchmark are TF-IDF plus SVD (256 dimensions), not a neural encoder.
  - The largest store is 6,000 entries, with no sweep over store size.
  - The end-to-end agent demo is anecdotal: one interaction, plus one latency point.
- **Baselines [paper]:**
  - SimHash (sign of a dense Gaussian projection), untuned.
  - FAISS HNSW (M=32, efConstruction=200) on full-precision vectors, GloVe only.
  - No product quantization, no RaBitQ, no BioHash, no DenseFly.
  - The FlyHash sweep covers 36 settings (sparsity x pool size). SimHash has no hyperparameters to tune.
- **The key protocol choice.** The "matched-active-bit" protocol compares FlyHash with m=2,000 cells and k
  winners against SimHash with **k total bits** [paper]. So FlyHash gets a 2,000-bit code, against k bits for
  SimHash.
  - FlyHash's projection arithmetic is about m x 0.1d. On GloVe that is about 20,000 additions, against 16 x 100
    = 1,600 multiply-adds for SimHash at k=16, so roughly 12x more [inference from the paper's settings].
  - The paper calls this protocol the correction of a pitfall. In fact it is the equal-active-units comparison
    that is already known to favor FlyHash [inference].
- **Quality results [paper, Table 2].** mAP, FlyHash vs SimHash at equal active bits:

  | dataset | k=16 | k=256 |
  |---|---|---|
  | GloVe | 0.196 vs 0.047 | 0.705 vs 0.469 |
  | MNIST | 0.276 vs 0.064 | 0.563 vs 0.450 |
  | MiniLM, 100 items | 0.310 vs 0.214 | 0.753 vs 0.587 |
  | synthetic labeled set (Table 10) | 0.195 vs 0.038 | 0.392 vs 0.345 |

  FlyHash wins on all 10 seeds in all 20 dataset-and-budget cells.
- **Equal storage, derived from the paper's own tables [inference].** Stored as an index list, FlyHash at k=16
  takes 32 bytes per record (Table 6). SimHash at 256 bits also takes 32 bytes.
  - GloVe: SimHash 0.469 vs FlyHash 0.196.
  - Labeled set: SimHash 0.345 vs FlyHash 0.195.
  - **At equal bytes, SimHash wins by a wide margin.** The paper never sets up this comparison in v1.
- **Memory and latency [paper, Tables 5, 6, 9].**
  - As a dense bitmap, FlyHash takes about 250 bytes per record and about 13 ms per query. SimHash takes
    0.19-2.17 ms, so FlyHash is 10-70x slower.
  - The sparse-set comparison brings FlyHash to 0.7-8.6 ms. That is still 2-5x slower than SimHash, and the
    storage is still about 16x larger.
  - HNSW scores mAP 0.986 at 0.06 ms per query and 671.5 bytes per record. It dominates both hash methods on
    quality and latency at 5,000 records.
- **Repository v2 update [code].** Source: docs/V2_UPDATE.md, master branch, read 2026-12-22; 30 commits, no hash
  visible.
  - The authors add a LoCoMo retrieval test: 1,535 questions with MiniLM embeddings. At equal active bits, FlyHash
    recall@10 is 0.10-0.15 higher.
  - At equal storage, SimHash with about 4x the bits ties FlyHash, within 0.01 recall@10.
  - SimHash at 1,024 bits **beats** FlyHash at 128 active bits by 0.024 (interval -0.030 to -0.018).
  - Unhashed dense cosine beats every hashed code.
  - The authors restate their claim as a per-active-bit result.
  - Implementation: FlyHash and SimHash are in `src/flyhash.py`, the sparse benchmark in
    `src/sparse_flyhash_benchmark.py` and HNSW in `src/hnsw_systems_benchmark.py` [code; I read the file list, not
    the code lines].
- **Relation to earlier work:** Fully replicates the earlier picture: FlyHash wins per active unit and ties or
  loses per stored bit. It also adds a measured CPU loss: FlyHash is slower than SimHash at equal active bits,
  and both lose to HNSW. The novelty, applying FlyHash to agent memory, is real but the stores are small.
- **Wins, by category:**
  - Accuracy: per active bit only.
  - Few-shot or no-forgetting: none.
  - Memory or CPU: a measured **loss** against SimHash, in bytes per record and ms per query, and against HNSW
    in ms per query.
- **Evidence: strong that there is no practical win; weak as support for using FlyHash in memory systems.** The
  authors are candid and report the narrowing results. But the stores are tiny (100-6,000 entries), the labeled
  data is synthetic and templated, the embeddings are TF-IDF, there is no learned or quantized baseline, and the
  headline protocol favors FlyHash by construction.
- **For a program-synthesis library [inference].** Nothing here argues for FlyHash keys over plain dense
  similarity, or over SimHash at equal bytes, for a library of a few thousand entries. At that scale exact or
  HNSW search is cheap and better.

## 3. arXiv 2501.14741: "On Design Choices in Similarity-Preserving Sparse Randomized Embeddings" (2024-12 posting)

- **Venue:** Peer reviewed, IJCNN 2024 (DOI 10.1109/IJCNN60899.2024.10651277). It was posted to arXiv in December
  2024, so it is slightly older than the 2025-2026 window.
- **Task:** FlyHash nearest-neighbor retrieval on SIFT (d=128), GloVe (d=300) and MNIST (d=784). 10,000 vectors
  each, 1,000 queries, MAP@200, D=20k [paper].
- **What is varied [paper]:**
  - preprocessing (the original 2017 scheme, mean-centering plus normalization, or none);
  - the matrix distribution (binomial vs hypergeometric) and density (1.56%, 10%, 50%);
  - a genetic-algorithm search over per-column density;
  - kWTA vs block-sparse codes (one winner per block), compared at equal k and at equal storage bits. kWTA needs
    k log2 D bits; block codes need k log2(D/k).
- **Baselines:** Variants of FlyHash only. There is no SimHash, PQ or learned baseline, so nothing can be said
  about FlyHash against other methods [paper].
- **Results (figures only, no tables; magnitudes read from figure descriptions) [paper]:**
  - Preprocessing and the choice of similarity measure change MAP "drastically". Mean-centering plus
    normalization is best for binary kWTA.
  - Density of M barely matters on SIFT and MNIST. The hypergeometric distribution helps substantially on GloVe,
    which has dense inputs.
  - The genetic-algorithm column-density search gave no noticeable gain.
  - Block-sparse codes lose at equal k but win at **equal storage bits**.
- **Code:** None mentioned.
- **Relation to earlier work:** Consistent with it. It is one of the few papers to count storage bits, and it finds
  that a structured (block) code is the better use of bits. Computation cost is explicitly left out.
- **Wins, by category:**
  - Accuracy: within FlyHash variants only.
  - Memory: block codes give better MAP per stored bit than kWTA (no wall-clock or energy).
- **Evidence: weak to moderate.** It is peer reviewed and has clear design ablations, but there is no external
  baseline, results are in figures only, and no code is released. It is useful as a FlyHash tuning checklist:
  normalize inputs, use the hypergeometric distribution, use block codes when bits matter. It does not settle
  whether FlyHash beats other methods.

## 4. arXiv 2610.26470: "On Learning Expand-and-Sparsify Representations" (2026-10, v2 2026-12)

- **Venue:** arXiv only (cs.LG), 36 pages, v2 revised after feedback. Not peer reviewed as far as the record
  shows.
- **Task:** Supervised classification and regression with a single expanded layer `W·σ(Mx)`. The study compares:
  - three ways of building M: learned by SGD, sampled from the data, or random;
  - activations: top-k and block winner-take-all (LWTA) on the sparse side; ReLU, GELU and SiLU on the dense side;
  - binary vs value-passing codes.
- **Data [paper]:**
  - 73 classification and 48 regression OpenML tasks, with 8-120 features and 300-20,000 instances;
  - expansion factors m/d from 1 to 256;
  - k/m up to 10%;
  - 3 splits per configuration.
  - Then an MLP-Mixer on CIFAR-10 and GPT-style Transformers on WikiText-103: widths 128-512, at most 101M
    parameters, 164M training tokens, 5 seeds.
- **Baselines:** Dense layers of **equal width**, so parameters are equal; M is m x d in both. Activity and
  readout cost differ.
  - Paired Wilcoxon tests, equivalence tests (TOST), Bayesian ROPE, and Holm correction.
  - k is tuned on validation for sparse layers only. Section 3.4 removes that advantage by fixing k [paper].
- **Results [paper]:**
  - **Learned vs random M.** Learning adds a median 3.4 accuracy points at m=d. The gain shrinks to 0.13 points at
    m=256d, where it is not significant. Learned M beats data-sampled M at every width, by 0.65-1.68 points.
  - **Top-k with at most 10% active vs ReLU.** From m=2d on, top-k is within 0.7 points of ReLU (0.83 after Holm
    correction). At m=d it is significantly behind.
  - **Binary codes.** A binary EaS code loses at most 0.4 points against its value-passing version. A binary dense
    code loses about 0.4 points at large widths. So binary EaS beats binary dense by about 0.5-0.6 points from
    m=16d (Holm-significant only at 128d and 256d).
  - **Affordable sparsity grows with width.** Within one point of ReLU: 90% sparsity up to m=8d; 97% from
    16-64d; 99% only at 256d.
  - **Deep models with top-k at 10%.** Unchanged within seed noise: Mixer -0.04 points (p=0.95), Transformer -0.1%
    perplexity (p=0.60). At 3% active, accuracy drops 1.8-3.5 points and perplexity rises up to 4.6%.
  - **Speed.** At batch size 1, plain top-k is slower than dense for small layers. For large layers it is up to
    1.8x faster on GPU and 2.5x faster on CPU (appendix M, which I did not read in full).
- **Code:** "Available from the authors on request." Not public [paper].
- **Relation to earlier work:** Agrees with the claim that learned expansions are strongest. It adds a careful
  statement that sparsity itself is nearly free once the expansion is learned and at least 2x wide. It
  contradicts nothing.
- **Wins, by category:**
  - Accuracy: parity with dense layers (not a win), plus a small win for binary EaS over binary dense codes at
    very wide layers.
  - Few-shot or no-forgetting: not tested.
  - Compute: a 1.8-2.5x batch-1 speedup for large layers only. It is in an appendix and not on matched kernels;
    energy is not measured.
- **Evidence: moderate to strong for the parity claim** (121 tasks, paired, with equivalence tests and an honest
  tuning-asymmetry disclosure). **Weak for any efficiency claim.** No public code, and the deep-model checks are
  small.

## 5. arXiv 2602.06175: "Optimal rates for density and mode estimation with expand-and-sparsify representations"

- **Venue:** Peer reviewed, AISTATS 2026 (PMLR v300; OpenReview kHuqnMOJwD).
- **Task:** Theory. A linear function of a random binary EaS code estimates a smooth density on the unit sphere
  at the minimax-optimal rate in the sup norm (l-infinity). Mode estimation is optimal up to log factors [paper].
- **Key condition [paper].** The rates need **m = Θ(n)**: as many expanded units as samples. In effect the code
  is a memory of about one cell per data point [inference]. The results also hold only for data on the sphere
  and do not adapt to intrinsic dimension (stated limitation).
- **Experiments [paper]:** Toy mixtures of two von Mises-Fisher distributions in d=2 and d=3, compared with kNN
  density estimation and kernel density estimation (KDE) by total-variation distance.
  - The EaS estimator is comparable when the density is flat.
  - It needs a larger expansion when the density is peaked, more so as d grows.
  - No speed or memory comparison.
- **Code:** None mentioned.
- **Relation to earlier work:** Extends the line of theory showing that EaS codes are statistically adequate for
  hashing, sketching, function approximation and classification. It says nothing about efficiency against
  standard estimators.
- **Wins:** None empirical. It is an existence and rate result.
- **Evidence: strong as mathematics, irrelevant as engineering evidence.** The m = Θ(n) requirement is the
  practical catch.

## 6. arXiv 2610.41933: "Binary Sparse Codes: Where are we on Energy Efficient Representations?" (2026-10)

- **Venue:** arXiv only (cs.LG), 38 pages. Not peer reviewed.
- **Task:** Compares four ways of producing 1,024-bit codes with exactly 16 active bits on **1,000 MNIST
  training images** [paper]:
  - Dictionary Learning followed by k-winners-take-all;
  - a Gumbel-softmax autoencoder;
  - Competitive Sparse Codes (CSC, Hebbian, block winner-take-all);
  - a random-projection block-winner baseline.
- **Metrics [paper]:**
  - "Sparsity" is measured as the entropy, or uniformity, of bit usage. The activity level is fixed at 16 of
    1,024.
  - Information preservation is measured four ways: class-overlap separation, nearest-impostor margin, kNN class
    agreement (K=30), and rank correlation with pixel-space distances.
- **Results [paper]:**
  - There is a trade-off between uniform bit usage and similarity preservation.
  - CSC is the only method that reaches near-maximal entropy with non-trivial preservation.
  - CSC with Gaussian-placed receptive fields is the only method consistently above the pixel-space kNN
    baseline.
  - The Gumbel autoencoder is best on class-separation metrics at lower entropy.
  - Results are in scatter plots and box plots, with no tables of numbers in the text.
- **Energy:** **Not measured at all**, despite the title. There are no joules, operation counts or hardware
  figures. Energy appears only as biological motivation [paper].
- **Code:** Available by email request only [paper].
- **Conflict of interest [inference].** Two of the three authors created CSC, the method that comes out best. The
  paper declares no conflicts, and nothing in the text acknowledges that tie.
- **Relation to earlier work:** Agrees, with no contradiction, that learned codes preserve similarity better
  than random projection. It does not touch the bits, operations or energy question.
- **Wins:**
  - Accuracy: descriptive similarity preservation only; no downstream task accuracy, retrieval benchmark or
    memory-capacity test.
  - Energy: none measured.
- **Evidence: weak.** One small dataset (1,000 images), one code size, no task-level evaluation, no energy, no
  public code, and the authors evaluate their own method. The metrics framework may be reusable, but the title
  overstates the content.

## 7. arXiv 2509.19351: "The Impact of Structural Changes on Learning Capacity in the Fly Olfactory Neural Circuit" (2025-09)

- **Venue:** arXiv only (q-bio.NC). Not peer reviewed. The authors are a high-school student and a university
  mentor.
- **Task:** A perceptron model of the **larval** mushroom body built from the 2017 larval connectome. It has 40
  projection neurons, 110 Kenyon cells and 18 output neurons, plus one fully connected reference output.
  - Inputs are 10 synthetic odor classes (binomial spike counts).
  - Each output neuron learns a binary target by the delta rule over 5,000 steps, repeated over 20
    realizations [paper].
- **Results [paper]:**
  - Output neurons with few presynaptic Kenyon cells (6 or 17, against a mean of about 46) learn worse.
  - Ablating mature (few-claw) Kenyon cells hurts more than ablating immature ones.
  - Pruning gives similar results.
  - Some PN-to-KC rewiring experiments are reported.
- **Baselines:** None from machine learning. There is no comparison to other architectures and no equal-budget
  control.
- **Code:** None stated.
- **Relation to earlier work:** Biological modeling only. It has no bearing on hashing efficiency.
- **Wins:** Not applicable.
- **Evidence: weak.** A tiny synthetic task, descriptive results, few statistics and no review. It is relevant only
  as a qualitative point: readout neurons need enough inputs.

## 8. From my own sweep: arXiv 2610.36999, "Online gas classification at the edge" (2026-10)

The sweep used four web queries: fly hash and winner-take-all 2026; sparse binary codes, energy and neuromorphic;
insect-olfaction gas sensing; sparse-expansion retrieval with learned binary codes. Other hits were either already
on the list or not fly-inspired. The not-fly-inspired hits were a 2025 survey on learning to hash, learned-hash
retrieval systems, and neuromorphic K-winners memory macros. I did not read those in full, because they test no
fly-style code against a matched baseline.

- **Venue:** arXiv only (cs.ET). From a neuromorphic hardware group (University of Groningen).
- **Task:** Online classification of three gases and their binary mixtures from transient readings of a
  metal-oxide sensor array [paper]:
  - inputs: 136 hand-built features;
  - expansion: a random binary matrix with k-winners-take-all;
  - readout: 1-bit Hebbian.
  - Data: 600 training and 300 test presentations.
- **Results [paper]:**

  | comparison | single gases | binary mixtures |
  |---|---|---|
  | EaS with 1-bit Hebbian readout | 0.881 | 0.645 |
  | linear SVM | 0.923 | 0.563 |
  | EaS with gradient-trained readout (reference) | 0.952 | 0.791 |
  | RBF SVM | 0.940 | 0.800 |

  - The baseline SVMs are reported as single numbers with no spread.
  - **Few-shot:** 0.596 accuracy after 3 labeled exposures and 0.801 after 21, against chance 0.33.
  - **Forgetting:** with a faster learning rate, accuracy declined at large training sizes, attributed to
    interference between stored patterns. That is a forgetting **cost**, not a no-forgetting win.
- **Energy (the only measured number in this whole set) [paper].** The readout ran on the TEXEL mixed-signal chip
  at **482 nJ per inference and 27 µW static power**.
  - The expansion was computed **off-chip**.
  - The on-chip task was a binary hazard test with 50 vs 100 test exposures. A majority-class guess would score
    about 0.667, so the on-chip **74.6%** accuracy is a modest gain over that [inference from the stated split].
  - The claim of a 2 mW end-to-end system against 20 mW on an ARM Cortex-M4 cites earlier work on different
    hardware. It is not a matched measurement of the same model, nor of a non-EaS model on the same chip.
- **Code:** Not stated in the text I read.
- **Evidence: weak to moderate.** The sensing study is real and the energy figure is measured. But the energy
  number has no matched baseline, and the on-chip accuracy is close to the majority-class rate. It is evidence
  that EaS readouts *fit* low-power analog hardware, not that EaS is more efficient than an alternative at equal
  accuracy.

---

## Cross-paper reading

1. **Equal-budget behavior is now settled by two independent 2026 sources [paper, code].**
   - The connectome paper: at equal arithmetic, LSH wins everywhere; at matched storage, one-bit codes win on
     odors.
   - The agent-memory repository: at equal storage, SimHash ties or wins on LoCoMo.
   - FlyHash's quality lead exists only per active unit.
2. **Measured CPU cost goes against FlyHash [paper].** It is 2-5x slower per query than SimHash even with
   sparse-set comparison, and slower than HNSW by orders of magnitude.
3. **Learned beats random again [paper].** The learned-EaS study and the binary-codes comparison both put learned
   expansions ahead of random ones. Random matrices catch up only at very large expansion (256x).
4. **The real new positive result is not about hashing.** A learned top-k layer at 10% activity costs under 1
   accuracy point against an equal-width dense layer, and binary top-k codes lose almost nothing. That is a
   statement about sparse activations in trained networks, with no efficiency measured on matched kernels.
5. **Energy is still unmeasured where it matters.** The only joule figure (482 nJ) covers a readout alone, with
   the expansion done off-chip and no matched baseline.

## Does each paper change the picture?

| paper | review status | changes the picture? | how |
|---|---|---|---|
| 2610.09114 connectome test | arXiv only | No; **strengthens "not effective at equal cost"** | Shows per-operation LSH wins on every dataset and dimension, and storage-matched sign codes win on odors; measured wiring is no better than random |
| 2611.05791 FlyHash agent memory | arXiv only | No; **strengthens "not effective"** for memory stores | Wins per active bit only; loses at equal bytes (derived from its own tables, conceded in repo v2); slower than SimHash; HNSW dominates at 5,000 items |
| 2501.14741 design choices | IJCNN 2024 | Slightly refines "unproven" | Within FlyHash, normalization, hypergeometric sampling and block codes help; block codes are better per stored bit; no external baseline |
| 2610.26470 learned EaS | arXiv only | Yes, modestly: **learned sparse expansion is "effective" for accuracy parity** | Learned top-k at 10% matches dense ReLU from m=2d; binary EaS beats binary dense at very wide layers; efficiency still unproven |
| 2602.06175 density/mode rates | AISTATS 2026 | No (theory) | Statistical adequacy, but needs m = Θ(n) units; no practical efficiency claim |
| 2610.41933 binary sparse codes | arXiv only | No; energy remains **unproven** | No energy measured; one small MNIST subset; authors evaluate their own method (CSC) |
| 2509.19351 larval MB structure | arXiv only | No | Biological toy model; no baselines |
| 2610.36999 gas EaS on neuromorphic chip (sweep) | arXiv only | No; energy still **unproven at matched cost** | First measured joules for an EaS readout (482 nJ), but expansion off-chip, no matched baseline, accuracy near the majority-class rate |

**Net:**
- **Truly effective:** learned expansions; sparse top-k activations at about 10% in *trained* layers, for
  accuracy parity.
- **Not effective:** random FlyHash against dense or sign projections at equal bits or equal arithmetic; FlyHash
  as a memory-store key at small scale, where HNSW or exact search wins.
- **Unproven:** any CPU or energy win from fly-style codes against a matched baseline on the same hardware.
