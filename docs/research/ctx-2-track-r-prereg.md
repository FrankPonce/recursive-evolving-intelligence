# CTX-2 Track R: replication of contextual activation, preregistration (DRAFT for freezing, revision 2, 2026-12-20)

> **FROZEN elsewhere.** The authoritative, frozen copy of this plan is on branch `claude/ctx2-track-r` at `41d1dba`
> (record: `experiments/CTX-2/FREEZE.md`, `ff593e2`). This copy on the paper branch is the pre-freeze draft (`f34eda9`)
> and must not be edited or used to evaluate the run.

**Status: DRAFT, revised after two independent reviews** (`docs/research/ctx-2-track-r-review.md`, main `be669e2`;
`docs/research/ctx-2-track-r-review2.md`, main `4ace477`).
Sources: `docs/research/ctx-2-proposal.md` (sections 4 and 7), `experiments/CTX-2/MATERIAL.md`, and the frozen CTX-1b
design (`experiments/CTX-1b-context/PLAN.md`, section "Frozen"; `run.py` at `d9e8a5d`). The coordinating session
verifies and freezes it. No sealed material was opened: hashes and counts are copied from `MATERIAL.md`.

**Blank:** the freeze commit SHA **[freeze: SHA]**. The freeze is one commit on main that merges this plan with the
native session's fixed runner, analysis, tests and launcher; it is not `56e0312`. At that SHA the equivalence suite,
the six-arm Gate 0, the full identity check and the runner smoke are run, and **their results go into a later
results-only commit** (no code or plan change). The code this plan describes is `claude/ctx2-track-r` at `5475204`
(main merged; its `rei/` diff from `faa9458` is `rand_pool` only).

## 1. Question

Does relevance-based activation of persistent, dependency-complete procedural memory (ACT) improve REI on returning
contexts, without harm on new contexts or controls, on fresh sealed families under validated accounting?

This is the CTX-1b hypothesis, unchanged. CTX-1b (frozen `d9e8a5d`, accounting v5) was **not adopted**: 4 of 8 families
positive where 5 were required, and two integrity counts failed (`experiments/CTX-1b-context/RESULT.md`, erratum,
`DIAGNOSIS.md`). Its descriptive signal (returning +13, 7 wins and 0 losses) motivates this replication. Nothing in
Track R reinterprets CTX-1b's verdict.

## 2. Deviations from CTX-1b

