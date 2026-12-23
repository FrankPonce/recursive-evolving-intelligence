# SMALL-GUIDE notes C: hyperdimensional computing, multiplication-free networks, e-graphs (2026-12-22)

Scope: three fields outside classical program synthesis, judged for one job: rank or prune thousands of (operator,
argument-tuple) choices per step of REI's bottom-up enumerator, using the task's examples, with a growing vocabulary.
Labels: [code] read in a repository (file:line @commit), [paper] the authors' claim, [inference] mine.

Repositories (shallow clones in D:/Repos/arena/small-guide, read only, nothing built or run):

| repo | commit |
|---|---|
| torchhd (hyperdimensional-computing/torchhd) | 9d73e1bd1f169d718340dfd40aa1aa976faa3851 |
| ARC-VSA-2025 (ijoffe) | c031a9c6b4885ab03b28fbfdcd97b6b3693df564 |
| ARC-VSA-2026 (ijoffe) | 2c238aab60fe2031da19b1686fb5c73265c049e4 |
| difflogic (Felix-Petersen) | 469702c01ff0bfac9cdc6a395134252e11a56bd8 |
| tmu (cair) | 3ce88ea5e68f6fdc8f85820dbdf69ee31a44f9bc |
| egg (egraphs-good) | 73975c9819efb4af2f3c6c1b44fa53f8c5742574 |
| babble (dcao) | 115f920db52f124fd7247d1f80e811f3784e6896 (checkout fails on Windows paths; read with `git show HEAD:<file>`) |

REI files read: rei/value_pool.py, rei/native_enum.py, rei/neuro_c2.py (header), rei/witness.py (header),
engine/exnihilo/search.py:31-186 (the seen-set), engine/examples/ob2_laws.py (header),
docs/imported/exnihilo/RESULTS.md (OB2-0 and the OB2 x PULSAR factorial).

## Bottom line first

- **The most useful finding is a negative result already inside REI.** The e-graph / rewrite-law route to "do not repeat
  yourself" was effectively tested as OB2 (a Ruler reproduction, 5,231 certified laws): 11.5 % of candidates skipped
  before execution, +0.1 valid per family [0.0, 0.3], no extra completed level. E-graphs are a dead end for the 75 %
  repeat rate (details in section 3).
- **"Search in superposition" with resonator networks does not apply to REI's semantics.** A resonator factors a vector
  that IS a product (binding) of codebook vectors. An operator's output is not a binding of the operator's and the
  arguments' codes. Where an encoding makes an operator a binding (integer addition under fractional power encoding),
  the inverse is exact and a hash lookup does it cheaper, which REI's witnesses and backward table already do.
- **Multiplication-free classifiers (difflogic, Tsetlin, WiSARD/LUT) are real and cheap,** but they buy inference
  speed, and REI's scorer cost is not the bottleneck. Its signal is. At equal features they match small MLPs, so they
  are "the same thing" as GUIDE-1 / NEURO-C2 with a different classifier, except for one property worth keeping: a
  Tsetlin machine learns per class (per operator) incrementally.
- **The one place an HDC-style system beat a stronger baseline inside a search,** ARC-VSA-2026, owes its gain to
  re-scoring after partial success, measured with graded vector similarity. The VSA program representation itself
  added little (AUC 0.772 to 0.782). That mechanism, graded closeness of intermediate values plus restarts from the
  most improved ones, is my best candidate (C1).

## 1. Hyperdimensional computing / vector symbolic architectures

### 1.1 Resonator networks (Frady, Kent, Olshausen, Sommer 2020)

How it works, in code. `torchhd.resonator` [code] torchhd/functional.py:1539-1636 @9d73e1b:
- the input `s = x (*) y (*) z` is a binding (element-wise product for the MAP model, tensors/map.py:223);
- each factor's estimate is updated by unbinding the other factors' current estimates from `s` (functional.py:1611-1626);
- then the estimate is projected onto its codebook and back: `similarity = new_estimates . domains`,
  `output = similarity . domains^T`, then `sign()` (functional.py:1628-1636).
- Cost per iteration: F factors x (unbind, N ops) + (codebook projection, 2 x N x D_f ops). For N = 1,500, F = 3,
  D_f = 40 that is about 3 x 2 x 1,500 x 40 = 360 k integer ops [inference].

