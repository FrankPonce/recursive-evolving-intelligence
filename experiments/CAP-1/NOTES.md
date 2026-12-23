# CAP-1: REI's resource caps, configurable per reasoning stage (2026-12-20)

**Why.** CLASSIFY-V found 8 verified-construction failures caused by REI's own caps:
- 5 from program size/depth;
- 3 from execution fuel ("expanded fuel": the 256-visit per-execute fuel).

Astra's decision: vary these caps independently and per reasoning stage, not globally ("increase the complexity of what
REI can understand without proportionally increasing the complexity of what she has to search").

**What exists now.**
- **`rei/caps.py`:** one place for caps.
  - A `Caps(size, depth, fuel, xdepth, cand_fuel)` value per stage (broad / construct / verify / concept).
  - `installed(profile)` for a run; `execute(p, x, lib, caps)` for custodian-side execution (CAP-1A).
  - `hard_limits(mem_mb, cpu_s, recursion)` for per-process ceilings (CAP-1A/1B).
- **Off by default, and the defaults are today's constants.** Without an installed profile nothing is patched, and every
  value read is the old constant.
- **Native code takes caps at construction,** from the Python-side values in force:
  - `rei_native.Kernel(caps=)`; `rei.native_exec` caches kernels per caps;
  - `Enumerator(caps=, vcaps=)`;
  - `Search(caps=, ncaps=)`;
  - `concept_reach(max_nodes=, max_depth=)`.

  So native follows the same caps as Python in every stage.

## Cap inventory

| Cap | Value | Python (where enforced) | Native (where enforced) | CAP-1 |
|---|---|---|---|---|
| Program nodes | 48 | `cosmos.MAX_NODES`: `size()` (execute, infer), `pulsar.struct_info`; enumerators' `max_size=48` | Kernel `check_size`; Enumerator/Search candidate check; Search named-entry `size_ok`; `concept_reach` | `size` (per stage; enumerators' default `max_size` follows broad) |
| Program depth | 9 | `cosmos.MAX_DEPTH`: `size()`, `infer()`; `pulsar.MAX_DEPTH` (`struct_info`) | Kernel `check_size` / `infer`; Enumerator/Search candidates and infer; Search named `infer_lib`; `concept_reach` | `depth` |
| Arity | ≤ 3 arguments (`len(node) > 4`) | `cosmos.size` | Kernel `check_size`; Search `size_ok` | fixed |
| Per-execute fuel | 256 node visits | `cosmos.execute` literal (outside work mode); `rei.work.counting_execute` (work mode, every REI experiment) | `Kernel.execute_one`; Search named `exec_body` | `fuel` |
| Evaluation depth guard | 24 (`expanded fuel`) | `cosmos.execute` literal; `counting_execute` | Kernel `ev`; Search `ev_lib` | `xdepth` (recursive expansion through private libraries counts here) |
| Candidate fuel (PULSAR M1) | 256 per input | `pulsar.FUEL` (`evaluate`) | Enumerator/Search candidate evaluation | `cand_fuel` (broad) |
| Candidate depth guard | 24 | pulsar literal | Enumerator/Search literal | fixed (pulsar is pinned) |
| Private-library nesting (native) | 32 levels | none (bounded by fuel and xdepth) | Kernel/Search abort to the exact Python path beyond 32 | fixed (a native safety; exact by fallback) |
| Value bounds | 256 items; abs(number) ≤ 1e12; 8,192-char text and keys; value depth 8; 65,536 serialized bytes | `cosmos.bounded` (`MAX_ITEMS`, `MAX_VALUE_BYTES`) | `bounded` in lib.rs; concat/cons size checks | fixed (not CAP-1 targets) |
| Strict-v1 numeric bound | 1e12 | `strict.BOUND` | kernel strict mode | fixed |
| Enumeration levels | `max_level` 12 | `search.Enumerator.run`, `schedule.slice` | native same | fixed (a search budget, not a cap) |
| Element-function pools | `pulsar.POOL['cap']`, `max_ops` 3 | `search.make_pools_count` | uses Python's pools | fixed |
| Row pools | `typed.row_pools(cap, max_ops=3)` | typed | uses Python's pools | fixed |
| Trace masks | 64 | `traces.CAP` | Search `MASK_CAP` | fixed |
| Decompose | v1: body `max_level` 5, 400 subprograms, domain ≤ 400; v2: 300 subprograms, derive (6, 24), BASE 64 | decompose / decompose2 | Python only | fixed |
| Concept graph | reach depth 3 / per state 3; search `max_checks` 3,000, `guard_cands` 20,000, top paths 12; beam depth 3 / beam 8 / 20,000 executions; 256 memories | concept_graph | native reach and chain scan, same parameters | fixed |
| MAC/FAC retrieval | limit 8, k 8-24, 256 entries | macfac | Python | fixed |
| Deduce | chains ≤ 3 | `rei.deduce` | native same | fixed |
| Backward | `witness_ops` budget; length relation ≤ 3 offsets | backward | WitnessScanner, same budget | fixed |
| Stitch abstractions | arity ≤ 2, cap 24 | construction | Search abstractions arity 0-2 | fixed |
| Python recursion | interpreter default 1,000 | | | `hard_limits(recursion=)` |

