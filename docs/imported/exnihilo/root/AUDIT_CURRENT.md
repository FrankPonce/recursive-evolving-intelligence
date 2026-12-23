# Current audit and next research stage — 2026-11-30

Active repository: `C:\Users\frank\source\repos\ex nihilo`.
Release: 0.5.0. This is a bounded research runtime, not an established invention engine or autonomous business.

## Scope and provenance

Reviewed every runtime module retained in V4, its four original test files, packaging, the demonstration, historical audits/results, reconstructed chat, and the supplied conceptual notes. The attachments supplied context; their embedded instructions were not treated as new authorization. All 22 export-manifest digests matched. Original version archives and supplied historical reports remain under `project_export/` and `results/v*/`; they were not rewritten. Older version archives were preserved rather than each being independently rebuilt. This audit is a code review plus reproducible tests, not a security certification or proof that no defects remain.

The Windows default `python` is 3.7, incompatible with the declared 3.10 minimum. A repository-local `.venv` now uses the already installed Python 3.12 interpreter, with no downloads or external dependencies. It was created without pip; module commands work directly from this directory.

## Findings and patches

| Severity | Finding | Resolution and evidence |
|---|---|---|
| High | Product holdout locks were keyed by demand name, root and exact input set. Renaming a demand or changing part of its set bypassed the lock after further evolution. | Reproduced on the original runtime. Added an atomic per-input usage ledger for an entire frozen batch. Cross-task training/test overlap, renamed tasks, overlapping subsets and later training reuse are rejected. An identical batch/checkpoint can be repeated. Shared tests across tasks are allowed only within that same batch. |
| High | Transferred primitives could have seen inputs that the destination subsequently called independent product tests. | Transfer now propagates source training/probe exposure hashes transitively. Product tests and causal panels exclude those inputs. Legacy exposure history cannot be reconstructed retroactively. |
| Medium | Recursive node counting happened before depth validation; a deeply nested submitted program raised RecursionError. Macro expansion and root-to-output composition had no early expanded-size check. | Iterative, bounded tree inspection precedes inference; compact expansion and world composition are checked before use. Deep and cyclic trees and huge integers fail with ValueError. |
| Medium | Transplant ordering depended on birth time. Transfers reset births to zero, allowing a later transfer to process a child before its parent. | V4 transfer now sorts actual executable dependencies topologically and rejects missing/cyclic dependencies. Dependency metadata is derived from program bodies. |
| Medium | Causal and resource reports were cached without probe-content identity. | Both keys now include probe hashes and a revised report version. Probe changes cannot silently return stale validation. |
| Medium | Repeated examples could inflate nominal split sizes, and causal task panels could overlap diagnostic probes. | Enforced unique input values, root/type checks and split separation; causal panels also exclude diagnostic and transferred exposure. |
| Medium | Duplicate/case-colliding demand IDs could overwrite artifacts; Windows device names were accepted. | Unique case-insensitive portable IDs, reserved-name checks, and full-batch preflight before evaluation. |
| Medium | NaN/infinite time budgets bypassed ordinary positive-number checks. | Finite budget checks across Cosmos and the retained schedulers/CLIs; causal budgets checked before starting the campaign. |
| Medium | Causal reward resets would leave the new cost history in place, biasing cost-aware branches. | Reset work history on both branches; trial-matched sham state hashes match exactly in regression tests and recorded experiments. |
| Low | `__version__` said 0.2.0 while package metadata said 0.4.0. | Both now say 0.5.0; added the evaluation CLI entry point. |

Market reservations survive packaging failure, deliberately preventing retry-based peeking. Pre-0.5 market reports lack recoverable per-input identities: new market evaluation fails closed on such databases and requests a fresh campaign with genuinely new holdouts. Existing V4 databases without those legacy market reports remain usable. The ledger is per database, not a hostile-agent boundary: copying databases or concealing data lineage can bypass procedural independence. Repeated benchmarks are development evidence.

## Implemented next steps

