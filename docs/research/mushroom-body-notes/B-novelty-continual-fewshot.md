# B. Mushroom-body models: novelty detection, continual learning, few-shot and one-pass classification

Research note, 2026-12-22. Scope: where computational models of the insect mushroom body (MB) actually beat
standard methods, and under what exact conditions. Every claim carries a tag:

- **[code]**: I read it in source code via the web (file:line@commit, or notebook cell.line@commit).
- **[paper]**: stated in the paper (or its HTML/abstract). I did not verify it in code.
- **[inference]**: my own reading or reasoning. Not stated by the authors.
- **[3rd-party]**: an unreviewed third-party repository or a later paper's reimplementation.

Nothing was downloaded, installed or run. Code was read as raw files through the GitHub web API. Some PDFs
(PNAS, MIT Press) returned 403, so I used PMC, arXiv/ar5iv HTML and abstracts. The Huerta and Nowotny 2009 full
text was unreachable, so that entry is thin and labeled as such.

---

## 1. Dasgupta, Sheehan, Stevens & Navlakha 2018, PNAS, "A neural data structure for novelty detection" (fly Bloom filter, FBF)

**Mechanism [paper].** Input goes through a sparse binary random projection into m Kenyon cells (KCs). A
winner-take-all (WTA) step keeps the top k as a binary tag. Each KC-to-MBON-alpha'3 weight starts at 1. Storing an
item multiplies the weights of its active KCs by a decay factor delta; inactive KCs recover by epsilon. The novelty of a
query is the mean weight over its k active KCs, scaled to [0, 1]. With delta = 0 and epsilon = 0 this is a binary
filter.

**Task and ground truth [paper].** The task is graded novelty, not novel/familiar classification. Ground truth is the
distance from the query to its nearest stored item. The metric is the Pearson correlation between predicted novelty and
that nearest-neighbor distance, with 10-fold cross-validation.

**Datasets [paper]:**

| dataset | n items | dim |
|---|---|---|
| fly odors (ORN responses) | 110 | 24 |
| primate face-patch responses | 2,000 | 99 |
| SIFT descriptors | 5,000 | 128 |
| MNIST | 5,000 | 784 |
| random exponential data | 1,000 | 20 |

**Settings [paper].** m = 30n KCs (repeated at m = 10n, reported as similar in the SI), with k between 5 and 50. The
main text does not give the projection density for the benchmarks.

**Baselines [paper].** (a) A traditional Bloom filter with random hashes, which is distance-insensitive by design. (b)
A locality-sensitive Bloom filter (LSBF; Hua et al.; Kirsch and Mitzenmacher). All filters use the same m. That is the
only memory equalization the paper states.

**Results [paper]** (correlation, fly vs LSBF, m = 30n):

| dataset | fly | LSBF |
|---|---|---|
| odors (k = 40) | 0.657 ± 0.06 | 0.537 ± 0.08 |
| faces | 0.508 ± 0.03 | 0.404 ± 0.03 |
| SIFT | 0.535 ± 0.03 | 0.345 ± 0.03 |

The traditional Bloom filter scores about 0.00 everywhere, for example 0.002 on SIFT. For MNIST and the exponential
data the text says only that the fly filter outperforms or ties, with no numbers. The paper's biological evidence is
that KC overlap predicts recorded MBON-alpha'3 novelty responses across odor pairs (r = -0.94).

**Code.** The paper links no code repository; Algorithms S1-S3 are in the SI. I found no official repository.

**What I read in third-party code** (fly-novelty-scada, `src/fly_novelty/novelty.py@4d25aef48de0ab781d6612dcc56f7f158431b6da`):

- Weights start at 1: `self.w = np.ones(n_kc)` (L65) [code].
- Active KCs decay multiplicatively (L82) [code].
- Recovery is applied lazily, as eps times elapsed time on read (L66, L70, L83). Storing an item costs O(k) [code].
- Novelty is the mean weight over the tag (L73) [code].
- WTA uses `argpartition` (L41-47) [code].

This matches the paper's description [inference].

**Skeptical reading [inference]:**

- The baselines are other Bloom filters. The task (graded distance to the nearest stored item) is something a
  distance-insensitive Bloom filter cannot do by construction, so the 0.00 score is a strawman. The informative
  comparison is LSBF, where the win is +0.10 to +0.19 in correlation.
