# SMALL-GUIDE notes E: pruning and direct jumps, read in code (2026-12-22)

> **Correction by the main author.** Where this note says the residual portfolio runs every demonstration eagerly and that
> the scout misread it, the note is wrong: it read `solver_deferred.py` only. `src/learner/staged_solver.py` (@92baee4)
> builds the graph from the first demonstration, prunes, then refines with each later one, and the paper reports 62.69 %
> fewer calls than the deferred variant. The scout was right. The real limit: the paper says its exactness argument does
> not cover binary operators.

Scope: methods that make a guide less necessary, or act as a training-free guide inside a search. Leads came from the
scouts (`D:/Repos/rei-build/scouts/1-light-policies.md`, `5-pruning-and-jumps.md`, `6-newest-rivals.md`); every claim
below was re-read in source where source exists. Labels as in `CONTEXT.md`: [code] file:line @commit, [paper],
[inference]. SyMetric's approximate equivalence and LSH archives are in notes D; here only its code is added.

Sources read (shallow clones or single text files under `D:/Repos/arena/small-guide/`, read only, nothing built, run,
installed or loaded):

| name | what | commit / version | license |
|---|---|---|---|
| Merlin (J4K0B/Merlin) | oriented metrics, POPL 2026 | `cf938334b7712c99588efe4c5d58d0acec68f14a` | MIT |
| symetric (jfeser/symetric) | SyMetric, OOPSLA 2023 | `f49a57afc90a2c1e38f1097f98bd74725c074b9b` | GPL-3.0 (read only) |
| Foresighter artifact | Zenodo record 19078478, `README.md` only (the 1.5 GB tarball was not fetched) | record 19078478 | MIT |
| GENESIS GL-021 | HF dataset `Xyntetik-Genesis-Language-record`, `gl021_models.py`, `gl021_search.py`, reports | `7d0e22e7fb1d96683ba5b96746cca1f28032eb64` | Apache-2.0 |
| GENESIS synthesis record | HF dataset `Xyntetik-Genesis-Synthesis`, `README.md` (no data, no code) | `eca8ca22e92ed355d0cf57d4c4901ff115a3bee0` | Apache-2.0 |
| arc-prize-2026-residual-portfolio | ARC CPU portfolio | `92baee42257523838c71e5b54a4df832745bb13e` | MIT-0 |
| alexnot (ncase/alexnot) | ARC symbolic solver | `1dbeaf46a882b031f54f1c93ab7e24e07d47ba98` | CC0 |
| COGS / ObsEGraph | FMCAD 2026 paper text; **no code found** (paper has no link; web search found none) | paper | n/a |
| Presynthesis paper | arXiv 2604.13290 text | v1 | CC-BY |

---

## Lead 1. Merlin: oriented metrics in bottom-up enumeration

### What the code does

Merlin is a size-based bottom-up enumerator with exact observational-equivalence (OE) dedup
(`enumeration/OEValuesManager.cpp:5-10`: a hash set of output vectors per nonterminal). On top of it each thread adds
three things. Nothing is learned in the machine-learning sense.

**1. A ball (the pruning).** `enumeration/SizeBasedEnumeratorBottomUpDeductionUnderApprox.h:111-143`: after a new
program passes OE, if its size is at least `cutoffSize` and `getViolation` is true, it is dropped from the bank
(line 121-124). Pruning removes the value from the bank after it was evaluated; it saves the combinations it would
have taken part in, not its own evaluation. The paper uses cutoff 3 for strings and 7 for bitvectors [paper, section
6.1]. Each "orimetric" is one static function of (value vector, target vector), applied only to values of the
target's type (other types, for example integer positions, are never pruned):

