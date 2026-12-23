# NATIVE-2: REI-best's enumerators in the native core

Development work on the migration of REI's Python reference search to the Rust core (after `native/README.md` and C1).
**Not an experiment:** no pre-registration, no task material beyond the in-repo curriculum and synthetic tasks built
here. All timing is from the owner's laptop, which throttles: use ratios and orders of magnitude only.

## What was ported

C1 showed that the native forward enumerator alone leaves REI-best in Python, and REI-best was then the bottleneck. In
the BESTD plan REI-best runs three peers, all of them built on the engine's resumable enumerator family:

| peer | enumerator | how it is used |
|---|---|---|
| `macfac-v1` | `construction.FactorialEnumerator` | semantic memory's search: memories as one-hole macros; guarded plain search |
| `conceptgraph-v1` | `construction.FactorialEnumerator` | composition with memories as macros and operator costs 1 / 2; plain reserve |
| `decompose-v1` (60 %) | `typed.TypedEnumerator` | forward share (row pools, fine-kind pruning, S2 v2), then body synthesis |

`CompleteEnumerator` (semantic memory with `complete=True`) and `CompleteTypedEnumerator` (`decompose-v1c`) are covered
too. The engine files stay pinned and unchanged.

**Code:**
- `native/rei_native/src/search.rs`: `rei_native.Search`, one native class for the whole family.
  - Generation rules: the base rules, contextual costs (adj tiers), abstractions of arity 0-2, the complete rule
    (bare-input last argument), the typed missing partitions.
  - Macros, operator costs, typed fine-kind pruning and S2 v1/v2, traces (fit masks).
  - strict-v1, first-order and higher-order, with the wrappers' rejection counts.
  - The 17 higher-order operators of REI-best's context: 8 of them (`e_map`, `e_mapn`, `e_filter`, `e_fold0`,
    `e_reduce`, `e_scan0`, `e_fold2`, `e_fold2h`) are new native implementations.
  - Learned library entries (named abstractions, private dependencies included) emulated natively.
- `rei/native_factorial.py`: the adapters (`NativeFactorialEnumerator`, `NativeCompleteEnumerator`,
  `NativeTypedEnumerator`, `NativeCompleteTypedEnumerator`) and `installed()`.
- `rei/solver.py`: `REIBEST_NATIVE = False` (default) selects the native classes for `Rei._solve`'s REI-best call
  (an additive edit; the reference path is unchanged).
- Harnesses:
  - `native/harness/factorial_equiv.py`: search level;
  - `experiments/NATIVE-2-factorial/ab.py`: single solves and 2-session trajectory;
  - `speed.py`: speed, reach, memory;
  - `profile_stages.py`: stage shares;
  - `material.py`: synthetic sessions.
- `native/harness/build_win.sh`: the Windows build.

## How exactness is kept

- **The adapter wraps a real Python instance.** Construction (and its work charges), `set_macros`, `run(0.0)`, `arm`
  and every attribute written before the search starts happen on the engine's own class. At the first slice the search
  moves to `rei_native.Search`, built from that instance's state.
  - Before moving, it checks every precondition: PULSAR child outputs on; no kernel meter; known higher-order operators;
    strict-v1 or none; operator and macro costs ≥ 1; a work meter of accounting v5; ...
  - If one fails, the Python instance does the whole search (exact by construction; counted in `FALLBACKS`). None
    occurred in any run reported here.
- **Python object identity is modelled.** The reference takes a child from the M1 cache only if it *is* a kept object
  (`cache.get(id(child))`), and looks fine kinds up by `id`.
  - The native search keeps an object graph: kept programs, the input, abstraction bodies, fresh nodes inside kept macro
    results.
  - Candidates built by macros, abstractions or the complete rule carry fresh nodes, evaluated in full as in Python. This
    matters for strict-v1's rejection counts and for `visits_actual`.
  - A hash-consed arena gives structure.
