# RELATIVE-1: result (2026-12-22)

**Verdict under the frozen rule: ADOPT.** All eight lines hold. Rule `31ee713`, amendment 1 before any judged run. One run, code `9011087`, Verda, AMD EPYC 7C13, native3, work 10 s,
161 minutes, exit 0. The switch is now on by default in both modes; `REI_RELATIVE=0` turns it off.

**What it is:** in DEDUCE, filters and maps whose body also reads one aggregate of the list the value came from (sum, length, largest, smallest, first, last). No new operator.

| | condition | needed | got | |
|---|---|---|---|---|
| 1 | the 724, total score | at least +5 | **+11** | holds |
| 2 | every set's score | at least -2 | +11, 0, 0 | holds |
| 3 | lifelong, 8 streams | at least 0 | **+104** | holds |
| 4 | switch off: rows identical to main (724 and one stream) | identical | identical | holds |
| 5 | the 60, half that needs the form | at least 12 of 30 opened, at most 2 new wrong | **24 opened, 1 new wrong** | holds |
| 6 | the 60, trap half | at most 1 lost, at most 1 new wrong | 0 and 0 | holds |
| 7 | the 60, overall | at least +8 | **+22** | holds |
| 8 | unit gate, both backends | passes | passes | holds |

Lines 1 to 4 and 8: `verdict.py` on the machine. Lines 5 to 7: the custodian (mbx) with the key, `r60_summary.py`, run once; counts only
(totals file outside git, SHA-256 `bb641b39e03125394022983c31d00518b0bb580c1315ef1505f87a82907dff33`).

## Numbers

| right / wrong | off | on | opened | lost |
|---|---|---|---|---|
| dev592 | 184 / 2 | 197 / 3 | 13 | 0 |
| dev83 | 25 / 6 | 25 / 6 | 0 | 0 |
| SM55 | 37 / 1 | 37 / 1 | 0 | 0 |
| **the 724** | **246 / 9** | **259 / 10** | **13** | **0** |
| lifelong (today's default, 8 streams) | 1366 / 89 | 1518 / 113 | | |
| the 60, needs the form (30) | 4 / 1 | 28 / 2 | 24 | 0 |
| the 60, traps (30) | 28 / 2 | 28 / 2 | 0 | 0 |

- **Lifelong:** more right answers in 8 of 8 streams (+11 to +35), but also 24 more wrong ones; one stream has fewer wrong.
- **Routes** (`routes.py`, descriptive): all 13 opened tasks and the one new wrong answer on the 724 are relative answers. Nothing was lost by any of the three routes of the amendment's correction.
- **Crowding** (reported only): relative candidates take 0.13 % (dev592), 0.24 % (dev83) and 0.39 % (SM55) of all charged work on tasks where they give no answer; at most 2.5 % on one task.
- **The 60 by group:** filters 12 of 15 opened (1 new wrong), maps 12 of 15; with a step 13 of 15, without 11 of 15 (1 new wrong). By aggregate: sum 2 of 4, length 7 of 7, largest 6 of 6, smallest 4 of 5,
  first 1 of 4 (2 were already right), last 4 of 4.

## Limits

- **Lines 1 and 2 prove little.** 8 dev592 tasks were the reason for the change, so gains there were expected. dev83 and SM55 did not move: a pass shows that the form works where it is needed, not how often it is needed.
- **The 60 were written to the form** by a same-vendor author who knew it and had read REI code. Their visible inputs were selected.
- **The trap half is a weak test of harm.** 17 of its 30 traps keep the aggregate constant, which the guard rejects by construction. Only 13 could catch a harmful answer.
- **The order was amended before any run** (`AMENDMENT-1.md`), after the builder's made-up tasks showed that the frozen order rarely reached the form behind a step. Under the frozen wording line 5 was at risk.
- **Commit:** the run used `9011087`; the reviewed branch `26fb9d6` differs from it in one unit test and two documents, not in `rei/`.
- **The lifelong gain was measured on today's default loop.** On ONE REI it is not measured, and the two gains must not be added up.
- Development evidence.
