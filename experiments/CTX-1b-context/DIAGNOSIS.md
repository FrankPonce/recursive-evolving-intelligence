# CTX-1b integrity diagnosis (2026-12-19; DIAGNOSTIC, on spent F material; the CTX-1b verdict is unchanged)

Approved by the advisor after the CTX-1b result: diagnose the two integrity failures without rerunning CTX-1b as a
confirmatory test. Tools: `diag/replay.py` replays a worker process's exact session history from the CTX-1b records
and checkpoints in one process, with per-task work and an optional charge-event trace (counts, hashes and code
locations only; no task content printed). Private outputs are in `D:\automata-eval\ctx1b-diag\`.

## 1. Determinism: charged work depended on the worker process's history

**Reproduction.** Pair LOCAL+MEM, `F0-F3:XYZW`, session 2 (replicate 0 on machine 0, replicate 1 on machine 1).
The records give each worker's prior sessions:
- replicate 0 ran as the first session of a fresh worker;
- replicate 1's worker had already run LOCAL+MEM session 1 (identical content) and LOCAL `F0-F3:ZWXY` session 1.

| condition (laptop, v5 accounting) | budget counters |
|---|---|
| A: fresh process | **identical to Verda replicate 0** |
| B: replicate 1's exact history replayed | **identical to Verda replicate 1** |
| C: concept memo disabled, fresh | identical to A, task by task: the memo replay is exact |
| D: the same session run twice in one process | identical to B |

Rows, programs and learned state (fingerprint without wall stamps) are identical in all four conditions. The
counters reproduce across machines exactly (EPYC 7B12 on Verda, a laptop here): work budgets are machine-independent,
and the dependence is on process history alone.

**First divergence** (ordered charge events, compared on counter and amount):
- **Where:** the first differing task is task 4 (`F1-A-L0-04`). A exhausts at 10.017 reference s; D finishes
  unsolved at 9.863 without exhausting.
- **The event:** at virtual second 9.826, A executes `cosmos.outputs` in a `search.Enumerator` constructor, while D
  continues the typed forward slice.
- **The deeper stack:** A was building `typed.row_pools`
  (`reasoning._decompose` → `typed.row_pools` → `_CappedMini.run`, charged `_try`).
- **Why the build was charged:** `typed.row_pools` caches its result per process, keyed by the operator set. That set
  includes the session's learned vocabulary, so the first task in a process to meet a new set paid for the build. A
  process that had already met the set (D, and replicate 1's worker) skipped it. The two runs then reached the
  allowance at different points.

**The same pattern, found by inspection:** `macfac.encode` (REI-best's macfac-v1 stage) executes every not-yet-encoded
memory variant inside the solve, charged, and caches the vectors per process in `macfac._CACHE`. `warm_process`
encodes only the preloaded corpus; memories learned during a stream were paid for by whichever task first met them in
a process. The engine itself documents encoding as a storage-time cost, reported separately from task budgets
(`storage_execs`).

**Other process-wide caches checked** (none charged on REI's path):
- `search._POOLS`: already uncharged since WORK-1.
- the concept memo: an exact replay.
- the kernel caches: no charges.
- `backward._LEN_REL`: operator calls, uncharged.
- `cosmos.outputs_of` / `expanded`, `memory._CONDS`: not on REI's path.
- `pulsar._SLEEP`, `cosmos._SEEN`: identity-checked memos with no charge difference.

**Fix (accounting v6, `rei/work.py`):**
- `typed.row_pools` and `macfac.encode` are uncharged, like pool builds. Their calls are recorded
  (`cache_build_calls`).
- Work units are integer fixed point (rates in 10⁻¹¹ reference s; the calibrated rates are exact), so the allowance
  comparison has no floating-point boundary effects.
- An acceptance guard: a solve whose spend exceeds its allowance returns no program (`over_allowance_returns`).
- Per-solve records (`meter.solves`: spend, exhausted, program).

**Verification under v6** (same pair, four process histories: fresh; replicate 1's history; the same session run
twice; an unrelated history of LOCAL+MEM+ACT `F4-F7:ZWXY` session 4 and FRESH `F0-F3:ZWXY` session 2):
- Every budget counter is identical across all four.
- All 74 per-solve records (exact integer spend, exhaustion, program) are identical across the fresh, replicate-1-history and same-session-twice processes (`meter.solves`; 54 exhausted, 18 programs).
- The largest spend in the session is 10.001 reference s (v5 had 10.017, where the row-pool build fell inside a batch).
- Rows and state fingerprints are identical to each other and to v5.
- Python and native backends are identical under v6: 24 of 24 solves at 2 s (rows and counters; WORK-1 `ab.py`).
- Regression tests (`tests/test_work.py`, 16 tests pass):
  - cache builds inside an allowance charge nothing;
  - the integer units are exact;
  - the acceptance guard and the per-solve records.

## 2. Budget overshoot

- **Mechanism.** Inside enumeration the allowance is checked at batch boundaries. A Python batch is 64 candidates per
  live world between clock reads; a native batch is 64 candidates. A batch's cost depends on its candidates'
  executions, so the 0.05 reference-s bound assumed at the freeze was not guaranteed. The advisor's reading was
  correct.
- **Outcomes.** In the replayed session (74 tasks), every task that went past 10.0 reference s was exhausted and
  returned no program. Solved tasks spent at most 2.80 s. The code agrees:
  - a batch that crosses the allowance raises at the next check, including the `finally` check at the end of
    `Enumerator.run`, so a solution found in that batch is discarded;
  - v6's acceptance guard makes this hold by construction (0 over-allowance returns in every v6 run).
- **Not yet changed:** an exact candidate-level stop. It needs the native enumerator to stop mid-batch at the candidate
  whose charges cross the allowance, with nested Python fallbacks included. That is Rust work, to coordinate with the
  native Complete/Factorial port. Until then, v6 records each solve's spend exactly, and integrity should be stated as
  "no program returned past its allowance", with the overshoot distribution reported.

## 3. Requirements status (the advisor's list)

1. **Memo conditions:** disabled, cold, warm and unrelated-history all done. The memo is exact; the history dependence
   came from the two caches above.
2. **Ordered charge trace and first divergence:** found.
3. **Deferred enforcement:** inspected. The batch bound is data-dependent, as stated above.
4. **Per-task records:** v6 records per-solve spend, exhaustion and program. The runner should add them to every row in
   the next experiment.
5. **Fixed-point integer accounting:** done (v6).
6. **Full-budget adversarial regression across process histories:** done on the failing pair at 10 reference s (four
   histories) plus the unit tests. Still to do: a dev-material harness that checks this for every arm, including
   activation, checkpoint restores and large libraries, before the next confirmatory run.
7. **Solutions past the allowance:** none in the replayed session; impossible by construction under v6. Downstream
   learning could not have been affected by an over-allowance solution, because none was returned.

CTX-1b's verdict stands. The v6 fix makes future runs deterministic across process histories. It does not
retroactively validate CTX-1b's integrity.