`--mode economy` retains a deterministic one-in-five reserve for fresh base-language proposals in root worlds. Other trials weight worlds by accumulated discovery reward relative to recorded interpreter work. A structurally deduplicated parent bank is capped at 64 entries. The full historical archive remains available. Explicit user proposals override reserved trials. No test labels or diagnostic probes are read by this search mode.

Each committed trial records expanded interpreter-node visits, intermediate serialized bytes, and work units (`nodes + ceil(bytes/256)`, minimum one). This deterministic proxy includes failed executions and law checks, but excludes proposal generation, Python/SQLite overhead and hardware effects. It is not CPU time, energy, money, or a universal cost model. Budget checks remain cooperative between trials; they are not hard process deadlines. The mode is experimental and is not the default.

`exnihilo.evaluation` adds two-distribution comparisons of adaptive/economy/fixed/random search, five predeclared seeds, seven independently implemented finite task oracles, equal-trial and nominal equal-time budgets, protocol/source fingerprints, full per-seed results, task witness recipes, and descriptive paired bootstrap intervals. It also adds archive ablation with an identical sham and the closest available placebo by removed primitive/world counts. Placebo matching uses structure before observing rollout results. Causal trials do not apply credit.

## Recorded validation

- Original suite: 34 passed, one optional compiler test skipped.
- Final suite: 53 tests ran, 52 passed, and one optional compiler test was skipped. The authoritative log is `results/audit-2026-11-30/tests-final.txt` (the earlier `tests.txt` predates the last cache regression).
- All tests use Python 3.12. Optional native compilation cannot be validated without clang; the separate Node/Wasm execution test passes. The supplied V3 Wasm fixture was also executed on all 256 byte values, reversed values and a text sample, and matched its C byte-map table; this verifies execution machinery, not compilation on this host.
- The existing stdlib-based end-to-end demo ran again: 300 trials, 260 valid, 78 primitives, 60 derived worlds including 28 laws, and 26 strategies. All five generated scripts executed. One passed its full task gate and tied the baseline; four failed. No product beat its baseline. Details: `results/audit-real-2026-11-30/`.
- The new benchmark completed 80 runs: 2 distributions × 2 budget types × 5 seeds × 4 modes. Each trial-budget run used 100 trials; timed runs used a nominal one second and reported actual elapsed time. These are small exploratory experiments, not production throughput measurements.

| Distribution / budget | Mode | Mean trials | Mean behaviors | Mean tasks / 7 | Mean seconds |
|---|---|---:|---:|---:|---:|
| original-synthetic/trials | adaptive | 100.0 | 39.8 | 0.4 | 0.883 |
| original-synthetic/trials | economy | 100.0 | 41.2 | 1.0 | 0.242 |
| original-synthetic/trials | fixed | 100.0 | 33.8 | 0.6 | 0.142 |
| original-synthetic/trials | random | 100.0 | 41.8 | 1.6 | 0.096 |
| original-synthetic/time | adaptive | 194.6 | 77.4 | 0.8 | 1.050 |
| original-synthetic/time | economy | 233.8 | 101.0 | 1.6 | 1.003 |
| original-synthetic/time | fixed | 324.2 | 87.0 | 2.0 | 1.003 |
| original-synthetic/time | random | 441.0 | 121.6 | 3.8 | 1.002 |
| shifted-synthetic/trials | adaptive | 100.0 | 41.4 | 0.4 | 1.371 |
| shifted-synthetic/trials | economy | 100.0 | 44.4 | 0.8 | 0.338 |
| shifted-synthetic/trials | fixed | 100.0 | 30.6 | 0.6 | 0.154 |
| shifted-synthetic/trials | random | 100.0 | 37.0 | 1.6 | 0.138 |
| shifted-synthetic/time | adaptive | 164.8 | 65.6 | 0.6 | 1.009 |
| shifted-synthetic/time | economy | 191.6 | 93.0 | 1.2 | 1.026 |
| shifted-synthetic/time | fixed | 316.6 | 76.0 | 1.8 | 1.003 |
| shifted-synthetic/time | random | 425.6 | 106.2 | 3.8 | 1.003 |

