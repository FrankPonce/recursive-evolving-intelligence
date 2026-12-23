# ONE-REI-2 result (2026-12-22): NO VERDICT (the full-suite unit gate failed)

**Frozen rule:** `PLAN.md` (971d78d, with the amendments 7af5548 and 971d78d before any run). **Run:** once on Verda by
the main session, code 971d78d. Rows outside git: `rei-build/onr2/out/results/one-rei2`. Aggregates here:
`results/verdict.json`, `results/losses.json`.

## Verdict under the frozen rule: NO VERDICT, and it stays that

One gate failed: **the full unit suite**. Outside the known environment set (`unit_gate.py`), these tests failed:
- test_context: no stored memory calls a named entry;
- test_pool_startup: 2.899 against 2.5;
- test_repro_pilot1: module 'run' has no attribute 'run';
- test_seqops_native: False is not true;
- test_solver: two tests, unexpectedly None.

The suite shared the machine's 32 vCPUs with 27 solver processes, so load is a suspect, not a finding. The rule itself
held on every count, and every other gate passed:
- coverage: the same solves in every arm;
- no errors;
- determinism reruns identical in all three arms;
- no charged-work violation.

A follow-up gate, frozen before it runs and without rerunning the solver arms, decides whether the failures belong to
the change: `GATE2.md`, `verda_gate2.sh` on `claude/one-rei-2-switch` (b4041a0). It also checks the switch that would
make ONE REI the lifelong default. Nothing it finds changes this NO VERDICT.

## What the run shows (descriptive, not a verdict)

| | right | wrong |
|---|---|---|
| LL (today's lifelong default) | 1366 | 89 |
| ONE (single-shot search + ONE REI's learning) | 1677 | 27 |
| ONE-OFF (single-shot search, learning off) | 1608 | 24 |

- **Against LL, ONE scores +435** (adoption score, extra right − 2 × extra wrong; +20 was needed). It is positive in
  **8 of 8** streams (+39 to +71). The controls guard holds: ONE's end-of-session controls in sessions 6–7 total 80,
  against LL's 53.
- **Most of the gain is the search, not the learning.** ONE-OFF against LL scores +372 (positive in 8 of 8 streams).
  ONE against ONE-OFF scores **+63**: positive in 7 of 8 streams, 0 in WZYX. In transitions from ONE-OFF to ONE,
  learning gains 93 rows (33 distinct tasks) and loses 21 (4 tasks), plus 4 rows right to wrong (2 tasks).
- LL reproduced PEER-METER arm B's lifelong rows exactly on all 8 streams (the regression set).

### The losses, with the same weight
- **L3 fell from 46 right (LL) to 11 (ONE); ONE-OFF has 0.** The search alone solves none of the L3 exams. Learning
  brings back 11.
- **34 distinct tasks go from right to nothing** between LL and ONE (207 rows), and 2 tasks from right to wrong
  (11 rows). Against ONE-OFF the counts are similar (34 tasks, 238 rows): these are tasks only LL's machinery solves.
- **What LL used on the rows it solves and ONE does not** (`losses.py`, from the saved rows):
  - **209 of 218 rows (34 of 36 distinct tasks) called a stored procedural memory**, a program LL stored from an
    earlier solve and recalled or activated. Of the rest, 6 called a library entry and 3 used neither.
  - On L3 alone: 36 of 38 rows (9 of 9 tasks) used a stored memory, and 2 a library entry. LL found them through bidir
    (33), decompose-v1 (3) and conceptgraph-v1 (2). LIB-BOUND's phase was bounded for 24 and reserve for 14. ONE and
    ONE-OFF found nothing on 35 of them and a wrong program on 3.
  - By phase: learn 109 rows (24 tasks), cold 58 (11), L3 38 (9), controls 13 (3).
- **So what ONE REI must take over from LL next is procedural memory:** storing her own solved programs and
  recalling or activating them on a new task, CTX's store, recall and activation. Library growth is not it: ONE's
  library grows far more (195 entries per stream by session 7, against LL's 44), but only 8 learned entries per stream
  were ever used, of 131 kept.
- Wrong answers fell from 89 to 27, mostly on learn tasks (56 → 8) and L3 (15 → 7).

### LIB-BOUND's known defect (reported only, unchanged in every arm)
In LL, the bound cut entries in 3917 of 6010 solves that ran through it (22,087 entries cut). In none of them was a
proven entry cut, so the name-sorted ranking (dream1's finding) cut only entries that had never contributed. Of the
solves with a cut, 578 ended right, 29 wrong and 3310 with nothing.

## Limits
- Development material; the single-shot profile was tuned on dev592, the material of these streams.
- The 8 streams reorder the same 4 families; one replicate.
- The verdict is NO VERDICT. The numbers above are descriptive until GATE2 settles the unit gate, and even then the
  frozen verdict stays NO VERDICT.
- `losses.py` and the knowledge attribution were written after the result.

## Annotation (2026-12-22, after the result; verdict and numbers unchanged): work outside the allowance
Before each solve, ONE REI's Learner runs every learned entry on the task's visible inputs to choose its offer (the
evidence check). That work is **metered but not charged against the task's allowance**. The rows record it as
`units_outside_solves`, and the charge gate looked only at the solve's own units. It grew with the library:

| session | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| ONE: reference s per solve outside the allowance | 0.018 | 0.047 | 0.069 | 0.085 | 0.112 | 0.125 | 0.139 | 0.152 |
| ONE: reference s per stream and session | 1.3 | 3.4 | 5.1 | 10.7 | 8.3 | 15.8 | 17.5 | 19.1 |

ONE-OFF has none. LL's comparable step, recall of stored memories, runs inside its allowance. So ONE had up to about
1.5 % more work per solve than LL by session 8, uncounted. This is **a limit of the comparison with LL**, the same in
kind as the ONE-OFF comparison that has no such step. It cannot explain most of the +435: ONE-OFF, with no outside
work, scores +372 against LL. The main session's own measurement gave 1.3 → 16.6 s between sessions 1 and 8; these rows
give 1.3 → 19.1 s per stream and session. The two were not reconciled here.
