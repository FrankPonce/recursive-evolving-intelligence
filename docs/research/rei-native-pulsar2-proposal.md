# REI-NATIVE / PULSAR-II: faster experiments, deterministic budgets, and a native computational core (proposal)

Drafted 2026-12-19 at the advisor's request (Astra), after CARRY-1.
- **Status:** proposal. Nothing is implemented.
- **Needs from the owner:**
  - a yes for the phases;
  - specifically, a yes to install the Rust toolchain (rustup, plus maturin via pip) on the owner's PC, for the
    proof of concept.

**The advisor's two objectives are kept separate:**
1. **Experiment turnaround** without changing REI's reasoning algorithm (phase A).
2. **REI's computational throughput:** Python-level fixes (phase C), and a native Rust core (phase D).

**Deterministic work budgets** (phase B) connect the two: they are what makes a faster REI produce the *same* results
sooner, instead of *different* results in the same time.

## 1. Evidence

**Profile of a real workload** (2026-12-19, this proposal):
- CARRY-1's runner, LOCAL lifelong REI, sessions S0A + S1A at 2 s per task.
- 438 s wall, 395 s CPU, under cProfile.
- Script and output: `experiments/CARRY-1-carryover/diagnostics/profile_sessions.py`, `profile-2s.txt`.

| self time by area | share |
|---|---|
| kernel, `engine/exnihilo/cosmos.py`: `bounded` 7.7 %, `size` 7.1 %, `infer` 5.2 %, `ev` 4.3 %, `kind` 3.8 %, `dump` 1.8 % | 34.7 % |
| Python built-ins called by the kernel (`isinstance` 84 M calls, `len` 40 M, list operations) | 20.2 % |
| JSON serialization (`json.encoder`, `json.dumps`): canonical value keys and bound checks | 18.1 % |
| PULSAR fast paths (`evaluate_dumps`, `_root`, `bounded_dump`, `_ev`) | 12.1 % |
| strict-mode operator wrappers (`strict.run`, `_pre`, `_num`) | 6.3 % |
| backward witness search | 2.7 % |
| enumerator control (`search.py`) | 1.9 % |
| macfac | 1.2 % |
| **REI's own code** (`rei/solver.py`, `deduce.py`, `context.py`) | **< 1 %** |

- **About 95 % of REI's time is the kernel's evaluate → bound-check → serialize loop.** REI's cognitive layer is
  essentially free.
- cProfile inflates small Python calls (PULSAR.md §2), so speedups are measured with paired runs without the profiler.
- This matches PULSAR's own profile: after M1-M3, serialization 34 %, execution 29 %, typing 17 %, value checks 12 %.

**Code audit** (read-only, file and line references in the working notes):
- **Budgets are wall-clock almost everywhere:**
  - `Rei._solve` passes *remaining wall time* down the stages;
  - deduce checks the clock per candidate;
  - the forward enumerator checks it per batch of 64;
  - backward search has an operation counter, but REI passes `ops=None`, so only the deadline binds;
  - macfac and conceptgraph already use candidate counts, but derive them from wall-dependent seconds
    (12,000 candidates per second);
  - decompose is wall-clock throughout.
- **Counters already exist:**
  - `Enumerator.n`;
  - `ResumableEnumerator.slice(cands=…)`, exactly resumable;
  - `Backward.ops`;
  - `cosmos.execute` fuel (256 node visits);
  - the `_meter` node/byte counter;
  - PULSAR M1's per-program `visits`.
- **`Rei._bidir` enumerates for its whole forward slice, then rescans every trial and re-executes it** with the
  reference interpreter (`_fits`). The enumerator already holds each candidate's output key: on these inputs,
  `key == dump(outputs)` is the same test as `_fits`. `ResumableEnumerator` already does this kind of early check.
- **The kernel and enumerator are imported verbatim and provenance-pinned:**
  - `tools/provenance.py check`: 732 recorded, 0 changed;
  - `search.py` is also pinned by `PREREG_PROP1A`.
  - All changes go into new modules, subclasses or context managers. The imported files stay byte-identical as the
    reference.