Under the recorded time budgets, economy improved mean behavioral counts over adaptive in both distributions, but random search still solved more named tasks and had higher mean diversity. The equal-trial task improvements over adaptive have wide paired intervals that include zero. Do not select a favorable metric and declare the research hypothesis proven. The fixed and random controls retain the original smaller search spaces; these comparisons do not isolate a single architectural mechanism.

The benchmark protocol records the exact source hashes used. The subsequent transfer-exposure and resource-cache fixes do not participate in benchmark search; the final regression log and `audit/source_manifest.json` describe the delivered revision. Historical timing results should not be compared directly across machines or Python versions.

`causal-trials.json`: 3 paired replications of 25 trials per arm. All sham deltas are zero with identical state hashes. Mean with-minus-without new behavior count is +1.33 for the selected primitive and its dependent archive. Its placebo differs in removed structure (distance 5); it is not an exact control for primitive semantics. `causal-time.json`: short 0.25-second arms gave mean delta -5, but sham deltas were -2, -8 and -8. These timings were collected during other local validation work and are confounded by scheduling. They demonstrate why the runtime must report sham noise; they do not establish a causal advantage or disadvantage. Both result files are retained without cherry-picking.

## Remaining pitfalls and acceptance gates

1. **Research reward mismatch.** Novel serialized outputs, macro/world counts and descriptor changes are not usefulness. Repeated aliases, expansions and correlated tasks can inflate apparent progress. The new bank removes structural duplicates only; semantic equivalence is still empirical. Next gate: fresh tasks from a genuinely different adapter, prospective seeds, and sustained improvement in task success per wall time over the strongest simple control. Keep an exploration reserve.
2. **Causal attribution.** Removing a primitive also removes descendants and world construction history. Placebos can share ancestry with the target, and short wall-clock arms are noisy. Next gate: independent placebo pools, primitive-only availability controls that preserve descendant executable semantics, longer isolated timed runs, and preregistered uncertainty analysis before applying new credit rules.
3. **Validation independence.** Local ledgers cannot establish external data independence, provenance authenticity or buyer authorization. Transferred legacy archives have incomplete exposure histories. Next gate: an evaluator process with separately managed fresh holdouts and signed provenance; no repeated tuning against the same product examples.
4. **Bounds and scale.** SQLite rewrites a growing JSON state per trial. Libraries, histories and worlds can grow; novelty scans and macro choice can become costly. There is no global disk cap, hostile-file parser isolation, or hard CPU/memory deadline. Next gate: profile larger campaigns, bounded active indexes, normalized immutable event storage, and external process limits before long unattended runs.
5. **External execution.** Trusted-agent subprocesses and optional Wasm/native adapters are explicitly not hardened sandboxes. The trusted command inherits PATH and can access the host. No arbitrary code admission was added to V4, and no network access, outreach, deployment or spending was performed. External adapters require separate threat modeling and isolation before untrusted use.
6. **Commercial and novelty claims.** Documentation excerpts and GitHub issue titles are hypotheses, not buyers. Ordinary built-in functions remain competitive. No prior-art search, unprecedented invention claim, buyer commitment, payment or real-world advantage was established. The next commercial gate is an independently supplied workflow and baseline with authorized unseen examples, followed by measured reliability and cost.

The delivered next stage is a tested cost-aware experimental mode and an evaluation framework capable of exposing failures. Open-ended imagination, general self-redesign, arbitrary new world physics and autonomous business formation remain research milestones, not completed features.

## Integrated organism stage — 2026-11-30 (continued)

New modules: `laboratory.py` (intervention worlds, controllable side effects, codebooks, world composition/mutation), `organism.py` (single atomic cycle over Cosmos + laboratory, purpose-free capability archive, experiment journal incl. negatives, invented objectives, relational resources, architecture trials with rollback), `affordances.py` (availability-only vs lineage ablation with sham/placebo), `arena.py` + `arena_worker.py` (frozen, separately executed challenge evaluation; holdouts keyed by modeled context so seed changes or renames cannot reuse them), `capability_io.py` (portable JSON contracts), `connectors.py` (trusted proposal command, Wasm admission as a byte table, cross-organism transfer with re-execution). Tests: `tests/test_organism.py`; full suite 75 ran, 74 passed, 1 compiler test skipped.

