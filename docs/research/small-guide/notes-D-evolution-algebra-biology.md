# SMALL-GUIDE notes D: evolutionary selection, algebraic identification, biology, odd combinations (2026-12-22)

Scope: (1) lexicase and its down-sampled variants, quality diversity, novelty search; (2) identifying a composition from
input/output behavior (sketches, LSH, sparse recovery, Fourier, group testing, inverse lookups); (3) biology beyond the
mushroom body; (4) unusual combinations. Labels as in `CONTEXT.md`: [code] file:line @commit, [paper], [inference].

Repositories read (shallow clones in `D:/Repos/arena/small-guide/`, read only, nothing built or run):

| name | commit |
|---|---|
| propeller (lspector) | `e81fc7e06451a0b23df1f77f4cb53f6d8858e420` |
| Clojush (lspector) | `e2c9d8c830715f7d1e644f6205c192b9e5ceead2` |
| pyribs (MAP-Elites library) | `29fa9b0b85b6623f8e0384c910c6f5bfffcdaac0` |
| ffx (Fast Function Extraction) | `e2c9df166609a80e36dcab41cc59a5804db4e348` |
| pysindy (sparse regression) | `c4421fcec275c8f4cc5c1e93bebb961b212067ae` |

SyMetric (metric program synthesis) is cited from its paper text; its artifact is a 1.7 GB Zenodo tarball, not fetched.

---

## Part 1. Evolutionary selection: what it does per evaluated program

### 1.1 Lexicase selection

**Code.**
- propeller `src/propeller/selection.cljc:16-33` @e81fc7e: shuffle the case indices; start from one random
  representative per distinct error vector (`group-by :errors`, line 24, which is observational-equivalence dedup);
  keep only the survivors whose error on the current case equals the minimum among survivors (lines 28-32); stop when
  one survivor or no cases remain.
- Clojush `src/clojush/pushgp/selection/lexicase.clj:20-34` @e2c9d8c: the same, plus `lexicase-slippage` (random early
  stop, line 28) and meta-error case orderings (lines 4-18).
- Epsilon lexicase (propeller `selection.cljc:73-105`): a survivor passes a case if within the median absolute deviation
  of the best, for real-valued errors.
- Motley batch lexicase (`selection.cljc:52-71`): sums errors over random batches of cases before filtering.

**What the credit is.** The error vector per training case. In PSB2 the per-case error is already finer than pass/fail:
Levenshtein distance for string outputs (`src/propeller/problems/PSB2/spin_words.cljc:83-86`), absolute difference for
integers (`fuel_cost.cljc:68-71`). So "case by case" in practice means case by case *with a graded error*, and the
selection only uses the order of errors on each case, never their sum.

**What it does per evaluated program [paper + inference].** An individual is selected only if it is the best (tied) on
some ordering of cases. Specialists that are elite on a rare case survive even if their total error is bad. La Cava et
al. ("A probabilistic and multi-objective analysis of lexicase selection", ECJ 2019) show that lexicase only ever selects
individuals on the boundary of the Pareto front over cases. Selection cost per draw is O(population x cases visited).

**Evidence with numbers.**
- Down-sampled lexicase on PSB2 (Helmuth and Spector, Artificial Life 27(3-4), 2021, arXiv 2106.06085, Table 5): with
  the down-sample rate 0.25 and generations scaled so total program evaluations are equal, down-sampling solved 4
  problems that full lexicase never solved, was significantly better on 8, and never significantly worse. **Fair**:
  equal evaluation budget, same system, 100 runs per problem.
- Informed down-sampling (Boldi et al., arXiv 2301.01488, ECJ 2024): Fizz Buzz (PushGP) lexicase 13/100, random
  down-sampling at 0.05 64/100, informed down-sampling at 0.05 95/100. Count Odds: lexicase 24, random down-sampling 26
  at best, informed better. **Fair** under equal evaluations. Code is propeller `src/propeller/downsample.cljc:23-40`
  (farthest-first case selection by case distance) and `:61-72` (distance between two cases = number of individuals that
  are solved on one and not the other, `math/step` of the error), `:114-132` (distances refreshed from a small parent
  sample).
- The lesson for REI [inference]: the gain comes from spending the evaluation budget on *non-redundant* cases. Many
  cases measure the same thing; dropping the redundant ones buys more search. This is the same economics as REI's
  budget-bound enumeration.