- Missing baselines include exact nearest-neighbor distance and approximate NN (LSH, product quantization) at equal
  bits. The kNN distance to a training set is a standard novelty score: exact NN gets r = 1 by definition, at the cost
  of storing all items. A fair claim is "better than LSBF at m = 30n bits". That is about 30 bits per stored item,
  which is not tiny.
- Correlations of 0.5 to 0.66 mean the filter is a coarse novelty estimate, not an accurate one.
- No AUROC or false-positive rate is reported, and there is no anomaly-detection benchmark.

**Independent tests of fly novelty detectors** (both unreviewed, both negative):

- **Wind-turbine SCADA faults** [3rd-party] (fly-novelty-scada README@4d25aef):
  - Benchmark: CARE-to-Compare, 95 datasets.
  - CARE score: FlyWire-wired fly 0.30; FlyHash or shuffled wiring 0.41 to 0.44; z-score 0.48, PCA 0.50, isolation
    forest 0.45, autoencoder 0.49, kNN 0.51 (random is about 0.5).
  - The stated cause is saturation. About 30,000 stored rows with 118 active cells each fill all 2,364 KCs, and a
    stronger version of a known deviation activates already-familiar cells.
  - On synthetic temperature faults it ranked second to PCA with fewer false alarms (17% vs 41%).
  - Cost: about 38 kB of state and about 0.5 ms per sample including learning.
- **LHC anomaly detection** [3rd-party] (flyad README@c181d68e61b33ab46c520f06ab01095357eef3a6):
  - One-class training on 600k background events.
  - AUC: fly 0.7075, Gaussian/Mahalanobis 0.7372, autoencoder 0.7407.
  - Tail: at background efficiency 1e-3 the fly is below chance.
  - The fly has 0 trainable parameters but stores 2,000 data-dependent counts. The measured connectome performs the
    same as a degree-matched random matrix.

---

## 2. Shen, Dasgupta & Navlakha 2023, "Algorithmic insights on continual learning from fruit flies" (FlyModel)

Published as "Reducing catastrophic forgetting with associative learning: a lesson from fruit flies", Neural
Computation 35(11), 2023. arXiv 2107.07617.

**Task [paper].** Class-incremental learning (no task ID at test), single pass over the data.

**Benchmarks [paper]:**

- **MNIST-20.** MNIST plus Fashion-MNIST, 20 classes, 10 tasks of 2 classes, about 6,000 training images per class.
  - Inputs are not pixels. Each image is encoded by the 84-dimensional penultimate layer of a LeNet5 trained on
    KMNIST (a different dataset).
- **CIFAR-100.** 100 classes, 25 tasks of 4 classes, about 500 training images per class.
  - Inputs are 512-dimensional penultimate features of a torchvision ResNet18 pretrained on ImageNet.
- **Both.** The feature extractor is frozen and is not counted in memory or compute. All methods get the same features.

**FlyModel [paper]:**

- Expansion: 84 to 3,200 KCs, or 512 to 20,000.
- Fixed sparse binary random projection: 10 or 64 inputs per KC.
- Top 5% (MNIST-20) or top 1% (CIFAR-100) of KCs kept.
- Min-max normalization of the active KCs.
- Learning updates only the target-class MBON row: w += beta * phi, clipped to [0, 1], with alpha (decay) = 0.
- beta = 0.01 or 0.2.

**Baselines [paper].** EWC, GEM, BI-R (generative replay), Vanilla, and an Offline upper bound. All are one epoch,
with "grid search" stated. iCaRL and SI are not compared. The non-BI-R baselines use the same 1-hidden-layer
architecture as FlyModel, trained by backpropagation.

**Results [paper]:**

| MNIST-20 after 5 tasks | accuracy |
|---|---|
| FlyModel | 0.86 |
| BI-R | 0.77 |
| GEM | 0.69 |
| EWC | 0.58 |
| Vanilla | 0.19 |

- MNIST-20 final: FlyModel 0.75, at least 0.19 above every continual baseline and 0.11 below Offline.
- CIFAR-100 final: FlyModel 0.41, at least 0.15 above the baselines and 0.13 below Offline.
- Ablation, sparse coding plus partial freezing vs sparse coding plus logistic regression: 0.75 vs 0.54 (MNIST-20)
  and 0.41 vs 0.21 (CIFAR-100). Dense coding averages 0.07.
