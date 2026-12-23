# Audit fixes: what the Verda job decides (written before any result)

Findings: `docs/audit/2026-12-22-full-audit.md`, D6 to D9 and O9. Development material only.

## The change

Under `rei.exam()` a task's result and allowance no longer depend on earlier tasks, their order or the worker count:

- META1V2's work bank stays out of exam tasks, so a benchmark task gets no bonus from earlier savings;
- the lazy memory load is done on entry and charged to no task;
- LIB-BOUND's counts are restored after an exam (lifelong mode).

This is a correctness fix. **It is adopted even if the score drops**: the scoreboard (dev592, dev83, SM55, work 10 s, 8 workers,
main af68c25 against this commit, each with its own native build) is information, not a gate, and the new numbers become the
scoreboard of record. Every task whose outcome changed is listed.

## The merge gate: both default profiles (seq-8192, accounting v8, native3, work 10 s)

| | reference | must be identical to it |
|---|---|---|
| independence, single-shot: all 724 tasks (dev592, dev83, SM55) | 8 workers, hash seed 0 | 4 workers; the task order reversed; the three sets run separately (the scoreboard runs) |
| Gate 0, single-shot: the same tasks | the same run | 1 worker, seed 0; 8 workers, seed 1; 1 worker, seed 1; the list cut in two, each half in new processes |
| Gate 0, lifelong with learning: 8 streams x 4 sessions, up to 4 tasks per level | 8 processes, seed 0 | 1 process, seed 0; 8 processes, seed 1; 1 process, seed 1; every stream committed in the middle and continued by a new process |

Compared: every field of every row except labels (arm, source file, the input's level tag, worker id), wall time, CPU time and memory. Lifelong rows
also carry hashes of the library and of LIB-BOUND's state, and the work counters.

**PASSED** only if no row differs, none is missing, no row or process has an error, every worker ran native3 from this tree's
Rust sources, all runs record one commit, the two hash seeds demonstrably took effect, and no native fallback is unexplained.
Explained means one of three reasons that follow from a task's data (`EXPLAINED` in `gate.py`): a witness without DSL programs,
more than 63 distinct inputs, an output that cannot be serialized. Any other reason fails and is named with its count. **Any differing row is a defect to report**, with
`differ_*.json` as the evidence.

Control: the code before the fix, 8 workers against 1, on the same single-shot tasks. It must differ; otherwise the gate could
not have caught D6. In the smoke run (few tasks, 1 s) a missing difference is only noted, and the scoreboard runs are not compared
with the gate runs.

## Not covered

Wall budgets and the portfolio (serial under a work budget); the Python backend; Windows.
