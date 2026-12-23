# CURRICULUM-1 phase 1: preregistration

**FROZEN.** Astra approved phase 1 (all 16 families, all 8 arms) on 2026-12-20, with amendments A-D and a pinned
configuration. All are incorporated below; the freeze record is §11.
- Label of the run: **development** (spent dev families only).
- Source design: `docs/research/development-track-proposal.md` §3.
- Tooling: `experiments/CURRICULUM-1/` at **c0ac7b1** (run.py, analyze.py, verda_curriculum1.sh,
  tests/test_curriculum1.py).

## 1. Question

Does the order in which REI meets a fixed collection of learning tasks change how well she learns later tasks, at
equal compute? And does the learning phase help later learning at all, compared with no persistent learning?

## 2. Material (development; nothing sealed)

**16 spent dev families:**
- G0: AB-1's development family. This is **not** the sealed pool G0-G11, despite the shared name.
- J0, J1, J2; K0, K1, K2; M0, M1, M2: DEV-1/2/3, LIFE-1/2, ORACLE-1.
- N0, N1, N2: DEV-4.
- P0, P1, P2: STUDY-1.

**Excluded:** the sealed pool G0-G11, H0-H5, LANG-2b's target set T, the F families, and anything that is not already
a spent dev family read by an existing runner. The runner reads the families' I/O files. Author files are read only by
the evaluator-side acquisition check, and only if staged. Outputs hold counts and hashes only.

**Split per family,** fixed by position in the I/O file:
- **Learning set** (44 tasks): L0 (12), L1 (12), the even-indexed half of L2 (10).
- **Transfer block B** (30 tasks): the odd-indexed half of L2 (10), then all of L3 (20), in file order.
- **Controls** (10): exam mode, at the end.
- Families with fewer tasks at a level use the same rule (e.g. P1 has 19 L3 tasks: its B has 29).

## 3. Arms (phase 1)

- One fresh REI per family per arm: REI's default configuration `Rei()`, pinned in §4. No carry-over between families.
- Every ordering arm runs the same learning collection. B and the controls are identical in every arm.

| arm | learning phase |
|---|---|
| **N** (no persistent learning) | C0's order, each task in exam mode: learn and consolidate off, state fingerprint checked per task. B then starts from that unchanged state |
| **C0** easy to hard | L0 → L1 → L2-even, file order |
| **C0R** C0 + retry | C0, then one pass over its unsolved learning tasks (C0 order), using only leftover learning allowance |
| **C1** hard to easy | L2-even → L1 → L0 (file order within a level) |
| **C2a, C2b, C2c** random | permutations of the learning set by `random.Random(1)`, `(2)`, `(3)` |
| **C3** interleaved | round-robin L0[0], L1[0], L2[0], L0[1], ...; a used-up level drops out of the rotation |

**Evaluations after the learning phase, in this order, in every arm:**
1. **B-frozen** (amendment B, secondary). Every B task from the state at entry to B, with no further acquisition: one
   exam per task, state fingerprint checked unchanged. Exam mode restores the state after each task, so this is a
   clone of the entry checkpoint.
2. **B-online** (the primary block). B in file order, learning on, from that same entry state.
3. **Controls** in exam mode.

Phase 2 (C4 adaptive by learning progress; C5 hard first with targeted prerequisites) is built only if R1 (§6) finds
phase 1 order-sensitive. It would get its own freeze.

## 4. Compute and pinned incumbent configuration

- **Code:** branch `claude/native-factorial-fd3a1f` at the freeze commit (§11). It holds main 8cb096e (v7 and
  NATIVE-3, merged at e2f4c54), CAP-1's `rei/caps.py` (no profile installed: behaviour identical; verified by the caps
  suite) and the native-deduce kernel-refresh fix 8ccacfa (identical without CONST-1).
- **Accounting:** v7 (`rei.work.ACCOUNTING_VERSION = 'v7'`); rates `rome-7b12-2`.
- **Backend:** native3 exactly as Gate 0's `gate0.py` (faa9458):
  - native bidir enumerator, `NATIVE_EXEC`, `MEMO_CONCEPTS = True`, `MEMO_FAST = True`;
  - `REIBEST_NATIVE`, `EXTENDED_HIGHER`, `NATIVE_FITSCAN`, `LAZY_LEVELS`, `COMPACT`, `NATIVE_REACH`,
    `NATIVE_KGSEARCH`, `deduce.NATIVE`, `native_backward.enable()`.
  - Gate 0 under v7 with native3 PASSED (6544e09).