- Big versus small: Sobania, Briesch and Rothlauf (GECCO 2022, arXiv 2111.07875): GitHub Copilot solved 15 of 20 PSB2
  problems, "GP" 17; PSB1 24 versus 25. **Not fair**: the GP count is the union of the best results over many published
  GP variants, while Copilot is one system with a prompt; GP also used about 200 training cases per problem. The
  journal follow-up (IEEE TEVC) reports Copilot significantly better on more than half of the problems. This is not a
  comparison inside a search, and I do not use it as evidence.

**How lexicase compares to a learned guide [inference].** A learned scorer (NEURO-C2, GUIDE-1, CrossBeam) aggregates
evidence: `rei/neuro_c2.py:176-202` turns each property into a *fraction over inputs* before a linear layer. Lexicase
never aggregates: one perfect agreement on a rare (example, property) is enough to survive. The two answer different
questions. A weighted sum ranks "generally close" values; lexicase keeps "uniquely right somewhere" values. For a
compositional search, the argument that completes a program is often uniquely right on one aspect (the right length,
the right first element, the right multiset) and wrong elsewhere, which a weighted sum ranks low.

**Weakness that matters for REI.** At the whole-example level REI's median best partial match is 0 visible cases, so
lexicase on whole examples would see no elite anywhere (every case skipped, uniform selection). It only has a signal if
the cases are made finer: (example, position) and (example, property against the target). Lexicase is also reported to
overfit when the output cardinality is low (grammar-guided GP study, boolean outputs), which matters for REI's boolean
and small-integer targets.

### 1.2 Probe: the existing bridge from per-case credit to bottom-up enumeration

Probe (Barke, Peleg, Polikarpova, OOPSLA 2020, arXiv 2010.08663) updates a PCFG during bottom-up enumeration from
partial solutions (programs that satisfy a subset of the examples) and restarts. It is the only system I found that puts
per-example credit inside a bottom-up enumerator. `CONTEXT.md` says Probe-style adaptation was not tried in REI. With
REI's median partial match of 0 visible cases, Probe's signal (subsets of examples solved) would mostly be empty; it
needs the same refinement as lexicase. Candidate 1 below is the finer-credit version.

### 1.3 Quality diversity (MAP-Elites)

**Code.** pyribs `ribs/archives/_grid_archive.py:362-450` @29fa9b0 (`index_of`: measures are digitized per dimension and
`ravel_multi_index` gives the cell), `:518-580` (`add`: insert if the cell is empty, status 2, or if the objective
improves the cell's elite, status 1). Per evaluated solution: one cell lookup and one comparison.

**What it does.** Keeps the best solution per cell of a hand-chosen behavior descriptor grid. The pressure per program
is "be the best of your kind", where "kind" is the descriptor.

**Evidence for synthesis.** Boldi and Spector (GECCO 2023 companion, arXiv 2305.07767) and "Objectives are all you
need" argue that lexicase over sub-objectives obtains the problem-solving benefit of QD without an explicit archive. I
found no PSB result where MAP-Elites beat lexicase. **Judgment:** in REI the descriptor would have to be hand-chosen
(length, type, level) and REI's exhaustive pool already holds every distinct behavior; an archive only helps if it
*replaces* the pool as the argument source (Candidate 2).

### 1.4 Novelty search

**Code.** Clojush `src/clojush/pushgp/selection/novelty.clj:12-41` (behavioral distance per type), `:43-67` (all pairs
of distinct population behaviors against population plus archive: quadratic), `:69-85` (sparseness = mean distance to
the k nearest), `:129-145` (novelty by case: the count of individuals with the same output on that case, used as a
lexicase meta-error).

**Judgment: dead end for REI as a guide.** REI's observational-equivalence dedup already removes every repeated
behavior, which is the extreme form of novelty pressure. Graded novelty (distance to nearest neighbors) prefers values
far from everything, which is orthogonal to the target. The one useful piece is `:129-145`: per-case rarity of an
output. In Candidate 1 it becomes the case weight (a case where few pool values agree with the target is informative).

---

## Part 2. Identifying a composition from behavior

### 2.1 Metric program synthesis (SyMetric): approximate observational equivalence

**Source.** Feser, Dillig, Solar-Lezama, OOPSLA 2023 (doi 10.1145/3622830), paper text read.
- Mechanism: bottom-up construction of a finite tree automaton; each level's new states are greedily clustered by an
  expert distance with radius epsilon (Alg. 3: a value joins the first cluster center within epsilon, else starts a
  cluster); only centers are expanded further; only the w clusters nearest the goal are kept; then a distance-guided
  local repair turns a near program into an exact one.
- Numbers: inverse CSG, SyMetric 77 % of 47 benchmarks, the FTA (exact equivalence), AFTA and Sketch baselines at most 3
  each (1 h limit, 4 GB). Regex (2173 task/sketch pairs, 5 min): SyMetric 74 % / 71 % (4 GB / 100 MB), FTA 72 % / 51 %,
  Regel 59 % / 48 %. Towers (34 tasks): approaches the trained neural synthesizer of Nye et al. 2021 without training.
- Ablation (CSG): repair matters most, then distance ranking, then clustering. Clustering is O(n^2) and the authors
  never cluster the whole frontier for that reason.
- **Fairness:** equal time and memory limits; FTA and AFTA share SyMetric's interpreter ("apples to apples" per the
  authors). Unfair in SyMetric's favor: a hand-designed distance and epsilon, w, n chosen per domain. Unfair against the
  neural baseline: its times are not reported, so only solve counts compare. **This is the clearest case I found of a
  small, training-free method matching a trained guide inside a search**, but on domains (images, block towers) where
  "near" is meaningful.
