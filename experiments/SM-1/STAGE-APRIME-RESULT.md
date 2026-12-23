# SM-1 Stage A′ RESULT: M2s FAILS; B1+M2r additive by the reading rule (development)

**Rule:** `docs/research/sm-1-prereg.md` section 10, committed before the run (`9ab0f60`).

**Run** (custodian, Verda):
- AMD EPYC 9655; Python 3.12.3 reference backend; v7; 10 reference seconds;
- SM dev v2 (55 tasks): 7 arms;
- 592-task integer-list regression: 7 arms.

**Verification here:** `gate_aprime.py` rerun on the delivered rows is identical to the custodian's
`gate_aprime.json` (`results/stageAprime/`).

**Integrity:**
- 0 errors, 0 state changes, 0 over-allowance accepts;
- B0, B1 and M2 on SM dev, and B0 on the 592, are identical to Stage A row for row, across a separate run on another
  machine.

| arm | SM dev all / learn / predict (identified) | 592 regression hidden-valid / wrong fits | median work, 592 (reference s) |
|---|---|---|---|
| B0 | 4 / 4 / 0 (0) | 114 / 7 | 9.71 |
| B1 (= the new default, statically) | 5 / 4 / 1 (1) | 126 / 7 | 7.39 |
| I1 | | **129** / 7 | 9.69 |
| M2 (Stage A) | 13 / 8 / 5 (4) | 129 / 7 (Stage A) | |
| M2s (SM hypotheses only) | 12 / 8 / 4 (3) | 114 / 7 | 9.71 |
| B1r (deduce share restored to 0.2, from decompose) | 4 / 4 / 0 (0) | 125 / 7 | 8.05 |
| **B1+M2r** | **13 / 8 / 5 (4)** | **137** / 7 | 8.04 |
| B1+M2sr | 12 / 8 / 4 (3) | 125 / 7 | 8.05 |

## Gates and readings

- **M2s fails Stage A′.**
  - learn: +4, all from SM programs (pass);
  - predict: +3 overall but **+2 on the identified tasks** (below +3; fail);
  - wrong fits 0, regression 114 = B0, integrity clean.
  - M2s is dropped. I1's window hypothesis contributes the one identified predict solve M2s lacks (random3x2s11-O).
- **I1's exact static number on the 592 is 129 (+15 over B0)**, as Stage A's construction argument predicted.
- **Tuning reading, B1+M2r:** SM dev +8 over max(B1, B1r) (13 vs 5); 592 regression +11 (137 vs 126); wrong fits
  unchanged. Additive by the rule.
  - On the integer-list tasks the +11 comes from I1's hypotheses: B1+M2sr, without I1, is 125, and B1r alone is 125.
  - On SM dev, the SM hypotheses add the gain: B1+M2sr is 12.
- **B1r alone: −1 on SM dev and −1 on the 592.** Restoring deduce's share pays only when induction uses it.
- As the prereg states, a tuning reading adopts nothing by itself. The main session's decision to use B1+M2r for
  Stage B is a new design choice, to be frozen in Stage B's own preregistration.