**History:** PULSAR (2026-12) gave ×4.62 enumeration throughput (×5.40 Genesis wake) and 61 → 103 valid solves at
fixed time on fresh families. Its own next step was replacing JSON keys with hashed value tuples. Its references
recommend benchmarking PyPy before any rewrite, and keeping the Python kernel as the trusted reference if native code
is chosen.

**Turnaround today:**
- CARRY-1: 10,110 task attempts, about 26 CPU-hours, 124 min on 14 workers.
- 5,490 of those attempts (54 %) were learning-off exams, which do not need to be sequential.

## 2. Phase A: experiment turnaround, with REI's reasoning unchanged

| item | what | validity safeguard |
|---|---|---|
| A1 parallel exams | finish `run_fast.py`: learning runs as a chain of per-session snapshots; each learning-off task runs in its own `Rei.exam()` in a warmed, pinned worker, concurrently with later learning | **an equivalence test against sequential execution** under BENCH-CAL conditions, judged against the replicate noise floor. Its first version failed because of cold workers and whole-phase exam blocks; both are fixed |
| A2 multi-machine | distribute balanced blocks (every arm on every machine, randomized to cores) across identical instances | BENCH-CAL rule: counterbalance if instances differ by > 5 %; never one arm per machine |
| A3 checkpoint and resume | per-session REI snapshots (the persistence layer already writes them) plus a job ledger; a lost machine resumes from the last completed session | resumed sessions are flagged and reported |
| A4 testing tiers | **smoke** (seconds to 5 min: correctness, manipulation checks); **screen** (5-15 min, tuned-on sets, catches broken mechanisms early); **development** (20-60 min, full comparison); **publication** (fresh sealed sets, replication, baselines) | a screen can reject a mechanism as broken, but cannot adopt one |
| A5 component diagnostics before experiments | e.g. "does the witness mechanism get any training signal?" is a 10-minute instrumented run (as `witdiag.py` was), not a 2-hour experiment | a rule in `docs/methodology.md`: every new mechanism gets a binding check before its experiment is designed |
| A6 safe reuse of precomputation | persist engine caches that depend only on the preloaded corpus and operator set (macfac vectors, value pools), keyed by content hash, and load them at process start | caches keyed only by immutable inputs; never anything learned; the cache key and hash are recorded in the run record |

**Expected effect:** A1 shortens the critical path (exams are 54 % of attempts), and A2 divides wall time by the
machine count for balanced blocks. **Target: 2× from phase A alone.** This is a target, not a measurement.

## 3. Phase B: deterministic work budgets (feasibility)

**Design:** a `Work` budget object that sits alongside `seconds`: `Rei.solve(task, seconds=None, work=Work(...))`.
Each stage gets a share in **its own counted unit**:

| stage | unit | existing support | effort |
|---|---|---|---|
| deduce | candidate bodies and predicates tried (one `execute` each) | none, but REI-owned code with a natural per-candidate loop | small |
| bidir forward | candidates generated | `ResumableEnumerator.slice(cands=…)`, exactly resumable | small (use it instead of `Enumerator.run`) |
| bidir backward | backward operations | `Backward.ops` / `ops_budget`; pass `ops=` instead of a deadline | trivial |
| macfac, conceptgraph | candidates | already counted; pass counts directly, not via seconds × 12,000 | small; also fix the fixed 20,000 floors that exceed small budgets |
| decompose v1/v2 | bodies tried, generated candidates | counters exist (`tried`, `generated`), unused as budgets; the compete rule needs a work version | moderate (engine module: a subclass in `rei/`) |
| recall, activation | memory executions | `macfac.activate` counts executions | small |

**Calibration:** units per second are measured on the BENCH-CAL reference configuration. A work budget equivalent to
"10 s on the reference machine" is then fixed once and used for every run.

**What this buys:**
- the same budget gives the same outcomes on any machine and under any load (tested by running twice under different
  load and requiring identical rows);
- faster code finishes sooner instead of searching more;
- a native kernel can then be adopted without changing what any experiment measures.