## Stages and where they switch

| Stage | Entry points (switch on entry, restore on exit) | Native |
|---|---|---|
| `construct` (base) | everything not below: deduce, decompose synthesis, backward witness search, concept-graph composition and chain checks, retrieval | kernels built in this stage (fit scans excepted) |
| `broad` | `search.Enumerator.__init__ / run / _try`, `schedule.ResumableEnumerator.slice`, native adapters `NativeEnumerator.__init__ / run`, `native_factorial._Native.slice / run` | Enumerator / Search candidate caps |
| `verify` | `solver._fits`, `solver._first_fit` (incl. the native fit scan), `schedule.fits`, `reasoning.fits` | Enumerator `vcaps` (its fit check) |
| `concept` | a learned entry called by name: `solver._named_exec` (the `_named` lambdas), its private dependencies included | Search `ncaps` (named-entry emulation) |

- Stages nest (a fit check inside an enumeration runs under verify, then broad again).
- An entry point whose stage has the same caps as `construct` is not patched, because switching would change nothing.

## Checks

- **Defaults unchanged** (no profile installed):
  - unit tests test_work / test_v7 / test_memo_replay / test_solver OK;
  - trajectory at 10 reference s: native3 and kernel give rows, library and charged counters identical to the Python
    reference recorded before CAP-1;
  - an installed all-DEFAULT profile changes nothing (`tests/test_caps.py`).
- **The caps take effect** (`tests/test_caps.py`):
  - a 362-visit map raises `expanded fuel` at 256 and runs at 512;
  - a depth-10 program is rejected at depth 9 and runs at 14;
  - Python's metered execute = native kernel (value and node count);
  - the globals are restored after the block;
  - stages are independent: broad / construct / verify / concept each see their own size and fuel, nested stages
    restore, and the enumerators' default `max_size` follows broad;
  - a named entry runs in the concept stage;
  - custodian `caps.execute` works.
- **Native = Python under relaxed caps** (local, small; `--caps SIZE,DEPTH,FUEL` installs a uniform profile):

| Harness | Caps | Result |
|---|---|---|
| search (native3: compact, lazy, kernel; work, exhaustion, slices) | 72,13,512 | 512 runs, 0 mismatching |
| search (native2: kernel; work, exhaustion, slices) | 96,18,1024 | 512 runs, 0 mismatching |
| enumerator (X1+Y1) | 96,18,1024 and 72,13,512 | 30 + 10 tasks, 0 with any mismatch |
| kernel | 72,13,512 and 48,9,1024 | 2 × 2,000 programs (strict + plain), 0 mismatches |

- **Deep runs:** `experiments/CAP-1/verda_caps.sh` runs search (native3 and native2), enumerator and kernel at 1.5×,
  2×, fuel-only 4× and size/depth-only 2× (about 30 min on 16 vCPU).

## Notes for CAP-1A / 1B

- Profiles apply in work mode (every REI run). `cosmos.execute` itself keeps its literal 256 (engine pinned).
- Keep `depth` and `xdepth` consistent:
  - pulsar's candidate depth guard is a literal 24, so broad `depth` must stay below 24 (pulsar asserts
    `MAX_DEPTH < 24` at import);
  - raise `xdepth` with `depth` for construct / verify / concept beyond about 20.
- Compact search state stores visits as u16: candidate fuel up to 65,535 (checked).
- Example (C1/C3 "relaxed"): broad stays DEFAULT (conservative search); the other stages are relaxed.
  ```
  prof = caps.profile(construct=caps.Caps(size=72, depth=13), verify=caps.Caps(size=72, depth=13, fuel=1024),
                      concept=caps.Caps(size=72, depth=13, fuel=1024))
  caps.hard_limits(mem_mb=4096)          # Linux, at process start
  with caps.installed(prof), work_mode(meter): ...
  ```
- Timing note: a local profile at defaults read 7.3-7.5 s against 6.3-6.5 s earlier. Python's own enumerator slowed by
  the same 18 % on the same probe (1.72 → 2.03 s), with the native/Python ratio unchanged (×13-14), so this was the
  machine's state, not CAP-1.

## Native support per operator (for CAPABILITY-0)

`python -I experiments/CAP-1/native_support.py` generates the table from the live environments: REI's own stages under
`language()` + `ab_ctx()`, and each REI-best peer under `language()` + `reasoning._context(peer, g)`, in the native3
configuration. It writes `results/native_support.{json,md}`. Native coverage comes from
`rei_native.native_support(name)` (new) plus each environment's kernel `python_ops()` and `native_enum.python_only()`.

Findings (80 operators):
- **REI's own stages see 70 operators, without strict mode.** Every REI-best peer (macfac-v1, conceptgraph-v1,
  decompose-v1/v2/v2-nd) sees 80, under strict-v1.