### Defects found by running the integrated loop (fixed)

| Severity | Finding | Resolution |
|---|---|---|
| High | Robustness was measured after the evolved observer. An observer that duplicates or expands its input manufactured "1-error correction" without physical redundancy; the first arena run selected such a 6-symbol "robust" capability. | Noise now substitutes raw trace slots before measurement. Every 1-error capability is exhaustively verified against all single trace substitutions (`trace_robust`); failures are journaled. Decoding radius is derived from the actual minimum distance. Regression: `test_duplicating_observer_cannot_fake_error_correction`. |
| High | Observations compared by JSON text, so `1.0 != 1`. A float initial state broke every capability, including the baseline. | Traces and observer outputs are numerically canonicalized. Regression: `test_float_initial_state_does_not_break_equal_observations`. |
| Medium | Arena holdouts keyed by full case including seed; changing a seed made the same modeled context "fresh". Holdouts could also repeat the discovery context (initial 0, no errors). | `case_key` ignores seed; discovery context rejected as a holdout. |
| Low | Unbounded proposal payloads; no architecture rollback. | 256 KiB proposal cap; `rollback` command restores the last accepted policy. |

Pre-fix artifacts are kept in `results/organism-2026-11-30/pre-fix/` as evidence of the defect.

### Recorded run (seed 42, 100 cycles, ~107 s)

122 purpose-free capabilities (90 codebooks), 35 laboratory worlds (20 composed), 15 negative experiments, 39 invented objectives (17 witnessed), 197 relational resource records, 5 architecture trials (1 accepted). Three fresh challenges (`challenges.json`): all passed their technical gate on holdouts with nonzero/fractional initial states and raw-trace noise.

- `robust-signal` / `robust-dense`: selected a depth-1 composed world (two 4-slot schedules concatenated) giving a 12-word, single-error-correcting, constant-energy code: 0.896 modeled bits per work unit versus the baseline's 0.5.
- `dense-signal`: tied the baseline (same capability).

**Interpretation.** The 12-word code is a binary constant-weight code (length 8, weight 4, distance 4). The known optimum A(8,4,4) is 14, so the engine rediscovered a near-optimal instance of a known object through composition; it did not invent anything new. "Better than baseline" here reflects a weak baseline (one 4-slot schedule) rather than real innovation. Holdout noise uses the same substitution values as exhaustive certification, so passing holdouts is expected for certified capabilities; this tests the evaluator, not generalization.

### Remaining pitfalls observed in this stage

1. **Saturation.** Worlds hit the 40-world cap and capabilities approach the 160 cap within 100 cycles; afterwards new discoveries are dropped, not ranked. A retirement/compression policy (dominated codebooks, redundant worlds) is needed before longer runs.
2. **Weak baselines.** Arena challenges must include the strongest known construction (e.g. published code tables), not only the seed world. Without that, "better than baseline" is easy to earn.
3. **Cost growth.** Cycle time roughly doubled with exhaustive robustness verification and whole-table reads per stage (~1 s/cycle at 100 cycles). Indexing and incremental reads are needed.
4. **Resource records** are combinatorial pair listings (197 here), not evidence of new resource types; they should be deduplicated by exchange signature.
5. **Self-redesign** only changes a 4-field pipeline policy, scored on 5-step development rollouts with 2 seeds. One acceptance in 5 trials is noise-level evidence.

## Why random search wins, and the `grounded` mode — 2026-11-30

### Diagnosis (from `results/audit-2026-11-30`, original suite, 1 s budget)

| Mode | Trials in root worlds | Work units / trial | Share rewarded "novel" | Tasks /7 |
|---|---:|---:|---:|---:|
| adaptive | 18% | 291 | 63% | 0.8 |
| economy | 42% | 198 | 68% | 1.6 |
| random | 100% | 18 | 35% | 3.8 |