- Follow-up: Meyer and Tepe, "Oriented metrics for bottom-up enumerative synthesis" (POPL 2026, arXiv 2511.02491):
  asymmetric distances for strings and bitvectors, pruning to a ball around the target, factorizing by the induced
  equivalence; abstract claims "more than an order of magnitude" over the state of the art (I did not read the tables).

### 2.2 Semantic backpropagation with library search (RDO, AGX)

Pawlak, Wieloch, Krawiec, IEEE TEVC 19(3), 2015; Krawiec and Pawlak GECCO 2013. Inverts operators from the target to a
desired semantics at a subtree (with "don't care" positions where the inverse is ambiguous), then looks up the closest
program in a precomputed library of small programs (KD-tree or hashed). Java code is on the author's page (not on
GitHub; not read). **Relation to REI:** REI's certified inverse witnesses and COMPOSE-1b's partial-constraint lookup are
the exact version of this. What RDO adds is the *nearest* match when no exact one exists, which only pays when a near
match plus a cheap correction is a program (Candidate 2 uses this).

### 2.3 Sparse recovery: "which few known values combine linearly into the target"

**Code.**
- FFX `ffx/core/model_factories.py:434-520` @e2c9df1: pathwise elastic net over a large set of generated basis
  functions, from the largest regularization (no basis) downward, harvesting the nondominated (error, complexity) models
  along the path; Gram matrix precomputed once (`:482-483`).
- pysindy `pysindy/optimizers/stlsq.py:135-141, 191-230` @c4421fc: sequentially thresholded least squares, a ridge fit
  followed by zeroing coefficients below a threshold, repeated.

**Evidence.** SRBench (La Cava et al., NeurIPS 2021 datasets track): among non-GP methods FFX and DSR (deep symbolic
regression, an RNN trained by policy gradient) are statistically indistinguishable (p = 0.76) and FFX trains much
faster. **Fair**: same 252 datasets, same budget caps, same tuning protocol. That is a deterministic linear-algebra
method matching a neural search method. Both are clearly beaten by the best GP systems (Operon), so "cheap matched
neural" holds, "cheap matched the best" does not.

**Translation.** Treat every pool value of the target's shape as a column (all visible examples concatenated, D entries,
typically 20 to 60), the target as y, and ask for a k-sparse integer x with Vx = y (plus a constant column). REI's
complement lookup already answers k = 2 with coefficients +1 or -1 exactly by hashing; sparse recovery adds other small
coefficients and k = 3. See Candidate 3.

### 2.4 Sketches, MinHash, SimHash, LSH over behavior vectors

Standard technology; the question is only whether anyone used it as approximate observational equivalence in program
synthesis. **I found no prior use for program synthesis after searching** "locality-sensitive hashing output vectors
program synthesis enumerative", "approximate observational equivalence hashing synthesis", "semantic genetic
programming locality sensitive hashing", and the SyMetric and oriented-metrics papers (both cluster with an explicit
distance; SyMetric's clustering is the O(n^2) greedy Alg. 3). AGX's "hashed" library lookup is the nearest relative.

### 2.5 Dead ends in this field

