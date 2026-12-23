# STUDY-1 (FROZEN 2026-12-18): can REI invest computation in learning once and benefit repeatedly?

Status: **frozen** at this commit, before any run. It follows the advisor's design (2026-12-18). The parameters below
are fixed by SCREEN-1 and the fresh families.

## Frozen parameters

| parameter | value |
|---|---|
| studying strategies (SCREEN-1 rule) | **deduce, bidir, decompose-v1** |
| best single strategy (arm C) | **deduce** |
| T_study | **2,400 s per family** |
| per-item budget | **120 s**, split equally across the arm's strategies (D/E: 40 s each; C: 120 s) |
| reasoning budget | 10 s |
| arm B per-task budget | (10 s × 44 + 2,400 s) / 44 ≈ 64.5 s |

**Families:** fresh P0, P1 and P2 (`D:/automata-eval/ab1/dev6/`; unread by the implementer; P1-L3-11 dropped by the
materializer).

| family | I/O sha256 |
|---|---|
| P0 | `743ceffa…8ae2` |
| P1 | `0bd7b395…339d` |
| P2 | `aaaf6a47…b004` |

**Machine.** One Verda on-demand CPU instance for all 15 streams (5 arms × 3 families) at once, so every arm runs on
the same hardware. The owner approved Verda with $50 for the day. Runner: `run.py` (smoke-tested locally on a G0
subset at tiny budgets).

## Phases (per family; one stream per arm)

- **Learning phase:** the curriculum's L0 → L2 (44 tasks), in order.
- **Evaluation phase:** the same family's L3 (new compositions of what was learned) and its controls. Every arm is
  evaluated at the normal **10 s**, with **no learning during evaluation**.

## Arms

| arm | learning phase | purpose |
|---|---|---|
| **A** | current REI: 10 s per task; consolidate after each level | baseline |
| **B** | compute-matched inline reasoning: per-task budget = (10 s × 44 + T_study) / 44; consolidate as A | "is it just more compute?" |
| **C** | 10 s reasoning; after each level, study the unresolved items with the single best SCREEN-1 strategy (extended budget, total ≤ T_study); learn the first fit | simple studying |
| **D** | 10 s reasoning; after each level, study unresolved and contested items with the SCREEN-1 strategy set (total ≤ T_study); judge hypotheses on REI's own probes; learn **supported** only; consolidate | studying with competing hypotheses and consolidation |
| **E** | as D, with the same studying compute, but nothing from studying is retained | is the gain from acquired knowledge? |

**T_study** (the study budget per family) is fixed in the frozen plan. It is counted and reported, together with all
consolidation compute.

## Measures

- L3 and control hidden-valid solves at 10 s;
- concept acquisition after L2 (evaluator-only, `raw` and `wide`);
- library size;
- study-queue outcomes (supported, contested, unresolved);
- wrong generalizations;
- total compute per arm (reasoning + studying + consolidation);
- amortization: L3 gain per study-second.

## Decision rule (frozen)

Adopt studying mode (D) if, summed over the fresh families:
- D − A ≥ +3 at L3;
- **and** D − B ≥ +2 (beats compute-matched inline reasoning);
- **and** D − E ≥ +2 (the gain comes from retained knowledge);
- **and** controls are no more than 2 below A.

C is descriptive: simple vs judged studying.


## Deviation recorded before any run (2026-12-18 15:35)

**Machine.** The planned single instance could not be created: Verda returned 503 for CPU-TURIN.32V in FIN-03, and
no machine was created or billed. The largest available CPU type was CPU.16V.64G (FIN-01/02).
- STUDY-1 therefore runs on **three identical CPU.16V.64G on-demand instances, one per family**. Each runs that
  family's 5 arms (5 processes on 16 vCPUs).
- Every paired comparison (arms within a family) is still made on one machine.
- Nothing else changes.
