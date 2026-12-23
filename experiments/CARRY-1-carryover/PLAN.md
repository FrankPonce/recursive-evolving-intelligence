# CARRY-1: what carried over in CTX-1? Process warm-up vs acquired witness statistics (development plan)

Written 2026-12-19 and frozen at this commit, before any full CARRY-1 run.
- Requested by the advisor (Astra) after auditing CTX-1 at `17b7464`, relayed by the owner.
- Code:
  - `experiments/CARRY-1-carryover/run.py`;
  - `Rei.exam()`, `Rei.witness_stats()`, `Rei.load_witness_stats()`, `rei.solver.warm_process()`.
- Tests: `tests/test_solver.py::ExamTest` (3), `tests/test_context.py` (5); full suite 35/35.

## Why

In CTX-1, LOCAL scored **+10** over FRESH (cold starts +4), although LOCAL carries no concept or procedural knowledge
across sessions. Two candidate channels:
- **process warm-up:** engine caches outside REI's state (macfac feature vectors, value pools keyed by task inputs,
  lru caches). Lifelong arms ran in one long-lived process; every FRESH session started in a new one;
- **acquired witness statistics:** per-witness utility counters and recorded backward solution paths, which set the
  SEL-1 ordering prior. They accumulate in a lifelong REI and start flat in a new one. Astra's hypothesis: this is a
  rudimentary form of **strategic learning** (learning *how* to search), not only a nuisance.

CARRY-1 separates the two, measures the 10 s noise floor, and checks whether any other carry-over remains.

## Arms

Every arm uses CTX-1's LOCAL setting: vocabulary per session, recall within the session, no activation. No concept or
procedural knowledge crosses a session boundary. The arms decompose CTX-1's LOCAL − FRESH carry-over additively:

| arm | process | REI object |
|---|---|---|
| A | a new process per session, no warm-up | a new REI per session (= CTX-1 FRESH under the corrected protocol) |
| W | a new process per session, warmed generically by `warm_process()` | a new REI per session |
| B | one long-lived process, warmed first; it accumulates real tasks' caches | a new REI per session |
| D | as B | a new REI per session that receives the previous session's **witness statistics** |
| E | as B | **one REI for the whole stream** (= CTX-1 LOCAL under the corrected protocol) |

**E − A = (W − A) generic warm-up + (B − W) process history + (D − B) witness statistics + (E − D) other REI state.**

**What moves between sessions:**
- In D, only `Rei.witness_stats()`, the utility counters and solution paths, moves into the new REI. The certified
  witnesses themselves are identical in every REI: none is admitted or retired during a run (`adapt` is never
  called; tested).
- A new REI loads its preloaded memory corpus at session start, before any timed work.

**Strict exams:**
- Every learning-off task (cold start, L3, controls) runs in its **own** `Rei.exam()`.
- Five state components are fingerprinted before and after each exam task: witness statistics, other engine state,
  procedural store, vocabulary/library, other solver state.

**Deviation from Astra's 2 × 2 design, decided before freezing:**
- Astra asked for {cold, warm} × {reset, preserved}. The witness factor **does not bind**: at 10 s per task, two full
  sessions (S0A, S1A) recorded **0** backward solution paths, the only input of the witness ordering prior
  (`Genesis.witness_priors`). At 2 s they recorded 1.
- Preserved statistics would therefore be as flat as reset ones, and "cold + preserved" would duplicate "cold + reset",
  ADMIT-1's degenerate-control flaw.
- The witness factor is kept in one cell, D vs B, where it can bind if later sessions record paths; paths at each
  session start are reported.
- The process factor is split in two instead (W: generic warm-up; B: accumulated process history), because that is
  now the main suspect.

## Material, stream, protocol

- **The CTX-1 stream:** S0A, S1A, S2A, **S0B**, S3A, **S1B**, **S2B** (I/O hashes in
  `experiments/CTX-1-context/PLAN.md`). The material is reused deliberately: CARRY-1 explains CTX-1's numbers. Its
  results are a diagnostic, not evidence of transfer on fresh material.
- **Session protocol:** as CTX-1.
  - Cold start (returning contexts only): L1-L3, learning off.
  - Learning: L0 → L2, consolidating after each level.
  - Evaluation: L3 and controls, learning off.
- **Budget:** 10 s per task. **3 replicates** of every arm (identical configuration; the variation is wall-clock
  noise).

## Pre-freeze checks

**Local smoke:** S0A, S1A, S0B at 1 s, 2 tasks per level, 2 replicates.

- **First design** (A, B, C, D, E): 0 state changes during 180 exams, after the memory-corpus load was moved to
  session start. Before that move, 8 first-exam loads appeared as engine-state changes.

