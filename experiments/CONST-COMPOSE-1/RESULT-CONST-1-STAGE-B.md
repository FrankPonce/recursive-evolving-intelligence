# CONST-1 Stage B result: NEGATIVE

**Labelled:** development and spent material only.
- Trajectories: CTX trajectories (LOCAL+MEM+ACT, 8 sessions, 10 reference seconds); dev = 4 rotations of S0-S3, spent
  F = F0-F3 and F4-F7. Spent F was run by the custodian.
- Setup: accounting v7, backend native2, code 0da9245. The native session's differential showed native2 = Python on
  40/40 K-SABC dev tasks.
- Runs: Verda CPU-TURIN.32V.128G (dev) and CPU-TURIN.16V.64G (F), launched by the main session at about 06:05,
  finished 06:37 / 06:40.
- Rule: LANG-2b §5.2, as adopted by const-1-proposal §6.III, applied by `stage_b_gate_const.py` (LANG-2b's own gate
  function, with CONST provenance).
- Counts: `results/stageB-v7/` (gate JSONs, cascade analysis); trajectory rows stay outside git.
- Cross-run determinism: the B0 and B1 exam totals equal LANG-2b Stage B's exactly (220 / 286 combined).

## Verdict: every K arm FAILS Stage B on development

| arm | dev exams (B0 134, B1 192) | verdict | F exams (B0 86, B1 94) | F checks |
|---|---|---|---|---|
| K-A | 156 | fail (1a, 1b, 3) | 87 | fail (1a, 1b, 3) |
| K-SB | 147 | fail (1a, 1b) | 91 | fail (1a, 1b) |
| K-SC | 144 | fail (1a, 1b) | 94 | fail (1a, 1b) |
| K-SABC | 160 | fail (1a, 1b) | 94 | fail (1a, 1b) |
| B1+K-SABC (reported interaction) | **172** | fail (1a, 1b) | **101** | 1a and 1b pass; **2b fails** (wrong generalizations +5 in F4-F7); fail |

Check key: 1a = exams arm − max(B0, B1) ≥ +3; 1b = positive in ≥ 3 families, none negative by more than 1; 2a =
controls; 2b = wrong generalizations; 3 = downstream reuse ≥ 4 in ≥ 2 families.

- **Every K arm beats B0 and none beats B1.** B1 runs the DECOMPOSE schedule on every solve. Family differences against
  the better baseline (B1) are negative in all four dev families for every arm: K-SABC −1 / −5 / −16 / −10.
- **Controls (2a) and wrong generalizations (2b) pass on dev for every arm.** CONST-1 does not over-generalize in
  trajectories, consistent with Stage A.
- **Reuse (3) passes** for K-SB, K-SC, K-SABC and B1+K-SABC, so CONST-stage programs are stored and reused.
  - K-SABC on dev: 194 const1-route solves, all hidden-valid; 141 learned programs stored expanded, 17 skipped (over
    the caps when expanded); 133 library entries derived from CONST programs; 45 later hidden-valid solves reusing them.
  - K-A has no stage, hence no CONST provenance, so it fails 3 by construction.
- **No K arm goes to confirmation.** By §5.2's rule this is not a construction-only result either, because the
  primary checks 1a and 1b fail.

## Post-hoc diagnostic (labelled post hoc; not part of any gate; hypotheses only): why B1+K-SABC < B1 on dev (172 vs 192)

- **The loss is concentrated in end-of-session controls:** 119 → 100. Eval L3 falls 15 → 12, while cold exams rise
  58 → 60.
- **The gap widens with the session index.** Controls solved per session, B1 vs B1+K-SABC:

  | session | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
  |---|---|---|---|---|---|---|---|---|
  | B1 | 16 | 16 | 16 | 13 | 16 | 14 | 14 | 14 |
  | B1+K-SABC | 15 | 15 | 14 | 11 | 14 | 10 | 10 | 11 |

- **At the same time the arm learns more:**
  - learning solves, hidden-valid: 475 vs 429;
  - library growth: 48.0 vs 42.5 entries per stream by session 7, of which 133 entries in total come from CONST programs.
- **Of the 28 per-task exam losses:**
  - B1 found 15 with decompose-v1, 7 with conceptgraph-v1 and 4 with bidir, at a median 82 % of the allowance;
  - in 26 of them B1+K-SABC found nothing; only 2 were wrong fits;
  - only 3 of B1's winning solves had used more than 95 % of the allowance;
  - only 1 loss happens in session 0, before any learning difference exists.
- **Reading.** A pure budget split (the stage's 5 % share taken from REI-best) explains at most a few losses. The pattern
  (losses grow with acquired knowledge, fall on the end-of-session controls, and coincide with a larger library) fits
  **interference from acquired knowledge**.
  - CONST-stage programs and the library abstractions derived from them enlarge REI's vocabulary. That widens the
    operator tables REI-best's enumerators search, and changes recall and activation, and so displaces the
    decompose-v1 / conceptgraph-v1 solutions B1 reaches late in the allowance.
  - Not tested:
    - Is it the library entries themselves? A branch that drops CONST-derived entries at exam time.
    - Is it vocabulary breadth? Matched-size random entries.
    - Is it the order of programs in memory? Recall statistics.
  - A sharper version would rerun captured end-of-session states with and without CONST-derived library entries (the
    `rei/intervene` harness).
- The same mechanism may explain K-SABC (no B1) losing 16 and 10 in families S2 and S3 against B1. F shows a milder
  version: B1+K-SABC +7 over B1, but wrong generalizations +5 in one stream.

## What this means

- CONST-1's construction effect is real and clean: Stage A +16 over B0 at fewer wrong fits; Stage B, 194 of 194
  CONST-route solves hidden-valid, stored and reused.
- In trajectories, however, it does not beat the strongest fixed schedule, and on top of that schedule it costs
  capability on dev. The likely, untested, reason is what its acquired knowledge does to later search.
- Any successor would need to address acquisition and interference, for example admission of CONST-derived abstractions
  or keeping them out of the enumerators' tables. It would need its own preregistration. That overlaps with MBX's open
  question on the activated-memory consolidation gap, and with the admission work (rei/admission.py).
