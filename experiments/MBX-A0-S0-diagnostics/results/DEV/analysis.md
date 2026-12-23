# MBX-A0 / MBX-S0 diagnostics: DEV

LABELLED DIAGNOSTICS (spent or development material); hidden validity primary; nothing here is confirmatory.

## A0: activation headroom (60 records, 0 errors)

- verified captures: 60/60; contaminated branches: 0
- binding (shortlist > 4): 60; of these, exact-fit recall bypasses activation in 1; **binding opportunities analysed: 59**

| quantity (binding, recall excluded) | count | stratum-weighted estimate |
|---|---|---|
| ACT solves (hidden) | 7 | 54.7 |
| NONE solves | 5 | 48.3 |
| headroom vs ACT (some tested 4-set solves, ACT does not) | 0 | 0.0 |
| headroom vs NONE | 2 | 6.3 |
| SLOT-4 headroom (a replacement of ACT's fourth solves, ACT does not) | 0 | 0.0 |
| tasks where every SLOT-4 replacement loses ACT's solve | 0 | 0.0 |
| interference (NONE solves, ACT does not) | 0 | 0.0 |

**What the fourth-slot interventions changed (SLOT-4, against ACT)**

| level | replacements |
|---|---|
| changed work spent | 1142/1162 |
| changed the found program (visible) | 4/1162 |
| replacement memory participated in the program (direct or transitive) | 1/1162 |
| changed hidden validity | 0/1162 (beneficial 0, harmful 0) |

- ACT route: {'bidir': 6, 'None': 51, 'deduce': 1, 'macfac-v1': 1}; ACT exhausted its allowance on 49/59
- visible-fit rate by branch kind: ACT 8/59, ACTx4 10/59, NONE 6/59, OUTSIDE 32/216, PAIR 23/177, RANDOM 50/472, SLOT4 160/1162
- activated memories called directly by accepted programs, by rank: {'anchor (rank 0-2)': 79, 'rank >= 4': 11}

**Failure taxonomy (ACT-unsolved binding tasks)**

| class | tasks |
|---|---|
| unknown (analyst: acquisition / abstraction / representation / composition / generalization) | 50 |
| search reach | 2 |

**Per family**

| family | binding tasks | ACT solves | SLOT-4 headroom | headroom vs ACT |
|---|---|---|---|---|
| S0 | 15 | 3 | 0 | 0 |
| S1 | 15 | 1 | 0 | 0 |
| S2 | 14 | 1 | 0 | 0 |
| S3 | 15 | 2 | 0 | 0 |

**Per cell**

| cell | binding tasks | ACT solves | SLOT-4 headroom | headroom vs ACT |
|---|---|---|---|---|
| cold | 16 | 2 | 0 | 0 |
| control | 7 | 2 | 0 | 0 |
| eval_L3_new | 12 | 0 | 0 | 0 |
| eval_L3_returning | 12 | 0 | 0 | 0 |
| learn_L12 | 12 | 3 | 0 | 0 |

**Per stream**

| stream | binding tasks | ACT solves | SLOT-4 headroom | headroom vs ACT |
|---|---|---|---|---|
| S0-S3:XYZW | 59 | 7 | 0 | 0 |

**Feature sufficiency** (held out by family; 59 tasks; 0 with any nonzero delta)

- not computable: fewer than two held-out groups, or no replacement changed hidden validity.

**Against the development hypotheses (proposal §5.5; frozen only in a PREREG)**

- net SLOT-4 headroom >= 8: 0 -> no
- headroom vs ACT >= 12: 0
- no SLOT-4 headroom in any family

## S0: strategy headroom (64 records, 0 errors)

- verified: 64/64; equivalence gate passed: 64/64; contaminated branches: 0

| schedule | hidden-valid solves | beneficial vs FIXED | harmful vs FIXED |
|---|---|---|---|
| FIXED | 14 | 0 | 0 |
| DEDUCE | 14 | 2 | 2 |
| FORWARD | 16 | 3 | 1 |
| BACKWARD | 14 | 1 | 1 |
| MEMORY | 15 | 2 | 1 |
| DECOMPOSE | 17 | 4 | 1 |
| FIXEDx4 | 16 | 2 | 0 |

- best-schedule headroom at 1x (some non-FIXED schedule solves, FIXED does not): 3 (stratum-weighted 17.3)
- recovered by FIXED at 4x: 2; **overlap with the schedule-recovered tasks: 2** (schedule-only 1, 4x-only 0)

| cell | tasks | FIXED solves | best-schedule headroom | FIXEDx4 headroom |
|---|---|---|---|---|
| cold | 8 | 0 | 1 | 0 |
| control | 8 | 3 | 0 | 0 |
| eval_L3 | 12 | 0 | 1 | 0 |
| learn_L0 | 12 | 6 | 1 | 1 |
| learn_L1 | 12 | 3 | 1 | 1 |
| learn_L2 | 12 | 2 | 0 | 0 |

**Route of visible-fit programs by schedule**

| schedule | routes |
|---|---|
| FIXED | {'bidir': 8, 'deduce': 3, 'recall': 4, 'macfac-v1': 1} |
| DEDUCE | {'deduce': 5, 'bidir': 5, 'recall': 4} |
| FORWARD | {'bidir': 10, 'deduce': 2, 'recall': 4, 'decompose-v1': 1} |
| BACKWARD | {'bidir': 9, 'deduce': 2, 'recall': 4, 'decompose-v1': 1} |
| MEMORY | {'macfac-v1': 3, 'deduce': 2, 'bidir': 6, 'recall': 4} |
| DECOMPOSE | {'conceptgraph-v1': 2, 'deduce': 2, 'bidir': 6, 'recall': 4, 'decompose-v1': 2, 'macfac-v1': 1} |
| FIXEDx4 | {'bidir': 7, 'deduce': 6, 'recall': 4, 'macfac-v1': 1} |

