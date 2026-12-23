# A. Mushroom-body models for similarity search and word embeddings: where they actually win

Research note, 2026-12-22. Scope: FlyHash and its descendants (DenseFly, BioHash, sparse-expansion hashing), FlyVec
word embeddings, the theory papers on random expansion, and the replications and rebuttals I could find.
Everything was read on the web. Nothing was installed or run except text extraction from downloaded PDFs.

Tags: **[code]** I read it in source at a pinned commit. **[paper]** stated by the authors, not checked in code.
**[inference]** my own reasoning from the two.

---

## 0. The one accounting issue that decides most of this

A FlyHash "hash of length k" is k active units out of m (m = 20k or m = 10d, so m is far larger than k). A SimHash
or LSH "hash of length k" is k dense bits. At equal nominal k:

- **Storage is not equal.** Stored as a sparse index list, FlyHash costs about k·log2(m) bits. Stored as a bitmap,
  it costs m bits. SimHash costs k bits. BioHash's authors say this outright (Sec. 2.3) [paper]. For the README
  example in the original code (k = 16, m = 1280), that is about 165 bits versus 16 bits, roughly 10x [inference].
- **Arithmetic is not equal either, in the headline figure.** The Science paper equates operations only in Fig. 2
  (m = 20k: 20k cells × 0.1d additions = 2kd, the same as k dense projections at 2d each). Its headline Fig. 3 uses
  m = 10d, which costs 10d × 0.1d = d² additions. For MNIST (d = 784, k = 4) that is about 615,000 versus 6,272
  operations, **about 98x the LSH budget**, and that is the figure behind the "almost threefold" claim (44.8% vs
  16.0% mAP). The 2026 connectome replication independently gives the same factor, d/2k = 98x [inference from the
  paper text; the connectome paper agrees].
- **Operation counts are not CPU time.** Every implementation I read multiplies by a dense 0/1 matrix with BLAS
  (`np.dot(D, M.T)`, `data@weights`), so the "additions only" saving is never realized, and the exact top-k step
  (argsort or argpartition over m units) is not counted [code].

When storage is matched, the advantage disappears or reverses (Sec. 2.8, 2.9, 2.2 Table 2). When active units
are matched, FlyHash wins clearly. Both observations come from the same experiments.

---

## 1. Per-paper entries

### 1.1 Dasgupta, Stevens & Navlakha 2017, Science 358:793, "A neural algorithm for a fundamental computing problem" (FlyHash)

- **Task:** unsupervised k-NN retrieval. Ground truth is the top 2% (200) Euclidean neighbors in input space;
  predicted neighbors come from Euclidean distance between hashes [paper].
- **Input:** SIFT (d = 128), GloVe (d = 300) and MNIST (d = 784), each a 10,000-item subset. The supplement adds GIST
  (d = 960) [paper; GIST appears in the code].
- **Queries:** the paper says 1,000 random queries drawn from the 10,000 items, 50 trials. The code uses 100 queries
  per trial (`hash.py:139`) [code]. Queries are database items; the query itself is skipped.
- **Arms:** a dense Gaussian projection to k values ("LSH"); a sparse binary projection (each cell samples 10% of
  the inputs); expansion to 20k or 10d cells; top-k WTA versus random tag selection.
- **Baseline tuning:** none. LSH is the plain k-projection version: one table, no multi-probe, no data-dependent
  method, no PQ. The paper names these extensions as future work [paper].
- **Equal memory:** no (see Sec. 0). **Equal compute:** yes in Fig. 2 (m = 20k); no in Fig. 3 (m = 10d).
- **Metric:** mAP over the top-200 lists. The code averages precision only at the ranks where hits occur and
  divides by the number of hits, not by 200 (`hash.py:175-183`) [code]. That is a common hashing convention, but
  it ignores recall, and the 2026 connectome paper reports that this form does not reproduce the published fly
  scores [paper].
- **Size of win:** MNIST, k = 4, m = 10d: 44.8% vs 16.0% mAP. SIFT, k = 4, m = 20k: WTA 32.4% vs random tag
  selection 17.7%. The gains shrink as k grows [paper].
- **Replication:** the active-unit result replicates (Sec. 2.8, 2.9). The equal-storage and equal-operation
  readings do not (Sec. 2.9).
- **Kind of win:** accuracy per active unit. No memory or energy measurement was made [paper].

