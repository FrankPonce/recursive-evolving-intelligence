# DEV-3: named abstractions for level 3 (development plan)

Written 2026-12-18, before the DEV-3 run on M0-M2. **Development only, not confirmatory.**

## Why

The level-3 diagnosis (`experiments/LIFE-1-lifelong-transfer/L3-DIAGNOSIS.md`) found that every correct L3
composition of REI's library entries is 41-161 nodes. That is beyond the kernel's limits (48 nodes, depth 9), because
entries are inlined. L3 is unrepresentable however good the search is.

## Change (`rei/solver.py`, `Rei(abstraction='named')`)

- Every library entry becomes a list -> list operator `d_l<hash>`, called by name, one node in a program. It is
  installed only while REI works.
- Entries extracted later may call earlier ones by name, so the recursion is literal.
- Deduce uses the calls as structural steps. The enumerator sees them as ordinary operators: no macros.
- REI-best sees them in her language, and memories may use them.
- Everything else is unchanged (DEV-1/DEV-2 corrected configuration, `fixed` policy).

## Material

Fresh families M0, M1 and M2, written blind by Sonnet from the unchanged brief and passed by `validate-v2.py`. They are
in `D:/automata-eval/ab1/dev4/`, 74 tasks each, and have not been read by the implementer.

| family | source sha256 | I/O sha256 |
|---|---|---|
| M0 | `c2ec1988…524f` | `9d4de23a…0df8` |
| M1 | `88ff12ad…cee5` | `e369d82e…c54` |
| M2 | `170eb9a5…164c` | `ddd57a42…825` |

A smoke run on G0 and K1 (tuned-on; it checks that the code runs) preceded this run. It is reported separately and is
not part of the decision.

## Arms

`ablate.py` at 10 s per task, 5 workers, one stream per (family, arm):
- `rei:none`;
- `rei:recursive` (inlined library, the current default);
- `rei:named`.

## Decision rule (fixed before the run; M0-M2 only)

1. **Primary (level 3).** `rei:named` − `rei:recursive` at L3 ≥ +3, with more wins than losses.
2. **No damage.** `rei:named` − `rei:recursive` at L1-L3 ≥ −2.
3. If both hold, `abstraction='named'` becomes REI's default (`Rei` and her living lineage). Otherwise inlining stays,
   and the failure is reported.
4. **Descriptive:**
   - L2;
   - controls;
   - library growth and how many entries call earlier entries by name;
   - the library increment of each arm over `rei:none`.

## Smoke run (done before this plan was committed; tuned-on material; not part of the decision)

G0 and K1, 10 s per task (`D:/automata-eval/ab1/smoke3/smoke.json`), L1/L2/L3:

| family | `rei:recursive` | `rei:named` |
|---|---|---|
| G0 | 12/9/4 | 11/14/10 |
| K1 | 7/6/2 | 7/6/2 |

The code ran without errors. Named entries did call earlier entries in both families.