**Binding of the witness factor** (does anything accumulate to be preserved?):
- at 2 s per task, two full sessions (S0A, S1A) recorded **1** backward solution path, on 1 of the 15 witnesses;
- at **10 s, 0 paths** (S0A solved 23 tasks, S1A 17, none through a backward-witness path).

This is the reason for the design change above. It is also a finding in itself: REI's acquired witness-utility
mechanism exists but almost never fires in the current pipeline, so it is unlikely to explain CTX-1's +10.

**Smoke of the final design** (S0A, S1A, S0B; 1 s; 2 tasks per level; 2 replicates):

| check | result |
|---|---|
| state changed during an exam | 0 of 180, every component |
| reset arms start flat (A, W, B) | 12 / 12 |
| preserved arms start where they ended (D, E) | 8 / 8 |
| macfac vectors at session start | A 0; W, B, D, E 1,887 |
| errors | 0 |

## Measures

Per arm and replicate: L1-L3 hidden-valid solves over sessions 2-7 (primary), new contexts, returning contexts, cold
starts, controls, and the first session (S0A, where only warm-up can differ).

**Effects** are differences of replicate means over sessions 2-7:

| effect | contrast |
|---|---|
| generic warm-up | W − A |
| accumulated process history | B − W |
| witness statistics | D − B (expected ≈ 0 unless paths accumulate; paths reported) |
| other REI state | E − D |
| total carry-over (CTX-1's LOCAL − FRESH, corrected protocol) | E − A |

**Noise floor at 10 s:** per-arm standard deviation and range across the 3 replicates.

## Decision rules (frozen)

An effect is **detected** if its mean difference is > 0 and ≥ 2 standard errors (SE from the replicate SDs, n = 3).
It is called **robust** if it also exceeds both arms' replicate ranges. Otherwise it is "not distinguishable from
noise".

1. **Total:** E − A detected → CTX-1's carry-over is real under strict exams and replicates. Not detected → it was
   within noise.
2. **Warm-up artifact:**
   - W − A and/or B − W detected → a share of CTX-1's FRESH gap was process state, not learning.
   - Every runner then warms its workers (`warm_process()`). If B − W is detected, comparisons also use matched
     long-lived processes, or a new process per session for every arm.
   - CTX-1's record is annotated, not changed.
3. **Strategic learning (Astra's hypothesis):**
   - D − B detected → acquired witness statistics transfer. Next: a learned witness-selection study (static, global
     utility, contextual frequency, kNN, LinUCB; MBX later).
   - Not detected, with few or no recorded paths → the mechanism does not fire in REI's current pipeline. Making
     backward-witness search productive would come before any witness-selection study.
4. **Other REI state:** E − D detected → something else a lifelong REI keeps transfers. It is identified before any
   CTX re-run.
5. **Then CTX-1b** (separate plan): LOCAL, LOCAL+MEM+ACT and RAND under the corrected protocol (warm processes,
   strict per-task exams, replicates), on fresh material, with witness learning matched or measured per arm.

CTX-1's result and its frozen rule stand unchanged; CARRY-1 is recorded separately.

## Deviations from the advisor's request (stated before the run)

- **No deterministic operation budgets.** REI's components are wall-clock bounded throughout the engine, so an
  execution-count budget would mean changing the engine. Wall-clock noise is measured with replicates instead.
- **Arms:** A, W, B, D and E, instead of the 2 × 2, because the witness factor does not bind (above).
- **E added:** the lifelong REI under the corrected protocol, to test for residual carry-over (Astra's
  "whether any unexplained carry-over remains").

## Execution

- **Verda,** within the owner's $50 for the day. On-demand, deleted after the run, the watchdog armed.
- **One CPU.16V.64G machine,** 14 workers.
  - Jobs: 9 long-lived chains (B, D, E × 3) and 42 independent single-session jobs (A and W: 7 sessions × 3
    replicates each).
  - Each job runs in its own process (`max_tasks_per_child=1`).
  - Expected about 2-2.5 h.
- **Verda smoke first:** the same archive and command with `--smoke --secs 1 --reps 2`.

Command (archive root; `data/` holds the session I/O files):

```
python3 -I experiments/CARRY-1-carryover/run.py results/carry1/carry1.json --secs 10 --reps 3 --workers 14 \
  --stream S0A:S0=data/S0A-io.json,S1A:S1=data/S1A-io.json,S2A:S2=data/S2A-io.json,S0B:S0=data/S0B-io.json,S3A:S3=data/S3A-io.json,S1B:S1=data/S1B-io.json,S2B:S2=data/S2B-io.json
```
