# PREREG_RS1: independent confirmation of reachable-state exploration (frozen 2026-12-01, before authoring)

**Claim under test (registry RS1).** Two claims, tested in stateful worlds written by an independent author who knows
nothing of our mechanisms or results:

1. Exploration that represents a state by its observable executable actions (affordances), learns which of those
   actions are inert, and retains the action windows that crossed into new affordance cells reaches more hidden deep
   targets than strong goal-independent exploration at equal elapsed time.
2. Retaining *selected* windows beats retaining matched random windows.

## Frozen before the worlds exist

**Files.** sha256 values are recorded at the freeze commit:

| file | sha256 | role |
|---|---|---|
| `research/world_spec.md` | `4b6fa42fa43ce01c60efb69298df912ada102043812cc0be4e93588c7d06749e` | spec given to the author |
| `examples/rs1_confirm.py` | `59cf81c6f9ef48e9d067557a319477cf39ccc1f54f1d0457e855d9598bcadd01` | harness: algorithms, baselines, budgets, analysis |

**Author.** Codex runs once (`research/orchestrator.py world rs1_worlds`):

- in an isolated temporary folder that contains only `world_spec.md`: no repository code, results, narrative or
  mechanism names
- read-only sandbox

The returned module is written to `research/sealed/rs1_worlds.py`, which is git-ignored and never displayed. Only its
sha256 is recorded, in `research/sealed_hashes.json`.

Claude does not read the module and does not adapt any algorithm to it. The only permitted operations are:

- the harness's `check` mode, which prints counts and exception types only
- the frozen `run`

**Arms.** As in `rs1_confirm.py`:

- **Baselines:**
  - random walk
  - BFS on the internal state (privileged, so conservative)
  - Go-Explore on raw observations
  - Go-Explore on halved observations
  - one-step empowerment
- **Ours:**
  - `obs`
  - `learn`
  - `obs+m`
  - `obs+rm`
  - `learn+m`

**Budgets.**

- **Primary:** 3.0 s of elapsed time per run. The clock excludes the harness's achievement evaluation and includes
  everything an arm does.
- **Secondary:** 20,000 environment steps.
- **Runs:** 3 reps per stochastic arm and 1 for BFS. All jobs are shuffled across one pool of 18 workers, so every arm
  shares the machine load.

**Instances.** Seeds 0–19 per family.

- An instance is excluded if `make` raises, its interface checks fail, or it has no reachable target. Exclusions are
  reported by count and exception type.
- A family with fewer than 10 eligible instances is reported as invalid and counts as not supporting any hypothesis.

**Endpoint.** Per instance: the percentage of reachable targets ever achieved, averaged over reps. The instance is the
statistical unit.

**Analysis.** For each family, paired differences across instances are tested with a bootstrap 95% CI (10,000
resamples, seed 0).

| id | comparison | role |
|---|---|---|
| **P1** | `learn+m` − strongest baseline in that family (chosen after the fact as the baseline with the highest mean; conservative) | primary |
| **P2** | `obs+m` − `obs+rm` (selected vs random retained windows) | primary |
| P3 | `obs+m` − `obs` (windows vs none) | secondary |
| S1 | `obs` − strongest baseline | secondary |

**Decision rule.** A hypothesis is **confirmed** if the CI lower bound is above 0 in at least 3 of the 4 families
under the primary budget. The secondary budget is reported alongside and does not rescue a failed primary.

**One shot.** The run happens once.

- If a harness defect is found after results are seen, both the original and the corrected runs are reported, and
  the correction is labelled as a deviation.
- No parameter (`EXPLORE`, macro probability, window length, archive weights, budgets) changes after authoring.

**What a positive result would and would not show.**

- **Would show:** that the RS1 ordering survives environments we did not design.
- **Would not show** any novelty of the mechanisms. They come from prior art: Go-Explore, affordance-based intrinsic
  motivation, options from bottlenecks.

**Dev evidence that motivated this test** (`results/rs1-v2-*`, `results/rs1-wallclock-*`) stays development evidence
whatever the outcome. The harness was smoke-tested only on our own worlds (`examples/rs1_adapter_worlds.py`) before
the freeze.
