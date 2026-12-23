# SMALL-GUIDE notes A: game-engine search guidance and search with guarantees (2026-12-22)

Scope: guidance mechanisms from outside program synthesis (chess engines, 2048/Othello n-tuple learners, Levin tree
search and its descendants), and what each would become inside REI's bottom-up enumerator. Labels follow CONTEXT.md:
[code] read in a repository (file:line @commit), [paper] the authors' claim, [inference] mine.

Clones (read only; nothing was built, run, installed or loaded), all under `D:/Repos/arena/small-guide/`:

| name | repository | commit |
|---|---|---|
| Stockfish | github.com/official-stockfish/Stockfish | 358d194869379c360bc59992efd73783fbd203ee (2026-12-21) |
| nnue-pytorch | github.com/official-stockfish/nnue-pytorch | 986d3995137ea05f07a71d396ceb1f469db42172 |
| levintreesearch_cm | github.com/google-deepmind/levintreesearch_cm (LTS+CM, Racket) | 53354f00bdd626bf1024a5313160bc1b745ee763 |
| root_lts_cm | github.com/google/root_lts_cm (rerooted LTS with context models, Racket + C) | 378fe673eead66e1a2686d6ff22794e0d92ddceb |
| siirlts2026 | github.com/tuero/siirlts2026 (rerooting weights from clustering/heuristic, C++) | 001575a601ed9996a33b196509a178cd3a9ed04f |
| h-levin | github.com/levilelis/h-levin (LevinTS / PHS with neural nets, Python) | ea61a75376464d4dc9c30e826d833b7f63fdf9a0 |
| TDL2048-Demo | github.com/moporgic/TDL2048-Demo (n-tuple TD learner for 2048) | 5c0c5761104a526003da640884e4e98cc8349497 |

REI file cited: `engine/exnihilo/guidance.py` (the existing G2 contextual grammar, `ContextualEnumerator`).

---

## 0. Summary (blunt)

1. **The best fit is LTS with context models (LTS+CM).** It is the only mechanism here that meets all of these:
   - it is a policy over the next construction step;
   - it costs a few dozen table lookups per decision on one CPU core;
   - it is trained on the searcher's own solutions, with a loss that equals the search-cost bound and is convex in its
     parameters;
   - on the same training sets it beat the same search run with a neural policy.

   REI already has a crude ancestor of it: G2 (`guidance.py:1-8`), integer tiers fitted from counts of (parent op, slot,
   child root) triples. G2 took a synthetic run from 70 to 108 of 160 (within distribution). LTS+CM is G2 done
   properly: real-valued, conditioned on the task, trained on search cost, with a guarantee. Candidate 1.
2. **History heuristics are the cheapest idea with the strongest old evidence.**
   - Schaeffer 1989: the history heuristic plus a transposition table give 99 % of the possible tree reduction to depth
     9 [paper].
   - In Stockfish today, move ordering is entirely a weighted sum of about seven saturating history tables
     (`movepick.cpp:507-527`). The same sums drive pruning and reductions (`search.cpp:1324-1337`, `1471-1480`).
   - Killer and countermove tables are gone from current Stockfish (no match for either in `src/`), replaced by history
     tables.

   For REI the signal to carry over is not "caused a cutoff" but "produced a new behavior / moved toward the target".
   74.9 % of REI's candidates are observational duplicates, so the analog of late move reductions is a cheap duplicate
   predictor that defers candidates (never drops them). Candidate 2.
3. **Rerooted LTS (sqrt-LTS, arXiv 2612.27053, posted 2026-12-16) is the newest and largest CPU-only effect found.** It
   targets REI's P3 (long programs from known pieces): it time-shares many virtual searches rooted at promising
   intermediate nodes. With the same context models on the same CPU server:
   - Boxoban hard: 20,560 -> 1,951 test expansions;
   - Rubik's cube: 6.1 % -> 100 % solved;
   - STP 7x7: 9.7 % -> 100 % solved.

   I checked the code at the context-model, rerooter-table and cost-function level. The scout's "1,951 vs 12,166,
   38 min vs 11 h" is correct as printed, but it compares across papers and machines; the same-machine ratio is 20,560
   -> 1,951 at 34 vs 38 min (section 4). A model-free variant (2605.30664) weights subroots by search-graph clustering;
   its REI analog uses duplicate counts REI already has. Candidate 3: lower evidence for REI, but a cheap first test.
4. **NNUE is mostly a dead end for REI.**
   - Its core trick, an accumulator updated by the few input features that change between a parent and a child
     position, has no counterpart: REI's child values are not small edits of their parents.
   - What does carry over, "train a cheap evaluator on the engine's own search outputs", is what NEURO-C2 and GUIDE-1
     already did.
   - Its correction history (an online correction of a static evaluation by search results, per context) is worth
     keeping as a design pattern inside candidate 1.
5. **n-tuple networks are cheap per decision but not small.** The best 2048 players use 134 million to 2.7 billion
   weights [paper], and DCNNs matched or beat them at equal weight counts [paper]. Their useful lesson is the arithmetic
   (a sum of table lookups over overlapping, symmetric windows), which is the same as in context models. Not a separate
   candidate.