- Average memory loss: FlyModel 0.07; GEM 0.24; EWC 0.27; BI-R 0.42.

**Code.** The paper has no code statement. The original experiment notebooks appear to be vendored, unchanged as far as
I can tell, in the SDM paper's repository: `TrentBrick/SDMContinualLearner@948cac164af7ad02c8757d4f9f79a2f565eb6080`,
folder `FlyModel/`. It contains Figure notebooks, GEM, EWC and BI-R baselines, and `perceptron-V1..V4`. This is my
best guess at the authors' code; it is not confirmed as identical to what produced the published figures.

**What I read in code** (`FlyModel/fly_model_cifar100_with_errorbars.ipynb@948cac1`):

- **Projection.** `generate_transformation_matrix` (cell 3, lines 1-7) places exactly `n_response` = 64 ones per KC
  row (cell 9) [code].
- **Top-k.** `get_KC` (cell 3, lines 8-14) applies ReLU at thresh 0, keeps values at or above the 99th percentile of
  that sample's 20,000 KC values, then divides by the max [code].
  - So "min-max normalization" is in practice division by the max. The min is 0 after zeroing [code]. Top-k is a
    per-sample quantile, which can admit ties [code].
- **Input normalization.** Per-sample min-max scaling of the ResNet18 features (cell 7) [code]. Features are loaded
  from `cifar100_train_resnet18.csv` (cell 6) [code].
- **Learning** (cell 4, lines 1-12). Weights start at zeros. For each class in a task, the class row gets
  `lr * sum of KC codes over all training samples of that class`, then `weights[weights>1] = 1` [code].
- **Evaluation** (cell 10). Each task's 4 rows are trained only on that task's data, then concatenated. Prediction
  is argmax over all seen classes on every seen task's test set [code].
- **Seeds and passes.** 5 seeds regenerate R. There is no epoch loop [code].
- **MNIST-20 notebook** (`fly_model_MNIST20_with_errorbars.ipynb@948cac1`): n_kc = 3200, n_orn = 84,
  n_response = 10 (cell 11), quantile 0.95 (cell 6, line 19), lr = 0.01 (cell 12, line 6) [code].

**EWC baseline notebook** (`EWC_facebook_cifar100_with_errorbars.ipynb@948cac1`):

- `n_hiddens: 20000`, `n_layers: 1` (cell 7, lines 3-4); lr 1e-3, `memory_strength: 1.0`, `n_memories: 10`
  (cell 7, lines 5-7); batch 64; exactly one epoch (cell 7, line 16); no grid-search code [code].
- The paper's Methods report EWC memory strength 1000 and n memories 1000 [paper]. This is a paper/code discrepancy.
  The vendored notebook may be a different version from the one behind the figures [inference].

**What the code implies [inference]:**

1. **Forgetting is prevented structurally.** A class row is written only by that class's data and never touched again.
   The only interference is competition at the argmax. Any per-class model has the same property: nearest class
   mean (NCM), per-class Bloom filters, streaming LDA with a shared covariance, or kNN. The paper itself proves the
   MBON weights converge toward the class mean. FlyModel is essentially an NCM or count classifier on a 40x sparse
   random expansion of pretrained features.
2. **The weights saturate.** With lr = 0.2 and about 500 samples per class (CIFAR-100), and lr = 0.01 with about 6,000
   (MNIST-20), any KC active in more than a handful of a class's samples is clipped to 1. Each class row then behaves
   close to a binary "union of KCs seen for this class": a per-class Bloom filter, much like FBFC in section 6.
   Accuracy then depends on the clip and on per-class sample counts. This is a hidden sensitivity to class imbalance.
3. **It is online-equivalent.** Increments are nonnegative, so clipping after summing equals clipping after each
   sample. Training is order-free and one-pass.
4. **The baselines were handicapped.** Backprop baselines get one epoch at lr 1e-3 on a 20,000-unit hidden layer,
   which is likely under-trained. The strongest standard baselines for frozen features are missing: NCM, streaming LDA
   (Hayes and Kanan 2020), kNN, ridge regression on random features (RanPAC). They are the fair comparison.
