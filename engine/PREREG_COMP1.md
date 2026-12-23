# PREREG COMP-1: decompose-v1 judged on untouched compositional-competence material

Frozen 2026-12-07, before any run on the material below. Design: docs/INVENTION_ENGINE.md 69.8 to 69.11. Astra asked
for this judgement before the EXT-2 configuration is frozen.

## Material
- `data/competence/6909/tasks`: 240 tasks from `examples/competence_suite.py 6909` (the judging seed). The directory is
  git-ignored and is regenerated deterministically.
- The material was generated at 69.8. Only the aggregate count by REI size has been printed; no task, program or
  outcome on it has been seen.
- Material digest `043ffc8100977881…` and per-task sha256 values are in `results/comp1-2026-12-07/pins.json`. The run
  stops if the shipped copy differs.
- Runners read `id`, `visible` and `hidden` only. `meta.json` (structure, generating program, size) is read only by
  the analysis.

## Code
- Source commit: the commit that adds this file. Code is identical to `2b308d3`; the per-file sha256 values are in
  `pins.json`.
- The run executes from a `git archive` of that commit.
- Profile `accelerated`, as in every development run.

## Arms
All use the same runner, `examples/rei_best_dev.py --secs 10 --parts tasks`, with one process per arm on a dedicated
Verda CPU-TURIN.16V.64G on-demand instance (6 arms, 16 vCPU). No other run shares the machine.

| arm | what it is |
|---|---|
| `P` | plain forward enumeration (gate configuration) |
| `ST-v2` | scheduled-best-v1 with language v2 |
| `DEC-v2` | decompose-v1 with language v2 |
| `DEC-v2-p2` | the same with element pool v2 (pool ablation) |
| `BEST-v2` | the REI-best plan (macfac 0.25, conceptgraph 0.15, scheduled-best 0.60) with language v2 |
| `BESTD-v2` | that plan with decompose-v1 in scheduled-best's place |

Memory arms remember in-stream on a temporary fork. The canonical lineage is not modified.

## Hypotheses and tests
Exact two-sided McNemar tests on hidden-valid solves, over the same 240 tasks.
- **H1 (primary):** `DEC-v2` solves more than `ST-v2`. Supported if gains > losses and p < 0.05.
- **H2:** `BESTD-v2` solves more than `BEST-v2`. Same criterion. Holm correction over H1 and H2 is also reported.
- **H3 (descriptive):** `DEC-v2` against `BESTD-v2`. No directional claim.
- **H4 (descriptive):** `DEC-v2-p2` against `DEC-v2` (does pool v2 add anything on top of decomposition?).

## Configuration rule for EXT-2 (fixed now)
- Between `DEC-v2` and `BESTD-v2`, choose the one with more hidden-valid solves summed over this run's 240 tasks plus
  EXT-2 round 1's 144 tasks.
- Round 1 is already observed (69.11): `DEC-v2` 29, `BESTD-v2` 26.
- Ties go to `DEC-v2`, the simpler configuration (Astra: do not favour the more elaborate architecture by default).
- If H1 is not supported, nothing is frozen for EXT-2 on this basis, and the decision returns to Frank and Astra.

## Reported regardless of outcome
- Solves by REI size band (2–3, 4–6, 7–9, 10–13, 14–19, 20+) and by structure shape.
- CPU per arm.
- Visible-only fits per arm and per band.
- For DEC arms, the share solved by decomposition versus their own forward stage.
- Gains and losses lists.

No task is excluded.

## Limits stated in advance
- The suite is built from REI's own operator vocabulary. It measures *accessibility* of expressible compositions, not
  breadth or real-world competence.
- One seed, one run.
- A positive result shows a search mechanism finds more of these programs under a 10 s budget. It does not show
  autonomous development: decompose-v1 is engineered (taught) by Claude.