6. **Universal search and OOPS add nothing REI lacks.** REI's level-by-cost enumeration already is Levin search under a
   fixed prior, and OOPS's reuse of frozen earlier solutions is REI's library. All the leverage is in the prior, which
   is candidate 1.

---

## 1. Stockfish history heuristics, move ordering, pruning and reductions

### How it works in code [code, Stockfish @358d194]
- **Saturating update.** Every statistic is a `StatsEntry`, updated by `v += clamp(bonus) - v*|clamp(bonus)|/D`
  (`history.h:70-77`). This gives a bounded running score in [-D, D] that forgets exponentially, with no division by
  counts. This one line is the whole learning rule.
- **Tables** (`history.h:123-185`):
  - butterfly history, keyed by (color, from-to) (`:127`);
  - low-ply history, for the first 5 plies (`:131`);
  - capture history, keyed by (piece, to, square attacked?, captured type) (`:135-143`);
  - continuation history, keyed by (previous piece, previous to) x (piece, to), i.e. a move conditioned on the move 1,
    2, 3, 4 or 6 plies earlier (`:148-151`, used at `movepick.cpp:480-485`);
  - pawn history, keyed by a hash of the pawn structure (`:153-154`);
  - correction histories, keyed by hashes of the pawn, minor-piece and non-pawn structure (`:156-183`).
- **Move ordering is a weighted sum of lookups.**
  - Quiet move score: `2*main + 2*pawn + ch0 + ch1 + ch2 + ch3 + ch5`, plus a threat term, a low-ply term and a check
    bonus (`movepick.cpp:507-527`).
  - Then a partial insertion sort, only above a threshold that depends on depth (`:597-599`).
  - Quiets below `goodQuietThreshold = -14000` are deferred to a "bad moves" stage that is searched last (`:560`,
    `:604-611`).
  - Nothing is learned offline: everything is filled in during search.
- **Update rule.** When a node finishes with a best move, the best quiet gets `+bonus` in all its tables. Every other
  quiet searched before it gets a `-malus` that shrinks geometrically (`search.cpp:2018-2049`). Continuation tables get
  a weight per distance (`:2070-2094`).
- **Pruning and reductions use the same statistics.**
  - A quiet whose continuation plus pawn history is below `-4346*depth` is skipped outright (`search.cpp:1324-1332`).
    Otherwise its history adjusts the reduced depth (`:1335-1337`).
  - Late move reduction: a base reduction from depth and move number (`:1947-1950`), then `r -= statScore*429/4096`,
    where statScore is a weighted sum of the main and continuation histories (`:1471-1480`).
  - Late move pruning: after `(3+depth^2)/(2-improving)` moves, the remaining quiets are skipped (`:1294-1295`).
- **Persistence.** Histories are cleared only between games (`search.cpp:810-830`). Between moves of one game, the main
  history is scaled by 720/1024 (`:465-467`) and the low-ply history is reset (`:463`). That is learning across related
  searches, with decay.
- **Correction history.** The static evaluation is corrected by a weighted sum of tables keyed by structure hashes
  (`search.cpp:109-126`). The tables are updated by the difference between the search score and the static evaluation
  (`:137-157`, called at `:1412`, `:1721`). This is an online residual model, per context, on top of a fixed evaluator.

### Evidence
- [paper] Schaeffer, IEEE PAMI 11(11), 1989 (doi 10.1109/34.42858), abstract: for trees up to depth 9, the history
  heuristic plus transposition tables "account for 99 percent of the possible reductions in tree size"; the other
  enhancements are insignificant. His thesis attributes 88 % of the savings to the history heuristic. Fairness: same
  engine, same positions, node counts. A clean ablation, but on old engines at shallow depth.
- [inference from code] Stockfish's tuning (fishtest, sequential probability ratio tests over millions of games) has
  kept seven history tables and removed killers and countermoves. That is evidence that cheap conditional statistics
  are worth more than special-purpose move slots. I found no published "history off" number for modern Stockfish.

### Cost
- Per candidate move: one to seven array lookups and adds.
- Update: O(1) per searched move.
- Memory: tens of MB, mostly the continuation history (piece x square x piece x square x i16).

### What does not transfer
- The "cutoff" signal does not exist in bottom-up enumeration: there is no opponent and no beta bound.
- The analog signals, and how much of each REI has:
  - (a) the candidate produced a new behavior (it is not an observational duplicate): abundant, one bit per candidate;
  - (b) it matched more target cases, or moved closer: near zero in REI today;
  - (c) it appeared in the final solution: rare inside one task.

---

## 2. NNUE (Stockfish evaluation) and its trainer

### How it works in code [code, Stockfish @358d194, nnue-pytorch @986d399]
- **Architecture.**
  - Sparse inputs: king-bucketed piece-square features K32H3, at most 32 active (`features/k32h3.h:108`); threat
    features, 59,808 dimensions, at most 256 active (`features/full_threats.h:43,57`).
  - A 1024-wide first layer (`nnue_architecture.h:45`), then layers of 32 and 32 (`:46-47`).
  - 192 layer stacks (output heads), selected by a bucket (`:49`).
