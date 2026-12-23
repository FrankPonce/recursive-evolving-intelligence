# COVER-4 RESULT: D(COVER4) ADVANCES as a specialist (routed state-machine tasks only)

**Rule:** `experiments/COVER-4/RULE.md`, frozen at `76a9919` before the run (the owner's specialist philosophy).

**Run** (main session, Verda):
- AMD Turin 16V; full run 4 minutes after a clean smoke;
- work 10 reference seconds (v8, seq-8192), native3, single shot;
- the record is in `results/cover4` and `results/cover4_smoke`. Rows carry task ids, programs, outcomes and route
  decisions, not task data.

**Summary** (`cover4_summary.py`, recomputed here, identical to the run's). Correct / wrong / unanswered:

| arm | routed tasks (54) | non-routed tasks (670) | all (724) |
|---|---|---|---|
| B = NEW+ALL+M2r+W2 | 11 / 0 / 43 | 196 / 12 / 462 | 207 / 12 / 505 |
| **B + D(COVER4)** | **35 / 1 / 18** | 196 / 12 / 462 (rows identical to B: 670 / 670) | **231 / 13 / 480** |
| B + D(COVERs) | 33 / 1 / 20 | identical to B (670 / 670) | 229 / 13 / 482 |
| B + COVER4 universal (reference) | 35 / 1 / 18 | 197 / 15 / 458 | 232 / 16 / 476 |

Per set:
- **dev592:** routed 0; B + D(COVER4) 175 / 2, identical to B.
- **dev83:** routed 0; 20 / 10, identical to B.
- **SM55:** routed 54 of 55; correct 35 against B's 11 on the routed tasks.

| rule | D(COVER4) | D(COVERs) |
|---|---|---|
| 1. routed hidden-valid > B | yes: 35 vs 11 | yes: 33 vs 11 |
| 2. non-routed not lower on every set | yes: rows identical | yes: rows identical |
| 3. dev592 and dev83 not lower | yes: equal | yes: equal |
| 4. integrity: 0 compiled disagreements, 0 errors, route decisions identical across the D arms | yes | yes |
| 5. unit gate | yes | yes |

**Verdict:** both specialists advance. D(COVER4) is the better one: 35 routed correct against D(COVERs)' 33, with the
same 1 wrong fit. It deploys as a specialist, meaning routed tasks only.

Checked from the rows:
- The single routed wrong fit is SM0-D4-track6-T (route `trace`), the known evidence-limited task.
- The one SM55 task not routed, SM0-D6-random3x2s11-C1 (a plain map), is solved by the profile.
- COVER-4's structural regularization behaves differently with and without the router. Applied universally, COVER-4
  adds 4 wrong fits on non-routed integer tasks (15 against 12): structural cost and stability alone do not stop
  them. Behind the router, those tasks never reach COVER. The specialist deployment, not the regularization, is what
  keeps the integer sets clean.
- Overall 231 / 13 against 207 / 12: the retrospective target, reached.
