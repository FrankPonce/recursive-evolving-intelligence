# Engine changes since the import

The EX NIHILO engine was imported verbatim on 2026-12-16 (`4f3f590`, line endings fixed in `3b04db9`; source
`explore/invention-engine` at `18a1510`, see `PROVENANCE.md`). On 2026-12-20 the owner decided that the engine is no
longer pinned (`docs/status/2026-12-20-day.md`, section 5), and on 2026-12-21 they authorized the rule now in
`AGENTS.md` (hard rule 2): developer-led engine changes are allowed when they are recorded and tested.

Two records are kept apart:

- `PROVENANCE.json`: the original import, with the SHA-256 of every file as imported. Never rewritten.
- `ENGINE-INTEGRITY.json`: for each engine file that now differs from the import, its original and current SHA-256.
  Written by `python tools/provenance.py engine`; checked by `tests/test_provenance.py`.

The exact engine that produced a result is the `engine/` tree at the commit the result records
(`git ls-tree <commit> engine/`, `git diff 3b04db9 <commit> -- engine/`).

## How to record an engine change

1. State the change and its purpose in the commit message.
2. Run regression and differential tests appropriate to what the change can affect: the unit tests, the native
   equivalence suites where an evaluator or enumerator changes, and the Gate 0 determinism gate
   (`experiments/GATE-0-determinism/gate0.py`) after any change to accounting or a backend.
3. If behavior changes on purpose (a semantic change), say so explicitly, label results with the version, and evaluate
   the change under a written rule before it enters a default.
4. Add a row below and run `python tools/provenance.py engine`.

This covers changes made by developers. Changes REI might make to its own machinery would need their own verification,
acceptance and rollback mechanisms, which do not exist yet.

## Changes

All six were made before this log existed and were recorded only in their commit messages; the rows were reconstructed
from those messages and diffs on 2026-12-21. The testing column repeats what each commit message reports. None of these
commits updated `PROVENANCE.json`, which is why `tests/test_provenance.py` failed on main from 2026-12-20 until this
log and `ENGINE-INTEGRITY.json` were added.