- **Incremental update.**
  - The accumulator (first-layer output) of a child position is the parent's, plus the weight rows of added features,
    minus those of removed features (`nnue_accumulator.cpp:549-570`).
  - It is updated forward or backward along the stack of positions (`:157-200`), with a full refresh only when a king
    move changes the bucket (`:148-150`).
  - Per move: a handful of 1024-wide int16 row adds, then a tiny dense network.
- **Training data.**
  - Positions are labelled with the engine's own search score, blended with the game result by lambda
    (`nnue-pytorch model/nnue.py:50-84`; `model/lambda_utils.py:10-14`: lambda 1 means pure search scores).
  - Positions taken from inside search trees have no game result and use the score alone (`model/nnue.py:68-70`;
    `data_loader/cpp/training_data_loader.cpp:16,645`).
  - The full data recipe needs 800+ GB (`docs/training.md`).

### Evidence (small beats big inside a search)
- [release notes, via Chess.com and Lichess reports] Stockfish 12, the first with NNUE, is about 130 Elo above
  Stockfish 11. The NNUE merge alone measured 80 to 93 Elo on fishtest, at roughly 50 to 80 % of the nodes per second.
  Fairness: same engine, same hardware, same time control. This cleanly compares a cheaper, worse evaluator searched
  deeper with a costlier, better one, and the costlier one won.
- [inference] Against Leela Chess Zero (a large residual network on GPU, about a thousand times fewer nodes per second),
  NNUE Stockfish has held its own or better in public engine competitions since 2020. Hardware cost parity there is
  only approximate, and I did not verify a specific superfinal score, so this is context, not evidence.
- Lesson: inside a search, the evaluator's cost per node matters as much as its accuracy. NNUE is small per
  evaluation, but it is trained on billions of positions; it is not cheap to train.

### Why the mechanism is a dead end for REI
- Incrementality needs a parent and a child that differ in a few input features. The outputs of a REI candidate
  op(c1, c2) are not small edits of c1's outputs: map, filter and sort rewrite whole lists.
- The teacher is a deep search score. REI has no stronger search to label values on failed tasks. On solved tasks,
  "distance to the solution" labels exist only along one path, which is what NEURO-C2 and GUIDE-1 trained on.
- Training scale: the published recipe uses hundreds of GB of self-generated data, far from "a few dollars".
- Worth keeping:
  - the correction-history pattern (section 1);
  - the blended target (search score with outcome). In REI's terms that is "blend the guide's prior with what this
    task's search has found", i.e. per-task adaptation in the style of Probe.

---

## 3. n-tuple networks (2048, Othello)

### How it works in code [code, TDL2048-Demo @5c0c576]
- The value function is a sum over a few tuples (e.g. four 6-cell patterns, `2048.cpp:850-853`). Each tuple contributes
  a table entry indexed by the tiles under the pattern, summed over the 8 rotations and reflections (`:473-480`).
- Learning is TD(0) on afterstates, backward over an episode: `error = target - V(s')`, then every entry looked up gets
  `alpha*error/(#features * #isomorphisms)` (`:485-494`, `:671-678`, `:714-721`).
- The move choice is a one-ply argmax over reward plus value (`:694-700`).

### Evidence
- [paper] Kondo and Matsuzaki 2019 (J. Inf. Proc. 27:340-347) and Guei's dissertation (arXiv 2212.11087):
  - the strongest 2048 programs use n-tuple networks with 134 million to 2.7 billion weights, averaging 210k to 255k
    points;
  - DCNNs reach comparable or better scores at equal weight counts (406,927 average with a 3-ply search, per Guei's
    summary);
  - search depths differ across rows, so this is not a clean comparison.
- So n-tuples are cheap per evaluation (8 lookups per tuple) but large in memory, and trained on millions of self-play
  games. They are small in compute, not in parameters.

### For REI
- The arithmetic (a sum of lookups over overlapping sparse windows, with symmetric tying) is exactly the context-model
  product of section 4, which adds a search-cost loss and a guarantee. No separate candidate.
- Dead end as a value function over REI values: REI has no reward signal before the task is solved.

---

## 4. Levin tree search, PHS, LTS with context models, rerooted LTS

### LTS and LTS+CM in code [code, levintreesearch_cm @53354f0]
- **Search.** Best-first on the cost `log d(n) + log 1/pi(n)` (`lts-cm/bfs.rkt:38-39`), where pi(n) is the product of
  the policy's conditional probabilities along the path (`:250-259`).
  - Children are queued without applying their action; the transition runs only when the node is popped (`:258-268`).
    So the policy must not depend on the child state.
  - Invalid actions are not renormalized away (`:251-254`).
- **Guarantee** [paper, Theorem 1, after Orseau et al. 2018]: LTS expands at most `1 + d(n*)/pi(n*)` nodes before it
  reaches a solution node n*. A lower bound shows this is tight within about `(A-1)*mean depth`.
- **Context models.**
  - The policy for a state is a softmax over actions of the sum, over M "mutex sets", of the parameter row that each
    set's context code selects (`policy.rkt:63-91`, a product of experts).
  - Context codes are hashed to rows, and an unseen context contributes nothing (`beta-matrix.rkt:166-177`).
  - A uniform mix with weight `eps-mix = 1e-3` keeps every action reachable (`policy.rkt:30`, `:122-128`).
  - Sokoban's mutex sets are six rectangular tilings around the player, plus the "undo" action
    (`domains/sokoban/sokoban.rkt:203-240`). The cube's are pairs of cubie locations (190 sets).