Evidence:
- [paper] Kent et al. 2020 (arXiv 1906.11684, the companion): operational capacity (search space size M = prod D_f
  solved at 99 % accuracy) scales quadratically in N.
- For F = 3 it is about two orders of magnitude above ALS, ISTA/FISTA, projected gradient, multiplicative weights and
  map-seeking circuits, with about 5x lower per-iteration cost than those baselines in NumPy.
- The benchmark at N = 1,500, F = 3, D_f = 40 (M = 64,000): resonators found the factorization in every trial, the
  baselines in about 70 %.
- Fairness: fair within the problem class (same composite vectors, same codebooks). The problem class is the catch.

Translation to REI [inference]. The question was: can "which (operator, arguments) compose to something near the
target" be answered by a few vector operations over the whole pool? Only if `enc(op(a, b)) = enc(op) (*) enc(a) (*)
enc(b)` holds, at least approximately. It does not hold for sort, filter, take, scan, concat or most of REI's ~60
operators.
- **Exceptions:**
  - Elementwise integer addition under fractional power encoding (`enc(n) = z^n`, phasors) is binding.
  - A shift of positions is a permutation.
  - A constant offset is binding with `enc(k)`.
- **For these, the factorization has only two unknowns and an exact inverse:** `b = t - a`. REI already answers this
  for the whole pool with one hash probe per value (witness functions: rei/witness.py; backward table:
  rei/native_enum.py:125-131). That costs about 50 ns per value against about N = 1,000 ops for a vector unbind and
  compare.
- **The resonator's advantage starts at three or more multiplicatively bound factors over large codebooks.** REI's
  programs are chains of non-homomorphic maps, not such products.

**Dead end** for search over REI's semantics. Kept only as a reference for "superposition" claims.

### 1.2 NVSA (Hersche et al. 2023, Nature Machine Intelligence; arXiv 2203.04571)

[paper]
- Results: 87.7 % on RAVEN and 88.1 % on I-RAVEN; probabilistic abduction "two orders of magnitude faster" than the
  symbolic reasoning of neuro-symbolic baselines.
- How rules are executed: rule execution is algebra on fractional-power codes, where arithmetic progression is binding.
  The rule set is four fixed rule types over a few attributes, a closed and tiny hypothesis space.
- Fairness: the speedup compares against an exhaustive probabilistic abduction, not a pruned search.

[inference] It does not transfer: REI's hypothesis space is open and grows, and its operators are not homomorphic.

### 1.3 ARC-VSA (Joffe and Eliasmith; ARC Prize 2025 paper award runner-up; NeSy 2026)

**2025 solver** [code] ARC-VSA-2025 @c031a9c.
- Objects are bundles of role-bound property codes: color, center and shape as spatial semantic pointers, N = 4,096
  (src/vsa.py:29; object.py:170-185).
- `program_heuristic` (src/programs.py:638 onward) compares input and output objects property by property, with one
  dot product per role (object.py:181-185). It dispatches on which role changed: identity when nothing changed, recolor
  when color changed, recenter or extract when position changed, and so on.
- It is a hand-written difference-to-operator table read off role similarities.
- `compute_similarity_heuristic` (src/objobj_solver.py:1227-1253) picks which property a rule depends on. It compares
  within-class and between-class similarity per role, then applies a softmax with temperature 10.
- [paper] Scores: 10.8 % ARC-AGI-1-Train, 3.0 % Eval; 94.5 % Sort-of-ARC; 83.1 % 1D-ARC (claimed above GPT-4 at a
  tiny fraction of the cost).
- Fairness: the 1D-ARC comparison is against prompting a general LLM, not against a tuned search.

**2026 solver** [code] ARC-VSA-2026 @2c238aa, src/search.py.
- `deepcoder_rank` (search.py:334-393) scores programs by the product of MLP-predicted primitive probabilities.
- `vsa_score` (search.py:445-513) bundles those probabilities into a program vector `R = Q^T q`. It then decodes the
  vector by beam search with explaining-away: pick the primitive most similar to R, subtract its code
  (search.py:469-474, 485-490), recurse.
- Similar primitives therefore suppress each other, a learned "do not use two interchangeable primitives" prior.
- The evolutionary search (paper section 3.2.2) does two things:
  - scores attempted programs by a VSA improvement score: closer to the output grids than the input was;
  - when an attempt partially succeeds, re-predicts primitives on the residual task (predicted grid to output grid) and
    re-ranks.

Evidence (paper.pdf, figures 5-7, area under the cumulative "tasks solved vs programs proposed" curve on 53 ARC train
tasks solvable in their DSL with at most 2 object primitives) [paper]:

| arm | AUC |
|---|---|
| baseline (enumerate by primitive count) | 0.359 |
| naive DeepCoder-style enumeration | 0.708 to 0.772 |
| VSA program representation, enumeration | 0.782 |
| VSA-powered evolution (residual re-scoring) | 0.854 |
| evolution with random primitive codes | 0.839 |
| evolution with learned primitive codes | 0.830 |

- After 10 proposals, a median of 40 tasks solved against 25 for the naive solver; after 100 proposals, 51 against 35.
  The median proposals per task are 7x fewer than naive and 235x fewer than brute force.
- Fairness:
  - the metric is programs proposed, not CPU time;
  - the 53 tasks were selected to fit the DSL;
  - no CPU-equal comparison is given.
- **Correction by the main author (paper.pdf, figures 5 to 7, read directly):** evolution with residual re-scoring and
  *no* VSA scores 0.823 (figure 6, "Best Naive Evo."), against 0.782 for the best enumeration. That is the cleaner
  control: conditioning on partial results carries the gain. "Random codes" randomizes the *primitives'* codes only, so
  0.839 says nothing about graded output similarity. Every figure is the best of several configurations.
- The gain is mostly the residual re-scoring. With random codes, evolution keeps 0.839 of the 0.854 AUC, so the VSA
  algebra is not what carries it. Graded similarity of outputs and conditioning on partial success are.

Translation [inference]: REI's partial-match signal is exact per case, and the median best partial match on a failed
task is 0 cases.
- REI's pool property byte (rei/value_pool.py:22-23, 65-91) has `equal`, `length`, `in_target`, `target_in`, and `near`
  for numbers only (|v - t| <= 1). It has no graded closeness for lists or text.
- A graded similarity is exactly what ARC-VSA's improvement score supplies. That is candidate C1.
- ARC-VSA-2025's role-difference dispatch, generalized from hand-written to measured, is candidate C2.

### 1.4 Cost of HDC primitives on one core [inference, standard arithmetic]

- Binary codes, D = 1,024 bits: one comparison is 16 XOR + 16 popcount instructions, about 10 to 20 ns in Rust.
- A whole-pool scan of P = 10,000 values: about 160 k word ops, roughly 50 to 150 us.
- Bundling a list of length L <= 10 per example (`sum_i bind(pos_i, level(x_i))`, then majority): about L x D/64 word
  ops plus a D-wide threshold, roughly 1 to 3 us per value per example in Rust. That is about 10 us per value at 5
  examples, paid once when the value enters the pool.
- Python/numpy per-call overhead (about 1 to 5 us per call) would dominate. This must live in rei_native next to
  pool.rs, or be batched over the whole pool.

## 2. Networks without multiplication

### 2.1 Differentiable logic-gate networks (Petersen et al., NeurIPS 2022; arXiv 2210.08277)

How it works [code] difflogic @469702c:
- each neuron has 2 fixed random inputs and a softmax over the 16 binary Boolean functions, relaxed to probabilistic
  logic (functional.py:26-63; the mixture `bin_op_s` at :65-70; the layer forward at difflogic.py:95-107);
- training learns only the gate choice, and after training each neuron is discretized by `argmax` (difflogic.py:106);
- `CompiledLogicNet` emits C in which each gate is one bitwise expression on a 64-bit word (compiled_model.py:94-128),
  so 64 samples are evaluated per instruction;
- outputs are popcount-summed per class with a ripple adder made of gates (compiled_model.py:206-219).
- Cost per sample = gates / 64 word ops.

Evidence [paper], Tables 2-4; CPU numbers are one thread at 2.5 GHz, batched 64:

| data set | difflogic (acc, size, time) | others |
|---|---|---|
| Adult | 84.8 %, 1,280 gates, 5.1 ns | MLP 84.9 %, 3,810 params, 635 ns; logistic regression 84.8 %, 63 ns |
| Breast cancer | 76.1 %, 2.8 ns | MLP 75.3 %, 34 ns |
| MONK-2 | 90.9 % | logistic regression 61.4 %; MLP 100 % |
| MNIST | 97.69 %, 48 k gates, 625 ns | small MLP 97.92 %, 14 us |

- Fairness: same data and the same single thread, so the time comparison is fair. Note what the Adult row shows,
  though: logistic regression matches everything. The classifier only matters when the concept has feature
  interactions (MONK-2).
- Training is GPU-heavy: many epochs, and the relaxation evaluates all 16 gates per neuron.

### 2.2 Tsetlin machines (Granmo 2018, arXiv 1804.01508; tmu)

How it works [code] tmu @3ce88ea:
- A clause is a conjunction of included literals (features and their negations). Evaluation is one AND-compare per
  32-bit chunk of literals, with early exit (lib/src/ClauseBank.c:247-275 `cb_calculate_clause_output_predict`; the
  loop over clauses at :520-542).
- A class score is the signed, weighted sum of its clauses' outputs (vanilla_classifier.py:218).
- In the vanilla multiclass machine, clause banks and weight banks are populated per class (vanilla_classifier.py:107-122)
  inside a keyed container that accepts new keys (util/sparse_clause_container.py:67-77). A new class (a new
  operator or library entry) can get its own bank without touching the others.
- Learning is online, sample by sample, with integer automaton states. There are no gradients and no float math.
- The repository also has incremental clause evaluation for sparse changes (ClauseBank.c:544 onward).

Evidence [paper]: competitive with SVMs, random forests and simple MLPs on small benchmarks, and about 98.2 % on MNIST
in the original paper.
- Fairness: the comparisons are on standard benchmarks, but hyperparameters were tuned by the authors. I did not
  re-verify the tables.
- Interpretability is real: each clause is a readable AND of literals.

### 2.3 Weightless / lookup-table networks (WiSARD, ULEEN, LUTNet)

- WiSARD: RAM nodes indexed by tuples of input bits, one memory read per node.
- ULEEN (Susskind et al.) adds Bloom-filter RAMs and multi-pass training.
- LUTNet maps learned k-input LUTs onto FPGA fabric.
- [paper] Their headline gains are FPGA area and energy against binarized networks at roughly equal MNIST-class
  accuracy.
- I did not clone them: their advantage is hardware efficiency, which REI cannot use. On a CPU, a WiSARD node is one
  hashed memory read per tuple, comparable to a Tsetlin clause.

### 2.4 Judgment for REI [inference]

- **REI's evidence says speed is not where REI's budget goes.** PULSAR's 4.8x execution speedup completed no extra
  level, and its +4.4 valid per family came from coverage of the unfinished level
  (docs/imported/exnihilo/RESULTS.md, OB2 x PULSAR). A scorer that costs 30 ns instead of 300 ns per candidate only
  matters if scoring is a large share of the budget.
  - NEURO-C2's linear scorer (rei/neuro_c2.py) is already cheap.
  - NEURO-A's predictions are per task, so their cost is negligible.
- **What a Boolean learner can add is nonlinearity over property bits at linear cost, plus per-operator incremental
  learning.** The data says nonlinearity matters only when the target concept is interaction-heavy (MONK-2 vs Adult).
- **Whether "this tuple is useful" is interaction-heavy over BUSTLE bits is unknown.** GUIDE-1 (linear, neutral) and
  NEURO-C2 (per-operator linear, +2) are weak evidence that the bits themselves carry little.
- **Verdict:** difflogic, WiSARD and LUTNet are a dead end for REI as speedups. A Tsetlin machine survives only as the
  low-priority candidate C3, for its incremental per-operator banks and readable clauses.

## 3. Equality saturation and e-graphs

How it works [code] egg @73975c9:
- the e-graph is a hashcons `memo: HashMap<L, Id>` from canonical e-nodes to e-classes (src/egraph.rs:63-66);
- `add` looks up and inserts (egraph.rs:970-1070), `union` merges classes (:1147), and `rebuild` restores congruence
  closure (:1416);
- equality saturation applies rewrites until a fixpoint or a limit (src/run.rs:162-185: iteration and node limits,
  defaults 30 iterations / 10,000 nodes at :344-345).

babble [code] @115f920, src/learn.rs:1-15 (design) and :238-323:
- library learning by anti-unification over pairs of e-classes, on an e-graph saturated with domain rewrites;
- an abstraction is found if it matches "modulo equations", and candidates that cannot co-occur or are concrete are
  pruned (:307-323).
- [paper] Cao et al. POPL 2023 (arXiv 2212.04596): "better compression orders of magnitude faster than the state of
  the art" (DreamCoder's compressor). The abstract gives no numbers, and I did not extract the tables.

Program synthesis with e-graphs:
- Szalinski (CAD decompilation by rewrites) and Smith and Albarghouthi (VMCAI 2019, "equivalence reduction":
  enumerate only normal forms under learned or specified rewrite rules) both report large speedups.
- Fairness: Smith and Albarghouthi's baseline enumerates without the observational-equivalence dedup that REI has, so
  the speedups do not transfer.

Translation and judgment [inference]:
1. **Observational equivalence strictly dominates e-graph merging on the visible inputs.** Two programs that an e-graph
   proves equal have equal output vectors, so REI already merges them (engine/exnihilo/search.py:154-159). OE also
   merges coincidental equalities that no rewrite proves. Dropped duplicates never get children, so the subtree
   explosion is already cut. An e-graph can only save the execution of the duplicate itself.
2. **REI measured that saving.** OB2-0 and the frozen-protocol OB2 x PULSAR factorial (Ruler-style mined, certified
   unary-chain laws; RESULTS.md):
   - 1.59 M of 13.85 M candidates skipped (11.5 %);
   - +0.1 valid per family [0.0, 0.3];
   - mean completed level unchanged at 3.0.

   Unary chains are the easy part. Binary-operator laws (commutativity, associativity) would catch more. But the bound
   argument holds: even a perfect, free filter of all 75 % repeats is at most a 4x execution saving. PULSAR's 4.8x
   bought +4.4 per family and no extra level. A filter that catches perhaps 15 to 30 % of repeats is worth far less.
3. **Where e-graphs could still matter, outside the guide:**
   - babble-style compression of REI's solved programs into library entries modulo equations. This is library growth
     (TEACH territory, functions 3-4), not ranking.
   - E-graphs as the version-space data structure for top-down witness search (FlashMeta's VSA). REI's
     witness/backward machinery already plays that role.

**Dead end for the "do not repeat yourself" role.** Possible side use for library learning; out of scope here.

## 4. Candidate ideas for REI

### C1. Graded-closeness restarts ("HD sketch residuals"): rank pool values by graded similarity to the target, restart from the most improved

- **Replaces / serves:**
  - function 1: uses the examples directly;
  - function 2: one whole-pool scan;
  - function 3: needs no per-operator model, so new library entries cost nothing;
  - function 4: the code is value-level, not task-family-level;
  - function 5: no training, or a handful of role weights fit from REI's solved traces.

  It supplies the graded partial-progress signal that REI's exact per-case match lacks (median best match 0 cases).
- **Mechanism (five lines):**
  1. Encode every pool value's output vector as a fixed-width code. Per example, bundle role-filler pairs: positional
     codes (`bind(pos_i, level(x_i))`, with level codes correlated for nearby integers), a multiset code
     (`sum level(x_i)`), and length, sum and kind codes. Concatenate over examples. Do the same for the input and the
     target.
  2. Improvement score: `sim(v, target) - sim(input, target)`, per example, then the minimum or mean over examples.
  3. Whenever a level completes without a solution, take the top-k values by improvement score.
  4. Run a bounded sub-search from each, with that value as an extra input atom (or as the new input, the residual
     task value to target), sharing the remaining budget.
  5. Verify every result on all visible cases, as REI always does.
- **Best evidence:**
  - ARC-VSA-2026, evolution with residual re-scoring against enumeration: AUC 0.854 vs 0.782; 7x fewer proposals
    (median) than naive. With random codes it is 0.839, so the gain comes from graded similarity plus conditioning,
    not VSA algebra.
  - Not fair in CPU terms: programs proposed, 53 DSL-fitting tasks.
  - Nearest REI-side prior: Probe-style per-task adaptation, which was not tried.
- **Cost per decision:**
  - encoding is about 10 us per new value in Rust, paid once at insertion; at 10^5 values per task that is about 1 s
    of one core, too much at a 10 s budget;
  - cheaper: encode lazily, only the values of the last completed level, or sample;
  - a pool scan at D = 1,024 bits, P = 10^4 takes about 0.1 ms;
  - it is called only at level boundaries, so it is negligible per candidate.
- **Memory:** 128 B per value per example at D = 1,024 bits. 10^5 values x 5 examples is about 64 MB. Use D = 256 or
  store only top levels, which brings it to about 16 MB.
- **Training data and cost:** none required. Optional: fit 4 to 6 role weights by logistic regression on REI's solved
  traces (is the true intermediate value ranked high?). That is seconds of CPU.
- **New operator or library entry:** nothing to do. The code is of values, not operators.
- **Plugs into:**
  - a new native routine next to the pool properties (rei_native pool.rs; Python face rei/value_pool.py, alongside
    `signature`): `pool.sketch_scores(target)`;
  - a specialist with NEURO-C2's 'unused' placement (rei/neuro_c2.py SWITCHES; rei/defaults.py:290) that runs restarts
    on the allowance a failing solve leaves.
- **First test, offline:** on REI's solved dev traces, the rank of the true penultimate subprogram value in the pool
  under (a) the HD improvement score, (b) a plain non-HDC distance (length-normalized aligned L1 plus multiset Jaccard)
  and (c) REI's exact case count. HDC must beat (b), or the HDC packaging is pointless and (b) should ship.
- **Likeliest reason it fails:** graded closeness to the target is not on the path. Many solutions pass through values
  far from the target, such as indices, masks or sorted copies. Then the score ranks noise, the restarts burn budget,
  and the gain is negative. ARC grids are spatially smooth in a way REI's list tasks may not be.
- **Already tried?** No. The property byte has no graded list closeness. FAIL-0 (fragments from failed tasks) and
  macfac are different signals. REI's `decompose` uses exact structure, not graded similarity.

### C2. Operator-effect prototypes: a training-free operator prior that grows with the vocabulary

- **Replaces / serves:** the same channel as NEURO-A (task-level operator presence to cost tiers, +5 at work budget,
  parked). It removes NEURO-A's retraining need when the vocabulary grows (function 3).
- **Mechanism (five lines):**
  1. Use the same role-filler code `enc` as C1.
  2. For each operator or library entry f, compute an effect prototype offline from REI's own executions on probe
     inputs: `E_f = mean_x [enc(f(x)) - enc(x)]`, per role. Also record which roles f never changes.
  3. For a task, compute `delta = enc(target) - enc(input)` per example.
  4. Score `s_f = cos(delta, E_f)`, with hard vetoes when delta changes a role f never changes.
  5. Map the scores to cost tiers exactly as NEURO-A did.

  This is ARC-VSA-2025's `program_heuristic` (programs.py:638), generalized from a hand-written table to measured
  prototypes.
- **Best evidence:** weak and indirect.
  - ARC-VSA-2025's role-difference dispatch is part of a solver at 83.1 % on 1D-ARC (vs an LLM, not a tuned search).
  - NEURO-A's +5 shows the channel has value at work budget.
  - No fair head-to-head of a prototype classifier against an MLP on operator presence exists that I found.
- **Cost:**
  - per task, one delta per example plus about 100 to 300 dot products at D = 1,024, about 50 to 100 us;
  - per new library entry, its prototype from about 100 probe executions, about 1 ms.
- **Memory:** about 4 KB per operator at D = 1,024 float32 (or 128 B binary), so under 1 MB for 300 entries.
- **Training data and cost:** none beyond probe executions, which REI already runs (OB2's probe-fingerprint machinery
  in engine/examples/ob2_laws.py).
- **New operator or library entry:** compute its prototype. Nothing else changes. This is the point of the candidate.
- **Plugs into:** wherever NEURO-A's predictions became op cost tiers, plus a prototype table maintained by the TEACH
  store when an entry is admitted.
- **First test, offline:** operator-presence AUC on held-out solved tasks, prototypes against NEURO-A's MLP, with
  separate rows for operators absent from NEURO-A's training (zero-shot). Ship only if the in-vocabulary AUC is within
  a few points and the zero-shot AUC is clearly above chance.
- **Likeliest reason it fails:** effects of composed programs do not add up. The final delta of a 3-operator program is
  not near any single prototype. And many operators (filter, take, scan) have input-dependent effects whose mean is
  uninformative. It may also be "the same thing" as BUSTLE property relations (GUIDE-1, neutral) in vector form.
- **Already tried?** Partially. NEURO-A used the same channel with a trained MLP. GUIDE-1 used similar
  input-target property relations at the candidate level. The zero-shot, per-entry prototype is new to REI.

### C3. Bit-sliced Tsetlin clauses over property bits, one clause bank per operator (low priority)

- **Replaces / serves:** NEURO-C2's per-(operator, position) linear scorer (function 2). Adds interactions between
  property bits, online per-operator learning (function 3) and readable rules (could become TEACH-style lessons).
- **Mechanism (five lines):**
  1. Literals = the pool's 8 property bits per input x m inputs for each argument, plus their negations (rei/value_pool.py
     `signatures`).
  2. Each operator has its own bank of about 50 clauses (ANDs of literals), with positive and negative votes.
  3. A candidate's score is the vote sum.
  4. Evaluate bit-sliced across 64 candidates per machine word, as compiled difflogic does.
  5. Train online from REI's own searches: the ground-truth tuple positive, sampled proposals negative, as
     NEURO-C2's on-policy rule.
- **Best evidence:**
  - difflogic MONK-2: 90.9 % vs logistic regression 61.4 %, where the concept is interactive. Adult is a tie, where it
    is not. Fair: same data, same thread.
  - The Tsetlin per-class incremental banks are in code (vanilla_classifier.py:107-122).
  - No evidence inside a program search.
- **Cost:** about 50 clauses x ceil(2 x 8 x 5 x 2 / 64) = 3 words, so about 150 AND-compares per candidate, roughly
  30 to 80 ns native, or about 1 to 2 ns amortized when bit-sliced.
- **Memory:** a few KB per operator.
- **Training:** online, integer, seconds of CPU per thousand traces.
- **New operator:** a new bank, trained only on that operator's samples. Other banks are untouched.
- **Plugs into:** the scorer inside rei/neuro_c2.py (same proposal loop, same charging under rei/work.py).
- **First test, offline:** on NEURO-C2's training and validation traces, the ranking quality of Tsetlin vs NEURO-C2's
  linear model. Proceed only if it is clearly better.
- **Likeliest reason it fails:** the 8 property bits carry little signal whatever the classifier (GUIDE-1 neutral,
  NEURO-C2 +2). It is the same thing as NEURO-C2 with a nonlinear classifier, and expectations should be set
  accordingly.
- **Already tried?** The signal and placement, yes (NEURO-C2, GUIDE-1). The classifier, no.

## 5. Dead ends (summary)

| idea | why dead |
|---|---|
| Resonator factorization of (operator, arguments) | REI's operator semantics are not bindings. Where they are (add, offset, shift), the exact inverse via hash is cheaper and already in REI (witness, backward table) |
| NVSA-style rule abduction in VSA space | a closed four-rule hypothesis space with homomorphic encodings; REI's space is open and non-homomorphic |
| difflogic / WiSARD / LUTNet as faster scorers | scorer cost is not REI's bottleneck; at equal features they tie small MLPs and even logistic regression (Adult) |
| E-graphs / rewrite laws for the 75 % repeat rate | OE already merges everything an e-graph proves, and more. REI's OB2 factorial: 11.5 % skipped, +0.1 per family [0.0, 0.3], no extra level; even 4.8x throughput completes no extra level |
| Equality saturation as a version space for top-down search | REI's witness/backward machinery fills the role; no gain expected beyond PROP-0's |

Novelty: I found no prior use of graded hyperdimensional similarity of intermediate values for restarts in bottom-up
enumerative synthesis after searching arXiv and GitHub for "hyperdimensional program synthesis", "vector symbolic
program synthesis" and "resonator network program search". The closest work is ARC-VSA-2026 (evolutionary, top-down,
ARC grids) and Probe (partial solutions by exact case match).

Sources: torchhd, ARC-VSA-2025/2026, difflogic, tmu, egg and babble at the commits above; arXiv 2007.03748, 1906.11684
(Kent et al., HTML v4), 2203.04571, 2511.08747, 2210.08277 (Tables 2-4), 2212.04596, 1804.01508;
https://pages.cs.wisc.edu/~aws/papers/vmcai19.pdf; ARC-VSA-2026 paper.pdf (OpenReview aNWQsETQnt).