- **Compressed sensing in general** needs a linear measurement model. REI's operators are not linear in their
  arguments, except the element-wise arithmetic family; that family is Candidate 3, nothing more.
- **Fourier analysis of Boolean functions** (Kushilevitz-Mansour, low-degree learning) learns a boolean function from
  labeled points and, for KM, from membership queries. In REI it could only learn a filter predicate from element labels,
  but the filter witness already produces those labels, after which any small learner works; and REI cannot query the
  target on new inputs. Dead end.
- **Group testing** finds a few defective items with pooled tests. A program cannot be run on a "pool" of arguments at
  once with a meaningful result (no superposition), except for relevance of library entries, which LIB-BOUND covers.
  Dead end.
- **Meet in the middle** is what complement lookup and witnesses already are (forward pool meets backward-inverted
  target). Beyond them, only approximate meeting (2.1, 2.2) or linear meeting (2.3) are new.

---

## Part 3. Biology beyond the mushroom body

Only mechanisms with a concrete algorithm were checked. None gives REI something the other parts do not, so all are
recorded as dead ends with the reason.

| mechanism | concrete algorithm | why it is a dead end for the guide |
|---|---|---|
| Immune clonal selection, affinity maturation | CLONALG (de Castro and Von Zuben 2002): clone in proportion to affinity, hypermutate in inverse proportion | It is mutation-based local search around near hits. REI has no near hits at the median (0 visible cases). The useful idea, "spend more variation on near misses", is Candidate 2's correction lookup in exact form. |
| Basal ganglia go/no-go | OpAL (Collins and Frank 2014): separate "go" and "no-go" weights per action, learned from dopamine prediction error | A two-weight contextual bandit. MBX already is a bandit controller; NEURO-A already predicts operator presence. Nothing new for per-candidate ranking. |
| Hippocampal replay and preplay | Prioritized experience replay (Schaul et al. 2016); DreamCoder's replays and dreams | A training-data schedule, not a guide. Relevant only once a guide is trained (function 5); the brief's other notes cover dreams. |
| Evo-devo indirect encodings | CPPN / HyperNEAT (Stanley 2007, 2009) | Compresses a genotype for regular structures (neural weights, morphologies). It has no handle on argument choice in an enumerator. |

---

## Part 4. Combinations checked for prior use

- **History heuristic (chess) / VSIDS activity (SAT) in synthesis:** prior use exists in spirit. Neo (Feng, Martins,
  Bastani, Dillig, PLDI 2018) brings conflict-driven learning to synthesis; Probe's PCFG update is an activity score per
  production. Not novel, and as plain activity on operators it is close to what MBX and NEURO-A do.
- **Lexicase over fine (example, position/property) cases to choose arguments in a bottom-up enumerator:** I found no
  prior use for program synthesis after searching "lexicase selection bottom-up enumerative synthesis", "lexicase
  selection beam search enumerative", and the Probe, BUSTLE, CrossBeam, SyMetric and Narcissus papers. (Candidate 1.)
- **LSH-bucketed quality-diversity archive as approximate observational equivalence, with exact correction lookup as
  the repair step:** I found no prior use for program synthesis after the searches listed in 2.4. (Candidate 2, the
  unusual combination: SyMetric + MinHash LSH + MAP-Elites + COMPOSE-style complement lookup.)

---

## Candidates for REI

### Candidate 1. FCL: fine-case lexicase argument selection

**What it replaces.** Functions 1 and 2 (use the examples; rank thousands of choices cheaply), with 3 and 4 for free
(no learned parameters, so a new operator or library entry needs nothing).

**Mechanism in five lines.**
1. Cases are (example j, check c) pairs against the target, not whole examples: for list targets, aligned element
   equality at each position i, length equal, prefix-of, suffix-of, multiset equal, set equal, first / last equal,
   element-wise <= / >=, contains t[i]; for integers, equal, <=, same parity, divides; for booleans, equal.
2. Each pool value gets a pass bitset over cases (computed once when the value enters the pool); the pool stores the
   transpose (one bitset over values per case).
3. Informed down-sampling (propeller `downsample.cljc:23-72`): drop cases whose pass columns are near duplicates of a
   kept case, so a few hundred non-redundant cases remain.
4. Per argument slot, run D lexicase draws over the case columns (AND of survivor bitset with the case column; skip a
   case no survivor passes) and count how often each value is selected; the count is its score.