- **Training** [code + paper].
  - Bootstrap: try every training problem with budget B, collect the solution trajectories, and minimize the sum over
    solved problems of `d/pi` (computed as a log-sum-exp of `log d/pi`, `optimize.rkt:110-148`), plus a quadratic
    regularizer. Double the budget when nothing new is solved.
  - The loss is convex in the parameters [paper, Theorems 9, 14, 15], so it is optimized to a duality-gap tolerance
    (`optimize.rkt:51-52`, `:222-245`).
  - The loss weights the hardest solved problems most, because it is a sum of `d/pi`, not of `log`. It is a
    search-cost loss, not a likelihood.
- **Growing context set.** New context codes add rows at the initial value `beta0 = (1-1/A) ln eps_low`
  (`beta-matrix.rkt:110-137`), and the previous matrix is copied forward. Nothing is retrained from zero.
- **Growing action set: not handled.** The number of actions (columns) is fixed per domain (`beta-matrix.rkt:144`), and
  every domain has 4 or 12 actions. Extending to new actions is my inference (section 5).

### PHS / PHS\* [code, h-levin @ea61a75]
- Cost `log(g + h) - log pi` (`src/search/bfs_levin.py:100-110`), and the PHS\* variant `log(h+g) - log pi * (1 + h/g)`
  (`:87-98`).
- These add a heuristic to the policy and keep a (weaker) guarantee. The policy and heuristic there are neural.

### Rerooted LTS (sqrt-LTS) in code [code, root_lts_cm @378fe67]
- **Shared context database.** One hash per mutex set maps context codes to rows. Two matrices share those rows:
  - the policy matrix, n-rows x n-actions;
  - the rerooter matrix, n-rows x 1 (`root-lts/cdb.rkt:84-91`).
  
  So the rerooter costs one extra float per context row, and no extra lookups.
- **Actions** are integer indices 0..A-1, which are the policy matrix's columns; A is fixed per domain
  (`root-lts/domain.rkt:37`, `cdb.rkt:112-113`).
- **One prediction step** is in C (`clib/softmax.c:198-233`):
  - hash the M context codes to rows (`ctxs_to_rows`);
  - take a softmax over actions of the summed policy rows, mixed with uniform;
  - sum the rerooter column over the same rows.
- **Rerooter potential.** `log u_t = sum beta^w - ln B_train - beta^w_depth * ln d(n_t)`, and 0 at the root
  (`cdb.rkt:457-460`). `B_train` is the training budget, and the depth coefficient is learned (`cdb.rkt:90-91`;
  `search-and-learn-server.rkt:112`).
- **Cost of a node.** The minimum over its ancestors n_i of `(d(n_t)-d(n_i)) / (w_i * pi(n_t | n_i))`
  (`root-lts-cost-function.rkt:31-46`, `:86-104`).
  - It is maintained incrementally, as a sorted list of candidate ancestors.
  - Dominated ancestors are pruned, which makes the list empirically O(1) per node (`:95-101`).
- **Robust weighting.** `w_t = v_t / v_{<=t}` (a flag, `search-and-learn-server.rkt:59`; paper Eq. 6). It bounds the
  loss against plain LTS to a log factor [paper].
- **Soft pruning.** A weight is divided by the number of times its partial state has been seen [paper, Sec. 5.4]. In
  REI's terms, revisits are duplicates.
- **Loss** (`search-and-learn.rkt:180`, `:233`, `:296`; paper Eqs. 9 and 11):
  - `ln l(n_T) = LSE_{t<T} ln u_t + LSE^alpha over ancestors of (-ln v_t - ln pi'_t)`, with alpha = 1/ln A;
  - each solution is weighted by its expansions over the batch mean;
  - jointly convex in the policy and rerooter parameters [paper, Remark 8].
- **Optimizer.** In practice an online projected first-order optimizer (Adam, `optimizers/adam.rkt`; projected update,
  `optimization.rkt:128-160`), not the 2023 full-batch convex solver.
- **Contexts per domain.** The Sokoban contexts are the 2023 tilings unrolled into a single pass:
  `(4 4 3 3) (3 2 4 2) (2 3 2 4) (2 2 2 2) (1 1 1 2) (1 1 2 1)`, plus the undo action
  (`domains/sokoban/sokoban.rkt:234-248`). Hand-designed per domain, as in 2023.

### Model-free rerooting weights [code, siirlts2026 @001575a]
- Weights are a cluster term (inverse of the approximate cluster size, from graph clustering of revisited states) plus
  a heuristic term `exp(-alpha*h/h_root)`, normalized by their cumulative sums (`src/siirlts/siirlts_rerooter.h:166-190`).
- The policies there are ResNets (GPU for training) [paper]. "No model" applies only to the rerooter.

### Evidence (numbers and fairness)

**LTS+CM vs LTS+NN** [paper, arXiv 2305.16945 Table 1, my reading of the PDF text]. Same 50k training problems and
initial budgets. The authors call the first three domains a fair comparison, with both on a single CPU at test.