- **Solver defaults:**
  - shares DEDUCE 0.2, BIDIR 0.3, FORWARD 0.2; K = 12 entries per consolidation;
  - REI-best plan BESTD (macfac-v1 0.25, conceptgraph-v1 0.15, decompose-v1 0.60);
  - named abstractions, retention all, activation all, memory and library on, CTX off;
  - no CONST-1, COMPOSE-1, LANG-2b induction or CAP-1 profile.
- These values are recorded in every stream (`config`). A stream whose recorded configuration differs counts as an
  integrity failure.
- **Per task:** 10 reference seconds in every phase.
- **Learning-phase allowance per family:** W_L = (learning tasks) × 10 s (440 s for 44 tasks).
  - Fixed-order arms cannot use leftover W_L.
  - C0R retries use only W_L minus the learning-phase units, at min(10 s, leftover) each, and only while leftover > 0.
    Remaining tasks are recorded as unattempted.
- **Consolidation** (recorded, not budgeted): after every 11 learning-on attempts, plus once at the end of each
  learning-on phase if attempts are pending. Retries count.
  - Learning phase: 4 consolidations. **B-online: after tasks 11, 22 and 30** (confirmed choice 1).
  - Guard: no arm above 1.25 × C0's consolidation work.

## 5. Metrics

- **Primary:** hidden-valid solves in **B-online**: 30 tasks per family, about 480 in total, learning on.
- **Secondary:**
  - **B-frozen** hidden-valid: transfer from the learning phase alone, with no learning during B (amendment B);
  - B-online's and B-frozen's second halves (tasks 16-30);
  - work units per B solve;
  - concept acquisition (raw / wide, evaluator-only);
  - library size and entries built on earlier entries;
  - controls;
  - wrong generalizations (visible fit, hidden fail).
- **Concept acquisition is reported EMPTY (null) unless the families' author files are staged** (confirmed choice 4).
  An empty value means "not measured", **never zero acquisition**.
