# COMPOSE-1 Stage A result (development static screen, accounting v6)

**Labelled:** same run and protocol as `RESULT-CONST-1.md`:
- development material only, all 592 dev tasks, 10 s allowance;
- accounting **v6** (a0c6084 predates v7), Python reference backend;
- Verda CPU-TURIN.64V.256G, 27 min, launched by the main session.

**Rule:** `docs/research/compose-1-proposal.md` §6, frozen before any result, applied by `gates.py` as written. Counts:
`results/stageA-v6/gates.json`.

## Verdict

| gate | verdict | numbers |
|---|---|---|
| I. Integrity | **pass** | as CONST-1; determinism replicate P-S 148/148 identical |
| mechanism (P-S) | **FAIL** | H 128 vs max(B0 114, B1 126): **+2**, gate ≥ +3. The other conditions hold: per stream against B1 S0 0, S1 +1, S2 0, S3 +1; WF delta vs B0 0; losses vs B0 0 |
| indexing pays (P-S vs P-noidx) | **FAIL** | H 128 < 129 (one task: S3-B-L1-08, solved by decompose-v1 in P-noidx at a near-identical spend, a budget-boundary effect). Median units on tasks both solve 0.550 vs 0.562 × 10¹¹ (P-S cheaper, that condition holds). Median visited entries 233 vs 232 |
| witnesses (P-wit vs P-S) | **pass** | net +3, no regression, WF delta 0 |
| pairing (P-pair vs P-S) | reported only | net **+8**, 0 losses, WF delta 0, same units |
| memory guard | **pass** | median peak 9.8 MB (P-S) vs 10.9 MB (B0); max 24.8 vs 29.2 MB |

**By the frozen rule COMPOSE-1 (P-S) does not go to Stage B.** The witness switch earns its place (+3), and indexing
shows no measurable benefit at this pool size.

## Table (H / WF, of 592)

| arm | H | WF | S0 | S1 | S2 | S3 |
|---|---|---|---|---|---|---|
| B0 | 114 | 7 | 32 | 26 | 29 | 27 |
| B1 | 126 | 7 | 36 | 29 | 31 | 30 |
| P-S | 128 | 7 | 36 | 30 | 31 | 31 |
| P-noidx | 129 | 7 | 36 | 30 | 31 | 32 |
| P-concat | 120 | 7 | 33 | 28 | 29 | 30 |
| P-zipn | 124 | 7 | 35 | 29 | 31 | 29 |
| P-wit | 131 | 7 | 36 | 31 | 31 | 33 |
| **P-pair** | **136** | 7 | 39 | 32 | 31 | 34 |
| P-typed (`e_mapn`) | 128 | 7 | 36 | 30 | 31 | 31 |
| B1+P-S (reported) | 137 | 7 | 39 | 31 | 33 | 34 |

## Readings

- **COMPOSE-1 adds solves without wrong fits, but not enough over the strongest schedule.**
  - P-S is +14 over B0 with 0 losses and WF unchanged.
  - Its 79 hidden-valid stage solves: 49 from the forward pool itself (tasks REI's plan would mostly also solve), 20
    complement, 7 concat-prefix and 3 concat-suffix.
  - The stage runs first, so units-to-solve on tasks both arms solve rise 1.66× against B0.
  - Against B1 it is +2, one short of the gate.
  - On top of B1 it adds +11 (B1+P-S 137, one loss); that interaction is reported, not gated.
- **Pairing is the best COMPOSE arm (136, +8 over P-S, WF 0).** Its 7 pairing solves are all hidden-valid, and all are
  element-wise `max` / `min` of two branches (`d_max` / `d_min` row bodies), mostly control tasks. Those bodies are not
  invertible, so complement lookup cannot reach them by design; pairing the 12 smallest length-matched branches finds
  them cheaply.
  - Pairing was preregistered as a reported-only ablation, so this result cannot promote it. It is a post-hoc finding
    on the screened tasks.
  - The principled form is **partial-constraint lookup** (compose-1-proposal §8): for max, b_i = y_i wherever a_i < y_i,
    and positions with a_i = y_i are wildcards. It would cover these without pairing.
- **Indexing:** the length index changes nothing measurable at this pool size. Median visited entries are equal, units
  are 2 % lower, and the single-task H difference is a budget boundary. The gate fails as written, so there is no claim
  that indexing pays. It may matter with larger pools (native pool, longer allowances).
- **Representation:** the base-language form (`e_mapi`, P-S) and REI-best's `e_mapn` (P-typed) are identical in H and
  WF, so storability comes at no search cost.
- **Memory:** P-S's peak is below B0's. The stage's pool is small next to REI-best's own structures.

## What would be needed to take COMPOSE-1 further (each needs its own preregistration; nothing here is adopted)

- **COMPOSE-1b:** P-S + witness + partial-constraint lookup for max / min (and mod), with the gates fixed before
  results. It must be tested on material not used in this screen, or carried into Stage B as an explicitly post-hoc arm
  judged only by Stage B's gates.
- **Placement after deduce:** the stage runs first today and pays its pool on easy tasks. That is the pre-named variant.

## Caveats

Development material (easier than F); accounting v6; a single run of every arm, with determinism replicated on a
quarter of the tasks.