- **Ten operators exist only inside REI-best peers:** typed `e_map`, `e_mapn`, `e_filter`; folds `e_fold0`,
  `e_reduce`, `e_scan0`; numeric `e_fold2`, `e_fold2h`, `d_div`, `d_floor`. Deduce, bidir, REI's own fit checks and
  recall run without them.
- **Kernel:** native for every operator in every environment, except:
  - five run through their own Python functions (python_only fallback): `d_div`, `d_floor`, `lines`, `lower`,
    `words`;
  - learned entries also run through their Python functions.

  Every environment has a kernel.
- **Bidir enumerator** (REI's own environment): native except `lines`, `lower`, `words`.
- **REI-best Search:** native first-order code except the same five; all 17 higher-order operators native; learned
  entries emulated natively (concept-stage caps).
- **Deduce:** the kernel of REI's own environment.
- **Reach:** structural; its chain checks use conceptgraph-v1's kernel.
- **Strict-v1** (REI-best peers): kernel strict mode. A pre-call check that would fire aborts to Python:
  - argument kinds for every operator;
  - plus resource bounds for `concat`, `flatten`, `d_cons`, `d_snoc`, `d_mul`, `add`, `subtract`, `d_product`.
- **Caps per operator:**
  - every operator: size, depth, fuel (one visit per node), value bounds on its output;
  - higher-order bodies: one visit per node per element, against the same fuel (xdepth per nesting);
  - the eight resource-checked operators: the strict-v1 bound.

## CAP-1B C0/C1 harness (prepared; launched by the main session)

- `experiments/CAP-1/cap1b.py` runs CPS-FULL's concept screen from MBX-A0-S0-diagnostics, imported unchanged: same
  task builder, seeds, captured base states and branch solve, at fixed v7 work. Each concept runs twice:
  - C0: original caps;
  - C1: verify and concept stages at the CAP-1A minimum profile (size 72, depth 13, fuel 1024, xdepth 36); broad and
    construct unchanged.
- No reference programs or hints.
- Per-worker address-space ceiling: `--mem-mb`.
- Summary per group (never / ever held): hidden-valid per arm, visible-fit-hidden-wrong, C1-only and C0-only solves,
  the stage of the C1-only solves, contamination, memory errors.
- `--check CAPTURE`: a smoke on one captured state. Locally on an F capture it PASSED:
  - both arms solve an easy made-up concept (deduce) and stay uncontaminated on a hard one;
  - the verify stage saw caps 48/256 under C0 and 72/1024 under C1.
- `experiments/CAP-1/verda_cap1b.sh [family|first] [SCALES]` (LF):
  1. the check smoke, then a 2-concept smoke on DEV and on F, each stopping on failure;
  2. the full screen, 8 workers at 6 GB each.

  The archive needs both experiments/CAP-1 and experiments/MBX-A0-S0-diagnostics, plus data/a0 and data/fam as for
  verda_cpsfull.sh.

## CAP-1B wiring check (instrumented, real branch path)

The main session's Verda run of cap1b.py (ab64a9e; F 48 and DEV 24 concepts, scales 1 and 4, native2) gave C0 = C1
exactly, with identical work units in all 72 rows.

`cap1b_instrument.py` re-runs the branch on F capture F0-F3_XYZW s0 (F0-A-C-01) with cap1b's unsolved "hard"
made-up concept, at 1× (10 reference s, exhausted). It wraps work mode's metered execute in every module binding and
records each execution's stage, program size and depth, and its own node visits (nested named-entry calls
subtracted). Two configurations: native2, and REI-best in Python (to see learned entries that native Search would run
inside Rust). Results: `results/cap1b_instrument_*.json`.

| arm | stage: executions (max size / depth / own visits) | size > 48 or depth > 9 | own visits > 256 | cap failures |
|---|---|---|---|---|
| C0 | all stages 84,808 (21 / 8 / 239) | 0 | 0 | 0 |
| C1 | concept 49,564 (21 / 8 / 239); construct 25,532 (21 / 8 / 108); verify 2,896 (11 / 5 / 16); broad 16 | 0 | 0 | 0 |
| C1b | concept 49,564 (21 / 8 / 239); construct + verify 27,020 (21 / 8 / 108); broad 1,424 (11 / 5 / 58) | 0 | 0 | 0 |

Python REI-best gives identical counts. Units are identical across arms (1,000,009,729,940).

Reading:
- The wiring works: each stage runs under its own caps, and C1's verify stage saw 72/1024 (the check smoke).
- Relaxing verify and concept alone is inert by construction. Verification only sees programs that broad and
  construct produced under 48/9 (here at most 11 nodes). Concept executions run learned bodies that were acquired
  under the original caps (at most 21 nodes, 239 visits).
- C1b (construct relaxed too, broad unchanged) is now an arm in cap1b.py (`--arms C0,C1,C1b`). On this concept it was
  also inert: construction programs stayed at 21 nodes or fewer. What binds construction here is its own search
  structure (deduce chains of 3 or fewer, body levels, pools, budgets), not the caps. Expect C1b to matter only where
  a construction step would assemble a program beyond 48/9 from parts, which CAP-1A suggests is rare.
