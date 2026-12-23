# MBX-A0 / MBX-S0 diagnostics: F

LABELLED DIAGNOSTICS (spent or development material); hidden validity primary; nothing here is confirmatory.

## A0: activation headroom (240 records, 0 errors)

- verified captures: 239/240; contaminated branches: 0; binding (shortlist > 4): 239

| quantity (binding tasks) | count | stratum-weighted estimate |
|---|---|---|
| ACT solves (hidden) | 33 | 242.2 |
| NONE solves | 28 | 202.2 |
| headroom vs ACT (some tested 4-set solves, ACT does not) | 8 | 41.5 |
| headroom vs NONE | 13 | 81.6 |
| SLOT-4 headroom (a replacement of ACT's fourth solves, ACT does not) | 8 | 41.5 |
| tasks where every SLOT-4 replacement loses ACT's solve | 0 | 0.0 |
| interference (NONE solves, ACT does not) | 0 | 0.0 |

- SLOT-4 paired replacements: beneficial 12, harmful 0, neutral 4383; replacements whose memory participated in the branch program (direct or transitive): 5 (participation is not causal necessity)

**Failure taxonomy (ACT-unsolved binding tasks)**

| class | tasks |
|---|---|
| unknown (analyst: acquisition / expressibility / other) | 197.0 |
| ranking | 8.0 |
| search reach | 1.0 |

**Per family**

| family | binding tasks | ACT solves | SLOT-4 headroom | headroom vs ACT |
|---|---|---|---|---|
| F0 | 30 | 7 | 1 | 1 |
| F1 | 30 | 6 | 3 | 3 |
| F2 | 30 | 3 | 1 | 1 |
| F3 | 30 | 3 | 0 | 0 |
| F4 | 30 | 5 | 1 | 1 |
| F5 | 30 | 1 | 0 | 0 |
| F6 | 29 | 2 | 1 | 1 |
| F7 | 30 | 6 | 1 | 1 |

**Per cell**

| cell | binding tasks | ACT solves | SLOT-4 headroom |
|---|---|---|---|
| cold | 64 | 7 | 1 |
| control | 32 | 15 | 6 |
| eval_L3_new | 47 | 1 | 0 |
| eval_L3_returning | 48 | 0 | 0 |
| learn_L12 | 48 | 10 | 1 |

(numpy unavailable: feature sufficiency skipped)

**Against the development hypotheses (proposal §5.5; frozen only in the PREREG)**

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

- best-schedule headroom (some non-FIXED schedule at 1x solves, FIXED does not): 7

| cell | tasks | FIXED solves | best-schedule headroom |
|---|---|---|---|
| cold | 32 | 6 | 0 |
| control | 24 | 9 | 4 |
| eval_L3 | 39 | 1 | 0 |
| learn_L0 | 47 | 35 | 2 |
| learn_L1 | 46 | 9 | 1 |
| learn_L2 | 47 | 1 | 0 |