**Known obstacles:**
1. Candidate counts are not equal to compute: higher-order bodies cost per element, and named entries run nested
   `execute` calls with fresh fuel. Fuel and visits are closer to real work, but the `_meter` disables PULSAR M1, so
   M1's own `visits` would be the unit.
2. Caches built inside a budget, such as the pool built after `t0` in `_bidir` and the macfac encoding, drop out of
   counted budgets but must still be reported.
3. `Enumerator.run` re-traverses an unfinished level when resumed. Use `ResumableEnumerator`.
4. Backward search is not resumable. Give it a single counted slice.
5. Determinism hazards unrelated to time must be fixed alongside:
   - mixed `==` versus `dump` equality;
   - exception tuples that differ between modules (an uncaught class aborts a whole component);
   - mutable global operator tables.

**Reporting:** each run reports both work budgets (the primary measure of algorithmic efficiency) and wall-clock
budgets (practical latency), plus executions, CPU time and wall time, as the advisor asked.

**Effort:** roughly 2-4 working sessions, including tests. A change in budget type is a change in REI's behavior, so
it gets its own development experiment against wall-clock REI on tuned-on material before any new result uses it.

## 4. Phase C: Python-level throughput fixes (cheap; the semantics-preserving ones first)

Each is measured with paired unprofiled runs at fixed work and checked by equivalence tests: identical candidate
sequences, outputs and fuel on recorded traces.

