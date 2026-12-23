# REI-NATIVE: native computational core (proof of concept)

Proposal: `docs/research/rei-native-pulsar2-proposal.md` (phase D). **The Python kernel stays the trusted reference.**
Nothing here is used by any experiment until two conditions hold: it passes differential testing, and REI's budgets are
deterministic (phase B). Under wall-clock budgets, a faster kernel changes results.

## Contents

- `rei_native/`: a Rust crate (PyO3 0.23, abi3 for Python ≥ 3.12) built with maturin.
  - `Kernel(cosmos.OPS, cosmos.HIGHER)` reproduces `exnihilo.cosmos.execute` exactly:
    - **checks, in Python's order:** input bounds; size and shape; static type inference; evaluation with fuel (256
      node visits, depth 24, every node output bounded); the output-kind check;
    - **serialization** identical to `cosmos.dump`: sorted keys, compact separators, `ensure_ascii` escapes including
      surrogate pairs, Python's float repr;
    - **Python semantics:** `%` and `//` signs (int and float), CPython 3.12's `sum` (exact int mode, then Neumaier
      compensation for floats, with ints added uncompensated in float mode), `math.prod`, `==` for `e_fix`,
      `sorted` stability, first-max/first-min.
  - **Operator coverage:** 58 of 61 first-order operators and all 9 higher-order operators of REI's search context
    are native. `words`, `lines` and `lower` (Unicode semantics) call their Python functions.
  - **Fast-path fallback:** any application whose runtime argument types fall outside the native path also calls the
    operator's own Python function, so semantics are identical by construction. Examples: a list where a number was
    declared (`d_head` of nested lists), an int product beyond 64 bits.
  - **Errors** carry the Python exception class.
- `harness/record_trace.py`: records a corpus of real (program, input) evaluations from REI's enumerator, with the
  Python results.
- `harness/diff_test.py`: corpus replay (native operators on and off), fuzzing of random programs on adversarial
  inputs, serialization fuzzing, and a speed comparison.

## Build

**Each checkout needs its own build**, git worktrees and unpacked archives included (`target/` is not in git). From the
repository root: `bash native/harness/build_win.sh` (Windows, Git Bash) or `bash native/harness/build_linux.sh` (Ubuntu).
Without a build REI runs on the much slower Python backend and says so in one line on stderr; tests that need the build
skip with that reason. After a change to the Rust sources, rebuild: `tests/test_runinfo.py` fails on a stale build, and
benchmark `config.json` files record whether the build matched (`run.native.matches_tree`).

```
# Rust (rustup, MSVC toolchain on Windows) and maturin (pip) are required
cd native/rei_native
python -m maturin build --release -o dist -i <python3.12>
# for the harness: unzip the wheel into native/rei_native/target/pyimport/
```

## Results (2026-12-19, owner's laptop; the CPU was throttled that day, so absolute times are slow, ratios are paired)

**Trace corpus:**
- source: dev material S0A/S1A (tuned-on), first 40 tasks, 3,000 candidates each;
- 794 distinct programs on 40 tasks;
- **507,536 evaluations** (14,065 errors);
- 50 operators exercised;
- `D:\automata-eval\native\trace-s0a.jsonl`, sha256 `136921160f22cfba…`.

| test | evaluations | mismatches |
|---|---|---|
| corpus replay, native operators | 507,536 | **0** |
| corpus replay, evaluator only (every operator through Python) | 507,536 | **0** |
| fuzz, seed 0 (first build) | 100,000 | 15, all in float `sum` over mixed int/float lists; fixed after establishing CPython 3.12's rule empirically (0 of 200,000 random lists differ) |
| fuzz, seed 7 (after the fix) | 200,000 | **0** |
| serialization fuzz | 20,000 values | **0** |

**Speed,** on the same 200,000 corpus evaluations, paired and unprofiled:

