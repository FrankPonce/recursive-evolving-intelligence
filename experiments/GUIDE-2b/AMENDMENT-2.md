# GUIDE-2b, Amendment 2 (2026-12-22): a test defect, the realism key, and an end-to-end Linux run

Recorded after the second Verda smoke, before any measurement. It applies after Amendment 1 (freeze 904b374). It changes
no bar, arm, data, split, key form, charge or decision rule. `PLAN.md` stays as frozen.

## 1. The second smoke stopped at the unit gate (no measurement)

- **Job:** gd2, freeze 904b374, Verda, 16 vCPU. The kernel equality test ran and passed there (29 s).
- **What failed:** `tests.test_guide2b.TestPlumbing.test_worlds_and_salts` asserted
  `world_inputs(7) != world_inputs(7, SMOKE_SALT)`. The script exports `GUIDE2B_SALT=guide-2b-smoke-v1` for the smoke
  before the unit gate, so both calls used the smoke salt.
- **This is a test defect, not a harness one.** The test now names both salts explicitly.

## 2. Realism: the target key is computed the way the enumerator computes it

- **The problem:** `_realism_one` rebuilt the solution's value key with `cosmos.execute` on each input. Where an
  operation fails on an input (for example, the minimum of an empty list), `execute` raises, while the enumerator stores
  an undefined value. That solution would have been an error, and an error in the realism step stops the run.
- **The fix:** the key is now `dump(search.outputs(program, inputs))`, the enumerator's own function (`search.py`,
  `_try`). Errors become undefined values exactly as in the record.
- **How it was found:** in the end-to-end run below. It was tested on programs REI kept in smoke records, never on the
  TEACH solutions:
  - with `execute`, 4 of 5 keys matched and 1 raised;
  - with `search.outputs`, 5 of 5 matched.

## 3. End-to-end Linux run before this freeze

**Setup:** laptop, WSL Ubuntu, Python 3.14 (Verda has 3.12), numpy 2.5.5, gcc 15.2. The script ran from a `git archive`
of the commit, extracted outside the repository, as on Verda, with `SMOKE=1`.

**Scratch-only edits** (outside the repository; none are in the frozen files):
- caps `GUIDE2B_CAPS=20000,20000` instead of the full caps;
- W = 2 instead of the physical-core count;
- REI's native core not built: it needs apt, rustup and maturin. Because of that, the t_native measurement in
  `constants` was stubbed (1 µs per executed candidate).

**Steps that ran, with exit 0 and no error:**
- the unit gate, with all four logs OK, including the kernel equality test on the Linux-built `_featk_native.so`;
- `smoke` (both vocabularies, heap = replay);
- `records` (24 worlds; targets: 72 train, 4 val, 16 test, 8 new_ops);
- `cards`;
- `train` (183 decisions; MB's first batch);
- `constants` (W processes at once; every figure above 0);
- `replay val` (524 rows) and `choose`;
- `replay test` and `replay new_ops`;
- the projection.

**Run separately in the same copy:**
- **realism, on synthetic programs** from a smoke record, with `MIN_DEPTH` lowered to 2 in the scratch script, because
  the taught level 3 is not complete at a 20k cap. 5 of 5 were used, and the realism replay gave 75 rows with no error.
- **`summary`,** with its output discarded, since it holds M3 on smoke worlds. It exited 0 and wrote every field the
  plan names: the verdict per candidate with `picks_only`, `factor_with_encode`, `fails_on`, `exceeds_g` and
  `interval_tells_5_from_3`, plus the five charge modes.
- **the final `records.json` extraction** of the full-run step 8.

**Not tested on Linux:**
- the native core build (`native/harness/build_linux.sh`);
- the t_native measurement with `NativeEnumerator`;
- the realism step on the TEACH solutions themselves (they are opened once, in the run).

The native core build and t_native have run on Verda in earlier experiments with the same script and backend.