| domain | method | % solved | expansions | ms/problem |
|---|---|---|---|---|
| Boxoban | LTS+CM | 100 | 2,132.3 | 124 |
| Boxoban | LTS+NN | 100 | 2,640.4 | 19,500 |
| The Witness | LTS+CM | 100 | 102.8 | 9 |
| The Witness | LTS+NN | 100 | 520.2 | 3,200 |
| STP 5x5 | LTS+CM | 100 | 5,667.4 | 236 |
| STP 5x5 | LTS+NN | 0.90 | 39,005.6 | 31,100 |
| Boxoban hard | LTS+CM | 100 | 48,058.6 (Table 1) / 12,166 (Table 2, larger training) | 3,275 / 761 |
| Boxoban hard | LTS+NN (Guez et al. 2019, GPU, actor-critic) | 94.0 | n/a | n/a |

- Training ran on one 64-core CPU server with no GPU: Witness 25 min, Boxoban 1h02, STP 1h03, Boxoban hard about 11 h.
- Fairness notes:
  1. Expansions are the clean metric: 1.2x fewer on Boxoban, 5x on Witness, and far fewer on STP.
  2. The ms column compares Racket context models with an earlier Python/neural implementation. The authors themselves
     say to read the timings "with a grain of salt" (different machines and libraries).
  3. The baseline's neural architecture "was not specified".
  4. In Table 2, PHS\* with a neural policy plus heuristic needs 2,867.2 expansions on STP, fewer than LTS+CM's
     5,667.4. So context models beat the neural policy, not every neural method.
  5. The Rubik's cube comparison (LTS+CM 498 expansions and 16 ms vs DeepCubeA about 600,000 expansions on four GPUs)
     is not fair: DeepCubeA aims at near-optimal length (21.5 vs 81.7 moves).
- Parameter count: not given. For the cube it is at most 190 sets x 24^2 contexts x 12 actions, about 1.3 M parameters
  (my bound); fewer sets are actually filled.

**Rerooted LTS vs LTS+CM** [paper, arXiv 2612.27053 Table 1; code read, numbers not re-derived]. 5 seeds, one CPU
server. LTS+CM_ol uses the same context models and the same online loop, on the same machine:

| domain | LTS+CM_ol expansions (% solved) | sqrt-LTS expansions (% solved) | train time, ol -> sqrt |
|---|---|---|---|
| Boxoban | 2,200 | 522 | 5 -> 6 min |
| Boxoban hard | 20,560 (99.9) | 1,951 (100) | 34 -> 38 min |
| Witness | 152 | 68 | 7 -> 8 min |
| STP 6x6 | (88.9) | 1,540 (100) | 16 -> 7 min |
| STP 7x7 | (9.7) | 8,200 (100) | 1h13 -> 53 min |
| Rubik's cube | (6.1) | 168 (100) | 37 -> 8 min |

- Rubik's revenge: 0 -> 100 %. With only 3k training problems, the cube goes 0 -> 100 %.
- The same table also lists the 2023 full-batch LTS+CM on Boxoban hard: 12,166.0 expansions, 11h00m of training
  (2023 paper and machine). This confirms the scout's "1,951 vs 12,166 expansions, 38 min vs 11 h". But that pair
  crosses papers and machines, and the caption warns that timings are not directly comparable. The like-for-like ratio
  is 20,560 -> 1,951 (10.5x) at 34 vs 38 min.
- The online baseline is weaker than the 2023 full-batch LTS+CM on the cube (6.1 % vs 100 %), so part of the
  sqrt-LTS gap there comes from the online setting.
- Same team, same features, and a baseline they tuned themselves.
- Subgoal baselines from Tuero et al. (neural) on Boxoban hard: 36,886 and 41,066 expansions, trained for 4 to 5 days.

**Model-free rerooters** [paper, arXiv 2605.30664]:
- CraftWorld: 1,347.5 expansions (cluster plus heuristic rerooter) vs 306,224 for plain LTS, with the same ResNet
  policy.
- Sokoban: no gain over subgoal PHS\* (1,736 vs 1,631).

**Other 2024-2026 descendants found**:
- arXiv 2412.05196 (theory of rerooting);
- Tuero et al. 2025 (subgoal-guided LevinTS/PHS\*; helps exploration at high compute cost);
- arXiv 2601.03606 (LTS over tree-of-thoughts, with an LLM policy).

**Novelty search.** I found no use of LTS, LTS+CM or sqrt-LTS for program synthesis. What I searched:
- web searches for "Levin tree search" with program synthesis, context models, subgoals and the LTS loss, 2024-2026;
- the related-work section of 2612.27053, which names program synthesis only as an application area.

The search helper's arXiv API returned HTTP 429 (rate limited) during this session, so the arXiv sweep relied on web
search, and an obscure preprint could have been missed.

### Cost per decision
- Policy: for each of M mutex sets, one hash lookup (context code -> row). Then a sum of M rows of A floats and a softmax
  over A (`clib/softmax.c:198-233`). With M from about 7 (Sokoban) to 190 (cube) and A from 4 to 12, that is a few
  hundred flops. The paper states O(sum log |M_i|) lookup cost per node, O(1) with perfect hashing.
- Rerooter: one more sum over the same rows.
- Search overhead: a heap push per child, with transitions deferred to pop; sqrt-LTS adds an O(1) (empirical) ancestor
  list per node.