### 1.2 Sharma & Navlakha 2018, arXiv:1812.01844, "Improving similarity search with high-dimensional LSH" (DenseFly, FlyHash-MP)

- **Task:** the same k-NN protocol, ranking by Hamming distance between binary hashes. Each input vector is
  centered by its own mean, with no other preprocessing [paper; code].
- **Data:** Random U(0,1) (10k × 128), GloVe (10k × 300), LabelMe (10k × 512), MNIST (10k × 784), SIFT-1M (× 128),
  GIST-1M (× 960). Means are over 500 runs [paper].
- **Fairness rule:** equal compute. SimHash gets m bits; FlyHash and DenseFly get 20m projections (WTA factor
  k = 20), or 4m with k = 4 [paper]. **Memory is not equal in Fig. 2 and 3:** DenseFly stores the full 20m-bit
  sign vector, and FlyHash stores m ones out of 20m.
- **Accuracy (unequal memory):** GloVe, m = 64, k = 20, AUPRC: DenseFly 0.395, FlyHash 0.212, SimHash 0.106,
  WTAHash 0.112. On SIFT-1M, DenseFly is 2.6x SimHash [paper].
- **Memory-matched test (Table 2):** SimHash gets k = 4 tables against one DenseFly table, m = 16. Normalized mAP@100
  for DenseFly: GIST-100k 0.947, MNIST 0.996, LabelMe 1.075, GloVe 0.966. **So there is no accuracy gain at
  matched memory.** The reported gains are about 2x query time, 4-5x indexing time and 2-4x memory for the index
  structures [paper]. These times come from Python and NumPy `time.time()` loops (`lshutils.py:286-297`) [code].
- **Baselines:** SimHash, WTAHash, FlyHash. A product-quantization class exists in the code (`lshutils.py:307-337`,
  sklearn KMeans with asymmetric distance), but the paper reports no PQ result [code; paper].
- **Replication:** none independent that I found for DenseFly.
- **Kind of win:** speed of index and query at about equal accuracy, in Python. Not an accuracy win.

### 1.3 Ryali, Hopfield, Grinberg & Krotov 2020, ICML, "Bio-inspired hashing for unsupervised similarity search" (BioHash)

- **Method:** sparse expansion to m units with weights learned by the Krotov-Hopfield local Hebbian rule, then
  top-k WTA. It is data-driven and unsupervised [paper].
- **Task and data:** retrieval where relevance means **same class label**:
  - MNIST: 1,000 queries (100 per class), 69k database and training items, mAP@All.
  - CIFAR-10: 10k queries, 50k database, mAP@1000, on raw pixels and on VGG16 fc7 features (ImageNet-pretrained).
  - GloVe: Euclidean or cosine ground truth, top 50k words, 10k database, trained on the other 40k, mAP@100,
    10 partitions [paper].
- **Activity:** 5% on MNIST and 0.5% on CIFAR. m is set by k and the activity level, for example m = 40 at k = 2 on
  MNIST [paper].
- **Baselines:** LSH, PCAHash, SH, ITQ, FlyHash (0.1 sampling, m = 10d), and published numbers for deep hashing
  (DH, UH-BNN, DeepBit, USDH, SAH, GreedyHash). No PQ, no FAISS, no k-means or class-prototype baseline [paper].
- **Equal memory:** the authors address it. BioHash at k = 2 costs 12 bits (MNIST) or 18 bits (CIFAR) and still
  beats the baselines at k = 16 (16 bits) [paper]:

  | data | BioHash k=2 | ITQ k=16 | FlyHash k=16 |
  |---|---|---|---|
  | MNIST mAP@All (12 vs 16 bits) | 44.38 | 41.23 | 26.29 |
  | CIFAR-10 pixels mAP@1000 (18 vs 16 bits) | 20.47 | 18.67 | 19.32 |
  | CIFAR-10 VGG fc7 mAP@1000 | 57.33 | 47.81 | 44.42 |

- **GloVe, Euclidean, mAP@100:** at k = 16, BioHash 50.32 vs FlyHash 28.12 vs ITQ 19.81. At k = 64, 62.87 vs 54.24
  [paper].
- **Code:** no official release found. The paper links only a baseline (GreedyHash).
- **Replication:** none independent found.
- **My reading:** this is the one bio-inspired retrieval result that survives storage matching. But the main
  benchmarks use class-label relevance, which rewards methods that learn cluster prototypes, and the Hebbian
  winner-take-all rule is close to online k-means. A k-means or nearest-prototype code at equal bits was not
  tested [inference].

