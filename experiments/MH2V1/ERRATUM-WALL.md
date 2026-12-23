# Note on the wall-clock runs of MH2V.1 (added 2026-12-22)

Concerns `PREREG.md` and `RESULT.md`; both stay as written. Source: `docs/audit/2026-12-22-full-audit.md`, D5.

- **The three wall runs repeat one fixed arm order,** with the default first (`verda_mh2v1.sh` sets no arm order). They
  gave 30/11 and 32/10 three times each, so the median of three measured no noise.
- **Of the two extra tasks, one is an arm-position effect** (`list_functions/c179`), as `RESULT.md` says. The other
  (`c070`) has a mechanism, but was seen in one arm order only.
- **The verdict does not change:** MH2V.1 stays opt-in because the work budgets tied, 241/9 = 241/9.