- **Descriptive:** learning-phase solves, retries and their fits, unattempted tasks, consolidation work.
- **Backward transfer** (amendment C; the owner's question): **not measurable in phase 1; preregistered as
  CURRICULUM-1b.**
  - These 16 families have no disjoint easier material. Every L0 and L1 task is in the learning set (taking probes from
    it is excluded), L2 and L3 are harder, and the controls are unsolvable by design.
  - CURRICULUM-1b needs a small development-only set of easier probes, disjoint from every learning task. It would be
    evaluated in exam mode before and after the learning phase, with no state update, under the same arms.
  - One candidate source is new inputs drawn for the L0/L1 author concepts by the evaluator. It shares concepts with the
    learning set, so the custodian must judge whether that counts as disjoint. The probe set would be frozen in its own
    document.

## 6. Decision rules (fixed before the run)

### 6.1 Primary inference: family level (amendment A)

The unit of inference is the **family** (16). For a contrast X − Y, the per-family difference is
d_f = B-online hidden-valid of X minus that of Y. The task-level sign test is kept as **descriptive only**.

- **Primary test:** the exact one-sided paired permutation test (sign flip) on the 16 per-family differences: p = the
  share of the 2^16 sign assignments whose total is at least the observed total.
- **Reported with it (descriptive):**
  - the family sign test (ties dropped) and the exact Wilcoxon signed-rank test (zeros dropped, average ranks for ties);
  - a 95 % bootstrap interval of the total difference (10,000 resamples of families, seed 20261220);
  - the families with d > 0, = 0 and < 0;
  - **leave-one-family-out sensitivity:** total and p with each family removed, and whether the decision holds in all
    16.
- **Ties:** a family with d_f = 0 contributes 0 to the permutation statistic (it stays in the count of families). It is
  dropped from the sign and Wilcoxon tests.
- **Failed or incomplete runs:**
  - A stream that errors is re-run once (the run is deterministic). If it fails again, its family is excluded from
    every contrast that involves that arm, and the exclusions are reported.
  - With 3 or more families excluded from a contrast, that contrast is **inconclusive**.
  - A stream that finishes but fails an integrity check (§7) invalidates the run until it is explained.

### 6.2 Rules

- **R0, manipulation check:** C0 − N on B-online ≥ **+10** (the practical-effect gate) **and** family-level
  permutation p ≤ **0.05**.
  - If R0 fails, the learning phase is not measurably useful for later tasks in this setup, and the order contrasts are
    recorded as uninformative.
  - B-frozen's C0 − N is reported alongside: does learning help even without learning during B?
- **R1, order sensitivity (development decision; decides phase 2):** let RS = max − min of B-online over C2a, C2b, C2c.
  - Phase 1 is **order-insensitive** if |X − C0| ≤ max(**6**, RS) for every X in {C1, C3, C2a, C2b, C2c}, **and**
    C0R − C0 < **+6**.
  - Then C4 and C5 are not built, and curriculum ordering is deprioritized in favor of acquisition work.
  - Family-level permutation p values are reported for each contrast.
- **What counts as "order matters" (in this development setting):** R0 passes, and at least one of the following holds.
  - **(a)** A fixed order X ∈ {C1, C3} differs from C0 by more than max(6, RS). This is beyond the spread three random
    orders produce, so it is attributable to the order's structure.
  - **(b)** One random order differs from C0 by more than max(6, RS). This says C0 is not typical among orders, without
    naming a better structure.
  - **(c)** C0R − C0 ≥ +6. This shows the leftover allowance is worth spending (phase 2's premise for C5).

  Any of (a)-(c) triggers phase 2.
- **Adopting a fixed order** (C1 or C3 over C0) requires all of:
  1. X − C0 ≥ **+10** **and** family-level permutation p ≤ **0.05**;
  2. X − max(C2a, C2b, C2c) ≥ **+6**;
  3. X − C0 ≥ 0 in at least **9 of 16** families, with at most **3** families at −2 or worse;
  4. the decision holds in every leave-one-family-out analysis;
  5. controls X − C0 ≥ **−3** (of 160);
  6. every integrity count is 0.

  A fixed order is never adopted on a family-concentrated gain.

### 6.3 Scope of the random-order comparison (amendment D)

- Three random orders and the thresholds above are **development decisions** for this phase. RS from three orders is a
  rough estimate of order-induced spread.
- **Any general claim about curriculum ordering** requires a follow-up with **at least 20 additional seeded random
  orders** per family. That gives a stable empirical distribution of B under random order: with 20 orders an order can
  be placed beyond the 95th percentile.
- The follow-up must be preregistered before it runs and use material not used here. Phase 1's results are reported as
  development evidence only.

## 7. Integrity (all must be 0)

- **Exam state changes** (default-configuration fingerprint, confirmed choice 2): engine witnesses and other engine
  state, the library, and solver state (solutions, uses, credit, rounds, pool). This covers N's learning phase, every
  B-frozen task and every control.
- **Errors:** solve errors and stream errors after the one permitted re-run.
- **Over-allowance accepts.**
- **Learning-phase work above W_L.** Under v7 a solve may overshoot its allowance by the charge of the candidate that
  crosses it, so the learning phase may exceed W_L only by the last attempt's overshoot.
- **Native fallbacks.**
- **Recorded configuration** different from §4.
- **Differing determinism pairs** (confirmed choice 3):
  - C0 is re-run per family in a fresh process after a different process history (`--replicate C0`);
  - plus a second-machine run (`--arms none --replicate C0`, appended before analysis): 16 pairs, compared on every row
    (fit, hidden-valid, stage, units) and on the logical work counters;
  - these pairs are also the 16-stream determinism pre-check of REI's default (non-CTX) path.

## 8. Cost

One Verda CPU.16V.64G, 8 workers (one stream per physical core), 6 GB address-space ceiling per stream.
- Smoke: two families, every arm plus replicates, 1 s, 2 tasks per level, integrity all zero. About 5 min.
- Phase 1: 8 arms × 16 families + 16 C0 replicates = 144 streams of about 114 tasks (44 learning, 30 B-frozen,
  30 B-online, 10 controls, plus C0R retries). About 35-80 min.
- Total about 0.8-1.5 machine-hours, **about $0.30-0.60 at $0.40/h**. The second-machine determinism run adds about
  $0.15.

## 9. Tooling checks done (no real run)

- `tests/test_curriculum1.py`:
  - the split, and every arm's order is a permutation of one collection;
  - the exact permutation, Wilcoxon and sign tests, ties, and leave-one-out.
- Smokes, 2 workers, 1 s, all 8 arms plus C0 replicates, integrity all zero, determinism pairs identical:
  - synthetic X1/Y1: `results/smoke-synthetic-summary.json`;
  - the staged spent dev families P0/P1 (smoke cut, 2 tasks per level): `results/smoke-P0P1-summary.json`.

## 10. Launch checklist

1. Stage `data/dev/<NAME>-io.json` (and `<NAME>.json` if acquisition is to be measured) for the 16 families.
2. `verda_curriculum1.sh` writes `results/curriculum1/material.sha256` first. Check it against §11 before reading any
   result.
3. Smoke, then phase 1; second-machine determinism pairs; `analyze.py`.

## 11. Freeze record

- **Approved by:** Astra (phase 1, all 16 families, all 8 arms, with amendments A-D and the pinned configuration),
  relayed by the main session.
- **Date:** 2026-12-20.
- **Freeze commit:** the commit that adds this record. Tooling at c0ac7b1; the frozen code is that commit's tree.
- **Configuration:** §4. I1 off, CONST-1 / COMPOSE-1 off, no CAP-1 profile.
- **Material hashes (sha256).** P0-P2, staged copies the session could read:

| file | sha256 |
|---|---|
| P0-io.json | 743ceffa1c67621a882ec9ab3041ce8f8fa53444e789f918c14fbcbfa6ce8ae2 |
| P0.json | b426c8011db09f600de3c706dab516065fa5e11661dc6a32681f9d26f8f12e43 |
| P1-io.json | 0bd7b395e03e735678c2bdffe902412a4482fdbae38b3f9a4634feb618e5339d |
| P1.json | c390678b8f4ba984afcf52c483025c1b409cb4fca6efe332b9a375a8501701d2 |
| P2-io.json | aaaf6a474c8e1ba2c39236bd7a95bbb14f946e143c65a299d34f15113558b004 |
| P2.json | aa822d0e708cec31ee867d62fc2f1bcd94dbaa636971855ef10012d9e0debbc8 |

  The other 13 families (G0, J0-J2, K0-K2, M0-M2, N0-N2) are not staged anywhere this session may read, since their
  originals live under the custodian's folder. Their hashes are recorded by the launcher at staging
  (`material.sha256`) and appended here, in a separate commit, before any result is read.

- **Appended after the run** (hashes committed to main at e4590f9 by the launcher, before any result was read;
  `experiments/CURRICULUM-1-custodian/material.sha256`). P0-P2 match the table above. No author files were staged, so
  concept acquisition was not measured (§5).

| file | sha256 |
|---|---|
| G0-io.json | 7df23807741ebbe7c379c2dee41d4eca029508f37a33022e057dbdd324100f94 |
| J0-io.json | 149b32b94e17aee8e2f0e0198d51ea921c83ba23a136eb63b5bc8afda193c949 |
| J1-io.json | 1463454cf3f9188b77c52f771b095fd36e5bf36778c22bbe92513485acf0d674 |
| J2-io.json | c5243a7d01b720003cb5f67b34d77b58974d76de3685a8db2fe0ebed61f87e5e |
| K0-io.json | 6af312fb5cc7dee7cedc71dfe1a015d86c1377ae739023fd78211d62eca5724d |
| K1-io.json | a8c5013eb8effebef5781c358c5efe4d6223d4e09adfeabacb9d068f96101a73 |
| K2-io.json | ee453d9eba074a198fd05be5ac254b2f313326bcc15ad7bbd5369c78c5c78529 |
| M0-io.json | 9d4de23abcd3f6bd83f9a5c47019846f189acec183a75a1a5eeec9dc06640df8 |
| M1-io.json | e369d82e053061b9fd82eb0fd624fa0b4b04849d3d5cbb23438a9b18b5e44c54 |
| M2-io.json | ddd57a426b6c74d33d0f1115a32243b81a7ebb574f5ef26591f38fde99c9d825 |
| N0-io.json | 490122648dc403cdd7fe57f34144154c02601aecc2c946c4386bebcce5e9e273 |
| N1-io.json | 0d6100da2a8e8715d49026dca14483806c795ea99cac8223e0c29b09182c2f3d |
| N2-io.json | 43f31bf350e57429eac5adbbfc43983161dadb4d6c395f5906729c8f9871352b |
| P0-io.json | 743ceffa1c67621a882ec9ab3041ce8f8fa53444e789f918c14fbcbfa6ce8ae2 (matches) |
| P1-io.json | 0bd7b395e03e735678c2bdffe902412a4482fdbae38b3f9a4634feb618e5339d (matches) |
| P2-io.json | aaaf6a474c8e1ba2c39236bd7a95bbb14f946e143c65a299d34f15113558b004 (matches) |