5. **There is a multi-epoch failure mode.** The Discrete Key-Value Bottleneck paper (arXiv 2207.11240, appendix D.2)
   trained FlyModel for 2,000 epochs per split on ConvMixer features [3rd-party]. It reports strong forgetting, with
   accuracy staying very low (qualitative, no number). With alpha = 0 and clipping, repeated passes drive all class
   rows to 1 on shared KCs [inference]. The method is a one-pass method only.

**Independent reimplementation (Bricken et al., ICLR 2023, "Sparse Distributed Memory is a Continual Learner")
[3rd-party, paper]:**

- **Setting.** Class-incremental, no replay. Main inputs are 256-dimensional frozen ConvMixer embeddings pretrained on
  ImageNet32. FlyModel gets one epoch; the other methods get 2,000 epochs per task.
- **Split CIFAR-10, 10K neurons:**

  | method | accuracy |
  |---|---|
  | FlyModel | 0.82 |
  | SDMLP | 0.71 |
  | MAS | 0.67 |
  | EWC | 0.65 |
  | SI | 0.44 |
  | SDMLP+EWC | 0.86 |
  | Oracle | 0.93 |

- **Split CIFAR-10, 1K neurons:** FlyModel 0.70, tied with SDMLP.
- **Split CIFAR-100:** FlyModel 0.58 at 10K (best in that setting; oracle 0.72) and 0.36 at 1K.
- **Split MNIST, raw pixels, no pretraining:** 0.91 at 10K and 0.77 at 1K.
- **Split FashionMNIST:** 0.76 at 10K and 0.67 at 1K.
- **Raw CIFAR pixels:** FlyModel was not run. The authors say it needs preprocessed embeddings.
- **Takeaway.** The large jump from 1K to 10K KCs shows that performance depends on expansion size.

This independently replicates "FlyModel beats regularization CL baselines in one pass on frozen features". It does not
test it against NCM or SLDA [inference].

For scale [inference, approximate]: NCM on raw MNIST pixels is roughly 82% and 1-NN roughly 97%. FlyModel at 0.91 on
class-incremental raw Split MNIST is between the two.

---

## 3. Delahunt & Kutz 2019, Neural Networks, "Putting a bug in ML: the moth olfactory network learns to read MNIST" (MothNet)

**Task [paper].** "vvMNIST": MNIST cropped, downsampled to 12x12, and vectorized to the 85 highest-valued pixels.
Spatial structure is discarded. 10 classes.

**Model [paper].**

- Architecture: 85 antennal-lobe (AL) units, 2,550 MB units, 10 extrinsic readout neurons (ENs).
- Dynamics: time-stepped stochastic differential equations (SDEs).
- Learning: Hebbian (delta w = gamma times pre times post) on AL-to-MB and MB-to-EN weights, gated by octopamine
  during training. There is decay on inactive MB-to-EN weights, no backprop and no objective.
- Training samples: N = 1 to 20 per class. Optimal MB sparsity is about 5 to 20%.

**Results [paper].**

- 1 to 10 samples per class gives about 70 to 80% with the log-likelihood readout, plateauing around 75%.
- At N < 10, MothNet (log-likelihood) beats nearest neighbor, SVM and a neural net substantially.
- At N of about 30 to 100, those methods pull ahead.
- With a softmax readout that needs no validation set, MothNet is about equal to a neural net from N = 1 onward. At
  N = 1, 47% (vvMNIST 10-way one-shot), vs about 44% for a Siamese net.
- Omniglot 20-way one-shot: log-likelihood 65%, softmax 31%; Siamese 58%, MANN 61%. The baselines used about 24,000
  pretraining samples; MothNet used none.
- The CNN baseline used full 28x28 MNIST, so it is not like-for-like.

**What I read in code** (`charlesDelahunt/PuttingABugInML@053cf69868c94b90cc224074033c14be83952712`, MATLAB):

- **Run script** (`runMothLearnerOnReducedMnist.m`): trPerClass = 3 (about L45), numSniffs = 2 (about L46),
  valPerClass = 15 (about L67), numRuns = 1 (about L40) [code]. Post-training "val" digits come from indices 301:400
  (about L106) [code]. Line numbers were counted by the fetch tool and may be off by 1 or 2.