- **Work accounting is mirrored charge by charge.** Inside a slice the work meter is not deferred: every charge checks
  the allowance. The native search does the same:
  - it loads the counters;
  - it makes each charge of the reference's `_try` / `pulsar.evaluate` wrappers at the same point, with the same check;
    virtual seconds are computed with CPython 3.12's float `sum`;
  - it writes the counters back before every Python call (operators, fit checks) and at the end;
  - an exhausted allowance raises `WorkExhausted` with the same counter state;
  - virtual-clock slices (`decompose`'s `slice(seconds=...)`) read the same clock.
- **Learned entries** (`lambda x: execute(body, x, plib)`, installed by `Rei._named`) are emulated as work mode's
  `execute` runs them on its Python counting path:
  - charge `executions`; then `exec_python`;
  - private-library resolution, fresh fuel, the exact node count, `visits_logical` charged on return or raise;
  - nested entries are separate calls.
  - This is the path REI-best's contexts take: folds, numeric and the typed row operators give no native kernel.
  - Where the native kernel would run them (bidir contexts with `NATIVE_EXEC`), the entry's Python function is
    called.
- **What still calls Python inside the search:** `d_div`, `d_floor` (numeric) and the Unicode text operators, through
  their own functions; fit checks through `schedule.fits`.

## Equivalence (0 mismatches required)

| suite | scope | result |
|---|---|---|
| search level, final build (`factorial_equiv.py --tasks 10 --cands 3000 --work --exhaust --slices`, seed 5) | 8 configurations × strict/plain × named/private library entries; base, work counters, exhausted allowance, slices of 257, virtual-seconds slices | **896 runs, 0 mismatching** (176 exhausted, 314 found) |
| search level, deep (`--tasks 70 --cands 12000`, seed 1, all variants) | as above; 21.6 M candidates, to level 6 | **6,016 runs, 0 mismatching** (1,102 exhausted, 2,841 found) |
| search level (`--tasks 24 --cands 6000`, seed 3) | as above | **2,048 runs, 0 mismatching** |
| search level, final build after removing `unsafe` (`--tasks 12 --cands 4000`, seed 7) | as above | **1,024 runs, 0 mismatching**; single solves re-run: 25/25 identical |
| single solves, 10 reference s, synthetic session X1 (`ab.py python|reibest solves 10`) | 25 tasks, one exam and one meter each | **25/25 identical**: via, program, every counter (budget and recorded) |
| trajectory X1 → X2, 10 s (`ab.py ... traj 10`), CTX protocol, learning on | 66 attempts (learn, cold, eval) | **python = reibest** and **bidir = all**: rows, library, every counter; **python = all**: rows, library, every budget counter |

**Compared at search level:**
- found program; generated, executed, done, current level;
- every kept trial (order, program, ok, novel, signature); every level (programs and kinds);
- fine kinds (typed); traces (tracing);
- `typed.COUNTS` and `strict.COUNTS` deltas;
- the meter's counters; the exception at an exhausted allowance.

**Three issues found on the way, all fixed:**
1. **Harness artifact.** `typed.row_pools()` is built lazily, and its build makes strict-v1 rejections of its own.
   Whichever side ran first was charged with them. Pools are now warmed before any comparison.
2. **Adapter bug, found by the single-solve A/B.** Inside a REI-best peer, `typed.TypedEnumerator` *is* the native
   class (module patch), so the adapter's `isinstance(e, typed.TypedEnumerator)` tests were false in real solves.
   - Decompose's native search ran without fine-kind pruning: 8/25 tasks differed by about 40 candidates in the
     virtual-clock forward share.
   - The engine classes are now captured at import, and the search harness runs the native side under the same module
     patches REI uses.
3. **Semantics worth knowing.** `Enumerator.prune` is the redundancy mode (`'novelty'`). The typed peers overwrite it
   with `True`, which turns typed construction pruning on and **the redundancy rule off** (`True != 'novelty'`). The
   native search reproduces this.

## Measurements

### 1. Identical-work acceleration

**Enumerator level** (`speed.py paired`): REI-best's context with 9 named library entries; an unsolvable task; the same
candidates on both sides with identical trials; median of 3, laptop.

| configuration | candidates | levels done | Python | native | ratio |
|---|---|---|---|---|---|
| factorial (plain) | 5,000 / 20,000 / 60,000 | 2 / 2 / 3 | 26.1k / 14.6k / 13.8k cand/s | 360k / 257k / 211k cand/s | **×13.8 / ×17.6 / ×15.2** |
| factorial + 8 memories as macros | same | 2 / 2 / 3 | 15.7k / 11.0k / 10.9k | 292k / 229k / 190k | **×18.6 / ×20.9 / ×17.4** |
| factorial + macros + concept-graph costs | same | 3 / 4 / 4 | 8.6k / 11.6k / 8.6k | 219k / 222k / 179k | **×25.7 / ×19.2 / ×20.7** |
| typed (decompose-v1) | same | 2 / 2 / 3 | 17.4k / 12.0k / 9.3k | 271k / 210k / 119k | **×15.6 / ×17.5 / ×12.8** |

Before learned entries were emulated natively (they called Python's reference `execute` from inside the native
search), the same table read ×1.7-6.

**REI, identical work** (work budgets, 10 reference s per task, synthetic session X1, 25 tasks; `profile_stages.py`):
114.28 virtual seconds in every backend.

| backend | wall | REI-best enumerators |
|---|---|---|
| python (reference) | 61.0 s | 20.9 s |
| bidir (C1's native configuration) | 41.5 s | 21.6 s (**52 %** of wall: the bottleneck) |
| all (bidir + native REI-best) | **22.2 s** | **1.4 s (6 %)** |

**Whole streams, identical work, concurrent processes on the laptop** (`ab.py`):

| run | before | after | ratio |
|---|---|---|---|
| single solves (python → reibest) | 70.8 s | 46.2 s | ×1.53 |
| trajectory (python → reibest) | 189 s | 155 s | ×1.22 |
| trajectory (bidir → all) | 136 s | 79 s | ×1.73 |
| trajectory (python → all) | 189 s | 79 s | **×2.4** |

### 2. Reach at equal wall clock

`speed.py reach`: the same search, real clock, no work meter.

| configuration | wall | Python: candidates, levels done | native: candidates, levels done | kept (Python → native) |
|---|---|---|---|---|
| factorial | 1 s | 13.2k, 2 | 211k, 3 | 3.3k → 38k |
| factorial | 3 s | 45.8k, 3 | 556k, 4 | 17k → 208k |
| factorial | 10 s | 148k, 3 | **2.56 M, 4** | 25k → 374k |
| factorial + macros | 10 s | 178k, 3 | **2.37 M, 4** | 30k → 586k |
| typed | 1 s | 10.6k, 2 | 191k, 3 | 2.6k → 35k |
| typed | 3 s | 27.4k, 2 | 555k, 3 | 9.5k → 183k |
| typed | 10 s | 174k, 3 | **1.71 M, 4** | 28k → 470k |

10-20× more candidates and one more completed level at the same wall time. (The Python factorial + macros run at 1 s
reached only 1.8k candidates, a laptop stall; omitted.)

### 3. Peak memory

`speed.py memory`, fresh process per run. The working-set peak during the slice is measured above the working set
before it.

| configuration | candidates (kept) | Python | native |
|---|---|---|---|
| factorial | 20,000 (6.2k) | 6.5 MB | 9.8 MB |
| factorial | 200,000 (38k) | 67.3 MB | 72.5 MB |
| typed | 20,000 (6.5k) | 7.5 MB | 9.7 MB |
| typed | 200,000 (36k) | 68.2 MB | 66.7 MB |

The same memory per kept program, about 1.8 KB on both sides. At equal work, memory is unchanged. At equal wall time
the native search keeps 10-20× more programs, so its memory grows with its reach: about 0.7-1 GB for a 10 s search (374k-586k kept programs).
A wall-clock C1 repeat should watch this. Compact cached values (small-int lists) would be the lever.

## Accounting v6 (merged from main, 7d951f6)

Main moved `rei/work.py` to accounting v6:
- integer work units: `Meter.units()`, with `meter.limit` in integer units of 1e-11 reference s;
- uncharged process-level cache builds (`typed.row_pools`, `macfac.encode`);
- an acceptance guard; per-solve records.

The native mirror now charges integer units and checks `units() > limit` exactly. The virtual clock is `units / SCALE`:
exact as a float quotient below 2**53 units; the adapter refuses beyond 2**52. The adapter accepts v6 only.

Rerun under v6:

| suite | result |
|---|---|
| search harness, smoke (seed 9) and deep (`--tasks 70 --cands 12000`, seed 1, all variants) | smoke 512 runs, 0 mismatching; **deep 6,016 runs, 0 mismatching** (21.6 M candidates, to level 6) |
| single solves, python vs reibest | **25/25 identical**, recorded counters included |
| trajectory: python = reibest, bidir = all | rows, library, every counter identical |

The figures in the sections above were measured under v5. The v6 profile below repeats them.

## The kernel with REI-best's higher-order operators (`rei.native_exec.EXTENDED_HIGHER`, default off)

Follow-up done in the same session. `rei_native.Kernel` now runs the 8 operators validated in the search (`run_hx`
moved to `lib.rs`; the bidir `Enumerator` refuses them explicitly). `rei/native_exec.py` accepts them only by identity
with their original run functions in `folds.SPECS`, `numeric.HIGHER` and `typed.SPECS` (strict wrappers unwrapped), and
only with `EXTENDED_HIGHER` on, so earlier `NATIVE_EXEC` runs keep their operator set.

In REI-best's contexts, reference executions (chain checks, fit checks, `learn_concept`, decompose's `_vals`) then run
natively. The search's emulation of learned entries follows work mode's kernel path:
- `exec_native` when the kernel finishes;
- `exec_python` when it would abort (status 2). Under strict-v1 this happens for a Python-only operator, a learned entry,
  a strict check that fires, or a cyclic library past depth 32.
- Value, error and node count are the same on both paths.

| suite | result |
|---|---|
| `native/harness/kernel_ext_equiv.py` (kept programs of REI-best's enumerators, adversarial inputs, private libraries; strict and plain) | seed 0: **10,792 cases** (209 programs with the new operators); seed 1 (`results/kernel-ext-equiv.txt`): **17,016 cases** (358); **0 mismatches** (values, error classes, node counts). Strict mode aborts about 45 % to Python (learned entries, firing checks), plain almost never |
| search harness with `--kernel` (work variants with `NATIVE_EXEC` take the kernel path) | seeds 5, 3, 11: **896 + 2,048 + 512 runs, 0 mismatching**, recorded `exec_native` / `exec_python` included |
| single solves, python vs kernel (= all + extended kernel) | **25/25 identical** (via, program, budget counters) |
| trajectory: python = kernel, all = kernel | rows, library, every budget counter identical; 1.99 M of 2.06 M reference executions native |

## Remaining bottlenecks (measured, accounting v6)

Exclusive wall time per component at **10 reference seconds per task**: identical work in all four backends (113.57
virtual s); synthetic session X1, 25 tasks; the laptop, 5 concurrent processes.

| component | python | bidir (C1) | all (native REI-best) | **kernel (+ extended kernel)** |
|---|---|---|---|---|
| deduce (`rei/deduce.py`) | 18.4 s, 22.0 % | 6.9 s, 12.2 % | 7.0 s, 23.5 % | **7.2 s, 28.1 %** |
| concept graph: reach / chains (`concept_graph.reach`) | 3.5 s, 4.2 % | 3.7 s, 6.6 % | 3.9 s, 12.9 % | **4.0 s, 15.5 %** |
| backward witness search (`genesis._backward_in` → `backward.py`) | 2.6 s, 3.1 % | 2.9 s, 5.1 % | 3.0 s, 10.1 % | **3.0 s, 11.7 %** |
| bidir fit scans (`_fits` over trials) | 5.0 s, 5.9 % | 2.4 s, 4.3 % | 2.4 s, 8.1 % | **2.4 s, 9.6 %** |
| bidir forward enumeration | 18.2 s, 21.8 % | 2.1 s, 3.8 % | 2.2 s, 7.2 % | 2.1 s, 8.2 % |
| REI-best enumerators | 28.1 s, 33.6 % | 29.9 s, 52.6 % | 1.9 s, 6.3 % | 1.9 s, 7.6 % |
| concept graph: graph build (`learn_concept`, memo) | 2.0 s, 2.3 % | 2.0 s, 3.6 % | 2.2 s, 7.4 % | 1.9 s, 7.3 % |
| concept graph: composition, chain checks ("other") | 4.1 s, 4.9 % | 4.7 s, 8.2 % | 5.0 s, 16.7 % | **1.4 s, 5.6 %** |
| decompose: body synthesis | 1.3 s, 1.5 % | 1.5 s, 2.7 % | 1.7 s, 5.6 % | 1.1 s, 4.3 % |
| macfac retrieval | 0.4 s | 0.4 s | 0.4 s | 0.3 s |
| **total wall** | **83.7 s** | **56.8 s** | **29.9 s** | **25.5 s** (×3.3 vs Python, ×2.2 vs C1) |

The extended kernel removed most of the concept graph's execution time. What remains is Python control logic, not
program execution:
1. **Deduce (28 %).** Its structural chain search and goal splitting; its executions already run natively in bidir's
   context.
2. **Concept-graph reach (16 %).** Path enumeration over the graph.
3. **Backward witness search (12 %).** `backward.py`'s witness expansion with `tick` accounting.
4. **Fit scans over bidir trials (10 %).** A Python loop over every kept trial: a native batch fit check (one call
   per scan) is the direct fix.
5. **The graph build (7 %).** Memo replays of `learn_concept`'s charge sequences.

Natural next ports, in that order: a native batch fit scan; then deduce's candidate loop; then backward search. Each
needs its own work-charge mirror, as here.

## Design sketch: an exact candidate-level allowance stop (requested by the main session after CTX-1b)

**Problem.** Inside `Enumerator.run`, `meter.defer > 0`: charges accumulate unchecked, and the allowance is checked
only at the 64-candidate batch boundaries (the clock read through `search.time`) and at the end. A batch's cost
depends on its candidates (visits, nested Python fallbacks), so the overshoot is up to one batch and data-dependent
(CTX-1b: 90 overshoots ≤ 0.17 s). Slices (`ResumableEnumerator.slice`) already stop at the exact charge, because
there `defer == 0`.

**Rule (accounting v7).** Inside `run`, check the allowance at every candidate boundary: after each `_try` returns,
with the candidate's charges complete. Those are generated, its evaluation's `visits_logical`, executed, and every
charge its nested Python calls made (learned entries, Python operators). If `units() > limit`, raise
`WorkExhausted('candidate')`. The batch-boundary clock reads stay (they bound real time, not work). Overshoot becomes at
most one candidate's charges, and it is data-independent in the sense that matters: both implementations stop at the
same candidate.

**Python.** One line in work mode's `_try` wrapper, after the executed charge and the executions reset:
`if meter.defer and meter.limit is not None and meter.units() > meter.limit: raise WorkExhausted('candidate')`.
- That covers `search.Enumerator._try` everywhere: bidir's forward run, decompose's `BodyStream`, `make_pools_count`
  (uncharged: its limit is None).
- Cost: one integer dot product per candidate (about 0.5 µs; ~2 % of Python's per-candidate time).

**Native.**
- *Bidir:* `NativeEnumerator` (`rei_native.Enumerator`) charges per batch after the fact, so it would need per-candidate
  stopping. Two routes:
  - **(a) Mirror the meter in `enumerator.rs`,** as `search.rs` does: load the counters at each batch call; charge per
    candidate; sync before Python fallbacks; check at the end of each `step`; return the number of candidates consumed
    and an exhausted flag. The adapter then raises with the counters written back.
  - **(b, preferred) Retire `rei_native.Enumerator` for bidir.** Use `rei_native.Search` (variant `resumable`) through
    its `run_begin` / `run_batch` path, which already mirrors every charge. Only the candidate-boundary check is missing:
    add `check_candidate` to `Mirror` (true when `defer > 0` and a limit is set) and test it at the end of `step` in
    `Mode::Run`.
- *REI-best:* `rei.native_factorial._Native._native_run` uses the same path; REI-best itself only slices.
- **Exactness argument.** Units are exact integers (v6). The candidate's charge sequence is already mirrored (equal
  counters at every candidate boundary, tested). Nested Python charges are synced into the mirror before the boundary.
  So both sides evaluate `units() > limit` on equal integers at the same boundaries, and stop at the same candidate
  with the same counters.
- **Tests.**
  - Extend `factorial_equiv.py` with run-mode variants: `run(seconds)` with a limit that runs out inside the run.
  - Extend WORK-1's `ab.py` / `traj.py` (Python vs native) and record the overshoot distribution: the maximum should be
    one candidate's charges.
  - Bump `ACCOUNTING_VERSION` to v7, and accept v7 in `rei/native_factorial.py` only together with the native change.

## Caveats

- **Laptop timing.** Ratios only. Clean figures need the BENCH-CAL machine (Verda; not run, compute needs the owner's
  approval).
- **Material.** Synthetic sessions from the in-repo curriculum: realistic in operators and contexts, not in task
  difficulty. Equivalence does not depend on it; the stage shares do somewhat.
- **Coupling to `rei/work.py`.** The adapter mirrors accounting v6 and refuses any other version (it falls back to
  Python). A change to the `_try` / `pulsar.evaluate` / `execute` wrappers that keeps the version string would not be
  seen. After any change there, re-run `factorial_equiv.py --work --exhaust --slices [--kernel]` and the A/B before
  trusting the native path. This branch does not modify `rei/work.py`.
- `d_div` and `d_floor` still call Python. `round(x, 12)`'s tie rule makes `d_div` a careful port. They are about
  10-30 % of the remaining calls at depth.

## Proposed next step (not run)

(The kernel extension proposed earlier is done; see above.)

**A C1 repeat on fresh material,** at matched wall-clock allowances, with `REIBEST_NATIVE = True` on top of C1's
native configuration. It measures concept acquisition and downstream learning when REI-best searches 10-20× further per
wall second. Watch memory: see the peak-memory section above.

## Reproduce

```
bash native/harness/build_win.sh
python -I native/harness/factorial_equiv.py --tasks 10 --cands 3000 --seed 5 --work --exhaust --slices [--kernel]
python -I native/harness/kernel_ext_equiv.py --programs 2000
python -I experiments/NATIVE-2-factorial/material.py experiments/NATIVE-2-factorial/material
python -I experiments/NATIVE-2-factorial/ab.py python solves 10     # and reibest|kernel; traj with python|reibest|bidir|all|kernel
python -I experiments/NATIVE-2-factorial/speed.py paired --n 5000,20000,60000 --reps 3
python -I experiments/NATIVE-2-factorial/speed.py reach --secs 1,3,10
python -I experiments/NATIVE-2-factorial/speed.py memory native typed 200000
python -I experiments/NATIVE-2-factorial/profile_stages.py kernel 10   # python | bidir | all | kernel
```
Results: `results/` (JSON lines and logs as printed).
