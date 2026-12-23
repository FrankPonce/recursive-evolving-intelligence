# PREREG_PROP1A_EXT: sealed external evaluation of acquired witness functions (frozen 2026-12-02, committed before authoring)

**Question (Astra).** PREREG_PROP1A confirmed the PROP-1A mechanism on fresh seeds of the development generator
(families 54–63): valid solves at 10 s went from 359 (B) to 611 (COSMOS) of 800, with controls B+ 360 and SHAM 357.
Does the same frozen mechanism also raise Genesis's valid solves on tasks that were **independently authored**, with
other structural distributions, output forms and operator compositions, sealed before evaluation?

This is the test the registry's `confirmatory` field requires: sealed, preregistered and one-shot. CA2 generator
families 1–63 are spent or development data and are not used.

## The family (authored after this protocol is committed)
- **Author:** Codex, through the orchestrator, in an isolated temporary folder that contains only:
  - the spec `research/task_spec_prop1a_ext.md`
  - the language code: a copy of `exnihilo/` and `examples/substrates.py`

  The command is
  `python research/orchestrator.py author prop1a-ext-sealed-v1 --sealed --isolated --spec task_spec_prop1a_ext.md`.
  The author sees no witnesses, results, tasks, generator or narrative.
- **What the spec asks for:**
  - programs only, in the base + A3 DSL, with no higher-order operators
  - 12 author-chosen themed families of 14–18 related tasks each (168–216 tasks)
  - a size spread in every family: at least 3 tasks of 2–4 operators, 4 of 5–7, and 4 of 8–12
  - output forms `number` / `list` / `nested`, with at least 25 % / 25 % / 15 % of tasks
  - four input regimes
  - an operator-variety cap: no operator in more than 40 % of programs

  The spec does not mention witnesses, inverses, decomposition, backward search, or any learner or method.
- **Seal:**
  - The family is written to `research/sealed/prop1a-ext-sealed-v1.json`, which is git-ignored.
  - Claude never views it. Only its sha256 is public, in `research/sealed_hashes.json`.
  - The hash is recorded in the addendum at the end of this file, which is the only permitted change to this
    protocol, before any evaluation.
  - If the authoring fails or the quota is exhausted, nothing is authored by anyone else; the attempt is reported.
- **Fairness choices, fixed here:**
  - The size spread guarantees easy tasks that forward search alone can plausibly solve. A schedule that spends budget
    on backward search can therefore lose there, and losses are counted.
  - The variety cap and the absence of any method language keep the set from being shaped around the 18 witnesses.
  - The spec was written by Claude, who knows the witness set. It is pinned below so reviewers can audit it for
    steering.

## Task construction (deterministic, `examples/prop1a_external.py`; no search involved)
- **Inputs:** for task `ti` of family `fi`, 16 distinct inputs are drawn with `random.Random(f"20261202:{fi}:{ti}")`
  from the family's regime:

  | regime | list length | values |
  |---|---|---|
  | R1 | 3–9 | 0..99 |
  | R2 | 2–6 | 0..9 |
  | R3 | 5–12 | 0..20 |
  | R4 | 3–8 | 0..999 |

  The first 8 inputs are visible and the last 8 hidden. Programs are executed with A3 and the higher-order operators
  installed, the same environment the arms use.
- **Task exclusions (counted, never shown):** a task is excluded if
  - it is malformed
  - its program duplicates an earlier one in the family
  - it raises on any of the 16 inputs
  - its actual output form is not number / list of ints / list of ints-or-int-lists
  - its outputs are constant on the visible cases
  - its outputs equal the input on all visible cases
  - its family declares an unknown regime

  The form used in the analysis is the actual one. Declared-form mismatches are counted but not excluded.
- **Family unit:**
  - A family is kept only if it has ≥ 6 usable tasks; otherwise all its tasks are dropped.
  - If fewer than **8** families are kept, the runner stops before any search, with verdict **INSUFFICIENT**. That is
    reported; this protocol is then spent, and a new one is needed.
  - Stopping here is not selection, because no outcome has been seen.

