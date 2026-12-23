# P1 CANDIDATES run 1 (bf79012): KEEP OFF by the frozen rule (rule 1 fails on dev592 by one task)

**Run:** Verda Turin 16V, full run of about 4 min after a clean smoke, launched by the main session. Single shot, work
10 s, native3, seq-8192. Rows: `results/run1/` (and `run1-smoke/`).

| set | B (NEW+ALL+M2r+W2) | MH2 | MH2V |
|---|---|---|---|
| dev592 | 175 / 2 | 174 / 2 | 174 / 2 |
| dev83 | 20 / 10 | 23 / 7 | **24 / 6** |
| SM55 | 12 / 0 | 12 / 0 | 12 / 0 |
| total (hidden-valid / wrong fits) | 207 / 12 | 209 / 9 | **210 / 8** |

**Rule check:**
- Rule 1 (not lower on any set) fails for both arms on dev592, by one task.
- Rules 2 (higher in total) and 3 (wrong fits not higher) pass for both.
- Verdict: adopted none.

**Oracle ceiling:**
- dev83: 4 of B's wrong or unsolved tasks had a hidden-valid candidate, and MH2V recovered all 4.
- SM55: 0.
- This is the first run where candidate diversity plus the verifier's rerank removed real wrong fits on the dev83
  comparison set.

## The lost dev592 task (row fields only)

**Task S1-A-L1-12.**
- **B:** conceptgraph-v1 fit, hidden-valid, at 996,217,443,162 units (99.6 % of the allowance).
- **MH2 and MH2V:** exhausted, no program, no MULTIHYP record, at 996,217,593,162 units. That is exactly 150,000 more,
  i.e. two structural clock reads.

**Cause: a bug in MULTIHYP's incumbent protection, not a selection change.**
- The wrapper read the charged clock once before the base solve.
- After the incumbent returned, it lowered the work limit to 5 % below the allowance, already below the units spent
  here, and then read the clock again OUTSIDE its exhaustion guard. `WorkExhausted` escaped and discarded the incumbent.
- MH1 had the same latent bug.

**Fix (run 2):**
- MULTIHYP's own bookkeeping uses uncharged meter time, so the base solve is charged exactly as without it.
- When the remaining room is at or below the reserve, alternatives and selection are skipped and the incumbent is
  returned with nothing more charged.
- Every charged step stays inside the guard.
- Regression test: `tests/test_mh2.py` `IncumbentProtectionTest`, a fit at 99.6 % of the allowance. It fails on
  bf79012 and passes with the fix.