| # | CTX-1b | Track R | reason | approval |
|---|---|---|---|---|
| D1 | accounting v5 | **v7** (exact candidate-level stop, acceptance guard, integer units) | v5 charged work depended on process history (CTX-1b diagnosis); v7 validated | advisor, 2026-12-20 (v7 validation: Gate 0 under v7 plus the `8e1269c` equivalence suite; `docs/status/2026-12-20-overnight.md`) |
| D2 | native backend v1 | **native3** | identical to Python and native2 on every counter; fastest | advisor, 2026-12-20 (NATIVE-3 merge, `8cb096e`; native3 Gate 0 under v7, `faa9458`) |
| D3 | integrity count "budget violations" (spend > allowance + 0.05 s) | **over-allowance accepts** plus **overshoot violations** against the one-candidate charge ceiling (section 9) | v7 stops at the crossing candidate, so a fixed time bound is replaced by a per-solve bound | independent review (`be669e2`, item 11), adopted by the main session |
| D4 | CPU.16V.64G mixed EPYC models | **CPU-TURIN.16V.64G, AMD EPYC 9655** (section 10) | one type and model, as the benchmarking standard requires | advisor (Astra), 2026-12-20 decisions |
| D5 | 8 families (F0-F7) | **12 families (G0-G11)** | broader coverage | advisor, 2026-12-19 (proposal section 4: "12 families if authoring capacity allows") |
| D6 | 4 streams | **6 streams** | 12 families in three sets of four, two orders each | follows from D5 |
| D7 | RAND = random from all in-scope memories | **RAND-pool added** (drawn from the arm's own eligible ranked pool, by the rule ACT ranks with); historical RAND kept as a full arm | matched relevance-versus-random comparison | advisor, 2026-12-20 (proposal section 7) |
| D8 | rule 1: 5 of 8 families | **8 of 12** (⌈5/8 × 12⌉) | same proportion; intentionally slightly stricter (null probability 0.194 against 0.363) | review, "Rescaling" check |

## 3. Software, backend, accounting

- **Solver pin.** The freeze commit **[freeze: SHA]** satisfies: `git diff faa9458 <freeze> -- rei/` contains **only**
  the `rand_pool` addition to `rei/context.py` (at `091da38`: one file, +15/−1: the mode's docstring line, `'rand_pool'`
  in `ACTS`, one dispatch branch in `activation_set`, and the `rand_pool` function), and, if chosen, the native deduce
  fix below. Nothing else in `rei/` changes; `56e0312` still satisfies this (its `rei/` diff from `faa9458` is
  `rand_pool` only).
- **Native meter fix (`20f749c`), excluded (decision recorded, not a blank).** The native session's fix for lifelong
  meters beyond 2^53 work units also touches `rei/`. Track R excludes it: its per-session meters never approach that
  range, so the code path it fixes is not reached.
- **Native deduce fix (native branch `8ccacfa`): EXCLUDED** (decision of the second review, `4ace477`). A native3
  deduce bug mis-executed operators installed lazily during a scan; it was found with CONST-1's literal operators.
  Track R contains no CONST-1 code, and `deduce.K` installs nothing during a scan, so the bug path is unreachable;
  including the fix would add a second `rei/` diff and a new uncaught error path.
- **Identity check at the freeze commit:** with the native3 backend, the five historical arms (FRESH, LOCAL, LOCAL+MEM,
  LOCAL+MEM+ACT, LOCAL+MEM+RAND) reproduce `experiments/GATE-0-determinism/results/gate0-v7n3` row for row, including
  activation sets, logical counters, per-solve records and state fingerprints. This also establishes that no LANG-2b,
  CONST-1, COMPOSE-1b, STORE-GAP, MBX or schedule change has entered the solver path.
- **Runner: a new file, `experiments/CTX-2/run.py`** (at `56e0312` on branch `claude/ctx2-track-r`). CTX-1b's `run.py`
  stays frozen (it treats any backend other than
  `native` as Python). The new runner's diff against `experiments/CTX-1b-context/run.py` at `d9e8a5d` may contain only:
  - the G family sets (section 6);
  - the native3 switch set, copied verbatim from `experiments/GATE-0-determinism/gate0.py`: `BIDIR_ENUMERATOR =
    NativeEnumerator`, `NATIVE_EXEC = True`, `MEMO_CONCEPTS = True`, `REIBEST_NATIVE = True`, `EXTENDED_HIGHER = True`,
    `NATIVE_FITSCAN = True`, `LAZY_LEVELS = True`, `COMPACT = True`, `NATIVE_REACH = True`, `NATIVE_KGSEARCH = True`,
    `deduce.NATIVE = True`, `native_backward.enable()`, and `MEMO_FAST = True` set explicitly (the `rei/work.py` default,
    which `gate0.py` leaves unchanged, so the Gate 0 identity check covers it);
  - the RAND-pool arm;
  - the rule constants (5 → 8 families; −3 → −4.5 for new contexts);
  - the v7 integrity definitions (section 9);
  - the contrasts (section 8).

  An unknown backend raises an assertion. Every switch value is written into the run config and into each result file.
- **Accounting:** v7 (`rei/work.py`, `ACCOUNTING_VERSION = 'v7'`). **Rates:** `rome-7b12-2`. **Allowance:** 10
  reference seconds per task.
- **Native failures:** native3 runs the whole run; there is no switch of backend mid-run, and changing the backend after
  launch invalidates the run. **Classification:** only an exception that escapes `Rei.solve` is a task error and fails
  integrity. The solver's caught soft errors, and native3's designed per-search fallbacks to Python, are reported
  descriptively (counts per arm and session), not as integrity failures.
- **Observe-only records** (none changes `rei/`; wrappers return the same values and raise the same exceptions; none of
  these records is part of a state fingerprint):
  - `switches`: every backend switch value, in the run config and each session record;
  - `library rejections`: per session, by reason, from a wrapper of `Rei.candidate_counts`' type filter; merged across
    shards by `_count_merge`;
  - `native fallbacks`: per session, by component and reason (designed per-search fallbacks; descriptive);
  - `pool_size` and `act_top_r` (ACT's counterfactual top-r ids, recorded in the RAND-pool arm): per task, from a wrapper
    of `rei.context.recall`, in the pickled, write-only `ctx['stats']`;
  - per-solve fields in every row (`PER_SOLVE`): `allowance_units`, `units`, `overshoot_units`, `accepted`, `exhausted`,
    `exhausted_at`, taken from `meter.solves`.
- **Freeze-commit checks** (results committed with the freeze): the deep equivalence suite with native3; Gate 0 under v7
  with native3 and **six arms** (the five historical arms plus RAND-pool); the identity check above; the runner smoke
  (section 13). **Gate 0 and the identity check must be re-run at the freeze commit itself:** the runner changed after
  the Gate 0 run at `091da38`, so that run does not cover the frozen code.
- **Merge step:** each shard writes its own directory; `python -I run.py OUT_DIR --merge` combines every
  `OUT_DIR/shard-i-of-n/`, checks completeness (shards present against expected, sessions missing) and that every shard
  has the same configuration, **with `cpu` excluded from that check** (the model is recorded per machine), and writes
  `OUT_DIR/results.json` and `OUT_DIR/summary.json`. It reports completeness and integrity; per-arm totals and
  contrasts come only from `analyze.py`. `run.py` produces no verdict: its rule constants are recorded for reference and
  evaluated only by `analyze.py`.

## 4. Arms

| arm (runner key) | vocabulary | recall scope | activation | role |
|---|---|---|---|---|
| FRESH | new REI per session | session | none | absolute reference |
| LOCAL | per session | session | none | **baseline of the primary contrast** |
| LOCAL+MEM | per session | all | none | memory with direct recall, no activation |
| **LOCAL+MEM+ACT** (ACT) | per session | all | top r of the ranked list, r = 4 | **primary arm: historical relevance ranking, unchanged** |
| **LOCAL+MEM+RAND** (RAND-hist) | per session | all | r random from all in-scope memories | historical control, **unchanged code and key** |
| **LOCAL+MEM+RAND-pool** (RAND-pool) | per session | all | r random from the arm's own ranked list | relevance control on a matched pool |

- **RAND-hist** runs as a full arm in every case. As in CTX-1b, it activates only when the arm's ranked list is non-empty
  (`activation_set` returns [] when `ranked` is empty), and it then samples from all in-scope entries, so its pool and
  sampling order differ from RAND-pool's.

## 5. The `rand_pool` mode (code required before the freeze)

- **Pool:** the arm's own `ranked` list for the task (in-scope memories that executed on the visible inputs, ranked by
  the same rule ACT uses), sorted canonically by memory id. Because trajectories diverge, the RAND-pool arm's list is
  not ACT's list on the same task; the comparison is of the selection rule on each arm's own pool.
- **Draw:** historical RAND's seed formula (SHA-256 of the task's visible inputs), sampling min(r, |pool|) entries.
- **Empty:** returns [] when `ranked` is empty.
- **Registration:** `'rand_pool'` added to `ACTS` and to the `configure` assertion.
- **Records:** pool size per task (the length of the arm's own ranked list), recorded by the runner-level `recall`
  wrapper into the write-only `ctx['stats']` (section 3). A statistic only.
- **Tests** (committed before the freeze):
  - pool membership equals the ranked list ACT would draw its top r from in the same state;
  - modes `none`, `act` and `rand` stay byte-identical on golden fixtures from Gate 0;
  - the draw is identical across processes;
  - checkpoint restore reproduces the draw.

## 6. Material and streams

- **Families:** the 12 confirmatory families **G0-G11** (`experiments/CTX-2/MATERIAL.md`): three blind Sonnet authors,
  four families each, brief-v3 (sha256 `1d12c882…`) and validate-v3 (`bc16a33a…`); 0 validator errors; 24 sessions,
  1,770 tasks (6 dropped by the standard rule: 2 each in G0A, G2A, G3A). Materializer:
  `experiments/CTX-2/materialize_nested.py` at `db35083` (its only commit on main).
- **Not part of Track R:** the H0-H5 pool (C2-SEALED) and the new confirmation pool **V0-V7** (`MATERIAL.md`, main
  `e4d9ff0`; reserved for acquisition and composition confirmation). Neither is read by this run.
- **Material hashes:** sha256 prefixes from `MATERIAL.md` below. **Full hashes** of all 84 files and of
  `check/overlap-ids.json` (85 entries) are committed in `experiments/CTX-2/sealed-hashes-G.json` (at `5475204`),
  computed by the custodian from the sealed files; `verify_sealed.py` checks every machine against them. The generated
  `streams.json` is recorded with each run.

  | family | family JSON | A v3 | A v16 | A v32 | B v3 | B v16 | B v32 |
  |---|---|---|---|---|---|---|---|
  | G0 | c0dcf768111d9a9a | 0ae4135824707ccc | c5b84e93cc45aab0 | fb901393f87e2244 | b98aea83ef9aaf19 | 9e87ce948f7ca261 | 915bca93cb5a64c8 |
  | G1 | ecb6671736abb60b | 309c1c50749d2ddd | 56d3953001d4e76c | 27cf4281168cee40 | db3d3f94f5e4d64e | 812944b18f045b7b | 83cb29d7c13a65d7 |
  | G2 | 0b46e1f1972eb95f | e31622074a8e11a4 | b1554c12e728dc44 | b2f3a518990fa693 | 9feb3c4622992546 | 0c5371e992eead61 | 53400bcfd0689320 |
  | G3 | cf6c60c7811bfd05 | f35616f09d6cdde2 | 601ab9052b961ba3 | 52b3893c78ebdb84 | d8276a2f45fc62f0 | 9a95abd2e3acff40 | 6362bc103b72094d |
  | G4 | 2196e95170cd8e13 | b2ec7692e6f56868 | 99ae20a9c8b3b775 | c7e7e1d93e766251 | 34b7dc7df8d1018f | b5263f34e3dec076 | 78fc76be62405e55 |
  | G5 | 03e42209de02b987 | 047588982a79b15c | 31f987624b39e218 | 1ccbae4b5e6cc06b | 3da5f46e43c946c0 | 03587a34fee3ddd9 | def1f3c7a804dbc5 |
  | G6 | 953c82ff8565f85f | 456ef7c47dbba84c | 00a8696766581520 | 88b5d6c8e067a918 | a923a9c3de8b1531 | 63eca05c9daa1a36 | 9de0ffe03e6bdb04 |
  | G7 | d3cc1955847b1897 | 2523aec4fba11d25 | a04fb859018298c1 | ccda253e459bb2c6 | a2902df604a52f57 | 7a6129459ae4ac64 | f5022740493288ab |
  | G8 | d5b790efdfcc85eb | 6f2935e63981fc0f | 5de2843b46c906f5 | 51f53650eced0a42 | 9d380bda635076e1 | 2c2972da1b5bcda2 | b4cde4702f3752dc |
  | G9 | aad8ec66e284dd3e | 196ca361b1570136 | 4f1a37cf7a9d01c1 | 5cb3d8b5ddc6bdf0 | ab7e69c95b66a91b | e31739a42db62f03 | 0abc3ad23f632836 |
  | G10 | ea0c5d0e02a5fa3d | 3b88698a798bf5b9 | 6015200d504753a9 | ff390b981d0c91e6 | f992d07722157f7e | 69a452fe7af837bc | 9bf89e47ab8f9fdd |
  | G11 | a982be28673a97f7 | 769cdf93fb820125 | d690e693f36e4d20 | 8133f17c0cb94804 | 4475e2f2b6947a3c | f7f526091db52b9b | 382dbe60dd7956b4 |

- **Verification:** before any task runs, the custodian's check (as `verify_sealed.py` in CTX-1b) confirms all 84 file
  hashes on every remote machine. A mismatch stops that machine before it starts.
- **Streams:** the CTX-1b pattern (`PATTERN = XA YA ZA XB WA YB ZB WB`: 4 returning and 3 new sessions after the first)
  on three disjoint sets {G0-G3}, {G4-G7}, {G8-G11}, each in orders XYZW and ZWXY: **6 streams of 8 sessions**, 24
  returning blocks and 18 new blocks per arm.
- **Once any outcome is accessible, G0-G11 are spent.** A rerun after that needs fresh sealed material, or is labelled
  non-confirmatory.

## 7. Evidence conditions

- **Primary: 8 visible cases** (`-io.json`). All decision rules use only this condition.
- **Secondary: 16 and 32 visible cases** (`-io-v16.json`, `-io-v32.json`). The first 8 visible cases and all 8 hidden
  cases are identical across conditions, so they are **correlated nested observations of the same tasks, not
  independent samples**; never pooled with the primary condition, never used to rescue a failed primary rule.
- **They run unconditionally**, after the primary condition is complete, with the same six arms, six streams and
  sharding, and with their own determinism replicate of `G0-G3:XYZW`. Their outcomes are not aggregated until the
  primary rules have been evaluated and recorded.
- **The proposal's section 4 secondary analyses:** the visible-fit / hidden-valid gap per route (as the wrong-generalization
  rate below) and cold-start recurrence (cold starts are reported separately, section 8) are kept, descriptively. The
  family-heterogeneity factors, the interference rate and the cascade analysis are dropped from Track R.