| kernel | time | speedup |
|---|---|---|
| Python reference kernel | 14.83 s | — |
| native | 1.41 s | **×10.5** |
| native evaluator with Python operators | 3.37 s | ×4.4 |

**What this does and does not show:**
- **It shows:** exact equivalence on everything tested, and ×10.5 over the reference interpreter. That is the path
  that deduce, fit checks, decompose and REI-best's verification use.
- **It does not yet show the enumerator speedup.** PULSAR's accelerated enumeration path evaluates a candidate from its
  children's cached outputs (M1). Per evaluation, this native kernel, which has no child caching yet, is roughly at
  PULSAR M1's level. The next step is a native enumerator: hash-consed nodes, children's cached outputs,
  observational-equivalence keys computed natively, and a batch interface. That is where the profile says most of the
  time goes.
- **Equivalence pass mark met.** The fuzz run with seed 11 gave **9,000,000 evaluations with 0 mismatches**, plus the
  corpus in both modes (1,015,072) and the earlier runs. In total, about 10.2 M differential evaluations, 0
  mismatches.
- **Speed ratios range from ×10.5 to ×16.9** across runs (the 9 M run measured ×16.9, evaluator-only ×6.3). The laptop's
  throttled, fluctuating clock moves the paired ratio. A clean figure needs a BENCH-CAL-calibrated, pinned machine.
- **The speed pass mark** (≥ 5× over PULSAR's *accelerated enumeration* path) is not yet tested. It needs the native
  enumerator.

## Native enumerator (2026-12-19)

`rei_native.Enumerator` (`rei_native/src/enumerator.rs`) is an exact counterpart of
`exnihilo.schedule.ResumableEnumerator` under PULSAR's accelerated profile:
- one world, no macros, unit operator costs, novelty pruning;
- **hash-consed arena** of kept programs, each caching its per-input outputs and charged node visits;
- candidates evaluated **from their children's cached values** (M1 rule);
- the same generation order, as a resumable state machine;
- the same pruning, fuel, error classes, root-only kind check, observational-equivalence keys, level rules, trial
  records and stop rule;
- **one Python call per search slice;** budgets are counts of generated candidates;
- counters for native operator applications, Python fallbacks and charged visits.

**Search-level differential test** (`harness/enum_equiv.py`): per task, the found program, generated and executed
counts, every kept trial (program, order, ok, novel), level sizes, resumability (slices of 257 candidates vs one
slice) and charged node visits.

| run | tasks × candidates | mismatching tasks | operator applications | Python fallbacks |
|---|---|---|---|---|
| S0A, first 12 | 12 × 2,000 | 0 | 76 k | 0.01 % |
| S0A + S1A + S2A, all | 222 × 10,000 | **0** | 13.3 M | 0.06 % |
| S1A, with visits | 74 × 5,000 | 0 after a harness fix* | 2.4 M | 0.01 % |

\* The first task's Python visits included the one-time pool build. The counter now resets after `run(0.0)`, and 10
tasks were rechecked with 0 mismatches.

**Speed against PULSAR's accelerated path** (the probe's unsolvable task, identical trials on both sides; owner's
laptop, throttled and fluctuating):

| candidates | ratio |
|---|---|
| 10,000 | ×14.9 |
| 60,000 | ×14.6 |
| 20,000 | ×13.2 |
| 5,000 | ×4.2 |

Clean figures need the BENCH-CAL standard machine.

## Linux, calibrated machine (Verda, 2026-12-19)

