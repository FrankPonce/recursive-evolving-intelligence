# Note on the wall-clock condition of NEURO-C2 run 4 (added 2026-12-22)

Concerns `PREREG4.md` and `RESULT4.md`; both stay as written. Source: `docs/audit/2026-12-22-full-audit.md`, D5.

- **The three wall runs repeat one fixed arm order,** with the default first (`verda_prereg4.sh` sets no arm order).
  They gave 30, 30, 30 for the default and 31, 31, 31 for both NC2 arms.
- **So the median of three measured no noise,** and it did not remove the effect of running first.
- **The "+1" is not NC2's,** as `RESULT4.md` itself says: it is `list_functions/c179`, solved by the ordinary solve.
  The wall condition was "not lower", so it held on a difference unrelated to NC2.
- **What stands:** the adoption under the frozen rule, and the work-budget result (243/9 against 241/9). That NC2 is
  neutral on wall time is not established. The single wall run of `RESULT-CONFIRM.md` went the other way, on the same task.