| fix | evidence | equivalence argument |
|---|---|---|
| **C1** early target detection in `_bidir`: stop at the first candidate whose cached output key equals the target key, and drop the rescans | `_bidir` re-executes every trial; `ResumableEnumerator` already does this | the same first program in enumeration order. Exactly equivalent under work budgets. Under wall-clock budgets it changes how leftover time is used, so it is a behavior change there. Two caveats: the exception tuples differ (`outputs` catches 5 classes, `_fits` 8), and the `{"__undefined__": true}` sentinel |
| **C2** pool built before `t0` in `_bidir` | the cold pool build is charged to the bidir budget | build it at warm-up, as Genesis does |
| **C3** cache `size` and `infer` per program object in `execute` | `size` 2.8 M calls (7.1 %), `infer` 6.9 M (5.2 %); each `execute` call recomputes them | memoize by program identity within a candidate's lifetime; identical results |
| **C4** cheaper `bounded`: a structural size estimate first, JSON-encode only near the 64 KiB limit | `bounded` 17 M calls (7.7 %), plus JSON | bounds are rejected exactly when the original rejects (proved, then tested on traces) |
| **C5** hashed value keys instead of JSON strings (PULSAR's own next step) | JSON 18 % | needs the `1` / `1.0` / `true` argument PULSAR noted; the keys must stay exactly as discriminating as now |
| **C6** a PyPy check | the PULSAR references recommend it before a rewrite | run the profile workload under PyPy; report only. REI's core must still run on CPython |

**Expected effect:** with C3-C5, the kernel's self time could fall substantially. A guess of 1.5-2.5× is a hypothesis,
not a measurement.

## 5. Phase D: a native Rust core (REI-NATIVE)

**Why native code suits REI:** almost all of its time is many small symbolic operations: allocation, tree traversal,
type checks, serialization. That is where Python is weakest and compiled code strongest. Native code would also serve
standalone and Android deployment later.

**Architecture:**
- a Rust crate `rei_native`, imported into Python through **PyO3 + maturin**;
- Python stays the orchestration layer and the **trusted reference implementation**;
- the imported Python kernel is unchanged and pinned.

**Proof of concept (POC):**
- **Target:** the measured dominant hotspot, **candidate evaluation in the bottom-up enumerator for REI's search
  contexts**.
- **Native value type:** bool, number (int and float, with Python's exact int/float comparison at the bounds),
  text, list, record, null.
- **Canonical serialization** byte-identical to `cosmos.dump` (sorted keys, compact separators, no NaN).
- **Native `bounded`, `size` and `infer`.**
- **Native `execute`** for the operators of REI's contexts. There are 32 first-order and 7 higher-order operators in the
  `language()` context; the exact union over the contexts REI uses is listed in phase 0 of the POC.
  - Error classes map onto the same Python exceptions.
  - Fuel is charged exactly as in `cosmos.execute`: 256 node visits; higher-order bodies charged per element; library
    dependencies inside the same fuel; named entries with fresh fuel.
- **Hash-consed program nodes** (integer ids, structural sharing). Children's cached outputs replace PULSAR M1's
  `id()`-keyed cache.
- **Batch interface:** evaluate a whole batch of candidates on all inputs in one call, releasing the GIL. This avoids
  paying FFI overhead per call.

**Differential testing** (the gate for every native component):
1. **Trace corpus:** record millions of (program, input) evaluations from real enumeration on tuned-on material.
2. **Required identical:** output values (the dump strings byte-identical), error class, fuel used, and the bound
   rejections.
3. **Enumeration-level:** an identical candidate sequence, identical observational-equivalence pruning (the same kept
   trials in the same order) and the same first solution, under a fixed candidate count.
4. **Property-based fuzzing** of operators at the edges: Python `%` and `//` signs, `d_div`'s exact-or-round-12 rule,
   `sort` by serialized text, `length` of scalars, `d_take`/`d_drop` fallbacks, int overflow at 1e12, nested depth 8,
   256 items, 64 KiB.

**POC success criteria (go/no-go for the broader migration):**
- ≥ 5× candidate-evaluation throughput over the current accelerated Python path, on a fixed candidate count, end to end
  including the FFI;
- **0 differential mismatches** over ≥ 10 M evaluations and the full enumeration-level tests;
- a measured end-to-end gain on a fixed-work REI session. Amdahl's law limits it: if 80-90 % of time moves and gets
  10× faster, the whole is 3.6-5.3× faster.

**After a go,** the migration order follows the profile and the advisor's table:
1. kernel and enumerator, with observational-equivalence hashing;
2. deduce inner loops (deduce is REI's top solver: 24 of 38 solves at 10 s);
3. decompose body streams;
4. backward witness search;
5. procedural memory execution and recall.

Consolidation, context and cognitive control, MBX prototypes and all experiment infrastructure stay in Python.

**Android, later:** a pure-Rust core (no Python) built with `cargo-ndk`. That needs the orchestration logic ported, so it
is not part of the POC.

**Risks:**
- **Semantic drift.** REI runs operators with Python's dynamic semantics: `add` on lists, mixed int/float/bool
  equality. The differential tests are the guard. A native kernel that disagrees is not used.
- **Learned abstractions.** These are installed today as Python closures over `execute`. The native kernel must execute
  library entries as program bodies (dependency-complete execution, which CTX already structures that way).
- **Two kernels to maintain.** The Python reference must stay authoritative, and every native operator needs a
  differential test.
- **Effect on results.** A faster kernel changes outcomes under wall-clock budgets. That is why phase B (work budgets)
  comes before any native component is used in an experiment.

## 6. Proposed order

| step | depends on | runs on | changes results? |
|---|---|---|---|
| 1. BENCH-CAL (separate plan) | — | Verda, about $1 | no (infrastructure) |
| 2. Rust POC plus differential harness | owner's yes to install rustup | owner's PC | no (not used in experiments yet) |
| 3. Phase C fixes C2-C4 (exactly equivalent) | — | local | no |
| 4. Phase B work budgets plus their development experiment | — | local, then Verda | yes, declared |
| 5. Phase A1-A3 (parallel exams, multi-machine, resume) | BENCH-CAL | Verda | no (equivalence-tested) |
| 6. CTX-1b | BENCH-CAL, material; uses phases B and A if ready, otherwise says so | Verda | — |
| 7. Native migration beyond the POC | POC go | — | no under work budgets |

Steps 1-3 can run in parallel. CTX-1b does not wait for the native core.

**Turnaround target:** 2-4× within this cycle, through phases A and C plus the POC's first component. Larger gains are
possible after profiling the native kernel, and none are promised before measurement.

## 7. What is not in scope

- No change to REI's reasoning algorithm in phases A and C.
- No MBX.
- No change to the living lineage.
- No change to the imported, pinned engine files.
- No experiment uses a native component until it passes differential testing **and** budgets are deterministic.