The job (`harness/verda_job.sh`) builds with rustup and maturin on Ubuntu 24.04 / Python 3.12.3, then runs both
differential tests and the speed series pinned to one physical core.
- Machine: CPU.16V.64G, which was an **AMD EPYC 7B13 (Milan)** this time (see BENCH-CAL's addendum).
- Results: `results/verda-milan-1/` and `results/verda-milan-2-fixed/`.
- Cost: about $0.06 for the three jobs (smoke 2.8 min, then 5.9 min and 10.1 min).

**Cross-platform equivalence:**
- the trace corpus *recorded with Python on Windows* replays against the *Linux* native build with **0 mismatches**
  (507,536 evaluations, native operators on and off);
- fuzzing on Linux: 1,000,000 evaluations (first job) plus 200,000 (second), **0 mismatches**;
- serialization: 0 mismatches.

**Search-level equivalence on Linux:** 148 tasks × 10,000 candidates, **0 mismatching tasks** (8.9 M operator
applications, 0.06 % Python fallback).

**A bug found and fixed.** The first speed series showed non-identical trials at 120,000 candidates, the same way in all
3 repetitions.
- **Cause:** the ternary generator's bounds. Python's loops are `a in range(rest)`, `b in range(rest - a)`, so the third
  argument always comes from level ≥ 1. The native loops went one step further on both.
- **Why earlier tests missed it:** that phase is first reached at level 4, past 60,000 candidates on the probe task.
- Fixed, then rechecked: identical at 120 k and 200 k (laptop) and in every repetition of the Linux rerun.
- **Lesson, now part of the harness:** differential tests must include deep searches.

**Speed against PULSAR's accelerated path,** fixed build, pinned, 3 repetitions each, trials identical in every run:

| candidates | PULSAR accelerated (Python) | native | ratio (median) |
|---|---|---|---|
| 5,000 | 26,685 /s | 481,838 /s | **×18.1** |
| 20,000 | 16,352 /s | 341,461 /s | **×20.9** |
| 60,000 | 20,337 /s | 436,275 /s | **×21.6** |
| 120,000 | 17,556 /s | 372,014 /s | **×21.2** |
| 200,000 | 14,267 /s | 288,256 /s | **×20.2** |

The kernel against the reference interpreter (`cosmos.execute`): **×13.5-13.9** on Linux; evaluator only ×4.7.

**What this is not yet:**
- **Not an end-to-end REI speedup.** The forward enumerator is about 30 % × 20 % of a task's budget in the wall-clock
  plan. Deduce, backward search and REI-best still run in Python.
- **Not used in any experiment.** The native enumerator enters REI only under deterministic work budgets, so that it
  changes how fast REI searches, not what she finds.

## REI-best's enumerators (NATIVE-2, 2026-12-19)

`rei_native.Search` (`rei_native/src/search.rs`) is an exact native counterpart of the enumerators REI-best uses:
`construction.FactorialEnumerator` / `CompleteEnumerator` (macfac-v1, conceptgraph-v1, semantic memory) and
`typed.TypedEnumerator` / `complete.CompleteTypedEnumerator` (decompose). It covers macros, operator costs, contextual
costs, abstractions, strict-v1 with its rejection counts, all 17 higher-order operators of REI-best's context, learned
library entries (with private dependencies), and work mode's charges and allowance checks, charge by charge.
- **Adapter:** `rei/native_factorial.py`. **Switch:** `rei.solver.REIBEST_NATIVE` (default off).
- **Equivalence:** `harness/factorial_equiv.py` (search level), `experiments/NATIVE-2-factorial/ab.py` (single solves,
  2-session trajectory). 0 mismatches.
- **Speed (laptop):** ×13-26 at identical work for the enumerators. At 10 reference s per task, REI's wall time at
  identical work drops from 41.5 s (C1's native configuration) to 22.2 s.
- **Notes, measurements and the remaining bottlenecks:** `experiments/NATIVE-2-factorial/NOTES.md`.
- **Kernel extension** (`rei.native_exec.EXTENDED_HIGHER`, default off): the Kernel also runs folds, numeric and the
  typed row operators (by identity with their originals), so reference executions in REI-best's contexts are native.
  `harness/kernel_ext_equiv.py`: 0 mismatches. Under accounting v6, at 10 reference s per task with identical work,
  REI's wall time drops to 25.5 s (Python 83.7 s; C1's configuration 56.8 s).
