# MBX-A0 / MBX-S0 diagnostics: F

LABELLED DIAGNOSTICS (spent or development material); hidden validity primary; nothing here is confirmatory.

## A0: activation headroom (240 records, 0 errors)

- verified captures: 239/240; contaminated branches: 0
- binding (shortlist > 4): 239; of these, exact-fit recall bypasses activation in 4; **binding opportunities analysed: 235**

| quantity (binding, recall excluded) | count | stratum-weighted estimate |
|---|---|---|
| ACT solves (hidden) | 30 | 106.5 |
| NONE solves | 25 | 90.8 |
| headroom vs ACT (some tested 4-set solves, ACT does not) | 8 | 47.5 |
| headroom vs NONE | 13 | 63.2 |
| SLOT-4 headroom (a replacement of ACT's fourth solves, ACT does not) | 8 | 47.5 |
| tasks where every SLOT-4 replacement loses ACT's solve | 0 | 0.0 |
| interference (NONE solves, ACT does not) | 0 | 0.0 |

**What the fourth-slot interventions changed (SLOT-4, against ACT)**

| level | replacements |
|---|---|
| changed work spent | 4198/4315 |
| changed the found program (visible) | 59/4315 |
| replacement memory participated in the program (direct or transitive) | 5/4315 |
| changed hidden validity | 12/4315 (beneficial 12, harmful 0) |

- ACT route: {'bidir': 23, 'None': 200, 'deduce': 12}; ACT exhausted its allowance on 195/235
- visible-fit rate by branch kind: ACT 35/235, ACTx4 41/235, NONE 29/235, OUTSIDE 109/738, PAIR 116/705, RANDOM 245/1880, SLOT4 649/4315
- activated memories called directly by accepted programs, by rank: {'anchor (rank 0-2)': 548, 'rank >= 4': 72, 'rank 3': 4}

**Failure taxonomy (ACT-unsolved binding tasks)**

| class | tasks |
|---|---|
| unknown (analyst: acquisition / abstraction / representation / composition / generalization) | 196 |
| ranking | 8 |
| search reach | 1 |

**Per family**

| family | binding tasks | ACT solves | SLOT-4 headroom | headroom vs ACT |
|---|---|---|---|---|
| F0 | 30 | 7 | 1 | 1 |
| F1 | 30 | 6 | 3 | 3 |
| F2 | 29 | 2 | 1 | 1 |
| F3 | 29 | 2 | 0 | 0 |
| F4 | 30 | 5 | 1 | 1 |
| F5 | 30 | 1 | 0 | 0 |
| F6 | 29 | 2 | 1 | 1 |
| F7 | 28 | 5 | 1 | 1 |

**Per cell**

| cell | binding tasks | ACT solves | SLOT-4 headroom | headroom vs ACT |
|---|---|---|---|---|
| cold | 64 | 7 | 1 | 1 |
| control | 30 | 13 | 6 | 6 |
| eval_L3_new | 46 | 0 | 0 | 0 |
| eval_L3_returning | 48 | 0 | 0 | 0 |
| learn_L12 | 47 | 10 | 1 | 1 |

**Per stream**

| stream | binding tasks | ACT solves | SLOT-4 headroom | headroom vs ACT |
|---|---|---|---|---|
| F0-F3:XYZW | 118 | 17 | 5 | 5 |
| F4-F7:XYZW | 117 | 13 | 3 | 3 |

**Feature sufficiency** (held out by stream; 235 tasks; 8 with any nonzero delta)

| ranker | beneficial recall@1 | pairwise (beneficial vs other) | overrides of ACT: beneficial / harmful / neutral |
|---|---|---|---|
| model | 0/8 | 94/228 | 0 / 0 / 217 |
| ctx (= keep ACT) | 0/8 | 115/228 | 0 / 0 / 0 |

**Against the development hypotheses (proposal §5.5; frozen only in a PREREG)**

- net SLOT-4 headroom >= 8: 8 -> yes
- headroom vs ACT >= 12: 8
- SLOT-4 headroom in >= 4 families: 6; largest family share 38%

## S0: strategy headroom (238 records, 0 errors)

- verified: 235/238; equivalence gate passed: 235/235; contaminated branches: 0

| schedule | hidden-valid solves | beneficial vs FIXED | harmful vs FIXED |
|---|---|---|---|
| FIXED | 61 | 0 | 0 |
| DEDUCE | 60 | 0 | 1 |
| FORWARD | 59 | 3 | 5 |
| BACKWARD | 58 | 0 | 3 |
| MEMORY | 60 | 1 | 2 |
| DECOMPOSE | 65 | 4 | 0 |
| FIXEDx4 | 65 | 4 | 0 |

- best-schedule headroom at 1x (some non-FIXED schedule solves, FIXED does not): 7 (stratum-weighted 28.8)
- recovered by FIXED at 4x: 4; **overlap with the schedule-recovered tasks: 3** (schedule-only 4, 4x-only 1)

| cell | tasks | FIXED solves | best-schedule headroom | FIXEDx4 headroom |
|---|---|---|---|---|
| cold | 32 | 6 | 0 | 0 |
| control | 24 | 9 | 4 | 3 |
| eval_L3 | 39 | 1 | 0 | 0 |
| learn_L0 | 47 | 35 | 2 | 1 |
| learn_L1 | 46 | 9 | 1 | 0 |
| learn_L2 | 47 | 1 | 0 | 0 |

**Route of visible-fit programs by schedule**

| schedule | routes |
|---|---|
| FIXED | {'deduce': 23, 'bidir': 23, 'recall': 20, 'macfac-v1': 1} |
| DEDUCE | {'deduce': 25, 'bidir': 21, 'recall': 20} |
| FORWARD | {'deduce': 20, 'bidir': 28, 'recall': 20} |
| BACKWARD | {'deduce': 20, 'bidir': 24, 'recall': 20} |
| MEMORY | {'deduce': 20, 'bidir': 24, 'recall': 20, 'macfac-v1': 2} |
| DECOMPOSE | {'deduce': 20, 'bidir': 24, 'decompose-v1': 6, 'recall': 20, 'macfac-v1': 1} |
| FIXEDx4 | {'deduce': 27, 'bidir': 25, 'decompose-v1': 1, 'recall': 20, 'macfac-v1': 1} |

