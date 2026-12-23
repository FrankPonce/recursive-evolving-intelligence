# P1 CANDIDATES run 2: frozen rule (committed before any run-2 result)

**Status:** frozen 2026-12-21, after run 1 (`RESULT1.md`) and before run 2.

**The only change since run 1** is the incumbent-protection fix in `rei/multihyp.py`:
- uncharged bookkeeping time;
- no alternatives when the remaining room is at or below the 5 % reserve;
- every charged step inside the guard.

Candidate sources, grouping, probes, selection rules, margin and the verifier model (verifier-42afed287f85,
rerank only) are unchanged.

**Run:** same as run 1. Single shot, work 10 s, fresh state, native3, seq-8192. Sets dev592, dev83, SM55. Arms:
- `B` = NEW+ALL+M2r+W2;
- **`MH2V` (primary)**;
- `MH2` (reported only).

**Frozen rule (unchanged conditions; MH2V is the only arm that can be adopted):** MH2V is adopted if, against B:
1. hidden-valid is not lower on any set;
2. hidden-valid is higher in total;
3. wrong fits are not higher in total.

**Reported regardless:** MH2 against B with the same checks, the oracle ceiling, diversity statistics, and the "no room"
count. A selection change that turns a hidden-valid incumbent into a wrong answer is listed per task.
