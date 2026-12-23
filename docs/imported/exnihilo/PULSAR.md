# PULSAR: measured speedups for the Genesis/Cosmos engine (2026-12-02, branch work, development)

PULSAR asks how much faster the existing machinery can run without changing what it computes. Rules followed:

- profile before optimizing;
- `cosmos.execute` stays the trusted reference interpreter;
- every fast path sits behind a flag that is OFF by default (`exnihilo/pulsar.py`, `pulsar.configure([...])`);
- every flag reproduces the reference exactly: same `digest(state)`, behaviour sets, trial order and solutions.

Every optimization is also written up below as a mechanism record for OUROBOROS (docs/OUROBOROS_ENV.md).

## 1. Benchmark suite (`examples/pulsar_bench.py`)

Each workload runs in its own fresh process, so peak memory is measured per workload.

| workload | content | budget | correctness fingerprint |
|---|---|---|---|
| `enum` | plain typed bottom-up enumeration with observational equivalence (`search.Enumerator`) on CA2 generated tasks: `ca2_diag.generate` seeds 1–3, first 4 related + 4 unrelated tasks each (24 tasks). Substrate: A3 + higher-order (`h_map`, `h_filter`), as in `ob1_engine.py` / `ab1_headroom.py` | 20,000 executed candidates per task, a fixed count rather than wall-clock | behaviour set, every admitted trial (program + signature, in order), first solution and its index |
| `genesis` | deterministic Genesis cycle on 16 CA2 training tasks (seed 1): wake, then `knowledge.compress`, then `knowledge.fit_grammar`, then a second wake with library and grammar | 4,000 candidates per task per round | solved programs, library, operator costs |
| `cosmos` | Cosmos portfolio mode (`cosmos.step`, mode `portfolio`, seed 42, `initial_cases`); includes `sleep` every 25 trials | 1,500 trials (`--scale 3`: 4,500) | `digest(state)` |
| `rs1` | RS1 v2 worlds (`rs1_v2.run_arm`): variants clean / entangled / complementary × 2 worlds × arms random, bfs, obs, learn+m | 20,000 steps per run | tools acquired with step indices, archive sizes |

**Reported per workload:**

- wall seconds and process CPU seconds;
- candidates per second (enum, genesis);
- time to first valid solution (enum: first program reproducing the visible outputs, checked on hidden cases);
- peak working set (Windows `GetProcessMemoryInfo`; POSIX `ru_maxrss`);
- the fingerprint.

```
python examples/pulsar_bench.py run OUT.json [--workloads enum,genesis,cosmos,rs1] [--opt FLAG,...] [--scale 1]
python examples/pulsar_bench.py one WORKLOAD [--opt ...] [--profile OUT.prof]
python examples/pulsar_bench.py time OUT.json WORKLOAD --arms ref,FLAG,FLAG+FLAG [--reps 5] [--scale 1]
python examples/pulsar_report.py results/pulsar-2026-12-02/time_*.json
```

`time` runs the arms back to back in a rotating order, one process at a time, and stops with an error if any arm's
fingerprint differs from the reference arm's. `pulsar_report.py` reports **paired** speedups: reference seconds divided
by arm seconds within the same repetition, then the median and range over repetitions.

### Finding: the higher-order pool depends on machine speed

`search._make_pools` builds the element-function pool for `h_map` / `h_filter` under a wall-clock budget
(`POOL_SECONDS = 5`, 2.5 s per operator). On this machine level 3 of the pool does not finish in time: 118 of 604
level-3 functions after 2.5 s; the complete level takes about 6 s. A faster engine, or a less loaded machine, therefore
gets a larger pool and a different search space.

This affects every experiment that uses the higher-order substrate (CA2 with A3+HO, AB1, OB1): pool contents, and
therefore results, vary with machine load. It also means that the PULSAR fast paths, if switched on in those
experiments, would change their pools.

The benchmark installs a pool built to a fixed **candidate count** instead (1,500 per element type, about what the
2.5 s budget reaches on the reference engine; `deterministic_pools`). **Recommendation:** OB1 and later experiments
should build the pool by count, not by time.

## 2. Profile (cProfile, before optimizing)

Profiles were run on the reference engine. Absolute times are inflated by the profiler; the shares are what matter.

**Enumeration (Genesis wake, 116,000 candidates, 148.9 s profiled):** `cosmos.outputs → execute` takes **88 %**.

