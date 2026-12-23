# ABSTRACT-0: offline headroom check before ABSTRACT-1 (go rule, committed before any number)

**Status:** the go rule below was committed on 2026-12-20, before the analysis ran. It is an offline analysis of
existing development artifacts only, in the FAIL-0 style.
- No new mechanism is adopted. The ABSTRACT-1 prototype (`claude/abstract-1` 9db6a3f) is used only as an analysis
  library: anti-unification, signatures, hole instantiation.
- No Verda job is needed.

## Questions

1. **Shared skeletons.** How many solved programs anti-unify into a shared skeleton with at least 1 hole, within a
   family vs across families? Count the distinct schemas, their sizes, and how many programs each covers.
2. **Reachable failures.** Of the development tasks REI failed, how many have a visible-case signature matching a
   schema's, and would be solved by instantiating that schema's holes within a budget?
   - Upper bound: observed fillers, data-derived constants, structural steps, and one `induce.synthesize` call per
     body hole.
   - Counted when an actual executable instance is verified on the visible cases (Astra's definition). Hidden validity
     is reported separately.
   - No leakage: a schema counts for task t only if it covers at least 2 source programs from tasks other than t, and
     fillers from t itself are excluded.
   - Reported within-family and cross-family (sources from other families only).
3. **Signature precision.** Are signatures discriminative, or generic? Precision = the fraction of retrieved (task,
   schema) pairs whose instantiation fits the visible cases.
4. **Overlap with induce.** How much is already covered by LANG-2b induce's hypotheses? A reachable task that deduce
   with I1 induction already solves, within the same kind of budget, adds nothing.

## Go rule (fixed before the numbers)

**Proceed to ABSTRACT-1 only if both hold:**
- (2) gives **at least 10 failed development tasks** that are reachable via schemas (verified on the visible cases)
  and **not already covered by induce** (question 4);
- signature **precision is at least 0.3** (question 3).

Otherwise, stop and report no headroom.

**Definitions fixed now:**
- **Failed task:** a development task (dev9 S0A-S3B, 592 tasks) that B1 (DECOMPOSE, the stand-in for the new default)
  did not solve hidden-valid in the 592-task static screen (CONST-1 Stage A, `results/stageA-v6`).
- **Reachable:** within at most 6 retrieved schemas × 48 instances each.
- **Covered by induce:** deduce with LANG-2b's I1 installed finds a visible fit at the same wall budget.

**Amendment (2026-12-20, before any number, after Astra's directive):** reachability means actual executable
candidates verified on the visible cases; hidden outcomes are reported separately. The draft had required hidden
validity for the count. If the rule fails, only archive mining stops; TRANSFER-0 continues.
- **Primary count:** within-family and cross-family together (any non-leaking source). The cross-family share is
  reported separately as the transfer-relevant part.
