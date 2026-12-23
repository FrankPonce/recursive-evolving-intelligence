# DREAM-2 iteration 1: RESULT (2026-12-21). Frozen rule NOT met; nothing ships

**Run.** `verda_dream2.sh` at 2d68fbc (CPU-TURIN.32V.128G, 16 workers): a smoke, then the full run.
- The full run took 19 min: every level was attempted entirely, well inside its box (15 / 25 / 25 min).
- The verdict, recomputed locally from the per-arm summaries with `verdict.py`, equals the run's `verdict.json`.
- Frozen rule: `PREREG.md` (e0c3a05).

## Study

| level | exercises | fast | slow | failed | MH2 alternatives kept |
|---|---|---|---|---|---|
| L1 replay | 400 | 84 | 121 | 195 | 39 |
| L2 compositions | 1,179 (all distinct behaviors found) | 28 | 110 | 1,041 | 15 |
| L3 NEURO-C2 combinations | 1,500 | 132 | 306 | 1,062 | 117 |

- **Distillation:** 3,787 items (781 reconstructions, 2,835 missed generating programs, 171 alternatives) ->
  6,606 candidate entries -> teach_store_v2 = 64 v1 entries + **32 new** (3,358 memories).
- **NEURO-C2 traces:** `nc2_tasks.jsonl` (4.1 MB, sha256 in `results/iter1/sha256-not-committed.txt`) was handed to
  const-compose for NC2 training.

## Evaluation (hidden-valid / wrong fits)

| set | BASE (main default, TEACH v1) | D2 (teach_store_v2) |
|---|---|---|
| single-shot work 10 s dev592 | 181 / 2 | **187 / 2** |
| single-shot work 10 s dev83 | 24 / 6 | 24 / 6 |
| single-shot work 10 s SM55 | 36 / 1 | 36 / 1 |
| single-shot wall 10 s dev83 | 30 / 11 | 30 / 11 |
| lifelong S0 | 38 | **45** |
| lifelong S1 | 27 | 26 |
| lifelong S2 | 34 | 31 |
| lifelong S3 | 35 | 37 |
| lifelong total | 134 / 8 | 139 / 8 |
| **total** | **405** | **416** |

- **Rule:**
  - (a) fails: lifelong S1 (27 -> 26) and S2 (34 -> 31) are lower;
  - (b) holds: 416 > 405;
  - (c) holds: wrong fits 20 = 20 single-shot, 8 = 8 lifelong;
  - (d) holds: unit gate OK.
- **Not met. v1 stays.**

## Diagnosis of the lifelong losses (from rows only)

For each stream, the BASE and D2 rows were compared task by task: the first divergence, the losses with their charged
units, and the same task in single-shot.

| stream | first divergence | losses | D2 at the lost task vs BASE |
|---|---|---|---|
| S1A | #69 = the loss itself | C-06 | D2 spends the whole allowance (1,000 G units) and fails; BASE solves it by bidir at 151 G |
| S2A | #18 = the first loss | L1-07, L1-08, L2-09 | D2 stops at about 800 G with nothing; BASE solves them by macfac / conceptgraph / bidir. Neither arm solves them in single-shot (learned in-stream) |
| S0B | #12 = the first loss | L1-01, L1-06 | D2 exhausted; BASE solved at 977 G and 993 G, within 3 % of the allowance |
| S0A | #16 | C-05 | D2 exhausted; BASE 754 G. (S0A gains 7) |

**Reading.**
- **Search displacement at the task, then history.** In S1A and S2A the first loss happens at the first divergence,
  with an identical learning history before it. So the cause is the solve itself: v2's gate offers different entries.
  New entries can enter the top 4 and displace v1's, and offered entries enlarge every stage's operator set. A cheap
  solution BASE finds (151 G by bidir) is then not reached within the allowance.
- **Learning history then compounds it.** S2A's later losses follow a changed history.
- **Gate cost is a minor factor.** The gate is about 1 % of the allowance. It matters only at the margin (S0B: BASE
  within 3 % of the limit).
- **Lifelong-specific.** Single-shot D2 loses nothing on any set and solves every lifelong-lost task that single-shot
  can solve at all.

**Next (frozen before any new number, `PREREG2.md`):**
- in lifelong, offer v2's new entries only as a fallback on the allowance REI's ordinary solve leaves unused, so every
  BASE solve is reproduced exactly;
- otherwise, v2 in single-shot only.