| thread | condition on every example (prune if false) | radius term | file:line |
|---|---|---|---|
| concat | value is a **substring** of the target | sum of missing length, default radius 100 % = condition only | `SizeBasedEnumerationConcatUnderApprox.cpp:22-41` (line 34) |
| substr | value is a **superstring** of the target | radius 100 is condition only (line 47) | `SizeBasedEnumerationSubstrUnderApprox.cpp:33-53` (line 42) |
| replace | value within Levenshtein distance r of the target (Levenshtein automata, default r = 4) | | `SizeBasedEnumerationReplaceUnderApprox.cpp:91-114` |
| and (BV) | value's bits are a **superset** of the target's bits | Hamming over max | `SizeBasedEnumeratorAndUnderApprox.cpp:47-65` (line 55) |
| or (BV) | value's bits are a **subset** of the target's bits | Hamming over max | `SizeBasedEnumeratorOrUnderApprox.cpp:48-65` (line 56) |
| mul (BV) | value has **no more trailing zeros** than the target | trailing-zero gap | `SizeBasedEnumeratorMulUnderApprox.cpp:40-66` (line 54) |
| hd (BV) | folded Hamming distance at most 66 % of max | | `SizeBasedEnumeratorHDUnderApprox.cpp:44-58` |

The orientation is the point: concat can only build a target from substrings of it, so a non-substring is useless *if
every later step is a concat*. The orimetric is attached to an operator only in this sense: each thread is built for
one top-level sketch (concat, substr, replace, and, or, mul, xor/add) and carries that operator's ball and that
operator's inverse.

**2. Bottom-up deduction (the direct jump).** Every new value is offered to an inverse check of the thread's operator.
`BottomUpDeduction/ConcatBottomUpDeduction.cpp:45-73`: index each new string value by its output on example 1
(line 50); if target 1 starts with it, look up the remainder in the index (line 60), if it ends with it, look up the
prefix (line 67); candidates in the bucket are checked on the last n examples, then built and checked fully (lines
4-42). Cost: one hash lookup per new value. And, Or, Mul, XorAdd, Replace, Substr have the same shape in their files.
This is Duet / DryadSynth-style deduction, run online at insertion time.

**3. Abstraction, refinement, learning (the "factorization" of the paper).** In code this is a counterexample loop
over examples, not a new equivalence: `Solver.cpp:293-310` samples `maxContexts` examples (strings start with 1,
bitvectors with 2 [paper 6.1]); `Solver.cpp:347-365` searches with OE on that subset only, checks the result on all
examples, adds failing examples (`:332-345`) and restarts. Before restarting, `updateEnumOrder` (`Solver.cpp:312-330`)
walks the spurious program and promotes each subterm (size above 2) that lies inside a ball on *all* examples to a
new size-1 leaf of the matching thread (`ast/ASTNode.cpp:80-97` for and, `:191-208` for substrings). "Learning the
enumeration order from false matches" is exactly this subterm promotion.

**4. A portfolio of threads.** `enumeration/SizePortfolioString.cpp:9-31` starts 4 threads (concat, substr, replace,
plus an unpruned "combined" thread), `SizePortfolioBV.cpp:9-22` 5 threads; `SizeBasedPortfolio.cpp:39-62` joins them,
first solution wins. Each thread has its own bank and OE manager.

### Evidence and its fairness

- Main results [paper section 6.3, Apple M3 Max, 10 min]: bitvectors 544/549 (DryadSynth 532, Simba 515, Duet 453,
  Probe 389); strings 174/181 (Synthphonia 176, Duet 163, Probe 140); Blaze set 92/108 (Blaze 92).
- **Cores are not equal.** Merlin runs 4 to 5 threads; I found no statement that any baseline got more than one core,
  and the paper reports wall time. The comparison is wall-clock against single-threaded tools.
- Ablation [paper 6.4, Fig. 10], 730 SyGuS tasks: Baseline 697, Learning 707, Pruning 711, Merlin 718; Blaze set:
  69, 78, 92, 92. "Pruning" uses the thread portfolio; the text says its overhead on trivial tasks "may be ... due to
  concurrency", so Pruning versus Baseline is also more threads against one. "Learning" ran one thread, so
  Learning versus Baseline (+10 of 730, +9 on Blaze) is the cleanest same-core number.
