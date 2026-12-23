# COMPOSE-1b Stage B preregistration DRAFT: trajectories against the strongest fixed schedule

**Status:** DRAFT, for the decisions list. Written 2026-12-20, after the COMPOSE-1b static PASS on spent F
(`experiments/CONST-COMPOSE-1/RESULT-COMPOSE-1b.md`) and before any COMPOSE-1b trajectory. It freezes on approval;
later changes are recorded as deviations.
- Material: development streams and spent F only; the sealed families stay untouched; nothing changes the living lineage.
- No adoption claim follows from the static pass. Two static passes, LANG-2b I1 and CONST-1, failed their Stage B
  against B1 tonight.

## 1. Question

Does COMPOSE-1b (two-branch composition with indexed complement lookup, certified witnesses and partial-constraint
lookup) raise hidden-valid exam solves in full learning trajectories above the stronger of the incumbent (B0) and
DECOMPOSE (B1)? And is the knowledge it constructs reused without harming later search?

## 2. Arms (same REI, same allowance, same trajectory protocol as LANG-2b and CONST-1 Stage B)

| arm | what | role |
|---|---|---|
| FIXED (B0) | incumbent | baseline |
| B1 | DECOMPOSE on every solve | strongest fixed schedule, baseline |
| **P-1b** | COMPOSE-1b on every solve (`compose1.installed(S, witness, partial)`; base-language programs) | **the mechanism** |
| P-SW | COMPOSE-1 + witness, without partial lookup | attribution, reported |
| B1+P-1b | P-1b on DECOMPOSE | interaction, reported |
| P-1b-NL | P-1b, but COMPOSE-route programs are kept out of library consolidation (still stored as memories) | **pre-specified interference diagnostic, reported only** (motivated by CONST-1 Stage B's post-hoc reading) |

## 3. Material and protocol

- **Development:** S0-S3, 4 cyclic rotations (XYZW, ZWXY, YZWX, WXYZ) × 8 sessions.
- **Spent F:** F0-F3:XYZW and F4-F7:XYZW × 8 sessions, custodian-run.
- **Protocol:** CTX trajectories (LOCAL+MEM+ACT), 10 reference seconds, accounting v7.
- **Backend:** native2 for REI's stages. The COMPOSE stage runs in Python (its pool uses `search.Enumerator`; its
  programs use `e_mapi`). A native2-vs-Python differential on P-1b dev tasks (as for CONST-1, 40 tasks, 0 mismatches)
  is required before launch; otherwise Python for all arms.
- **Runner:** MBX's `cascade.py`, with P arms added additively, as the K arms were.
  - Proof: FIXED rows identical before and after the edit.
  - Provenance per solve: compose1 route, `how` (forward, prefix, suffix, complement, partial, partial-self, witness),
    and later reuse of COMPOSE-derived memories and library entries.

## 4. Gates (LANG-2b §5.2's rules, as for CONST-1 Stage B; dev decides, F reported unless both pass)

For P-1b, on the 4 development streams:
1. **1a:** exams (cold starts, eval L3, controls; hidden-valid) arm − max(B0, B1) ≥ +3.
2. **1b:** positive in ≥ 3 families, none negative by more than 1 (vs the better baseline).
3. **2a:** controls not lower than B0 by more than 1 per stream.
4. **2b:** wrong generalizations not higher than B0 by more than 1 per stream.
5. **3:** downstream reuse: ≥ 4 hidden-valid solves reusing COMPOSE-derived knowledge, in ≥ 2 families, before any
   acquisition claim.

**Verdicts:**
- **Pass:** all of 1a-3.
- **Construction only:** 1a-2b pass, 3 fails.
- **Fail.**
- **Inconclusive:** fewer than 4 development streams completed, or an integrity failure (switch-off identity, FIXED rows
  unchanged by the harness edit, determinism replicate of one P-1b stream, zero overshoot beyond one charge,
  contamination).

F is reported with the same checks. A dev pass with an F failure is recorded as "dev only" and goes to confirmation on
fresh sealed material only after Astra's review.

## 5. Pre-specified diagnostics (reported, never gating)

These are fixed now, so a CONST-1-style reading is not post hoc:
- **Controls per session, by arm:** does any gap to B1 widen with the session index?
- **Library and store growth per stream and session:** total entries; entries derived from COMPOSE programs.
- **Interference contrast P-1b vs P-1b-NL:** if P-1b-NL ≥ P-1b on exams while learning solves are equal, acquired
  COMPOSE abstractions harm later search.
- **Per-task exam losses against B1:** B1's route and its fraction of the allowance used. The share above 95 % bounds
  the budget-split explanation.
- **Exams by level** (cold L1-L3, eval L3, controls). The static gains were on L0 and control tasks, and B1 led on
  L2, L3 and controls.
- **Partial-lookup work per solve and the worst-case ratio;** memory per arm with arms in separate processes, so peak
  RSS is per arm.

## 6. Implementation needed before launch (const-compose session)

- P arms in `cascade.py`: P-1b, P-SW, B1+P-1b, P-1b-NL.
  - P-1b-NL excludes COMPOSE-route programs from `Rei.consolidate`'s candidate set. It is a recorded switch on
    `rei/compose1.py` with default off; the other arms are unchanged.
- The FIXED before/after proof, a local smoke (2 workers), the LF Verda script and a gate wrapper (as
  `stage_b_gate_const.py`).
- Native differential by the native session.

## 7. Decisions for the list

1. Approve this design, or reduce it to FIXED, B1 and P-1b only (P-SW, B1+P-1b and P-1b-NL are cheap but optional).
2. Is P-1b-NL wanted as a pre-specified diagnostic? Recommended, given CONST-1.
