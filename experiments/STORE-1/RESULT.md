# STORE-1: translation-first storage (2026-12-20; development; verdict IMPROVEMENT, integrity verified)

**Rule:** `docs/research/store-1-prereg.md`, frozen before any result.
**Run:**
- custodian, Verda, from c38d700;
- development rotations S0-S3: XYZW, ZWXY, YZWX, WXYZ;
- 8 sessions, 10 reference seconds;
- accounting v7, rates rome-7b12-2, native2 (recorded in every run's configuration);
- arms B0 (FIXED) and S (FIXED with `--store-translate`), plus a fresh-process replicate of S.

The check gate passed: `test_store1`, `test_v7` and `test_work`, 17 OK.

## Result

| stream | translated stores | exam hidden-valid S − B0 |
|---|---|---|
| S0-S3:XYZW | 1 | +1 |
| S0-S3:ZWXY | 1 | +1 |
| S0-S3:YZWX | 1 | +1 |
| S0-S3:WXYZ | 1 | +1 |
| **total** | **4** | **+4** |

- Later hidden-valid solves reusing a translated memory: **23**.
- Learning hidden-valid solves: 400 (B0) → 406 (S).
- **Verdict (`store1_gate.py`): IMPROVEMENT.** The preregistered conditions are 3 or more translated stores, no regression,
  exams +2 or more, and 2 or more reusing solves.

## Integrity (prereg checks 1-5), verified here on the outputs

| check | result |
|---|---|
| 1. switch-off identity | passed: development smoke, switch off, 33 rows identical to the incumbent (c38d700) |
| 2. semantic equivalence | passed: `test_store1`, in the run's check gate and locally. Equal outputs and errors on empty, singleton, zero, negative and 150 random inputs. The strict-v1 caveat is recorded |
| 3. accounting | translated programs are charged their expanded node visits (test). Both arms ran v7 with identical rates. Overshoot counts are comparable between arms (exhaustion overshoot, at most one charge under v7) |
| 4. persistence and retrieval | every session restored from its checkpoint (`restore_ok` true in all 32 S sessions). The translated memory is reused 23 times in later hidden-valid solves, through recall and activation, in later sessions after restores |
| 5. determinism | passed: S vs its fresh-process replicate, 3,232 rows, 0 differ (timing fields excluded) |

**Causal check (not preregistered, done to rule out side effects).**
- B0 and S are identical, row for row, in every deterministic field, until the session of the first translated store,
  in all four streams.
- They first differ at the next task of that family (S2-A-L1-10), which reuses the translated memory.
- Nothing else in the change acts before that point.

**What was translated.** In each stream, one running-maximum program (`e_scan0` with `d_max`, found by REI-best's
macfac-v1). It became `e_scan2(pair(d_max([s0, x]), 0), ·)`. In the incumbent, REI solved this concept repeatedly and
never kept it (STORE-GAP).

## Reading

- **The construction-consolidation gap costs real capability, and closing it with exact translation pays.** One
  concept per stream, kept instead of lost, gives +1 exam in every stream and 23 later reuses, with no regression
  anywhere.
- **The effect is small in absolute terms** (4 translated stores, +4 exams), on one development family set (4
  orders of the same families, so not independent samples).
- It is the first adoption candidate tonight. Adoption into the living REI, and the merge to main, are the owner's and
  the custodian's decisions.
