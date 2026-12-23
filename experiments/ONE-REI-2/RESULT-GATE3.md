# ONE-REI-2 GATE3: result, and the decision to merge (2026-12-23)

**Verdict under the frozen rule (`GATE3.md`, 866f990): FAIL, part 1.** Run once on Verda (job og31, AMD EPYC 9655, 16 vCPU, 67 minutes).
Aggregates: `results/gate3/`. The rule and files stay as frozen.

## What passed (part 2, all four checks)

| check | result |
|---|---|
| plain lifelong `Rei()` against `run.py` ONE, same tree | 808 of 808 rows identical |
| the same on the Python backend (smoke tasks) | identical |
| Gate 0 (determinism) on the switched tree | passed |
| single shot, 724 tasks, switched tree against main | 0 rows differ |

## What failed (part 1): two unit tests

| test | reading | fix |
|---|---|---|
| `test_records` | ONE-REI-2 had no ledger row on the switch branch. The row is on `claude/one-rei-2` | both branches are merged together |
| `test_relative1.test_6` | came in with RELATIVE-1 after the switch's tests were pinned. It checks the earlier lifelong path's semantic memory, which ONE REI's loop does not write | pinned to the earlier path; new `test_7` checks that ONE REI's loop keeps a relative answer as a library entry with the same meaning |

Three other tests failed in both trees within the suite and passed alone in both. None shows a defect of the switch.

## Same-code comparison (descriptive, one stream, S0-S3:XYZW, 800 solves)

| | right | wrong |
|---|---|---|
| earlier lifelong default (job rm1, the RELATIVE-1 merge) | 185 | 12 |
| ONE REI (this gate) | 221 | 6 |

Score +48. Solves won 68, lost 32. This is one stream, not eight.
At the last sessions' level 3 exams ONE REI solves 1 and the earlier default 4, of 160: ONE-REI-2's known weakness is still there.

## Decision, made after the result

GATE3's own rule says nothing merges on a failure and the failure goes to the main session. The main session merges the switch, under
the owner's decision of 2026-12-23 (`docs/methodology.md`, net gain) and the standing instruction to integrate what makes REI better:
- both failures are explained and fixed;
- every check of behavior passed;
- the gain is large in ONE-REI-2 (+435, 8 of 8 streams, before RELATIVE-1) and in the same direction here.

**ONE REI is the lifelong default from this merge on.** Back with one variable: `REI_LIFELONG=ll`. An eight-stream run on the merged main
sets the new lifelong number of record; until then 1518 / 113 describes the earlier default.
