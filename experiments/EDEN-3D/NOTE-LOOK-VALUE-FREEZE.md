# Note on the freeze times of LOOK-VALUE and LOOK-VALUE 2 (added 2026-12-22)

Source: `docs/audit/2026-12-22-full-audit.md`, D15. The records and verdicts stay as written.

| simulation | rule frozen | result committed | time between |
|---|---|---|---|
| LOOK-VALUE | `57ecd25`, 05:14:15 | `9a68786`, 05:14:50 | 35 s |
| LOOK-VALUE 2 | `9e84044`, 05:28:48 | `6ed0758`, 05:30:25 | 97 s |

Both are deterministic simulations with fixed seeds that finish in seconds. The commits show that the rule was recorded
before the result was. They cannot show that the simulation had not been run before the freeze, so the freeze is weak
evidence here. Read both as development simulations.
