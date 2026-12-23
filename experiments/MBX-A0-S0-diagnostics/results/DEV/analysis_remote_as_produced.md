# MBX-A0 / MBX-S0 diagnostics: DEV

LABELLED DIAGNOSTICS (spent or development material); hidden validity primary; nothing here is confirmatory.

## A0: activation headroom (60 records, 0 errors)

- verified captures: 60/60; contaminated branches: 0; binding (shortlist > 4): 60

| quantity (binding tasks) | count | stratum-weighted estimate |
|---|---|---|
| ACT solves (hidden) | 8 | 132.1 |
| NONE solves | 6 | 95.8 |
| headroom vs ACT (some tested 4-set solves, ACT does not) | 0 | 0.0 |
| headroom vs NONE | 2 | 36.2 |
| SLOT-4 headroom (a replacement of ACT's fourth solves, ACT does not) | 0 | 0.0 |
| tasks where every SLOT-4 replacement loses ACT's solve | 0 | 0.0 |
| interference (NONE solves, ACT does not) | 0 | 0.0 |

- SLOT-4 paired replacements: beneficial 0, harmful 0, neutral 1182; replacements whose memory participated in the branch program (direct or transitive): 1 (participation is not causal necessity)

**Failure taxonomy (ACT-unsolved binding tasks)**

| class | tasks |
|---|---|
| unknown (analyst: acquisition / expressibility / other) | 50.0 |
| search reach | 2.0 |

**Per family**

| family | binding tasks | ACT solves | SLOT-4 headroom | headroom vs ACT |
|---|---|---|---|---|
| S0 | 15 | 3 | 0 | 0 |
| S1 | 15 | 1 | 0 | 0 |
| S2 | 15 | 2 | 0 | 0 |
| S3 | 15 | 2 | 0 | 0 |

**Per cell**

| cell | binding tasks | ACT solves | SLOT-4 headroom |
|---|---|---|---|
| cold | 16 | 2 | 0 |
| control | 8 | 3 | 0 |
| eval_L3_new | 12 | 0 | 0 |
| eval_L3_returning | 12 | 0 | 0 |
| learn_L12 | 12 | 3 | 0 |

(numpy unavailable: feature sufficiency skipped)

**Against the development hypotheses (proposal §5.5; frozen only in the PREREG)**

- net SLOT-4 headroom >= 8: 0 -> no
- headroom vs ACT >= 12: 0
- no SLOT-4 headroom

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

- best-schedule headroom (some non-FIXED schedule at 1x solves, FIXED does not): 4

| cell | tasks | FIXED solves | best-schedule headroom |
|---|---|---|---|
| cold | 8 | 0 | 1 |
| control | 8 | 3 | 0 |
| eval_L3 | 12 | 0 | 1 |
| learn_L0 | 12 | 6 | 1 |
| learn_L1 | 12 | 3 | 1 |
| learn_L2 | 12 | 2 | 0 |