## Frozen mechanism (identical to PREREG_PROP1A)
- **Witness archive:** `results/prop1-v2-2026-12-02/witnesses.json`, used as is: 18 certified witnesses, 246.2
  discovery CPU s.
- **Engine and schedule:** `examples/prop1_witness.py --v3` `job`, with the corrected generic engine
  `examples/prop1_parity.py` `Gen1Counted`.
  - Per-use rebuild and kernel-kind checks.
  - Rejections continue the search.
  - Every assembled program is executed on the visible cases.
  - Schedule W20R: forward 20 %, then backward search (depth 3), then forward resumes.
  - Profile `accelerated`.
- **Reuse, not edits:** the runner imports `prop1_witness.job` and the machine diagnostics of
  `examples/prop1a_confirm.py`, without modification.
- **One deviation from `prop1a_confirm.work()`:** that function overwrote the job's time-to-solution `time` with a
  timestamp (the bug reported in PROP-1A-C). Here, the completion timestamp is stored as `finished_at` and `time`
  stays the time to solution.

## Arms (one shuffled job list, shuffle seed 1202)
| arm | meaning |
|---|---|
| B | PULSAR forward search only |
| B+ | B plus the amortized discovery CPU: 246.2 s / (usable tasks of this run) extra per task |
| SHAM | corrected engine, random well-typed programs of matched size in the same witness slots |
| HAND | PROP-0's original engine with hand-written witnesses (reference) |
| HAND-G | corrected engine with PROP-0's hand-written witnesses |
| COSMOS | corrected engine with the 18 acquired certified witnesses |

**Budget:** 10 s wall per task, 12 worker processes. Each run stops at the first program that reproduces the visible
cases; validity is judged on the 8 hidden cases.