1. **Novelty inflation.** `_step` judged novelty only against prior outputs *in the same world*. Every new world therefore made nearly any program look novel, world creation paid its own bonus, and new worlds spawned more worlds. Adaptive search learned that going somewhere new pays, not doing something new.
2. **World explosion.** Economy created ~180 derived worlds in ~540 trials, about 3 trials per world, so nothing was explored deeply.
3. **Cost.** Adaptive trials cost 10–16× random's work units (macro expansion, recipe replay), so random gets 2× more trials per second.
4. **Benchmark shape.** The original 7 tasks are 1–3 operator functions, which is exactly what random's 1–3-wrap sampler draws. A random6 control (1–6 wraps) is now included.
5. **Bloat.** Novelty pressure drifts toward long programs: in one grounded run 179 programs had ≥8 end-to-end operators. A parsimony penalty was tried and removed: it lowered behavior counts without improving tasks.

### Changes

- `grounded` mode: novelty is the end-to-end function on root inputs, global across all worlds of that root; world creation earns nothing; a world must preserve information on its training inputs and the derived population is capped at 2+√trials; untried worlds start from the campaign-wide reward rate. Existing modes are unchanged for comparability.
- `random6` control.
- `deep_panels()`: 7 tasks whose reference programs need 4–5 operators. `tests/test_search.py` proves by exhaustive enumeration that no program of ≤3 operators solves any of them, that outputs take ≥3 distinct values, and that inputs are disjoint from exploration and probe data. The first version of this panel was degenerate (`length(concat(x,x))` "solved" a task); it was fixed before the benchmark below.
- Suite: 81 tests, 80 passed, 1 compiler test skipped.

### Benchmark `results/grounded-2026-11-30` (5 seeds, 100 trials or 5 s, 6 modes, 2 distributions)

Mean distinct root-level behaviors / named tasks / deep tasks:

| Group | grounded | economy | random | random6 |
|---|---|---|---|---|
| original / trials | 50.4 / 0.8 / 0 | 41.2 / 1.0 / 0 | 41.8 / 1.6 / 0 | 33.0 / 0.8 / 0 |
| original / time | 276.6 / 2.6 / 0 | 239.8 / 2.2 / 0 | 215.4 / 4.6 / 0 | 223.2 / 4.2 / 0.2 |
| shifted / trials | 44.0 / 0.8 / 0 | 44.4 / 0.8 / 0 | 37.0 / 1.6 / 0 | 28.6 / 0.8 / 0 |
| shifted / time | 233.0 / 2.2 / 0.2 | 211.8 / 2.0 / 0 | 188.6 / 4.6 / 0 | 198.0 / 4.2 / 0.2 |

Paired grounded − random behaviors: +8.6 [3, 13.8], +61.2 [24.2, 93.8], +7.0 [2.2, 11.8], +44.4 [−34.4, 116.6]. Grounded − random named tasks: −0.8 to −2.4, all intervals below zero.

**Reading.** Grounded is the first mode that finds more distinct behaviors than random, at both equal trials and equal time, in 3 of 4 groups. It still solves fewer named tasks, and **no mode solves deep tasks at these budgets**. More behaviors is not the same as reaching specific useful functions. The library grows by promoting whatever is novel, so it becomes as broad as the base space and gives no leverage toward any particular target. This panel and mode were designed in this session, so this is development evidence, not confirmation.

### What this implies

Purpose-free novelty search diversifies but does not compose toward depth. The missing mechanism is **abstraction driven by compression**: invent tasks (as the organism's objectives already do), solve them, then refactor the solutions into primitives that shorten many solutions at once (DreamCoder's wake/sleep, Stitch-style compression). The test is whether deep-task success rises over longer campaigns while random6 stays flat.

## Portfolio mode, sleep compression and reward adversaries — 2026-11-30

Implemented V5 items #4, #2 and #1 (minimal forms) and a first #3; see `VISION_V5.md`.

- `portfolio` mode: grounded novelty; a blind arm (fresh 1–3 wraps on roots over base operators plus learned abstractions) and a grounded arm share budget by grounded reward per work unit, with a 20% exploration floor. No automatic promotion.
- `sleep` every 25 trials: corpus = shortest end-to-end root program per discovered behavior; candidate abstractions = shared subprograms (Stitch-style compression utility); the chosen one maximizes the **adjacent possible**: the number of new input partitions opened by applying any base unary operator, exactly computed on root training inputs. It must open at least one. Probes and benchmark tasks are never read (tested).

