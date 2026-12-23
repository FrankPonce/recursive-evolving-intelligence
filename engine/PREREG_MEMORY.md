# PREREG_MEMORY — lifelong memory and transfer (DRAFT, not frozen)

Status: **draft**. Parameters may still change from development (pilot `results/lifelong-pilot-2026-12-01`). The protocol
is frozen only when `examples/memory_sealed.py freeze` writes `protocol.json` with sha256 hashes of the engine, the scripts
and the sealed panel. That runner is still to be written; it will copy `lifelong_pilot.py` with the sealed panel and
the decision rules below.

## Question
Does experience on *other* domains, carried as safeguarded memory, make the engine better at unseen tasks at equal test
budget, and is the gain larger than the cost of acquiring it? Is the gain caused by the content of the memory (not by
having more library entries), and does memory without safeguards entrench (path dependence)?

## Design
* **Experience**: L = 5 independent lineages per policy, E ∈ {0, 4, 16} episodes (64 on a cluster if approved) of
  procedurally generated domains from >= 3 unrelated families (series, text, tables). New generator seeds; inputs
  disjoint from every test input (checked by digest).
* **Policies**: `full` (memory.POLICY, research regime), `unsafe` (memory.UNSAFE), `raw` (memory.RAW).
* **Test arms** (memory frozen during tests; test seeds paired across arms; 50 seeds): none; full@4; full@16;
  random-selector@16 (same store); sham@16 (random programs of the same count, size and kind as full@16's import);
  all@16 (every active entry up to 48, no selection: size vs selectivity); unsafe@16; raw@16.
* **Sealed panel**: new deep tasks (shortest program >= 4 operators, proven by exhaustive search to <= 3), authored
  before the sealed run and never used in development, on the original synthetic roots. A second **shifted panel**
  for negative transfer: tasks where lowercasing, sorting or deduplicating (the operations common in experience
  abstractions) are *wrong* (case-, order- or multiplicity-sensitive outputs).
* **Familiar-domain arm** (over-specialisation check): the same arms on a held-out domain drawn from the *experience*
  families. "Helps only on familiar tasks" = gain on familiar but not on the sealed unseen panel.
* **Adaptive vs static memory**: full@16 in the `discovery` regime (adaptive allocation) vs `all@16`/`raw@16` (static)
  vs none. Astra's most interesting outcome: adaptive memory beats both static memory and no memory.
* **Recognition of misleading memory**: a lineage that, after its experience, gets K episodes on the misleading
  family. Measure how many episodes until the import budget is demoted, and until misleading entries go dormant
  (full vs unsafe, which cannot demote).
* **Budgets**: 3,000 test trials (checkpoints 300 / 1,000 / 3,000); work units and wall seconds recorded for every arm.

## Hypotheses and decision rules (paired by seed, bootstrap 95% CI, 4,000 resamples)
* **M1 (primary, transfer)**: full@16 − none, sealed deep tasks at 3,000 trials: mean > 0 and CI excludes 0.
* **M2 (content, not size)**: full@16 − sham@16 and full@16 − random@16: both mean > 0 and CI excludes 0.
* **M3 (experience helps more with more experience)**: full@16 − full@4 > 0 (mean); reported, CI not required.
* **M4 (net efficiency)**: trials saved to reach none@3000's deep-task mean, times work per trial, summed over the
  50 test runs, minus the experience cost of the lineages (work units). Reported as a break-even number of uses.
* **M5 (path dependence)**: on the shifted panel, unsafe@16 − none < 0 *and* full@16 − unsafe@16 > 0 (CI excludes 0 for
  the latter) = safeguards prevent negative transfer. full@16 − none on the shifted panel is reported.
* **M6 (coalitions)**: mean synergy of targeted pairs > random pairs across all lineages (descriptive). A hidden-synergy
  world (ROADMAP H-4) is needed before coalition credit can be *confirmed*.
* **M7 (equal runtime)**: M1 and M2 recomputed at equal wall-clock seconds and at equal work units (each arm's task count
  at the checkpoint where it reaches the `none` arm's 3,000-trial budget), so a memory arm cannot win by running more
  computation. Selection, warm-start and maintenance cost (select/consolidate/counterfactual/control) recorded separately.
* Interpretation: M1 and M2 confirmed → "safeguarded memory transfers"; M1 confirmed without M2 → "more library entries
  help; content not shown"; M1 not confirmed → memory is not established, whatever the store statistics say.
  **No claim of lifelong learning from persistence alone.**

## Limits (declared before running)
Synthetic domains and tasks written by the same agent that built the engine; kinds (text/list/record) are shared between
experience and test, so "unrelated domains" means different distributions, not different types. The native measure and the
counterfactual credit use training-derived inputs only. Spent data must not be reused (METHODOLOGY §5).
