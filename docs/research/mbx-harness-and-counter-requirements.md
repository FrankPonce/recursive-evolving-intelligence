# MBX requirements for the main session: counter migration, shared A0/S0 harness (2026-12-19)

From the MBX II session (branch `claude/mbx-ii-proposal`). The design sources are docs/research/mbx-ii-proposal.md
§5 (A0), mbx-s0-strategy-headroom.md (S0), mbx-ii-learning-contract.md §12 and §16 (budget), and rei/mbx/budget.py.
The MBX side builds no intervention infrastructure; the shared harness is the main session's.

## A. Counter migration (after Gate 0 passes; a separate, versioned accounting migration)

**Names.**
- Budgeted: add to `COUNTERS`, with integer `units_rate`: `mbx_features`, `mbx_project`, `mbx_select`, `mbx_score`,
  `mbx_rank`.
- Recorded only: add to `RECORDED`: `mbx_learn`.

**Units.** All are deterministic, implementation-independent operation counts, computed by rei/mbx itself:

| counter | one unit = | where computed |
|---|---|---|
| `mbx_features` | one element scanned by one feature evaluation. Task part: 48 evaluations × Σ over visible cases of (size(x) + size(y)) + 32. Candidate part: 8 × program and dependency nodes + 48 × Σ origin case sizes + per visible case 64 × (size(x) + size(y) + size(o)) + 4 × per-anchor sizes. size(list) = len + 1, size(scalar) = 2 | `features.task_cost`, `features.candidate_cost` |
| `mbx_project` | one signed addition into a cell drive (Σ over nonzero input dims of that dim's fan-out); M3 adds n_cells × (m + 1) | `sparse.Projection.drive_cost` / `drive` |
| `mbx_select` | the bounded-heap top-k model: n_cells + n_positive·⌈log2 k⌉ + k'·⌈log2 k'⌉ per code | `budget.topk_units` |
| `mbx_score` | one weight or support read (MBX: 3·\|K\| + \|K_sit\| per candidate; kNN: dims compared; LinUCB: 2d²; dense: 2·256; frequency: 1) | scorers |
| `mbx_rank` | one scored candidate in the final ranking | controller |
| `mbx_learn` (recorded) | one weight written by an update | scorers' `learn` |

**Charge points.**
- **Online.** Everything is charged inside `MBXController.choose_activation`, through `budget.Ledger.charge(k, n)`,
  which calls `work.active().charge(k, n)` whenever `k in meter.c`. In the solver that call would sit in
  `Rei._solve_ctx`: after `CX.recall`, before `CX.activated` and `_solve`, inside the per-solve allowance, so less
  search remains.
- **Learning.** `controller.observe` runs in the runner after the solve, outside the allowance (like consolidation),
  and books `mbx_learn` as recorded. Include it in full-trajectory totals.
- **Preflight** (already implemented). `Ledger.preflight(k, n)` refuses a step if
  `meter.units() + meter.units_rate[k] * n > meter.limit`, which is v6's integer arithmetic. The decision then falls
  back to ACT's own fourth memory, which costs nothing, and the solver continues under its standard rules.
- **No clock reads.** rei/mbx never reads time, so no `CLOCK_COUNTER` entry is needed.
- **No caches, no excluded builds.** Feature caching is charged as if uncached, so nothing goes to `meter.excluded`.

**Checks for the migration.**
- With MBX disabled (`act='act'`/'rand'/'none'; rei/mbx is not imported by solver, context or work), every row,
  program hash, activation set, logical counter, per-solve record and fingerprint must be byte-identical before and
  after the migration.
- Calibrate the new rates by regression on real time (WORK-1 style), from MBX-on decisions at development store
  sizes.

**Small request (rei/context.py, the main session's file).** `context.recall` should take an optional structured
return: per in-scope memory, its outputs on the visible inputs, its failure (fuel or exception), and its charged
visits_logical. It computes all of these today and discards them. The default return stays unchanged. MBX features
use them, so the controller adds no executions.

## B. A0 interface (activation headroom)

**Material.**
- Spent CTX-1b F0-F7 (checkpoints, custodian hidden scoring).
- Development S0-S3; optionally ORACLE-1's development families.
- Never the next confirmatory families.

**Trajectories.**
- Primary: P = LOCAL+MEM+ACT. Secondary: LOCAL+MEM.
- *Corrected* reconstruction (v6 or later) is used for every comparison. *Historical* reconstruction is used only to
  understand CTX-1b, and is labeled as such.
- If v6 changes the trajectory, the corrected ACT row is the new baseline; it need not reproduce history.

**Sample.**
- Seeded and stratified, drawn before any branch runs: about 240 F tasks plus 60 development tasks.
- Strata: phase (cold L1-L3, L3, controls; the learning-phase L1-L2 too, if affordable) × returning/new × historical
  ACT outcome × family.
- At least 50 % historically unsolved. Every task carries its stratum and sample weight.

**Per-task state.**
- The verified pre-task state, with vocabulary, store, witness statistics and eligible pool identical across
  branches.
- Fingerprints before and after every branch must be equal.

**Branches.** Each runs in its own exam from that state, with identical allowance and identical recall charge:

| # | branch | sets |
|---|---|---|
| 1 | ACT | CTX top 4 |
| 2 | NONE | ∅ (interference: NONE solves, ACT does not) |
| 3 | RANDOM | 8 prespecified seeded 4-sets from the top-24 shortlist |
| 4 | SLOT-4 | top 3 + rank r in place of rank 3, for r = 4..23 (zero-indexed; ≤ 20 branches; A1's exact decision space) |
| 5 | PAIR | top 2 + each pair from the 3 best SLOT-4 replacements by **visible** outcome (adaptive; labeled optimistic) |
| 6 | OUTSIDE | 4 sets of top 3 + one in-scope executable memory from beyond the shortlist ("useful but not retrieved") |
| 7 | ACT×4 | ACT at 4× the allowance (a search-reach probe; not counted in headroom) |

At most 41 allowance units per task.

**Per-branch record (JSONL):**
- task key, branch id, activated set (executable identity + CTX id + rank of each memory);
- visible fit, hidden validity (from the custodian's evaluator), route (`via`), program hash and the
  dependency-complete program (for the analyst);
- which activated memories the program calls, directly and transitively;
- the v6 per-solve record (units, allowance, accepted, exhausted, where, overshoot), logical counters, real CPU and
  wall;
- fingerprint before and after.

**Per-task record:**
- family, session, phase, level, returning/new, historical outcome, stratum, weight;
- the full recall ranking (memory identity, CTX id, float score, rank) with scope and shortlist sizes;
- per memory: outputs on the visible inputs, failure flag, charged visits (from the structured recall above), and its
  store entry (program, dependencies, origin cases, route). A0's offline feature-sufficiency analysis computes MBX
  features from these with `rei.mbx` (`MemoryRecord.from_ctx_entry`, `Candidate`, `LearnerTask.from_task`).

**What A0 must identify, from these records:**
- useful but not retrieved (OUTSIDE);
- retrieved but not activated (SLOT-4, RANDOM);
- complementary combinations (PAIR, RANDOM with no single replacement);
- activation-induced interference (NONE vs ACT; harmful SLOT-4 replacements);
- search reach (ACT×4);
- missing knowledge and expressibility (analyst side only).

**Analyst-side inputs (spent and development material only; never to REI or MBX):** author reference programs,
concepts and intermediate values. Findings are labeled as a proven limitation, bounded-search failure,
reference-decomposition mismatch or unknown.

**Integrity outputs:**
- corrected-baseline consistency of the ACT branch;
- a determinism replicate of one stratum;
- exam state changes, budget violations, missing dependencies (all must be 0).

## C. S0 interface (strategy headroom)

**Schedule injection.**
- `Rei` takes a per-solve `schedule` setting the deduce/bidir shares, `FORWARD` and the REI-best plan.
- The default is the incumbent: 0.20 / 0.30 (forward 0.20) / BESTD = macfac-v1 0.25, conceptgraph-v1 0.15,
  decompose-v1 0.60.
- **Equivalence gate:** `schedule=None` and `schedule=FIXED` must be byte-identical to the unmodified solver in rows,
  hashes, outcomes, all fingerprint components, logical counters and per-solve records, at full allowance.

**The six frozen schedules:** FIXED; DEDUCE 0.5/0.2(0.2); FORWARD 0.1/0.6(0.8); BACKWARD 0.1/0.6(0.2); MEMORY
0.1/0.2(0.2) with macfac 0.5, conceptgraph 0.2, decompose-v1 0.3; DECOMPOSE 0.1/0.2(0.2) with 0.1/0.1/0.8. REI-best
takes the rest. All peers are the incumbent's.

**Static.**
- Per sampled task, including learning-phase L0, L1 and L2 tasks from their pre-task states: each schedule plus
  FIXED×4, each in its own exam.
- Per-branch record: as A0, plus which stage found the program and the per-stage spend.

**Cascade (development streams), three arms:**
- FIXED;
- ORACLE: up to 6× the computation. Every schedule runs in an exam from the pre-task state; the selected one is the
  first, in a fixed order, whose program fits the **visible** cases. That schedule is then re-run outside the exam to
  continue, with normal learning and witness updates;
- FIXED-6×: the matched-computation control.

Every arm is examined with FIXED at 1×.

**Per-session record:**
- acquired memories and vocabulary (identities, programs), later reuse counts, exam results;
- elementary concept acquisition (L0/L1 solves and the concepts acquired);
- a contamination check: the fingerprint after the re-run equals one from a run that never executed the other
  branches.

## D. Mapping onto the shared harness `rei/intervene.py` (main `e7774f6`)

A0 and S0 are written against `Capture` / `branch` / `verify`. Only verified, uncontaminated captures are used.

| need | via `intervene` | status |
|---|---|---|
| exact pre-task state, every solve including exams | `Capture(want).install()` before `work_mode`, in the trunk | available |
| ACT, NONE, RANDOM, SLOT-4, PAIR, OUTSIDE sets | `branch(cap, activation=[store ids])` (`[]` = NONE) | available |
| identical allowance, per-solve record, program hash, route, hidden_ok, activated set, direct calls, contamination | `branch` result | available |
| **ACT×4 reach probe** | needs a per-branch allowance override, e.g. `branch(cap, ..., seconds_scale=4)` | **available** (main 104acf4) |
| **recall ranking and per-memory data** (memory ids, float scores, ranks, scope and shortlist sizes; each memory's outputs on the visible inputs, failure flag, charged visits; store entries with program, dependencies, origin cases, route) | a read-only `inspect(cap)` on a private copy, in an exam, analyst-side, uncharged | **available** (`inspect(cap)`, main 104acf4) |
| **dependency-complete program** for the analyst | the full program, not just its hash, in the branch result (e.g. `res['program_full']`) | **available** (main 104acf4) |
| **transitive participation** | `knowledge.transitive`: memories and library entries reached through private dependencies (closure via `CX.deps_of`, the store's `deps`, and memories used through activation) | **available** (main 104acf4) |
| per-branch logical counters | the meter's logical counter deltas (`snapshot` minus captured counters) in the result | **available** (`logical_delta`, main 104acf4) |
| **S0 schedules** | `patches=[(rei.solver, 'DEDUCE', d), (rei.solver, 'BIDIR', b), (rei.solver, 'FORWARD', f), (rei.solver, 'REIBEST', {**solver.REIBEST, 'BESTD': (plan, False)})]` | available. **Note: patching `rei.solver.BESTD` alone has no effect**: `REIBEST` captured the tuple at import, and `_solve` reads `REIBEST[self.reibest]`. `DEDUCE`, `BIDIR` (through `Rei.shares`) and `FORWARD` (in `_bidir`) are read at call time |
| S0 equivalence gate | branch with every patch set to the incumbent values (FIXED); it must reproduce `verify`'s trunk exactly | available (to run) |
| S0 cascade (ORACLE, FIXED-6×) | trunk-level orchestration: branches pick the schedule by visible fit, then the trunk re-runs the selected schedule outside an exam with the patches active; FIXED-6× runs the trunk with `seconds` × 6 on learning tasks | trunk runner (not `branch`) |

## E. Sample sizes (proposal; for the compute estimate)

**A0, about 300 tasks:** 240 spent CTX-1b F tasks (30 per family) and 60 development tasks (S0-S3, 15 per family).
- Per F family, 30 tasks:
  - cold-start L1-L3 of returning sessions: 8;
  - eval L3: 12 (6 returning, 6 new);
  - controls: 4;
  - learning-phase L1-L2: 6.
- Within each phase cell, at least 50 % historically ACT-unsolved, or all available; sampled by a fixed seed before
  any branch runs. Development uses the same proportions at half the size.
- Cost: at most 41 allowance units per task (PAIR needs SLOT-4's visible results first, so it runs as a second
  wave). That is at most 300 × 410 reference s ≈ 34 CPU hours, typically less, since SLOT-4 has fewer than 20
  branches when the shortlist is shorter than 24.

**S0 static, about 360 tasks:** 30 per F family plus 15 per development family.
- Per F family: L0 6, L1 6, L2 6, cold start 4, L3 5, controls 3.
- Cost: 10 allowance units per task, about 10 CPU hours.

**S0 cascade:** 2 development streams × 3 arms (FIXED 1×, ORACLE ≤ 6×, FIXED-6× 6× on learning tasks), about 13
trajectory-equivalents, roughly 20 CPU hours.
