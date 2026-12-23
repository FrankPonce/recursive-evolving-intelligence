# EXT-3 deliverable 3: REI-to-Python compiler (`rei/to_python.py`), differential test RESULT

Date: 2026-12-20. Commit: see `git log -- rei/to_python.py`. Engine files untouched (new code in `rei/` only).

## What it is

- `compile_program(program, profile, library)` returns the source of a standalone Python module that defines
  `rei_program(x)`. The module imports only `json`, `math` and `collections`. It contains no REI, engine or
  `rei_native` import and no search.
- It translates a program REI already found. Discovery stays entirely inside REI.
- `compile_result(rei, result)` picks the profile from `result['via']` and the named library entries from
  `rei.names()`.
- **Profiles** (the operator context REI checks a program in):
  - `own` (deduce, bidir): language v2 + extras + A3 + `h_map`/`h_filter`; 61 operators and 9 higher-order operators.
  - `reibest` (macfac-v1, conceptgraph-v1, decompose-*): the same plus folds, numeric and typed row operators, all
    wrapped by strict-v1; 63 operators and 17 higher-order operators.
- **Preserved for every JSON input** (not only integer lists):
  - the return value (identical `json.dumps` and identical `repr`);
  - every exception: the same class and message, and the same first error (kernel evaluation order).
  - This includes the input and intermediate bound checks, size and depth limits, per-input-kind type inference, the
    256-node fuel (including fuel spent in higher-order bodies, with fresh fuel per named library entry), the
    output-kind check, operator refusals, and strict-v1's TypeRejected and ResourceRejected.
- **Not preserved, by design:** the work meter (accounting only) and strict-v1's diagnostic counters.

## Differential test (`experiments/EXT-3/to_python_diff.py`, seed 20261220)

```
python experiments/EXT-3/to_python_diff.py --programs 6000 --inputs 12 --enum-tasks 6 --out experiments/EXT-3/results/to_python_diff.json
```

| profile | programs | runs | kernel ok / error | mismatches | message differences | operators not covered |
|---|---|---|---|---|---|---|
| own | 10,512 (6,000 random, 4,492 from REI's enumerator, 20 fuel-boundary) | 125,984 | 78,069 / 47,915 | **0** | 0 | none |
| reibest | 10,394 (6,000 random, 4,372 enumerator, 22 fuel-boundary) | 124,552 | 73,517 / 51,035 | **0** | 0 | none |

- **Signature tables:** `check_tables()` found no differences from the live kernel tables, in `own` and in three
  `reibest` peer contexts.
- **Kernel errors exercised:**
  - `own`: ValueError 47,328 and TypeError 587;
  - `reibest`: ValueError 47,639, TypeRejected 2,875 and ResourceRejected 521.
- **Random programs** cover every operator, with random named library entries (some calling other entries) and 12 %
  deliberately ill-typed, malformed or oversized programs.
- **Fuel-boundary programs** are each run at n-1, n, n+1 and n+2 items, where n is the exact fuel boundary found with
  the kernel.
- **Sensitivity (the harness catches planted bugs):**

  | planted bug | mismatches |
  |---|---|
  | `d_take` off by one | 25 |
  | numeric instead of serialized `sort` | 19 |
  | fuel limit 255 instead of 256 | 11 (fuel-boundary programs only) |
  | strict `add` bound halved | 1 |
  | an error message changed | 140 message differences |

  The first case is also a unit test.
- **Unit tests:** `python -m unittest tests.test_to_python` (5 tests: the tables, a small differential run, the
  planted-bug detection, a standalone module run under `python -I` in a subprocess, and the profile map).

## Limits

- **Profiles:** only the two profiles of REI's default configuration. A program found by another peer (for example
  `typed-v1`, `semantic-v1` or CTX recall) raises `NotImplementedError` in `profile_for` until its context is
  transcribed and tested.
- **Reference interpreter:** the reference is `cosmos.execute`. `rei_native` claims equivalence with it, validated
  separately by native/harness, and is not re-tested here.
- **REI-found programs:** the pilot (`PILOT_RESULT.md`) also runs the compiler on the programs REI actually found.
