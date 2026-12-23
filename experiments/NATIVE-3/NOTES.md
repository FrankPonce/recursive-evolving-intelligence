# NATIVE-3 and MEM-NATIVE-1: first steps (2026-12-20)

Development work on branch `claude/native-factorial-fd3a1f`, merged with main at c241860 (Gate 0 `native2` passed;
accounting **v6**). Laptop timing; ratios only.

**Frozen backends.** Everything new is behind switches that are off by default:
- `rei.solver.NATIVE_FITSCAN`;
- `rei.native_factorial.LAZY_LEVELS`;
- the measurement-only cargo feature `alloc-stats`.

`native2`, the backend Gate 0 froze (`BIDIR_ENUMERATOR`, `NATIVE_EXEC`, `MEMO_CONCEPTS`, `REIBEST_NATIVE`,
`EXTENDED_HIGHER`), runs the same code paths as before. The one shared change is in `Kernel.call_py`: a write-back hook
that is inert outside `fits_scan`. The new backend for experiments is `native3` (in `experiments/NATIVE-2-factorial/
ab.py` and `profile_stages.py`): native2 + `NATIVE_FITSCAN` + `LAZY_LEVELS`.

**Accounting v7 is not on main.** It is the candidate-level allowance stop sketched in
`experiments/NATIVE-2-factorial/NOTES.md`. The ports below do not depend on it. When v7 lands, the native search
needs its candidate-boundary check, and the adapters' version guard needs updating.

## NATIVE-3 port 1: the bidir fit scan in one native call

`Rei._bidir` scans its trials for the first program that fits the visible cases. Before, that was one Python `_fits`
per trial, and one metered `execute` per case.

**Now `rei_native.Kernel.fits_scan`** (`rei/native_fitscan.py`):
- the programs are parsed once and evaluated with the kernel's exact `cosmos.execute` semantics;
- the dump comparison and `_fits`'s error classes are the same;
- each execute is charged as work mode's execute charges it: `executions` checked; `exec_native` and the visits on the
  kernel path, or `exec_python` first on the Python path;
- counters are written back around every Python call, such as learned entries' nested executes;
- `WorkExhausted` carries the same counters.

The Python scan runs instead when the kernel is in strict mode (it may abort a call to Python), when no kernel exists for
the tables, or when there is a kernel meter.

| check | result |
|---|---|
| `native/harness/fitscan_equiv.py` (trials of the resumable enumerator; bidir context with named and private-library entries; real and altered cases; no meter, Python path, kernel path; allowances running out mid-scan) | seed 0: 320 runs; seed 1: **1,200 runs, 0 mismatching** (733k trial scans, 457 exhausted); returned program, exception, every counter |
| single solves, python vs native3, 10 reference s | **25/25 identical** |
| trajectory X1 → X2 (references regenerated on current main code) | python = native3: rows, library, every budget counter; kernel = native3: **every counter**, recorded included |

**Gain at identical work** (`profile_stages.py`, 113.57 virtual s, 25 tasks):
- fit scans: 2.14 s → **0.67 s**;
- total wall: 22.6 s (kernel) → 21.5 s (native3).

The profile predicted a small gain, and it is small. Python vs native3: 83.7 s → 21.5 s at identical work (×3.9;
different runs, laptop).

