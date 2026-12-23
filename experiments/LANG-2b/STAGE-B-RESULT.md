# LANG-2b Stage B: trajectories (2026-12-20; LABELLED DIAGNOSTIC; development and spent F) — FAIL

**Rule:** `docs/research/lang-2b-prereg.md` (frozen 08db703), §3.2 and §5.2.
**Run:**
- custodian, Verda, from 17ad059: accounting v7, rates rome-7b12-2, native2;
- development rotations S0-S3: XYZW, ZWXY, YZWX, WXYZ (4 streams × 8 sessions) and spent F (F0-F3 and F4-F7 XYZW,
  2 × 8);
- arms B0 (FIXED), B1 (DECOMPOSE on every solve), B2X2 / B2X4 (extra compute; diagnostic only), I1 (body induction on
  every solve);
- all streams completed (job exit 0).

**Gate:** `stage_b_gate.py` from the branch tip. Output `D:\Repos\rei-build\lang2bB\gate_B_I1.json`, verified here.

## Result: FAIL

**Exam hidden-valid solves** (cold, eval L3, controls; summed over the 6 streams):
- B0: 220
- **B1: 286**
- I1: 256
- B2X2: 314 (diagnostic)
- B2X4: 359 (diagnostic)

| §5.2 check | result |
|---|---|
| 1a. I1 − max(B0, B1) ≥ +3 | **false**: 256 − 286 = −30 |
| 1b. positive in ≥ 3 families, none below by more than 1 | **false**: S1 +3, F3 +4, F1 +2; but S3 −11, S2 −15, F7 −6, F4 −4, F2 −2 |
| 2a. controls not lower than B0 by more than 1 per stream | **false**: F0-F3 −2, F4-F7 −4 (development streams 0) |
| 2b. wrong generalizations not higher by more than 1 per stream | true (I1 lower or equal in every stream) |
| 3. reuse of induced knowledge (≥ 4 solves, ≥ 2 families) | true: 97 induced hidden-valid solves; 96 later hidden-valid solves reuse induced knowledge, in all 12 families |

Family differences against the better of B0 and B1: S1 +3, F3 +4, F1 +2, F0 0, F5 0, S0 −1, F6 −1, F2 −2, F4 −4,
F7 −6, S3 −11, S2 −15.

**Caveats** (recorded, as agreed): the four development streams are rotations of the same four families. They add no
family diversity, and they are not independent samples.

## Reading (plain)

- **LANG-2b fails Stage B.** At equal work, the strongest fixed schedule (DECOMPOSE on every solve, B1) beats body
  induction on exams by 30. I1 also loses controls on both spent-F streams.
- **What I1 does do (descriptive, not a claim):**
  - It beats the incumbent B0 by +36 exams.
  - Its induced programs are acquired and reused heavily: 96 later reusing solves, all families. Construction does
    produce reusable knowledge, the prereg's mechanism question.
  - It has the most hidden-valid *learning* solves of the equal-work arms (development 448 vs B1 429 vs B0 400; F 199
    vs 178 vs 176), while B1 wins on exams.
- **Extra compute dominates both** (B2X4 359, at about 4× the units). That is diagnostic only, never a comparison
  baseline.
- **Diagnostic only, not claimed:** induction acts inside deduce, DECOMPOSE on REI-best's schedule, so the two may
  combine. Testing I1 + B1 would need its own preregistration with B1 as the baseline.
- Stage A's narrow concept-level pass (4/13) did not translate into trajectory-level capability against the strongest
  fixed schedule.
