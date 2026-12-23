# AB-2 result: with better search, REI's recursive loop compounds on fresh, independently written families

Pre-registration: `PREREG.md`, frozen at commit `7c64fb2`. Each run happened once: H1-H4 took 934 s and F1-F4 took
291 s, at 10 s per task with 18 workers. Result files in `results/` hold aggregates only:
- `ab2-H.json`;
- `ab2-F.json`;
- `G0-ab2loop-dev.json`, the readable development family.

Label: **independent machine-authored tasks (Sonnet, same vendor as the implementer), one author.**

## Numbers on H1-H4 (sealed, new; tasks solved, judged on hidden cases)

| level (n) | ref:none | ref:onestep | ref:recursive | full:none | full:onestep | **full:recursive** |
|---|---|---|---|---|---|---|
| L0 (48) | 33 | — | — | 42 | — | — |
| L1 (48) | 6 | 11 | 11 | 11 | 21 | **21** |
| L2 (80) | 1 | 1 | 5 | 3 | 3 | **20** |
| L3 (80) | 0 | 0 | 2 | 0 | 0 | **14** |
| controls (40) | 2 | 1 | 1 | 7 | 7 | 7 |

**Per family:**

| family | full:recursive L2 | full:recursive L3 | full:recursive − full:onestep on L2+L3 | round-2 entries built on earlier ones |
|---|---|---|---|---|
| H1 | 10 | 8 | +17 | 12 of 12 |
| H2 | 3 | 4 | +6 | 8 of 8 |
| H3 | 5 | 2 | +6 | 7 of 12 |
| H4 | 2 | 0 | +2 | 5 of 5 |

## Readings (as pre-registered)

- **P1 (reach at level 1, no library): fails narrowly.**
  - `full:none` − `ref:none` = **+5** of 48 (5 wins, 0 losses), below the required 6.
  - The interval [1, 9] lies above zero, so that condition holds.
  - 3 of 4 families are positive, as required.
- **P2 (the recursive loop on levels 2 and 3): holds, strongly.**
  - `full:recursive` − `full:onestep` = **+31** of 160 (31 wins, **0 losses**), with interval [21, 41].
  - All 4 families are positive: +17, +6, +6 and +2.
  - This is AB-1's primary endpoint, which failed there with +7 and 2 of 4 families. It now passes by a wide margin
    on fresh families.
- **P3 (descriptive):** `full:recursive` − `ref:recursive` on levels 1-3 = **+37** (37 wins, 0 losses), with interval
  [26, 48].
- **P4 (descriptive):** 32 of 37 round-2 abstractions (86 %) are built on earlier ones.
- **P5 (harm): holds.** `full:recursive` − `full:none` on controls is 0.
- **S1 (natural, ungraded tasks F1-F4): holds.** `full` − `ref` = **+12** of 248 (12 wins, 0 losses), interval
  [6, 19], positive in all 4 families.
- **Decision as written.**
  - P1 failed, so the claim "search alone lifts level-1 reach by at least 6 of 48" is not made.
  - P2 holds: **REI's recursive loop compounds on fresh, independently written families once search can reach the
    first rungs.**

## What it shows (interpretation)

1. **The core loop works, and the effect is large.**
   - On the harder levels, the recursive arm solves **34 of 160** tasks; the one-step library solves 3 and plain
     search solves 3.
   - That arm never lost a task to the one-step library.
   - Nearly all of its later abstractions are built from earlier ones.
   - **Across levels 1-3, REI went from 7 of 208 tasks solved (AB-1's search, no learning) to 55 of 208 with better
     search plus recursive learning: about 8 times as many.**
2. **Search and learning multiply each other.** Better search alone added little at levels 2 and 3 (1 → 3 and
   0 → 0). Recursive learning on the old search added a little (7 at levels 2-3). Together they added 34.
   - The reason: better search finds more of the first rungs (L1: 6 → 11 without a library, and 21 with one).
   - Those solutions become abstractions.
   - The abstractions make the next level reachable.
3. **The level-1 reach gain was real but missed its bar by one task** (+5, required +6). It shows up consistently:
   - +16 across all levels with no library (16 wins, 0 losses);
   - +12 on the natural ungraded families;
   - +5 on the controls.
4. **Natural tasks remain hard.** On the ungraded F-families, the full solver solves 32 of 248 (13 %), against 20 for
   the old search. Without a curriculum, most natural concepts remain out of reach.
5. **Families differ a lot.** H1 gained 18 harder tasks, H4 only 2. Where the first rungs are reachable, the loop
   takes off; where they are not, it barely starts. This matches AB-1's finding.

## Limits

- **Same vendor, one task style.** The authors are Sonnet and the implementer is Claude, and the tasks are
  integer-list functions only.
- **Shaped toward composition.** The graded brief shapes tasks toward composition; F1-F4 show the natural-task
  picture.
- **Some design fitted to dev families.** `deduce.py` was designed on G0 and F0.
- **Wall-clock budgets** depend on the machine.
- **One run.**
- **Comparison with other systems.** No comparison with an LLM or with published program-synthesis systems was made.

## Next (not started; paused here at the owner's request)

- **AB-3: search that improves itself.** For example, Cosmos acquiring new witnesses for the A5 operators, or learned
  search guidance (MBX, imported from Automata with provenance, against frequency, kNN, bandit and learned
  production-probability baselines).
- **Reach on natural, ungraded tasks**, which currently stands at 13 %.