### 1.4 Li, Mo, Zhou et al. 2018, NeurIPS, SOLHash ("optimal sparse lifting"), and Sinha & Ram 2020, arXiv:2008.08685 (FlyNN)

- SOLHash learns the sparse lifting matrix. BioHash's Table 6 beats it on the SOLHash protocol (MNIST, top-100
  pixel-space neighbors) at every k, for example 73.07 vs 41.50 at k = 16 [paper, as reported by BioHash].
- FlyNN builds classifiers from per-class FlyHash Bloom filters. The abstract claims parity with k-NN over more
  than 50 datasets, with no numbers on the abstract page. It is a classification result, not a retrieval one
  [paper, abstract only].

### 1.5 Liang, Krotov, Zaki, Cox, Hopfield et al. 2021, ICLR, "Can a fruit fly learn word embeddings?" (FlyVec)

- **Model:** K = 400 cells. The input is a 2·N_voc vector: a context bag-of-words plus a one-hot target word, both
  divided by word frequency. N_voc = 20,000, window w = 11, OpenWebText (about 6B tokens), 15 epochs.
  - Training updates **one winner per sample** (Hebbian), with an optional anti-Hebbian update for a lower-ranked
    unit that is off by default.
  - At inference, the hash is the top-k of the 400 activations [paper; code].
- **Static word similarity (Spearman):** six sets (MEN, WS353, SimLex, RW, RG, Mturk). FlyVec at k = 51 is
  **below 300-d GloVe and word2vec on all six**: for example MEN 56.6 vs 69.5 vs 75.5, SimLex 21.0 vs 31.5 vs 41.7
  [paper].
- **Against binarized GloVe and word2vec (Table 7):** FlyVec wins at k = 4-16. **At k = 64-128 it loses.**
  - RandExp (random expansion plus k-WTA applied to GloVe) reaches MEN 71.6 at k = 128. FlyVec peaks at 56.7.
  - Plain LSH on GloVe reaches 63.4 at k = 128 [paper].
  - Memory is not matched: FlyVec's "k" is k ones in a fixed 400-bit vector, while LSH's "k" is k bits [inference].
  - The similarity score is (n11 + n00)/n for every binary method [paper].
- **Word in context (WiC, accuracy, 5-fold):**
  - FlyVec 57.7 vs BERT-large 61.2, GloVe 54.9, word2vec 51.3, Word2Sense 56.5 [paper].
  - FlyVec's score adds a tuned nearest-neighbor-overlap term (J = α·Jdot + (1-α)·Jnn). The baselines use cosine
    on window averages [paper].
  - The scoring functions are not the same, so part of the gap may come from the scorer [inference].
- **SCWS:** FlyVec 49.1 vs word2vec 56.7 and BERT 56.8. FlyVec loses [paper].
- **Document classification (TextCNN, 20k vocabulary, k = 30):** within about 1 point of GloVe and word2vec, and
  behind BERT. SST-2: 77.1 vs GloVe 78.3 vs BERT 90.8 [paper].
- **Efficiency claim:** 8-25 minutes per epoch on 3x V100, or 25-76 minutes on 44 CPU cores, about 2-3 epochs
  useful. That is set against a quoted "about 24 hours" for GloVe and TPU-days for BERT, taken from other papers
  on other corpora and hardware. **This is not a measured same-hardware comparison** [paper; inference].
- **Memory claim:** binary is "about 3%" of a float vector of the same length [paper]. In practice 400 bits is
  about 4% of 300 float32 values, and storing it as a sparse list (k·9 bits) is smaller still. But GloVe can also
  be binarized, and binarized GloVe at 128 bits beats FlyVec on most sets [inference].
- **Replication:** none independent found.

### 1.6 Bheemadolu & Odhiambo 2026, arXiv:2611.05791, "FlyHash for LLM agent memory"

- **Data:** GloVe-100 (5k items), MiniLM-384 (100 items), sklearn digits (1,797), MNIST (5k). 10 seeds. Pool
  m = 2,000; SimHash gets k bits [paper].
- **Equal active bits:** FlyHash wins all 20 dataset-budget pairs. GloVe mAP@100: 0.196 vs 0.047 at k = 16, and
  0.705 vs 0.469 at k = 256 [paper].
