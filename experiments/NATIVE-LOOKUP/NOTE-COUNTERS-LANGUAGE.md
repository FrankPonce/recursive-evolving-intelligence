# Note for the record: the counters step runs in a reduced language (2026-12-22, written while the run `nl1` was in progress)

`counters.py` calls `Rei.solve` without entering `solver.language()`. In that process the operator tables miss the index and window operators
(`d_nsort`, `e_mapi`, `e_mapw`, `e_filteri` and others) and REI's extras (`d_every2` and others). REI's scoreboards always have them.

| part of the run | language | what this means |
|---|---|---|
| timed runs, gates 1 and 2, the 3 % decision | full (`bench_mode.py` enters it) | unaffected |
| lifelong stream, gate 4 | full (`cascade.py` enters it) | unaffected |
| counters, gate 3 | **reduced, in both arms** | a fair comparison of a smaller system: it does not show equal counters for the full language |
| debug mode on the 724 tasks, part of gate 6 | **reduced** | the lookup was checked over fewer table changes than PLAN.md says |
| unit suites, gate 5 and part of gate 6 | as each test sets it | unaffected |

The frozen files and the frozen rule stay as they are. Charged units, which sum every counter by its rate, are compared in the full language by gates 2 and 4.
What gate 3 adds in the full language is only a difference between single counters that cancels in the sum. PLAN.md's sentence "The debug mode covers what the
suites, the 724 tasks and their pools execute" holds for the reduced language. RESULT.md must repeat this.

PLAN.md quotes "12 to 13 % of a normal solve" from PROCEDURE-WALL. That figure has the same defect (its erratum is on branch `claude/py-to-rust`).