## Endpoints and analysis (fixed; `prop1a_external.py analyze`)
**Unit of analysis: the family.** Tasks in a family share author-chosen core ideas, so they are not independent
(Astra's CA2 audit point). Families differ in size, so the statistic is the per-family difference in **valid
proportion**, each family weighted equally.

- **Primary:** COSMOS − B, the mean over kept families of the per-family difference in valid proportion. The 95 % CI is
  a percentile bootstrap over families (10,000 resamples, seed 0).
- **Verdict:**
  - **CONFIRMED** if the CI lower bounds of COSMOS − B, COSMOS − B+ and COSMOS − SHAM are all > 0.
  - **PARTIAL** if only COSMOS − B is > 0.
  - **NOT CONFIRMED** otherwise.
  - **INSUFFICIENT** under the rule above.
- **No equivalence claim:** COSMOS − HAND-G is reported with its CI. No equivalence to hand-written witnesses is
  claimed in either direction.
- **Secondary (descriptive only, no claims without correction):**
  - pooled valid counts per arm
  - paired gained and lost tasks for every contrast
  - families better or worse
  - leave-one-family-out COSMOS − B means
  - strata by output form, size band (2–4 / 5–7 / 8–12 operators of the authored program), input regime, and whether
    B solved the task (harm on B-solvable tasks)
  - visible-only fits (overfit)
  - backward solutions returned vs valid, and the operator-count histogram of valid backward programs
  - censored mean time to a valid solution (unsolved or invalid = 10 s)
  - CPU, wall time and peak working set per arm
  - acquisition amortization: discovery CPU per task and per extra valid solve over B
- **Expected scale:** with 8–12 family units the CI is wide. A small true effect may fail the criterion. That is
  accepted and will be reported as such, not rerun.

## Machine diagnostics and the compromised-run rule (identical to PREREG_PROP1A)
The constants are imported from `prop1a_confirm.py`.

**Before starting** (no outcome has been seen):
- record the CPU load and the single-process forward-throughput probe
- do not start if the load is > 30 %, or the probe median is < 85 % of the machine reference (57,000)

**Calibration burst:** the real arm mix on **development** family 1 (10 tasks × 6 arms), with 12 interleaved
sentinels at the same worker count. Its sentinel median is the load-matched baseline.

**During the run:** 48 sentinels are interleaved in the job list.

**After the run:** the single-process probe is repeated.

**Compromised** means the in-run sentinel median is < 75 % of the calibration median, or the post-run probe median is
< 85 % of the pre-run median.

**If the run is compromised:**
- It is still analysed and reported in full.
- It is rerun once, unchanged, with `--workers 8` into a new directory.
- That rerun becomes primary only if it is not itself compromised. Both are reported.
- No run is discarded.

**Other sessions' timed experiments** must not run concurrently. Frank or Astra schedules the run on an idle machine.

## Procedural safeguards (in the runner)
`run` refuses to start if:
- any file in its import closure, or the archive, differs from the hashes below
- the family's sha256 differs from `research/sealed_hashes.json` or is missing from this file's addendum
- the output directory already holds a run

`smoke` refuses any registered or `research/sealed` file. The runner prints and stores counts only, never the
family's programs or examples (a solved backward program is stored in the result rows, as in PROP-1A-C).

## Interpretation fixed in advance
- No arm, witness, engine, threshold or analysis changes after authoring. Results are reported whatever the verdict,
  in `docs/RESULTS.md` and `research/hypotheses.json` (PROP-1A `confirmatory` field).
- **What a confirmation would show:** on one independently authored, sealed family set, Cosmos-acquired witnesses
  improve Genesis's fixed-time valid solves beyond forward search and both controls.
- **What it would not show:**
  - generalization beyond this author and this spec (one author, an LLM, writes all families, so author style is
    shared across units)
  - correctness of the witnesses beyond their bounded certification domain (ints −4..6, lists of length ≤ 3 over
    −1..2). The inputs here are larger, and soundness at use time comes from per-use checks and execution.
  - equivalence to hand-written witnesses
  - business value
- **Known limitations recorded before authoring:**
  - Eight hidden cases: a wrong program can pass by coincidence (same for all arms).
  - The forward engine also has `h_map` / `h_filter`, which the author may not use (same for all arms).
  - The author may by chance write tasks similar to the development generator; this is not checked, because checking
    would require viewing the family.

## How to launch (Frank or Astra, on an idle machine)
1. Make sure the sealed file is at `research/sealed/prop1a-ext-sealed-v1.json` in the checkout you run from.
2. Run:
   ```
   python examples/prop1a_external.py run research/sealed/prop1a-ext-sealed-v1.json results/prop1a-ext-<date> --workers 12
   ```
   It takes about 25–35 minutes for about 200 tasks × 6 arms.
3. If the run is compromised, rerun into a new directory with `--workers 8`.
4. `python examples/prop1a_external.py analyze <dir>` re-derives `analysis.json`.

## Pinned files (sha256)
Code and archive: `run` checks these (its import closure). Every file except `examples/prop1a_external.py` is
byte-identical to its pin in PREREG_PROP1A.md.

| file | sha256 |
|---|---|
| `examples/ca2_diag.py` | 8a55957db9c40005c871acbd287485be82b9375b49163d5edb09eac08ec97427 |
| `examples/ob1_diag.py` | eae9285988a52b5f5825f793571c5fd1900b82699fd386c6fc102fae348cbd14 |
| `examples/ob1_engine.py` | 7260972746da52bbde28c3e5e288575314b2587b25e63087f2deafad7f32b34d |
| `examples/ob1_run.py` | f43d86066e55692c19fac86c8bb8c2bbcdfef9caa80b1f2fb06248c5a53858e0 |
| `examples/ob2_laws.py` | b5a91eca6891988be0fa470e9e31e0726453934e8e9ec79fa52eebb69dda7298 |
| `examples/prop0_bidir.py` | 0f52a96b7d47f264d1e48c17096f9b7da797aba1300a7847c03a19897718e85f |
| `examples/prop1_parity.py` | f8760b4de38c4e223d7e532902f66fcf9986b12fdffd5321d6a75bef5e322031 |
| `examples/prop1_witness.py` | 8a61dd88b4c4653d3307e982322dcf535818c771d0f4120068ccb0d49ee0c5ed |
| `examples/prop1a_confirm.py` | 061af03cb5c89e401ab52668ed1a281edb15224789cbdc1791e56c9fdab4b9c4 |
| `examples/prop1a_external.py` | 7e2992893c41539e76e0636392399867be71f2407645c87f535ced6e90525c74 |
| `examples/pulsar_bench.py` | ce41660ddc43c28d65159b7804cb043b1982bd77fdbb33450d465481bf067f9e |
| `examples/pulsar_ob1.py` | 8db72be317441b4d3ba4ac368649e9be5598adb26ce086ee6586f8f0145eeea0 |
| `examples/seed_eval.py` | 856883a12b655a26f3d6f5cc7cab1bd039e373ea498e16776f044ada91b0fe96 |
| `exnihilo/__init__.py` | 48ceb4b6b8cc328a473e8de07b3ad2fe828ba7ea1fffe90e973ab0d8466eb488 |
| `exnihilo/cosmos.py` | 2883af15c12c71fdacd5d8f5a7d4cda1b3d0eb395f167b1eab3598080f70e0d3 |
| `exnihilo/domains.py` | 3cf59048361f9abd5ffd33418d9b570d7dd01bb0799ac5a4ac19804a2fec6791 |
| `exnihilo/memory.py` | 93ba9a0acb2556864ff1eb5784acad4bb7036bb2b7f5cb688db33391b610dbfb |
| `exnihilo/pulsar.py` | 6ec4a46722495573b50ea2683bf20ca4fd1f7ca4973c6b0888e6dcb4755ccce0 |
| `exnihilo/search.py` | 399ea0e1862a4fc216037d86fe242ff96dd7eb358adc3e12c33e5954d7dc5064 |
| `exnihilo/substrates.py` | 5db75e3a9fc3a13912a40c81b3d38f6325341130f7878397b544ca54e70d11e4 |
| `results/prop1-v2-2026-12-02/witnesses.json` | 4dd72670ef03a770a8ca048aa5d255036f863ca4b56c02ea33503f03e71e5a1c |

Recorded for audit (not checked by the runner): the authoring spec and the orchestrator that authors and seals the family.

| file | sha256 |
|---|---|
| `research/task_spec_prop1a_ext.md` | 32d719a8e36c10fe2b3011da6dba5ecfc7a66c8f7322b60a89fd0a4294060c8f |
| `research/orchestrator.py` | 7ee57de1616b9ac83743b24650df85aa76e863f020a69697b31609f795e6fd49 |

## Addendum: sealed family (added after authoring, before any evaluation)
(empty at freezing; the family sha256 is added here after authoring, before any evaluation)

**Added 2026-12-02, after authoring, before any evaluation.**

| item | value |
|---|---|
| family | `research/sealed/prop1a-ext-sealed-v1.json` (git-ignored; never viewed by Claude) |
| sha256 | eaa6849d3c7b8c38793d617723fa56e02d997feac13cdf5677ea5b023163df56 |
| authored | `20261202-141758-a983a4`, by Codex (read-only, isolated sandbox with only the spec and the language code) |
| size | 168 programs, as counted by the orchestrator |

- **Prompt:** `research/log/codex-20261202-141758-a983a4.prompt.md`. It is the spec verbatim, plus the family name.
- **Codex stderr from authoring:** not committed. It may echo the authored programs, so it was moved unread to
  `research/sealed/prop1a-ext-sealed-v1.author-stderr.txt`.
- **Copies:** identical copies of both files, with the same sha256, are in the main checkout's git-ignored
  `research/sealed/`.
- **Not done:** no validity check, search or other evaluation has been run on the family.