- **Equal storage:** FlyHash loses. GloVe codes take:
  - SimHash: 2-32 bytes per record.
  - FlyHash as a sparse uint16 list: 32-512 bytes.
  - FlyHash as a dense bitmap: about 250 bytes [paper].
- **CPU query time (CPU model not stated):** SimHash is 2-5x faster than the sparse FlyHash and 10-70x faster than
  the dense one [paper].
- **Against FAISS HNSW** (full-precision GloVe, M = 32): efSearch 64 reaches mAP 0.986 at 0.060 ms per query. That
  dominates both hashes on quality and latency at about 1.6x the raw storage [paper].
- **Kind of result:** it confirms the per-active-unit win and refutes memory and latency wins on an ordinary CPU.
  It also states that FlyHash lost under an earlier equal-total-bits protocol [paper].

### 1.7 Senge 2026, arXiv:2610.09114, "A connectome test of the fly hashing algorithm"

- **Data:** SIFT-small, GloVe-300 and MNIST, 10k each, plus DoOR odor mixtures. 1,000 queries, top 2% Euclidean
  ground truth, AP@200, 50 trials, row-centered inputs [paper].
- **Equal k:** the fly hash beats k Gaussian projections. MNIST k = 4: 3.1x AP@200, 1.7x recall [paper].
- **Equal projection arithmetic:** Gaussian projections retrieve better on every dataset and input dimension
  tested [paper].
- **Odors (AP@10):**

  | k | fly | sign LSH, k bits | storage-matched LSH | operation-matched LSH |
  |---|---|---|---|---|
  | 8 | 0.197 | 0.019 | 0.264 (72 bits) | 0.305 |
  | 92 | 0.406 | 0.296 | 0.454 (523 bits) | 0.305 |

  So **storage-matched LSH beats the fly hash** [paper].
- **GloVe:** near chance at short codes for every method, and LSH overtakes the fly hash from about k = 8-16 [paper].
- **Real connectome wiring:** no better than degree-preserving random rewiring. Median change -1.6% over 168
  conditions [paper].

### 1.8 Babadi & Sompolinsky 2014, Neuron 83:1213 (theory)

- **Setting:** clustered inputs, where the noise is the variability within a cluster.
- **Random expansion amplifies noise:** expansion through random feed-forward weights increases the variability of
  the stimuli, and the increase grows as the code becomes sparser. Low input dimension also creates excess overlap
  between stimuli, which caps the benefit.
- **Structured weights fix it:** weights that encode the cluster structure (Hebbian-like) reduce both problems
  [paper, abstract via Europe PMC].
- **Relevance:** this predicts both results above. Random FlyHash helps at very short codes but saturates.
  Learned expansion (BioHash, FlyVec) is where the larger gains appear [inference].

### 1.9 Litwin-Kumar, Harris, Axel, Sompolinsky & Abbott 2017, Neuron 93:1153 (theory)

- **Claim:** for random wiring, the dimension of the expanded code (participation ratio) is maximized at small
  in-degree, about K ≤ 7, which matches Kenyon cells. The performance of a Hebbian readout is formally related to
  dimension [paper, abstract].
- **The flip side:** under supervised plasticity of the input synapses, dense wiring becomes better [paper].
- **Relevance:** sparse random wiring is optimal only when the input weights are not learned. That is consistent
  with BioHash and FlyVec gaining by learning them [inference].

### 1.10 Shen, Dasgupta & Navlakha 2023, Neural Computation 35:1797 (FlyModel, continual learning)

- **Model:** sparse expansion (40x) and top-5% WTA, then partly frozen associative output weights.
- **Inputs are frozen pretrained features:**
  - MNIST-20: 84-d LeNet5 features trained on KMNIST.
  - CIFAR-100: 512-d ResNet18 features (ImageNet) [paper].
- **Class-incremental accuracy:** MNIST-20 after 10 classes: 0.86 vs BI-R 0.77, GEM 0.69, EWC 0.58. Average memory
  loss 0.07 vs 0.24 to 0.42. CIFAR-100: at least 0.15 above the continual-learning baselines and 0.13 below the
  offline model [paper].
- **Baselines** were constrained to the same shallow 3-layer architecture. No nearest-class-mean or prototype
  classifier on the same frozen features was tested. Such a classifier forgets nothing by construction [inference].

### 1.11 Other

- H3D (arXiv:2607.08382, text deduplication): FlyHash was the fastest configuration but sensitive to small lexical
  edits [paper, via search summary; not read in full].
