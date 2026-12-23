# TRACE-LOOP lead 5: result (2026-12-22)

**Run:** `claude/trace-loop-lead5` d2a52ff, which is the FAILURE-PROFILER freeze 2a61703 plus `lead5.py`. Verda, AMD
EPYC 9655, 3 minutes. The first machine never accepted a connection; it was relaunched before anything had run.

**Material:** development (dev592, written by same-vendor model subagents); a diagnostic, with no default changed.

**Aggregates:** `results/lead5/`, holding `lead5.json`, `control.json`, `identity.json`, `env.txt`, `data_sha256.txt`
and `run.log`. They contain stage names and counts only.

## Verdict under the readings fixed in LEAD5.md

| check | result |
|---|---|
| positive control (Linux) | reads (a): the planted fit was lost; kept at 0.98 of the allowance; the kernel accepts it |
| identity (instrumented against plain) | 0 of 2 rows differ |
| S0A:S0-A-L2-11 | **reproduces; reading (b)** |
| S1B:S1-B-L1-12 | **reproduces; reading (b)** |

**What reading (b) shows in both tasks:**
- The only stage reporting a full visible fit is conceptgraph-v1.
- The fit is in its native keys (2 enumerators; no Python enumerator kept the key).
- That stage stops as "exhausted", and the solve runs out (`WorkExhausted`, at `visits_logical`) with no program.

**Mechanism (a)** (a scan-after-run stage losing a fit at the crossing) exists in the code, as the control shows, but
**no observed task shows it**.

## Found after the run (not planned)

### PEER-METER cross-check (by the main session, from PEER-METER's rows)

- **S0A:S0-A-L2-11** is solved via conceptgraph-v1, and is hidden-valid, by arm B in all four B runs (pmr and pm2,
  normal and reversed order), and by no other arm. B is becoming the default, so this task is already gained.
- **S1B:S1-B-L1-12** stays unsolved in every arm.

**The remaining bound of lead 5 on observed stages is therefore 1 task.**

### Code reading: where conceptgraph holds a fit and loses it

The relevant code is `engine/exnihilo/concept_graph.py:search`. A fitting candidate can be found in two ways:
- a checked chain;
- the composition enumerator (`FactorialEnumerator`, armed: it checks the target per candidate and raises Found).

In either case, the candidate is **not returned at once**. A guard search first runs: `semantic_memory._plain(task,
guard_cands=20000)`, a second armed enumerator that looks for a smaller fitting program. The stage returns after the
guard ends.

**How this fits the result.** If the solve's allowance runs out during the guard, `WorkExhausted` aborts the stage, and
the fit already found is lost. Both tasks match:
- two enumerators: composition, then the guard;
- the fit in native keys;
- the stage exhausted;
- no program.

If the guard enumerator had found the target itself, it would have returned at once. So the fit came from the earlier
search. It also explains arm B: B charges nothing for the concept graph, so the guard ends within the allowance and the
candidate is returned (S0A).

**Is the refusal correct?** Not by the intent of the accounting rules.
- The acceptance guard refuses programs found *past* the allowance. This candidate was found and checked *before* the
  crossing.
- The size guard is a preference for a smaller program, not a validity test.

**Fix, stated and not built.** In `concept_graph.search`, when `WorkExhausted` ends the guard search after a candidate is
held, return the held candidate, with the acceptance guard extended to "found within the allowance".
- Charged work is unchanged, and tasks solved now cannot change: the path triggers only after the solve has already been
  lost.
- It is an engine change, so it needs a row in `docs/engine-changes.md`.
- Its observed value is at most 1 task: S1B, outside B.

**S1B under B: not decided here.** These outputs do not say whether, under B, S1B's held candidate is returned and
fails the hidden cases (a wrong fit: recovering it would cost 2 on the adoption score), or is never found. PEER-METER's
B rows for that task answer it: is there a visible fit with hidden-valid false, or no program? That is the question to
settle before anyone builds the fix.

## Consequence

- **Lead 5 is mostly absorbed by PEER-METER's arm B.** The open remainder is 1 task (S1B), and it may be a wrong fit.
- **Mechanism (a) has no observed case.** Part B's per-stage count, "exhausted with the target kept before the
  crossing" (including native bidir through the same lookup), decides whether the scan-after-run fix is worth building.
  Nothing is built before that.

## Limits

- Two tasks, one run each, development material.
- Native enumerators expose keys, not programs, so for reading (b) the program's fit check could not be repeated outside
  the stage.
- The guard explanation comes from reading the code after the run, consistent with the counts but not separately
  measured.
