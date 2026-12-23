# MBX-G2 diagnostics (2026-12-19; DEVELOPMENT, synthetic world v2 only)

**What this is.** Astra's Gate 2 review asked for four things (items 1-3):
- an investigation of representation interference (encoders M0-M3);
- a screen of the prior weight α and the learning rate η;
- a check of support-dependent priors;
- a stronger synthetic world with null controls.

This is that work. It involves no REI solver, no sealed or spent material, and no claim about REI's reasoning. All
numbers come from a synthetic world built by the implementer (`rei/mbx/synthetic2.py`). The current synthetic world
is a smoke-test environment, not a validation of cognitive learning.

**Run.**
- 407 jobs (`run.py`) plus two follow-up diagnostics (`diag_opbias.py`, `diag_constnull.py`), all deterministic.
- 5 local workers. Wall-time figures are indicative only.
- Raw records: `results/jobs.jsonl`, `results/opbias.jsonl`, `results/constnull.jsonl`; tables:
  `results/summary.md` (`summarize.py`).
- Code: commit of this file; the accounting base is main v6 (merged).
- After the run, the `mbx_features` model's anchor term was corrected (per case instead of the first case). The
  `work k-units` column in summary §1 and §4 therefore slightly misprices the anchor part of feature cost. No decision,
  prediction or learning outcome depends on it.

**World v2.**
- Four task types with a planted useful memory each and unequal difficulty: P(success | useful) of 0.90, 0.60, 0.75
  and 0.45.
- Six eligible memories per task. The useful one's CTX position is balanced, so **ACT picks it with probability 1/6
  exactly**. Memory references are fresh on every task.
- Independent task, reward and evaluation streams. Fixed evaluation sets shared by all arms: 96 main tasks, 48 tasks
  with packaged (unseen-structure) memories, 96 post-reversal, 96 context.
- 300 learning decisions per run. 3 seeds per cell (5 for the nulls). Each seed varies the task, reward, exploration
  and projection streams together.

**Metrics.**
- *greedy*: exam accuracy with the rank prior;
- *noprior*: accuracy when ranking by the learned q_util alone;
- *pairwise*: the useful memory against each other candidate, ties counting 1/2;
- *regret*: P(success | best) − P(success | chosen);
- *margin*: q_util(useful) − max over the other candidates.

## 1. Representation interference (encoders at η 0.05, α 0.5; 8 runs each)

| encoder | overlap within task | across tasks, same op | across, different op | margin at 300 | margin gain / 1000 updates | noprior | unseen noprior | greedy |
|---|---|---|---|---|---|---|---|---|
| M0 reference | 0.69 | 0.56 | 0.48 | 0.035 | 0.12 | 0.94 | 0.92 | 0.167 |
| M1 balanced 4/4/4 | 0.66 | 0.56 | 0.47 | 0.038 | 0.14 | 0.91 | 0.91 | 0.167 |
| M2 compartmentalized | 0.65 | 0.70 | 0.52 | 0.010 | 0.05 | 0.49 | 0.60 | 0.167 |
| **M3 centered** | **0.12** | **0.47** | 0.09 | **0.103** | **0.37** | 0.91 | **0.95** | **0.203** |