- I found no FlyHash energy measurement in joules, on neuromorphic or ordinary hardware.

---

## 2. What I read in code (file:line@commit)

**A. Original 2017 FlyHash code.** The lab's Bitbucket (`bitbucket.org/navlakha/flylsh`) now returns HTTP 410. I
read the copy in `andrewluetgers/flylsh`, `orig/hash.py` at `7a1210e59a0e16ea7fcf111e94b6dd5e5f51a56f`. Its README
says Navlakha supplied the code; it is Python 2.

1. **The hash is not binary** (`hash.py:267-268`, `:297`). Cell activity is quantized with `floor(K/10)`. The
   hash keeps those integer values at the top-k positions and zeros elsewhere. Distance is L2 (`:120-128`, `:155`).
2. **The "LSH" baseline is not SimHash.** It is k dense Gaussian projections (`:113`), also floor-quantized with
   width 10 and compared by L2. The README sets `-y = -l`, `-w all`. Binary LSH appears only in the supplement
   figures [paper].
3. **Preprocessing changes the ground truth** (`:54-84`):
   - each column is shifted to be non-negative;
   - each row is rescaled to mean 100 and truncated to integers;
   - the true neighbors are then computed on this transformed data, not the raw features.

   The paper says ground truth uses Euclidean distance "between feature vectors". Both arms share the transformed
   ground truth, so this is not biased toward one arm, but it is a different problem from raw-feature search.
4. **Connections:** each cell samples exactly `num_sample` inputs, a fixed in-degree (`:99-109`). WTA is exact top-k
   via `np.argpartition` (`:285`).
5. **Queries:** 100 per trial (`:139`), not the paper's 1,000. NUM_NNS = max(10, 2% of N) (`:249`). 50 repeats
   (`:212`). Fixed seed 10301949 (`:9-10`).
6. **mAP** divides by the number of hits (`:175-183`). A query with one hit at rank 1 scores 1.0.
7. **README example:** SIFT, `SB12`, 1280 cells (10d), k = 16. That is 1280 × 12 = 15,360 additions against
   16 × 256 = 4,096 operations for LSH, so 3.75x more arithmetic for the fly.
8. **The projection is a dense float matmul** (`:260`), so the theoretical savings are not realized.

**B. Sharma & Navlakha code:** `dataplayer12/Fly-LSH`, `lshutils.py` at `23f8975ce6970ea148935e3e59cca9c15e6019ac`.

1. **FlyHash** (`:422-453`):
   - fixed in-degree, `int(sampling_ratio*d)` per cell, chosen by argsort of uniform noise (`:437-442`);
   - binary hash by exact top-k argsort (`:446-449`);
   - input rows centered by their own mean (`:435`).
2. **DenseFly** (`:578-600`) uses **Bernoulli** sampling (`weights > 1-sampling_ratio`, `:593`), not fixed
   in-degree. That matches the paper's Lemma 1, which assumes a binomial distribution, while FlyHash keeps fixed
   in-degree. Its hash is the sign of **all** mk activations (`:596`), so it stores mk bits.
3. **The SimHash baseline** (`:103-116`) uses `np.random.random` weights, uniform on [0,1), not Gaussian. Because
   the rows are mean-centered, x·1 = 0, so this works as a centered uniform projection. It is valid, but it is not
   the Gaussian projection the paper describes.
4. **Sizes in `test.py:10-11`:** LSH k = 16 bits; flylsh k = 16 active out of 20 × 16 = 320.
5. **AP** (`:145-150`) is the mean over i of |pred[:i] ∩ truth[:i]|/i. That is a list-overlap score, not standard
   AP. It is used for all arms.
6. **Queries are database items** with the query excluded (`:126-127`). Ground truth is L2 on the centered data
   (`:131-137`).
7. **A PQ class exists** (`:307-337`) but the paper reports no PQ result.
8. **Timing** is wall clock inside NumPy loops (`:286-297`, `:401-413`).

**C. FlyVec:** `bhoov/flyvec` at `d1a7aa396ef4a44be0cbef8e557a1968f5e8b494`.

1. **Static embedding** (`flyvec/core.py:165-185`): a word's static embedding is the synapse column for the
   target half of the input (`self.synapses[:, n_vocab + tok_id]`, `:179`). It is not the network's response to a
   context.