- **Log-likelihood readout** (`supportFunctions/classifyDigitsViaLogLikelihood_fn.m`): per-class EN response mean and
  std come from postMeanResp and postStdResp, which the file's header (about L6) calls the post-training (val) digit
  response distributions (loaded at about L50-51) [code]. It scores the post-train (val) digits selected at about
  L35-40 [code].
- **Where the statistics come from** (`supportFunctions/viewENresponses_fn.m`): postMeanResp and postStdResp are the
  mean and std over all post-training, no-octopamine puffs of each class (about L121, L149, L151) [code].
- **[inference]** The class-conditional statistics are therefore estimated on the same 15-per-class labeled digits
  that are then classified. That is transductive use of test labels.
  - The paper itself concedes the log-likelihood readout uses validation-set statistics and is impractical for true
    few-shot use.
  - So the headline "70-80% from 1-10 samples" effectively uses 15 extra labeled examples per class. The leakage-free
    number is the softmax readout: about 47% one-shot on vvMNIST, about equal to a small neural net.
- **Baselines** (`runOtherAlgorithms/runNearestNeighborAndSvmOnReducedMnist.m`) [code]:
  - 1-NN with standardization (L24, L170).
  - SVM via `fitcecoc` with MATLAB's default kernel (linear for `templateSVM`). The Gaussian kernel is commented out
    as worse (L196). Box constraint is fixed at 1e1 (L28), and automatic hyperparameter optimization is commented out
    (L197).
  - trPerClass is fixed per run (L20). The paper says the box constraint was swept per N; the template code's
    suggested value for N = 3 (1e4, L29) differs from the hard-coded 1e1. That is a minor paper/code discrepancy:
    sweeps were apparently done by editing and re-running.
- **Neural net** (`runOtherAlgorithms/runTensorflowNeuralNetOnReducedMnist.py`) [code]:
  - One hidden layer of 85 ReLU units with dropout 0.7 (L288-296); Adam at lr 0.01 (L50, L307); 50 epochs (L51);
    trainPerClass = 1 (L22).
  - The learning-rate sweep is commented out (L49).
  - All baselines use the same 85 features (L39, L77) [code].

**Skeptical reading [inference]:**

- The win is real only at N < 10 per class on a deliberately degraded 85-dimensional MNIST, with simple baselines
  (1-NN, linear SVM, a small NN). Even there it depends on a readout that peeks at labeled post-training data.
- There is no comparison to data augmentation or to a prototype (NCM) classifier on the same 85 features.
- The SDE simulation cost is not reported.

### 3b. Delahunt & Kutz 2019, "Insect cyborgs: bio-mimetic feature generators improve ML accuracy on limited data"

**[paper]**

- **Setup.** MothNet's 10 readout outputs are appended to the 85 vvMNIST features, or 120 vvOmniglot features with
  10 random classes. These feed 1-NN, SVM or a one-hidden-layer NN. N runs 1 to 100 (MNIST) or 1 to 15 (Omniglot),
  with 13 runs per point.
- **Relative error reduction:** 20 to 60% on average; more than 50% for NNs with baseline accuracy above 80% on
  vvMNIST; about 20% (NN), 60% (SVM), 30% (neural net) on vvOmniglot.
- **Data savings.** MothNet plus NN at N = 30 matches the NN alone at N = 100 (79%).
- **Other feature generators.** PCA or PLS to 10 modes, NN log-outputs, and an NN pretrained on vvOmniglot were mostly
  worse, with exceptions (NN at N = 1: pretraining 15% vs MothNet 4%; SVM at N = 2: PCA 12.2% vs MothNet 0.8%).
- **[code]** The cyborg scripts live in `insectCyborgScripts/` at the same commit. I did not read them line by line,
  so I cannot say whether the cyborg features used the same validation-statistics readout.
- **[inference]** If the appended features come from the log-likelihood readout, they carry information from the
  extra labeled digits. Check `runMothLearnerOnReducedMnistForUseInCyborg.m` before trusting the gains.
- **[inference]** The cyborg MothNet is trained on the same N samples, so the readouts act as a learned 10-dimensional
  class-evidence feature. The comparison to PLS (also supervised) is the fair one, and MothNet mostly wins it.

---

## 4. Huerta & Nowotny 2009, Neural Computation 21(8), "Fast and robust learning by reinforcement signals: explorations in the insect brain"; Huerta et al. 2012, "Inhibition in multiclass classification"

The full texts were unreachable (403). What follows is from abstracts and from citing papers.