- **M3 removes the within-task interference without destroying sharing.**
  - Within-task overlap falls from 0.69 to 0.12, while the same operator on different tasks still shares 47 % of its
    cells (different operators share 9 %). So the representation needed for transfer is kept.
  - Its learned margin is 3× M0's, and it grows 3× faster per update.
  - It is the only encoder whose decisions move at the specification defaults (greedy 0.20 against ACT's 0.167).
- **M1 does not help.** Balancing fan-in leaves overlap and margins essentially at M0's level.
- **M2 is worse.** Its action cells read only memory features, so the relation evidence reaches only 64 interaction
  cells. Ranking quality drops (noprior 0.49, unseen 0.60). It is dropped as configured. A variant whose action cells
  read memory and relation features would be a separate ablation.
- Lower overlap was not optimized for its own sake. M3's across-task same-operator overlap stays high, and its
  generalization to unseen structure is the best measured (0.95).

## 2. Prior weight and learning rate (group A; greedy accuracy, mean of 3 seeds)

| | M0, α 0.5 / 1 / 2 / 4 | M3, α 0.5 / 1 / 2 / 4 |
|---|---|---|
| η 0.01 | 0.17 / 0.17 / 0.17 / 0.18 | 0.17 / 0.17 / 0.20 / 0.37 |
| η 0.05 | 0.17 / 0.18 / 0.34 / 0.54 | 0.20 / 0.35 / 0.62 / 0.75 |
| η 0.10 | 0.17 / 0.29 / 0.51 / 0.79 | 0.29 / 0.56 / 0.77 / 0.91 |
| η 0.20 | 0.23 / 0.42 / 0.67 / 0.86 | 0.39 / 0.67 / **0.92** / 0.89 |

- **The learned ranking is good almost everywhere; the prior decides whether it acts.**
  - Noprior accuracy is 0.73-1.00 for M0, M1 and M3 across the grid, and ≥ 0.85 in most cells, including α = 0.
    The lowest cells are η 0.01 with large α, and one M3 cell, η 0.2 with α 0.5. With α = 0, learning comes
    only from ε-exploration, and that is enough to rank well (M0 0.96 at η 0.05).
  - Greedy decisions change only when α·η is large enough for the learned margin to exceed the rank prior's spacing.
- **No α, η or encoder is chosen from this.** These settings are inputs to Gate 3 screening on real development
  material, as the review requires. The synthetic world's margins depend on its own reward scale.

## 3. Support and prior modes (group B, at α 0.5, η 0.05)

- Neither `specific` support nor the support-dependent prior changed any decision. At α 0.5 the learned margins are
  too small to act whatever the support weight, so this is untested rather than negative. It is to be re-screened at
  α ≥ 1.
- **Mean support is inflated by task-common cells.** After identical training, M0's mean support is about 170 per
  candidate against M3's about 50 (`results/constnull.jsonl`). `specific` support or a centered code is needed before
  support can mean candidate-relevant evidence.

## 4. Baselines at their defaults (group C; no α or η screen for the baselines yet)

> **Annotation (after MBX-G2b).** LinUCB here kept its optimism bonus in exams, which is exploration in a greedy
> exam. MBX-G2b corrected this and re-tuned it: greedy 0.99 at its tuned setting. The numbers below are left as
> produced.

| scorer | greedy | noprior | pairwise | unseen greedy | work k-units / decision (path) |
|---|---|---|---|---|---|
| ACT (B0) | 0.167 | — | — | 0.167 | 0 (deployment) |
| random (B1) | 0.146 | — | — | 0.146 | 0 |
| frequency (B2) | 0.167 | 0.29 | 0.62 | 0.167 | 0 (fresh references give it nothing to learn, by design) |
| kNN (B3) | **0.455** | 0.91 | 0.96 | 0.47 | 216 |
| LinUCB (B4) | 0.434 | **1.00** | **1.00** | 0.47 | 531 |
| dense (B5) | 0.167 | 0.81 | 0.94 | 0.167 | 30 |
| MBX M0 | 0.167 | 0.96 | 0.99 | 0.167 | 226 |

- **At the defaults, kNN and LinUCB change decisions and MBX does not.** Their scores are on a larger scale relative to
  the rank prior. kNN averages raw targets, and LinUCB adds a confidence bonus, so they clear the prior's spacing.
- **LinUCB ranks best on this world** (noprior 1.00), at 2.3× MBX's work and over 2× kNN's.
- **A fair comparison is not yet possible.** Per the review's Gate 5 rule ("if the dense learner or LinUCB is
  superior, preserve that conclusion"), the baselines need the same prior-weight screen before any arm is preferred.
  On this world, at defaults, MBX's decisions are worse than kNN's and LinUCB's, and its ranking is slightly below
  LinUCB's.

## 5. RAW vs ADV (group D, η 0.1, α 1)

No meaningful difference despite unequal difficulty: M0 noprior 0.965 (RAW) vs 0.958 (ADV); M2 0.65 vs 0.64. Within
a task, the candidates share the task's difficulty, so the ranking does not need the advantage correction here. Its
case rests on real material, where difficulty varies more and interacts with the representation.

## 6. Rule changes and noise (groups F, G)

- **Reversal** (evaluated after the switch, 150 events in):
  - noprior: M0 0.55, dense 0.54, M2 0.44, kNN 0.76;
  - greedy: MBX 0.167 vs kNN 0.36.

  The single-timescale learner at η 0.05 adapts slowly. This is the case for the fast compartment (A2), which is to be
  re-tested at higher η.
- **Context-dependent rule:** noprior M0 0.79, M2 0.60, dense 0.69, kNN 0.93.
- **10 % flipped outcomes:** M0 noprior 0.955, pairwise 0.99, so it is robust. M2 is again worse (0.67).

## 7. The sham excess (review item 3)

**Empirical null distributions** (5 seeds each; pairwise / noprior; chance is 0.5 / 0.167):

| encoder | REAL | randomized reward | zero-mean reward | within-block permutation |
|---|---|---|---|---|
| M0 | 0.98 / 0.92 | 0.66 / 0.38 | 0.60 / 0.29 | 0.53 / 0.15 |
| M1 | 0.97 / 0.92 | 0.59 / 0.24 | 0.64 / 0.28 | 0.47 / 0.12 |
| M2 | 0.87 / 0.48 | 0.61 / 0.25 | 0.59 / 0.23 | 0.52 / 0.21 |
| M3 | 0.98 / 0.91 | 0.64 / 0.29 | 0.55 / 0.22 | 0.47 / 0.11 |

- **Real runs separate from every null.** Null ranges are wide (pairwise 0.32-0.91 across seeds), so a single run's
  pairwise is uninterpretable without its null distribution.
- **The positive-mean hypothesis (v1) is wrong.** The zero-mean null keeps the excess, and the permutation null (a
  positive mean) loses it.
- **Learners develop large, seed-specific operator preferences under every null** (`results/opbias.jsonl`): win rates
  range from 0.005 to 0.95 for operators that carry no information. One never-useful distractor (`d_every2`) is
  disfavored fairly consistently.
- **The mechanism is a visitation × reward-sign artifact.** With *constant* rewards, which carry zero information, the
  operator orderings flip with the sign of the reward. M0 `sort` goes from 0.24 (all rewards negative) to 0.79 (all
  positive); M3 `unique`, the least-supported operator (support 40-42 against about 52), goes from 0.79-0.85 to
  0.14-0.21 (`results/constnull.jsonl`). The mean readout starts every cell at 0 ("no evidence"). A candidate whose
  cells received more updates therefore drifts toward the reward level, while a rarely updated one stays near 0.
  Scores mix *update density* with *value*. Any reward distribution whose mean, or whose sequence early in learning,
  differs from 0 produces information-free orderings. They become an apparent preference for the planted memory
  whenever its update density happens to differ (here, because the useful operators share relational features).
- **Consequences for the protocol:**
  - judge learning against the permutation null, which matches the reward marginal and the decision process, and
    always report the null distribution;
  - treat raw within-task pairwise as meaningless without it;
  - a remedy belongs in development screening: center learned scores within the decision, track a per-cell baseline,
    or compare only candidates with adequate candidate-specific support. It is not claimed solved.

## 8. What changes for the next steps (development; nothing frozen)

1. **Encoders.** Carry M3 forward as the candidate encoder, with M0 as the reference. Drop M2 as configured, and M1
   (no benefit).
2. **Screening.**
   - Gate 3 screens α and η on real development material, for MBX **and** for the baselines (kNN, LinUCB, dense)
     under the same prior rule.
   - Support-dependent priors are re-screened at α ≥ 1, with `specific` support.
   - Nothing is chosen from one synthetic world.
3. **Evaluation protocol.** The permutation null is the reference null, null distributions are always reported, and
   decisions, regret and within-task ranking are judged against them.
4. **Not claimed:** that MBX beats any baseline (at defaults it does not); that M3 helps on REI's real tasks; that the
   sham artifact is solved.
