# LANG-2b preregistration: higher-order body induction (development implementation and screening)

**Status: frozen 2026-12-20, before any implementation result exists.**

- **Approval.** Astra approved LANG-2b as the primary research direction for preregistered development implementation
  and screening. The condition, that CLASSIFY-V supports construction, is met: at least 9 of the 29 untouched F
  concepts are kernel-verified expressible (`experiments/MBX-A0-S0-diagnostics/ACQUIRE-1-EVIDENCE.md` section 5e).
- **Material:** development material and spent F only. The 18 sealed families stay untouched, and nothing changes the
  living lineage.
- **This document is the frozen rule.** Changes after any result has been examined are recorded as deviations, with
  the reason, and never replace the rule silently.

## 1. Question

Can REI **construct** the higher-order programs it can already express but does not find? REI's language already has
the operators: windows, index-aware maps and filters, conditionals, scans. The question is whether better construction
yields **reusable knowledge that improves later solving**. Immediate solve rate on presented concepts is an
intermediate measure; downstream reuse and later capability are the point.

## 2. Arms

All arms run the same REI (LOCAL+MEM+ACT, native2 backend, the current deterministic accounting, recorded per run) at
the **same per-task allowance**. Only the arm switch differs.

| arm | what |
|---|---|
| **B0** | incumbent REI, unchanged |
| **B1** | the strongest fixed schedule from development S0 (DECOMPOSE), unchanged otherwise |
| **B2** | B0 with extra compute (2× and 4× allowance). A diagnostic, reported separately, never a comparison baseline |
| **I1** | B0 + body induction for maps and windows (`h_map`, `e_mapw`, with windows trimmed at either end) |
| **I2** | I1 + index-aware maps and filters (`e_mapi`, `e_filteri`) and element filters (`h_filter`, `e_filterw`) |
| **I3** | I2 + bounded structural composition (prefix and suffix steps around the induced core, beyond deduce's chain) |
| **I4** | I3 + compatible learned abstractions offered to the body synthesizer as operators |

**The induction arms (I1-I4):**
- They are switches on one reference implementation (`rei/induce.py`). With the switch off, REI is byte-identical:
  rows, per-solve records, logical counters and state fingerprints.
- They add no new primitive, no family template and nothing derived from reference material.
- Hypotheses come from observable properties of the visible cases only, such as output length = input length, or
  input length − 1.
- Induced programs are ordinary REI programs: verified on the visible cases, then routed through ordinary acquisition
  (`learn`, consolidation).
- All induction work is charged under the same accounting as the rest of REI.

## 3. Staging (an arm runs at full scale only after the previous one works)

1. **Stage A, concept presentation.**
   - Setup: the CPS-FULL protocol at 1× (and 4×, diagnostic), from same-family captured states, on the target and
     control sets (§4).
   - Arms: B0, B1, then the induction arms one at a time.
   - An induction arm proceeds to Stage B only if it passes the Stage A gate (§5.1).
2. **Stage B, trajectories.**
   - Setup: full CTX trajectories on development streams (4 streams × 8 sessions) and spent-F streams (2 × 8), with
     the arm switch on for the whole trajectory.
   - Arms: B0, B1, B2 (diagnostic), and each induction arm that passed Stage A.
3. **The next induction level** (I2 after I1, and so on) is implemented only after the previous level's Stage A
   result is recorded.
   - If Stage A fails, the next level may still be tried once, with the failure documented, because the levels target
     different constructs.
   - Two consecutive Stage A failures stop LANG-2b.

## 4. Target and control sets (fixed before implementation)

- **Target set T:** concepts that REI never held, that neither CPS nor CPS-FULL reached, and that CLASSIFY-V
  verified hidden-valid with a kernel program.
  - **T_F (spent F):** the CLASSIFY-V hidden-valid set among the 29 untouched F concepts, after the re-verification
    with REI-best's operators: at least 9.
  - **T_DEV:** the same procedure on development concepts. Requires a custodian CLASSIFY + CLASSIFY-V run on
    development, before any Stage A result.
  - T = T_F ∪ T_DEV. **Sample rule: |T| ≥ 10, otherwise the Stage A verdict is "inconclusive".**
- **Control set C:** every audited concept that B0 solves hidden-valid at 1× in Stage A. Used to detect losses.
- **Category of a concept:** its CLASSIFY primary label (custodian-side; counts only). The family comes from the audit.

## 5. Gates (Astra's provisional gates, made operational)

### 5.1 Stage A gate (per induction arm, at 1×, against B0 and against B1)

1. **Recovery:** the arm solves hidden-valid ≥ 30 % of T (and |T| ≥ 10).
2. **Spread:** the recovered targets cover ≥ 3 distinct families, or ≥ 3 distinct CLASSIFY categories.
3. **Net gain at equal work:** (targets recovered − control losses) > 0 against B0 and against B1.
4. **No substantial regression:** losses on C ≤ max(1, 5 % of |C|). Wrong visible fits (visible-fit, hidden-wrong
   programs) over all presentation tasks rise by ≤ 2 against B0.
5. **Integrity:** §6 passes.

Insufficient sample (|T| < 10) means **inconclusive**, not pass.

### 5.2 Stage B gate (per induction arm that passed Stage A)

1. **Net gain against the strongest equal-work baseline:**
   - Measure: hidden-valid exam solves (cold starts, eval L3 returning and new, controls), summed over streams.
   - Rule: arm − max(B0, B1) ≥ +3.
   - Families: positive in ≥ 3 families, with no family negative by more than 1.
2. **No substantial regression:** controls not lower than B0 by more than 1 per stream; wrong generalizations
   (visible-fit, hidden-wrong exam programs) not higher than B0 by more than 1 per stream.
3. **Downstream reuse before any acquisition claim:**
   - Required: programs produced by induction, stored by ordinary acquisition and then called by later hidden-valid
     solves (direct, transitive or memory reuse), ≥ 4 in total across streams, in ≥ 2 families.
   - Without this, an immediate-solve gain is reported as construction only, not acquisition.
4. **Integrity:** §6 passes.

**Verdicts:** pass, fail, or inconclusive. Inconclusive means fewer than 4 development streams completed, or a Stage A
inconclusive carried forward.

## 6. Integrity (every stage)

- **Switch-off identity:** with the switch off, a development trajectory is byte-identical to B0 at the same commit
  (rows, per-solve records, logical counters, fingerprints).
- **Determinism:** each induction arm repeated in a fresh process gives identical rows, records and fingerprints, as
  in Gate 0.
- **Checkpoint restore:** a session restored from a checkpoint reproduces the uninterrupted run.
- **Accounting:**
  - all induction work is charged (enumerator-equivalent counters and kernel executions);
  - overshoot stays bounded by one charge event or batch;
  - the acceptance guard holds;
  - every arm runs under the same accounting and rates versions (v7 when landed).
- **Contamination:** no Stage A branch leaks state or operators (`intervene` contamination check).
- **Custody:** nothing derived from reference material enters any arm. Analyst-side measures are custodian-run and
  return counts only.

## 7. Measurements (all arms; by operator category and family)

**Construction.**
- Newly solved single-concept tasks; lost tasks.
- Hidden generalization rate; wrong visible fits.
- Induced program sizes; skeleton operator counts.
- Work on successful vs unsuccessful induction attempts (charged units per attempt and outcome).

**Acquisition and reuse (Stage B).**
- Newly acquired concepts (analyst-side behavioral matching, as `acquirability.py`).
- Later reuse (direct, transitive, memory), split by hidden validity.
- Recursive abstraction depth (library entries built on induced programs).

**Capability (Stage B).** Downstream L2 / L3, cold starts, controls, per stream and family.

**Cost.** Charged units, peak and retained memory (tracemalloc peak and store size), wall clock (reported, never
gating).

**The main question is answered by Stage B's reuse and downstream measures.** Stage A's solve rates are intermediate.

## 8. Interfaces kept open (not part of the tested claim)

- **Body synthesizer vocabulary:** an explicit operator list, so I4 can add acquired number → number abstractions
  without changing the search.
- **Hypothesis generation** returns an ordered list of structural hypotheses with observable features. The ordering is
  a pluggable function, so it could later be learned as strategic knowledge (Astra's note on MBX). That is not tested
  here.

## 9. What is reported regardless of outcome

- Every arm's Stage A table, including failures.
- The B2 diagnostic: extra compute vs construction.
- Every deviation from this document.
- Any integrity failure, with its cause.