**Profile after port 1** (exclusive share of native3's wall):

| deduce | concept-graph reach | backward | bidir forward | REI-best enumerators | graph build | concept graph other | decompose synthesis | fit scans |
|---|---|---|---|---|---|---|---|---|
| 29.6 % | 17.1 % | 12.9 % | 9.1 % | 8.1 % | 7.4 % | 5.6 % | 5.0 % | 3.1 % |

**Next ports:**
1. **Deduce.** Its candidate loop, structural chain search and goal splitting: the largest share, Python control logic.
2. **Concept-graph reach.**
3. **Backward witness search.** This one first needs the Phase 2 change below: it rebuilds its table from `e._vc`,
   a full Python copy of the bidir enumerator's caches.

## MEM-NATIVE-1 phase 1: where the memory goes

`experiments/NATIVE-3/mem_attrib.py`:
- **Setup:** one native REI-best search in REI-best's context with 9 learned entries, on an unsolvable task, grown to
  20k → 1.15 M retained programs.
- **Native report:** `Search.memory_report()` gives capacity-based heap bytes per component; it agrees with process
  working-set growth within about 5 %.
- **Allocation counts:** from a build with the `alloc-stats` feature.
- **Results:** `results/mem-attrib-*.jsonl`.

**Factorial, 1,150,119 retained programs** (5 inputs per task; level 4 complete; 5.4 M candidates):

| component | MB | bytes per retained | share |
|---|---|---|---|
| cached per-input values: heap (list elements as 32-byte generic values) | 1,231 | 1,122 | 57 % |
| cached per-input values: slots (`Option<V>`, 32 B × 5) | 228 | 208 | 11 % |
| behaviour keys (serialized strings in the seen table) | 219 | 200 | 10 % |
| interning table (duplicates each node's child list as its key) | 169 | 154 | 8 % |
| arena nodes (56 B + child vector) | 119 | 108 | 6 % |
| object graph (96 B per object + child refs) | 105 | 96 | 5 % |
| cached visit counts (i64 × 5) | 44 | 40 | 2 % |
| trial records, levels | 42 | 38 | 2 % |
| **total native heap** | **2,157** | **1,966** | |
| process working-set growth | 2,203 | 1,979 | |
| **Python reconstruction of trials + levels** (NATIVE-2 materializes them on access) | **2,607** | **2,377** | on top |

**How it scales:** heap per retained program is 1.70 KB at 20k-69k and 2.0-2.2 KB at 250k-1.15 M (deeper levels have
longer lists). Native allocations: 470 M for 5.4 M candidates, about 87 per candidate. Throughput falls from 197k to
126k candidates/s as the search grows. Typed (decompose) is the same within a few percent: 1.70 → 2.16 KB at 552k.

**The decisive measurement for phase 4:**

| configuration | retained | cached value slots | distinct values | distinct / slots | distinct values, packed | values today |
|---|---|---|---|---|---|---|
| factorial | 20k / 69k / 257k / 609k | 0.10 / 0.34 / 1.28 / 3.03 M | 28k / 86k / 339k / 645k | 0.21-0.28 | **47-64 B** per retained | 1,080-1,618 B |
| typed | 22k / 65k / 189k / 365k / 552k | 0.11-2.71 M | 32k-618k | 0.23-0.29 | **44-63 B** | 1,142-1,517 B |

Only about a quarter of the cached values are distinct. Stored once, with integer lists width-packed, they cost about
50-60 B per retained program instead of 1.1-1.6 KB.

## MEM-NATIVE-1 phase 2 (first change): no bulk Python reconstruction of levels

decompose reads at most 400 level entries, but the NATIVE-2 adapter materialized every level as Python lists. With
`LAZY_LEVELS` the adapter returns a lazy, chunked read-only view (`_LevelView`, through `Search.level_slice`): same
keys, items and order. Verified:
- search harness `--kernel --lazy`: 512 runs, 0 mismatching;
- single solves and the trajectory with native3: identical, as above.

Still to remove:
- **`native_enum.NativeEnumerator._vc`:** every kept program of the bidir search, with its values, as Python objects,
  rebuilt for each backward search. The fix is a native table for `backward.build_table`, coordinated with port 3.
- **The full `trials` materialization** for the bidir fit scan: pass trial indices or a handle instead of programs.

## MEM-NATIVE-1 plan for phases 3-5 (designed from the measurements; not implemented)

1. **A native value store** (phases 3 and 4 together):
   - Every cached value interned once under a `ValueId` (u32), in a compact lossless encoding: width-packed int lists
     (i8/i16/i32/i64), bool bitsets, f64 lists, inline scalars, interned nested lists, generic fallback.
   - Caches become `Box<[ValueId]>` (a sentinel for a cached error, which stays distinct from a kind-mismatched value,
     kept as its raw value) plus `Box<[u16]>` visits (visits ≤ FUEL = 256).
   - Expected: about 1,370 → 120-150 B per retained program.
2. **Exact interning, canonical keys.** Interning must be exact: type tags kept (1 vs 1.0 vs true), records in insertion
   order (Python fallbacks iterating a record observe it). Behaviour keys must instead follow the reference's
   serialized-string equality, where records compare after key sorting. So keys are tuples of *canonical* ids:
   - canonical id = value id for record-free values;
   - a separate canonical table for values containing records;
   - the undefined marker interned as the record `{"__undefined__": true}`, whose serialization it shares in the
     reference.
   - Equality is by full key comparison in the hash table, so collisions never merge candidates. Trial signatures are
     rebuilt from the stored dumps (`sha256` of the joined key).
   - Expected: 200 → about 60 B.
3. **Structural compaction** (phase 5):
   - an interning table keyed by arena index with a custom hash (no duplicated child vectors);
   - fixed-arity nodes (arity ≤ 3) with u32 children and u8/u16 size and depth;
   - objects as compact records with packed child refs.
   - Expected: arena + interning + objects about 360 → 100-120 B.
4. **Projected total: about 350-450 B per retained program,** inside the proposed 300-600 B target. This is a projection
   from measured counts and sizes, not a result.
5. **The hot-path risk:** reading a cached child would decode a packed value. It costs about what today's clone does,
   but phase 3 must be benchmarked under identical work, and equivalence rerun deep.
6. **Phase 6** (cache eviction with exact recomputation, memory ceilings, cold storage) only after 1-5, kept separate
   from any lossy pruning.

## Evaluation tracks still to run

- **Identical work:** done for port 1 and phase 2 (above). After phases 3-5: rerun the paired speed, the deep
  equivalence and the attribution.
- **Matched wall clock (C1-style) with NATIVE-2,** then after major NATIVE-3 steps: **not run**. It needs fresh task
  material (the sealed sets are not mine to open; the C1 stream is tuned-on) and paid compute (the standing Verda
  approval covered 2026-12-18 only). Matched-memory evaluations at explicit ceilings belong in the same runs.

## Reproduce

```
bash native/harness/build_win.sh                                                       # production build
python -I native/harness/fitscan_equiv.py --tasks 60 --cands 4000 --seed 1
python -I native/harness/factorial_equiv.py --tasks 10 --cands 3000 --seed 5 --work --exhaust --slices --kernel --lazy
python -I experiments/NATIVE-2-factorial/ab.py native3 solves 10                         # traj; python | kernel | native3
python -I experiments/NATIVE-2-factorial/profile_stages.py native3 10
# measurement build: maturin build --release --features alloc-stats -o dist_mem, unpacked first on sys.path
python -I experiments/NATIVE-3/mem_attrib.py factorial --views
```

## Update 2026-12-20 (after the laptop crash): v7, ports 2-3, compact state

**Working rules now:** at most 2 local processes and short checks only; heavy runs go to Verda as committed scripts
that the main session launches.

**Accounting v7** (the exact candidate-level stop; commit 7727ef9).
- `rei/work.py`, the only change there: inside `Enumerator.run`, `units() > limit` after every `_try` raises
  `WorkExhausted('candidate')`. The run wrapper's final check no longer replaces an in-flight `WorkExhausted`.
- Natively: the bidir `NativeEnumerator.batch_metered` charges per candidate through the meter mirror and stops at the
  same candidate; the native REI-best search checks at every candidate boundary in run mode.
- `tests/test_v7.py`: Python stops exactly after the crossing candidate (k = 0, 1, 63, 64, 65, 200, mid-run), and
  native = Python.
- `experiments/GATE-0-determinism/v7_capture_verify.py`: the custodian check for the three regression captures (fresh,
  other-history and same-process branches must agree); smoke on 4 local captures PASSED.
- Validation is pending the main session's renewed all-arm Gate 0.

**MEM-NATIVE-1 phases 3-4** (`native_factorial.COMPACT`; b4375fe).
- Native value store: exact interning; caches as value ids plus u16 visits; behaviour keys as canonical id tuples.
- At 1.15 M retained programs: process growth **1,979 → 571 B per program**; working set 2.2 → 0.66 GB.
- Search harness `--compact`: 720 runs, 0 mismatching. Paired speed is not slower (factorial 297k → 328k candidates/s
  at 20k).

**Port 2, deduce** (`rei.deduce.NATIVE`; 4373fe9).
- Structural steps, the label scan and the filter-map predicate scan run natively, with exact charges and the
  structural clock charge before each predicate.
- deduce_equiv: 196 runs, 0 mismatching.

**Port 3, concept-graph reach** (`native_factorial.NATIVE_REACH`; 077fa89).
- `rei_native.concept_reach`, with a native result read lazily in chunks.
- reach_equiv: 150 runs, identical lists (971k found chains).

**native3 now:** native2 + fit scan + lazy levels + compact state + native deduce + native reach. Under v7, python =
native3 on single solves 25/25 and on the 2-session trajectory (rows, library, every counter).

**Profile at identical work** (laptop, 25 tasks at 10 reference s, 113.57 virtual s; same-day measurements):

| step | total wall | largest remaining components |
|---|---|---|
| native3 with fit scan only | 12.8 s | deduce 3.0 s, reach 2.2 s |
| + deduce | 10.1 s | |
| + reach | **7.9 s** | backward witness search 1.42-1.61 s (19-20 %), bidir forward 1.17 s, REI-best enumerators 0.96 s, graph build 0.95 s, concept graph other 0.80 s, decompose synthesis 0.52 s, deduce remainder 1.1 s |

Single solves: python 52.0 s vs native3 9.7 s (×5.4).

**Port 4, backward witness scans** (`rei.native_backward.enable()`, on in native3; 49bcc1a).
- `rei_native.WitnessScanner` runs `Backward._scan` / `Selective._scan` up to the table lookup: the `witness_ops`
  tick with budget and deadline, witness programs (compile_program semantics; a Python closure where not
  representable), apply-error counts, the lookup tick and the lookup. A hit returns to Python, which finishes
  `_try_entry`; the scan then resumes from the returned position.
- backward_equiv: 168 runs, 0 mismatching (selectors sel1gi/sel1g/sel1/all, work and exhaustion variants, witness
  state compared). Backward 1.42 -> 0.87 s at identical work.

**Port 5, concept-graph chain checks** (with `NATIVE_REACH`; 7fabf98).
- `rei/native_kgsearch.py` is `concept_graph.search` copied verbatim except the chain-check block, which runs as
  `ReachResult.chain_scan` over the native reach result (same order, cut-off, candidate rule, `_run`'s error and
  undefined handling, per-execute charges).
- The metered execute now supports strict-v1: the kernel's strict mode is pure (evaluate, then charge); on an abort
  the module's own execute binding runs that call.
- kgsearch_equiv: 64 runs, 0 mismatching (strict-v1, exhaustion; 59 native scans).

| step | total wall |
|---|---|
| + backward | 7.8 s |
| + KG chain checks | **6.9 s** |

Latest components (6.91 s): bidir forward 1.16, graph build 0.99, REI-best enumerators 0.94, backward 0.82,
decompose synthesis 0.52, deduce chain search 0.49, fit scans 0.41, concept graph other 0.39, deduce structural steps
0.35, find_body 0.30 (Python). Single solves: python 52.0 s vs native3 8.6 s; trajectory 134.7 s vs 29.6 s.

**Graph build** (14 %) is the learn_concept memo replay in `rei/work.py` (about 120 charge events per concept per
task). That file is the main session's; an exact bulk-replay proposal was sent to it rather than edited here.

**Next:** MEM-NATIVE-1 phase 5 (structural compaction), then decompose BodyStream / find_body.

**Verda plans sent:**
- `experiments/NATIVE-3/verda_v7.sh`: v7 and NATIVE-3 deep suites, trajectories, speed, memory; about 20 CPU-h.
- `experiments/C2-DEV/verda_c2dev.sh`: NATIVE-2 vs NATIVE-3 at strict matched wall clock and under 1024/2048 MB
  ceilings; about 64 CPU-h.

## MEM-NATIVE-1 phase 5: structural compaction (2026-12-20)

Lossless layout changes in `rei_native.Search` (both modes: Full = native2, compact = native3). No semantics change and
no pruning.
- **Arena:** fixed 24-byte nodes (op, child offset, u32 size and depth, u16 arity, redundancy bit). Children sit in one
  shared pool. The interning table is an open-addressing table of node ids (`IdTab`, load at most 1/2), with hash and
  full equality read from the arena. It replaces `HashMap<(AOp, Vec<u32>), u32>`, which stored every child vector twice,
  SipHashed it, and cloned the child vector on every lookup.
- **Objects:** 24 bytes (node, child offset and arity into one object child pool, cache entry, fine kind, key entry), down
  from 104 bytes plus a child vector.
- **Caches:** pooled with stride m (number of inputs), ids and u16 visits (compact) or values and visits (Full). An
  object cached again is overwritten in place, as `cache[id(p)] = ...` is in the reference.
- **Behaviour keys:** stored once. Compact keys are canonical-id tuples in one pool behind an `IdTab` (full comparison);
  Full keys are strings in a map. Each has a level, and a trial program refers to its key by entry.
- **Value store:** the same `IdTab` replaces its `HashMap<u64, u32>` plus collision chain.

Checks:
- Search harness, 12 tasks × 4,000 candidates, seed 7, `--work --exhaust --slices --kernel`: Full and `--lazy --compact`
  each 1,024 runs, 0 mismatching (`results/search-equiv-phase5-*.txt`).
- Trajectory at 10 reference s: native3 and kernel (Full) both give rows, library and every charged counter identical to
  Python. The recorded backend counters (exec_native/exec_python/visits_actual) differ as before.

At 1.15 M retained programs (factorial, compact; `results/mem-attrib-factorial-compact5.jsonl`; same candidates,
5,420,001 generated):

| | phases 3-4 | phase 5 |
|---|---|---|
| process growth per retained program | 571 B | **239 B** |
| working set | 659 MB | 294 MB |
| capacity-based heap per retained program | 772 B | 364 B |
| time to 1.15 M retained | 71.4 s | 21.4 s |

Throughput at scale: 76k → 254k candidates/s. The old interning table's per-lookup clone and hashing dominated large
searches.

Profile at identical work (113.57 virtual s): 6.91 → **6.45 s**; REI-best enumerators 0.94 → 0.85 s
(`results/profile-native3m-10s.json`).

The 300-600 B target is met losslessly, so phase 6 (eviction with exact recomputation) is not needed for this target. It
stays available for explicit memory ceilings, if a C2-DEV ceiling run shows a need.

**Switches after the C2-DEV freeze (aaab1cf):** `native_factorial.NATIVE_REACH` alone again means only the native reach,
as at aaab1cf. Port 5 (native chain checks) now has its own switch, `NATIVE_KGSEARCH` (requires NATIVE_REACH). ab.py and
profile_stages.py `native3` set both; the profile is unchanged (113.57 virtual s, same vias).

**Native bidir enumerator tables** (lossless, shared with native2/C1, like phase 5). `rei_native.Enumerator`:
- the M1 cache is indexed by arena id (a Vec) instead of a SipHash map looked up per child per input;
- `seen` and `level_of`, always updated together, are one map with a fast internal hasher (`FxBuild`);
- the per-candidate expected-kind map is a small vector.

Checks:
- enum_equiv on the X1 and Y1 material: 40 tasks × 3,000 candidates, 0 with any mismatch.
- Trajectory at 10 reference s: native3 and kernel give rows, library and charged counters identical to Python.
- Probe throughput: 390k → 440-470k candidates/s.
- Profile at identical work: bidir forward 1.08 → 1.00 s; total 6.25 s.

**Why decompose was not ported (decision):**
- Decompose body synthesis is 0.5 s (7.8 %), in 7 of the 25 tasks. Most of it is the Python `_BodyEnum` (search.Enumerator
  with semantic pruning, a complete rule and per-candidate stepping, about 0.3 s) and `_vals` executions (about 0.15 s).
- An exact port needs a stepping API on the native enumerator plus semantic pruning and the complete rule. That is
  about 5 % of wall for real work, so it is deferred.
- Remaining time is now spread: no single component above 16 %, and the largest are already native.

## Concept memo one-step replay and per-solve memory records (2026-12-20, for the v7 merge)

**Memo replay (`rei/work.py`, `MEMO_FAST`, on; accounting stays v7).** A memo hit applies the entry's precomputed totals
in one step when all of these hold:
- the meter's charge is `Meter.charge` itself;
- the strict dicts are plain dicts (no enclosing memo miss is logging them);
- every amount and unit rate is non-negative;
- units + the entry's total ≤ limit (or there is no limit, or the run defers checks).

Then no per-event check could fire, so counters, the strict COUNTS/DETAIL (same key insertion order) and the outcome
equal the event-by-event replay. Otherwise the replay goes event by event, as before.

Tests (`tests/test_memo_replay.py`):
- the fast path is taken, with counters, result and strict state identical to the event-by-event replay;
- limits at 0, half and the total minus 1 exhaust identically, and those replays go event by event; a limit exactly at
  the total fits;
- strict diagnostics are identical under strict-v1.

Equivalence:
- Solves: python = native3, 25/25, every charged counter.
- Trajectory against the Python reference recorded before this change: rows, library and charged counters identical
  (memo hits 2,893 on both).

The (battery, body) key cache was measured and not added. The key costs about 3 % of the wrapper's time: in the
profile, 1,266 hits and 124 misses, and the 124 misses (real `learn_concept`: battery executions plus `props`) are
about 84 % of the graph-build time. Graph build 0.89-0.94 → 0.81 s. The remaining lever there is a native
`learn_concept`, not the replay.

**Per-solve memory records (`work.MEM_RECORDS`, on; recorded only, never charged).** Each `meter.solves` record gains
`mem`:
- `rss_before` / `rss_after` / `rss_peak_before` / `rss_peak_after`: Windows working set, or Linux statm and ru_maxrss;
- `native: {bidir|reibest: {searches, retained_max, retained_sum, nodes_max, table_bytes_max, table_bytes_sum}}`, from
  O(1) native probes (`Search.mem_brief`, `Enumerator.mem_brief`) after each slice or run.

Table bytes are capacity-based and exclude Full-mode value payloads. `ab.py solves` prints the records under `mem`.

## LANG-2b induce.py: profiled, not ported (2026-12-20)

`profile_induce.py` was run on the MBX tree at 59419eb, which includes I1 from 5789b3c. Setup:
- the LANG-2b development smoke's 12 synthetic concepts (no custodian material);
- REI's full ordinary solve, native2, work budget;
- private branches from a dev capture (S0-S3 s0);
- real wall time measured in deduce, `Inducer.cores` and `synthesize`.

Results: `results/profile-induce-smoke.json`.

| arm | solve wall | deduce wall | induce wall | induce / deduce | induce / solve | synthesized candidates | µs per candidate | hidden-valid |
|---|---|---|---|---|---|---|---|---|
| I1 1× | 9.24 s | 1.46 s | 0.15 s | 10 % | 1.6 % | 19,271 | 7.4 | 8 / 12 |
| I1 4× | 16.85 s | 2.44 s | 0.49 s | 20 % | 2.9 % | 75,250 | 6.4 | 9 / 12 |
| B0 1× | 22.74 s | 5.31 s | none | | | | | 3 / 12 |
| B0 4× | 51.37 s | 18.07 s | none | | | | | 5 / 12 |

**Decision: no port.**
- Synthesis costs about 7 µs of real time per candidate, while v7 charges about 0.3 ms of virtual time per candidate
  (README's calibration). The work allowance therefore binds about 40× before wall time does.
- At fixed v7 work a native synthesizer would evaluate the same candidates and reach the same bodies; solve rate cannot
  change. It would save at most about 3 % of wall time.
- I1 shortens solves overall: total wall 9.2 s vs B0 22.7 s at 1×, because solved concepts stop early.
- Revisit only if a later level (I2-I4, or CONST-1 strategies plugged into `synthesize`) makes synthesis a large share
  of wall time. The port would then have to reproduce the enumerator charges exactly ('generated' / 'executed' per
  candidate, 'visits_logical' = nodes × rows).

## CONST-1 literal operators under native2 / native3 (2026-12-20)

**Question:** const-compose's `rei/const1.py` adds zero-arity literal operators `c_<n>` (Python-only, installed in
scope). Does every native path handle them exactly?

**Setup.** `const1_native_diff.py` was run on const-compose's branch (60f51a7: a0c6084 plus the main merge with v7 and
NATIVE-3).
- Material: 40 dev tasks (stride 15 over S0A-S3B, from the main session's staged copy).
- Arm K-SABC, with screen.py's protocol: CTX REI, each task in its own exam with a fresh meter, 10 s.
- Backends: Python, native2 and native3, each in its own process.

Results: `results/const1-native/`.

| backend | rows identical to Python (route, fit, hidden, program, units, all logical counters) | fit / hidden-valid | programs with literals |
|---|---|---|---|
| native2 | **40 / 40** | 10 / 10 | 5 |
| native3 (before the fix) | 15 / 40 (25 differ in counters only: structural, executions, visits; same programs) | 10 / 10 | 5 |
| native3 without native deduce | 40 / 40 | 10 / 10 | 5 |
| **native3 after the fix** | **40 / 40** | 10 / 10 | 5 |

**Cause, fixed in `rei/native_deduce.py`.** rei.deduce took its native context (holding a kernel) before building a
scan's predicates. Building them calls `deduce.K`, which under CONST-1's switch A installs literal operators lazily. The
native label and filter scans then ran programs containing `c_<n>` on a kernel built before those operators existed.
The programs failed where Python evaluates them: a silent mis-execution that changed the search path, not the final
programs here. The context now fetches the kernel for the operator table in force at every call (a cached lookup). If
a table ever has no kernel, it raises rather than mis-executing. Default REI never installs operators mid-deduce, so
nothing changes without CONST-1.

**Direct probe** (`results/const1-native/probe.json`): 10 literal-bearing programs × 4 inputs, plain and strict-v1,
native2 and native3 kernels, against REI's metered Python execute.
- `execute_one`: 0 mismatches. Plain contexts: status 0/1 (the literal runs through its Python function inside the
  native kernel). Strict-v1: status 2 (clean fallback to the exact Python path).
- `fits_scan` in strict-v1 raises "runtime type outside the native semantics" on literal programs instead of falling
  back. This is not reachable from REI: `native_fitscan` refuses strict contexts (`allow_strict=False`), and literals
  never reach enumerator trials, because they are installed only while a program containing them executes.

**Other paths:**
- The bidir enumerator, REI-best Search, reach and backward never see literals: the operators are installed only during
  those programs' executions; the enumerators' operator tables and the concept library hold expanded (digit) forms.
- Their native counters in the differential: Search 127 factorial + 30 typed, no fallbacks; native3 fit scans 65
  native, no fallbacks.

## Lifelong meters beyond 2^53 units (C2-DEV invalid run, 2026-12-20)

**Symptom.** C2-DEV at aaab1cf ran each 7-session stream with one meter under the real clock. Once cumulative units
passed 2^52, `native_factorial._meter_state` refused every native search, and the native3 fit scans through the same
check. The search fell back to Python ("units beyond exact float range"): 1,058-1,624 search fallbacks and 548-561
fit-scan fallbacks per job.

**Cause.** The guard existed because the Rust meter mirror computed `Meter.seconds()` as
`units as f64 / scale as f64`, which equals Python's correctly rounded `int / int` only while both operands are exact
in f64. Integer accounting itself was exact (i128 with i64 counters and limit).

**Fix.**
- `search::div_round`: a correctly rounded i128 / i128 → f64 division (round half to even), so native virtual seconds
  equal Python's at any magnitude.
- The guard now refuses only beyond 2^62 (the i64 boundary, about 1.5 years of reference work).

**Checks:**
- `tests/test_big_units.py`: the division equals Python's on about 10,000 random and edge cases (ties around 2^53,
  up to 2^100); the adapter accepts a meter at 4 × 2^53. A local sweep of 80,206 cases also matched.
- Search harness with every meter preloaded (`--preload-units`), 0 mismatching and no fallbacks:
  - native3 (compact, lazy, kernel; work, exhaustion, slices, virtual-seconds variants) at 4 × 2^53: 720 runs;
  - native2 at 2^60: 720 runs.

**Earlier runs were not affected.** Gate 0 and the CTX runners use a fresh meter per session; the v7 suites'
trajectories use one meter for 2 sessions; CURRICULUM-1 uses one per stream (at most about 1.2e14 units). All stay far
below 2^52, which matches their 0 recorded fallbacks. Only C2-DEV's lifelong real-clock streams reached the limit.
