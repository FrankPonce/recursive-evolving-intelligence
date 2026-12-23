# LIFE-1: does REI's knowledge carry over across curricula, or does it get in the way? (development plan)

Written 2026-12-18, before the run. **Development only.**

## Why

REI's first life session (`lineage/rei/` checkpoints 0001-0007) suggested that her accumulated library (30 → 178
entries) hurts later curricula. That session ran with a retrieval bug (`experiments/DEV-1-solver-ablation/ERRATUM.md`),
so the finding needs a clean re-test.

## Design

- **Lifelong arm.** `python -m rei.life start` into a temporary lineage outside the repository (the same continuation
  of engine checkpoint 0014 as `lineage/rei/` 0000). Then `study` of G0, J0, J1, J2, K0, K1, K2 in that order, at 10 s
  per task, with fixed code (`memorable` guard).
- **Fresh baseline.** Each family alone from a fresh fork: `rei:recursive` in the corrected DEV-1/DEV-2 re-runs
  (`dev1c2.json`, `dev2c2.json`; same solver, same budget).
- **Measure.** Per family, hidden-valid L1-L3 solves, lifelong − fresh. G0 is studied first, so its lifelong and fresh
  states are identical and it is excluded.

## Reading (fixed before the run)

| outcome | condition |
|---|---|
| **negative transfer** | lifelong < fresh in at least 4 of the 6 later families, and the summed difference is < 0 |
| **positive transfer** | lifelong > fresh in at least 4 of 6, and the sum is > 0 |
| **no clear effect** | otherwise |

Library size and soft errors are reported as well.