- **[paper, via Delahunt and Kutz]** A stand-alone honeybee MB model (no AL, no octopamine dynamics) was trained on
  vectorized MNIST. It needed 200 to 2,000 samples per class to pass 80% accuracy.
  - The learning rule is a Hebbian rule gated by a reinforcement signal, an early three-factor rule.
  - High KC sparsity focuses learning on the trained class.
  - It is robust to damage of sensory structures.
- **[paper, abstract] Huerta et al. 2012** cast MB output competition (unselective inhibition) as a multiclass SVM.
  - It is more robust across hyperparameters under leave-one-out evaluation, and Bayes-consistent for 3 classes.
  - It helps mainly when labeled examples are scarce.
  - On larger datasets it shows no significant advantage over other multiclass SVMs.
- **[paper, title only]** Nowotny and Huerta, CISS 2012, "On the equivalence of Hebbian learning and the SVM
  formalism". Not read.
- **[inference]** This line of work supports "MB is a large-margin, SVM-like classifier on a random sparse
  expansion". It does not claim to beat SVMs. Its MNIST accuracy (around 80% with hundreds of samples per class) is
  far below standard methods.
- **Uncorroborated.** A 2021 single-author conference paper (Yanguas-Gil, arXiv 2104.04121) is cited as reaching 95%
  on MNIST with 5,000 KCs. I could not read its details.

---

## 5. Ardin, Peng, Mangan, Lagogiannis & Webb 2016, PLoS Comput Biol (MB as familiarity/novelty memory for ant routes)

- **[paper, abstract]** A spiking MB model with one-shot learning of sparse KC codes (depression of KC-to-MBON
  synapses) acts as a familiarity detector for route views. Theoretical capacity is "hundreds of independent images".
- **[inference]** This is a one-class familiarity task with a fixed, modest capacity. It is consistent with the
  saturation failure in the SCADA test above: an MB familiarity store works for hundreds of distinct items, not tens of
  thousands of correlated ones.

---

## 6. Sinha & Ram 2021 (KDD), "Fruit-fly inspired neighborhood encoding for classification" (FBFC; arXiv 2008.08685)

- **Method [paper].** One fly Bloom filter per class, built in a single pass from binarized FlyHash codes. Prediction
  is the class with the lowest novelty. FBFC* adds a decay c < 1 and is much better than binary.
- **Baselines [paper].** kNN with k tuned in 1 to 64; per-class centroid (CC1); k-means prototypes (CC); a SimHash
  Bloom filter; single-epoch logistic regression and MLP with large configuration searches.
- **Vision results [paper]** (test accuracy, %, flattened pixels):

  | method | MNIST | F-MNIST | CIFAR-10 | CIFAR-100 |
  |---|---|---|---|---|
  | kNN | 97.36 | 85.90 | 31.65 | 14.38 |
  | CC | 96.26 | 84.66 | 31.86 | 13.09 |
  | LR | 92.09 | 84.30 | 28.37 | 7.65 |
  | MLPC | 96.06 | 84.27 | 28.96 | 7.09 |
  | FBFC* | 95.69 | 80.02 | 36.73 | 16.34 |

- **OpenML, 48 sets with d 10 to 100 [paper].** Median gap to kNN is 0.05 for FBFC* (0.12 for binary FBFC). CC is best
  overall.
- **OpenML, higher dimensions [paper].** About 0.01 gap, matching kNN.
- **Code.** No repository link found.
- **[inference]** This is the honest version of the FlyModel idea: a per-class sparse-expansion memory, one pass, no
  stored examples. It roughly matches kNN and beats single-epoch LR and MLP. It wins on raw CIFAR pixels, where every
  method is poor, and loses on Fashion-MNIST.
  - The memory advantage over kNN is real: m floats per class vs n times d.
  - Accuracy is not better than a well-tuned prototype method.

---

## 7. Later work (2023-2026) building on MB ideas for continual learning

- **Bricken et al. 2023, SDM/SDMLP** (section 2). Ties Kanerva sparse distributed memory to FlyModel: FlyModel is an
  SDM "hyperplane" variant with fixed random addresses. SDMLP alone (0.71) lost to FlyModel (0.82) on Split CIFAR-10
  embeddings. SDMLP+EWC (0.86) won [paper].
