# PROJECT QUASAR: Q1 computational headroom (2026-12-02; dev, toy scale)

Proposed by Astra (research/chatgpt_outbox.md, 2026-12-02): computational invention across heterogeneous paradigms
(Boolean, multi-valued, probabilistic, reversible, quantum-inspired, tensor-network, continuous). The paradigms are
starting materials, not destinations. **Q1** is the cheap oracle/headroom step: if quantum-inspired mechanisms cannot
beat strong classical baselines even under favorable conditions, abandon them cheaply.

**Ground rule.** Every "quantum" mechanism here is simulated on a classical CPU. Nothing in this document is evidence
about physical quantum advantage, and simulated superposition is not parallelism we get for free: its cost is the
bond dimension (rank) of the tensors, which is paid in full below.

Code: `examples/quasar_oracle_search.py` (Q1a), `examples/quasar_generative.py` (Q1b). Both are standard-library
Python (the project venv has no numpy; no dependency was installed). Raw results: `results/quasar_q1/`.

## 1. What the four papers actually show

Authors, venues and identifiers were checked against the arXiv abstract pages (and the APS DOI) on 2026-12-02.
Numbers below come from the arXiv HTML full texts, read through a summarizing fetch tool; quantities marked *(fig.)*
are only in figures. Spot-check the starred numbers against the PDFs before quoting them externally.

### 1.1 Stoudenmire & Waintal, "Opening the black box inside Grover's algorithm", Phys. Rev. X 14, 041029 (2024); arXiv:2303.11317

* **Mechanism (QiGA).** Apply the Grover oracle *once*, classically, to the uniform state, as a product of clause
  operators in matrix-product-operator form; subtract the uniform state; what remains is an MPS that encodes exactly
  the solutions. Solutions are then sampled or enumerated from the MPS. QiGA-2 instead reconstructs solutions bit by
  bit from individual amplitudes (any amplitude simulator, e.g. stabilizer methods for near-Clifford circuits; tensor
  cross interpolation reported up to n = 1000 for the easy cases).
* **What it shows.** Grover's quadratic speedup is not an a-priori quantum advantage once the oracle's "source code" is
  available: the number of oracle *simulations* becomes linear, and the cost moves into the entanglement (bond
  dimension) of the oracle, which is strongly problem dependent. Random 3-SAT at clause ratio 4.2: maximum rank 467 at
  n = 30 (21 s) and 10,374 at n = 40 (6.5 h); a quasi-1D family stays at rank <= 22 and is linear in n. The paper also
  argues that noise makes Grover's success probability decay double-exponentially with qubit count.
* **Structural assumption.** Low entanglement of the oracle circuit in the chosen qubit order (banded or quasi-1D
  structure), and few solutions (the authors note exponentially many solutions would need the method revisited).
* **Baselines.** The paper is explicit that its implementation is "far slower" than dedicated classical SAT solvers,
  which solve typical n = 40 random 3-SAT in under a second; it cites Schöning-type heuristics and notes n ~ 10,000
  3-SAT instances are routinely solvable. It does **not** compare with decision diagrams (BDDs) in the parts we read.
  The claim is about the *quantum* algorithm (no generic speedup), not that QiGA beats classical solvers.

### 1.2 Alcazar, Ghazi Vakili, Kalayci & Perdomo-Ortiz, "Enhancing combinatorial optimization with classical and quantum generative models", Nat. Commun. 15, 2761 (2024); arXiv:2101.06250

* **Mechanism (GEO / TN-GEO).** Fit a generative model (here an MPS Born machine, p(x) = |psi(x)|^2 / Z) to the
  best solutions observed so far (softmax-weighted by cost), sample new candidates, post-select feasibility, evaluate,
  repeat. "Booster" mode seeds the model with another solver's evaluations; "stand-alone" mode starts from scratch.
* **Problem.** Cardinality-constrained mean-variance portfolio optimization on S&P 500 subsets.
* **Results as stated.** Booster: seeded with the best 1,000 of 10,000 simulated-annealing evaluations, TN-GEO beats
  the classical-only continuation on average, more so at larger N (N up to 500, kappa 30/50) *(fig.)*. Stand-alone
  (N = 30-100, kappa = N/2): better than random search, conditioned random search, simulated annealing and GPyOpt
  Bayesian optimization *at a fixed number of cost-function calls* *(fig.)*. Against nine published portfolio
  heuristics on the OR-Library sets (N <= 225): statistically better than 2 (GTS p = .036, PBILD p = .008), not
  distinguishable from 7, with losses concentrated against GRASP, ABCFEIT, HAAG, VNSQP and RCABC.