### Universal search descendants (Levin search, OOPS)
- Levin search allocates time 2^-l(p) to program p. OOPS (Schmidhuber 2004, Machine Learning 54) adds incremental reuse
  of frozen earlier solutions, and is bias-optimal given its prior [paper, from memory of the paper; not re-read today].
- For REI: level-by-cost enumeration with OE dedup already is a Levin search under the prior defined by operator costs,
  and reuse of earlier solutions is the library. Dead end as a new mechanism; the only lever is a better prior.

---

## 5. Translation to REI's bottom-up enumerator

REI builds values bottom up by level; a candidate is op(c1..ck) over pool values. LTS is top-down over action
sequences. The bridge [inference]:
- **Probability of a program.** It is a product over its nodes of `pi(op | context)`: the same form as a probabilistic
  grammar, and as G2's additive tiers.
- **Context.** Bottom-up, the context of a node must be computable when the node is built. That means the operator's
  children (their root ops, and their behavior signatures on the visible inputs relative to the target) and the task
  (input/output types, lengths, example features). G2 conditions on (parent op, slot, child root): the same edge, seen
  from the child.
- **Cost.** A candidate's cost is its children's costs plus `-log pi(op | ctx)`. Quantized to integer levels, this plugs
  into REI's level loop exactly as G2's `adj` does (`guidance.py:50-91`).
- **Guarantee.** If pi normalizes over operators at every node, the number of distinct programs with cost <= c is at
  most about e^c (Kraft). So a solution of probability pi is reached after enumerating O(1/pi) programs, times a size
  factor; OE dedup only removes programs. This is why the LTS loss (sum over solved tasks of size/pi) is the right
  training objective: it is the enumeration effort the guide would have needed.
- **Rerooting.** A subroot is a pool value v treated as a new level-0 input. Programs f(v) are then priced at their own
  size and probability, not at cost(v) + cost(f). Soft pruning corresponds to dividing v's weight by the number of
  programs that produced v's behavior, a count REI's OE dedup already computes.

---

## 6. Candidates

### Candidate 1: LCM-G, a context-model grammar trained on the Levin loss (G2 made continuous, conditioned on the task, convexly trained)

- **What it replaces.** Functions 1, 2, 3 and 5:
  - it uses the examples, through behavior contexts;
  - it costs one table sum per candidate;
  - new contexts and operators add rows and columns without retraining from zero;
  - it trains on REI's own solved derivations in minutes on CPU.

  Function 4 (generalizing to unseen families) only through shared contexts; this is its weak point.