| cost | share of total | why |
|---|---|---|
| `bounded` (value checks) | 44 % (cumulative) | runs on every node output; at depth 0 it calls `json.dumps` just to check the 64 KiB size limit, then discards the string |
| `size` | 22 % | `execute` calls it twice (directly and again inside `infer`), on every input |
| `infer` | 19 % | re-typed for every input, although all inputs of a world share one kind |
| JSON encoding (`dumps`/`encode`/`iterencode`) | about 35 % (overlaps the rows above) | 7.75 M `json.dumps` calls; each builds a new `JSONEncoder` |
| tree re-evaluation (`ev`) | 48 % (cumulative, includes the bound checks it calls) | every candidate `[op, child]` re-runs the whole child tree on every input, although the child's outputs were computed when the child was admitted |
| higher-order element functions | 12 % | `h_map`/`h_filter` function bodies applied per list element |

**Cosmos portfolio (4,500 trials, 176.4 s profiled):** `sleep` takes **55 %**. It rebuilds the corpus and its subtree
counts from all trials every 25 trials, so its cost grows quadratically with the number of trials.

| cost | share of total | notes |
|---|---|---|
| `size` | 21 % | sleep's corpus and subtree loops 11 %; `infer` 13 % |
| `fit_model` | 12 % | its walk calls `infer` on every subtree, which is quadratic in tree size |
| `refs` | 10 % | the `_step` bank filter: 200 past trials per step, recursive set unions, `set(active)` rebuilt for every trial |
| `partition_of` | 10 % | |
| `json.dumps` | 24 % | across all callers |

**RS1 (24 runs × 20,000 steps, 18.6 s profiled):** `actions(w, s)` takes **73 %**. It is recomputed for every step and
for every archive cell signature.

## 3. Optimizations and measurements

Timing conditions: Windows 11, 14 cores / 20 threads, Python 3.12. The machine was **shared**: the corrected OB1 run
and other sessions ran concurrently, at 44 % machine load or more. Absolute seconds therefore drift 2–3× between
repetitions, even for the same arm. The table gives paired medians with their ranges.

Wall-clock speedups for small effects (under 1.5×) are not reliable at this noise level. CPU time is less affected
but not immune, because cores are shared between hardware threads. Every timed run of every arm had the reference
fingerprint.

Peak memory is the per-process working set.

| id | flag(s) | workload (paired reps) | wall speedup (range) | CPU speedup (range) | peak MB, ref → arm | verdict |
|---|---|---|---|---|---|---|
| M1 | `child_outputs` | enum, 24 tasks × 10,000 cands (3) | **×3.56** (2.75–5.59) | **×3.40** (3.20–3.59) | 66 → 70 | large; 876 → 4,652 cands/s |
| M1+M3 | `+fast_dump` | enum (3) | ×4.97 (0.98–16.3) | ×4.24 (1.71–6.77) | 66 → 70 | M3 adds about ×1.25 on top of M1 |
| M2 | `struct_cache` alone | enum (3) | ×0.91 (0.37–4.92) | ×1.26 (0.47–2.06) | 66 → 66 | not distinguishable from noise |
| M1+M2+M3 | all three | enum (3) | **×5.62** (3.86–5.89) | **×4.19** (3.87–4.52) | 66 → 71 | 876 → **5,156 cands/s**; summed time to first valid solution 24.5 s → 4.0 s (8/8 solved and valid in every arm) |
| M1+M2+M3 | all three | genesis, 2 rounds × 16 tasks × 4,000 cands (3; heavy load) | ×5.60 (4.54–5.79) | ×5.39 | 27 → 28 | 917 → 5,124 cands/s |
| M1+M2+M3 | all three | genesis (5; lighter load) | ×5.28 (2.87–6.79) | ×5.19 (3.81–5.86) | 28 → 28 | |
| M1+M2+M3+M3b | `+scalar_bounds` | genesis (5) | **×6.57** (4.58–9.03) | **×6.53** (5.68–7.39) | 28 → 28 | M3b adds about ×1.26; 4,162 → 25,000 cands/s at this load |
| M4 | `rs1_actions` | rs1, 24 runs × 20,000 steps (5) | ×1.31 (0.83–1.75) | ×1.49 (1.22–1.86) | 28 → **115** | modest gain for 4× memory: the memo keeps every visited state's action list |
| M5 | `sleep_corpus` | cosmos, 4,500 trials (5) | ×1.22 (0.57–2.34) | ×1.28 (0.89–1.95) | 33 → 35 | probably positive, not resolved |
| M6 | `step_refs` | cosmos (5) | ×0.96 (0.36–1.35) | ×1.02 (0.58–1.13) | 33 → 33 | no measurable gain |
| M5+M6 | | cosmos (5) | ×1.11 (0.36–1.26) | ×1.28 (0.73–1.86) | 33 → 34 | |
| M7 | `fit_model_fast` | cosmos (5) | ×0.99 (0.89–1.13) | ×0.98 (0.89–1.08) | 34 → 34 | no measurable gain alone |
| M5+M6+M7 | all three | cosmos (5) | **×1.38** (1.14–2.18) | **×1.62** (1.39–1.86) | 34 → 35 | modest; every pair positive |

