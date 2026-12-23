# CURRICULUM-1 phase 2: preregistration

**FROZEN.** Approved as drafted by Astra and the owner (2026-12-20, relayed by the main session); freeze record in §7.
Tooling: `experiments/CURRICULUM-1/` at **9e806dc** (run.py with C4 / C5, analyze_phase2.py,
verda_curriculum1_phase2.sh, tests/test_curriculum1.py). Label: **development** (the same 16 spent dev families as
phase 1).

**Trigger.** Phase 1 (RESULT.md) found the order-insensitivity criterion violated by frozen R1 clause (a): C1 − C0 = −21
and C3 − C0 = −24, both beyond max(6, RS = 20). Phase 1 found **no order better than easy-to-hard (C0)**. Phase 2
therefore asks a narrower question: **can an adaptive selection policy beat the strong C0 baseline at equal compute?**

## 1. Arms

Everything not stated here is as in phase 1's PREREG (material, split, B-frozen and B-online, controls, consolidation
every 11 attempts, v7, native3, 10 reference s per task, W_L, integrity, determinism pairs).

| arm | learning phase |
|---|---|
| **C0** | re-run at the phase-2 freeze commit; its rows must equal phase 1's C0 row for row (integrity, §4) |
| **C0R** | as phase 1 (the plain-retry comparator for C5) |
| **C4** adaptive by learning progress | see §1.1 |
| **C5** hard first, then targeted prerequisites | see §1.2 |

### 1.1 C4: adaptive by learning progress

- **Regions:** the three curriculum levels of the learning set (L0, L1, L2-even), the labels C0 also uses. Within a
  region, tasks are taken in file order.
- **Start:** one task from each region, in the order L0, L1, L2.
- **Then, at every decision:** the learning progress of a region is |mean solved over its last 4 attempts − mean over
  the 4 before|.
  - An empty window counts as 0; with fewer than 8 attempts, the available attempts are split into the latest 4 and the
    rest.
  - Pick the non-empty region with the largest progress; ties go to the lower level.
  - **Exploration:** with probability ε = 0.2, pick instead a uniformly random non-empty region. The draws come from
    `random.Random(sha256(family name))`, one draw per decision.
- **End:** when every learning task has been attempted once, or W_L is spent (the remaining tasks are recorded as
  unattempted).
- **Charging:** each decision charges `structural` units: one per region evaluated. They are charged inside W_L.
- **Allowances:** each attempt runs at min(10 s, leftover W_L). Leftover W_L is W_L minus every learning-phase unit,
  consolidation included, as C0R's retry pass computes it (phase 1).

### 1.2 C5: hard first, then targeted prerequisites

- **Order:** the L2-even tasks in file order. After each L2 task that fails:
  1. **Select** up to 3 unattempted L0/L1 tasks most similar to it by visible-output similarity: mean over
     i < min(cases) of `semantic_memory.similarity(candidate output_i, failed output_i)`, the same measure
     `rei/context.py` ranks recall with. Ties go by file order.
  2. **Attempt** those tasks, learning on.
  3. **Retry** the failed L2 task once, at min(10 s, leftover W_L), if leftover W_L > 0.
- **End:** the remaining L0/L1 tasks in C0 order, while W_L lasts.
- **Charging:** each similarity evaluation (one pair of outputs) charges `retrieval` units explicitly. work's clock
  shim charges retrieval only for reads in rei.context, so this is new code. The charges count against W_L.
- C5 selects existing tasks and never generates sub-goals (which would repeat M4A).
- The teacher-labelled oracle variant is **not run**: it needs the author files, which were not staged in phase 1.

## 2. Metrics

- **Primary:** B-online hidden-valid, family level, as in phase 1.
- **Secondary:**
  - B-frozen;
  - B's second half;
  - work units per B solve;
  - selection work (structural and retrieval units);
  - retries and their fits;
  - unattempted tasks;
  - library size;
  - controls;
  - wrong generalizations.
- **Descriptive:**
  - the learning-phase order each policy produced, as counts per region per decile of attempts;
  - C4's exploration count;
  - C5's prerequisite selections and how many of them fit.

## 3. Decision rules: adoption of C4 or C5 over C0

C4 and C5 are the two primaries. Holm correction: the smaller p must be ≤ **0.025** and the other ≤ **0.05**. An arm X is
adopted only if all of the following hold.

1. X − C0 on B-online ≥ **+10**, and the family-level exact paired permutation p meets its Holm level.
2. X − max(phase-1 C2a, C2b, C2c) ≥ **+6**. The phase-1 values are 94, 88, 108, so the bar is X ≥ 114. They were fixed
   before this draft.
3. For C5 only: C5 − C0R ≥ **+6**. It must beat plain retrying.
4. X − C0 ≥ 0 in at least **9 of 16** families, with at most **3** families at −2 or worse.
5. The decision holds in every leave-one-family-out analysis.
6. Controls: X − C0 ≥ **−3**.
7. Every integrity count is 0, including C0's row-for-row identity with phase 1.

Ties and failed or incomplete runs are treated as in phase 1 §6.1.

- **If neither arm is adopted:** curriculum ordering is closed for this development setting. Easy-to-hard stays REI's
  learning order, and work moves to acquisition and representation.
- **Even if one is adopted:** a general claim still requires the ≥ 20-random-order follow-up of phase 1 §6.3, on other
  material.

## 4. Integrity (all must be 0)

- Phase 1's integrity counts.
- **C0 identity:** the phase-2 C0 reproduces phase 1's C0 row for row (fit, hidden-valid, route, units) on every family.
  If it does not, the code change has altered the incumbent and the run is invalid.
- Selection work stays inside W_L, allowing only the last attempt's v7 crossing charge.

## 5. Cost

**80 streams:** C0, C0R, C4 and C5 × 16 families (64), plus 16 C4 determinism replicates. At about 114 tasks each on
one CPU.16V.64G with 8 workers: about 12-30 min, **about $0.10-0.25**, smoke first.

The command, at the freeze commit:
`bash experiments/CURRICULUM-1/verda_curriculum1_phase2.sh`
- It needs `data/dev/<NAME>-io.json` (the phase-1 staging; hashes as in PREREG.md §11) and
  `data/cur1-phase1/streams.jsonl` (phase 1's output).
- `analyze_phase2.py PHASE2_DIR PHASE1_DIR` evaluates §3.

## 6. Tooling checks done (no real run)

- `tests/test_curriculum1.py` (6 OK):
  - C4's progress and choice (ties, the exploration from one draw, empty regions);
  - per-family determinism of the ε draws;
  - C5's similarity ordering;
  - the split, the orders and the family statistics.
- Local smoke (2 workers, staged P0/P1, 1 s, smoke cut): a phase-1-style run (C0, C2a-c), then phase 2 (C0, C0R, C4,
  C5 + C4 replicates).
  - Integrity all zero; C4 determinism pairs identical.
  - C0 identical to the phase-1 configuration's C0 row for row.
  - analyze_phase2.py computes every criterion.

## 7. Freeze record

- **Approved by:** Astra and the owner (approved as drafted; relayed by the main session).
- **Date:** 2026-12-20.
- **Freeze commit:** the commit that adds this record. Tooling at 9e806dc.
- **Material:** the phase-1 staging; hashes as in PREREG.md §11. `verda_curriculum1_phase2.sh` re-records them before
  running.
- **Configuration:** pinned as phase 1 (PREREG.md §4).
