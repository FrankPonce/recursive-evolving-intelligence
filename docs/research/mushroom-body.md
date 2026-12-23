# The mushroom body: what it is truly good at, and whether REI or EDEN has that problem (2026-12-22)

Research only. No code was changed and nothing was run except reading. Source notes, with every claim tagged and code
cited by file, line and commit, are in [`mushroom-body-notes/`](mushroom-body-notes/): A similarity search and word
embeddings, B novelty, continual and few-shot learning, C routes, reward learning and hardware, D biology. They were
written by four research subagents. I checked the two code findings that matter most myself (section 2.6).

**Updated later on 2026-12-22** with a sweep of 2025-2026 papers, most of them unreviewed (section 2.8; notes E, F, G by
three more subagents). The verdict did not change. The update also corrects the operator-choice row in section 4.

Labels used below: **[code]** read in source at a pinned commit; **[paper]** stated in a paper and not checked in code;
**[record]** from a committed REI result; **[inference]** my judgment.

## In plain words (for the owner)

**What the mushroom body really does well.**
- **The insect uses it to tell apart smells that are similar.** It learns from a single pairing whether a smell is good
  or bad, keeps several memories with different lifetimes side by side, and notices when a smell is new.
- **Engineering copies win on three things only, each with a narrow condition:**
  - Short similarity keys, when cost is counted as the number of active units, not bits or CPU time.
  - Learning new classes one at a time without disturbing old ones. This works because each class gets its own
    untouched row. It is as accurate as averaging each class's examples (a "nearest class mean"), not more.
  - Judging how new something is within a fixed number of bits.
- **Where it loses or was never shown to win:**
  - Accuracy against plain nearest-neighbor or a good embedding.
  - Speed on an ordinary computer.
  - Following ant routes, where simply remembering every view does better.
  - Learning from rewards. One new preprint compares it with tuned standard methods: it ties on the easiest problem and
    loses on harder ones. Quick re-learning after a change is still untested against simple methods.
  - Energy. No one has measured joules at equal accuracy.

**Our history.** You were right. None of our four uses was a problem where the mushroom body has a real advantage.
- MBX v0 classified 20 kinds of sentences. On that task, nearest-neighbor on the same embedding is the ceiling.
- FlyHash retrieval cannot be more accurate than the cosine similarity it approximates. Its only possible win was memory
  (6.4 MB against 38 to 154 MB), and we did not score memory.
- The synthetic ranking world had 6 choices. That is too small for anything to beat LinUCB.
- MBX-A0 found almost nothing left to gain (8 of 235).
- v0 also had a real bug: its input centering drifted with every update, so learned weights pointed at the wrong cells.

**Does REI or EDEN have that exact problem today? No.**
- **REI:** her libraries hold at most 229 entries, her learners do not suffer catastrophic forgetting, and exact
  hashing already handles duplicates. Choosing among memories had 3 % headroom.
- **EDEN:** the visual learner already scores 100 % on its marks and keeps a balanced replay buffer.
- **One question is open:** whether a sparse layer helps steer her search. We never measured that. SMALL-GUIDE will.

So there is nothing else to build now. Section 7 lists what would change that, so it can be revisited on evidence rather
than by analogy.

## 1. The biology, as far as it explains function (note D)

**What problem the circuit solves.** It takes the dense, overlapping odor code from the antennal lobe and turns it into
a sparse code in which similar odors are more separable. Single experiences then attach valence to that code, the
output drives approach or avoidance, and memories are corrected when predictions fail.