2. **Hash** (`core.py:139-163`): top-k of the 400 values, with the threshold midway between the k-th and (k+1)-th
   value (`:157`). That is exact top-k except for ties.
3. **Synapse normalization disagrees between two paths.** The constructor default is `normalize_synapses=True`
   (`:42`), but `from_config` defaults it to False when the config omits it (`:75`). So the default loader may skip
   L2 normalization of the synapses.
4. **Unknown words** get an all-zero vector (`:120-125`).
5. **Training defaults** (`train_flyvec.py:38-46`, `:56`): W = 11, hid = 400 ("Do not change"), lr 0.002,
   **delta = 0** (anti-Hebbian term off), 15 epochs, batch 10,000, frequency scaling on.
6. **CUDA kernel** (`flyvec/src/cuda_funcs.cu`, same commit):
   - input weights are scaled by `inv_frequency_scaling` (`:290-304`);
   - the update adds the input to the **single winner** row `max_IDs[c][0]` and subtracts `delta × input` from the
     m-th ranked row `max_IDs[c][1]` (`:579-588`, `:604-614`).

   So training is winner-take-1 Hebbian learning, close to online spherical k-means over context windows.

**D. BioHash:** no official code found. Claims are paper-only.

---

## 3. Paper-only claims (not verified in code or by independent replication)

- BioHash's numbers in every table, including the equal-storage win at k = 2.
- FlyVec's WiC 57.7 and the document-classification numbers. The evaluation scripts are not in the repository.
- FlyVec's training-time advantage over GloVe and BERT. It is quoted from other papers' hardware and corpora.
- DenseFly's 2x query time, 4-5x indexing time and 2-4x memory (Table 2). The Python timing harness is in the repo,
  but the table's drivers are not ("helper scripts will be added soon" in the README).
- The Science paper's 1,000 queries and the supplement's binary-LSH figures (S2-S3). The code available to me does
  100 queries and no binary LSH.
- The 2026 agent-memory and connectome results. I read only the papers, not their code.
- FlyModel's continual-learning numbers.

---

## 4. My inference

1. **The robust finding is narrow.** If the scarce resource is the number of active units per item (spikes,
   active memory cells, nonzero entries touched per comparison), random sparse expansion plus exact top-k beats k
   dense random projections, by about 2-4x mAP at k ≤ 16. Five independent codebases agree: the original, Sharma,
   BioHash's baselines, the agent-memory paper and the connectome paper.
2. **It is not a win per stored bit or per CPU operation.** At matched storage it ties or loses:
   - DenseFly matches SimHash at equal memory (Sharma Table 2).
   - Storage-matched LSH beats the fly hash (connectome Table II).
   - FlyHash codes are 16x larger than SimHash codes (agent-memory paper).

   At matched arithmetic, Gaussian projections win (connectome paper). On an ordinary CPU, bit-packed Hamming
   distance (SimHash) is faster than sparse-set intersection. HNSW beats both on quality and latency.
3. **The headline Science figure confounds expansion with extra compute** (m = 10d is up to ~98x the LSH
   arithmetic). The "fair compute" framing holds only for the m = 20k figure.
4. **Learned expansion is the real lever.** This is what Babadi & Sompolinsky and Litwin-Kumar predict. BioHash
   (Hebbian) beats ITQ even at equal bits. But it was tested on class-label relevance, without k-means or PQ
   baselines, so how much of the gain comes from "MB-like" rather than "prototype-like" learning is open.
5. **FlyVec is a fair "it works" result, not a "it wins" result.** Its binary codes trail dense word2vec and
   GloVe, beat binarized baselines only at very short codes (k ≤ 16-32), and lose to random-expansion-plus-WTA on
   GloVe at longer codes. Its compute claim is not measured on shared hardware.
6. **Continual learning is the most plausible place for an MB advantage.** Sparse expansion, a fixed random
   encoder, top-k and local, partly frozen readout updates is the structure that makes few-shot, low-forgetting
   associative memory work. But the evidence uses frozen pretrained features and weak baselines; a
   nearest-class-mean comparison is missing.
7. **For REI:** an MB-style index is worth considering only if the cost model counts active units, or needs
   append-only, interference-free storage of new items with local updates. It should be benchmarked at matched
   bytes and matched CPU time against SimHash, PQ and HNSW, plus a k-means or prototype baseline for any learned
   variant.

---

## 5. Verdict table

