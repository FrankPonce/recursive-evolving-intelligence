# MBX-S0: strategy-headroom diagnostic (DRAFT, 2026-12-19; amended after Astra's Gate 2 review; nothing run)

S0 was drafted in parallel with A0, at Astra's request ([proposal](mbx-ii-proposal.md) §0.10), and is independent of
A0's outcome. MBX-S stays independent of MBX-A's success. If A0 shows that useful concepts are mostly absent, S0 and
strategy-guided acquisition take priority over memory activation. Only one learned compartment is ever enabled at a
time.

**Amendments (Gate 2 review, item 6):**
- The incumbent configuration is frozen exactly, including its real REI-best plan. The first draft wrongly used
  decompose-v2 as the example plan.
- Schedule injection must reproduce default behavior exactly.
- Learning-phase L0-L2 tasks are part of the static sample.
- The cascade oracle is labeled as receiving up to six times the computation, and gets an equivalent-computation
  control.
- The continuing branch is selected only by visible fit. Its knowledge enters the trajectory by a defined route, and
  other branches leave no trace.
- Later capability is always measured with the same fixed default solver.

## 1. Question

At a fixed REI state and an identical, corrected work allowance:
- How many tasks would a better choice among predefined reasoning schedules solve that the incumbent schedule does
  not?
- How many does it lose?
- Do schedule choices during *learning* change what REI acquires, and so its later capability (cascade)?

S0 measures an optimistic ceiling over tested schedules, never a deployable policy.

## 2. The frozen incumbent

The incumbent is `rei.solver.Rei` with its defaults, in the CTX configuration of the run being diagnosed (for CTX-1b:
`context.configure(Rei(), 'local', 'all', 'act', 4)`, LOCAL+MEM+ACT):
- `components = ('deduce', 'bidir', 'reibest')`, `policy = 'fixed'`;
- `DEDUCE` = 0.20, `BIDIR` = 0.30, `FORWARD` = 0.20 (the forward share inside bidir, before backward witness search);
- `reibest = 'BESTD'`: **macfac-v1 0.25, conceptgraph-v1 0.15, decompose-v1 0.60**, with no REI-side patch. This is
  `BESTD` in `rei/solver.py`; it is not decompose-v2;
