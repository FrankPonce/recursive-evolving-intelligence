# NEURO-A screen run 2: KEEP OFF; the run-2 changes were active, not mis-wired (Verda Turin 16V, 3bfee28, 2026-12-21)

Raw outputs: `results/run2/`, `results/run2-smoke/`. Frozen rule: PREREG2.md. The unit gate passed, including
test_enum_opcost and the native op_cost check ("native bidir op_cost: yes" in run.log).

| work 10 s | B hidden-valid / wrong | NA (run 2) | NA1 (run-1 settings) |
|---|---|---|---|
| dev592 | 175 / 2 | 180 / 3 | 180 / 3 |
| dev83 | 20 / 10 | 25 / 10 | 25 / 10 |
| SM55 | 12 / 0 | 12 / 0 | 12 / 0 |

- Wall 10 s on dev83: B 30 / 12, NA 28 / 11, NA1 28 / 11. Rules 3 and 6 fail.

## Was each change active? Evidence from rows and logs
**1. Native bidir with costs: ACTIVE, and it worked as intended on speed.**
- Virtual seconds per wall second at work 10 s:

  | set | B | NA | NA1 |
  |---|---|---|---|
  | dev592 | 10.63 | **10.14** | 7.64 |
  | dev83 | 8.79 | 9.68 | 7.35 |
  | SM55 | 9.44 | 11.64 | 8.51 |

- Exhausted dev592 tasks: wall 0.91 s (NA) vs 1.19 s (NA1) vs 0.95 s (B).
- At work 10 s the programs are identical to NA1 on **every** row (592 / 77 / 55). That is expected: the native
  enumerator with costs is exact, so native vs Python bidir changes speed, not outcomes.
- **But wall 10 s did not recover.** NA and NA1 differ on only 2 of 77 wall rows, and both still lose 2 against B.
  So run 1's wall deficit was not mainly throughput. RESULT1's diagnosis was incomplete: the Python bidir did slow NA
  (now removed), but a wall budget of 10 s is about 100 reference seconds of native work. At that budget the wall
  losses against B are search displacement:
  - B's wall wins come via compose1 (3) and bidir (2);
  - NA's wall wins come via compose1 (3).

**2. Completion pass (option a): ACTIVE, but it cannot trigger where it was aimed.** It runs only when a stage finishes
all its levels while operators are still delayed. At 10 s no stage does.
- `list_functions/c179` was not a level cap after all. It ends at 0.903e12 units, unexhausted, in both NA and NA1,
  with the same units apart from the guide_infer charge.
- The loss sits in compose1's forward pool, which is time-bounded (a share of the budget), not level-bounded. Delayed
  operators keep the needed subprograms out of that pool, so the composition step has nothing to combine.
- At wall 10 s, where the pool gets far more time, NA solves c179 via compose1 (0.78 s).

**3. Bidir guard (option c): ACTIVE, but it never fired on its targets.**
- `mbppplus/760`: NA accepts the same overfit `d_even(head(delta(x)))` via bidir at 0.430e11 units. NA1 accepts it at
  0.4297e11; the difference is the guide_infer charge alone.
- A deferral would have kept the solve running toward the end of the allowance. So the guard did not defer.
- Reason, a design flaw rather than wiring: under tier costs, bidir meets high-probability operators first. Its
  first fits are therefore built from high-probability operators, and "all ranked operators below 0.05" is nearly
  vacuous there.
- The local smoke on generated tasks also recorded 0 deferrals.

**4. guide_infer charging: ACTIVE.** Every NA row differs from NA1 in units by the guidance charge: about 4e7 units,
0.4 ms, per task. It changed no outcome.

## Is a corrected rerun worth it?
No: no wiring bug was found. A rerun of the same frozen PREREG2 code is deterministic and would reproduce these rows.

For a future attempt (a new frozen rule, which is the main session's call), the evidence points to:
1. **Component builders are where NEURO-A both wins and loses.**
   - Gains: work dev83 wins via compose1 6 and via bidir 1; dev592 compose1 2 and bidir 4.
   - Losses: compose1's forward pool (c179) and concept-graph's cheap tiers stacked with ours (S1A-L1-12).
   - A per-stage ablation would separate them: no delay inside compose1's pool or the decompose E table, delay
     elsewhere. Each stage is a separate arm under one frozen rule.
2. **The overfits come from the model's own top-ranked operators**, so they need a different guard. Two options:
   - (i) require a bidir fit to survive MULTIHYP-style probe agreement before acceptance;
   - (ii) do not delay operators inside bidir, but keep the delays in the REI-best stages.
3. **Wall 10 s needs measuring as such.** Its effective budget is about 10 times the work budget, where the ranking's
   displacement costs and gains balance differently.
4. **Measurement gap:** bench rows do not record plugin statistics (deferrals, completions, enumerators touched).
   bench_mode should store `op_plugin.STATS` per row before any further NEURO-A run.