- **Zou, Zang & Ji 2025, arXiv 2502.01427.** A plug-in "Fly Model" (sparse expansion plus top-k plus readout) on
  pretrained ViT features. It reports better stability and plasticity, higher stable rank and fewer dormant units over
  100-task sequences [paper, abstract and secondary summary only; numbers not read].
- **Fly-CL (Zou et al., ICLR 2026, arXiv 2510.16877)** [paper]:
  - Pipeline: pretrained ViT-B/16 or ResNet-50 features, then a sparse random projection to 10,000 units with 300
    nonzeros per row, then top-k with k = 3,000 (30% active, not fly-like 5%), then streaming ridge regression with
    GCV-chosen lambda.
  - Final average accuracy (class-incremental):

    | method | CIFAR-100 | CUB-200 | VTAB |
    |---|---|---|---|
    | RanPAC | 94.21 | 92.67 | 94.16 |
    | Fly-CL | 93.89 | 93.84 | 96.54 |

  - The main gain is time: post-extraction training drops from 84.4 s to 5.4 s per task (CIFAR-100) and from 33.8 s
    to 0.35 s (CUB).
  - [inference] The readout is closed-form ridge, not Hebbian. The "fly" part is a sparse random projection with
    top-k, which RanPAC already had in dense form. The win over RanPAC is speed, with accuracy within about ±2 points.
- **Missing baselines everywhere [inference].** Hayes and Kanan 2020 (Deep SLDA) already showed that streaming LDA on a
  frozen ResNet18 solves class-incremental ImageNet cheaply: one shared covariance, about 0.001 GB of extra memory,
  about 30 minutes vs 62 hours for iCaRL [paper]. None of the MB-CL papers I read compare against SLDA or NCM on the
  same frozen features.
- **Dendritic gated networks** (Sezener et al.) are cerebellum-inspired, not MB. I did not review them; they are out
  of scope.

---

## Closing table

Conditions under which the claim holds. Tags show the strongest evidence behind each row.

### Truly effective (supported, with conditions)

| claim | conditions that must hold | evidence |
|---|---|---|
| One-pass, class-incremental learning with no replay and no forgetting of old classes | Inputs are good **frozen pretrained embeddings** (or MNIST-like data); 40x random expansion (10K+ KCs); sparse top-k (1-5%); per-class write-only rows; **one epoch only**; weights clipped. Beats EWC, SI, MAS, GEM and BI-R in that regime (+0.15 to +0.19 accuracy in the original paper; +0.15 vs EWC in an independent reimplementation) | [paper] Shen 2023; [3rd-party] Bricken 2023; [code] notebooks @948cac1 |
| Graded novelty (distance to nearest stored item) at fixed bit budget | Compared with a locality-sensitive Bloom filter at m = 30n bits; low-dimensional, well-clustered inputs (odors, face-cell responses, SIFT); tolerance for coarse estimates (r about 0.5 to 0.66). +0.10 to +0.19 correlation over LSBF | [paper] Dasgupta 2018 |
| Cheap streaming memory | O(k) per store with lazy recovery; tens of kB of state; about 0.5 ms per sample (SCADA test); per-class m-vector instead of stored examples (FBFC) | [code] novelty.py @4d25aef; [paper] FBFC |
| Few-shot gain as a feature generator | N of 1 to 10 samples per class, low-dimensional non-spatial input (85-120 dimensions), weak baselines (1-NN, linear SVM, small NN). Relative error reductions of 20-60% | [paper] Insect cyborgs; leakage not ruled out |

### Not effective (or the claimed win does not survive scrutiny)

