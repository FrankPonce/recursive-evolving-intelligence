# NATIVE-LOOKUP: find the cached native kernel by table versions (plan and rule, frozen before the run)

**Question.** Before every native execution REI looks up the kernel that fits the current operator tables, by building a tuple of the identities of all operator functions (8 to
11 µs, 12 to 13 % of a normal solve by a laptop sampler, `../PROCEDURE-WALL/DIAGNOSIS.md`). Does a lookup by a version number save wall time, with every result identical?

## Change

- `engine/exnihilo/cosmos.py`: `OPS` and `HIGHER` become `Table`, a `dict` whose changing methods all set a new `version`, unique in the process.
- `rei/native_exec.py`: `kernel()` compares (both versions, the extended-operators switch, the strict mode) with the latest call. Equal: the same kernel. Otherwise: today's
  lookup by identity, unchanged.
- `REI_KERNEL_LOOKUP`: `version` (default), `identity` (the old lookup), `check` (debug mode).

No program, route, charged unit or counter may change. No Rust is touched.

## Why a stale kernel cannot be returned

**The table counts, not the caller.** No place that changes a table has to remember anything. The kernel depends on the inputs below and nothing else:

| input | who changes it | how the lookup sees it |
|---|---|---|
| contents of `OPS`, `HIGHER` | the places listed below | every changing `dict` method is overridden; a test lists all public `dict` methods, so a new one in a later Python fails it |
| the table object itself | `rei/taught.py::vocabulary` binds plain dicts while a procedure body runs; tests | a plain dict has no version: old lookup every time. Another `Table` has versions of its own |
| specs inside a table | nobody: tuples, replaced whole | a replacement is a change of the table |
| strict mode | `strict.installed` | part of the compared state (it also rewraps every operator) |
| `EXTENDED_HIGHER` | `rei/backend.py`, `lang_str.python_backend` | part of the compared state |
| `BASE_OPS`, `EXT_HIGHER` | import only | constant |
| value limits (`limits.apply`, native `set_limits`) | profiles | not part of a kernel: Rust reads them at every execution, as before |
| macros, library entries as macros | enumerators | never in these tables; library entries called by name are |

**Places that change the tables today.**
- `rei/`: const1 (literals, 6 places), context (activated memories), lang_str (literals, selectors, row operators, per-task operators hidden and restored), lesson, relevant (procedures shown and hidden),
  replay, scanz, seqops, sm_plan, solver (`_named`: library entries), taught (install, offered).
- `engine/`: domains, folds, numeric, positional, programs, strict (wraps all, then clears and restores), substrates, typed.
- Experiments: twelve scripts, and the engine's tests. All use the table's own methods.

**What could still go around it:** `dict.__setitem__(table, ...)` and its relatives, or native code writing to the table. Neither occurs. A test scans the repository's Python code for the first;
the Rust code only reads the tables. The debug mode would catch both at the next lookup.

**Debug mode** (`REI_KERNEL_LOOKUP=check`): every fast answer is compared with the tables as they are, name by name and object by object. A difference raises `LookupError` and writes a line to
`REI_KERNEL_LOOKUP_LOG`, so it counts even where a caller swallows the error.

## Run (`verda_native_lookup.sh`; BASE = main `0370e3f`, NEW = this commit)

1. **Wall time.** The 724 tasks, single-shot default, work 10 s, native3. Pinned workers, one per physical core (at most 8). Three pairs: BASE NEW, NEW BASE, BASE NEW. One run at a time, nothing else running.
2. **Counters.** The 724 tasks once more in each arm, comparing every work counter. NEW in debug mode.
3. **Lifelong.** Stream S0-S3:XYZW, 8 sessions, once in each arm, NEW without the debug mode.
4. **Unit suites.** `tests/` and `engine/tests/` in both arms, NEW in debug mode. A module that fails runs once more alone, and the second outcome counts.

## Gates (all must pass, otherwise no verdict)

1. Every task has a row in all six timed runs, without error rows.
2. All six runs have the same rows (program, route, outcome, charged units) and accounting label.
3. Every work counter of every task is the same.
4. The lifelong stream has the same rows.
5. No unit test fails that passes at BASE.
6. The debug mode compared at least one fast answer and found no change without a version.

## Decision

Wall time of a run = sum of `wall_s` over the 724 tasks. **Adopt if every gate passes and the median of NEW's three runs is at least 3 % below the median of BASE's three.** Otherwise the change is not merged.
Run once. No score is involved: under a work budget no answer changes. Expected saving: 5 to 12 %.

## Limits and checks before the freeze

- The wall time is a machine property: one processor type, one profile (single shot), one backend. The lifelong profile is checked for equal rows only.
- The debug mode covers what the suites, the 724 tasks and their pools execute, not every experiment script.
- Laptop, before the freeze: 28 test modules in debug mode, no failure and no change without a version; the steps of the script on 6 tasks, all gates pass. The laptop's wall times are too noisy to quote.