- Concurrency [paper 6.5, Fig. 12]: a randomly chosen single metric (`mavg`) "solves almost as many benchmarks as
  Merlin" but is 115x slower on bitvectors; the unpruned thread alone is 6x slower; for strings the best single
  metric (concat) is 10x slower. So the portfolio buys mostly **time**, and solve counts barely depend on it.
- Radius study [Fig. 9d]: at radius 25 % on Blaze, 48 tasks solved by a pruning thread, 55x faster and 4,126x fewer
  programs on tasks shared with the baseline; the authors' own failure case is "Launa Withers" -> "L. Withers", where
  the needed single letter falls outside the 75 % ball. For the tool comparison, radii of lvst and mhd were varied;
  the paper does not say whether the reported counts are best-of-radii.
- Who wins where [Fig. 11]: on bitvectors the unpruned thread was fastest on 33 to 39 % of tasks, i.e. the balls often
  hurt; on Blaze (concat at the top of every program) the concat ball wins 70 %.

### Cost

Per new value: one containment test per example (O(length)), one hash insert and lookup for deduction. Memory: one
more index per thread. No training. Per new operator: someone must write its ball and its inverse; that is the hard
part and it is done by hand.

### Translation to REI

REI's values are short integer lists, integers, booleans and strings. One-way relations to the target T, per family of
operators that could sit *above* the value (prune only values of T's type, only above a level cutoff):

| family above the value | ball (keep v iff, on every visible example) | complete for | cost |
|---|---|---|---|
| order-preserving deletion (filter, take, drop, tail, init, every-other, stable unique) | T is a **subsequence** of v | spines made only of such steps | O(len v) |
| deletion plus reordering (also sort, reverse, rotate) | multiset(T) is contained in multiset(v) | those spines | O(len v + len T) with counts |
| assembly (concat, append, cons, insert) | v is a contiguous block (or subsequence) of T | those spines | O(len T) |
| length-preserving (map, mapi, scan, sort, reverse) | len(v) = len(T) | any length-preserving spine | O(1) |
| element-only map | len(v) = len(T) and functional consistency: equal elements of v (pooled over all examples) map to equal elements of T | `h_map` with a body that reads only the element | O(len) with a hash |
| integer, multiply above | v divides T (v nonzero) | multiplicative spines | O(1) |
| integer, max / length / sum of nonnegatives above | v <= T | monotone spines | O(1) |
| boolean vector over examples, `and` above | T implies v | conjunctive spines | O(m) |
| boolean vector, `or` above | v implies T | disjunctive spines | O(m) |
| string | substring / superstring (Merlin's own) | as in Merlin | O(length) |

Every ball is **lossy** for general programs: complete only when every target-typed subterm above the cutoff stays in
the family. The functional-consistency test is the strongest (it is exact for an element-only map on top), but REI's
`deduce` and `witness.w_map` already use it at the top level (`rei/witness_deduce.py` docstring: "IMPOSSIBLE
(lengths, or one element mapped to two outputs)"); what is new is applying it to intermediate pool values. A family
membership test for a new library entry can be derived by evaluation, the way `engine/exnihilo/backward.py:48-66`
(`length_relation`) already derives a length relation from an operator's own behavior on a certification domain.

REI already has the direct-jump half: `engine/exnihilo/backward.py` (one-sided witnesses with table lookup, fused
scans) runs after the forward share (`rei/solver.py:473-497`, `FORWARD = 0.2` at line 96). What REI does not have:
balls on the pool, example-subset OE with refinement, spurious-subterm promotion, and inverse checks during the
resumed forward phase. Those become candidates 1 to 3.

**Judgment.** Strong, real code, honest ablation, but the headline gains are wall-clock speedups with 4 to 5 cores,
and solve-count gains on general SyGuS are 2 % (697 to 718). The big gain is on Blaze, whose every program is topped
by concat. REI on one core would have to time-share the arms.

---

## Lead 2. SyMetric: how clusters and representatives work in code

`lib/metric_synth.ml` @f49a57a. Per cost level (`fill_search_space`, lines 292-318) all new edges (value, operator,
argument classes) are generated, then:
1. `select_top_k_edges` (221-236) groups edges by **exact** value and orders the groups by score = minus the target
   distance (best first, `lib/std.ml:217-283`, a heap in batches of 10,000); a value at distance 0 triggers an early
   extraction attempt.
2. `insert_states` (243-271) calls `Grouping.create_m` (`lib/grouping.ml:60-95`): leader clustering with an M-tree. Each
   value, in score order, joins every existing group whose center is within `group_threshold` (range query, line 68),
   or else becomes a new center. **When k = `n_groups` centers exist, the function returns and every remaining value
   is discarded** (lines 84-91). The representative is the first value of its group in score order, i.e. the one
   closest to the target.
3. With threshold 0 the code switches to a plain beam (`insert_states_beam`, 273-284: top k distinct values by score).
4. After the last level, `backwards_pass` (331-336) extracts programs from target-typed classes in order of distance
   and repairs them with tabu local search over domain rewrite rules (`local_search`, 197-210).

Distances are symmetric and domain-specific: regex uses mean Jaccard distance of match bit arrays, and the target
distance is the fraction of examples misclassified (`lib/regex.ml:313-334`); CAD uses pixel Jaccard / Hamming
(`lib/scene2d.ml:99-109`).

**Judgment for REI: dead end as written.** It is a beam over clusters (incomplete by construction), steered by a
target distance that needs graded closeness; REI's best partial match is 0 visible cases at the median, so a
fraction-of-examples distance is flat, and REI has no rewrite rules to repair with. The useful pieces (approximate
dedup, archives) are already in notes D.

---

## Lead 3a. Presynthesis / Foresighter (PLDI 2026)

**What is precomputed** [artifact README, sections 1.2, 4.2, 4.6; paper]: once per DSL, a finite tree automaton over
*abstract* inputs (predicate templates: column count and types, subset-of-input for SQL; string length, "character j
comes from input x", "character j equals input character k" for strings) with states shared across all inputs, plus an
oracle mapping each state to the abstract inputs that can reach it. Per task, one oracle-guided slice gives exactly the
programs consistent with example 1 under the abstraction; ordinary bottom-up concretization runs inside the slice.

**What it buys** [paper Tables 2 and 5]: SQL 2,604 of 3,817 solved versus 2,587 without presynthesis (+17), median
413x faster; strings 90 solved at k = 2 and 3, Blaze 90, NoPresyn 90; matrices 39 = 39 = 39. Each synthesis job got 1
core and up to 40 GB [README 2.3]; baselines got the same 10-minute timeout. Offline cost: SQL 5.0 h + 7.2 h and 51 GB +
17 GB; strings at k = 3: 504 s + 117 s, 8.0 GB + 6.5 GB.

**Code.** The artifact is MIT but 1.5 GB; I read only its README (it documents `fta.hpp`, `transformer.hpp`,
`slicing_oracle.hpp`; the artifact instantiates SQL only). No file:line for the algorithm.

**Judgment: weak for REI.** Large speedups, almost no extra solves outside SQL, gigabytes of automaton per DSL, and the
README describes the offline automaton as built once per DSL with no incremental update: every new library entry
would invalidate it. REI's vocabulary grows after every lesson. The small transferable idea is a per-operator table
"abstract argument class -> possible abstract result", which is what candidate 1's family tags already give.

## Lead 3b. COGS / ObsEGraph (FMCAD 2026)

**What is merged** [paper]: an e-graph-like structure whose classes are observational-equivalence classes under the
current counterexamples; each class keeps up to N members (1 or 10), and a new counterexample splits classes instead
of restarting. Search grows classes best-first by a cost function: hand-written ("expert"), or an online Bayesian
linear regression with random Fourier features over four features (fraction of counterexamples solved, the count
solved that no subterm solves, exp(-size), a 5-dimensional word2vec code of the program), trained per task from random
weights.

**Numbers** [paper Table I]: expert 552, learned 550, default 535, cvc5 483, plain e-graph 380, EUSolver 63 (LIA,
ranking-function and invariant tasks). The "588" portfolio is a union of three configurations' solved sets ("if we ran
3 configurations ... in a portfolio"), not a run. **No code found.**

**Judgment: dead end for REI as a guide.** Its learned features are counts of examples solved and gain over subterms:
on REI's median task these are 0 for every candidate, the same failure as Probe (notes D, 1.2). The splitting of
classes on a new example is the useful engineering idea; it is what candidate 2 would need.

---

## Lead 4. GENESIS GL-021: what is actually there

**What exists.** The "Synthesis" record is a narrative README with no data and no code. The "Language" record holds
the code (`gl021_*.py`), a preregistration (1,001 lines), reports, decision files and raw archives. It is a single
independent group's preregistered record, not peer reviewed.

**What was compared** [code]:
- `mlp` (`gl021_models.py:170-258`): DeepCoder's example encoder (per example: type one-hots plus 20 embedded values for
  each of 3 inputs and the output; 3 GELU layers of width 256; mean over examples) feeding a feed-forward prefix decoder
  over program tokens; programs are drawn by stochastic beam search with doubling width (`gl021_search.py:172-228`).
  It **replaces** search; it does not guide a bottom-up enumerator.
- `bus`, the blind baseline (`gl021_search.py:334-405`): Python bottom-up enumeration with OE over statement
  compositions up to 5 statements; the best of five tuned configurations, with its tuning charged (21,158 CPU-s).
- `dc`: DeepCoder's operator-presence network ordering a sort-and-add search.

**Numbers** [report GL-021.md]: at 30 CPU-s per task with training, fitting and data generation charged over 1,800
tasks, success judged on hidden inputs: `mlp` 0.505, `tf` 0.492, `bus` 0.307, `dc` 0.236 (`dc` minus `bus` -0.071
[-0.107, -0.032]). Certified on a rerun (0.496, 0.481, 0.309). GL-021b on 3,925 fresh tasks: `mlp` 0.350, `tf` 0.276.

**Credibility.** The accounting is careful (load checks, a rerun, an exploratory recharge table) and the code matches
the description. But: tasks are drawn from the same generator as the training data (the prereg calls this setting the
friendliest to learned proposers); much of the gap is generalization, not search: `bus` has a 0.421 wrong-claim share
on hidden inputs versus 0.217 for `mlp`, and under the field's criterion (consistency with visible examples) `mlp`
leads by only +0.100 (Bonferroni bound +0.050) and `tf` is not significant. The blind search is plain Python.

**For REI.** Not a pruning method. Its one sharp lesson is `dc`: operator-presence prediction ordering a search trailed
a tuned blind search when every cost was charged. That is the NEURO-A family (MLP predicting operator presence ->
cost tiers, +5 at work budget, parked); this is outside evidence that parking it was right.

---

## Lead 5a. arc-prize-2026-residual-portfolio

- **"Demand-driven evaluation"** (`src/learner/solver_deferred.py:15-81`): a layered DAG over a unary grammar, depth 2.
  Every node is executed on **all demonstrations eagerly** (line 36); nodes are merged by demonstration outputs but
  keep **all** predecessor edges (line 41); test inputs are executed only along ancestors of goal-matching nodes
  (`materialize`, 49-63). Its purpose is exactness of the *set of distinct test predictions* (merging by demonstrations
  alone would lose alternative test answers), not pruning. The scout's reading "skip examples 2..k for candidates
  already ruled out" is not what the code does.
- **The 49-feature logistic model** (`src/learner/residual.py:17-63`, coefficients in `selected-model.json`): a
  post-search selector for the second answer, using leave-one-demonstration-out fold agreement, grid shape and color
  features. Not a guide.
- **Numbers** [README]: 127/400 versus 119/400 native search alone on ARC-AGI-1 public evaluation, which was used during
  development (the author says so).

**Judgment: dead end as a search method.** The leave-one-out agreement score is a sound idea for choosing among
programs that all fit the visible cases (generalization), which is outside this note's scope.

## Lead 5b. AlexNot

- Search (`arc/alexnot/transform/search_transform.py:141-300`): an evolutionary loop where 33 hand-written "monkeys"
  propose edits from the **residual** (the parent's predicted output against the demo output); MDL scoring; parents are
  islands: top by total score, top by shape-diff, and the best per demo pair (a lexicase-like keep).
- Pruning (`_ParentCutoffs`, lines 100-135, used at 257-260): a program whose simplicity cost alone cannot beat any
  island cutoff is skipped before execution. Admissible because every score is at least the simplicity cost.
- Own ablation [paper `paper/overleaf/main.tex:930-940`]: picking the winner at random still scored about a quarter
  as well, and one round of proposals from a blank parent (no evolution) about half as well. The authors conclude the
  power is in the priors, i.e. the hand-written proposers. Public 13.33 %, their own hidden-set estimate 6.92 %.

**Judgment.** Confirms that residual-driven proposers (REI's witnesses are this) carry the load; the cost-bound skip is
already implied by REI's level order. Nothing new to take.

---

## Newer work (2025-2026)

Searches (web and arXiv, general terms: approximate observational equivalence, inverse-semantics pruning, goal-directed
bottom-up enumeration, bidirectional value-bank search) surfaced nothing newer on target-directed distances than
Merlin, Presynthesis and COGS. Also seen and not useful here: miniKanren bottom-up combinators (arXiv 2607.25373,
plumbing), SIMBA GPU MBA (2605.08243, covered by scout 5), separation-logic OE (ECOOP 2025). I found no prior use of
one-way list relations (subsequence, multiset containment, functional consistency) as pool filters for intermediate
values in a list DSL after searching these terms.

---

## Candidates for REI (at most three)

### Candidate E1. ORI-BALL: oriented balls on the pool, time-shared arms with an unpruned arm

- **Replaces:** function 2 (rule out most choices cheaply), using function 1 (the examples). Not a ranker.
- **Mechanism.** (1) For each list family in the table above, a ball test on target-typed values above a level cutoff.
  (2) A value outside the ball is kept in `seen` (so OE still works) but not added to the level pool of that arm.
  (3) Arms: two or three balls plus the unpruned enumerator, time-shared on one core (Merlin's `m∞` is mandatory: its
  own data show balls often hurt). (4) Each ball arm also runs its family's inverse at insertion (candidate E3).
  (5) Family tags for new operators and library entries are derived by evaluation on a certification domain.
- **Best evidence:** Merlin ablation 697 -> 711 of 730 (pruning, with more threads), Blaze 69 -> 92; 4,126x fewer
  programs at radius 25 % on concat-topped tasks. Not fair on cores. No list-DSL evidence exists.
- **Cost per decision:** one containment or length test per example, nanoseconds to about a microsecond in native code.
- **Memory:** none beyond a per-arm pool.
- **Training:** none. **New operator:** one evaluation-derived tag (subsequence / multiset / length relation of its
  output to its list argument), as `engine/exnihilo/backward.py:48-66` already does for lengths.
- **Plug-in:** `engine/exnihilo/search.py:153-159` (`_try`) and `:181-186` (`_try_fast`): test after the `seen` check,
  before `self.levels[r]...append`; the native enumerator (`rei/native_enum.py`, Rust side) needs the same test; arms
  through `rei/portfolio.py` or the scheduler.
- **Likeliest failure:** REI's solutions pass through target-typed values outside every ball (arithmetic maps create new
  numbers, then a filter), so the balls cover few solved tasks, and on one core each arm gets a quarter of the budget.
- **First test (log only, no search change):** replay REI's solved programs on their visible cases; per ball, the
  fraction of solved programs whose target-typed subterms above the cutoff are all inside, and on failed tasks the
  fraction of the final pool outside. Go if some ball covers at least 15 % of solved programs while removing at least
  70 % of the pool; otherwise stop.
- **Tried in REI?** Not as a pool filter. `deduce` and the witnesses use the same relations only at the root.

### Candidate E2. SUBSET-OE: equivalence on a subset of examples, refine on spurious matches, promote their parts

- **Replaces:** function 2 (fewer distinct values per level, so deeper reach), plus a within-task order update.
- **Mechanism.** (1) Compute the OE key on a subset J of visible examples; choose J greedily until the target is
  improbable under the pool's per-example value frequencies (needed because a boolean or small-integer target on one
  example matches half the pool; Merlin used 1 example for strings, 2 for 64-bit vectors). (2) Any match on J is
  checked on all examples. (3) On a spurious match, add the failing example(s) to J and rebuild keys (COGS-style class
  splitting avoids a full restart). (4) Promote subterms of the spurious program that lie in a precise ball, or that
  match T on an example outside J, to level-1 leaves (Merlin `Solver.cpp:312-330`). (5) Unchanged REI search remains
  the fallback share.
- **Completeness [inference]:** operators act per example, so equality on J is a congruence on J: any true solution
  has a J-equivalent program at no larger level, so the coarse search finds a J-match no later than the true solution;
  each refinement adds an example, so the loop ends at full OE. It is complete up to the restarts' cost.
- **Best evidence:** Merlin's single-thread "Learning" arm 697 -> 707 of 730, Blaze 69 -> 78; the paper notes learning
  can also push a solution later. Modest.
- **Cost per decision:** a shorter key (cheaper than today's); restarts or class splits on each spurious match.
- **Memory:** smaller pools. **Training:** none. **New operator:** nothing to do.
- **Plug-in:** the key `dump(out)` at `engine/exnihilo/search.py:151` and `:178` (project to J), the fit test in
  `rei/solver.py` (`_first_fit`), and the native enumerator's value-store key.
- **Likeliest failure:** REI's 3 to 10 examples leave little to drop, so pools shrink less than 2x, while spurious
  matches on low-entropy targets cause many restarts.
- **First test:** from `rei/value_pool.py` (`pool.encoding(i, j)`) after failed searches, count distinct rows projected
  on the best 1, 2, 3 examples versus all, per level. Go if the last level shrinks to half or less.
- **Tried in REI?** I found no example-subset equivalence in `rei/` or `engine/exnihilo/` (searched for cegis,
  example subset, spurious). `engine/exnihilo/probe.py` uses example subsets for credit, not for equivalence.

### Candidate E3. ONLINE-INVERSE: inverse completion at insertion, for the whole forward run

- **Replaces:** a jump that makes the last combination unnecessary to enumerate.
- **Mechanism.** (1) Index each new value by its encoding on example 1. (2) For each invertible root (concat, append,
  cons, take/drop with a found list, +, -, * when divisible), compute the needed partner on example 1 and look it up.
  (3) Verify bucket hits on all examples. (4) Reuse REI's one-sided witnesses for the inverses rather than new code.
- **Why:** `rei/solver.py:473-497` runs the backward witness scan once, after the forward share (`FORWARD = 0.2`); when it
  fails, forward resumes and new values are only tested for a direct fit, so parts found later are never joined.
  Merlin does the join for every new value (`ConcatBottomUpDeduction.cpp:45-73`).
- **Best evidence:** none isolated (Merlin's baseline also deduces). Expect a small gain.
- **Cost:** one hash lookup per new value per invertible root; memory one index per type.
- **Training:** none. **New operator:** only if it has a registered witness.
- **Likeliest failure:** few REI solutions end in an invertible binary root whose parts appear only after the 20 % mark.
- **First test:** rerun failed tasks with the backward scan moved to the end of the budget (same total work). Count new
  solves. One flag, no new code.
- **Tried in REI?** The inverse yes (backward witnesses); the timing no.

## Dead ends, plainly

- SyMetric for REI: a beam with repair, needs graded distance and rewrite rules (lead 2).
- Foresighter: offline automaton per DSL, gigabytes, no incremental update for a growing library, no extra solves
  outside SQL (lead 3a).
- COGS learned score: features are zero when no example is matched; no code (lead 3b).
- GENESIS GL-021: a whole-program proposer judged on hidden inputs, not a search aid; its `dc` result argues against
  reviving operator-presence prediction (lead 4).
- Residual portfolio and AlexNot: neither prunes a search in a way REI lacks; the scout's "skip examples 2..k" reading
  of the portfolio was wrong (lead 5).
