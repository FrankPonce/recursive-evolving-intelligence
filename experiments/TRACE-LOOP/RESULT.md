# TRACE-LOOP part B: first trace report (2026-12-22)

**Run:** rei-build/tl1, Verda (AMD EPYC 9655), about 20 minutes, launched by the main session on main with part B merged
and the PEER-METER default switch in.

**Configurations:**

| run | what |
|---|---|
| ssold / ssnew | single-shot default, before (`REI_PEER_SHARE=0`) and after the switch |
| llold / llnew | lifelong profile, the same pair, each dev592 task alone |
| sspy | the new single-shot default on a fixed sample of 100 tasks with the Python backend, for the columns native search hides |

Material: dev592 (development, written by same-vendor model subagents), work 10 s, native3 unless stated.

**Integrity:**
- unit gate OK;
- identity OFF against DETAILED on 64 tasks: 0 rows differ (wall time ratio 1.10, descriptive);
- raw traces deleted on the machine.

**Aggregates:** `results/run1/` (`report-*.txt`, `report-*.json` with task ids only, `identity.json`, `env.txt`,
`data_sha256.txt`, `unit-*.log`, `run.log`). The main session ordered the pairs old before new.

## Readings

**1. The PEER-METER switch, single shot: 182/2 → 184/2,** 2 gained (both via conceptgraph-v1: S0A-L2-11 and
S1A-L1-12), 0 lost, adoption score +2.
- Conceptgraph's held fits (a full visible fit reported, not returned, no program) go from 2 to 0. In both lifelong runs
  they are 0.
- **Under the rule set before the run (build the guard fix at 5 or more), it is not built. Lead 5 closes.** The guard
  loss was real (LEAD5-RESULT.md), and the switch removes it on dev592.

**2. Lead 1, repeated candidates: closes.**

On the Python sample (100 tasks), the share of repeats that the fixed rule (`redundant()` or commutative order among
`add`, `d_mul`, `equal`) could have dropped before execution:

| stage | prunable share of its repeats | prunable / executed |
|---|---|---|
| bidir | 22.2 % (132,142 candidates) | 17 % |
| decompose-v1 | 7.0 % (hook coverage 0.85) | 6 % |
| conceptgraph-v1 | 3.6 % | 2 % |
| macfac-v1 | 0.9 % | 0.5 % |
| compose1 | 0 % | 0 % |

The rest of the repeats (75 % of candidates overall) need the execution to be recognized.

**Share of all charged work such pruning could save:**
- **About 1.2 %** counting only the per-candidate execution charge: about 168,000 prunable candidates × 5.4e-5
  reference s, against 764 s charged over the 100 tasks.
- **At most about 5 %** under a generous bound, assuming each stage's whole work scales with its executed candidates
  (FAILURE-PROFILER's per-stage work).

By ASK-RETRY's curve (6 times the work opened 15 of 410), a few percent more effective search is worth about one task at
most. The part A bound "at most 15" was extrapolated; this is the measurement.

**3. The switch, lifelong, each task alone: 131/7 → 129/7,** 0 gained, 2 lost (both solved via conceptgraph-v1 before;
crossing after: none and decompose-v1), adoption score −2. PEER-METER's own lifelong streams gained 36 (1366/89 against
1330/77). Both are stated: on the frozen dev592 number the switch is a small loss in lifelong.

**4. Single shot against lifelong (profile comparison, not a change of default): 184/2 against 129/7,** 0 gained, 55 lost,
5 wrong fits added.

The 55 lost tasks, by the single-shot stage that solved them:

| stage | lost |
|---|---|
| compose1 | 25 |
| deduce | 16 |
| const1 | 12 |
| multihyp:compose1 | 1 |
| neuro_c2 | 1 |

compose1, const1, MH2 and NC2 do not run in the lifelong profile at all. This goes to const-compose as ONE-REI-2.

**5. macfac and decompose after the switch.** Stage-run finds change a lot: macfac-v1 67 → 50, decompose-v1 5 → 23,
conceptgraph-v1 3 → 15. Yet the final answers per stage are identical apart from the 2 gains:

| | compose1 | const1 | deduce | bidir | decompose-v1 | macfac-v1 |
|---|---|---|---|---|---|---|
| final answers, before and after | 102 | 35 | 22 | 5 | 5 | 5 |

Task by task, no solved task changed its solving stage.

**So decompose does not take over macfac's tasks.** The shift is in runs whose finds are not returned (nested runs:
MH2 alternatives and component runs). With conceptgraph and macfac capped at their allotments, decompose gets time in
those runs.

**Consequence for lead 2:** "516 s for 5 finds" counted every decompose run under the old overruns, and decompose's
final answers (5) are unchanged by the switch. Its marginal value is still unknown: `tools/trace_loo.py --stages
decompose-v1` answers it, on demand.

## Changes made to the report after reading this run (report only)

- A **via** column (final answers credited to the stage) next to **finds** (stage runs that found a program, nested
  runs included).
- A legend line: rows with 0 runs (multihyp:*, neuro_c2) have no stage events of their own, and their answers come from
  runs counted under the inner stage.

## Limits

- One run each, development material.
- Native search hides the per-candidate columns. The Python sample is 100 tasks, with Python and native3 rows identical
  by the backend equivalence.
- Lifelong ran each task alone (no stream); PEER-METER's stream result is quoted from its record.
- The 5 % bound on lead 1 is generous; the 1.2 % figure omits execution visits.