### Reward exploits found by the engine itself during development

1. **Self-pairing.** Abstractions like `pair(x,x)`, `zip(q,q)`, `concat(q,q)` won because they serialize as new behaviors while adding no information. Fix: `redundant()` adversary; such behaviors are not novel in portfolio mode and cannot be abstracted.
2. **Serialization churn.** Next the picker chose `render`, `lower(render(.))`, `chars(render(.))`: re-encodings that are always "new" as JSON. Fix: novelty for the adjacent possible is measured on **partitions** of the inputs (which inputs a behavior distinguishes), which are invariant under any bijective re-encoding.

Both are the Gen 25 principle in practice: every serialized-output measure was gamed within one run.

### Benchmark `results/portfolio-2026-11-30` (5 seeds, 100 trials or 5 s)

| Group | portfolio sem / tasks / deep | random | grounded |
|---|---|---|---|
| original / time | 234.8 / 4.0 / 0.2 | 213.4 / 4.6 / 0 | 279.2 / 2.6 / 0 |
| shifted / time | 198.6 / 4.4 / 0 | 187.6 / 4.4 / 0 | 227.2 / 2.0 / 0 |
| original / trials | 40.4 / 1.2 / 0 | 41.8 / 1.6 / 0 | 50.4 / 0.8 / 0 |
| shifted / trials | 38.4 / 1.4 / 0 | 37.0 / 1.6 / 0 | 44.0 / 0.8 / 0 |

Paired, time budgets: portfolio − random behaviors +21.4 [14.8, 27.8] and +11.0 [4.8, 17.0]; tasks −0.6 [−1.4, 0.4] and 0.0 [−1.2, 1.0]; portfolio − grounded tasks +1.4 [1.0, 2.2] and +2.4 [1.6, 3.4].

**Reading.** Portfolio is the first learning mode not significantly worse than random on named tasks at equal time, while finding more distinct behaviors. It does not beat random on tasks, and deep tasks remain essentially unsolved (one 0.2 mean, as for random6). Development evidence only: the panel and modes were shaped in this session.

### Next limits

- **Distinction saturation.** Partitions over 6 training inputs saturate quickly (most candidates open 0–1). Richer self-generated input sets (kind-preserving transforms of root data, Gen 16 "creating conditions") are needed for the adjacent possible to discriminate.
- **Abstraction quality.** Learned abstractions are still mostly odd (`histogram(delta(x))`, `unique(reverse(x))`); none matches the building blocks deep tasks need (`words(lower(x))`, `delta(sort(x))`).
- **Long runs.** Whether deep-task success rises over long campaigns is untested; that is the Roihu-scale experiment.

## Richer self-made conditions (portfolio v2) — 2026-11-30

- `conditions()`: each root's training inputs are closed under kind-preserving base operators (`lower`, `reverse`, `sort`, `unique`, …) and up to 8 of the engine's own discovered kind-preserving programs, capped at 32 inputs. Built only from training data and engine programs; tests check bounds, kinds, determinism and zero overlap with deep-panel inputs.
- Sleep measures partitions on these conditions. Execution failure counts as an output value (where a function is undefined is itself a distinction).
- Third adversary rule, found when richer inputs were first used: operators reading `render`'s text (e.g. `length(render(x))`, the JSON length) measure the encoding, not the value, and supply endless "new" distinctions. `render` is now allowed only as the final operator, in portfolio novelty and abstraction alike.

**Qualitative change.** Abstractions moved from encoding tricks to recognisable building blocks the engine invented unprompted: `histogram(chars(x))` (character frequencies), `values(histogram(x))` (multiplicity profile), `adjacent(sort(x))`, `items(histogram(words(x)))` (word-frequency table).

**Benchmark `results/portfolio-v2-2026-11-30`** (5 seeds; v1 renamed to `results/portfolio-v1-2026-11-30`):