- unused budget flows forward (`Rei.shares`, `_solve`, the plan's carry-over), and the accounting version is the
  validated corrected one (v6 or its successor).

The freeze records the solver version (`SOLVER_VERSION`), `ACCOUNTING_VERSION`, `RATES_VERSION`, the engine
provenance hashes and the commit. `policy='adaptive'` (DEV-2: fixed 43 = libshare 43 > adaptive 41) is a historical
baseline for S1, not part of S0.

## 3. Schedules (frozen before any run)

Each schedule is a complete allocation summing to the same allowance. The stage order and all symbolic checks are
unchanged.

| schedule | deduce | bidir (forward share inside) | reibest (peer plan) |
|---|---|---|---|
| FIXED (incumbent) | 0.20 | 0.30 (0.20) | rest; BESTD: macfac-v1 0.25, conceptgraph-v1 0.15, decompose-v1 0.60 |
| DEDUCE | 0.50 | 0.20 (0.20) | rest; BESTD |
| FORWARD | 0.10 | 0.60 (0.80) | rest; BESTD |
| BACKWARD | 0.10 | 0.60 (0.20) | rest; BESTD |
| MEMORY | 0.10 | 0.20 (0.20) | rest; macfac-v1 0.50, conceptgraph-v1 0.20, decompose-v1 0.30 |
| DECOMPOSE | 0.10 | 0.20 (0.20) | rest; macfac-v1 0.10, conceptgraph-v1 0.10, decompose-v1 0.80 |

Every peer is the incumbent's own. Decompose-v2 variants are out of scope here; they would need their own
justification.

**Schedule injection (a later implementation step, by recorded change).**
- `Rei` gains an explicit per-solve `schedule=` argument. It sets the stage shares, the forward share and the
  REI-best plan, with today's constants as the default. Module constants are never patched at run time.
- **Equivalence gate:** with `schedule=None` and with `schedule=FIXED`, the solver must reproduce the unmodified
  solver exactly, on a development stream at the full 10-reference-second allowance. That means identical rows and
  program hashes, outcomes, learned state (all fingerprint components, including witness statistics, the procedural
  store and vocabulary), and work counters and per-solve records.

## 4. Design

- **Prerequisite:** Gate 0. The corrected, validated accounting backend is used, with a new diagnostic baseline under
  it (as for A0, §0.1). Native components are used only once differentially tested with deterministic budgets.
- **Material:** spent CTX-1b F0-F7 (with the custodian's hidden scoring) and development families (S0-S3, ORACLE-1's
  ten). The next confirmatory families are never used.

### 4.1 Static headroom (fixed state, per task)

- Restore the verified pre-task state. Run each of the 6 schedules in its own exam from that state, at the identical
  allowance. Also run FIXED at 4× the allowance, as a reach probe.
- **Sample:** stratified and drawn before any run, about 360 tasks, covering:
  - learning phase (acquisition-critical): **L0, L1 and L2**, from the state just before each task in the recorded
    trajectory;
  - exams: cold start, L3, controls;
  - returning and new contexts; historical outcome (solved, unsolved; at least 50 % unsolved); family.
- Learning-phase tasks are diagnosed in exams like the others. Nothing they find is learned.

### 4.2 Cascade headroom (per development stream)

| arm | learning tasks | exams |
|---|---|---|
| **FIXED** | incumbent schedule, 1× allowance | FIXED |
| **ORACLE** (optimistic; **up to 6× the computation** per learning task) | every schedule from the same pre-task state; continue with the first, in the fixed preference order of §3, whose program fits the **visible** cases | FIXED |
| **FIXED-6×** (equivalent-computation control) | incumbent schedule at 6× the allowance | FIXED |

- **Selection never uses hidden correctness.** Only visible fit and the fixed preference order decide.
- **How the selected branch's knowledge enters the trajectory:**
  - all branches run inside `Rei.exam()` from the same snapshot. Every branch's state changes, including witness
    statistics, are discarded at exam exit, and process caches must be transparent (no charge or decision depends on
    them);
  - the continuing trajectory then **re-runs the selected schedule outside the exam**, from the same pre-task state,
    at the same allowance. Determinism guarantees the same program. Its permitted reasoning-state updates (witness
    statistics) happen exactly as in a normal solve, and its accepted program goes through `Rei.learn` exactly as in
    a normal run;
  - unselected branches leave no persistent trace. This is checked by comparing the state fingerprint after the
    re-run with one from a run that never executed the other branches.
- **Later capability** is measured on every arm's exams with the **same fixed default solver** (FIXED, 1×), so
  differences come only from what was acquired.
- **Readings:**
  - ORACLE − FIXED: total cascade headroom (choice plus 6× computation);
  - ORACLE − FIXED-6×: the part due to *choosing* schedules rather than spending more;
  - FIXED-6× − FIXED: what extra computation alone buys during learning.

### 4.3 Measures

- **Per task:** the paired difference of each schedule against FIXED on hidden validity (beneficial, harmful or
  neutral), with visible fit, route and work per counter alongside.
- **Headroom:** net best-schedule headroom and losses on binding tasks (where schedules differ in outcome),
  reweighted by strata, per family, per level and phase. Also which stage found each solution.
- **Cascade:** acquired memories and vocabulary, their later reuse, and later exam solves per arm.
- **Predictability** (leave-one-family-out, development; never trained on trajectories containing the held-out
  family): can task-only features (registry block 0-63 plus REI-state features) predict the beneficial schedule better
  than always choosing FIXED? Measures: within-task schedule ranking, pairwise accuracy, and regret against the best
  tested schedule.
- **Integrity (all must be 0):**
  - the schedule-injection equivalence gate;
  - FIXED reproducing the corrected baseline row;
  - determinism on a replicated stratum;
  - exam state changes;
  - the unselected-branch fingerprint check;
  - budget violations;
  - schedules not summing to the allowance.

### 4.4 Cost estimate

- Static: 6 + 4 = 10 allowance units per task, about 360 × 100 reference s ≈ 10 CPU hours.
- Cascade: ORACLE about 6×, FIXED-6× about 6× and FIXED 1× of one trajectory, per development stream.

At CTX-1b pricing, the total is roughly $2-3 plus a smoke, on one instance type and CPU model.

## 5. Decision rule (development hypotheses; frozen before outcomes)

- **Advance to MBX-S1** (a learned schedule head on the shared code, against the fixed schedule, per-instance
  regression selection in the SATzilla style, and LinUCB) only if all of these hold:
  - net best-schedule headroom ≥ 8 hidden-valid binding tasks;
  - positive in ≥ 4 families, with none above 50 %;
  - a feature ranker beats FIXED on within-task regret;
  - integrity holds.
- **Advance to strategy-guided acquisition** if ORACLE − FIXED-6× ≥ 4 later exam tasks over the development streams.
  The gain must come from the *choice*, not the computation, and this holds even when static headroom is small.
- **Otherwise** record the negative, and keep the fixed schedule.

## 6. What S0 does not do

- **No witness scheduling.** It waits until backward-search coverage is understood (CARRY-1: the mechanism rarely
  fires); a selector cannot repair missing intermediate values, depth or operator coverage.
- **No resumable reasoning slices** (MBX-S2). Those need genuinely resumable stage state.
- **No interaction with MBX-A.** Activation stays CTX's ranking in every S0 arm.
