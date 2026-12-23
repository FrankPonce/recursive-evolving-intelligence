# LESSONS-3: result (2026-12-23)

**Run:** the second freeze (`dca7b73`, `27f1945`), launched once by the main session from `d2532d1`. That commit
changed only an unparsable message text in the script (see PLAN.md, "History after the second freeze"). Verda, AMD
EPYC-Turin, 8 vCPUs, 21 minutes. Smoke first, no errors, 80 of 80 witnesses exact.

**Material:** 80 fresh concepts from mbx; development evidence. **Limits** (from mbx):
- Of 138 written, 26 were dropped for having no compact witness, 5 for exceeding kernel limits, and 26 as not fresh.
- Some kept concepts are close relatives of LESSONS-2's batch.
- mbx wrote the witnesses.
- 8 witnesses are exact only within a bound.

**Aggregates:** `results/run1/` (`summary.json`, and `rows.jsonl` with ids, flags and counts), plus
`results/run1/dev40/`, the development check on LESSONS-2's spent 40.

## Verdicts under the frozen rule

| question | comparison | wins | losses | extra kept wrong | net | p (one-sided) | verdict |
|---|---|---|---|---|---|---|---|
| (1) the fix | SEEDED+H+A+B vs SEEDED, the 80 | 11 | 0 | 0 | +11 | 0.0005 | **GO** |
| (2a) visibility | VISIBLE vs HIDDEN, the 80 | 1 | 2 | 0 | −1 | 0.875 | **NOT POSITIVE** |
| (2b) visibility, pooled | VISIBLE vs HIDDEN, 80 + LESSONS-2's 40, α 0.025 | 5 | 2 | 0 | +3 | 0.227 | **PROMISING (pooled)** |

| arm | acquired (of 80) | acquired among the 71 CONTROL misses | concepts kept wrong |
|---|---|---|---|
| CONTROL | 9 | 0 | 0 |
| HIDDEN | 19 | 10 | 0 |
| VISIBLE | 18 | 9 | 0 |
| SEEDED | 19 | 10 | 0 |
| SEEDED+H | 33 | 24 | 0 |
| SEEDED+H+A | 30 | 21 | 0 |
| SEEDED+H+A+B | 30 | 21 | 0 |

No arm lost a concept CONTROL acquired. Every arm acquires all 9 that CONTROL does, so the second column is each arm's
acquired count minus 9.

## Credit (frozen as credit arms, no verdict)

| comparison | wins | losses | net | p |
|---|---|---|---|---|
| **H alone:** SEEDED+H vs SEEDED | 14 | 0 | +14 | 0.00006 |
| A on top of H: SEEDED+H+A vs SEEDED+H | 0 | 3 | −3 | 1.0 |
| B on top of A: SEEDED+H+A+B vs SEEDED+H+A | 0 | 0 | 0 | 1.0 |

- **A** (lesson search) found programs for 121 steps and still lost 3 concepts net.
- **B** (counterexample retry) made 72 rounds on 65 steps and won nothing.
- **The whole GO of (1) is H's.** SEEDED+H+A+B's 11 wins are fewer than SEEDED+H's 14 alone.

**Development check on the spent 40** (development only): SEEDED+H, SEEDED+H+A and SEEDED+H+A+B each acquired 12,
against SEEDED's 10 in LESSONS-2 (2 wins, 0 losses each). A and B added nothing there either.

## What it means

**(a) The gain is a bug fix, not a new search.**
- H only keeps visible the learned procedures that a visible piece calls. Without it, a kept list piece that calls a
  procedure stopped running one step later (sm0's finding).
- 43 kept list pieces in SEEDED+H called a procedure. H made 177 helpers visible.

**(b) VISIBLE over HIDDEN did not replicate.**
- On the 80, VISIBLE won 1 and lost 2. Pooled with LESSONS-2's 40, it stands at 5 wins and 2 losses, p 0.23.
- **LESSONS-2's 4-0 should not be cited as established.**
- Both arms carried the helper fault, so this comparison was between two broken setups.

**(c) This batch was easier.**
- CONTROL acquired 9 of 80 here, against 0 of 40 in LESSONS-2. Raw rates should not be compared across batches.
- **Among the concepts CONTROL misses**, the rates are:

  | arm | LESSONS-3 | LESSONS-2 |
  |---|---|---|
  | SEEDED+H | 24 of 71 (34 %) | 12 of 40 (30 %, development check) |
  | SEEDED | 10 of 71 (14 %) | 10 of 40 (25 %) |
  | HIDDEN | 10 of 71 | 5 of 40 |

**(d) The lesson procedure from here on is SEEDED+H, and A and B stay off.** This is a decision taken after the numbers
by the main session: SEEDED+H was a credit arm without a verdict. COMPOUND-1 is its next independent test. A and B used
their one iteration and gained nothing.

## The 47 concepts SEEDED+H still misses (descriptive; first reading from the per-concept counts)

- **4 kept every inner step and missed only the final join.** 4 of the 47 found some final program that the gate then
  rejected.
- **43 have at least one inner step not kept:** 9 miss exactly one, 6 miss two, 28 miss three or more, and 5 kept none.
- **Inner steps:** 156 of 290 kept across the 47.

**What the rows cannot say:**
- The rows hold counts, not the first failing step or its class.
- The traced replay of the SEEDED+H chains (`trace3.py`, `verda_trace3.sh`) gives the first-failure table with
  LESSONS-2's classes.
- The 80 are now spent for development.

## Limits

- One run, same-vendor material.
- The steps come from the teacher's program.
- Harmlessness on the 724 was not measured.
- SEEDED+H was not the frozen candidate.

## After the result (2026-12-23): H is the default inside the hidden procedure stage

- **Where it lives now:** `rei/taught.py`. `taught.install` keeps every learned procedure that a library entry calls
  (directly or through other pieces) visible while the store is hidden. It is on by default (`taught.HELPERS`).
  `REI_TAUGHT_HELPERS=0` or `taught.helpers_visible(False)` restores the old behavior, for replaying recorded
  experiments.
- **Identity:** the behavior is identical whenever no library entry calls a procedure (`tests/test_lessons_h.py`).
- **Single version:** `rei/lessons.py` re-exports the same functions.
- **REI's default profiles do not enter the hidden stage,** so their solves are unaffected.
- **Replay check** (`verda_replay_h.sh`, on the spent 40):
  - SEEDED+H with H on must reproduce the recorded dev40 SEEDED+H rows;
  - SEEDED with `REI_TAUGHT_HELPERS=0` must reproduce LESSONS-2's SEEDED rows.
- **With H on, the non-H arms of these experiments become H arms.** Exact replays of earlier runs need
  `REI_TAUGHT_HELPERS=0`.
- **Notes added (annotation only):** CURRICULUM-2b, PROCEDURE-WALL, STEPPING-STONES, the SMALLER-LESSONS kill test,
  VISIBLE-1, SEEDED-1, the SMALLER-LESSONS diagnoses and LESSONS-2.
