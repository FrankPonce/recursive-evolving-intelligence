# REI: the crux (for an advisor; self-contained, 2026-12-18)

## Setup

REI is a symbolic program-synthesis learner. She has no LLM and no PyTorch in her core. She solves list → list integer
functions from 8 input/output examples, with 10 s per task. Her solver combines:
- bottom-up enumeration with observational-equivalence pruning;
- a FlashFill-style decomposer (a structural chain followed by a map/filter core);
- backward search with certified inverse witnesses;
- semantic memory (MAC/FAC retrieval);
- a **recursive library**: subtrees of her own solutions, now installed as **named operators**, each one node per
  call.

She learns over graded curricula written blind by another model:

| level | what a task is |
|---|---|
| L0 | single steps |
| L1 | one hidden "concept" (2-3 steps) |
| L2 | two concepts composed |
| L3 | 3-4 concepts composed (mostly chains like `c5(c6(c1(xs)))`; about 20 % concatenations or element-wise sums of two chains) |

## What works (development evidence, fresh families)

- **Merged solver.** 49 vs 44 vs 25 at L1-L3, against the previous best solver and the canonical one.
- **The library helps at L2.** +11 (11 wins, 0 losses) on one set of families, but −1 on another, where memory
  composition already covered it.
- **Named abstractions** instead of inlined bodies: L3 +4 (4 wins, 0 losses; 7 → 11 of 60). Inlined compositions had
  been 41-161 nodes, beyond the kernel's limit of 48.

## Problem 1: L3 is still about 11 of 60. Hard compositions are out of reach

- **Missing pieces.** By the end of L2, only about 14 of 24 concepts exist as exact library entries. Some concepts
  cannot be built from her primitives within the reach of search (e.g. "keep values above the mean"). Others are
  learned as variants that only fit the visible examples.
- **Search.** Even with every piece present, a chain of 3-4 library operators among 30-200 operators is too
  expensive to enumerate blindly in 10 s. Her decomposer handles a chain followed by one map/filter, not a deep chain
  of learned operators.
- **Combination shapes** (`A(x) ++ B(x)`, `zipWith(+, A(x), B(x))`) have no dedicated mechanism.

## Problem 2: lifelong learning makes her worse (negative transfer)

- **The result.** A REI that studies 7 unrelated curricula in sequence is below a fresh start on 5 of 6 later
  curricula, summing to −21 L1-L3 solves, and above it on none.
- **Why.** Her library grows from 30 to 229 entries, every entry is offered to every task, and time per curriculum
  doubles.
- **The registry agrees:**
  - full library 13 of 60 vs best sub-library 22 vs oracle subset 60;
  - libraries priced at operator cost or limited to a usage-history top-6 gave +3;
  - similarity-selected subsets were neutral;
  - "ever used" selection was no better than random;
  - a kNN prior selector made confident wrong picks.
- **The literature agrees:**
  - Forgetgol: redundancy forgetting kept 100 % where remember-everything fell to about 80 %;
  - Knorf: refactoring away redundancy helps;
  - DreamCoder/Stitch/babble keep libraries small with MDL;
  - DeepCoder/property signatures: per-task selection from input/output gives large speedups.
- **Untested:** an ACT-R-style activation decay.

## What is being tried

- **LIFE-2** (running): top-24 per-task relevance from behavioural similarity, one-step reachability, recency and use,
  plus archive-if-unused-for-3-rounds. Evidence suggests 24 is too large and similarity is a weak signal.
- **Proposed next:**
  - redundancy forgetting (behaviourally equivalent entries);
  - a small active set (about 8-11);
  - library operators priced like CA1;
  - MDL retention;
  - ACT-R base-level decay;
  - primitives always available.
- **For L3:** possibly a value-space best-first search over intermediate list values, with a distance-to-goal
  heuristic learned from her own solved chains (no neural network), or meet-in-the-middle with library-entry
  inverses. Literature screen in progress.

## Questions for the advisor

1. **Selection.** Similarity is not usefulness, and usage history is unreliable. What per-task selection signal for
   library operators would you trust, without a neural network, that REI can learn from her own experience? Is a
   kNN/bandit learner over property-signature features of tasks (rewarded when an entry appears in a verified
   solution) the right next step, or is there a better-founded option?
2. **Retention.** Is MDL-style marginal compression the right keep/forget criterion in a *non-stationary* lifelong
   setting, given that prospective-compression work argues retrospective compression fails under task-distribution
   shift? Or should it be redundancy removal plus activation decay?
3. **L3 search.** For deep chains of learned operators, what gives the biggest efficiency gain without a neural
   network:
   - value-space search with a learned (symbolic) distance-to-goal heuristic;
   - ExeDec-style subgoal decomposition;
   - bidirectional search with learned inverses;
   - or something else?
4. **Missing pieces.** Should concepts that cannot be built from primitives be addressed with parameterized
   (multi-hole) abstractions, a richer base language, or by learning from failures (asking or being taught)?
5. **Evaluation.** Is "lifelong ≥ fresh start, per curriculum" the right bar for claiming self-improvement in the
   paper, or should it be learning curves over a long stream with held-out probes?
