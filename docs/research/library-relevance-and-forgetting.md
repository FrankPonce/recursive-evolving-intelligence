# Library relevance and forgetting: evidence review (2026-12-18)

Written after LIFE-1 found negative transfer: a lifelong REI was below a fresh start on 5 of 6 curricula (−21). Two
reviews:
- (A) the registry: everything Ex Nihilo, REI II and Automata already measured;
- (B) the literature: Keenable plus web search; abstracts or papers were read for every source.

[E] = established; [S] = speculative, weak, or not peer reviewed.

## A. What our registry already measured

- **The utility problem is old news here.**
  - INVENTION_ENGINE §15: median cost ×2.91 at 44 moves; "access has to become selective well before a hundred
    moves".
  - GRAVITY: full library 13 of 60, best sub-library 22, oracle 60. Selection has large headroom.
  - H28 and HD1: "knowledge has a branching cost".
- **CA1** (RESULTS ~l.401). On list_functions, against an empty library at 25:

  | library | solved |
  |---|---|
  | unrestricted archive | 19 |
  | random subsets | 16 |
  | 6 relevance-selected by visible examples | 25 |
  | priced at operator count | **28** (+3, 3 wins, 0 losses) |
  | historical-utility top-6 | 28 |

  "A library costs a whole level of depth." Selection by similarity removes the harm but adds nothing; pricing and
  usage history each added +3.
- **SEL-0 and SEL-1** (witness selection):
  - an oracle subset gives +17;
  - UTIL (ever used on a solution path) is **no better than random**;
  - SEL-1 is "partial, not a credible deployment architecture", with cumulative branching from inverses.
- **Semantic memory** (§61-62):
  - usefulness-weighted activation ranked slightly *worse* than pure similarity;
  - the archive cap was never reached, so forgetting was never actually tested.
- **Recognition priors** (§52):
  - G2 106 vs G0 76 within distribution;
  - no transfer to human-authored tasks;
  - the kNN prior selector made confident wrong picks. Ruling: "**not** a safe default"; "Similarity is not
    usefulness".
- **P1b** (BUSTLE-style reweighting): 47 vs 44 at 10k executions; equal at 100k.
- **Not in the registry:** Forgetgol, ACT-R, Knorf, DeepCoder-style premise selection.

## B. Literature

- **Libraries must stay small, and size is penalized by design.**
  - DreamCoder's MDL prior [E]: https://dl.acm.org/doi/10.1145/3453483.3454080.
  - Stitch: about 10 abstractions [E]: https://arxiv.org/abs/2211.16605.
  - babble: library size counted in the objective [E]: https://arxiv.org/abs/2212.04596.
  - LAPS: "poor abstractions … increase the combinatorial search space" [E]: https://arxiv.org/abs/2106.11053.
  - A size sweep peaked at 11 abstractions and fell below primitives-only at 20 [S, unreviewed repo].
- **Forgetting.**
  - Forgetgol (Cropper, AAAI 2020) [E], https://arxiv.org/abs/1911.06643:
    - remember-everything fell to about 80 % by 20k tasks (Lego);
    - **syntactic redundancy forgetting** stayed at 100 % and was 3× faster;
    - statistical (expected-reuse) forgetting rarely forgot and gave no gain;
    - optimal forgetting is NP-hard;
    - an exponential-decay rule for concept drift was proposed but not tested.
  - Knorf: refactoring background knowledge to remove redundancy gave up to 4× accuracy and half the learning time
    [E], https://ojs.aaai.org/index.php/AAAI/article/view/16893.
  - Srinivasan, King & Bain (2003): irrelevant background knowledge hinders search; relevance ordering helps [E].
- **Per-task selection from input/output.**
  - DeepCoder: up to 907× speedups [E], https://arxiv.org/abs/1611.01989.
  - Property signatures [E], https://arxiv.org/abs/2002.09030.
  - BUSTLE [E], https://arxiv.org/abs/2007.14381.
  - DreamCoder's recognition model cuts breadth while abstractions cut depth [E].
  - HOUDINI: selective transfer with primitives always available [E], https://arxiv.org/abs/1804.00218.
- **Activation.**
  - ACT-R base level: B = ln Σ t_j^(−d) (Anderson & Schooler 1991) [E].
  - Soar forgets rules whose activation falls below a threshold: Derbinsky & Laird 2013 [E method].
  - Not yet tested for program synthesis [S].
- **No peer-reviewed study** of a DreamCoder-style library degrading across *unrelated* curricula was found, so
  LIFE-1's finding may be novel.

## Synthesis: the design these support (for the experiment after LIFE-2)

1. **Forget redundancy first:** behaviourally equivalent entries on a probe battery; entries that fold into others.
   This is the only criterion with measured gains [E].
2. **Keep the active set small** (about 8-11) and **price library operators** like CA1's +3 [registry]. Primitives
   always stay available, so selection errors cost speed, not reachability [HOUDINI].
3. **Retention by marginal compression** of the recent corpus (MDL) [E], plus ACT-R base-level decay for drift [S].
4. **Per-task selection from input/output properties** [E]. Without a learned model, behavioural matching is only a
   proxy; registry evidence (CA1, §52) says similarity alone is neutral. So it is tested, not assumed.
5. **Learned relevance from REI's own successes** comes later. Candidates are kNN and LinUCB, with MBX as one arm
   (it lost to both in Automata).