- **Mechanism in five lines.**
  1. For each derivation node, compute M context codes: (child root op, slot); a child behavior signature class (e.g.
     GUIDE-1's 24 property values of the child relative to the target, hashed in small groups); the task's type
     signature; an example length class; and the candidate op's family descriptor.
  2. `pi(op | ctx) = softmax over admissible ops of sum_i beta[ctx_i, op]`, mixed with a uniform eps (the
     `policy.rkt` and `softmax.c` pattern).
  3. Candidate cost = the children's costs + round(-log pi / scale) levels (G2's `adj` slot).
  4. Fit beta by minimizing, over solved tasks, the sum of `size(p) / pi(p)` (in log-sum-exp form) plus L2. The problem
     is convex and the data are REI's own solutions. Refit after each lesson; new rows start at beta0.
  5. A new operator or library entry gets a new column at beta0 in every row, plus a "descriptor" mutex set (type
     signature, the library entry's source family, arity) shared across operators, so that it inherits statistics
     from similar ones.
- **Best evidence.**
  - For: LTS+CM vs LTS+NN on the same training sets needed 1.2x to 5x fewer expansions, and solved 100 % vs 0.9 % of
    STP. That is fair on expansions per the authors, single CPU; the neural architecture is unspecified, and PHS\*-NN
    is still better on STP.
  - For: in REI, G2's integer tiers gave 70 -> 108 of 160 within distribution (`docs/STATE-OF-REI.md:67`).
  - Against: GUIDE-1 (BUSTLE property bits, logistic regression, reweighting) was neutral on hidden-valid tasks (266/20
    vs 265/19), so behavior bits used as a classifier did not help. LCM-G differs in three ways: its loss (search cost,
    not usefulness of a value), its form (a policy per operator, not a weight per value), and its mix of behavior and
    structural contexts.
  - Overall: weak evidence, but cheap to test.
- **Cost per decision.**
  - Child contexts are per value, computed once when the value enters the pool. GUIDE-1's batched property code already
    does this, in about 3 s for 33,546 values on Verda (GUIDE-1 STATUS).
  - Per candidate: M row lookups plus one subtraction from a precomputed log-normalizer per context tuple. With M about
    6, well under a microsecond native.
  - The enumeration itself is unchanged (level loop).
- **Memory.** Rows = distinct context codes seen in solutions (thousands to tens of thousands) x operators (about 60 base
  plus the library): a few MB of floats.
- **Training data and cost.**
  - Data: REI's solved derivations, across all solved tasks and lessons. LTS trains only on solutions it found, so
    failed tasks contribute nothing.
  - Cost: convex optimization over at most tens of thousands of trajectories, minutes on one CPU.
  - Bootstrap (budget doubling) is REI's existing curriculum.
- **New operator or library entry.** A new column at beta0 (equivalent to "unknown", a uniform contribution) plus the
  shared descriptor contexts; eps-mix keeps it reachable. Without a descriptor set, a new entry is priced as uniform
  until it appears in solutions.
- **Plugs into.**
  - `engine/exnihilo/guidance.py`: `ContextualEnumerator._a` returns the quantized `-log pi` instead of a tier, and the
    fit replaces `fit_context`.
  - The behavior context is computed where pool values are admitted.
  - The native enumerator (`rei/native_factorial.py`) needs the same per-candidate adjustment, which G2 already
    requires.
- **Likeliest reason it fails here.**
  - REI's failures are dominated by missing knowledge (MBX analyst: 96 of 99 recoverable F tasks lacked a concept), and
    a prior over known operators cannot add knowledge.
  - Generalization across families may be as limited as G2's "within distribution" result.
  - Quantizing `-log pi` into a few levels loses most of the policy's resolution (G2 uses 3 tiers), and a finer level
    scale multiplies the number of levels.
- **Already tried?** Partly:
  - G2 is the structural half, with integer tiers fitted from counts.
  - NEURO-A priced operators per task with an MLP, into tiers (+5, parked).
  - Not tried: a per-node policy conditioned on child behavior and the task, trained on the Levin loss, with convex
    fitting. I found no prior use of LTS+CM for program synthesis (section 4).
- **First test.** Offline, no search. Refit on REI's solved derivations, then compare the Levin cost `size/pi` of
  held-out solved tasks under G2 and under LCM-G (lower means fewer candidates needed). If LCM-G does not lower the
  median Levin cost of held-out solutions by a clear margin over G2, stop. Cost: CPU minutes.

### Candidate 2: Novelty history with deferral (history heuristic plus late move reduction, keyed by operator and child signatures)

- **What it replaces.** Function 2 (cheaply rule out most choices), and partly functions 1 and 3. Not functions 4 or 5:
  there is no offline training.
- **Mechanism in five lines.**
  1. A table H[(op, sig(c1), ..., sig(ck))], where sig is a small behavior class of each child (type, length class,
     constant / sorted / permutation-of-input bits). It uses Stockfish's saturating update `v += b - v*|b|/D`
     (`history.h:70-77`).
  2. After a candidate executes: +bonus if it produced a new behavior (survived OE dedup), more if it matched more
     target cases; -malus if it was a duplicate (the 74.9 %).
  3. Within a level, order candidates by H. Candidates with H below a threshold are not executed at this level but moved
     one level later ("reduction"). They are never dropped, so the enumeration stays complete.
  4. Keep H across the tasks of a session, with decay (Stockfish scales by 720/1024 between searches,
     `search.cpp:465-467`). The continuation analog conditions on the child's own root op, as in G2's triple.
  5. The saved work is the executions of predicted duplicates.
- **Best evidence.**
  - Schaeffer 1989: history plus transposition table give 99 % of the possible tree reduction (a fair node-count
    ablation, but old and shallow).
  - Stockfish's entire ordering and pruning are history sums (code above).
  - No program-synthesis evidence: a web search for variants of "history heuristic program synthesis" found no prior
    use in bottom-up synthesis (weak search).
- **Cost per decision.** One hash lookup before execution and one update after: nanoseconds native.
- **Memory.** Thousands of keys.
- **Training data and cost.** None offline; it learns inside the search.
- **New operator.** New keys start at 0 (neutral), so a new entry is explored normally.
- **Plugs into.** The candidate loop of `schedule.ResumableEnumerator` and its native counterpart, at the per-candidate
  `_try` charge point (`rei/work.py:426`), as an ordering and deferral layer.
- **Likeliest reason it fails.**
  - Duplicates may not be predictable from coarse child signatures: whether `sort(x)` repeats a known behavior depends
    on the exact values. The table would then predict only base rates per operator, which a fixed algebraic pruning
    rule may already capture.
  - Deferral reorders work but saves nothing if the solution sits deep in the last level.
  - The work meter counts generated candidates; deferral saves only execution.
- **Already tried?** No. MBX was a memory activation controller, not candidate ordering, and GUIDE-1 scored values, not
  duplicate risk.
- **First test.** Offline, on recorded search traces: train H online over each trace, then compare the duplicate rate in
  the top half and the bottom half of H per level. If the bottom half is not much richer in duplicates than 74.9 %,
  stop. Cost: CPU minutes on existing traces.

### Candidate 3: Rerooted enumeration (sqrt-LTS analog): time-share sub-searches seeded at promising pool values

- **What it replaces.** P3 (long programs from known pieces), and functions 1 and 2. The learned version needs
  candidate 1 for function 5; the model-free version needs no training.
- **Mechanism in five lines.**
  1. Every pool value v gets a rerooting weight w(v). In the learned form it is a context model: a column of floats
     sharing candidate 1's context rows, `log u = sum beta^w - ln B - beta_depth * ln(size)` (`cdb.rkt:84-91,
     457-460`). In the model-free form, w(v) = 1 / (number of programs whose output repeated v's behavior), the analog
     of soft pruning and of siirlts' inverse cluster size (`siirlts_rerooter.h:166-190`).
  2. A sub-enumeration rooted at v treats v as a level-0 input, so programs f(v) are reached at their own cost, not
     cost(v) + cost(f).
  3. A candidate's cost is the minimum over its subroots of (relative size) / (w * relative pi), with dominated subroots
     pruned (`root-lts-cost-function.rkt:86-104`). The budget is shared Levin-style across subroots.
  4. Robust normalization (w_t divided by the cumulative weight) bounds the loss against plain enumeration to a log
     factor [paper].
  5. In the learned form, w is trained jointly with candidate 1's beta on the convex surrogate (paper Eqs. 9 and 11),
     weighting each solved task by its expansions.
- **Best evidence.**
  - arXiv 2612.27053, with the same context models on the same CPU: Boxoban hard 20,560 -> 1,951 expansions at 34 vs
    38 min of training; cube 6.1 -> 100 %; STP 7x7 9.7 -> 100 %. Same team, and the online baseline is weaker than the
    2023 full-batch version on the cube.
  - arXiv 2605.30664, model-free weights: CraftWorld expansions 306,224 -> 1,347.5 with the same neural policy, and no
    gain on Sokoban.
  - The code exists, and I read it at the matrix, prediction-step and cost-function level.
  - No program-synthesis evidence.
- **Cost per decision.** Empirically O(1) extra per node (pruning of dominated ancestors), plus one extra column sum over
  rows already looked up (learned form) or one counter read (model-free form).
- **Memory.** A short list of active subroots per value, plus a duplicate counter per behavior. REI's OE dedup table
  already holds behaviors.
- **Training data and cost.** None for the model-free form; the same as candidate 1 for the learned form.
- **New operator.** Inherits candidate 1's handling; the model-free form is indifferent to vocabulary.
- **Plugs into.** REI's level loop would need level bookkeeping per subroot. The closest existing hook is the macro/seed
  mechanism of `FactorialEnumerator` (`engine/exnihilo/construction.py:70`). Substantial engineering.
- **Likeliest reason it fails.**
  - The learned rerooter needs a signal of "this intermediate value is on the way", and REI's best partial match on
    failed tasks is 0 cases at the median.
  - In bottom-up search with OE dedup, values are already shared, so rerooting may duplicate what the pool gives for
    free. Its real effect is reweighting budget toward rare behaviors, which may or may not lie on solution paths.
  - Weak evidence for REI.
- **Already tried?** No. The closest is REI's decompose stage (subgoals), which is hand-designed, not weighted.
- **First test.** Offline: for solved long programs, rank each true intermediate value of the solution among pool values
  by (a) the model-free weight (inverse duplicate count) and (b) a context-model weight trained on other tasks. If true
  intermediates are not in the top few percent under either, stop. Cost: CPU minutes on recorded pools.

---

## 7. Dead ends and why

- **NNUE incremental accumulator.** REI values have no parent-child feature locality, teacher scores are unavailable,
  and the training scale is far beyond a few dollars. Only the correction-history pattern transfers.
- **Killer and countermove tables.** Removed from current Stockfish (no reference in `src/` at 358d194), replaced by
  history tables. Do not port them separately.
- **n-tuple value functions.** They need a reward before solving and huge tables; the lookup-sum arithmetic is already
  in candidate 1.
- **Levin search / OOPS as new mechanisms.** REI already is a Levin search under its cost prior and already reuses
  solutions; only the prior matters.
- **LTS+CM's timing claims.** The 100x to 150x time ratios against LTS+NN, and the "11 h vs 38 min" across papers, mix
  languages, machines and implementations. Use expansion ratios from the same machine (1.2x to 5x for LTS+CM vs NN
  where both solve everything; 10.5x for sqrt-LTS vs online LTS+CM on Boxoban hard).
- **Hand-designed contexts.** Every LTS+CM domain uses contexts designed by hand (tilings around the agent, cubie
  pairs). The gains above presuppose good contexts. For REI the context design (behavior signatures relative to the
  target) is the real research risk, and GUIDE-1's neutral result is a warning that property bits alone are not enough.

Sources: [LTS+CM paper](https://arxiv.org/abs/2305.16945), [LTS+CM code](https://github.com/google-deepmind/levintreesearch_cm),
[rerooted LTS](https://arxiv.org/abs/2612.27053), [rerooted LTS code](https://github.com/google/root_lts_cm),
[rerooting theory](https://arxiv.org/abs/2412.05196), [structure-induced rerooting](https://arxiv.org/abs/2605.30664),
[its code](https://github.com/tuero/siirlts2026), [LTS on tree-of-thoughts](https://arxiv.org/abs/2601.03606),
[Schaeffer 1989](https://dl.acm.org/doi/10.1109/34.42858),
[Stockfish 12 report](https://www.chess.com/news/view/stockfish-12-released-130-elo-points-stronger),
[Stockfish FAQ](https://official-stockfish.github.io/docs/stockfish-wiki/Stockfish-FAQ.html),
[Guei, RL for 2048](https://arxiv.org/abs/2212.11087),
[Kondo and Matsuzaki 2019](https://www.jstage.jst.go.jp/article/ipsjjip/27/0/27_340/_pdf).