| claim | status | conditions that must hold |
|---|---|---|
| Sparse random expansion + exact top-k beats k dense random projections in k-NN retrieval | **truly effective** | Compared per active unit (k winners vs k projections); short codes (k ≤ 16-32); exact top-k; fixed or near-fixed sparse in-degree around 10%; row-centered or mean-equalized inputs. Replicated by 4+ groups. |
| The same, at equal stored bits | **not effective** | Ties or loses: DenseFly ≈ SimHash at matched memory; storage-matched LSH beats the fly hash; FlyHash codes are 16x larger. |
| The same, at equal arithmetic | **not effective** | The Science headline used ~98x the ops (m = 10d). Op-matched Gaussian projections win in the connectome paper. Op savings are never realized with BLAS. |
| FlyHash faster or more energy-efficient on an ordinary CPU | **not effective / unproven** | SimHash is 2-70x faster in the 2026 measurements. No joule measurements exist anywhere. The hypothetical win needs hardware where cost scales with active units (neuromorphic, event-driven), and that is untested. |
| FlyHash vs PQ / IVF-PQ / HNSW / FAISS | **not effective (HNSW); unproven (PQ)** | HNSW dominates (agent-memory paper). No published PQ comparison exists, despite a PQ class in the Sharma code. |
| DenseFly multi-probe: same mAP with faster index and query | **unproven** | Python-only timings; drivers not released; no independent replication. |
| Real connectome wiring better than random | **not effective** | -1.6% median against degree-preserving random rewiring. |
| BioHash (learned sparse expansion) beats ITQ, SH, deep unsupervised hashing | **plausibly effective, unproven independently** | Holds even at equal bits (k = 2, 12-18 bits vs k = 16, 16 bits), but only with class-label relevance or GloVe; activity of 0.5-5%; no code, no replication, no k-means or PQ baseline. |
| FlyVec binary embeddings competitive with word2vec, GloVe or BERT | **not effective** for accuracy | Below dense GloVe and word2vec on all six similarity sets; below BERT on WiC, SCWS and classification. |
| FlyVec beats binarized GloVe and word2vec | **effective only at very short codes** | k = 4-16. At k = 64-128, RandExp, LSH or PCAH on GloVe win; memory not matched. |
| FlyVec trains much cheaper than GloVe or BERT | **unproven** | Hours on 3x V100 vs numbers cited from other papers; not measured on shared hardware or a shared corpus. |
| Sparse expansion + associative readout reduces catastrophic forgetting | **plausibly effective, unproven against the right baseline** | Frozen pretrained features; baselines constrained to a shallow network; no nearest-class-mean or prototype baseline. |
| Random expansion amplifies input noise; learned (structured) expansion is needed for large gains | **theory, consistent with all data above** | Babadi & Sompolinsky 2014; Litwin-Kumar 2017 (sparse in-degree is optimal only without input plasticity). |

## Sources

- Dasgupta, Stevens & Navlakha 2017: https://cseweb.ucsd.edu/~dasgupta/papers/fly-lsh.pdf
- Original code copy: https://github.com/andrewluetgers/flylsh/blob/7a1210e59a0e16ea7fcf111e94b6dd5e5f51a56f/orig/hash.py
- Sharma & Navlakha 2018: https://arxiv.org/abs/1812.01844
- Sharma & Navlakha code: https://github.com/dataplayer12/Fly-LSH/tree/23f8975ce6970ea148935e3e59cca9c15e6019ac
- Ryali et al. 2020 (BioHash): https://arxiv.org/abs/2001.04907
- Liang et al. 2021 (FlyVec): https://arxiv.org/abs/2101.06887
- FlyVec code: https://github.com/bhoov/flyvec/tree/d1a7aa396ef4a44be0cbef8e557a1968f5e8b494
- Bheemadolu & Odhiambo 2026: https://arxiv.org/abs/2611.05791
- Senge 2026: https://arxiv.org/abs/2610.09114
- Babadi & Sompolinsky 2014: doi:10.1016/j.neuron.2014.07.035 (abstract via Europe PMC)
- Litwin-Kumar et al. 2017: https://pmc.ncbi.nlm.nih.gov/articles/PMC5379477/
- Shen, Dasgupta & Navlakha 2023: https://cseweb.ucsd.edu/~dasgupta/papers/SDN23.pdf
- Sinha & Ram 2020: https://arxiv.org/abs/2008.08685
- H3D 2026: https://arxiv.org/abs/2607.08382