| part | function | evidence | strength |
|---|---|---|---|
| expansion of ~50 projection-neuron types into ~2,000 Kenyon cells (KCs), each with ~6-7 inputs | decorrelating keys | anatomy (Caron et al. 2013; Eichler et al. 2017; hemibrain) | anatomy demonstrated; **wiring only partly random** (food-odor inputs oversampled: Zheng et al. 2022; Ellis et al. 2024 across three species); separability and optimal in-degree are model-only (Litwin-Kumar et al. 2017; Babadi & Sompolinsky 2014) |
| feedback inhibition (APL in flies, GGN in locusts) keeping a few % of KCs active | discrimination of **similar** stimuli | silencing (Lin et al. 2014: blocking APL denser codes, flies fail similar odors, dissimilar fine); bees: blocking inhibition breaks reversal and patterning, spares simple discrimination | demonstrated, mainly one key fly study; reducing APL's GABA *improved* simple learning (Liu & Davis 2009) |
| ~15 output compartments with their own dopamine neurons and output neurons (MBONs) | parallel memories with different write speeds, lifetimes and valence | split-GAL4 anatomy and optogenetics (Aso et al. 2014a, b; Aso & Rubin 2016); long-term memory needs the α/β lobes (Pascual & Préat 2001) | demonstrated (note D flags its per-compartment rates for Aso & Rubin 2016 as recalled, not re-read) |
| dopamine-gated depression at active KC→MBON synapses, direction set by stimulus/teacher order | one-shot, sign-specific learning | recordings (Hige et al. 2015); Handler et al. 2019 | demonstrated in flies; the locust rule is spike-timing based instead |
| familiarity output (MBON-α'3) | unlabeled novelty that habituates odor by odor | Hattori et al. 2017 | demonstrated in flies |
| MBON→DAN feedback | memory updating when outcomes differ from expectation | Felsenberg et al. 2017; Eschbach et al. 2020 | feedback demonstrated; **a scalar reward-prediction error is debated** (Jiang & Litwin-Kumar 2021) |
| extinction | a parallel opposite-valence memory, not erasure | Felsenberg et al. 2018 | demonstrated |
| capacity | how many associations a fly can hold | **no behavioral measurement exists**; large-capacity claims are model-only | gap |
| necessity | flies need KCs even for simple odor learning; bees do not (Devaud et al. 2015); ants need the MB for learned visual routes, not innate behavior (Buehlmann et al. 2020; Kamhi et al. 2020, procaine lesions) | lesion | demonstrated |

**For an engineer, the biology supports seven properties:**
1. a fixed, roughly random sparse expansion that makes keys;
2. global inhibition that holds the active fraction near a few percent;
3. one layer of learning at active synapses, gated by a sign-specific teacher;
4. parallel stores with different write speeds and lifetimes;
5. update direction set by stimulus and teacher order;
6. familiarity without labels, from the same rule;
7. correction by adding a competing memory rather than overwriting.

None of these says the circuit is *more accurate* than an optimal learner on the same input. They describe a cheap,
fast, one-shot valence learner for a few hundred stimuli that must be told apart even when similar [inference].

## 2. Where models of it really win (notes A, B, C)

### 2.1 Similarity search (FlyHash and successors; note A)

- **The real win.** Sparse random expansion plus exact top-k beats k dense random projections by about 2-4× mean
  average precision at short codes (k ≤ 16-32), *when cost is counted as the number of active units*. Five codebases
  agree: the original, Sharma & Navlakha, BioHash's baselines, and two 2026 preprints [code/paper].
- **At equal stored bits it ties or loses.** DenseFly roughly ties SimHash at matched memory (Sharma & Navlakha 2018,
  Table 2) [paper]. Two 2026 preprints (arXiv:2610.09114, arXiv:2611.05791) report that LSH given the same storage
  wins, and that FlyHash codes are about 16× larger than SimHash codes. See section 2.8.
- **At equal arithmetic it loses.** The Science headline (MNIST, k = 4: 44.8 % against 16.0 %) used 10d Kenyon cells,
  about 98× the LSH operations [paper]. Only the 20k-cell figure equates operations.
- **No CPU or energy win.** SimHash is 2-70× faster on an ordinary CPU, and HNSW beats both on quality and latency.
  Every implementation uses a dense matrix multiply, so the "additions only" saving never happens. No joules have been
  measured [code/paper].
- **The original 2017 code (copy `andrewluetgers/flylsh@7a1210e`, `orig/hash.py`).** I checked these myself:
  - the hash is not binary: quantized firing values are kept at the top-k cells (about lines 267-296);
  - ground truth is computed on transformed data: columns shifted non-negative, rows rescaled to mean 100, then
    truncated to integers (about lines 54-72);
  - 100 queries are run, not 1,000 (about line 138);
  - mean average precision is divided by the number of hits found (about lines 175-189).
- **BioHash (Ryali et al. 2020)** learns the expansion. It is the only result that survives storage matching: at k = 2
  (12-18 bits) it beats ITQ and FlyHash at k = 16. But relevance is defined by class labels, there is no k-means or PQ
  baseline, no replication, and no released code [paper].
- **Theory favors learned over random expansion.** Random expansion amplifies input noise, more so when sparser
  (Babadi & Sompolinsky 2014).

### 2.2 Word embeddings (FlyVec; note A)

- FlyVec is below dense GloVe and word2vec on all six similarity sets (MEN 56.6 against 69.5 and 75.5) [paper].
- It beats binarized GloVe only at k ≤ 16. At 64-128 active units, plain random expansion plus top-k applied to GloVe
  beats FlyVec's best (71.6 against 56.7).
- On WiC: 57.7 against BERT's 61.2, with an extra tuned nearest-neighbor term the baselines do not get.
- The training-cost claim compares against numbers taken from other papers.
- Code (`bhoov/flyvec@d1a7aa3`): winner-take-one Hebbian learning, with the anti-Hebbian term off by default. That is
  close to online k-means [code].

### 2.3 Novelty (note B)

- **The fly Bloom filter (Dasgupta et al. 2018).** It scores graded novelty: how well its output correlates with the
  distance to the nearest stored item. It beats a locality-sensitive Bloom filter by +0.10 to +0.19 correlation, at
  about 30 bits per item. A classic Bloom filter cannot sense distance at all [paper].
  - No comparison with exact or approximate nearest neighbor, and no AUROC.
  - No official code found.
- **On real anomaly data, two unreviewed repositories are both negative:**
  - wind-turbine faults: 0.30-0.44 against 0.45-0.51 for z-score, PCA, kNN and an autoencoder;
  - LHC data: AUC 0.708 against 0.737-0.741.
- In those two repositories, the measured fly wiring did no better than random wiring [code, 3rd-party].

### 2.4 Continual and few-shot learning (note B)

- **FlyModel (Shen, Dasgupta & Navlakha 2023)** is class-incremental and one-pass, with no replay. It beats EWC, GEM
  and BI-R by +0.15 to +0.19 final accuracy (0.75 on MNIST-20, 0.41 on CIFAR-100) [paper].
  - Its inputs are frozen pretrained features that are not counted in cost: an 84-d LeNet trained on KMNIST, and a
    512-d ResNet18 pretrained on ImageNet.
- **What the code shows (vendored at `TrentBrick/SDMContinualLearner@948cac1`, `FlyModel/`; I checked
  `fly_model_MNIST20_with_errorbars.ipynb`):**
  - each class row starts at zero and receives the learning rate times the sum of that class's KC codes, clipped at 1;
  - rows of earlier classes are never touched again;
  - prediction is the argmax of the dot product with every stored row.
  - So "no forgetting" holds **by construction**: it is a per-class prototype classifier on a 20×-plus sparse expansion
    [code].
- **The baselines were weak.** The vendored EWC notebook uses memory strength 1.0, 10 memories and one epoch, against
  the paper's 1,000, 1,000 and a grid search. Nearest class mean, streaming LDA, kNN and ridge on random features were
  never compared [code/paper].
- **An independent replication** (Bricken et al., ICLR 2023, frozen ConvMixer features): FlyModel 0.82 against EWC
  0.65 on split CIFAR-10, strongly dependent on expansion size (0.70 at 1k cells, 0.82 at 10k) [paper]. Trained for
  many epochs per split, it forgets (arXiv:2207.11240), so it is a one-pass method [paper].
- **MothNet (Delahunt & Kutz 2019)** wins only below 10 samples per class on an 85-d degraded MNIST. 1-NN, a default
  SVM and a small network overtake it at 30-100 [paper].
  - Its log-likelihood readout takes class statistics from the same 15 labeled digits per class that it then scores
    (`@053cf69`) [code].
  - The readout without that leak gives 47 % one-shot, about the same as a small network.
- **Fly-CL (ICLR 2026)** is within about ±2 points of RanPAC, with much faster training (84 s to 5 s per task). It uses
  a ridge readout and 30 % top-k, so it is only loosely fly-like [paper].
- **FBFC** (one Bloom filter per class) roughly matches kNN. Its advantage is memory [paper].

### 2.5 Routes, reward learning and hardware (note C)

- **Routes: MB models lose on accuracy.**
  - Ardin et al. 2016: 2.6 errors per ~8 m route for the MB, against 1.1 for remembering every view and 1.5 for
    Infomax (360-pixel views, 20,000 KCs, 15 routes) [paper].
  - On a Jetson TX2 robot (Jesusanmi et al. 2024): worse on both routes, and about 50× slower than the baselines, with
    no energy measured [paper].
  - Capacity is about 350-375 views before 1 % error. The model fails in clutter and where routes overlap [paper].
  - The one data-backed advantage is fewer plastic weights (20,000), never compared at equal memory.
- **Reward learning: no MB model is compared with Q-learning, TD, Rescorla-Wagner, LinUCB or Thompson sampling at equal
  budget on reversal or changing reward.** The models (Bennett et al. 2021; Gkanias et al. 2022; Jiang & Litwin-Kumar
  2021) fit fly data (R ≈ 0.63-0.76) with 10-KC toy inputs. They are explanatory, not engineering wins [code/paper].
- **Hardware: no measured joules against a tuned CPU algorithm at equal accuracy.**
  - The FPGA figure (about 0.36 W) is a design-tool estimate.
  - Host overhead cancels the neuromorphic chip's advantage for small models (Diamond et al. 2016) [paper].

### 2.6 What I verified myself

- The original fly-hash code's four facts (section 2.1).
- FlyModel's update and prediction (section 2.4).

Everything else in the notes is the subagents' reading. Several citations in note D are marked there as recalled
rather than re-read.

### 2.7 Truly effective / not effective / unproven

| | claim | conditions that must all hold |
|---|---|---|
| **truly effective** | short similarity keys: better ranking than the same number of dense random projections | cost is the number of active units (not bits, not CPU time); baseline is data-independent random projection |
| **truly effective** | class-incremental learning in one pass with no interference | good *fixed* features from elsewhere; one pass, no replay; classes arrive in blocks; items below cell capacity; the competitor is a gradient-trained network. Against nearest class mean or kNN it is level, not better |
| **truly effective** | graded novelty within a fixed bit budget | memory is the binding constraint; approximate answers acceptable; competitor is a Bloom-type filter, not exact nearest neighbor |
| **truly effective** (biology) | one-shot valence learning that separates similar stimuli; several memory lifetimes side by side | a few hundred stimuli; labeled good/bad outcomes; similar stimuli must not be confused |
| **not effective** | accuracy beyond dense cosine, kNN, HNSW or a good embedding on the same input | — (it approximates the input's own similarity) |
| **not effective** | speed on an ordinary CPU | implementations use dense matrix multiplies |
| **not effective** | route following accuracy | perfect memory and Infomax beat it |
| **not effective** | word embeddings | dense embeddings and BERT beat it |
| **not effective** | few-shot beyond about 10 examples per class | 1-NN, SVM and small networks overtake it |
| **unproven** | energy advantage | no joules at equal accuracy anywhere; one chip measurement covers the readout only (section 2.8) |
| **not effective** | reward learning with fixed rules, beyond the simplest tasks | one tuned comparison, unreviewed: ties on 2 arms, loses on 4 arms, large mazes and tic-tac-toe (section 2.8) |
| **unproven** | reversal and changing reward against standard RL or bandits | never compared with simple methods at equal budget |
| **unproven** | learned sparse codes (BioHash) at equal bits | no replication, no PQ or k-means baseline |
| **unproven** | capacity at 10^5 items or more | model-only; the biology has no capacity measurement |

### 2.8 New and little-known papers, 2025-2026 (notes E, F, G)

"Checked" means I read the cited numbers in the paper's own text. The rest is the subagents' reading.

| paper | status | what it shows | evidence |
|---|---|---|---|
| Connectome test of fly hashing (arXiv:2610.09114) | unreviewed, code public | reproduces the 2017 win per active cell; projections given the same arithmetic win on every dataset; measured fly wiring is no better than random rewiring (median -1.6 %) | strong for the negatives |
| FlyHash for LLM agent memory (arXiv:2611.05791) | unreviewed | stores of 100 to 6,000 entries, close to a program library. It wins only when active units are counted. 16 active units take about 256 bits as 16-bit indices; at 256 bits SimHash scores 0.469 against 0.196 (GloVe, **checked**). HNSW is better and faster than both | moderate; supports exact search or HNSW |
| Learned expand-and-sparsify (arXiv:2610.26470) | unreviewed, code on request | on 121 tabular tasks a **trained** layer with 10 % of units active is within 0.7 points of an equal-width ReLU layer. Learned beats random by 3.4 points at narrow width, 0.13 at 256× | moderate to strong for parity; no efficiency result |
| Gas classification on a neuromorphic chip (arXiv:2610.36999) | unreviewed | 482 nJ per inference, but only for the readout, with the expansion off the chip and no matched baseline; 74.6 % accuracy where the majority class gives 66.7 % | weak for any energy claim |
| Binary sparse codes and energy (arXiv:2610.41933) | unreviewed | measures no energy, despite the title | weak |
| FlyPrompt (ICLR 2026, arXiv:2602.01976) | reviewed | beats prompt-based continual learners, but ridge regression on random features ties it within about 1 point. Its "sparse" code has no winner-take-all | moderate; the gain is the ridge readout |
| FlyGCL (arXiv:2609.25146) | unreviewed | a replay baseline ties or beats it on 3 of 4 numbers | weak to moderate |
| Spi-Fly (Neuromorph. Comput. Eng. 2026) | reviewed | few-shot odor learning in one epoch. Offline SVM and naive Bayes beat it (naive Bayes 93.9 against 58.9 on the synthetic odors). It argues energy efficiency but measures none (**checked** in the main text) | weak to moderate |
| "The Fly That Stopped" (arXiv:2609.29126) | unreviewed, 8 targets, one seed | habituation cuts repeated actions in a search. The baseline lacked an untried-first rule; no visit count, UCB or visited set in the confirmatory test; LinUCB tied it in earlier campaigns | weak; a visited set is the plain explanation |
| MB-PAC reassociation (Scientific Reports, December 2026) | reviewed | after a rule change it leads a slow actor-critic by about 3 points for 300 episodes, then trails 0.697 to 0.839 over the next 900 (**checked**). No Q-learning (**checked**), Rescorla-Wagner or bandit baseline; it is told when the rule changes | weak to moderate |
| Fly connectome against Q-learning (Research Square rs-11933368, December 2026) | unreviewed, code and runs public | **the first tuned, equal-observation comparison.** The fly rule ties on a 2-armed bandit and loses on 4 arms, large mazes and tic-tac-toe. A ridge readout on the same sparse code beats the fly's own rule. No reversal task | moderate |
| Hetlearn (eLife reviewed preprint) | reviewers: "incomplete" | the useful part is several delta rules with different learning rates, not the circuit | moderate |
| Bee-Nav (Nature, May 2026) | reviewed | a 42 kB trained network beats stored views and an MB-style method at visual homing; supplementary numbers not read | strong, negative for MB routes |

Weaker or off-topic papers (CALM, SSD, modular RL, outdoor homing, point-goal navigation, larval capacity, mixed
selectivity, density estimation) are in the notes. None changes a row below.

**What the sweep changes:**
- **Reward learning** moves from "unproven" toward "not effective" for problems whose rules stay fixed. Reversal
  against simple baselines is still untested.
- **Random against learned.** Where sparse expansion holds its own, it is trained, or it is read out by ridge
  regression. Random expansion with the fly's own learning rule is the weakest combination.
- **Real fly wiring** has not beaten random wiring consistently in any study that tested it.
- **Energy** is still unproven.

## 3. Our earlier uses, judged against these strengths

| use | what it actually was | a task the MB is good at? | what our version left out | could the benchmark show an advantage? |
|---|---|---|---|---|
| MBX v0/v1 (Automata, 2026-12-09) | supervised 20-way classification of DeepSeek-written sentences, embedded by MiniLM (384 dimensions, dense, already a trained similarity space), with a demonstration on every miss [record] | **No.** Its "no interference" strength is about new classes added in one pass against a gradient-trained net. Here the competitors were kNN and LinUCB, which do not forget catastrophically, and the input was already a good embedding [inference] | **A real defect:** `encode` subtracts a running mean that changes with every update (`imported/automata-mbx/research/mbx/mbx.py:34`, updated at `:51`). The code of an input it has already seen keeps drifting, so weights learned earlier point at cells that are no longer active. That alone predicts slow one-shot learning (0.154) and extra forgetting (0.217) [code]. Also missing: separate compartments and lifetimes; per-class rows written only by their own examples (it used a delta rule across a shared code) | **No.** kNN on the same embedding is the ceiling for one-shot learning. 20 classes is far below capacity, and LinUCB has the best possible linear readout [inference] |
| FlyHash retrieval (rei2 M4) | entity-specific record retrieval at 1k to 100k records over MiniLM vectors [record] | **No for accuracy.** It approximates the input's similarity, and the task needed exact entity matching (semantic recall itself fell from 0.93 to 0.35) [inference] | nothing essential for this task | **Only on memory, which was not scored:** 6.4 MB against 38.4 MB (int8) and 153.6 MB (float32) at 100k [record] |
| MBX-G2 / G2b (2026-12-19) | ranking 6 candidate memories in a synthetic world, 4 task types, bandit feedback, 300 decisions [record] | **No.** A tiny contextual bandit; LinUCB is near-optimal by design and kNN adapts fastest. Reward learning is an unproven MB strength anyway [inference] | one learning rate: no fast and slow compartments, no opposing extinction memory. So reversal was slow (0.49 against kNN's 0.73) [record]; a one-compartment model is expected to lose there [inference] | **No.** Every arm reached 0.86-0.99 when stationary [record] |
| MBX-A0 (2026-12-20) | could choosing a different 4th memory recover solves? [record] | not an MB question: a headroom measurement | — | headroom 8 of 235; a ridge ranker found 0 of 8 [record] |
| inside program search | never tested | — | — | — |

**Verdict on our history [inference].** The owner's suspicion is right: none of the four was a task where the MB has
an advantage on the axis we scored. The v0 defect is real, but fixing it would not change the conclusion, because kNN
on the same embedding is the ceiling for that task. The negative results against kNN and LinUCB stand as recorded, and
they are what the literature predicts.

## 4. Does REI or EDEN have that exact problem?

Each row is matched against **all** the conditions of section 2.7, using measured sizes from committed records.

| candidate | measured size today | conditions met? | simplest standard method | verdict |
|---|---|---|---|---|
| **familiarity: "have I seen a task like this?"**, including when to ask for a lesson | the failure profiler's visible-only labels do not separate "lacks a concept" (73.3 %) from the base rate (74.1 %); about 73 % of failures are opened by the right concept (HANDOFF, ORACLE-2) [record] | no: a few hundred tasks, memory not binding, and the problem is that the *features* carry no signal. An MB inherits its input's similarity, so it cannot add the missing signal [inference] | exact nearest-neighbor distance or logistic regression on task features | **no match.** The when-to-ask question belongs to neuro-a's research; I add only that familiarity from these features will not answer it |
| **choosing among stored memories or library entries, per task** (One REI) | selection headroom 8 of 235 (3.4 %), learned ranker 0 of 8 (MBX-A0); library at most 229 entries (LIFE-1), bounded by LIB-BOUND [record] | no: REI's learners (counts, `Rei.select`, kNN, ridge) do not forget catastrophically; no fixed feature extractor exists; items are few | `Rei.select`, kNN, logistic or ridge regression, LinUCB | **no match today.** It becomes a candidate only if a gradient-trained guide is trained continually and is measured to forget (section 7) |
| **steering the search: which operators to try, per task** (row added in the update) | **not measured.** MBX-A0's headroom is about stored memories and says nothing about this; an earlier version of this table wrongly covered both with that number | unknown until measured. Literature: random expansion plus a ridge readout can match strong methods on good fixed features; the fly's own learning rule adds nothing | logistic or ridge regression on the same task features | **open.** The SMALL-GUIDE bake-off tests a sparse-expansion arm. A fair test has a random and a learned expansion, a ridge or logistic readout, and the same readout without expansion, at equal total cost |
| **cheap filter in the innermost search loop** | duplicates are removed exactly by hashing outputs; no record shows the seen-set's memory to be binding [record] | no: an approximate filter's false positives would discard a candidate that might be the answer, and memory is not the constraint | exact hash set | **no match** |
| **recall from a library of 10^5 or more** | the largest recorded library is 229 entries [record] | no: three orders of magnitude short, and even at 10^5 FlyHash loses to HNSW or PQ on accuracy and CPU time | exact index, brute-force cosine, HNSW | **no match** |
| **EDEN: valence of sights from single experiences** | 76-dimensional edge and color code (`rei/vision.py`), two outcomes, logistic regression on a replay buffer of 64 examples per outcome; both learners at 100 % balanced accuracy at every checkpoint; marks easy (lesson 5 closed: the never-look arm got 160 of 160) [code/record] | closest in function: one-pass, labeled good/bad outcomes, novelty. But the conditions fail: two classes, few kinds of objects, no forgetting (the buffer is class-balanced), memory trivial (128 × 76 numbers) | today's logistic learner; nearest class mean | **no match today.** Nothing measured to fix |
| **EDEN: look value that must re-learn after a change** | a success count per kind passes; plus a rare re-check, it looks again after a change in 98 % of runs; it never unlearns a kind that turns useless (LOOK-VALUE 1 and 2) [record] | reversal is an unproven MB strength, and the gap is one-sided and already narrow | two counts with different decay rates (a fast and a slow memory), which is the MB's compartment idea in its simplest exact form | **no match for an MB.** If the remaining gap matters, a two-timescale count is the fix, with no expansion layer |
| **EDEN: route familiarity, novelty-driven exploration** | not built; novelty today is nearest-neighbor over at most 512 stored looks [code] | no: MB route models lose to remembering every view; exact nearest neighbor at 512 items is cheap | perfect memory, nearest-neighbor novelty | **no match** |

**Result: no exact match**, with one question open: steering the search has not been measured, and SMALL-GUIDE will do
that. Part 4 of the brief (a plan) therefore does not apply here.

## 5. What was read where

- **Code, by me:** `orig/hash.py@7a1210e` (FlyHash original copy); `FlyModel/fly_model_MNIST20_with_errorbars.ipynb`
  and the folder listing at `SDMContinualLearner@948cac1`; our `mbx.py`, `bench.py` and `rei/vision.py`; the records
  cited.
- **Code, by subagents** (file:line@commit in the notes): Fly-LSH (`dataplayer12/Fly-LSH@23f8975`); FlyVec
  (`bhoov/flyvec@d1a7aa3`); MothNet (`@053cf69`); an unofficial FlyModel package (`@b858495`); InsectNavigationToolkit;
  IncentiveCircuit; bob_robotics; Bennett et al.'s code. None was installed or run.
- **Paper only:** BioHash (no code released), the fly Bloom filter (no official code), Fly-CL, Huerta & Nowotny (full
  texts blocked), Ardin et al. 2016 and Zhu et al. (data archives not downloaded), and all of the biology.
- **2025-2026 papers:** read by subagents in full where the tool allowed. I checked only the numbers marked "checked" in
  section 2.8.
- **Unverified:** several citations in note D marked there as recalled.

## 6. Recommendations

1. **Keep MBX closed as a controller.** The kNN and LinUCB results stand, and the literature predicts them.
2. **Record the v0 defect** (the drifting center) wherever v0 is cited, so it is not read as a fair test of anything.
3. **Do not use "mushroom body" as a reason to try a mechanism.** Use the conditions in section 2.7. If a problem meets
   them, the fair baselines are nearest class mean, kNN, SimHash or PQ at equal bytes, and HNSW. Feature cost counts.
4. **Borrow the one idea that is cheap and exact where it is needed:** two memories with different decay rates, for
   values that must both persist and re-learn (EDEN's look value). That needs no expansion layer.

## 7. What would make it worth revisiting (all conditions, measured first)

- **REI, continual guide:** a gradient-trained guide is trained online across problems, without replay, on fixed
  features, and a committed run shows it forgetting earlier problem kinds. Arms then: per-class or per-kind rows on a
  sparse expansion (FlyModel-style), nearest class mean on the same features, the guide with replay at equal memory, and
  a dense random expansion.
- **Library scale:** a library above about 10^5 entries, with memory or latency measured as binding. Arms: HNSW, PQ,
  SimHash at equal bytes, and a fly-style index.
- **EDEN:** many kinds of objects whose valence changes, replay forbidden or memory-bound, and a measured failure of
  today's learner. Arms: today's learner, nearest class mean, a two-timescale count, and an MB-style learner with two
  compartments.
- **Energy:** only if REI or EDEN moves to neuromorphic hardware where joules can be measured at equal accuracy.