**Summary.**

- **The enumerator is 4–6.5× faster with identical results.** Almost all of the gain comes from M1, compositional
  evaluation from children's outputs, which is the mechanism the OUROBOROS design anticipated. M3/M3b add about 1.25×
  each on top. M2 has no measurable gain at all.
- **Cosmos gains are modest.** About 1.4× wall and 1.6× CPU at 4,500 trials, with no single mechanism resolvable at
  this noise level.

**Lesson (profiler inflation).** Under cProfile, M5+M6 halved the Cosmos run (176 s → 88 s). Without the profiler the
gain is about 1.3×. cProfile inflates the cost of many small Python calls, which is exactly what these mechanisms
remove, so profiler shares overstate the payoff of call-elimination. Use profiles to locate costs, and paired
unprofiled runs to measure gains.

## 4. Mechanism records (for OUROBOROS)

Each record states a rewrite of how the engine computes, the precondition under which it is semantics-preserving, how
equivalence is checked, and the measured gain. These records are the reference set OUROBOROS should rediscover
(OUROBOROS_ENV §3, arm d: the hand-made ceiling).

**M1 `child_outputs`: compositional evaluation (reuse children's outputs)**
- *Rewrite:* `outputs([op, c1..ck], xs)` becomes, for each input i, `op(v(c1,i), ..., v(ck,i))`. Here v(c,i) is the
  value c produced on input i when c itself was executed and admitted. One operator application per input replaces a
  full tree evaluation.
- *Cache entry per admitted program:* the raw value per input, taken before the root-only output-kind check (a parent
  receives the raw value: `length(d_head(x))` on a list of lists is defined although `d_head(x)` alone is not), plus
  an error marker and the node-visit count (fuel).
- *Exactness rules:*
  - the fuel charge of a cached subtree is its visit count;
  - a cached error re-raises as a caught error;
  - higher-order function slots are evaluated per element and never use the cache;
  - the root's bound check also yields its serialization, so `dump(out)` is free.
- *Precondition:*
  - bottom-up enumeration, with children shared by reference (their `id()` is stable because levels keep them alive);
  - library empty; no work meter active; SELF_RELATE off;
  - program depth ≤ 9 < 24 (the reference's depth guard can never fire);
  - otherwise the reference path is used.
- *Equivalence check:* identical outputs and serialization against `cosmos.outputs`; identical enumerator state.
- *Gain:* ×3.4 CPU (paired range 3.2–3.6), ×3.6 wall on CA2 enumeration; 876 → 4,652 candidates/s; +4 MB peak.

**M2 `struct_cache`: structural facts from children**
- *Rewrite:* `size`, depth, `redundant` and `infer` of `[op, c...]` are computed from the children's cached tuples:
  - size = 1 + Σ sizes; depth = 1 + max depths;
  - redundant = (root self-pair by serialization) ∨ any child redundant ∨ any child is `render`;
  - kind from the operator signature and the children's kinds.
- *Precondition:* every child is cached and typed for the same input kind (for a function body: for its own element
  kind); SELF_RELATE off.
- *Gain:* not measurable alone (×1.26 CPU, range 0.47–2.06), and no clear addition on top of M1+M3 (×4.19 vs ×4.24 CPU). Kept as a documented mechanism. A candidate for removal if it buys nothing on longer runs.

**M3 `fast_dump` / M3b `scalar_bounds`: cheaper serialization and bound checks**
- *Rewrite:*
  - flat lists of exact ints are serialized as `'[' + ','.join(map(repr, x)) + ']'` (byte-identical to the JSON
    encoder);
  - other values use one reused `JSONEncoder` with `dump`'s settings;
  - M3b: interior int and bool outputs are bound-checked without serializing them (an int can only violate the
    numeric bound; a bool's JSON is 4–5 bytes).
- *Precondition:* `type(v) is int` exactly (bools excluded). The 64 KiB check is still computed on the encoded
  bytes.
- *Gain:* M3 about ×1.25 on top of M1 (enumeration, ×4.24 vs ×3.40 CPU); M3b about ×1.26 on top of M1+M2+M3 (Genesis wake, ×6.53 vs ×5.19 CPU).

**M4 `rs1_actions`: memoize a pure environment function**
- *Rewrite:* `actions(w, s)` is cached per (world, state).
- *Precondition:* the function is pure, states are hashable tuples, and callers never mutate the returned list.
- *Gain:* ×1.49 CPU, ×1.31 wall on RS1, at 4× peak memory (28 → 115 MB).

**M5 `sleep_corpus`: incremental corpus**
- *Rewrite:* sleep's corpus (shortest program per root behaviour) and subtree counts are kept across sleeps. Only
  trials appended since the last sleep are expanded; when a corpus entry is replaced by a smaller program, its subtree
  counts and arm credits are withdrawn first.
- *Precondition (checked; otherwise a full rebuild):*
  - the same trials list object, which has only grown;
  - no world removed; SELF_RELATE unchanged;
  - trial records and library programs are not mutated in place (pruning replaces `s['trials']`).
- *Gain:* ×1.28 CPU (0.89–1.95) alone at 4,500 trials, not resolved. Its saving grows with the number of trials (the reference sleep is quadratic).

**M6 `step_refs`: hoisting and an explicit stack**
- *Rewrite:* `set(active)` is built once per step instead of once per inspected trial; `refs` uses an explicit stack
  instead of recursive set unions.
- *Precondition:* none (pure).
- *Gain:* none measurable (×1.02 CPU).

**M7 `fit_model_fast`: bottom-up kinds in a post-order walk**
- *Rewrite:* the walk already infers every child's kind before visiting the node, so the node's kind comes from its
  signature and the children's kinds instead of from `infer(q)`, which re-walks the subtree (quadratic). Counts and
  abort points (type errors after the row update) are unchanged.
- *Precondition:* no higher-order operators installed (the reference walks a function body with the root kind).
- *Gain:* none measurable alone (×0.98 CPU). M5+M6+M7 together: ×1.62 CPU (1.39–1.86), ×1.38 wall.

## 5. Equivalence evidence

- `tests/test_pulsar.py` (14 tests):
  - **M1/M3 compositional evaluation** equals `cosmos.outputs` on 400 random programs (base + A3 + higher-order) and
    10 tricky inputs: empty lists, nested lists, values at the 1e12 bound, a 200-element list, floats. It also covers
    a runtime kind that differs from the inferred kind (`length(d_head(x))` on a list of lists), fuel exhaustion
    inside nested `h_map`, and numeric/collection bounds and errors.
  - **M2** equals `size`/`redundant`/`infer` on more than 1,000 subtrees.
  - **The enumerator** with every flag combination produces identical levels, seen sets, trial counts and
    `digest(state)` on lists with the higher-order substrate, with macros and grammar costs, and on text and record
    worlds.
  - **M5/M6/M7** keep the Cosmos portfolio state hash after 400 trials, alone and combined.
  - **M3b** matches the reference value checks on boundary values (±1e12, bools, NaN, strings).
- **Default off reproduces `main`** (repo lesson). `main`'s `exnihilo/` was exported with `git archive` and run next
  to the branch, with identical results:
  - Cosmos portfolio after 1,500 trials: `ccc1e611…` on both, and also with every flag on;
  - enumerator (A3+HO, 3 levels, 9,377 candidates): `08ce1b22…` on both, and also with every flag on.
- **Benchmark fingerprints** are identical for every arm in every timed run, and at full scale (§6).
- **Full unit suite after all changes:** 196 tests OK (2 skipped). An earlier run under heavy load failed
  `test_exchange.test_sandbox_kills_at_deadline`, a wall-clock assertion (3.49 s against a 2.9 s limit); it passes
  alone in 1.05 s and in the final run. `exchange.py` is untouched.

## 6. Full-scale run

This was one unpaired run per engine, at the end of the session, when the machine was lightly loaded (wall ≈ CPU).
The all-flags arm is M1, M2, M3, M3b, M4, M5, M6 and M7. Files: `results/pulsar-2026-12-02/full_ref.json` and
`full_all.json`.

| workload | reference | all flags | speedup | peak MB | fingerprint |
|---|---|---|---|---|---|
| enum (24 tasks × 20,000 cands) | 121.3 s, 3,958 cands/s | 21.2 s, 22,683 cands/s | **×5.7** | 106 → 119 | `d3b349f4…` both |
| enum: time to first valid solution, summed over 9 solved tasks (9/9 valid) | 7.71 s | 1.26 s | ×6.1 | | |
| genesis (2 rounds × 16 tasks × 4,000 cands) | 26.1 s, 4,437 cands/s | 3.9 s, 29,624 cands/s | **×6.7** | 28 → 28 | `cc817c03…` both |
| cosmos (1,500 trials) | 2.52 s | 1.92 s | ×1.3 | 28 → 28 | `ccc1e611…` both |
| rs1 (24 runs × 20,000 steps) | 5.76 s | 3.81 s | ×1.5 | 27 → 114 | `9046a037…` both |

The "~900 candidates/s" figure for this substrate is a **loaded-machine** figure: the same reference enumerator ran
at 876/s during the timing runs and at 3,958/s here. Compare speeds within one run only (repo lesson on cross-run
levels).

## 7. What was not done, and what the profile says about it

- **Interned expression DAGs / structural sharing.** The bottom-up enumerator already shares children by reference
  (`[op, child]` holds the child object stored in its level). That sharing is what makes the `id()`-keyed caches of M1
  and M2 sound. Full hash-consing would matter in Cosmos, where `expanded`/`compact` rebuild trees and key memos by
  `dump`, but it is not measured.
- **Bytecode or a compiled evaluator.** After M1 the enumerator applies one operator per input, so compiling whole
  trees has little left to save. Two places would still gain:
  - higher-order element functions, applied per list element (12 % before M1; inside `evaluate` after);
  - Cosmos `execute` on sampled programs (`partition_of`, `observe`).

  This is the next candidate if Cosmos throughput matters.
- **Operator fusion and partial evaluation.** The profile shows no dominant operator chain. With M1, nested operators
  are never re-evaluated, so fusion saves nothing in enumeration.
- **Native code.** Not justified yet. After M1–M3 the enumerator's remaining cost is Python bookkeeping per candidate:
  the `evaluate` loop over inputs, the root `bounded_dump`, the struct check, OE dictionary inserts. A native kernel
  would have to reimplement every operator and its error semantics, and would duplicate the trusted kernel.
- **Remaining Cosmos costs** after M5–M7: `partition_of` and `execute` on sampled programs (no child cache applies
  outside bottom-up enumeration), `fit_model` still O(corpus) per sleep, and JSON keys in the bank sort.
- **Not measured:** the OB1 engine (`examples/ob1_engine.Guided`) and AB1 `Collect` call `cosmos.outputs` directly in
  their own `_try`, so the flags do not reach them yet. Porting M1 there is mechanical, but it changes those
  experiments' pools (see the pool finding in §1), so it should wait until the pool is built by count.

## 8. Scope update (Astra, relayed 2026-12-02): throughput without losing capability or rigor

**Constraints followed.** Only capability-preserving optimizations: compilation and specialization, caching,
parallelism. Nothing reduces search depth, prunes possibly-valid hypotheses, weakens evaluation, or touches frozen or
running experiments: the OB1 files are imported, never modified.

**Two endpoints.**

- **Fixed objective** (same result, less time): fixed candidate budgets with identical decisions. Fingerprints
  enforce this; see §3, §6 and the OB1 table below.
- **Fixed compute** (more solved with the same resources): equal wall seconds per task.

### 8.1 Highest-value target: OB1 mechanism overhead (`examples/pulsar_ob1.py`)

In the OB1 dev run, learned mechanisms cost about 14.6 % of search wall time (`pred_seconds` about 300 of about
2,050 s per arm). Every candidate received all nine `ob1_diag.feats` features, which re-serialize every output element
and rebuild the target's element sets, although E's rules read only `op`, `level`, `kind`, `const` and `len_ratio`.

**Compiled mechanisms.** A rule set becomes a closure over a *lazy* feature view:
- each feature is computed on first access, with the reference arithmetic (identical floats);
- task constants are precomputed (target element sets, input serializations);
- the per-input serializations come from M1 for free;
- `len_ratio` is computed without building the element sets.

**FastGuided** is `ob1_engine.Guided` with M1/M3/M3b. Deferred representatives keep their cache entries, so release
and the exact catch-up are unchanged.

**Rules** are the stored E and D+ rules from `results/ob1-dev-2026-12-02.json` (no re-mining); B2 uses lmax = 4. The
S and D mechanisms are not stored in that file, so they were not run.

**Dev tier:** CA2 families 14–16 (OB1's development families), 8 tasks each, 9,000 candidates (fixed objective) and
10 s (fixed compute) per task. 8 workers, ref and fast jobs shuffled together on a loaded machine (wall about 3× CPU).
Ref and fast made identical decisions in all **96/96** ref/fast pairs at the fixed budget.
File: `results/pulsar-2026-12-02/ob1_dev.jsonl`.

| arm | CPU s, ref → fast (fixed objective) | mechanism µs per candidate, ref → fast | mechanism share of search, ref → fast | avoided execution ÷ mechanism cost, ref → fast | valid at 10 s, ref → fast |
|---|---|---|---|---|---|
| plain | 77.1 → 14.9 (**×5.2**) | – | – | – | 7 → 9 |
| E | 76.8 → 16.5 (×4.7) | 65.9 → **8.3** (×7.9) | 8.6 % → 4.0 % | **0.52 → 1.19** | 7 → 8 |
| D+ | 81.0 → 15.4 (×5.3) | 73.6 → 7.4 (×10) | 7.5 % → 4.0 % | 0.60 → 1.18 | 7 → 8 |
| B2 | 86.9 → 15.9 (×5.5) | 106 → **2.2** (×48) | 11.7 % → 1.3 % | 0 → 0 (never fires) | 6 → 8 |

**Reading.**

- **The ratio.** "Avoided execution ÷ mechanism cost" = pre-execution deferrals × search seconds per executed
  candidate ÷ mechanism seconds. Compiled, E's pre-deferrals save more execution time than the mechanism costs (1.19);
  interpreted, they did not (0.52). Post-execution deferrals (25,465 for E) avoid unknown descendants and are not
  counted, so the ratio is a lower bound on the avoided work.
- **What this does not show.** It does not show that guidance helps solving: at the fixed objective every arm solves
  the same 7 tasks, as in OB1 dev, where no mechanism beat plain.
- **An earlier version** computed `len_ratio` together with the set features: 27.7 µs per candidate, ratio 0.53
  (`ob1_dev_v1_lazy_coarse.jsonl`). Laziness has to follow what each rule actually reads.
- **B2** cost 11.7 % of search and never fired on these tasks. Compiled, it costs 1.3 %.
- **The 10 s column** has small numbers (24 tasks, one run, concurrent workers): a direction, not an estimate.

### 8.2 Fixed-compute capability on the benchmark tasks

24 CA2 tasks (seeds 1–3, the bench's development tasks), an equal 5 s of wall time per task, ref and fast running
side by side so they share the machine load. The hidden-case check is re-run for every solution. Files:
`results/pulsar-2026-12-02/capability_ref.json`, `capability_fast.json`.

| engine | candidates executed | solved | valid on hidden cases |
|---|---|---|---|
| reference | 414,470 | 9 | 9 |
| M1+M2+M3+M3b | 2,534,169 (×6.1) | **16** | **16** |

This is development data from one run. It is the throughput-to-capability link Astra asked for, not a generalization
claim.

### 8.3 Runner infrastructure

- **Experiment profiles.**
  - `pulsar_bench.py --tier smoke|dev|confirm`: scale 0.05 / 0.25 / 1.0, with 1 / 3 / 5 timing repetitions. Smoke is
    10–60 s per workload; confirm is the full workload with 5 paired repetitions.
  - `pulsar_ob1.py --tier smoke|dev|confirm`: 1 family × 4 tasks (about 30 s on 8 workers), 3 × 8, and 10 × 24 (the
    full OB1 family set).
- **Visibility.**
  - live progress with an ETA (stderr streams through the runner);
  - per-stage timing in every result: `stages` = generate / pool / enumerate / validate for enum; generate / pool /
    wake / select / abstraction for genesis;
  - machine load is recorded at every timed run.
- **Restarts.** Every finished unit is appended at once to a checkpoint (`OUT.ckpt.jsonl`, or the OB1 jsonl), and
  `--resume` skips finished units.
- **Profiling by stage.** `pulsar_report.py profile RUN.prof` attributes self time to serialization, value checks,
  execution, structure/typing, candidate generation, validation, mechanism, learning/sleep and bookkeeping. Built-in
  calls are charged to the stage that called them.
  - Genesis wake, reference: structure/typing 30 %, serialization 26 %, value checks 25 %, execution 15 %.
  - After M1–M3: serialization 34 %, execution 29 %, typing 17 %, value checks 12 % (of a run about 5× shorter).
  - Peak memory is reported per workload process.
- **Content-addressed cache** (`pulsar.cached`, `--cache`).
  - *What it holds:* deterministic inputs only (CA2 task generation, count-built pools).
  - *Key:* sha256 of (name, parameters, the source bytes of `exnihilo/*.py` + `ca2_diag.py` + the bench), so any code
    change invalidates the entry. Writes are atomic.
  - *Isolation:* names that look like evaluation (hidden, held, eval, valid, fits, confirm, score) are refused, and
    every hidden-case check is re-run (tests: `test_pulsar_ob1.ContentCache`).
  - *Measured:* identical fingerprints with and without the cache. With a warm cache, a smoke Genesis run drops from
    27 s to 0.9 s and a smoke enum run from 70 s to 19 s. The count-built pool costs 20–38 s per process under load,
    and OB1 rebuilds it in every worker.
- **Parallel evaluation.** `pulsar_bench.py run --workers N` runs independent workloads in parallel processes;
  `pulsar_ob1.py --workers N` runs jobs in a process pool. Fingerprints are unaffected. Wall-clock comparisons across
  concurrent workloads are not valid; use `time`, which is paired and runs one process at a time.

### 8.4 Next (by measured headroom)

1. **Port FastGuided and compiled mechanisms into the OB1 engine proper.** This must happen after the corrected OB1
   run finishes, and only with the pool built by count. The expected effect is about 5× search throughput and a
   mechanism cost of about 8 µs per candidate instead of about 66.
2. **Serialization is now the largest stage (34 %).** Behaviour keys could be hashed tuples of values instead of JSON
   strings. That changes the key representation, so it needs its own equivalence argument (JSON equality vs value
   equality for 1 vs 1.0 vs True).
3. **Confirm tier for the OB1 comparison** (10 families × 24 tasks) on a quiet machine.

## 9. Integration (approved by Frank and Astra, 2026-12-02)

### 9.1 Execution profiles: one switch

`exnihilo.pulsar.profile(name)` or the `GRAVITAL_PROFILE` environment variable:

| profile | pool | fast paths |
|---|---|---|
| `legacy` | time-budgeted `search._make_pools` (historical) | none |
| `reference` | `search.make_pools_count(1500)`, deterministic | none (trusted evaluator only) |
| `accelerated` | same as reference | adopted: M1, M3, M3b, M5 |

- **Library default (nothing selected) is `legacy`.** Every historical, frozen and preregistered runner therefore
  replays unchanged without being edited.
- **`GRAVITAL_PROFILE` is ignored inside frozen runners** (scripts named in a `PREREG_*.md`, or `*confirm*` /
  `sealed*` scripts), with a warning on stderr.
- **New development** calls `pulsar.profile(pulsar.dev_default())`, which is `accelerated` unless `GRAVITAL_PROFILE`
  says otherwise. `examples/pulsar_fixed_time.py` uses the profiles directly.
- **Provenance.** `pulsar.stamp(seed, budget)` records source commit and dirty flag, profile, mechanisms with
  versions, pool mode, cap and fingerprint (`search.pool_fingerprint`), seed, budget, Python and platform.

### 9.2 Adoption decisions (measured)

| mechanism | decision | basis |
|---|---|---|
| M1 compositional evaluation | **adopted** | exact equivalence tests; quiet-machine gain below |
| M3 / M3b serialization and scalar bounds | **adopted** | boundary tests: huge ints, deep nesting, empty containers, collection/string/byte limits, NaN/inf, bool vs int vs float, tuples, non-string keys. Behaviour keys are still JSON strings, so 1 / true / 1.0 stay distinct (`test_behaviour_keys_adversarial`) |
| M5 incremental sleep corpus | **adopted** | identical `digest(state)` at 1,500, 4,500 and 10,000 trials; the gain grows with run length |
| M2, M6, M7 | experimental, not in any profile | no demonstrated gain |
| M4 RS1 actions memo | optional, off by default | ×1.47 at 4× memory |
| compiled OB1 mechanisms | infrastructure only | OB1 stays closed (Astra: 14.6 % overhead caps the direct gain at about 1.17×) |

### 9.3 Quiet-machine timing (machine load 2–14 %, paired, one process at a time)

Files: `results/pulsar-2026-12-02/quiet/`. Every arm matched its reference fingerprint.

| workload | reps | reference | accelerated (or flag) | speedup (paired range) |
|---|---|---|---|---|
| enumeration, 24 tasks × 20,000 candidates | 3 | 125.8 s, 3,815 cands/s | 27.2 s, 17,647 cands/s | **×4.62** (4.58–4.64) |
| enumeration: summed time to first solution | 3 | 8.06 s | 1.68 s | ×4.8 |
| Genesis wake, 2 rounds × 16 tasks | 3 | 27.4 s | 5.07 s | **×5.40** (5.32–5.42) |
| Cosmos, 1,500 trials (M5) | 3 | 2.63 s | 2.28 s | ×1.15 (1.04–1.21) |
| Cosmos, 4,500 trials (M5) | 3 | 12.3 s | 9.55 s | ×1.33 (1.12–1.46) |
| Cosmos, 10,000 trials (M5) | 2 | 39.7 s | 26.9 s | ×1.48 (1.44–1.51) |
| RS1 (M4, optional) | 3 | 6.45 s | 4.34 s | ×1.47; peak memory 27 → 115 MB |

Peak memory for the accelerated enumeration is 106 → 119 MB.

### 9.4 Fixed compute on fresh families: does speed convert to depth and solves?

Protocol frozen and committed before the run: `docs/PULSAR_FIXED_TIME_PROTOCOL.md`. Families 34–43 were verified
unused beforehand. Raw rows are stamped and stored in `results/pulsar-2026-12-02/fixed_time_34-43.jsonl`.

| profile | valid hidden-case solves (of 240) | solved on visible cases | mean completed level | candidates executed |
|---|---|---|---|---|
| reference | 61 | 61 | 3.0 (all 240 tasks) | 5.72 M |
| accelerated | **103** | 108 | 3.0 (all 240 tasks) | 27.3 M (×4.8) |

**Per family (accelerated − reference):** +5, +4, +4, +7, +4, +5, +8, 0, +4, +1. That is a mean of **+4.2** (bootstrap
95 % CI 2.8–5.6), with 9 families better and 0 worse. 42 tasks were gained and **0 lost**.

**Reading.**

- **No extra level completed.** At 10 s neither profile completes level 4 on any task: each search level is much
  more than 5× larger than the last, which matches the OB2-0 observation.
- **The gain comes from coverage of the unfinished level.** Accelerated covers about 4.8× more of level 4, in the
  same generation order, so it reaches solutions that the reference does not reach in time.
- **Why OB2-0 saw nothing.** OB2-0's 11 % skip moves the frontier too little to matter; a ×4.8 move does. The
  benefit depends on where solutions lie within the level being searched.
- **Overfit appears.** 5 of the accelerated solutions fit the visible cases but not the hidden ones. Deeper coverage
  finds more programs that only fit the visible cases.
- **Status.** One run, development measurement on fresh families, protocol fixed in advance. It is not a
  confirmation of a hypothesis.

### 9.5 Merge readiness

- **`legacy` reproduces `main` (076bf17).** `main`'s `exnihilo/` was exported and run next to the branch. Cosmos
  portfolio after 1,500 trials gives `ccc1e611…` and the enumerator (A3+HO, 3 levels, 9,377 candidates) gives
  `08ce1b22…`, identical for `main`, the branch default, `legacy` and `accelerated`.
- **Frozen material is untouched.** No diff against `main` in `research/sealed_hashes.json`, `research/world_spec.md`,
  `examples/rs1_confirm.py`, `examples/ca2_confirm.py` or any `PREREG_*.md`, and the sealed RS1 worlds file still
  hashes to `c6a90963…` (= `sealed_hashes.json`).
- **Capability records** for the registry are in `docs/PULSAR_CAPABILITIES.json`.

## 10. Files

- `exnihilo/pulsar.py`: flags and fast paths M1–M7, content-addressed cache.
- `exnihilo/search.py`: `_try_fast` (used only when M1 or M2 is on) and an `_observe` hook (no-op).
- `exnihilo/cosmos.py`: M5/M6/M7 branches; reference code unchanged.
- `examples/rs1_v2.py`: the M4 memo, off by default.
- `examples/pulsar_bench.py`: workloads, tiers, capability, checkpoint/resume, parallel run, cache.
- `examples/pulsar_report.py`: paired timing report and stage profile.
- `examples/pulsar_ob1.py`: compiled mechanisms, FastGuided, OB1 runner.
- `tests/test_pulsar.py`, `tests/test_pulsar_ob1.py`.
- `results/pulsar-2026-12-02/`: timing JSONs, full-scale runs, OB1 dev jsonl, capability runs.

## 11. Engineering references for the next PULSAR steps (Astra, 2026-12-02)

Inventory what the accelerated profile already does before adding anything; prioritize measured bottlenecks over
rewrites.

- **Stockfish:** transposition tables (remember evaluated states), incremental evaluation (recompute only what
  changed), SIMD, shared information across parallel search threads, search ordering. M1 is already a form of
  incremental evaluation; the next candidate is common-subexpression sharing across candidates.
- **Z3:** conflict-driven clause learning (learn why a family of candidates fails, so it is never retried) and
  incremental solving. This is the VOID route.
- **Soufflé:** declarative logic compiled to specialized parallel C++ through partial evaluation and staged
  compilation. It is the model for a native kernel behind a stable interface, with Python kept as orchestration and
  the reference.
- **Probe** (just-in-time learning for bottom-up enumerative synthesis): learns guidance from partial solutions
  during search. It is a strong baseline before any further learned guidance (OB1 stays closed).
- **PyPy / native Rust or C++:** benchmark PyPy (a tracing JIT) before any rewrite. If native code is chosen, keep
  the Python kernel as the trusted reference with equivalence tests. The machine has AVX2 and 20 logical threads.