* **What is not shown.** Wall-clock or training cost is not compared in the stand-alone setting (the regime is
  "evaluations are expensive"). The MPS does not enforce cardinality (infeasible samples are discarded). Bond
  dimensions are not reported in the text. No comparison with simple estimation-of-distribution algorithms (UMDA,
  PBIL, Bayesian-network EDAs), which are the natural classical analogue of "learn a distribution of good solutions".
  The authors say it is still open when and where TN-GEO helps.

### 1.3 Meiburg, Chen, Miller, Tihon, Rabusseau & Perdomo-Ortiz, "Generative learning of continuous data by tensor networks", arXiv:2310.20498 (v2 2024)

* **Mechanism.** Continuous MPS Born machine: each real variable is mapped through an isometric feature map
  (Fourier, Legendre, Hermite, ... of dimension D) into an MPS; density = |Phi(x)|^2; exact marginals and sampling in
  O(N(chi^2 D + chi D^2)); DMRG-style training; a trainable compression layer D -> d.
* **Results.** Universal-approximation theorems (rigorous on compact domains; constants grow fast with smoothness).
  Experiments are small: rotated hypercube N = 5, two moons, Iris (150 samples), a 16-spin XY model where the MPS
  reached KL ~0.52 against ~0.6 for a VAE (the only external baseline). Real-valued networks often failed to converge.
* **Baselines not compared.** Kernel density estimation, Gaussian mixtures, normalizing flows, autoregressive models.
  This is a model-class paper; it makes no optimization or search claim. **Not reproduced** here (out of Q1 scope:
  it supplies a continuous Born machine, not a search mechanism); its relevance is limited to "MPS density models
  exist for continuous parameters" if Genesis ever needs one.

### 1.4 Lopez-Piqueres, Chen & Perdomo-Ortiz, "Symmetric tensor networks for generative modeling and constrained combinatorial optimization", Mach. Learn.: Sci. Technol. 4, 035009 (2023); arXiv:2211.09121

* **Mechanism.** Encode integer equality constraints Ax = b as U(1) charge conservation in a block-sparse MPS, so
  every sample is feasible and parameters live only in allowed charge sectors.
* **Results.** Against an *unconstrained* MPS and a constrained uniform sampler: for N = 20 with two equations and
  1% of solutions as training data, the symmetric MPS generated ~50% of the unseen solutions vs ~3% for the vanilla
  MPS; at N = 30 fewer than 20% of vanilla samples were valid; on a cardinality-constrained "negative separation"
  problem at N = 50 (kappa = 25) the model's sample utility improved from -11.05 to -20.0 over six steps (uniform
  sampler -9.64; best cost -20 vs optimum -26); much lower wall time and memory than the vanilla MPS *(fig.)*.
* **Baselines not compared.** Simulated annealing, MIP solvers (Gurobi/CPLEX), constraint programming, or any
  constrained classical sampler other than uniform. Finding all link charges for general constraints is described as
  likely #P-hard; bond dimension can grow exponentially for assignment-type constraints.
* **Reproduced only in part:** Q1b projects the Born machine onto the cardinality sector (charge-resolved
  environments), which reproduces "valid samples by construction"; it does not reproduce the block-sparse
  parameterization or its parameter savings.

### 1.5 The classical alternatives these papers sit next to

* **Constraint solvers (DPLL/CDCL, MIP, CP).** Decide satisfiability and find one solution, usually far faster than
  any compiled representation; QiGA's authors concede this for SAT.
* **Decision diagrams (OBDDs, and d-DNNF / SDD knowledge compilation).** Compile a Boolean function along a variable
  order; count and sample uniformly in time linear in the diagram. An exact MPS of a 0/1 function along the same
  order has, at every cut, rank <= the number of distinct non-false subfunctions at that cut (the OBDD cut width):
  the BDD's cut nodes *are* a valid bond basis. So QiGA's final MPS is never larger than the OBDD, and is smaller
  only when subfunctions are linearly dependent over the reals. BDDs get variable reordering (sifting) for free;
  MPSs face the same ordering problem with no standard remedy.
