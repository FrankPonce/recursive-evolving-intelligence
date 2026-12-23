# CTX-1b: does contextual procedural memory help, under matched and measured machine conditions? (draft plan)

Drafted 2026-12-19 after CARRY-1, at the advisor's request.
- **Status: draft, not frozen.**
- **Prerequisites:** BENCH-CAL first (`experiments/BENCH-CAL/PLAN.md`), then fresh material. The plan is frozen only
  after both, with the BENCH-CAL configuration and validity criteria written in.

## Why

CTX-1's positive result does not stand. Its FRESH baseline was anomalous: 18 against 27-31 in CARRY-1's corrected
replicates, most likely because those jobs ran slower. Its lifelong-arm differences are single runs inside a noise that
CARRY-1 showed can move a total by 3 or more.

The question CTX-1 asked is still open, and still the one that matters for lifelong learning: **does recalling and
temporarily activating relevant procedural memories, inside context-local vocabularies, help REI on later contexts,
especially returning ones, without hurting new ones?**

## What is unchanged from CTX-1

- The mechanisms:
  - W_search vs a private W_exec;
  - a dependency-complete procedural store;
  - recall;
  - bounded ACT/RAND activation (r = 4);
  - the within-context library;
  - the solver.
- Context-boundary oracle only. Identity oracle only in the descriptive RESTORE arm, if kept.
- The session protocol:
  1. cold start (returning contexts, learning off);
  2. learning L0 → L2 with consolidation;
  3. L3 and controls with learning off.
- Visible cases only; hidden cases score.

## What changes

