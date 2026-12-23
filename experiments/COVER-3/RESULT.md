# COVER-3 RESULT: no arm qualifies (rule 3 fails by one wrong fit, as projected); decision with the owner

**Rule:** `experiments/COVER-3/RULE.md`, frozen at `53a0deb` before the run.

**Run** (main session, Verda):
- AMD Turin 16V; full run 4 minutes after a clean smoke;
- work 10 reference seconds (v8, seq-8192), native3, single shot;
- the record is in `results/cover3` and `results/cover3_smoke`. Rows carry task ids, programs and outcomes, not task
  data.

**Summary** (`cover3_summary.py`, recomputed here, identical to the run's):

| arm | dev592 | dev83 | SM55 | total hidden-valid / wrong fits |
|---|---|---|---|---|
| B = NEW+ALL+M2r+W2 | 175 / 2 | 20 / 10 | 12 / 0 | 207 / 12 |
| +COVERs | 176 / 2 | 20 / 10 | 34 / 1 | **230 / 13** |
| +COVERs+M | 175 / 2 | 20 / 10 | 34 / 1 | 229 / 13 |
| +COVER (reference) | 176 / 6 | 20 / 11 | 36 / 1 | 232 / 18 |

| rule | +COVERs | +COVERs+M |
|---|---|---|
| 1. not lower on any set | yes | yes |
| 2. higher in total | yes (+23) | yes (+22) |
| 3. wrong fits not higher | **no (13 vs 12)** | **no** |
| 4. unit gate | yes | yes |
| 5. integrity | yes: 0 compiled disagreements, 0 errors; the reference equals COVER-2 on all 724 tasks present in both (fit, hidden validity, program, units) | yes |

**Verdict under the frozen rule:** no arm qualifies, and the single-shot default stays NEW+ALL+M2r+W2.

## Confirmed from the rows

- **The single extra wrong fit is SM0-D4-track6-T, in both strict arms.** It is the evidence-limited case: the 8 visible
  traces never show the right-wall transition, and the learned tree is correct on every transition it saw.
- **The wrong-fit sets on dev592 and dev83 are identical to the base's**, row for row, with bench_mode's definition
  (fit and `hidden_kernel is False`): none added, none removed.
- **Strict acceptance removed every wrong fit it was designed for.** These are COVER-2's four dev592 trees with large
  literals, and dev83's c019 (a residue in a 3-predicate tree). It kept 23 of COVER's 25 net gains: SM55 loses 2
  against unrestricted COVER (34 vs 36), and dev592 keeps both of its gains.
- **The +COVER reference is identical to COVER-2 on every task present in both runs** (724 compared, 0 differing), so
  the result is reproducible across runs and machines.

## Decision

COVERs gives +23 hidden-valid solves for +1 wrong fit, and that wrong fit is the known evidence-limited state-machine
task. The main session is taking the adopt / don't-adopt decision to the owner. **Defaults are unchanged until the
answer is relayed.**
