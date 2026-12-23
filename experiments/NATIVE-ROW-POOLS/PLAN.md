# NATIVE-ROW-POOLS: build typed.row_pools in Rust (PY-TO-RUST stage 1, first half)

**FROZEN 2026-12-22** by the commit that adds this line, before any timed run. The Verda profile (job `ptr1`, d8c9fcb) confirmed the target. The decision rule is the draft's, unchanged.

**Question.** REI-best's decompose stage needs a pool of small functions over lists (`typed.row_pools`). It is kept per process and operator set, and built in Python. Does building it with the
Rust enumerator that exists already save wall time, with every result identical?

**This saves time and adds no solves.** The builds are not charged to the work budget, so REI gets no extra search from it.

## Change

- `rei/native_enum.py::row_pools_native`: same cache, same key. A missing entry is built by `rei_native.Enumerator.run_capped`, as `make_pools_count_native` does for the other pools. No new Rust.
- `rei/work.py`: work mode uses it, under the same conditions as for the other pools (native backend, plain or strict-v1 tables, the engine's own builder in place). Outside work mode nothing changes.
- `REI_ROW_POOLS`: `native` (default), `python` (switch back), `check` (build both, compare, use Python's, write a line per build to `REI_ROW_POOLS_LOG`).
- The engine's Python function stays untouched as the reference.

One recorded figure changes: `meter.excluded['typed.row_pools']`, the units a build *would* have cost, falls to about 0, as it did for the other pools. Nothing reads it for a decision.

## Run (`verda_native_row_pools.sh`, one tree, both arms by the switch)

1. **Single shot**, 724 tasks, work 10 s, native3, pinned workers: python native, native python, python native, one at a time; then once in check mode.
2. **Lifelong**, stream S0-S3:XYZW, 8 sessions: three runs per arm and one in check mode, all seven at once, one core each.
3. **Unit suites** in both modes.

Both harnesses enter the full language.

## Gates (all must pass, otherwise no verdict)

1. Every task has a row in all seven single-shot runs, without error rows.
2. The seven runs have the same rows, charged units and accounting label.
3. The lifelong stream has the same rows in all seven runs.
4. Every build in the check runs is equal: programs, levels and order. This covers every operator set these runs meet, since a set is built when first met in a process.
5. No unit test fails that passes with the Python builder.

## Decision

Wall time = seconds inside solves, median of three runs. **Adopt if every gate passes, lifelong is at least 3 % faster, and single shot is at most 1 % slower.** Run once.

**Why lifelong decides.** The operator set changes when REI learns or activates something. In a small laptop run of the lifelong profile 73 of 74 solves met a set of their own and built the pool again.
Four single-shot tasks needed one build between them. So I expect clear savings in the lifelong profile and close to none in single shot.

**Expected from the profile** (3 sessions of a lifelong stream, 724 single-shot tasks; AMD EPYC 7B13). It is a forecast, not part of the rule.

- Lifelong: `row_pools` takes 196 of 764 profiled seconds, 25.7 % with the Rust calls inside it (21.9 % without). On the laptop the Rust builder was 5 to 8 times faster.
  That gives a saving of about 20 %. The profiler slowed the run by 23 %, unevenly, so I would not be surprised by anything from 15 to 23 %.
- Single shot: 1.4 % of the time, so a saving of about 1 %, which the noise may hide.

## Checked on the laptop before the freeze

- `tests/test_native_row_pools.py`: equal pools, order and strict-mode counts for the bare tables, the full language, strict-v1 with library operators, constants, other caps and depths, and operators that fail;
  no charge in work mode; the switch; the check mode reports a planted difference.
- Verdict steps on 4 tasks and one session at a small budget (repeat runs were copies): gates pass, 74 builds compared, all equal. Laptop wall times are too noisy to quote.
- The Verda script has had a syntax check only.
