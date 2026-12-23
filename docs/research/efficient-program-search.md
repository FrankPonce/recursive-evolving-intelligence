# Efficient combinatorial program search: literature screen (2026-12-18)

This screen used Keenable plus web search; abstracts or papers were read for every source. [E] = established;
[S] = speculative. It was requested by the owner after the L3 diagnosis. The advisor's response (Astra) is summarized
at the end.

## Ranked methods (fit for REI: no neural network in the core; learning grown from her own experience)

1. **Probe** (Barke, Peleg & Polikarpova, OOPSLA 2020, https://arxiv.org/abs/2010.08663) [E]. Just-in-time
   reweighting *inside a task*: p(R) ∝ p_uniform(R)^(1−Fit), where Fit is the best fraction of examples solved by a
   partial solution using R. Solved 91 of 140 SyGuS tasks, against 44 for unguided search and 50 for EuPhony. No
   neural network. (The engine already has a `probe-v1` peer.)
2. **Count-based probabilistic grammar plus cost-ordered bottom-up search** [E]:
   - HySynth (NeurIPS 2024, https://arxiv.org/abs/2405.15880): (count + 1) / (Σ + |R|); 58 % vs 40 % unguided.
   - Euphony/PHOG (PLDI 2018), with parent-conditioned rule probabilities.

   Counting over REI's own solved programs is the cleanest prior "grown from experience".
3. **Bee Search** (Ameen & Lelis, https://arxiv.org/abs/2310.04327) [E]: best-first search over cost space, so the
   search never generates programs costlier than the solution.
4. **ExeDec** (Shi et al., ICLR 2024, https://arxiv.org/abs/2307.13883) [E, neural]: predicts intermediate values as
   subgoals; +44 % compositional generalization on RobustFill. Solver-aware decompositions (2026,
   https://arxiv.org/abs/2608.03461): the best subgoals are the ones the solver can reach, not the ground truth.
5. **Bidirectional / top-down + bottom-up** [E]:
   - Escher (CAV 2013), a goal graph;
   - Duet (POPL 2021), which enumerates small parts and joins them with inverse semantics;
   - Alford et al. 2021 (https://arxiv.org/abs/2110.11536);
   - forward-backward abstract interpretation (https://arxiv.org/abs/2304.10768).

   REI's certified witnesses are these inverse semantics.
6. **Metric / oriented-metric synthesis** (https://arxiv.org/abs/2206.06164, https://arxiv.org/abs/2511.02491) [E]:
   distances over values for pruning and ordering; more than 10× on strings and bitvectors.
7. **BFGP** (https://arxiv.org/abs/2103.14434) [E]: best-first search with an execution-distance heuristic
   (hand-made).
8. **BUSTLE / CrossBeam / LambdaBeam / AbstractBeam** [E, neural]. Library learning helps only modestly even with
   neural guidance (AbstractBeam: 50.2 → 53.6 %).
9. **DeepCoder** [E, neural]: operator-presence prediction; reproducible with counting or kNN.
10. **ARC without a neural network** [self-reported]:
    - icecuber: depth ≤ 4 over 142 transforms;
    - a 2026 CPU portfolio: demand-driven evaluation plus a logistic ranker, 127/400 on ARC-AGI-1;
    - Levin Tree Search with rerooting (https://arxiv.org/abs/2612.27053): guarantees for any probabilistic policy,
      including count-based ones.

## Novel directions (speculative)

1. **Value-space best-first search with a steps-to-go table learned symbolically from REI's own solved chains.**
   Closest work: BFGP, metric synthesis, ExeDec. No direct prior was found for a non-neural, experience-learned
   distance.
2. **Meet-in-the-middle through inverses of learned abstractions, composed from their bodies' certified witnesses.**
   Closest work: Duet, Escher, Alford, FlashMeta.
3. **A per-task operator shortlist plus a parent-conditioned count grammar, with Probe updates inside the task.** Low
   novelty, cheap to build.

## Advisor (Astra, 2026-12-18), summarized

- **The bottleneck is control over acquired knowledge, not acquisition.**
- **First:** a factorial oracle diagnostic (concepts supplied × relevant subset supplied, same 10 s) to locate the
  bottleneck.
- **Then:**
  - separate storage from per-task activation (canonicalization, recoverable archive, progressive widening);
  - semantic operator contracts, distinguishing proven from empirical properties;
  - per-step contextual operator priors;
  - forward value-space search;
  - constraint-based bidirectional search, where abstractions inherit inverse witnesses from their bodies;
  - indexed joins for concatenation and element-wise sums;
  - an expressibility audit;
  - a continual-learning evaluation protocol;
  - longer term, META-1: recursively learned search strategies.
- **Verification note.** Astra's "60/60 oracle" is Ex Nihilo's GRAVITY result (a different system and benchmark),
  not a REI measurement. ORACLE-1 measures it on REI. The name COMP-1 is already an Ex Nihilo experiment.
