# EXT-3 deliverable 2: compatibility audit of the existing REI core (RESULT, 2026-12-20)

**Command:**

```
uv run --no-project --with pyarrow python -I experiments/EXT-3/compat_audit.py --data D:/Repos/rei-build/ext3-data \
    --out experiments/EXT-3/results/compat_audit.json --dev-out D:/Repos/rei-build/ext3-data-converted
```

**Data:**
- Downloaded 2026-12-20 with the owner's approval (`experiments/EXT-3/fetch_data.py`) to `D:\Repos\rei-build\ext3-data\`,
  outside git.
- 253 files, each with SHA-256 in `MANIFEST.json`; manifest tree hash
  `a13879ba4007f09aeeb5a4a8b25aae8f462fc1b0238c71e878018856d9706eb7`.
- Pins: EvalPlus MBPP+ (HF sha `b2d74c91`), HumanEval+ (HF sha `d32357cf`), LiveCodeBench `test6.jsonl` (HF sha
  `0fe84c39`; the release_v6 slice), BIG-bench `list_functions` (commit `ead52988`, the 250 sub-task `task.json` files
  only).

**Safety:**
- The data was read with `python -I`, and nothing shipped inside it was executed.
- EvalPlus reference inputs and outputs are literals in the test strings, parsed with `ast.literal_eval`.
- LiveCodeBench's pickled private tests were never unpickled; LCB tasks are classified from their public tests.

**What the implementer saw:**
- aggregate counts for all items;
- per-item ids, tiers and type signatures for the development split only (salted hash, 20 %);
- no problem statements.

## Format REI can represent today (from the code; section 4 of the design)

- **Input:** one JSON value per task, in the kernel's bounds.
- **What REI's components were built for:** flat integer lists.
- **Tiers:**
  - `native`: one flat integer-list argument; output an integer list, an integer or a bool.
  - `kernel-scalar`: one integer argument; representable but never used in REI's development.
  - `packable`: several integer or integer-list arguments; only with a declared encoding, so NOT phase 1.
  - `unsupported`: everything else.

## Coverage, full benchmarks

| benchmark | tasks | native | kernel-scalar | packable | unsupported | native share | phase-1 evaluable (native + scalar) |
|---|---|---|---|---|---|---|---|
| BIG-bench `list_functions` | 250 | **250** | 0 | 0 | 0 | 100 % | 100 % |
| MBPP+ | 378 | **27** | 3 | 21 | 327 | 7.1 % | 7.9 % |
| HumanEval+ | 164 | **14** | 9 | 10 | 131 | 8.5 % | 14.0 % |
| LiveCodeBench v6 slice (Feb-Apr 2025) | 175 | **10** | 0 | 22 | 143 | 5.7 % | 5.7 % |

**LiveCodeBench by platform:**
- **AtCoder:** 112 problems, all stdin/stdout text I/O, so 0 representable.
- **LeetCode:** 63 problems: 10 native, 22 packable and 31 unsupported.
- The v6 slice has no Codeforces problems.

**By split:**

| benchmark | dev native / tasks | held-out native / tasks |
|---|---|---|
| list_functions | 61 / 61 | 189 / 189 |
| MBPP+ | 10 / 83 | 17 / 295 |
| HumanEval+ | 1 / 32 | 13 / 132 |
| LCB v6 | 5 / 37 | 5 / 138 |

`list_functions` uses this audit's salted 20 % development split. The paper proposal's 50/200 split, with forced-dev
items, replaces it at the freeze.

## Why tasks are unsupported (primary reason, first in priority order)

| reason | MBPP+ | HumanEval+ | LCB v6 |
|---|---|---|---|
| stdin/stdout text I/O | - | - | 112 |
| string data | 115 | 77 | 15 |
| float data | 65 | 22 | 1 |
| bool argument | 56 | 3 | 0 |
| tuple data | 35 | 4 | 0 |
| list of bools | 13 | 3 | 0 |
| dict data | 12 | 1 | 0 |
| nested lists | 11 | 2 | 15 |
| value beyond kernel bounds | 8 | 12 | 0 |
| no parseable tests (non-literal test values, e.g. `float('inf')`) | 6 | 6 | 0 |
| mixed-type list | 3 | 0 | 0 |
| set data | 2 | 0 | 0 |
| none/null data | 1 | 1 | 0 |
| **total unsupported** | **327** | **131** | **143** |

**Any reason, counting every reason that applies:**
- **MBPP+:** string 115, float 93, bool argument 90, value beyond bounds 72, tuple 67, mixed-type list 55, list of bools
  48, nested lists 35, dict 20, none 11.
- **HumanEval+:** string 77, value beyond bounds 32, float 28, list of bools 14, mixed-type list 14, none 7, dict 6.

## Declared sensitivity: EvalPlus's bool inputs

- **The pattern:** EvalPlus's extra ("plus") inputs often pass `True`/`False` where the parameter is declared `int`
  (Python's bool is an int subclass). REI's kernel types a bool as its own kind, so these tasks fall outside `native`.
- **The sensitivity:** drop just the test cases whose arguments contain a bool. Tiers then become:
  - **MBPP+:** native 38, kernel-scalar 30, packable 27, unsupported 283;
  - **HumanEval+:** native 15, kernel-scalar 9, packable 10, unsupported 130.
- This is reported, never used for the primary scores: dropping hidden cases changes the benchmark.

## Reading

1. **REI's real overlap with standard programming benchmarks is small.**
   - The existing core can represent 5.7-14 % of MBPP+, HumanEval+ and LiveCodeBench, counting the tasks with a single
     integer or integer-list argument.
   - Strings (192 tasks across MBPP+ and HumanEval+), floats, tuples and multi-argument signatures dominate.
   - On those benchmarks a full-benchmark REI score is bounded by the coverage column. The compatible-subset score is
     the meaningful REI measure, and both are reported.
2. **List functions is a full fit** (250/250), as the paper proposal expected. With the fresh FRESH-T1 set it carries
   Track 1.
3. **Competitive programming is mostly out of reach in format alone:**
   - all AtCoder problems use stdin;
   - a third of LeetCode problems use strings or nested lists.
4. **The cheapest coverage gains** would come from extensions phase 1 forbids:
   - multi-argument packing: +21 MBPP+, +10 HumanEval+, +22 LCB;
   - strings.
   - Each would be a separately preregistered amendment.

## Artifacts

- `experiments/EXT-3/results/compat_audit.json`: aggregates for every split, plus development-split rows (ids, tiers,
  reasons, type signatures, no content).
- Converted development tasks in REI format, outside git: `D:\Repos\rei-build\ext3-data-converted\*.jsonl`.
  - 77 native tasks: 61 list_functions, 10 MBPP+, 1 HumanEval+, 5 LCB.
  - LCB tasks carry only their 2-3 public tests, so they have no hidden cases.