| Group | portfolio v2 sem / tasks / deep | random | Paired tasks vs random |
|---|---|---|---|
| original / trials | 41.0 / 1.8 / 0 | 41.8 / 1.6 / 0 | +0.2 [−0.8, 1.2] |
| shifted / trials | 39.0 / 1.8 / 0 | 37.0 / 1.6 / 0 | +0.2 [−1.0, 1.2] |
| original / time | 186.0 / 4.0 / 0.2 | 218.0 / 4.6 / 0 | −0.6 [−1.0, −0.2] |
| shifted / time | 147.0 / 4.4 / 0 | 191.0 / 4.6 / 0 | −0.2 [−0.8, 0.4] |

**Reading.** At equal trials, portfolio v2 is the first learning mode to match or slightly exceed random on named tasks (intervals include zero). Under time budgets it regressed from v1. Sleep over 32 conditions per root cuts throughput (533 vs 722 trials), and behavior counts fall partly because v2 stops pursuing encoding-dependent behaviors that the `semantics` metric still counts (a metric mismatch, not only a loss). Deep tasks remain essentially unsolved.

**Next.** (1) Incremental sleep: cache corpus partitions instead of recomputing from all trials, to recover throughput. (2) Report a partition-based, encoding-invariant behavior metric beside `semantics`. (3) Long campaigns to test whether the better abstractions compound toward deep tasks; this is the Roihu-scale experiment.

## Sleep speed-up without quality trade-off (portfolio v3) — 2026-11-30

Profiling showed sleep used 86% of runtime (11.6 of 13.4 s per 500 trials), recomputing every partition on every call. Changes:
- Memoized, outside campaign state: partitions, candidate outputs, end-to-end expansions, and child partitions (`[op,q](x) == op(q(x))`, so `q` runs once per candidate). All are pure functions of immutable inputs.
- Condition sets are grow-only and persisted (`condition_sets`), so memo keys stay valid once a root's set is full.
- 500 trials: 13.4 s → 3.6 s. 1,500 trials: 12.5 s, of which sleep is 5.2 s.

**Quality guard.** `test_speed_caches_do_not_change_any_decision` runs the same campaign with every cache wiped before each sleep and requires an identical state. It failed at first and exposed a pre-existing flaw: sleep ran inside the trial's work meter, so its cost was billed to whichever arm owned trial 25, 50, …, which skewed the bandit arbitrarily. Sleep now runs outside the meter; the test passes. Suite: 87 tests, 86 passed, 1 compiler test skipped.

**New metric `distinctions`** (evaluation only): distinct input partitions per root on probe inputs, ignoring redundant/re-encoding programs. It is weak as implemented: on 6 probes most behaviors are injective and share the all-distinct partition, so values saturate at 3–7 per run. A larger, separately held evaluation input set is needed.

**Benchmark `results/portfolio-v3-2026-11-30`** (5 seeds; 100 trials or 5 s):

| Group | portfolio tasks | random tasks | portfolio − random tasks | portfolio − grounded tasks |
|---|---:|---:|---|---|
| original / time | 5.6 | 4.6 | **+1.0 [0.4, 1.6]** | +3.0 [1.8, 4.0] |
| shifted / time | 4.2 | 4.2 | 0.0 [−1.6, 1.6] | +2.2 [0.8, 3.6] |
| original / trials | 1.6 | 1.6 | 0.0 [−1.2, 1.2] | +0.8 [−0.2, 2.0] |
| shifted / trials | 1.6 | 1.6 | 0.0 [−1.2, 1.2] | +0.8 [−0.2, 2.0] |

Deep tasks: 0 for portfolio in all groups.

**Reading.** First learning mode to beat random on named tasks (one distribution, equal time); ties elsewhere. The gain over v2 comes from fixing the arm-billing flaw and from throughput (745 vs 533 trials per 5 s). Development evidence only; this panel has been used repeatedly during implementation, so a fresh, independently written panel is needed before treating this as confirmation.

## Learned operator arm — 2026-11-30