| aspect | CTX-1 | CTX-1b |
|---|---|---|
| material | S0-S3, now tuned-on | **8 new two-session families, F0-F7**, written blind by Sonnet subagents from `brief-v3`; the implementer never reads tasks |
| exams | one leak (witness statistics) | **strict per-task `Rei.exam()`**, 5-component fingerprints (as CARRY-1) |
| processes | FRESH in new cold processes; lifelong in long-lived ones | **every arm in long-lived warmed processes** (`warm_process()`); FRESH = a new REI per session in such a process (CARRY-1's arm B) |
| scheduling | all 14 jobs at once; FRESH finished in the first 24 min | **session lockstep**: for each stream and replicate, all arms' session k run together, then session k+1 |
| cores | 14 unpinned workers on 16 vCPUs | **BENCH-CAL configuration** (pinned, one worker per physical core or the calibrated count); arm-to-core assignment randomized per wave |
| speed | not measured | **probe at every session start and end**, per-task wall, CPU time and timestamps, steal; outcome-blind flag-and-rerun rule |
| replication | one run per arm | **4 streams × 2 replicates** per arm (below) |
| analysis unit | task totals | **family blocks**: tasks inside one session are not independent (learning cascades) |

## Arms

| arm | vocabulary | recall scope | activation | role |
|---|---|---|---|---|
| FRESH | a new REI per session: local | session | none | absolute reference, now under matched conditions |
| LOCAL | per session | session | none | **baseline for the knowledge question** |
| LOCAL+MEM | per session | all | none | attribution: memory with direct recall, no activation |
| **LOCAL+MEM+ACT (P)** | per session | all | top-r recalled | **primary** |
| LOCAL+MEM+RAND | per session | all | r random, same scope | size-matched control for relevance |

ALL, MEM and RESTORE are dropped. CTX-1 answered their descriptive questions as well as a single run can, and each one
adds a chain to every wave. RESTORE can return in a later experiment if P passes.

## Material and streams

- **Families:** 8 new two-session families F0-F7, each with six hidden concepts and two complete task sets, A and B,
  with the same sizes as CTX-1: L0 12, L1 12, L2 20, L3 20, controls 10.
- **Authoring:**
  - written blind by Sonnet subagents from `brief-v3` and validated with `validate-v3.py`;
  - sealed under `D:\automata-eval\` with SHA-256 hashes recorded here before the freeze;
  - the implementer never reads them.
- **Streams:** 4 streams of 8 sessions. Families are split into two disjoint sets, {F0-F3} and {F4-F7}. Each set is run
  in two orders (a Latin-square pair), so every family appears early in one stream and late in another.
  - Order pattern for one stream: XA, YA, ZA, **XB**, WA, **YB**, **ZB**, **WB**. That gives 4 returning sessions, one
    more than CTX-1, because WB is added.
  - The second order for the same set permutes X, Y, Z, W.
- **Replicates:** 2 per stream and arm, identical configuration. Together with the 4 streams, this measures the
  run-to-run noise at the block level.

**Analysis blocks:**
- A **returning block** is one family's B session (cold start plus learning-phase L1-L2 plus L3) in one stream and one
  replicate.
- A **new-context block** is a family's A session after a stream's first session.
- Blocks are the unit for every paired comparison. Tasks inside a block are never treated as independent.

## Measures

**Per arm, stream, replicate and session:**
- L1-L3 hidden-valid solves (the CTX-1 / CARRY-1 measure);
- cold-start solves;
- controls;
- recall and activation counts;
- the ACT-vs-RAND manipulation check (activated sets differ);
- recorded witness paths at session start and end;
- **realized computation** per arm:
  - CPU seconds;
  - candidates enumerated;
  - backward operations;
  - recall executions;
  - retrieval time.

**Paired comparisons, per block:**
- wins, losses and ties;
- family-level effects (each family's mean over its blocks);
- cold-start recurrence;
- transfer to new contexts;
- controls.

## Decision rule (draft; final numbers fixed at the freeze, after BENCH-CAL measures the noise)

The primary contrast is **P − LOCAL**. Knowledge is the only thing they differ in.

**P is adopted** for new forks (the living lineage only after a separate commit) **only if all of these hold:**
1. **Returning contexts:**
   - Σ over returning blocks of (P − LOCAL) > 0;
   - P wins more returning blocks than it loses;
   - the mean block difference is at least 2 × the block-level SE, which is estimated from the replicate pairs
     (diagnostic; not a significance claim);
   - **and** at least 5 of the 8 families have a positive family-level mean.
2. **No harm on new contexts:** Σ over new-context blocks of (P − LOCAL) ≥ −(the noise allowance fixed at the freeze).
3. **No control degradation:** P's controls ≥ LOCAL's controls − 2 per stream on average.
4. **Validity:** BENCH-CAL criteria met (≤ 10% flagged sessions after reruns); manipulation checks pass.

**Attribution** (reported whether or not P passes):
- **Relevance:** P − RAND on returning blocks, with the same criteria as rule 1. Credited to relevance only if it
  passes; otherwise any gain belongs to bounded activation in general.
- **Activation:** P − LOCAL+MEM.
- **Absolute transfer:** P − FRESH and LOCAL − FRESH. Both are now measured under matched conditions. CARRY-1 predicts
  LOCAL − FRESH ≈ 0.

A negative result is recorded as such. Nothing is tuned on F0-F7.

## Witness learning

Witness learning stays as it is in every arm: no MBX, no witness selection. Recorded paths are reported per arm and
session. If they differ systematically between arms, that is reported as a mechanism difference, not hidden.

## Execution sketch (to be finalized with BENCH-CAL's numbers)

- **Jobs:** 5 arms × 4 streams × 2 replicates = 40 eight-session chains (FRESH runs as a chain of new REIs in one warmed
  process). In lockstep, that is 8 waves of 40 sessions.
- **Machines:** several identical Verda instances.
  - Every machine runs a balanced block: each arm present equally, and arms randomized to cores in each wave.
  - Never one arm per machine.
  - If BENCH-CAL finds instance-to-instance differences above 5%, streams are also counterbalanced across machines.
- **Estimated workload:** a session averages about 1,000 s of task wall time at 10 s per task, so 40 chains × 8 sessions
  ≈ 89 CPU-hours.
  - At 8 workers per machine on 4 machines, about 2.8-3.5 h, for an estimated $2-4.
  - The parallel exam runner (PULSAR-II, phase A), once validated, would shorten this; it is not a prerequisite.
- **Smoke tests:** a local smoke, then a Verda smoke (1 s per task, 2 tasks per level, all arms, every check), before the
  owner's go-ahead for the full run.

## Open items before freezing

1. ~~BENCH-CAL result~~ **done (2026-12-19):** CPU.16V.64G only, 8 workers pinned one per physical core, probes and validity flags as in `docs/methodology.md`. The noise allowance is still to be set from CTX-1b's own replicates. BENCH-CAL showed 0 differing attempts across 8 replicates on two tuned-on sessions, which is not a general zero.
2. Material authored and sealed (hashes recorded here), with the materialization report showing nothing dropped.
3. Final numbers in rules 1-3.
4. Whether deterministic work budgets are ready (REI-NATIVE / PULSAR-II). If they are, CTX-1b reports both budget
   types. If not, it runs on wall-clock budgets under BENCH-CAL conditions and says so.

## Material: authored, validated and sealed (2026-12-19)

- **Authors:** 4 independent Sonnet subagents, 2 families each, from `brief-v3` (sha256 `1d12c882…`) and
  `validate-v3.py` (`bc16a33a…`), both unchanged from CTX-1.
  - Each family had an emphasis theme for at least 3 of its 6 concepts, to keep families distinct: F0 positional, F1
    arithmetic and running computations, F2 value-condition selection, F3 neighbour and window operations, F4 set-like
    and multiset, F5 reordering, F6 conditional and piecewise, F7 aggregates folded back into lists.
  - The authors were told to read only the brief and validator, never earlier material or the repository, and to
    report only validator summaries. **The implementer has not read any task, concept or hidden case.**
- **Validation:**
  - 0 validator errors for every family, re-run independently after delivery;
  - the authors also checked the curriculum rules by script;
  - materialization (`experiments/CTX-1-context/materialize_sessions.py`, run with `python -I` outside the repository):
    **16 sessions × 74 tasks, nothing dropped.**
- **Sealed** under `D:\automata-eval\ctx1b\` (families, io, authoring, check), outside git.

| family | family JSON sha256 | session A io sha256 | session B io sha256 |
|---|---|---|---|
| F0 | b241289ddee360c3… | 5a75c52a87845f6b… | fde1c15c59ca985e… |
| F1 | b776e66ea2f4bf51… | 062f47aec6ccf9b7… | 1a3ad87329cfb4f6… |
| F2 | 145cbde0eb5acd4d… | e0959df50bd710b2… | 3b1b26c33efbaf23… |
| F3 | 0d5d818dd914c7be… | 612d03b5e3a0c431… | f1c9dd065a30c00c… |
| F4 | 7b9850d04955e4e5… | 9c4eeb9c1aae8bce… | 64c520d4712cf954… |
| F5 | 77f0c3b1e981034a… | c91aee01f89ccf8c… | a7db5b7aff0978cb… |
| F6 | 38f564b6e84ea451… | eeb4b9e5be57d31d… | 49c84f1e7d7e0335… |
| F7 | ef8472563a2cd4d2… | 6dd45a77cb411def… | fec7c8b82dd0eeae… |

**Freshness check** (blind; counts only; `D:\automata-eval\ctx1b\check\cross.py`; behaviour signatures on 40 fixed
inputs):
- **25 of the 832 F concept tasks (L1-L3, 3 %)** behave identically to a task in CTX-1's now-tuned-on S0-S3 families;
- 8 concept-task behaviours are shared between F families;
- level-0 steps and controls overlap more (87 across F and S), as expected for basic list operations.
- The 38 affected concept-task ids are listed in `check/overlap-ids.json` (sha256 `be4aca0936ba6064…`).
- **Pre-registered sensitivity analysis:** every decision-rule sum is also reported with these 38 tasks excluded. The
  rule itself uses all tasks.

## Runner (draft, 2026-12-19): `run.py`, `test_run.py`, `SMOKE.md`

Written by a subagent under the blindness rule: tuned-on dev material only, and the sealed folder is never opened. It
was reviewed, its unit tests pass, and the sealed paths are only built as strings.
- **Mechanisms:**
  - session lockstep through pickled per-session checkpoints, verified by fingerprint at every restore;
  - pinned workers with `require_cpu`, probes and flags;
  - `--rerun-flagged`, which restores the earlier checkpoint and reruns everything downstream;
  - balanced `--shard i/n` and `--merge`;
  - the block-level summary with replicate-noise SE, family means and the sensitivity block. Thresholds stay in a
    `DRAFT_RULE` dict.
- **Local smoke:** 5 arms × 2 dev streams × 2 replicates × 8 sessions:
  - 1,120 exams with 0 state changes;
  - 0 restore mismatches, 0 lockstep violations;
  - shard and merge, rerun and resume all checked.

**Decisions to settle before freezing** (from the runner's report):
1. **Block score:** L1-L3 over the learning and evaluation phases, with the cold start reported separately. The plan's
   block wording also mentions the cold start, so this must be fixed.
2. **SE for the rule:** replicate-noise SE (pooled replicate pairs) as primary, with the between-pairs SE reported.
3. **Second stream order:** the reversal WZYX, or ZWXY, which balances return lags.
4. **`--calib-thr`:** from BENCH-CAL at the same probe size (20,000).
5. **Lockstep scope:** within a shard only; with n = 4 machines, each machine gets 2 (stream, replicate) units with
   every arm.
6. **Counts:** candidates and backward operations are approximate runtime counts. Work mode (`rei/work.py`) has exact
   counters and should be used for computation reporting.

**Finding to resolve before freezing: realized computation differs by arm** (smoke at 1 s per task).
- Unsolved tasks took about 3.7 s of wall time in FRESH, LOCAL and LOCAL+MEM, against about 1.7 s with ACT and RAND.
- **Cause:** REI-best overshoots its small leftover budget (fixed candidate floors). With activated memories, bidir
  uses more of the budget and REI-best gets almost none.
- CARRY-1 shows the same overshoot (median 2.3 s at 1 s, 11.3 s at 10 s).
- This is a compute confound between arms, whatever the budget type.
- **Required before the freeze:**
  - measure it at 10 s in the Verda smoke;
  - choose a remedy: a hard per-task cap, removing or charging REI-best's fixed floors, or work budgets with every floor
    charged;
  - report realized computation per arm as a primary integrity measure.

## Advisor decisions (2026-12-19, Astra; they supersede the corresponding draft items)

1. **Budget:**
   - **A strict deterministic overall work allowance is a prerequisite for the primary run.** REI-best's unconditional
     minimum search sizes may not exceed it: whatever they need comes out of the allowance, and the task stops when
     the allowance is spent.
   - Retrieval, activation and the internal execution of learned abstractions are charged. Unused stage allocation
     passes forward.
   - Wall-clock timeouts remain only as emergency safety limits.
   - The existing overrun at 10 s is measured for the record.
2. **Cold start:** excluded from the primary L1-L3 block score, so no task is counted twice. Cold-start recurrence is
   a key secondary endpoint.
3. **Second stream order: ZWXY.** Each family then has return distances 3 and 4 across the two orders.
4. **Noise:**
   - replicate variability, order sensitivity and family variation are reported separately;
   - **under deterministic budgets, replicates must match exactly**, and any difference is investigated, not averaged;
   - the rule keeps the positive returning-context sum and **≥ 5 of 8 families positive**;
   - family and stream effects (including the two disjoint family sets) are reported without treating blocks of one
     learning trajectory as independent;
   - **new-context degradation allowance: at most 0.25 fewer solves per new-context block on average** (6 solves over
     24 blocks), a fixed engineering tolerance.
5. **Before the freeze, a development-only diagnostic on tuned-on material:**
   - **A:** Python under work budgets;
   - **B:** native under identical work budgets, which must be equivalent to A in search and learning trajectories;
   - **C:** native under a matched wall-clock allowance, measuring extra solves, acquired abstractions and downstream
     learning.
   - Then one primary backend and one primary budget are frozen, followed by the Verda smoke with every manipulation
     and integrity check reported before launch.
- **The existing overrun at 10 s, for the record** (CARRY-1, all 15 runs): 7,942 unsolved attempts with median wall
  **11.29 s**, 90th percentile 13.19 s, maximum 14.59 s. 4,495 of them ran over 10.5 s and 2,691 over 12 s.

## Runner updated to the advisor's decisions (2026-12-19)

- **`--budget work` is the default:** every session runs under `rei.work.work_mode`, so each task gets a strict,
  deterministic allowance of `--secs` reference seconds (rates `rome-7b12-1`, accounting v3). The session record keeps
  the work snapshot (counters, virtual seconds, number of exhausted tasks). `--budget wall` remains as an explicitly
  separate evaluation.
- **Second stream order:** ZWXY. **Rule 2:** mean new-context block difference ≥ −0.25 (`DRAFT_RULE`). **The block
  score** already excludes the cold start (phases learn and eval); cold-start recurrence is reported separately.
- **Local smoke under work budgets** (dev streams, LOCAL and P, 3 sessions, 1 replicate): 48 exams with 0 state
  changes, 0 restore mismatches, 0 lockstep violations, check passed, and work snapshots recorded per session.
- **Backend:** the native forward enumerator is equivalent to Python under work budgets (WORK-1 A/B: 24 solves and a
  2-session trajectory identical), so the choice of primary backend affects turnaround only. It is fixed at the freeze.

## Freeze candidates (2026-12-19; to be confirmed by the advisor and owner before the full run)

- **Backend: full native mode** (native enumerator, native execution including strict-v1, native pools, concept memo).
  It is equivalent to the Python reference under work budgets:
  - WORK-1: 24 solves and 2-session trajectories at 0.5, 2 and 10 reference s, identical on Verda;
  - runner level: 12 sessions with checkpoint restores, identical rows and work counters.
- **Budget:** `work`, 10 reference s per task (rates `rome-7b12-2`, accounting v5), with a strict per-task allowance.
- **Machine:** any CPU.16V.64G, with its CPU model recorded. Results do not depend on speed under work budgets. 8
  workers pinned one per physical core.
- **Replicates:** under deterministic budgets, identical replicates must match exactly, so replicate-pair noise is zero
  by design and cannot anchor the rule.
  - **Rule 1** is the positive returning sum, wins over losses, and ≥ 5 of 8 families positive. The replicate SE is
    reported descriptively, per the advisor's noise decision.
  - **Proposal:** 1 replicate per stream, plus one full determinism replicate of one stream for every arm. Any
    difference fails integrity and is investigated.
- **Speed flags:** recorded, but they do not trigger reruns. A rerun would be identical by construction. Integrity
  instead requires the determinism replicate to match.
- **Estimated compute:** about 7 s of wall per task at 10 reference s (WORK-1 Verda, native). About 13,000 task attempts
  ≈ 25 CPU-hours; 4 machines × 8 pinned workers ≈ 1-1.5 h; about $1.
- **Not yet native** (the next optimization, not a prerequisite): REI-best's Complete/Factorial enumerators, deduce,
  backward witness search.

## Verda integrity smoke (2026-12-19; dev streams only; `verda_smoke.sh`, logs in `smoke-verda/`)

- **Setup:** AMD EPYC 7B12; native backend; work budgets at 1 reference s; smoke tasks; 5 arms × 2 dev streams × 2
  replicates; two shards running concurrently, then merged.
- **Integrity:**
  - **complete:** 160 of 160 sessions;
  - **1,120 exams with 0 state changes** (every component);
  - **0 restore mismatches, 0 lockstep violations, 0 task errors**; the check passed.
- **Determinism:** **80 of 80 replicate groups identical** (rows and work counters).
- **Manipulation:** ACT and RAND activated different sets (counts 328 / 412 in the check).
- **Equal allowances:** total virtual seconds per arm 317.9-321.9, with every task's work charged.
  - Realized CPU differs: the ACT and RAND arms took about twice the task CPU of the others, for the same charged work.
  - Cause: activated memories with private dependency libraries run on the Python execution path (`lib` non-empty;
    native execution does not support private libraries yet). Their Python executions double: 511 k against 257 k.
  - This costs time, not fairness. Dependency-complete native execution of learned abstractions would remove it.
- **Flags:** all sessions are flagged (CPU/wall < 0.9 from 8 workers plus 2 coordinators on 8 cores; probe medians
  per shard). Under work budgets flags are informational: results do not depend on speed, as determinism confirms.
- **Process note:** the first smoke attempt never started (a shell syntax error in an inline remote command) and sat
  idle for 43 min until its deadline. Remote steps are now committed scripts, and the launcher detects a dead job
  within about 30 s and logs progress every 2 min.

## Readiness for the full run

**Ready, pending the advisor's and owner's go-ahead on the freeze candidates above:**
- native backend, work budget of 10 reference s, rates `rome-7b12-2`;
- 1 replicate per stream plus one full determinism replicate of one stream;
- rule 1 = positive returning sum, wins over losses, ≥ 5 of 8 families positive; new-context allowance 0.25 per block;
  controls margin 2 per stream.
- The sealed material is verified by hash (`verify_sealed.py`: 16 of 16).
- **Before launch:** write the final numbers into the frozen PLAN and commit the frozen runner. Smoke the full command
  on one machine. Check each machine's job log 2-3 min after start and at mid-run.

## Frozen (2026-12-19; advisor-approved configuration; supersedes the draft rule above)

Approved by the advisor (Astra) on 2026-12-19: "Finalize, freeze and launch CTX-1b after the final command-level
integrity smoke." The solver does not change during the experiment. Nothing was tuned on F0-F7.

**Configuration**
- **Backend:** full native (native enumerator, native execution including strict-v1 and private dependency libraries,
  native pools, concept memo), the code at the freeze commit.
- **Budget:** deterministic work budget, 10 reference s per task. Rates `rome-7b12-2`, accounting v5, strict per-task
  allowance.
- **Streams:** `make_streams` on the sealed io directory: F0-F3 and F4-F7, orders XYZW and ZWXY. That is 4 streams of 8
  sessions: `F0-F3:XYZW`, `F0-F3:ZWXY`, `F4-F7:XYZW`, `F4-F7:ZWXY`.
- **Replicates:** 1 per stream (primary).
- **Determinism replicate:** one prespecified extra replicate of `F0-F3:XYZW` for all 5 arms. It is the first stream in
  design order and was chosen before any F outcome existed. It is excluded from every performance aggregate and is
  compared for integrity only.
- **Machines:** 4 Verda CPU.16V.64G; `--shard i/4`, 8 workers pinned one per physical core.
  - Each shard holds one primary stream with all 5 arms, so arm assignments are balanced.
  - The determinism unit runs on the machine after its primary's ((primary shard + 1) mod 4), so that machine carries
    two units. This changes wall time only, not results.
- **Overlap exclusion at merge:** `--exclude-ids` with the sealed `check/overlap-ids.json` (38 ids, sha256
  `be4aca09…`).
- **Command** (remote, committed script `verda_ctx1b.sh full I`):
  `run.py results/ctx1b --streams streams.json --secs 10 --reps 1 --backend native --budget work --workers 8 --det-stream F0-F3:XYZW --shard I/4`.

**Decision rule (P = LOCAL+MEM+ACT, primary contrast P − LOCAL)**

P is adopted for new forks only if all of these hold:
1. **Returning contexts** (16 blocks: 4 per stream):
   - Σ (P − LOCAL) > 0;
   - P wins more blocks than it loses;
   - at least 5 of the 8 families have a positive family-level mean.
   - The replicate SE is descriptive only: identical replicates match exactly under work budgets.
2. **No harm on new contexts** (12 blocks: 3 per stream): Σ (P − LOCAL) ≥ −0.25 × 12 = −3. At most 3 aggregate lost
   solves.
   - With unequal replicate counts, sums run over the replicates present. A missing replicate is never counted as zero;
     the determinism replicate never enters.
3. **No control degradation:** P's controls ≥ LOCAL's controls − 2 per stream on average.
4. **Manipulation check (ACT vs RAND):** different activated sets on ≥ 50 % of eligible paired tasks.
   - A task is eligible when both arms activated at least one memory.
   - Reported with it: the eligible count, only-ACT / only-RAND / neither counts, mean activation cardinalities, and
     whether both arms had comparable opportunity (means within 10 %).
5. **Integrity** (every count must be 0):
   - exam state changes;
   - restore fingerprint mismatches;
   - task errors;
   - trajectory inconsistencies;
   - lockstep violations;
   - budget violations (a task spending more than the allowance plus one batch, 0.05 reference s);
   - missing dependencies (store rejections);
   - determinism replicate missing pairs;
   - determinism replicate differing pairs. A pair must match in every row (outcome, route and program hash), every
     budget counter, and the end-of-session 5-component state fingerprint with wall-clock audit stamps removed.
6. **Speed flags** are informational under validated deterministic work budgets. Wall-time comparisons would still need
   matched hardware; none are claimed.

**Attribution** is reported whether or not P passes: P − RAND on returning blocks (rule 1 criteria), P − LOCAL+MEM,
P − FRESH and LOCAL − FRESH. A negative result is recorded as such.

**Changes made at the freeze (runner only; the solver is untouched)**
- The rule constants are in `run.py` (`DRAFT_RULE`, status FROZEN). The summary key is `FROZEN rule evaluation`.
- Per-solve virtual spend is recorded for the budget-violation check.
- The determinism replicate is in the design (`--det-stream`), with exact coverage checked in the summary and in
  `determinism_check.py`.
- **`fingerprint_end_det`:** the state fingerprint without write-only wall-clock audit stamps.
  - The first local determinism smoke showed identical rows, programs and counters. The "other engine state" hash still
    differed in every pair, only through `history[].time`, `vocabulary.*.created`, `architecture[].at` and
    `identity.born`, which are epoch floats.
  - No code reads them; the engine's consumed `born` fields are integer trial counters.
  - With them removed, 9 of 9 pairs are identical. The original fingerprint is kept for the restore check.
- **Local smoke** (dev streams, 3 arms, 3 sessions, determinism replicate): every integrity count 0; determinism 9 of 9
  identical with exact coverage; `test_run.py check` passed.

## Final command-level smoke and launch (2026-12-19)

- **Final smoke** (`verda_ctx1b.sh smoke`, freeze commit `d9e8a5d`): one CPU.16V.64G, AMD EPYC; the frozen command on
  the dev streams with smoke tasks at 1 reference s, all 5 arms, plus the determinism replicate of `S0-S3:XYZW`.
  - **Complete:** 120 of 120 sessions; **840 exams with 0 state changes**.
  - **Integrity:** every failure count 0, including budget violations and missing dependencies.
  - **Determinism:** 40 of 40 pairs identical (rows with program hashes, budget counters, state fingerprints), with
    exact coverage.
  - **Sealed material:** 16 of 16 hashes verified on the remote machine; the F streams file built.
  - **Manipulation (dev):** 164 of 206 eligible tasks differed. `test_run.py check` passed.
  - Activation arms used about twice the task CPU for the same charged work (185-206 s against 98-102 s). This costs
    time only; results do not depend on speed under work budgets. Recorded, not optimized (the solver is frozen).
  - Wall time 5.6 min; about $0.38.
- **Full run launched at 16:33** on 4 CPU.16V.64G (`verda_ctx1b.sh full 0..3`). Every machine verified the sealed hashes
  (16 of 16) before starting.
  - Shard 1 carries the determinism unit (10 jobs); the others carry 5. Every shard holds each arm equally.
  - Watchdog hard stop 21:30; launcher deadline 290 min.