- **Wrong-generalization rate:** among L1-L3 programs that fit all visible cases, the share that fail at least one
  hidden case.
- **Prespecified caveats:** more visible cases cost more work per candidate, so evidence count is confounded with search
  reach at a fixed allowance; and the RAND seed depends on the visible inputs, so RAND draws differ across conditions.

## 8. Outcome, decision rules and contrasts

**Primary outcome (CTX-1b's definition):** L1-L3 hidden-valid solves, counted over the learning and evaluation phases of
each session (the cold start is excluded and reported separately); hidden-valid means the returned program passes all 8
hidden cases. Contrast: ACT − LOCAL on returning-context blocks, 8 visible cases.

**ACT is adopted for new forks only if all hold:**
1. **Returning contexts** (24 blocks): Σ (ACT − LOCAL) > 0; ACT wins more blocks than it loses; at least **8 of 12**
   families have a positive family-level mean (intentionally slightly stricter than CTX-1b's 5 of 8; D8).
2. **No harm on new contexts** (18 blocks): Σ (ACT − LOCAL) ≥ −4.5, equivalently ≥ −4 for integer sums.
3. **Controls:** ACT's controls ≥ LOCAL's controls − 2 per stream on average.
4. **Manipulation (CTX-1b's comparator):** ACT's and RAND-hist's activated sets differ on ≥ 50 % of eligible paired
   tasks (both arms activated at least one memory). Reported with it, as in CTX-1b: the eligible count; only-ACT,
   only-RAND-hist and neither counts; mean activation cardinalities and whether they are within 10 % (comparable
   opportunity).
5. **Integrity:** every count in section 9 is 0.

**Relevance attribution** (reported whether or not ACT is adopted):
- **ACT − RAND-pool** on returning blocks, under rule 1's three criteria. Credited to relevance only if it passes them
  **and** the RAND-pool manipulation check passes: ACT's and RAND-pool's sets differ on ≥ 50 % of tasks where both
  arms activated something and |pool| > r. The pool-size distribution and the share of tasks with |pool| ≤ r are
  reported. **If more than 50 % of eligible tasks have |pool| ≤ r, relevance attribution is reported as uninformative**
  (with so small a pool a random draw of r is nearly the same set as ACT's), whatever the contrast shows.
- **ACT − RAND-hist** on returning blocks, under rule 1's three criteria: the direct replication of CTX-1b's P − RAND.
- **Reading a disagreement:** RAND-pool decides attribution, because it draws from the same kind of eligible pool ACT selects from;
  RAND-hist is read only as continuity with CTX-1b. If ACT − RAND-pool fails and ACT − RAND-hist passes, the gain is not
  credited to relevance (it may come from drawing among executable candidates); if ACT − RAND-pool passes and
  ACT − RAND-hist fails, relevance is credited, with the historical comparison not replicated. Neither case changes
  rules 1-5.
- Also reported: ACT − LOCAL+MEM, ACT − FRESH, LOCAL − FRESH.

## 9. Integrity

**Each count must be 0:**
- exam state changes;
- restore fingerprint mismatches;
- task errors (exceptions escaping `Rei.solve`; soft errors and designed native3 fallbacks are reported, section 3);
- trajectory inconsistencies;
- lockstep violations;
- `rejected['missing dependency']` from `rei.context.store` (CTX-1b's integrity count, kept; summed over every FRESH
  session, since each starts a new REI, and read cumulatively at the end of each other job);
- **over-allowance accepts:** accepted solves whose `overshoot_units` is greater than 0;
- **overshoot violations:** solves whose overshoot exceeds the largest charge one candidate can make,
  `overshoot_units ≤ generated + executed + n_inputs × (executions + pulsar.FUEL × visits_logical)`, with the terms
  being the per-unit rates of those counters and `n_inputs` the session's maximum visible-input count, which equals each
  task's, since every task in a condition has 8, 16 or 32 visible cases. **Validated before the freeze**
  (`experiments/CTX-2/overshoot_ratio.py`, result `experiments/CTX-2/results/overshoot-ceiling-validation.txt`): over
  every per-solve record of the native3 Gate 0 and of the six-arm Gate 0 at 10 reference s, the largest overshoot is
  0.41 of the ceiling (margin 2.4×), so the bound is kept (runner function
  `candidate_charge_ceiling`). `rei/work.py` does not record the crossing charge itself, and `rei/` may change only by
  `rand_pool`, so the ceiling is computed in the runner. This count replaces CTX-1b's "budget violations" (D3);
- determinism replicate missing pairs;
- determinism replicate differing pairs.

**Reported descriptively, not integrity failures:** library candidate rejections, counted per session and by reason
by an observe-only runner wrapper of `Rei.candidate_counts`' type filter (in `rei/solver.py`, a library candidate must
infer as a list from a list input; candidates calling an operator not installed at consolidation raise "unknown
operator"). The wrapper returns the same values and re-raises the same exceptions; its counts are statistics only, not
part of any state fingerprint and not an integrity count. `rei.solver.LIBRARY_REJECT_HOOK` is not on main, and `rei/`
changes only by `rand_pool`, so the counter lives in the runner. The store's `rejected['missing dependency']` remains
the integrity failure listed above; the two counters measure different things. They are an existing behavior of the
incumbent documented by STORE-GAP; no fix enters Track R. The overshoot distribution of exhausted solves is also
reported.

**Determinism replicate:** stream **G0-G3:XYZW** (first in design order, chosen before any G outcome), all six arms,
run on a different machine from its primary (section 10). Each pair must match exactly in rows (outcome, route, program
hash, and the per-solve fields), activation sets, pool sizes, budget counters and end-of-session state fingerprints with
wall stamps removed. Excluded from every performance aggregate.

**Checkpoints:** every job checkpoints its REI after each session; every restore is verified by fingerprint. Sessions
run in lockstep across arms within a stream.

## 10. Machines, sharding, incomplete runs

- **Instance:** Verda CPU-TURIN.16V.64G, AMD EPYC 9655 (the type of the native3 Gate 0 under v7); 8 workers pinned one
  per physical core.
- **Unavailable type:** wait up to 12 hours; then the allowed alternative is CPU.16V.64G with AMD EPYC 9654 (Genoa).
  Under v7 outcomes do not depend on the machine, and the determinism replicate checks this across machines.
- **One `--cpu` string for both models: `--cpu "EPYC 965"`**, which `rei.bench.require_cpu` matches as a substring of
  both "AMD EPYC 9655" and "AMD EPYC 9654", so the merge's identical-configuration check holds across shards; each
  machine's actual CPU model is recorded from its topology.
- **Launch artifacts:** `experiments/CTX-2/launch.sh` runs `experiments/CTX-2/verify_sealed.py` (all 84 sealed files
  against `MATERIAL.md`'s prefixes and the custodian's full hashes; the shard stops unless it prints "SEALED MATERIAL:
  VERIFIED"), then the command below. Streams are built by `run.py OUT_DIR --make-streams IO_DIR`, with
  `--suffix -io-v16.json` or `--suffix -io-v32.json` for the secondary conditions.
- **Launch command** (per shard i of 6; `launch.sh` passes exactly this):
  `python -I experiments/CTX-2/run.py OUT_DIR --streams streams.json --secs 10 --reps 1 --backend native3 --budget work
  --r 4 --workers 8 --det-stream G0-G3:XYZW --shard i/6 --seed 20261219 --cpu "EPYC 965"`. The runner's own defaults
  (for example `--backend native`, `--reps 2`, no `--det-stream`) differ from this and must never be relied on.
- **`--rerun-flagged` is not used.** Under v7 results do not depend on speed, so speed flags are informational and never
  trigger reruns.
- **Sharding:** 6 machines; shard i runs stream i (all six arms, 6 jobs). The determinism unit (`G0-G3:XYZW`, shard 0)
  runs on machine (0 + 1) mod 6 = 1, as in CTX-1b, so machine 1 carries 12 jobs; this affects wall time only.
- **Lockstep across a relaunch:** a relaunched job resumes from its last verified checkpoint, and the other arms of its
  stream wait at that session boundary until it rejoins.
- **Infrastructure failure** (machine loss, preemption, a job that never starts, a launcher error before any task runs):
  relaunch from the last verified checkpoint, same code and inputs, recorded with cause and time. A session is never
  spliced from two runs.
- **Relaunch limit: N = 3 per job.** A job that cannot complete after 3 relaunches makes the run incomplete: the rules
  are not evaluated, and the outcome is recorded as "inconclusive (infrastructure)", with partial results descriptive
  only.
- **Complete run:** every arm × stream job and the determinism replicate have rows for every task, with every restore
  verified. Any rerun for a reason other than infrastructure invalidates the run.

## 11. Statistical unit, intervals, exclusions

- **Unit: the family block** (one family's session within one stream). Tasks within a session are not independent.
- **Families** are the unit of rule 1's generality criterion; each family appears in two streams, and its family-level
  mean averages its returning blocks in both. The 6 streams share families and are never treated as independent
  replicates.
- **Bootstrap:** 10,000 resamples of the 12 families with replacement, seed 20261220, percentile 95 % interval of the
  primary sum. Descriptive.
- **Sign test:** one-sided exact binomial over families; families with a zero mean (ties) are dropped and the count of
  ties reported.
- **No correction for multiple comparisons:** one primary contrast decides; everything else is descriptive.
- **Exclusions:** only those defined now: the 6 tasks dropped by the materialization rule, and the 35 overlap ids in a
  prespecified sensitivity analysis of every decision-rule sum. **The overlap-excluded analysis never changes the
  verdict.** No task, family, stream or session may be excluded after outcomes are seen.

## 12. Unblinding

- Live monitoring shows only completion and integrity counters; no per-arm outcome is displayed or computed during the
  run.
- Per-arm aggregates are computed only on the merged complete run.
- **Frozen analysis: `experiments/CTX-2/analyze.py`** (at `56e0312`), committed with the runner before the freeze. No
  other analysis decides anything.
  - **Input:** only merged runs (`results.json` from `run.py --merge`). It **refuses an incomplete run** (any session
    missing, or fewer shards than expected) and **refuses an unpinned run**: any difference from the pinned configuration
    (native3 with every switch as listed, v7, `rome-7b12-2`, 10 s, r = 4, the six arms, the six G streams, one
    replicate, the determinism stream, and every integrity key present). A unit test covers the refusal
    (`tests/test_ctx2_analyze.py`).
  - **Sensitivity analysis:** reports the number of rows the overlap list matched, refuses a list that matches none, and
    recomputes rules 1-3 with the overlap ids excluded.
  - **Secondary runs** (`--v16`, `--v32`): each is checked to be the declared condition (its stream suffix) and is
    reported with its own integrity and determinism counts.
  - **Computes:** rules 1-5 on the primary condition (family blocks, primary replicate; the determinism replicate
    excluded); the RAND-pool manipulation check and relevance attribution; ACT − RAND-hist on rule 1's criteria; the
    overlap-excluded sensitivity analysis; the bootstrap over families (10,000 resamples, seed 20261220, percentile
    95 %); the one-sided sign test over families with zero family means dropped; the secondary 16- and 32-visible
    conditions, each from its own merged run and never pooled; the wrong-generalization rate per arm and condition.
  - **Output:** the verdict and per-arm and per-contrast aggregates only, no task-level rows.
  - **Attribution reading:** if ACT − RAND-pool and ACT − RAND-hist disagree, **RAND-pool decides attribution** (same
    eligible pool), and RAND-hist is read only as continuity with CTX-1b.

## 13. Before freezing (checklist)

1. `rand_pool` in `rei/context.py` with its tests; `experiments/CTX-2/run.py` with the allowed diff only;
   `experiments/CTX-2/analyze.py` committed with the runner; the observe-only library-rejection wrapper (present at
   `56e0312`).
2. Freeze SHA such that `git diff faa9458 <freeze> -- rei/` is only `rand_pool` (plus the native deduce fix if
   included); the identity check of section 3.
3. Deep equivalence suite, six-arm Gate 0 under v7 with native3, and the identity check, all re-run at the freeze
   commit (the `091da38` Gate 0 predates the final runner).
4. Full hashes in `experiments/CTX-2/sealed-hashes-G.json` (present at `5475204`).
5. Runner smoke on development streams with all six arms and the determinism replicate, every integrity count 0.
6. Owner approval of the cloud cost.

## 14. Records

Every per-solve row records integer work units, allowance, accepted, exhausted and where, `overshoot_units`, real CPU
and wall time, logical counters and recorded statistics separately, activation set
(memory ids and ranks), pool size, and the real cost of excluded cache builds. Aggregates and digests are committed; raw
rows stay with the custodian.
