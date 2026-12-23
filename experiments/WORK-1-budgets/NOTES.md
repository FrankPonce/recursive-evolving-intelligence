# WORK-1: deterministic work budgets, validation notes (development; tuned-on material only)

Implementation: `rei/work.py`, a virtual clock driven by work counters; design in
`docs/research/work-budgets-design.md`, revision of 2026-12-19. Tests: `tests/test_work.py` (2).

## Determinism of single solves (`det.py`)

- **Setup:** S0A, first 16 tasks, 1.0 virtual second each, each solve in its own `exam()`.
- **Processes:** 3, with PYTHONHASHSEED 1, 2 and 3. Two were warmed and one cold, and they ran concurrently, so each
  loaded the others.
- **Result: identical in all 3.** For every task, the same `via`, the same program (digest) and the same counters.
  This covered 7 deduce solves, 5 bidir, 1 conceptgraph, and 2 unsolved tasks that used their whole budget.

## Determinism of a full learning trajectory (`traj.py`)

- **Setup:** S0A then S0B under CARRY-1's `run_session`: cold start, learning L0-L2 with consolidation, L3 and
  controls in strict per-task exams. 0.5 virtual seconds per task, LOCAL lifelong REI.
- **Processes:** 2, with PYTHONHASHSEED 5 (warm) and 9 (cold), concurrent.
- **Identical:**
  - all 200 rows (phase, task, via, fit, hidden_ok);
  - the learned library hash;
  - every counter (88.7 virtual seconds in total);
  - the witness statistics;
  - the procedural store;
  - the vocabulary/library and other solver state.
- **Different only in timestamps** (`statediff.py`): history entries' `time` and memory entries' `created`, both written
  with `time.time()`.
  - The only decision that reads `created` is `reasoning.recognition_prior`. It takes the newest entry of kind
    recognition-prior, which these runs never create.
  - Its order would be the same anyway, since entries are created in the same sequence.
  - Trajectory comparisons therefore exclude these two timestamp fields.

## Not yet done (next steps of the design)

- **Rate calibration** on the BENCH-CAL standard machine. Rates are still provisional, which does not affect
  determinism.
- **The development experiment** comparing wall-clock REI with work-budget REI at the calibrated budget.
- **Dependency-complete charging of learned abstractions' inner visits** (with native integration). Named entries are
  currently charged through their nested `execute` calls.
- **The native enumerator inside REI**, which needs macros, learned operators and REI's real configurations.

## Accounting v2 and the strict allowance (2026-12-19, after Astra's review)

- **Exact node visits for reference executions,** taken from the kernel's own meter instead of size(program).
  - Tests (`tests/test_work.py`, 6 in total):
    - higher-order bodies are charged per element (+4 visits per extra element for a 4-node body);
    - a failing evaluation is charged the nodes it visited;
    - a named abstraction is charged exactly its body's visits plus the call node and its input (+2), through its own
      metered execute call.
  - **Python fallbacks inside the native enumerator** call the same operator functions, so a learned abstraction's
    nested execute is charged identically in both implementations.
- **Strict per-solve allowance:**
  - `Rei.solve` sets a virtual-seconds ceiling, and the charge that crosses it raises `WorkExhausted`, a BaseException
    so engine code cannot swallow it;
  - the solve returns no program, and overshoot is at most one charge event (tested: ≤ 0.01 virtual s at a 0.5 s
    allowance);
  - this removes REI-best's overrun past its budget: its fixed candidate floors now spend from the allowance and stop
    there.
- **Bug found and fixed while testing:** the uncharged element-function pool build still checked the allowance, so a
  cold process exhausted its first bidir stage inside the pool build. The pool build now also suspends the limit
  (regression test). Afterwards, 16 tasks were identical across a warm and a cold process (hash seeds 11 and 12), and
  the 2 unsolved tasks stopped exactly at their allowance.
- `ACCOUNTING_VERSION = 'v2'`. The structural clock-read counters are documented as an interim proxy that must be
  re-versioned if a stage's clock checks move.

## A/B: Python vs native forward enumerator under identical work budgets (2026-12-19; `ab.py`; tuned-on material)