5. Assemble argument tuples from the per-slot scores (top-k product or UniqueRandomizer sampling, as in
   `rei/neuro_c2.py:336-381`), operator-specific case subsets optional (prefix cases for concat, element order cases
   for max/min).

**Best evidence.** No synthesis-with-enumeration evidence exists (that is the novelty). Indirect: down-sampled and
informed down-sampled lexicase beat full lexicase at equal evaluations on PSB2 (8 significantly better, 0 worse; Fizz
Buzz 13 to 95 of 100). Lexicase beat tournament selection on PSB1 in Helmuth's original studies. Fair, but in GP, where
selection picks parents, not arguments.

**Cost per decision.** With n pool values and survivor sets as bitsets over values, one filter step is n/64 word ANDs;
a draw usually ends in about 10 to 20 steps. For n = 10,000: about 157 words x 15 steps, roughly 2,400 word operations,
about 1 to 3 microseconds per draw [inference]. D = 1,000 draws per slot: about 2 ms per operator slot, amortized over
the thousands of tuples it ranks, so well under the 2 microseconds per tuple budget in `small-guide.md`. Case
computation when a value enters the pool: O(D_out) comparisons for the value's output size.

**Memory.** n x C bits: 10,000 values x 512 cases = 640 KB.

**Training data and cost.** None. The only tuned numbers are the down-sample size and D.

**New operator or library entry.** Nothing to do: the scores are about values versus the target, not about operators.

**Plug-in point.** As an alternative to `position_logits` in `rei/neuro_c2.py:246` (log of selection frequency), run in
the same harness as NEURO-C2, so the first test is a direct contrast with the +2 of NEURO-C2 at equal budget. Later, the
same scores could order arguments inside the native enumerator (`rei/native_enum.py`, the Rust pool), which is exhaustive
per level: there FCL would only reorder within a level unless paired with sampling.

**Likeliest reason it fails.** The checks are the same family of signals that GUIDE-1 (neutral) and NEURO-C2 (+2)
already used; lexicase changes the aggregation, not the information. If the missing argument is an intermediate that
shares nothing checkable with the target (a mask, an index list, a sorted copy), no case selects it. Also lexicase can
favor values that are trivially elite on low-cardinality checks (boolean targets).

**Already tried?** Partly: same raw features as GUIDE-1 / NEURO-C2, which averaged them over inputs
(`rei/neuro_c2.py:176-202`). Lexicase aggregation, per-position cases and informed down-sampling were not tried.

**First test (cheap).** Offline, on spent development tasks with recorded pools: for each solved task, the rank of each
argument of the solution under FCL versus NEURO-C2's scorer versus uniform. If FCL's median rank is not clearly better
than NEURO-C2's, stop.

### Candidate 2. SKETCH-QD: MinHash-bucketed elite pool with correction lookup (unusual combination)

**What it replaces.** Function 2 (rule out most choices cheaply) by shrinking the set of values that serve as arguments;
also reach depth (item 1 of "what matters" in `small-guide.md`).

**Mechanism in five lines.**
1. Every new value gets a behavior sketch: MinHash signature of its token set {(example, position, element)} plus
   length, banded into b LSH bands (or SimHash of its FCL pass bitset).
2. Values that collide in a band are a near-equivalence cell (MAP-Elites cell with automatic descriptors); per cell, keep
   the e elites by (cost, then agreement with the target) as *argument sources* for the next level.
3. Non-elites are not discarded: they stay in a reserve hash (exact behavior -> program) used only for exact lookup.
4. Repair, as SyMetric's most important component, is done exactly: for a near-complete candidate P, compute the
   correction the target needs (target - P element-wise, or the positions where P differs) and look it up in pool plus
   reserve with COMPOSE-1b's complement and partial-constraint indexes.
5. Dedup stays exact (OE first); SKETCH-QD only limits which survivors spawn children.

**Best evidence.** SyMetric: 77 % versus at most 3 of 47 on CSG, regex 71 % versus 51 % for exact equivalence at 100 MB,
towers near a trained neural synthesizer, at equal limits (2.1). Its clustering is O(n^2); LSH makes it about O(n x b).
Fairness caveats as in 2.1 (hand-made distance, tuned per domain).

**Cost per decision.** MinHash with h hashes over a value of L tokens: h x L hash evaluations (h = 32, L = 30: about
1,000 cheap operations, roughly 1 microsecond), paid once per surviving value, not per candidate tuple; bucket insert
O(b). The saving is multiplicative: if cells keep 1 of every r values, the next level's tuple count for an arity-2
operator falls by about r^2.

