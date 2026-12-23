# FAIL-0: does REI's failed search contain exploitable recurring structure? (2026-12-20; LABELLED DIAGNOSTIC; development)

**Design:** `docs/research/development-track-proposal.md` §4.5 (on main), extended with Astra's five questions.
**Script:** `fail0.py`; self-check passes.
**Material:** development A0/S0 captures and trunk (stream S0-S3:XYZW; 328 captured tasks, 278 failed). Spent F only
through the custodian.

## Q1-Q4 (extraction; local)

| question | result |
|---|---|
| **Q1** do failed searches contain partial solutions? | 126 of 278 failed tasks yield at least one fragment: chain prefix 167, partial fit 10, near-miss 3 (all constant offsets) |
| **Q2** do they recur? | 28 distinct fragments by probe signature; 15 recur (in ≥ 2 failed tasks), covering 116 failed tasks |
| **Q3** does retained information predict later progress? | **0** recurring and **0** non-recurring fragments appear later as subtrees of REI's own solutions in the trunk |
| **Q4** is retention affordable? | extraction costs a median 0.71 reference s (max 0.78) per failed task, **above the design's 0.5 s reflection reserve**. The store is small: 28 distinct fragments |

**Reading so far.**
- The fragments are **generic**: 28 behaviours across 126 tasks. The chain-prefix rule ("outputs align: same length,
  or target is a subsequence") is met by almost any length-preserving structural chain, so recurrence here reflects
  how permissive the rule is, not shared task structure.
- None of them is part of anything REI later solves.
- So far this points to "no exploitable recurring structure at this reach". The injection test (Q5, gains and
  interference) decides. **Remembering failures is not assumed to help.**
- **Limitation:** fragments come from deduce's structural chains, not from the bidir enumerator's evaluated candidates.
  Partial fits from bidir would need per-case match vectors (a native change, flagged in the design).

## Q5 (injection; Verda, from 99a918d; Turin, 5.0 min)

184 later failed tasks; 0 errors, 0 contaminated.

| arm | hidden-valid | gained vs NONE | lost vs NONE (interference) | visible fit, hidden wrong |
|---|---|---|---|---|
| NONE | 0 | – | – | 0 |
| FRAG (recurring fragments) | 0 | 0 | 0 | 0 |
| RAND (size-matched random, non-recurring) | 2 | 2 | 0 | 0 |

**Go rule (design §4.5): FALSE.** FRAG − NONE = 0, and FRAG's gain (0) is not ≥ 2 × RAND's.

**The 2 RAND gains**, re-solved locally to identify the mechanism:
- Both are learning L1 tasks (S1-B-L1-07, S3-B-L1-01).
- Both are solved by REI-best's macfac-v1 peer with a program that **calls one of the activated random fragments**: a
  real use of an extra operator, not an unrelated change.
- But 2 of 184, from randomly chosen fragments, in one stream, is not evidence of a mechanism. The likelier reading
  is that occasionally *any* extra list → list operator gives macfac a usable building block. The recurring
  fragments, the ones FAIL-1 would keep, never did.

## Verdict: NO-GO for FAIL-1 at this reach

- **What was found.** Failed searches leave fragments (Q1), but they are generic: 28 behaviours, mostly length-preserving
  chain prefixes. They recur because the rule is permissive, not because tasks share structure (Q2). None appears
  later in REI's solutions (Q3). Extracting them costs more than the design's reserve (Q4). Injecting the recurring
  ones adds nothing and harms nothing (Q5).
- **No interference** was observed (0 losses, 0 wrong fits), so incorrect partial hypotheses did not accumulate harm.
  There was nothing useful either.
- **Limitation, plainly:** fragments came **only from deduce's structural chains** (rei.deduce.STRUCT, depth ≤ 3),
  not from the bidir enumerator's evaluated candidates, REI-best's peers, or backward-search subgoals. Any reopening of
  FAIL-1 needs a different fragment source (for example per-case match vectors from the enumerator, a flagged native
  change) and a new preregistration.
- Recorded per the design: "failed searches contain no exploitable recurring structure at this reach".