- **Native integration:** `rei.native_enum.NativeEnumerator` is selected with `rei.solver.BIDIR_ENUMERATOR`. It
  reproduces `Enumerator.run`:
  - a clock read before every batch of 64 candidates, levels completing when their generator is exhausted, and
    re-traversal on resume;
  - `trials` and the M1 cache `_vc` (backward search's behaviour table), in insertion order;
  - identical work charges.
- **Accounting v3:** inside `Enumerator.run`, the allowance is checked at batch boundaries, so both backends cross it
  at the same point. Overshoot inside enumeration is at most one batch.
- **Single solves:** S0A, 24 tasks, 1.0 virtual second each.
  - First run: 1 task differed by 8 executions and 8 visits. Python's constructor seeds the seen-set by executing the
    identity program on each input; the adapter now charges that seeding identically.
  - **After the fix: 24 of 24 identical** in stage, program and every budget counter. This covered deduce, bidir,
    conceptgraph and exhausted tasks.
- **Full learning trajectory:** S0A then S0B under `run_session` (cold start, learning with consolidation, strict
  exams), 0.5 virtual seconds per task.
  - **Identical: 200 rows, the learned library hash, and every budget counter** (visits_actual is recorded only and is
    excluded).
- **End-to-end time, same work** (laptop, throttled, two processes concurrently): Python 397 s, native 380 s, **only
  about 4 % faster**.
  - At these budgets the forward enumerator is a small share of REI's time. Deduce, REI-best and the metered reference
    executions dominate.
  - The work meter itself is expensive: the kernel's `_meter` JSON-encodes every node output to count bytes.
  - Profiling and native migration of deduce, and a cheaper visit counter, come next. A clean measurement needs a
    calibrated machine.

## Rate calibration (2026-12-19; `calibrate.py`, `fit_rates.py`, `results/`)

- **No Genoa machine was available.** FIN-02 had no 16-vCPU capacity, then gave Milan (7B13). FIN-01 gave Rome (7B12)
  five times. `require_cpu` refused each wrong machine before any timed work; the attempts cost about $0.03.
  - Under work budgets, results do not depend on the machine; rates only define what a "reference second" of work is.
  - So the calibration ran on **AMD EPYC 7B12 (Rome), CPU.16V.64G FIN-01**, recorded as the calibration reference.
    Genoa remains the standard for wall-clock comparisons.
- **Data:** 8 tuned-on sessions (S0A-S3B) at 10 s per task in parallel, pinned one per physical core, Python path,
  counting-only work mode. 592 solves; 15.4 min.
- **Fit** (non-negative least squares, floors at a quarter of the provisional rates): **R² 0.949**, virtual/wall per
  solve median **0.994** (p10 0.902, p90 1.176). 5,830 s wall against 5,847 s virtual.
- Generated, structural and retrieval sit at their floors, so that work is never free.
- **Adopted** as `RATES_VERSION = 'rome-7b12-1'`. The overshoot test bound is now one enumeration batch (≤ 0.05 virtual
  s), per v3 accounting.

## Native reference execution, accounting v4-v5, concept memo (2026-12-19)

- **v4: counting copy of `execute`.** `rei.work.counting_execute` is an exact copy of the kernel's execute that counts
  nodes where the meter does, without the meter's per-node serialization. Corpus: 507,536 evaluations, **0
  mismatches** in outputs, errors and node counts (`counting_equiv.py`); ×1.18.
- **Native reference execution** (`rei/native_exec.py`, `rei.work.NATIVE_EXEC`): `Kernel.execute_one` is re-entrant,
  returns exact node counts and re-raises original exceptions.
  - Only operators whose function is the identical object captured from REI's clean search context run natively;
    learned and strict-wrapped operators run their Python functions.
  - Corpus: **0 mismatches, ×8.3** (`native_exec_equiv.py`).
  - In a real trajectory, 61 % of executions ran natively.
- **v5: every module's own execute binding is charged.** The profile showed that semantic memory, the concept graph,
  backward search, witnesses and genesis execute through their own `from .cosmos import execute` bindings, which v1-v4
  never charged. That was unbudgeted computation, which the advisor's rule forbids. v5 patches every loaded `exnihilo.*`
  and `rei.*` module whose `execute` is the kernel's.
  - The rates fitted before v5 are therefore stale; recalibration is running.
- **Concept memo** (work mode only): `concept_graph.learn_concept` is a pure function, and REI-best rebuilt the concept
  graph from scratch on every call.
  - It is now memoized with its exact sequence of work charges, which a hit replays. Budgets and the exhaustion point
    are identical; only computation is saved (recorded as memo_hits and memo_saved_executions).
  - With vs without the memo: 24 solves identical.
- **A/B under v5, same rates:**
  - Python and native (enumerator plus execution): 24 solves identical;
  - Python without the memo vs native with it: the 2-session trajectory is identical (200 rows, library, counters).
  - **End-to-end wall: ×1.04-1.07.** The profile is still dominated by REI-best's concept graph and Python-side work.
    Next comes re-profiling under the recalibrated rates.

## Recalibration under v5 (2026-12-19)

- Same design as before: Rome 7B12, FIN-01, 8 tuned-on sessions at 10 s, 592 solves, 15.2 min.
- **Fit: R² 0.973, virtual/wall median 1.00** (p10 0.943, p90 1.186). That is tighter than v4's 0.949, now that
  REI-best's executions are charged.
- **Adopted as `rome-7b12-2`.** Results: `results/cal-rome-7b12-v5.json`, `results/fit-rome-7b12-v5.json`.

## Concept memo keyed on stable operator identity; first real end-to-end gain (2026-12-19)

- **Memo misses fixed.** The memo missed on every REI-best call because strict mode re-wraps every operator on each
  context entry, so function identities never repeated. Keys now use `_fid`: a strict wrapper is identified by its
  wrapper code plus the identity of the function it wraps, read from its closure.
  - With vs without the memo: 24 solves identical; 16 s against 24 s, including about 10 s of setup.
- **Trajectory under the calibrated v5 rates** (S0A then S0B, 0.5 reference s per task): Python without the memo against
  native enumerator plus native execution plus the memo.
  - **Identical:** 200 rows, the learned library, every budget counter.
  - **Wall: 116 s against 81 s, ×1.44 same-work speedup** (laptop; both processes concurrent).

## Memo fixes and dependency-scoped keys (2026-12-19, after Astra's review)

- **Strict diagnostics replayed.** During a memo miss, strict.COUNTS and strict.DETAIL are logging copies, so their
  increments enter the same ordered event log as the charges, and hits replay them. Tested under strict-v1 with
  DETAIL on: a hit adds exactly the miss's increments.
- **Nested engine meter.** `counting_execute`'s active-meter fallback uses the captured reference interpreter, not the
  patched binding, so it cannot recurse. Regression test.
- **Native strict-v1 execution:** native only where no strict check fires; everything else aborts to Python before any
  side effect. Corpus plus fuzz: 707,536 strict evaluations, 0 mismatches (values, errors, nodes, COUNTS, DETAIL); 1.5 %
  aborted; ×4.5-4.9.
- **Kernel lookup cache:** keyed on raw function identities, with entries keeping their functions alive so ids are not
  recycled.
- **Dependency-scoped memo keys.** The memo missed on 6,523 of 10,554 calls in a trajectory, because its key held the
  identity of every operator and any library change invalidated everything. Keys now hold only the operators a concept's
  program can execute: transitively through named entries' bodies and their private-library programs, with strict
  wrappers unwrapped and named entries identified by body.
  - On the S0A+S0B trajectory, Python with vs without the memo: **identical rows, library and counters; 10,465 memo hits
    saving 552,468 executions; wall 121 s → 38 s (×3.2, laptop).**

## Native pool builds; ×3.3 trajectory (2026-12-19)

- **Native pools.** Element-function pools were rebuilt on every operator-table change: 12 builds, about 32 s per
  trajectory under the profiler. The rebuilds are genuine, because learned list operators apply to list-valued element
  programs (pool sizes 79 vs 61 with three learned operators).
  - `rei_native.Enumerator.run_capped` reproduces `_CappedMini`: it stops at the candidate that reaches the cap,
    without keeping it.
  - `pools_equiv.py`: identical pools with and without learned operators; ×6.6 and ×2.2.
  - Used in work mode when native execution is on and strict mode is off. Pool builds stay uncharged.
- **The native enumerator takes `python_only`.** Operators not identical to the validated originals run their Python
  functions, so name-based native mapping cannot misapply under learned or strict tables.
- **Trajectory, current code** (S0A+S0B, 0.5 reference s): Python reference without the memo vs full native mode.
  **Identical** rows, library and counters. **Wall 123 s → 37 s, ×3.31** (laptop; the two runs concurrent).
  Verda timing follows.

## Definitive timing on Verda (2026-12-19; `ab_timing.py`, `timing_job.sh`; `results/timing-v5/`)

- **Setup:** Python reference vs full native mode (native enumerator, native execution including strict-v1, native
  pools, concept memo) under identical work budgets. S0A then S0B, LOCAL lifelong REI. Each arm pinned to its own
  physical core on an AMD EPYC 7B12, CPU.16V.64G.
- **Identical at every budget:** rows, learned library and every budget counter.

| budget (reference s per task) | Python wall | native wall | trajectory speedup | solve-time speedup |
|---|---|---|---|---|
| 0.5 | 573 s | 231 s | ×2.49 | ×2.49 |
| 2 | 738 s | 342 s | ×2.16 | ×2.17 |
| 10 | 1,727 s | 1,046 s | ×1.65 | ×1.65 |

- **Baseline** (the earlier commit, before dependency-scoped memo keys and native pools; `results/timing-baseline/`):
  ×1.38 / ×1.29 / ×1.31, also identical at every budget.
- **The advisor's targets (about 3× trajectory, 5× solve time) are not reached at 10 s.**
- **At 10 s the profile is dominated by** the REI-best searches' Python `ResumableEnumerator` subclasses
  (`construction.CompleteEnumerator` / `FactorialEnumerator` via `guidance.ContextualEnumerator`, about 38 s per 24
  tasks), deduce (about 23 s) and program-size checks.
- **Next optimization, recorded:** native versions of those enumerators. They need native strict higher-order
  evaluation with exact diagnostics inside rejected bodies, Complete's extra last-argument-input candidates, and
  adjacency tiers. Per the advisor, this does not block research: diagnostic C and CTX-1b proceed.
