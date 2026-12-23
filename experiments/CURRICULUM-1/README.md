# CURRICULUM-1 phase 1: runner, analysis, smoke (2026-12-20)

**Status:** tooling only. The preregistration (docs/research/development-track-proposal.md §3) is a draft. Nothing
runs on real material until it is frozen and approved by Astra and the owner. Development label: spent dev families
only, nothing sealed.

**Files:**
- `run.py`: one stream per (family, arm); arms N, C0, C0R, C1, C2a/b/c, C3; C0 determinism replicates.
  - Work accounting is v7 (virtual clock, strict per-solve allowance); the backend is native3 (Gate 0's definition).
  - REI's default configuration: `Rei()`, CTX off.
- `analyze.py`: primary and secondary metrics, contrasts against C0 with exact one-sided sign tests on discordant B
  tasks, R0, R1, the consolidation guard, integrity counts and determinism pairs.
- `verda_curriculum1.sh` (LF): build, tests, then a 1-second smoke on two families (every arm plus replicates; integrity
  must be all zero), then phase 1.
- `tests/test_curriculum1.py`: the split and every arm's order are permutations of one collection.

## Design as implemented (§3.2-3.4)

- **Split, by position in the I/O file:**
  - learning set = L0 + L1 + the even-indexed L2 (44 tasks);
  - B = the odd-indexed L2, then L3, in file order, learning on (30 tasks);
  - controls in exam mode at the end.
- **One fresh REI per family per arm.** The same task collection is used in every ordering arm; B and the controls are
  identical in every arm.
- **Learning-phase allowance:** W_L = 44 × 10 reference seconds. Fixed-order arms cannot use leftover W_L.
  - C0R's retry pass uses only W_L minus the learning-phase units, at min(10 s, leftover) per retry, in C0 order.
  - Retries count as attempts for consolidation.
- **N:** C0's order in exam mode (learn and consolidate off; the state fingerprint is checked per task). B then starts
  from that unchanged state with learning on.
- **Integrity counters:** exam state changes, solve errors, over-allowance accepts, learning work above W_L, native
  fallbacks, stream errors, differing determinism pairs.

## Choices the draft leaves open (made here; please confirm or change before the freeze)

1. **Consolidation inside B.** §3.3 fixes "after every 11 attempts" for the learning phase only. Implemented:
   - after every 11 learning-on attempts, and once at the end of each learning-on phase if attempts are pending;
   - learning phase 44 → 4 consolidations; B 30 → after 11, 22 and 30 (so the controls see a consolidated library).
2. **Exam fingerprint for the default (non-CTX) path.** CARRY-1's fingerprint reads the CTX store. This runner
   fingerprints the engine state (witnesses and the rest), the library and the solver state (solutions, uses, credit,
   rounds, pool).
3. **Determinism replicates.**
   - Same machine: `--replicate C0` re-runs C0 per family in a fresh process after a different process history (a
     throwaway REI first solves two unrelated tasks).
   - Second machine (§3.7): run `--arms none --replicate C0` there and append its `streams.jsonl` before analysis.
   - The C0 + replicate pairs double as §3.4's 16-stream determinism pre-check of the default path, needed if Gate 0
     under v7 covered only the CTX path.
4. **Concept acquisition** (secondary) needs the author files (`<name>.json`). Without them it is reported as null.
   Concept names are hashed in the output.

No part of the draft looked unsound in the code. One modelling note: under v7 an unsolved task spends its whole
allowance, so C0R's leftover comes only from solved tasks. It is substantial when most of the learning set is solved
quickly (an estimated 10-20 retries per family on dev material), so C0R does measure what it is meant to.

## Local smoke (synthetic in-repo material, 2 workers)

Setup: `experiments/NATIVE-2-factorial/material` X1 and Y1 (each 6 L0, 6 L1, 5 L2, 5 L3, 3 controls → learning 15,
B 7, controls 3), all 8 arms plus C0 replicates, 1 s allowance.

- 18 streams; integrity all zero; 2 determinism pairs identical.
- R0 and R1 computed: `results/smoke-synthetic-summary.json`. The numbers carry no meaning at this size.

**Calibration:** C0 at 10 s on X1 and Y1, 25 tasks each with 8 unsolved, took 14.7 and 14.9 s of laptop wall
(0.6 s per task; at most 2.3 s for an exhausted task).

## Expected Verda cost (one CPU.16V.64G, 8 workers)

| run | streams | estimate |
|---|---|---|
| smoke (2 families, 1 s, 2 tasks per level) | 18 | about 5 min |
| phase 1 (8 arms × 16 families + 16 C0 replicates; 84 tasks per stream plus C0R retries) | 144 | 25-60 min |

- Per stream: about 75-170 s of solving (0.9-2 s per task; dev families leave about 55-75 % of B unsolved, and an
  exhausted task costs about 1.5-2 s of wall), plus about 15 s of startup.
- With build and smoke: about 0.6-1.2 machine-hours, **about $0.25-0.50 at $0.40/h**, against the draft's $0.30.