- `fit_model()`, run at every sleep: counts of which operator wraps which, keyed by (inner operator, its output kind), over the shortest end-to-end program per discovered behavior. Redundant/re-encoding programs are excluded. These counts are the learned weights, stored in campaign state (`model`); fitted from the engine's own discoveries only, after DreamCoder's recognition model but far smaller.
- `sample_chain()`: the third portfolio arm (`learned`) grows programs outward one operator at a time from the learned counts, with a uniform floor of 10% of each context's mass. Chain length is drawn 1–6 as in `random6`, so differences come from operator choice alone. Root worlds only (a test caught the arm leaking into derived worlds; fixed).
- Suite: 88 tests, 87 passed, 1 compiler test skipped.

Benchmark `results/learned-2026-11-30` (5 seeds, 100 trials or 5 s), portfolio − random: tasks −0.8 [−1.8, 0.6], −0.2 [−1.6, 1.2], −0.6 [−1.8, 0.8], 0.0 [−1.6, 1.6]; behaviors at equal time +30.8 [12.6, 48.8] and +53.0 [37.0, 71.4]. Deep tasks 0–0.2 everywhere. The v3 +1.0 task win on the original distribution did not reappear (the intervals overlap). At these budgets the model has seen few discoveries, and the learned arm takes budget from the blind arm, so short runs cannot show whether learning helps. See the long ablation below.

### Long ablation and pilots (see `EXPERIMENTS.md`)

At 3,000 equal trials (5 seeds) the full portfolio solved more deep tasks than the same portfolio without the learned arm (+1.2 [0.6, 1.8]), random (+1.4 [0.6, 2.2]) and random6 (+1.0 [0.4, 1.6]); deep-task success rose with trials (0 → 1.4) while random6 stayed at 0.2–0.4. Named tasks tied. The learned arm costs breadth (−93 probe behaviors vs no-learned) and hurts early named-task performance, which suggests the immediate-reward bandit undervalues it. Pilots: Heaps' slope 0.88–0.99 for portfolio vs 0.65–0.67 for random6; 176–211 accumulation-only behaviors per run that 24,000 pooled random6 trials never reached; hidden-difference pre-adaptation showed no effect on unseen probes as designed. Development evidence only; a fresh deep panel is needed for confirmation.

### Confirmatory result (fresh panel, 50 fresh seeds, 10,000 trials) — see `EXPERIMENTS.md`

Portfolio beats random (+1.02 [0.74, 1.30]) and random6 (+0.50 [0.18, 0.84]) on fresh deep tasks; confirmed. The learned arm's development advantage did not replicate (−0.06 [−0.42, 0.32] vs portfolio without it); the earlier +1.2 is retracted as small-sample noise. Named tasks tie random. Panel written by the same agent; not independent.

### Heaps' law scaling (see `EXPERIMENTS.md`)

20 fresh seeds × 30,000 trials: portfolio keeps a ~0.45 growth exponent for held-out, encoding-invariant distinctions while random falls to 0.17; +0.12 [0.08, 0.17] vs random6 in the last decade. The advantage vanishes for programs of ≤6 operators (−0.02 [−0.03, 0.00]); growth is in deeper compositions, which could be either opened depth or bloat.

## Overnight autonomous round — 2026-11-30

New modules: `instruments.py` (hidden-physics instrument invention, label-free orthogonal factor bases, evaluation-only calibration), `domains.py` (Gen 17 adapter: compact measurements that split situations incumbent metrics lump together), `market_exchange.py` (importer-valued capability exchange). New options: `delayed_credit` and `retire` (Cosmos state), `physics_import` and `world_retirement` (organism features), lab `transform` laws. Defects caught during the round: greedy factor-basis selection (replaced by exact search); injective re-encodings "splitting" every lumped pair in the domain adapter (fixed by requiring compression); retirement by any reference never fired (changed to novel-discovery use, retired entries kept resolvable); a test replayed derived recipes from the wrong input. Windows multiprocessing from stdin scripts hangs; pilots are now script files. All results, including negatives, are in `EXPERIMENTS.md` and `APPLICATIONS.md`.

### Delayed-credit confirmation (2026-12-01)

Preregistered, sealed panel, 50 fresh seeds: NOT CONFIRMED (−0.08 [−0.30, 0.12] sealed deep tasks at 10k). Retracted. See `EXPERIMENTS.md`.