**Memory.** h x 4 bytes per value plus band tables: about 200 bytes per value.

**Training data and cost.** None; h, b, e are set on development tasks.

**New operator or library entry.** Nothing to do; sketches are about behaviors.

**Plug-in point.** The level frontier in the native pool (`rei/native_enum.py` and the Rust enumerator under
`native/rei_native/`): a flag marking values as "spawning" or "reserve"; the correction lookup reuses
`rei/compose1.py` / `rei/witness.py` indexes.

**Likeliest reason it fails.** REI's values are short, exact integer lists; two values one element apart are often
unrelated in program terms, so the cell elite is not a stand-in for its neighbors, and a correction vector is itself
rarely in the pool. SyMetric's domains (pixels, block towers) have a smooth notion of near that REI's lists may lack.
Second risk: dropping spawners loses exactly the needed intermediate; the reserve only helps for final-step lookups.

**Already tried?** No. Dedup is exact; COMPOSE-1b's lookups are exact; nothing limits spawning by similarity.

**First test (cheap).** Offline on spent development tasks with recorded pools: for each solved task, is every
intermediate of the solution an elite of its cell at e = 1, 2, 4 (or recoverable by one correction lookup)? Report the
spawner reduction r at each e. Go only if solution intermediates survive at a rate well above 1/r.

### Candidate 3. SPARSE-LIN: sparse integer recovery over the pool

**What it replaces.** Part of function 1 (use the examples): directly names candidate (values, coefficients) tuples for
the element-wise arithmetic family, without enumerating pairs or triples.

**Mechanism in five lines.**
1. Columns: pool values of the target's shape, flattened over visible examples (D entries), plus the constant column
   and the input; target y.
2. Orthogonal matching pursuit or thresholded least squares (pysindy `stlsq.py:135-141`) for k = 1, 2, 3 nonzeros,
   restricted to the cheapest pool values by level first.
3. Round coefficients to small integers (|c| <= 4) or simple fractions; reject if the residual is not exactly zero.
4. Emit the program `e_mapi(c1*a + c2*b + c0, zip(A, B))` (or the three-way analogue) for verification.
5. Also run on witness-derived sub-targets, not only the task target.

**Best evidence.** SRBench: FFX (pathwise sparse regression) statistically equal to DSR, a neural method, and faster,
on the same datasets under the same caps (2.3). Weak as evidence for REI: real-valued regression, not exact integer
lists.

**Cost per decision.** One OMP step is n x D multiply-adds (n = 10,000, D = 40: 400,000), three steps about 1.2 million,
roughly 1 ms per target on one core; incremental Gram updates as the pool grows.

**Memory.** The pool's numeric values as a dense n x D matrix: 10,000 x 40 x 8 bytes = 3.2 MB.

**Training data and cost.** None.

**New operator or library entry.** Its outputs enter as columns automatically.

**Plug-in point.** Beside COMPOSE-1b's complement lookup in `rei/compose1.py`, same metering (`witness_ops`).

**Likeliest reason it fails.** Few REI tasks are small-integer linear combinations of pool values beyond the +1 / -1
cases complement lookup already finds; and with D small and n large, spurious exact fits on the visible examples are
likely (they will pass verification and generalize badly). Expected effect is small; it is listed because it is the only
"which few values combine into the target" index I found that goes beyond COMPOSE-1b and is not a pairing loop.

**Already tried?** No; complement lookup covers its k = 2, |c| = 1 corner.

---

## Summary judgment

- Strongest evidence that a small, training-free method can match a trained guide *inside a search*: SyMetric (2.1).
  Its key parts are distance ranking and repair; clustering is third. REI's analogue of repair (exact correction
  lookup) exists, which makes Candidate 2 plausible; the open question is whether "near" means anything for REI's lists.
- Lexicase's lesson is aggregation and case economics, not evolution. With REI's whole-example credit at 0, it only
  works on finer cases (Candidate 1). It is cheap enough to test against NEURO-C2 in NEURO-C2's own harness.
- Dead ends: novelty search (already implied by exact dedup), MAP-Elites with hand descriptors, generic compressed
  sensing, Boolean Fourier, group testing, and all four biological mechanisms checked (immune, basal ganglia, replay,
  evo-devo); history heuristic / VSIDS is not novel in synthesis (Neo, Probe).