| commit | date | files | purpose | behavior | testing reported in the commit |
|---|---|---|---|---|---|
| `2d9c0a0` | 2026-12-20 | `cosmos.py`, `pulsar.py` | Configurable sequence limits: value limits read at call time from `rei/limits.py` profiles; pre-allocation checks for size-amplifying operators | unchanged under the default `legacy-256` profile; new limits only under `seq-8192` | `tests/test_seq_limits`; checksums identical to main under native3 and Python |
| `a3ee892` | 2026-12-20 | `cosmos.py`, `pulsar.py` | Accounting v8: an operator application also costs floor(elements touched / 64) visits | semantic change under `seq-8192` only (accounting v8); `legacy-256` stays v7 | Gate 0 legacy identity against gate0-v7n3; equivalence suite under both profiles; tests 29 OK |
| `a3c1287` | 2026-12-20 | `strict.py` | Under strict-v1 the strict wrappers' own pre-allocation checks govern, matching the native strict path | changes only which check refuses an over-limit result and how it is counted, under `seq-8192` | `test_seq_limits` strict case; tests 26 OK |
| `59404fe` | 2026-12-20 | `cosmos.py`, `pulsar.py` | Speed fixes for the v8 element charge (inlined); also converted `cosmos.py` from CRLF to LF line endings | no intended change; checksums identical | gates 31 + 45 OK; checksums identical |
| `376241c` | 2026-12-20 | `backward.py` | Fast `build_table`: native enumerators build the backward table in Rust; plain values skip a JSON round trip; switch `FAST_TABLE` restores the original build | identical table contents and order | `tests/test_build_table`; backward equivalence harness, 168 runs, 0 mismatching; solver, v7 and work tests OK |
| `e36f7bd` | 2026-12-21 | `reasoning.py` | Hook for the shared reasoning scheduler (`TAIL_RESERVE`): the last REI-best peer may leave seconds to installed specialists | no effect by default (reserve 0); merged in `4d9776b` | `tests/test_scheduler`; units and programs identical to before; portfolio, v7, work, import-order tests OK |
| `dbacee8` | 2026-12-22 | `reasoning.py`, `semantic_memory.py`, `concept_graph.py` | Switch `REI_PEER_SHARE` (`PEER_SHARE`): macfac-v1 and conceptgraph-v1 stop at their share in metered work (`search_share`), macfac-v1's guard is sized from its share; `B` also reuses the concept graph between solves (`rei/graph_cache.py`); `C` instead drops conceptgraph-v1 from the plan (`rei/defaults.py`) | no effect by default (off). `A`, `B` and `C` are semantic changes; `B` is also an accounting change (graph uncharged on every use), rows labeled `v8+graph0`. Evaluated under `experiments/PEER-METER/PLAN.md` before any default | `tests/test_peer_meter` (Python = native, fresh = warm, off path unchanged) and the `kgsearch_equiv` suite |
| PEER-METER default (this commit) | 2026-12-22 | `reasoning.py` | `REI_PEER_SHARE=0` means off. REI's defaults select arm `B` per solve (`rei/defaults.py` `PEER_SHARE_DEFAULT`, `peer_ctx`); the engine's own value stays off | the engine alone is unchanged. **Semantic and accounting change for REI's default profiles**: macfac-v1 and conceptgraph-v1 stop at their share, the concept graph is uncharged; rows labeled `v8+graph0`. Off: `REI_PEER_SHARE=0`; `REI_LEGACY_DEFAULTS=1` runs as before (v7) | `tests/test_peer_share_default`, `tests/test_peer_meter`; evidence `experiments/PEER-METER/RESULT.md`: single shot by the frozen rule, lifelong by a decision made after the result (its frozen limit on wrong fits failed) |
| `e169bbf` | 2026-12-22 | `cosmos.py` | The operator tables `OPS` and `HIGHER` are a `dict` subclass (`Table`) that takes a new version number at every change, so `rei/native_exec.py` finds its cached kernel by version | no intended change to any result or count. A copy or pickle of a table is a plain dict; `update` reads its argument in full before the table changes. Old lookup: `REI_KERNEL_LOOKUP=identity`; debug comparison: `=check` | `tests/test_native_lookup`; the frozen comparison on Verda decides on the merge (`experiments/NATIVE-LOOKUP/PLAN.md`) |
| `7d52084` | 2026-12-22 | `cosmos.py` | NATIVE-CORE 2a: `dump` asks a hook set by `rei/native_text.py` first (JSON text written in Rust) and otherwise writes the text as before (`dump_python`) | no intended change to any result or count. The hook returns nothing for unusual values and Python then does them. Old way: `REI_TEXT=python`; debug comparison: `=check` | `tests/test_native_text`; run on Verda with `experiments/NATIVE-CORE/verda_build_test.sh`; gate `ng1` 2026-12-22: 190.1 million texts compared, 0 differences, every row equal to main (`experiments/NATIVE-CORE/RESULT.md`). Also off under `REI_LEGACY_DEFAULTS=1` since 2026-12-23 |

Note on `59404fe`: the line-ending conversion makes `git diff` against the import show every line of `cosmos.py` as
changed. Use `git diff --ignore-cr-at-eol 3b04db9 <commit> -- engine/` to see the content changes (109 lines added and
19 removed across the five files at main `9b41a81`).

Note on TYPES-1 step 3 (2026-12-23, native crate and `rei/` only, no `engine/` file): `native/rei_native/src/run.rs` takes an optional
type argument in its fit tests and then compares decimals by `experiments/TYPES-1/DECIMALS-RULE.md`; `text.rs` adds `key_text`, the rounded text
for lookups. Without the argument both run as before, so there is no intended change to any result or count outside tasks with a declared or
visible decimal, and those are taken only with `REI_TYPES=1` and `REI_TYPES_DECIMALS=1` (both on by default since build 2, 2026-12-23; off under `REI_LEGACY_DEFAULTS=1`).
Checks: `tests/test_decimals`, `tests/test_native_run`, `tests/test_native_text`. The Gate 0 determinism gate has not been run on it.
