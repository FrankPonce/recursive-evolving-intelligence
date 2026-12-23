# CTX-2: fresh contextual-memory experiment, proposal (DRAFT, 2026-12-19)

**Status:** draft for the advisor and owner. The intervention arm is finalized only after MBX-A0 produces diagnostic
evidence; the replication track below can be frozen earlier. Nothing here has been run on fresh material.

Approved scope (advisor, 2026-12-19):
- draft now;
- keep a clean replication of the original contextual-activation hypothesis under corrected accounting;
- compare any new mechanism directly with historical ACT;
- confirm on fresh, independently authored, sealed families;
- freeze everything before outcomes are accessible;
- do not weaken CTX-1b's verdict.

## 1. Where CTX-1b leaves us

CTX-1b (frozen `d9e8a5d`; `experiments/CTX-1b-context/RESULT.md`, erratum, `DIAGNOSIS.md`) is a **negative adoption
result**. Rule 1 failed with 4 of 8 families positive (5 required), and integrity failed: 4/40 determinism pairs
differed in budget counters, and there were 90 allowance overshoots.

Descriptively, relevance-based activation (ACT) was the only intervention that changed outcomes:
- 13.25 vs 9.25 L1-L3 per stream;
- returning +13, 7 wins / 0 losses; new contexts +3;
- P − RAND +11 on returning blocks (RAND had LOCAL's aggregate mean but different per-stream outcomes).

The integrity failures are diagnosed and fixed in accounting v6:
- the determinism differences came from process-level cache builds charged inside tasks;
- v6 makes those builds uncharged, uses integer units, adds an acceptance guard and keeps per-solve records;
- Gate 0 checks the fix across all arms.

## 2. Family heterogeneity: descriptive evidence (spent F material; diagnostic only, not tuning)

Fits on L1-L3 tasks over all phases (primary replicate), split by whether the program calls an activated memory.
Each cell gives the fits, with the hidden-valid ones in parentheses.

| family | LOCAL | ACT: with activated memory | ACT: without | RAND: with activated memory | pattern (hypothesis) |
|---|---|---|---|---|---|
| F0 | 22 (16) | 15 (11) | 9 (7) | 3 (2) | **substitution with interference:** activated routes replace base routes, net +2 |
| F1 | 6 (6) | 17 (16) | 6 (6) | 2 (2) | **clean gain:** activated memories are reused and almost always valid |
| F2 | 0 | 11 (5) | 0 | 0 | **reach gain, but overfitting:** 6 of 11 activated fits fail hidden cases |
| F3 | 16 (4) | 4 (4) | 15 (4) | 2 (2) | **base search overfits;** activated fits are valid but few |
| F4 | 6 (6) | 5 (5) | 2 (2) | 1 (1) | **pure substitution,** no gain |
| F5 | 0 | 0 | 0 | 0 | **no coverage:** missing knowledge, expressibility or search reach |
| F6 | 6 (4) | 3 (3) | 2 (2) | 2 (2) | **substitution,** small gain |
| F7 | 24 (18) | 7 (5) | 20 (16) | 2 (2) | **substitution,** about neutral |

These patterns map onto the factors the advisor listed:

| factor | where it shows | how it will be tested |
|---|---|---|
| available concept coverage | F5 | A0: is there a memory, or a composition of memories, that solves it under the allowance? |
| activation relevance | F1 vs F4/F6 | A0: oracle activation sets vs ACT's, under identical work |
| intermediate vs final-output similarity | – | A0: does ACT's behavioral similarity rank the memories that end up on solution paths (intermediate role) or those resembling the output (final role)? |
| search interference | F0 | A0: the same task with ACT's set vs the empty set vs the oracle set, at identical work: does activation displace a route LOCAL would have found? |
| composition depth and shape | – | per-solution depth and shape of activated-memory use, from dependency-complete inspection |
| execution cost | – | the per-solve work-unit split between activated-memory execution and search |
| early acquisition cascades | F1 (S1B-like cascades in C1) | trajectory branching: does one early acquisition drive later solves? A0/S0 counterfactual branches from frozen states |
| verification / overfitting | F2, F3 | the visible-fit / hidden-valid gap per route. Activated compositions can overfit when visible cases are few; that is a validity property, not relevance |

## 3. Infrastructure: one shared frozen-state intervention harness (built in the main session)

It serves A0, S0 and this proposal. Base: `experiments/CTX-1b-context/diag/replay.py` (exact worker-history replay
and charge traces) and `experiments/GATE-0-determinism/gate0.py` (cross-history determinism under v6).

Capabilities:
1. **Exact restoration and verified state reconstruction.** Checkpoint restoration, plus verified pre-task state:
   replay a session up to task *k* in the recorded process history, with the fingerprint checked against the
   original.
2. **Interventions under identical work allowances** (integer units, v6):
   - alternative activation sets (ACT's, empty, oracle, each single memory, pairs for complementarity, a
     same-eligible-pool random set);
   - alternative reasoning schedules (S0: stage shares and order).
3. **Independent hidden evaluation**, outside the learner's view, after each branch.
4. **Dependency-complete knowledge inspection:** for every solution, the memories and library entries it calls,
   transitively.
5. **No branch contamination.** Every branch runs from a restored copy. Nothing is checkpointed back, and the state
   fingerprint of the trunk is verified unchanged after every branch.
6. **Matched-compute controls:** for every optimistic cascade (best-of-k activation sets or schedules), the same total
   work spent on k random sets or schedules from the same eligible pool.

Gate: the harness ships only after Gate 0 passes and after its own no-contamination test passes.

## 4. Design of CTX-2 (proposed)

**Tracks.** Both run on the same fresh sealed material, with accounting v6.
- **R, the replication track:** the original CTX-1b hypothesis, unchanged. Arms FRESH, LOCAL, LOCAL+MEM, ACT
  (historical relevance ranking) and RAND.
  - RAND is redefined to draw from **the same eligible executable candidate pool** as ACT, for a matched
    relevance-versus-random comparison.
  - The historical RAND policy is reported separately, as an additional arm, if its pool differs.
- **N, the new-mechanism track:** finalized only after A0. A candidate intervention (for example A0-guided activation
  or an MBX-A1 learned activation) runs as an **additional** arm compared directly with historical ACT (N − ACT). It
  never replaces ACT, so differences aren't attributed wholesale to the new mechanism.

**Material.**
- Fresh, independently authored and sealed families. The advisor prefers broader coverage: **12 families** if authoring
  capacity allows, 8 at minimum.
- Authors: independent subagents from a new brief.
- The implementer never reads them.
- Overlap check against all prior material.
- Sealed hashes recorded before the freeze.

**Backend and accounting (frozen):**
- full native backend at the freeze commit (including native Complete/Factorial if it lands and passes equivalence by
  then);
- accounting v6, or a later versioned migration that passes Gate 0;
- rates `rome-7b12-2`;
- 10 reference s per task.

**Determinism.**
- A prespecified determinism replicate of one stream for all arms runs in **different process histories by design**:
  different machines and different job mixes.
- It must match exactly in rows, program hashes, activation sets, logical counters, per-solve records and state
  fingerprints.

**Rows.** Every per-solve row records:
- integer work units, the allowance, accepted, exhausted (and where), overshoot units;
- real CPU and wall time;
- logical counters apart from recorded statistics;
- the real cost of excluded cache builds, which enters trajectory-level efficiency and fixed-wall-time evaluations.

**Primary endpoint** (as CTX-1b): L1-L3 hidden-valid solves on returning blocks, ACT − LOCAL (track R) and
N − ACT (track N).

**Adoption criteria** (to freeze; proposed):
1. returning sum > 0, wins > losses, and positive in at least ⌈5/8 × families⌉ families;
2. no harm on new contexts (≥ −0.25 per block);
3. controls ≥ −2 per stream;
4. manipulation: different activated sets on ≥ 50 % of eligible paired tasks, eligibility and cardinalities reported;
5. integrity: every count 0. The counts are exam state changes, restore mismatches, task errors, trajectory
   inconsistencies, lockstep violations, accepted over-allowance solutions, missing dependencies, and determinism
   missing or differing pairs.
   - Overshoot of exhausted searches is reported as a distribution.
   - It counts as a failure only if exact candidate-level stopping is in the frozen accounting; that design is pending
     with the native port.

**Secondary analyses**, prespecified:
- the family-heterogeneity factors of section 2 on the fresh families;
- the visible-fit / hidden-valid gap per route;
- interference rate;
- cold-start recurrence;
- the cascade analysis.

## 5. Order of work

1. Gate 0 passes (running).
2. The shared harness and its no-contamination test.
3. MBX-A0 and MBX-S0 on spent F and dev material.
4. Author and seal the fresh families (can start in parallel with step 3).
5. Finalize track N from A0's evidence; freeze CTX-2 (backend, accounting, controls, endpoint, criteria).
6. Smoke, run, report. No living-lineage changes before adoption criteria are met.

## 6. Open questions for the advisor and owner

- 12 families or 8 (authoring cost vs breadth)?
- Should track R also run at a second allowance (2 reference s) to map how activation interacts with search capacity
  (connects to the 0.1-30 s scaling curve)?
- Visible-case counts in the fresh families: F2's overfitting suggests more visible cases, or a verification step for
  activated compositions. Changing the material would change the task distribution compared with CTX-1b. Keep it the
  same for the replication track?

## 7. Update after the A0/S0 and analyst diagnostics and the advisor's decisions (2026-12-20)

**Advisor's decisions.**
- **Track R stays** a clean replication of historical ACT under validated accounting. It gets same-pool RAND, with the
  historical RAND reported separately.
- **Track N no longer targets activation ranking.** It targets **knowledge acquisition or composition**, possibly as its
  own experiment, **ACQUIRE-1**. The intervention is chosen from the analyst and cascade evidence, and is compared
  directly with historical ACT, never replacing it.

**Diagnostic evidence** (spent F material and dev; labelled diagnostics; `experiments/MBX-A0-S0-diagnostics/` on the MBX
branch; raw records with the custodian):
- **A0 selection headroom is small:** 8 of 235 F tasks (12 beneficial fourth-slot swaps of 4,315, 0 harmful), mostly
  controls, deep ranks, not predictable from features; 0 of 60 on dev. Activation never interfered.
- **Analyst, on the 206 binding F tasks ACT left unsolved:**

  | primary label | tasks |
  |---|---|
  | knowledge-access headroom | 44 |
  | combined knowledge/search | 55 |
  | genuinely unknown | 89 |
  | search reach | 6 |
  | compositional | 6 |
  | selection | 3 |
  | parameterization | 3 |

  - **Knowledge injection:** injecting the task's own reference concepts as activated operators solved **43 at 1×** the
    allowance (`k_task_1x`).
  - **Missing concepts dominate** (task level, corrected 2026-12-20 after the MBX session's per-task check):
    - 183 of the 206 tasks lack at least one reference concept.
    - Of the 99 knowledge-recoverable tasks (44 knowledge-access plus 55 combined), 96 lack at least one: 36 lack 1,
      33 lack 2, 26 lack 3. Only 3 had every concept present and failed on access alone.
    - Of the 496 reference-concept instances in these tasks, 98 (20 %) are present in REI's knowledge at all.
    - The earlier "98 → 52 → 29 → 3" funnel summed concept instances, not tasks, over a population of tasks ACT had
      already failed, so it does not support a separate reachability lever.
  - **Failure to acquire from exposure:** 59 of the 99 recoverable tasks are in returning families. REI had seen the
    family in an earlier session and still lacked the concept.
  - **Supplied concepts make tasks cheap:** knowledge-injected solves used a median 27 % of the allowance.
  - **Visible-fit / hidden-fail:** wrong generalization in 8.
- **S0 static:** DECOMPOSE at 1× equals FIXED at 4× (+4, −0 on F); best-schedule headroom is 7 on F and 4 on dev.
  The strategy cascade (does allocation change acquisition?) is still running.

**Implication for ACQUIRE-1, to be finalized after the cascade.** Using the advisor's mapping, the dominant lever is
**concept acquisition**: the missing concepts recover failures, and REI fails to acquire them even from repeated
exposure to a family. Making already-held concepts reachable is a minor lever (about 3 tasks). Composition with present
concepts is weak (1 task). Generality and anti-unification are weak as measured (near-misses were not measured).

Hypothesis discrimination (wrong generalization) is smaller on this material, but F2's pattern argues for the
nested-evidence diagnostic below. MBX-S1 is authorized only if the cascade shows schedule heterogeneity beyond the best
fixed schedule.

**Material, now being authored** (sealed under `D:\automata-eval\ctx2\`, never visible to implementation sessions):
- **12 confirmatory families, G0-G11**, from brief-v3 unchanged (sha256 `1d12c882…`) with the v3 validator
  (`bc16a33a…`). Each has an emphasis theme distinct from F0-F7's: runs and grouping, cyclic rotation, index
  arithmetic, digits and moduli, interleaving, statistic thresholds, local extrema, keyed partitions, histograms,
  parity and sign, suffix and bidirectional scans, self-combination.
- **6 native-capability families, H0-H5**, for C2-SEALED, authored after G.
- **Nested evidence** (`experiments/CTX-2/materialize_nested.py`):
  - the v3 files are byte-identical to the standard pipeline;
  - 16- and 32-visible variants share the first 8 visible cases and all hidden cases;
  - the primary replication keeps 8; the variants are prespecified secondary diagnostics, with their extra execution
    cost reported.
- Freshness checks against F and S, by behavior signatures (counts only), as in CTX-1b.

**Owner's priority** (2026-12-20): hidden-valid solve rate stays the primary endpoint. Efficiency and speed are
secondary, valued for the extra solves they buy. A future external benchmark track should score REI and language
models on the same logic and list-function items.