| claim | why | evidence |
|---|---|---|
| Better accuracy than standard classifiers with enough data | MothNet is overtaken at N of 30 to 100; Huerta's MB model needs hundreds of samples per class for 80% MNIST; inhibition-SVM shows no advantage on larger datasets; FBFC trails kNN on MNIST and F-MNIST | [paper] |
| Strong one-shot accuracy for MothNet (70-80%) | The log-likelihood readout fits class statistics on the same 15-per-class labeled digits it scores. The leakage-free softmax readout gives 47% one-shot on vvMNIST, about equal to a small NN | [code] @053cf69 + [inference]; paper concedes impracticality |
| Novelty or anomaly detection on real, drifting, high-volume streams | Saturation once stored items far exceed capacity (30k rows into 2,364 KCs); stronger doses of known deviations look familiar; loses to z-score, PCA, kNN and autoencoder on CARE, and to Gaussian and autoencoder on LHC (AUC 0.708 vs 0.737-0.741; below chance in the tail) | [3rd-party] two repos |
| Multi-epoch or repeated-exposure continual learning with FlyModel | With alpha = 0 and clipping, repeated passes saturate shared KCs. Strong forgetting at 2,000 epochs per split | [3rd-party] DKVB appendix D.2; [inference] |
| Raw high-dimensional pixels (CIFAR) | FlyModel was not run on CIFAR pixels; FBFC gets 36.7% on CIFAR-10 pixels (all methods poor) | [paper] |
| Biological wiring adds value | FlyWire wiring is no better than a degree-matched random matrix (LHC) or a shuffled one (SCADA; real wiring was worse) | [3rd-party] |

### Unproven (not tested fairly)

| claim | missing test |
|---|---|
| FlyModel beats the right baselines for frozen features | No comparison with NCM, streaming LDA, kNN or RanPAC-style ridge at equal memory. Code shows it is structurally a per-class prototype or Bloom classifier, so those are the fair baselines |
| Fair tuning of the CL baselines in Shen et al. | Vendored EWC notebook: memory strength 1.0, 10 memories, one config. Paper: 1000 and 1000, "grid search". One epoch at lr 1e-3 on 20K hidden units is probably under-trained |
| Energy advantage in joules | No paper I read reports energy in joules. Memory is reported in bits or parameter counts only, and the cost of the pretrained feature extractor is never counted |
| Fly Bloom filter vs approximate NN at equal bits | Not tested in Dasgupta 2018 |
| Robustness to class imbalance | Saturating clip-at-1 weights make per-class scores depend on per-class sample counts; not studied |

**Bottom line [inference].** The MB motif (random sparse expansion, top-k, per-class local writes) reliably buys two
things: no interference between classes, and one-pass, order-free, cheap learning. It does so only on good input
features and only while stored items stay well below KC capacity. Its accuracy is that of a prototype, Bloom-filter
or kNN classifier on the expanded code, not better. The headline "wins" come largely from choosing baselines that
gradient-train under a one-epoch handicap (CL), are distance-insensitive (Bloom), or are simple classifiers given
almost no data (MothNet), and in MothNet's case from a readout that uses extra labeled data.

## Sources

- Dasgupta et al. 2018 PNAS, PMC6304992: https://pmc.ncbi.nlm.nih.gov/articles/PMC6304992/
- Shen, Dasgupta, Navlakha, arXiv 2107.07617: https://arxiv.org/html/2107.07617
- Bricken et al. 2023, arXiv 2303.11934 (ar5iv); code https://github.com/TrentBrick/SDMContinualLearner @948cac1
- Ramos-Ramos/FlyModel (unofficial) @b858495; see note A below
- Discrete Key-Value Bottleneck, arXiv 2207.11240 (ar5iv)
- Delahunt & Kutz, arXiv 1802.05405 and 1808.08124; code https://github.com/charlesDelahunt/PuttingABugInML @053cf69
- Huerta et al. 2012 abstract via Semantic Scholar API; Huerta & Nowotny 2009 metadata only
- Sinha & Ram, arXiv 2008.08685
- Fly-CL, arXiv 2510.16877; Zou et al., arXiv 2502.01427
- Hayes & Kanan 2020, arXiv 1909.01520
- fly-novelty-scada @4d25aef; flyad @c181d68

### Note A: unofficial FlyModel package (Ramos-Ramos/FlyModel @b858495a04135c89d9791cadb9c533d62ea8cd83, `src/flymodel/flymodel.py`)

- **Projection** (L51): a fixed number of ones per KC row, built with argsort [code].
- **Readout initialization** (L52): `np.random.rand`, uniform in [0, 1), not zeros as in the original notebooks [code].
- **Top-k** (L69), then normalization by the per-row max (L71). The min includes the zeros [code].
- **Bug.** In the update (L91-92), each label in a batch gets the *whole batch's* summed hidden activity. This is only
  correct for batch size 1 or single-class batches [code].
- **Decay and clipping**: decay at L90, clip at L93 [code].
- [inference] Do not use this package as evidence for the paper's numbers.