* **Probabilistic search and EDAs.** Simulated annealing, tabu, GRASP; estimation-of-distribution algorithms
  (UMDA/PBIL for product models, MIMIC/BOA for dependency trees and Bayesian networks). An MPS Born machine with bond
  dimension 1 *is* a product model; bond dimension chi > 1 adds correlations along a chain, which a chain-structured
  Bayesian network or a dependency tree also represents.
* **Ordinary tensor methods.** Dynamic programming over a band or tree decomposition, transfer matrices, and tensor
  contraction for counting (#SAT via tree decompositions) exploit exactly the locality that keeps MPS bond dimension
  small, without the generative-model wrapper.

## 2. Q1a: MPS oracle image vs brute force, OBDD and DPLL

`examples/quasar_oracle_search.py`; `results/quasar_q1/q1a_oracle_search.{json,log}`; summary script
`results/quasar_q1/diagnostics/sum_a.py`. Five instances per size. All arms run sequentially in one Python process.
The MPS is built QiGA-style: each clause is applied as (1 − projector) to the all-ones MPS in order of its largest
variable, then compressed losslessly by two rank-revealing QR sweeps. "Peak" is the largest bond dimension held
before a compression, an upper bound on QiGA's entanglement barrier. Times are medians in seconds: build plus count
plus 100 uniform samples for MPS and OBDD; find-one for DPLL; full enumeration for brute force (n <= 20). Counts from
MPS, OBDD and brute force agree on every CNF instance (asserted), and all MPS samples are solutions.

| family, n | solutions (median) | MPS final rank, median / max | MPS peak | OBDD cut width, median / max | MPS s | OBDD s | DPLL find s | brute s |
|---|---|---|---|---|---|---|---|---|
| random 3-SAT 16 | 2 | 2 / 4 | 36 | 2 / 4 | 3.5 | 0.005 | 0.0004 | 0.044 |
| random 3-SAT 20 | 3 | 2 / 8 | 84 | 2 / 10 | 35 | 0.016 | 0.0008 | 0.68 |
| random 3-SAT 22 | 19 | 8 / 8 | 124 | 8 / 8 | 137 | 0.24 | 0.004 | — |
| random 3-SAT 24 | 62 | 8 / 15 | 212 | 9 / 21 | 404 | 0.045 | 0.001 | — |
| banded 3-SAT 40 | 1.3e5 | 5 / 7 | 12 | 6 / 8 | 0.56 | 0.014 | 0.002 | — |
| banded 3-SAT 80 | 2.0e9 | 5 / 7 | 12 | 6 / 7 | 0.93 | 0.023 | 0.004 | — |
| banded 3-SAT 160 | 1.9e17 | 6 / 7 | 12 | 7 / 9 | 3.8 | 0.093 | 19.1 | — |

Random 3-SAT uses clause ratio 4.2 (QiGA's setting), n = 8–24. Banded 3-SAT puts every clause inside 5 consecutive
variables, at ratio 3.0. Full tables for n = 8–24 are in the log.

**Multiplexer f = data[address], data bits ordered before address bits** (a known bad order for OBDDs):

| address bits (n) | MPS rank | OBDD cut width, data first | OBDD cut width, address first | MPS s | OBDD s, data first |
|---|---|---|---|---|---|
| 3 (11) | 8 | 255 | 8 | 0.010 | 0.001 |
| 4 (20) | 16 | 65,535 | 16 | 0.18 | 0.33 (196,590 nodes) |
| 5 (37) | 32 | > 1M-node cap | 32 | 3.9 | aborted |
| 6 (70) | **58 (true rank 64)** | > 1M-node cap | 64 | 122 | aborted |

**Findings.**
1. **QiGA reproduces.** One oracle application yields an MPS from which exact counts and exact uniform samples come
   directly. Random instances show the predicted entanglement barrier: peak bond dimension 212 at n = 24, against a
   final rank of 8–15. Banded instances stay at rank <= 7 and grow linearly in n, as the paper reports for quasi-1D.
2. **MPS rank <= OBDD cut width held at every cut of every instance** (the BDD's cut nodes form a valid bond basis).
   The MPS is often slightly smaller (e.g. at n = 24, max 15 vs 21), because subfunctions can be linearly dependent
   over the reals. That gain is small on SAT and costs a great deal. In the same interpreter, building, counting and
   sampling with the OBDD was faster on every instance. Per-instance ratios (MPS time / OBDD time) on random 3-SAT:
   n = 16: 360–2,990×; **n = 18: 364–4,404× (median 492×)**; n = 20: 780–3,450×; n = 22: 30–3,145×; n = 24:
   1,178–30,129×. On banded instances the ratio was ~40×. The OBDD uses integer counts and no tolerance, and it is
   exact. (A figure of "267–1000× at n = 18" circulated from an interim progress note; the recorded per-instance
   range above supersedes it.)
3. **To find one solution, DPLL wins by four to five orders of magnitude** on random instances (1 ms vs 404 s at
   n = 24), as QiGA's authors concede for SAT. Our naive DPLL has no clause learning and needed 19 s on banded n = 160
   (two of five instances are UNSAT and must be refuted). The OBDD (0.09 s) and the MPS (3.8 s) handled those, but a
   CDCL solver or BDD-based refutation is the fair comparison there, not the MPS.
4. **Real separation exists only against a fixed bad variable order.** On the data-first multiplexer, real rank is
   2^a while OBDD width is 2^(2^a) − 1. The MPS builds n = 37 and n = 70, where the OBDD exceeds a million nodes. But
   reordering the OBDD (address first) gives width 2^a, *identical to the MPS rank*, in under a millisecond. BDD
   packages do this automatically (sifting). The MPS has no comparable standard remedy.
5. **Floating point is a real hazard.** At n = 70 the rank-revealing QR (relative tolerance 1e-9) kept 58 of the true
   64 directions. The MPS count was 3.0e20 against the exact 2^69 = 5.9e20, an error of about 2×, and this run had no
   assertion to catch it. An earlier echelon-form compression blew the gauge up to 1e240 and falsely declared an
   n = 14 instance UNSAT (fixed by switching to orthonormal factors; the failure is recorded in the code). The
   OBDD's integer arithmetic has neither failure mode.
6. **Limits.** Pure-Python linear algebra (no numpy, no SVD) inflates MPS times relative to an optimized library.
   The ratios to the OBDD are large enough that a 10–100× constant factor does not change the ranking. Sizes are
   small (n <= 24 random). We did not test QiGA-2, tensor cross interpolation, or CDCL and d-DNNF/SDD compilers.

## 3. Q1b: Born-machine GEO vs random, simulated annealing and UMDA

`examples/quasar_generative.py`; `results/quasar_q1/q1b_generative.{json,log}` (portfolio) and
`q1b_generative_chain.{json,log}` (chain). Six instances × three seeds per configuration; every arm of a run shares
one instance and one worker process (arms in shuffled order), so equal-time comparisons are within-run.
Regret = (best − optimum) / (random median − optimum): 0 is optimal, 1 is a typical random portfolio. Optimum:
exhaustive for N = 20; exact banded DP for the chain family; for portfolio N = 40 a *reference* (best of 6 long SA
runs), not a certified optimum. W/L = runs in which tn4 is better / worse than the arm.

**Families.** *Portfolio*: mean-variance with market + 4 shuffled sectors, kappa = N/2 (GEO's setting, synthetic data).
*Chain* ("favorable to MPS"): random frustrated couplings only between variables at distance <= 2 in the MPS order,
kappa = N/2, so the bond dimension can capture all interactions.

| N, budget | random | SA | UMDA | tn1 (χ=1) | **tn4 (χ=4)** | SA, tn4's time | random, tn4's time |
|---|---|---|---|---|---|---|---|
| portfolio 20, 300 evals | 0.231 | **0.001** (hit 94%) | 0.006 (89%) | 0.001 (94%) | 0.031 (28%), 27 s | 0.000 (100%) | 0.000 (94%) |
| portfolio 40, 1000 evals | 0.365 | **0.002** (56%) | 0.005 (56%) | 0.007 (67%) | 0.108 (0%), 277 s | 0.000 (100%) | 0.122 (0%) |
| chain 40, 1000 evals | 0.382 | **0.015** (28%) | 0.048 (11%) | 0.031 (28%) | 0.099 (0%), 181 s | 0.000 (100%) | 0.144 (0%) |

tn4 W/L, equal evaluations: vs SA 0/13 (N = 20; 5 ties), 0/18, 0/18; vs UMDA 0/13, 0/18, 4/14; vs tn1 0/13, 0/18,
2/16; vs random 18/0 everywhere. Equal time: vs SA 0/13, 0/18, 0/18; vs random 0/13, 10/7, 16/2.
Exact DP on the chain family: **~2 ms per instance** (vs 181 s for tn4).

**Findings.**
1. **At equal evaluations (the regime GEO claims), the χ = 4 Born machine loses to simulated annealing, to UMDA and to
   its own χ = 1 ablation in every configuration**, including the chain family built to suit it. It beats only
   random search. Under this protocol, the extra bond dimension made optimization worse, not better.
2. **At equal wall clock, the comparison is not close.** tn4 costs 180–280 s per run in pure Python (fitting is
   ~95% of it); in that time incremental SA makes 41–49 million proposals and always reaches the optimum or
   reference. tn4 does not reliably beat even random search at equal time.
3. **The structure that favors an MPS also enables an exact classical method.** On the chain family, banded dynamic
   programming over (count, last two bits) returns the certified optimum in ~2 ms. The same locality that bounds bond
   dimension bounds the DP state.
4. **Diagnostics (why tn4 loses; `results/quasar_q1/diagnostics/`).** Gradients match finite differences in sign
   (84/84 coordinates); the projected normalization equals brute force; samples match the exact distribution (total
   variation 0.01 over 40k draws, the sampling-noise floor); every sample is feasible by construction. No random
   top-ups were needed (the model always produced unseen candidates). **Higher bond dimension gave a better fit but
   worse optimization:** χ = 4 fits the elite better than χ = 1 (training NLL after 120 steps 22.4 vs 24.8; the
   uniform start is 25.7), yet its samples are worse. Over-fitting to the few elite examples (2211.09121 reports
   U-shaped test loss in bond dimension) is one candidate explanation. **It is not established:** we measured no
   held-out likelihood and tried no regularization, no softmax weighting and no other step counts. Other candidates
   are a fit-versus-exploration trade-off (a sharper model explores less) and optimizer dynamics at χ > 1.
5. **Limits.** Toy sizes (N <= 40); hyperparameters fixed in advance and not tuned (top-25% elite instead of GEO's
   softmax weighting; Adam lr 0.05; 40 then 10 steps per cycle; χ fixed at 4, no bond-dimension adaptation; no
   regularization). A tuned TN-GEO could do better at equal evaluations; nothing here suggests it would approach SA at
   equal time. The portfolio run shared the machine with the single-process Q1a run; arms within a run share that
   load. Booster mode (seeding from SA) was not run.

## 4. Headroom verdict

**No headroom found at equal compute, under this protocol.** These are negative results for the specific
mechanisms, sizes (n <= 24 random SAT, N <= 40 optimization), pure-Python implementation and fixed hyperparameters
used here. They are not a universal rejection of tensor networks.

**Negative findings (registered; Q1a, Q1b):**
1. **MPS oracle construction is much slower than an OBDD of the same function.** On random 3-SAT at n = 18 it was
   364–4,404× slower per instance (median 492×); over n = 16–24 the range is 30–30,129×. It was ~40× slower on banded
   instances. Counts agreed exactly.
2. **The MPS failed numerically on the largest multiplexer (n = 70).** Rank-revealing QR kept 58 of 64 directions and
   the count came out 3.0e20 instead of 2^69 = 5.9e20. An earlier compression gave a false UNSAT at n = 14.
3. **The Born machine underperformed simpler methods.** At equal evaluations χ = 4 lost to SA (0 wins / 18 losses at
   N = 40, both families), to UMDA and to its own χ = 1 ablation. Higher bond dimension gave a better fit but worse
   optimization. The cause is not established.
4. **Exact DP dominated on chains.** On the family built to favor an MPS, banded DP returned the certified optimum in
   ~2 ms per instance, against 181 s for χ = 4 at a worse result.

**Policy (Astra, 2026-12-02):** no further expensive quantum-inspired reproductions without a concrete hypothesis
about which bottleneck they address.

Summary by mechanism:

| Mechanism | Beats | Loses to | Verdict |
|---|---|---|---|
| QiGA, an MPS image of a structured oracle (Q1a) | brute force once n >~ 20; naive DPLL at *refuting* banded UNSAT instances; an OBDD held to a bad variable order (multiplexer, exponential gap) | OBDD under the same order (30–30,129× faster per instance, exact); OBDD with reordering (same size as the MPS); DPLL at finding one solution (10^4–10^5×) | **negative** as a search mechanism; the representation is a real-valued cousin of OBDD/knowledge compilation |
| Real-rank compression (MPS rank < OBDD width) | OBDD width by a small margin on SAT; exponentially on data-first multiplexer | variable reordering, which closes the gap; floating-point loss (n = 70 count wrong by 2×) | **narrow**: real only for additive structure under a fixed order |
| TN-GEO Born machine (Q1b) | random search at equal evaluations | SA, UMDA and its own χ = 1 ablation at equal evaluations, on both families; SA by ~10^4–10^5× more evaluations at equal time; exact DP on the chain family (2 ms) | **negative** at this scale and protocol |
| Constraint-projected sampling (from 2211.09121) | rejection sampling (every sample feasible, no wasted draws) | nothing measured; conditioned sampling is also available to classical EDAs by the same DP (our UMDA used it) | **neutral**: a useful tool, not a tensor-network advantage |

**Where it could still matter (not tested here, stated so nobody over-reads the negative):** (i) when evaluations
are truly expensive (minutes per evaluation, e.g. a physical experiment or a long simulation), model fitting is
cheap by comparison and GEO's equal-evaluation regime is the right one. Even there, our tn4 lost to SA and UMDA, so
the case would have to be made by a tuned TN-GEO against tuned EDAs and Bayesian optimization. (ii) Functions with
additive, low-real-rank structure under an order you cannot change. (iii) Continuous MPS density models (2310.20498)
as one more density estimator, with no search claim.

**Does any of it apply to Genesis's program-synthesis bottleneck?** The bottleneck is the number of observationally
distinct programs per level. The relevant candidate is "learn a distribution over promising programs from past
solutions" and use it to order or prune enumeration.
* **That mechanism already exists in Genesis, in its classical form, and is measured.** DreamCoder-lite prices
  productions by their frequency in past solutions (a unigram grammar). In RESULTS "DC" this gave related tasks
  **+5 [+1, +9]** from prices alone and unrelated tasks **−12 [−19, −6]** (learned priors are bets on the
  distribution). Prior art: DreamCoder (Ellis et al., arXiv:2006.08381) and distribution-based enumeration such as
  Heap Search (Fijalkow et al., AAAI 2022, arXiv:2110.12485), which enumerates programs in exact order of a
  probabilistic grammar. Both were verified on arXiv 2026-12-02.
* **What a tensor network would add** is correlation between choices (context-dependent production probabilities).
  Q1b is evidence against assuming that helps. At equal evaluations the χ = 1 (independent) model beat χ = 4 on
  every family, although χ = 4 fit the elite better. Genesis has very few past solutions per concept, which is the
  same small-data regime, though the cause of the Q1b gap is not established.
* **Shape mismatch.** Programs are variable-size typed trees, and an MPS models fixed-length strings. A tree tensor
  network or a probabilistic grammar with parent context is the natural form. The classical form (bigram/contextual
  PCFG plus heap search) is cheaper, exact to enumerate in probability order, and already in the literature.
* **The cheapest test, if anyone wants one:** compare a unigram grammar with a parent-conditioned (bigram) grammar,
  both with heap-search order, against plain enumeration at equal wall clock on fresh families. Only if bigram beats
  unigram is any higher-order model (tensor network or otherwise) worth trying. This is a Genesis/OUROBOROS
  question, not a QUASAR one.
* **Q1a's transferable lesson is the classical one.** Compile constraints into decision diagrams and use exact
  counting and DP where structure is banded. EVENT HORIZON's deductive-pruning (AB) track and OUROBOROS's
  "how Genesis computes" are better homes for it than quantum inspiration.

**Recommendation.** Stop the quantum-inspired line at Q1, which is Astra's "abandon cheaply" branch. Keep the two
reproductions as baselines and cautionary examples. QUASAR redirects to representation selection across paradigms
(section 5): which classical substrate fits which task structure, and whether giving Genesis access to one helps.

## 5. Representation selection across paradigms (redirect, 2026-12-02)

Question: Genesis currently searches one representation, compositional enumeration of executable JSON programs. Other
paradigms compile or solve particular structures exactly. Which would be useful substrates, and how would we know?
Rule for every row: measure the failure first (oracle headroom), then give Genesis *access* to the substrate as a
callable, priced operator, and compare with plain Genesis at equal wall clock on a fresh family it currently fails.
Access costs are charged (lesson: knowledge has a branching cost).

| Substrate | Solves well | Cost | Status here | Smallest experiment |
|---|---|---|---|---|
| **OBDD** (decision diagrams) | Boolean relations and constraints: exact equivalence, counting, uniform sampling, all solutions at once | Linear in diagram size; size exponential under a bad order; reordering helps but is heuristic | built, pure Python, checked against brute force (Q1a) | A Boolean-concept family (infer f over k <= 12 bits from examples; or count/sample solutions of small CSPs). Arm A: plain Genesis. Arm B: Genesis plus a `bdd_compile` operator that turns the examples or constraints into an OBDD that a program can query. Measure solves at equal time. Do first: confirm Genesis fails these tasks today. |
| **Dynamic programming** (bounded-state scan/fold) | Local sequential dependencies: recurrences, running aggregates, banded optimization | O(length × states); states exponential in bandwidth or treewidth | built for banded quadratic + cardinality (Q1b, 2 ms) | list_functions tasks still unsolved with the +structure+map/filter substrate (LF: 36/250) that need running state. Give Genesis a `scan(step, init)` combinator whose step is enumerated with a small state; compare at 10 s per task. Overlaps the planned higher-order step (map/filter/fold) and should be merged with it, not duplicated. |
| **SAT / constraint solving** | Exact constraints with holes: filling constants or choices in a sketch (CEGIS) | NP-hard worst case; CDCL is excellent in practice; our DPLL is a toy without clause learning | toy DPLL only; a real solver (pysat or z3) would need Frank's OK to install | Tasks that fail because of constants (LF A2: constants did not help, since each one costs depth). Enumerate program shapes with integer holes and let a solver fill the holes from the examples. Compare with enumerating the constants, at equal time. |
| **E-graphs** (equality saturation) | Families of equivalent expressions: merging provably equal programs before execution, and rewriting libraries | Saturation can blow up; needs a rewrite set; prior art "egg" (citation not yet verified) | not built | Measurement first, no build: Genesis's observational equivalence already merges every program that agrees on the inputs, so e-graphs cannot reduce distinct behaviors per level. Their only possible gain is avoided execution cost. Count what fraction of executed candidates a 20-rule rewrite set would have discarded before execution, and the seconds saved. This belongs to PULSAR/OUROBOROS. |
| **Tensor networks** (MPS Born machines, MPS images) | Structured probabilistic models over fixed-length assignments with chain or tree correlations; additive low-rank structure under a fixed order | O(N χ³) per sweep; χ grows with correlation; float tolerance risk | built (Q1a, Q1b); negative under this protocol | None recommended. A prerequisite test is the unigram vs parent-conditioned grammar comparison (section 4): only if correlations between program choices help at all is any higher-order model worth trying. |
| **Compositional enumeration** (current Genesis) | General executable hypotheses with no structure assumed | Exponential in depth; observational equivalence prunes | strongest baseline (BC) | The control arm in every row above. |

**Selection itself** is the interesting research question for QUASAR: given a task family, can Genesis learn which
substrate to call? It only becomes testable after at least two rows above show a positive access effect on
different families. Until then, a selector has nothing to select.

## 6. Capability records

Machine-readable records for the reusable mechanisms built here are in `results/quasar_q1/capabilities_q1.json`
(fields: id, contract, cost, limitations, status, tests, evidence), for the shared capability registry.

## 7. Registry

Registered in `research/hypotheses.json`:
* **Q1a** (dev, negative): "An MPS image of a structured oracle (QiGA) gives classical search or counting headroom
  over decision diagrams and constraint solvers at equal compute." Not supported.
* **Q1b** (dev, negative): "A tensor-network Born machine learning good solutions (TN-GEO) beats SA and an EDA at equal
  evaluations or equal time." Not supported. χ = 4 is worse than χ = 1.
Neither is confirmatory: the panels were authored here and the protocol was fixed by the author before running. A
confirmation would need independently authored instances and a tuned TN-GEO. Given the size of the gaps, we do not
recommend spending one.
